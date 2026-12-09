#!/usr/bin/env python3
"""
================================================================================
FINAL YEAR PROJECT: DIGITAL SOIL NUTRIENT MAPPING (MBU)
MODULE: SPATIAL BLOCK CROSS-VALIDATION, MORAN'S I, COORDINATE ABLATION & PAIRED T-TESTS
================================================================================
Eliminates spatial autocorrelation data leakage and implements peer-review safeguards
(Wadoux et al., 2020; Bandak et al., 2026):
  1. Random 5-Fold CV vs. Spatial Block 5-Fold CV (K-Means K=5 geographic sectors).
  2. Minimum & centroid geographic separation distances (Haversine km) between blocks.
  3. Spatial Coordinate Ablation: Full 45 SCORPAN vs. 40 Non-Spatial Physical Covariates
     (excluding Latitude, Longitude, Spatial_Lat2, Spatial_Lon2, Spatial_Lat_Lon).
  4. Global Moran's I autocorrelation audit on Random CV vs. Spatial-Block residuals.
  5. Paired t-tests across the 5 Spatial CV fold RMSEs comparing unified ExtraTrees
     against Random Forest, Ridge, and PLSR.
================================================================================
"""

import sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.model_selection import KFold, GroupKFold
from sklearn.ensemble import ExtraTreesRegressor, ExtraTreesClassifier, RandomForestRegressor
from sklearn.linear_model import RidgeCV
from sklearn.cross_decomposition import PLSRegression
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error, accuracy_score
from scipy.stats import pearsonr, ttest_rel, norm

if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

MODULE_DIR = Path(__file__).resolve().parent
BASE_DIR = MODULE_DIR.parent
sys.path.append(str(BASE_DIR / "05_Production_Models"))

from train_dual_head_models import (
    ALL_MODEL_FEATURES,
    BASE_42_NO_POLY_FEATURES,
    UNIFIED_ET_REG_PARAMS,
    UNIFIED_ET_CLF_PARAMS,
    ScorpanSpatialPolynomialTransformer,
    engineer_raw_features,
    get_icar_class,
)

SPATIAL_COORD_FEATURES = ['Latitude', 'Longitude', 'Spatial_Lat2', 'Spatial_Lon2', 'Spatial_Lat_Lon']
PHYSICAL_ONLY_FEATURES = [f for f in ALL_MODEL_FEATURES if f not in SPATIAL_COORD_FEATURES]


def haversine_matrix_km(coords1: np.ndarray, coords2: np.ndarray) -> np.ndarray:
    """Computes pairwise Haversine distance matrix (km) between (N1, 2) and (N2, 2) lat/lon arrays."""
    R = 6371.0
    lat1 = np.radians(coords1[:, 0])[:, None]
    lon1 = np.radians(coords1[:, 1])[:, None]
    lat2 = np.radians(coords2[:, 0])[None, :]
    lon2 = np.radians(coords2[:, 1])[None, :]
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2.0) ** 2
    return 2.0 * R * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


def compute_global_morans_i(residuals: np.ndarray, coords: np.ndarray, k_neighbors: int = 8) -> dict:
    """
    Computes Global Moran's I on spatial residuals using row-standardized k-nearest-neighbor
    inverse-distance weights (Cliff & Ord, 1981 randomization variance).
    """
    n = len(residuals)
    dist_mat = haversine_matrix_km(coords, coords)
    np.fill_diagonal(dist_mat, np.inf)

    W = np.zeros((n, n), dtype=float)
    for i in range(n):
        nn_idx = np.argsort(dist_mat[i])[:k_neighbors]
        # Inverse distance weights (epsilon 0.05 km handles coincident coordinates cleanly)
        W[i, nn_idx] = 1.0 / (dist_mat[i, nn_idx] + 0.05)

    # Row-standardize W and symmetrize slightly? Keep standard row-standardized W, compute S1, S2 from 0.5*(W+W.T)
    row_sums = W.sum(axis=1, keepdims=True)
    W = np.divide(W, row_sums, out=np.zeros_like(W), where=row_sums != 0)

    z = residuals - np.mean(residuals)
    denom = np.sum(z ** 2)
    if denom == 0:
        return {'Morans_I': 0.0, 'Expected_I': -1.0 / (n - 1), 'Z_Score': 0.0, 'p_value': 1.0}

    S0 = float(W.sum())
    num = float(z @ W @ z)
    I_val = (n / S0) * (num / denom)
    E_I = -1.0 / (n - 1)

    # Analytical randomization variance (Cliff & Ord)
    W_sym = W + W.T
    S1 = 0.5 * float(np.sum(W_sym ** 2))
    row_plus_col = W.sum(axis=1) + W.sum(axis=0)
    S2 = float(np.sum(row_plus_col ** 2))
    b2 = (n * float(np.sum(z ** 4))) / (denom ** 2)

    A = n * ((n ** 2 - 3 * n + 3) * S1 - n * S2 + 3 * (S0 ** 2))
    B = b2 * ((n ** 2 - n) * S1 - 2 * n * S2 + 6 * (S0 ** 2))
    C = (n - 1) * (n - 2) * (n - 3) * (S0 ** 2)
    var_I = (A - B) / C - (E_I ** 2)
    var_I = max(float(var_I), 1e-12)
    z_score = (I_val - E_I) / np.sqrt(var_I)
    p_val = float(2.0 * (1.0 - norm.cdf(abs(z_score))))

    return {
        'Morans_I': round(float(I_val), 4),
        'Expected_I': round(float(E_I), 4),
        'Z_Score': round(float(z_score), 3),
        'p_value': float(f"{p_val:.4e}"),
    }


def evaluate_cv_split(X_df: pd.DataFrame, y_t: np.ndarray, y_classes: np.ndarray,
                      cv_splitter, use_log: bool, groups=None, use_spatial_poly: bool = True):
    """Runs zero-leakage Dual-Head ExtraTrees evaluation on any CV splitter with strict in-fold spatial centering."""
    y_pred_cont = np.zeros_like(y_t, dtype=float)
    y_pred_cls = np.zeros_like(y_classes, dtype=int)
    split_iter = cv_splitter.split(X_df, y_t, groups=groups) if groups is not None else cv_splitter.split(X_df, y_t)

    for tr_idx, te_idx in split_iter:
        X_tr_raw, X_te_raw = X_df.iloc[tr_idx], X_df.iloc[te_idx]
        y_tr = y_t[tr_idx]
        y_cls_tr = y_classes[tr_idx]

        if use_spatial_poly:
            sp = ScorpanSpatialPolynomialTransformer(ALL_MODEL_FEATURES)
            X_tr_mat = sp.fit_transform(X_tr_raw)
            X_te_mat = sp.transform(X_te_raw)
        else:
            X_tr_mat = X_tr_raw.values
            X_te_mat = X_te_raw.values

        imp = SimpleImputer(strategy='median')
        scl = StandardScaler()
        X_tr_s = scl.fit_transform(imp.fit_transform(X_tr_mat))
        X_te_s = scl.transform(imp.transform(X_te_mat))

        y_tr_fit = np.log1p(y_tr) if use_log else y_tr
        reg = ExtraTreesRegressor(**UNIFIED_ET_REG_PARAMS)
        reg.fit(X_tr_s, y_tr_fit)
        p_cont = reg.predict(X_te_s)
        if use_log:
            p_cont = np.clip(np.expm1(p_cont), 0, None)
        y_pred_cont[te_idx] = p_cont

        clf = ExtraTreesClassifier(**UNIFIED_ET_CLF_PARAMS)
        clf.fit(X_tr_s, y_cls_tr)
        y_pred_cls[te_idx] = clf.predict(X_te_s)

    r2 = float(r2_score(y_t, y_pred_cont))
    r_val, _ = pearsonr(y_t, y_pred_cont)
    rmse = float(np.sqrt(mean_squared_error(y_t, y_pred_cont)))
    mae = float(mean_absolute_error(y_t, y_pred_cont))
    acc = float(accuracy_score(y_classes, y_pred_cls) * 100.0)
    safe = float(np.mean(np.abs(y_classes - y_pred_cls) <= 1) * 100.0)

    return {
        'y_pred_cont': y_pred_cont,
        'y_pred_cls': y_pred_cls,
        'R2': r2,
        'Pearson_r': float(r_val),
        'RMSE': rmse,
        'MAE': mae,
        'ICAR_Acc_%': acc,
        'Safe_Tier_%': safe,
    }


def run_spatial_block_cv():
    data_file = BASE_DIR / "02_Satellite_Covariates" / "ExtractDependencies" / "SPSR_Nellore_Final_Comprehensive_SCORPAN_Dataset.csv"
    results_dir = MODULE_DIR / "results"
    pedometric_csv_dir = MODULE_DIR / "pedometric_evaluation" / "results" / "csv"
    results_dir.mkdir(parents=True, exist_ok=True)
    pedometric_csv_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 85)
    print("MBU DIGITAL SOIL MAPPING: SPATIAL BLOCK CV, COORDINATE ABLATION, MORAN'S I & PAIRED T-TESTS")
    print("=" * 85)
    df_raw = pd.read_csv(data_file)
    print(f"[+] Loaded {len(df_raw)} samples across SPSR Nellore District.")

    df_proc = engineer_raw_features(df_raw, include_spatial_poly=False)
    X_42_no_poly = df_proc[BASE_42_NO_POLY_FEATURES].copy()
    X_40 = df_proc[[f for f in PHYSICAL_ONLY_FEATURES]].copy()
    targets = ['N', 'P', 'K', 'OC']
    units = {'N': 'kg/ha', 'P': 'kg/ha', 'K': 'kg/ha', 'OC': '%'}
    y = df_proc[targets].copy()

    coords = df_raw[['Latitude', 'Longitude']].values
    kmeans = KMeans(n_clusters=5, random_state=42, n_init=10)
    spatial_groups = kmeans.fit_predict(coords)

    # 1. Geographic Separation Distances between 5 Spatial Blocks
    print("\n[+] Spatial Geographic Clusters (K=5 Sectors):")
    centroids = []
    for g_id in range(5):
        mask = spatial_groups == g_id
        lat_c = coords[mask, 0].mean()
        lon_c = coords[mask, 1].mean()
        centroids.append([lat_c, lon_c])
        print(f"    - Cluster {g_id}: {mask.sum():3d} points | Centroid: ({lat_c:.4f}° N, {lon_c:.4f}° E)")
    centroids = np.array(centroids)

    dist_records = []
    for a in range(5):
        for b in range(a + 1, 5):
            c_a = coords[spatial_groups == a]
            c_b = coords[spatial_groups == b]
            d_mat = haversine_matrix_km(c_a, c_b)
            min_edge_km = float(d_mat.min())
            mean_pair_km = float(d_mat.mean())
            cent_km = float(haversine_matrix_km(centroids[a:a+1], centroids[b:b+1])[0, 0])
            dist_records.append({
                'Block_A': a,
                'Block_B': b,
                'Min_Boundary_Separation_km': round(min_edge_km, 3),
                'Centroid_Separation_km': round(cent_km, 2),
                'Mean_Pairwise_Distance_km': round(mean_pair_km, 2),
            })
    dist_df = pd.DataFrame(dist_records)
    dist_df.to_csv(results_dir / "spatial_block_distances_km.csv", index=False)
    dist_df.to_csv(pedometric_csv_dir / "spatial_block_distances_km.csv", index=False)
    print(f"[+] Minimum boundary separation across adjacent spatial blocks : {dist_df['Min_Boundary_Separation_km'].min():.3f} km")
    print(f"[+] Minimum centroid-to-centroid block separation              : {dist_df['Centroid_Separation_km'].min():.2f} km (max: {dist_df['Centroid_Separation_km'].max():.2f} km)")

    cv_random = KFold(n_splits=5, shuffle=True, random_state=42)
    cv_spatial = GroupKFold(n_splits=5)

    comparison_records = []
    ablation_records = []
    morans_records = []
    paired_ttest_records = []

    for t in targets:
        y_t = y[t].values
        y_classes = get_icar_class(t, y_t)
        use_log = t in ['P', 'K']

        # Full 45 features (with strict in-fold spatial centering): Random vs Spatial Block CV
        res_rand_45 = evaluate_cv_split(X_42_no_poly, y_t, y_classes, cv_random, use_log, use_spatial_poly=True)
        res_spat_45 = evaluate_cv_split(X_42_no_poly, y_t, y_classes, cv_spatial, use_log, groups=spatial_groups, use_spatial_poly=True)

        # 40 Physical-Only features (WITHOUT 5 spatial-position features)
        res_rand_40 = evaluate_cv_split(X_40, y_t, y_classes, cv_random, use_log, use_spatial_poly=False)
        res_spat_40 = evaluate_cv_split(X_40, y_t, y_classes, cv_spatial, use_log, groups=spatial_groups, use_spatial_poly=False)

        comparison_records.append({
            'Target': t,
            'Unit': units[t],
            'Samples': len(y_t),
            'Random_CV_R2': round(res_rand_45['R2'], 4),
            'Spatial_Block_CV_R2': round(res_spat_45['R2'], 4),
            'Spatial_R2_Penalty': round(res_rand_45['R2'] - res_spat_45['R2'], 4),
            'Random_CV_Pearson_r': round(res_rand_45['Pearson_r'], 4),
            'Spatial_Block_Pearson_r': round(res_spat_45['Pearson_r'], 4),
            'Random_CV_RMSE': round(res_rand_45['RMSE'], 3),
            'Spatial_Block_RMSE': round(res_spat_45['RMSE'], 3),
            'Random_CV_MAE': round(res_rand_45['MAE'], 3),
            'Spatial_Block_MAE': round(res_spat_45['MAE'], 3),
            'Random_ICAR_Class_Acc_%': round(res_rand_45['ICAR_Acc_%'], 2),
            'Spatial_ICAR_Class_Acc_%': round(res_spat_45['ICAR_Acc_%'], 2),
            'Random_Safe_Tier_Agree_%': round(res_rand_45['Safe_Tier_%'], 2),
            'Spatial_Safe_Tier_Agree_%': round(res_spat_45['Safe_Tier_%'], 2),
        })

        ablation_records.append({
            'Target': t,
            'Unit': units[t],
            'Random_R2_With_Coords_45': round(res_rand_45['R2'], 4),
            'Random_R2_No_Coords_40': round(res_rand_40['R2'], 4),
            'Random_Coord_Skill_Gain': round(res_rand_45['R2'] - res_rand_40['R2'], 4),
            'Spatial_R2_With_Coords_45': round(res_spat_45['R2'], 4),
            'Spatial_R2_No_Coords_40': round(res_spat_40['R2'], 4),
            'Spatial_Coord_Delta_R2': round(res_spat_45['R2'] - res_spat_40['R2'], 4),
            'Spatial_RMSE_With_Coords_45': round(res_spat_45['RMSE'], 3),
            'Spatial_RMSE_No_Coords_40': round(res_spat_40['RMSE'], 3),
            'Spatial_ICAR_Acc_With_45': round(res_spat_45['ICAR_Acc_%'], 2),
            'Spatial_ICAR_Acc_No_40': round(res_spat_40['ICAR_Acc_%'], 2),
        })

        # Global Moran's I on Validation Residuals
        for scope_label, y_pred_vec in [
            ('Random 5-Fold CV (45 Features)', res_rand_45['y_pred_cont']),
            ('Spatial-Block 5-Fold CV (45 Features)', res_spat_45['y_pred_cont']),
            ('Spatial-Block 5-Fold CV (40 Physical-Only)', res_spat_40['y_pred_cont']),
        ]:
            resids = y_t - y_pred_vec
            mi = compute_global_morans_i(resids, coords, k_neighbors=8)
            morans_records.append({
                'Target': t,
                'Unit': units[t],
                'Validation_Scope': scope_label,
                **mi,
            })

        # Paired t-tests across 5 Spatial CV fold RMSEs (ExtraTrees vs RF, Ridge, PLSR) with strict in-fold spatial centering
        fold_rmses = {'ExtraTrees': [], 'Random Forest': [], 'Ridge': [], 'PLSR': []}
        for tr_idx, te_idx in cv_spatial.split(X_42_no_poly, y_t, groups=spatial_groups):
            X_tr_raw, X_te_raw = X_42_no_poly.iloc[tr_idx], X_42_no_poly.iloc[te_idx]
            y_tr, y_te = y_t[tr_idx], y_t[te_idx]

            sp = ScorpanSpatialPolynomialTransformer(ALL_MODEL_FEATURES)
            X_tr_mat = sp.fit_transform(X_tr_raw)
            X_te_mat = sp.transform(X_te_raw)

            imp = SimpleImputer(strategy='median')
            scl = StandardScaler()
            X_tr_s = scl.fit_transform(imp.fit_transform(X_tr_mat))
            X_te_s = scl.transform(imp.transform(X_te_mat))
            y_tr_fit = np.log1p(y_tr) if use_log else y_tr

            bench_models = {
                'ExtraTrees': ExtraTreesRegressor(**UNIFIED_ET_REG_PARAMS),
                'Random Forest': RandomForestRegressor(n_estimators=350, max_depth=12, random_state=42, n_jobs=-1),
                'Ridge': RidgeCV(alphas=np.logspace(-3, 3, 20), cv=3),
                'PLSR': PLSRegression(n_components=8),
            }
            for m_name, m_est in bench_models.items():
                m_est.fit(X_tr_s, y_tr_fit)
                p = m_est.predict(X_te_s)
                if m_name == 'PLSR' and p.ndim > 1:
                    p = p.ravel()
                if use_log:
                    p = np.clip(np.expm1(p), 0, None)
                fold_rmses[m_name].append(float(np.sqrt(mean_squared_error(y_te, p))))

        et_rmses = np.array(fold_rmses['ExtraTrees'])
        for base_name in ['Random Forest', 'Ridge', 'PLSR']:
            base_rmses = np.array(fold_rmses[base_name])
            t_stat, p_val = ttest_rel(et_rmses, base_rmses)
            diff_mean = float(np.mean(et_rmses - base_rmses))
            paired_ttest_records.append({
                'Target': t,
                'Unit': units[t],
                'Comparison': f'ExtraTrees vs {base_name}',
                'ExtraTrees_Mean_Spatial_RMSE': round(float(np.mean(et_rmses)), 3),
                'Baseline_Mean_Spatial_RMSE': round(float(np.mean(base_rmses)), 3),
                'Mean_RMSE_Diff_ET_minus_Base': round(diff_mean, 3),
                't_statistic': round(float(t_stat), 4),
                'p_value': round(float(p_val), 5),
                'Significant_alpha_0.05': bool(p_val < 0.05),
                'ET_Fold_RMSEs': str([round(v, 2) for v in et_rmses]),
                'Base_Fold_RMSEs': str([round(v, 2) for v in base_rmses]),
            })

    # Export all 4 CSVs to both directories
    for fname, df_out in [
        ("spatial_block_cv_metrics.csv", pd.DataFrame(comparison_records)),
        ("spatial_coordinate_ablation.csv", pd.DataFrame(ablation_records)),
        ("morans_i_spatial_residuals.csv", pd.DataFrame(morans_records)),
        ("spatial_block_paired_ttest.csv", pd.DataFrame(paired_ttest_records)),
    ]:
        df_out.to_csv(results_dir / fname, index=False)
        df_out.to_csv(pedometric_csv_dir / fname, index=False)

    print("\n" + "=" * 85)
    print("RESULTS: SPATIAL COORDINATE ABLATION (45 WITH COORDS vs. 40 PHYSICAL-ONLY)")
    print("=" * 85)
    print(pd.DataFrame(ablation_records).to_string(index=False))

    print("\n" + "=" * 85)
    print("RESULTS: MORAN'S I SPATIAL AUTOCORRELATION ON VALIDATION RESIDUALS")
    print("=" * 85)
    print(pd.DataFrame(morans_records).to_string(index=False))

    print("\n" + "=" * 85)
    print("RESULTS: PAIRED T-TESTS ACROSS 5 SPATIAL CV FOLD RMSEs")
    print("=" * 85)
    print(pd.DataFrame(paired_ttest_records)[['Target', 'Comparison', 'ExtraTrees_Mean_Spatial_RMSE',
                                              'Baseline_Mean_Spatial_RMSE', 't_statistic', 'p_value',
                                              'Significant_alpha_0.05']].to_string(index=False))


if __name__ == '__main__':
    run_spatial_block_cv()
