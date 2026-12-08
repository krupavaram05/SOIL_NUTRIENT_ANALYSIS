#!/usr/bin/env python3
"""
================================================================================
FINAL YEAR PROJECT: DIGITAL SOIL NUTRIENT MAPPING USING REMOTE SENSING (MBU)
MODULE: ZERO-LEAKAGE FEATURE SELECTION, MULTICOLLINEARITY (VIF/|r|), RFE & 6-TIER ABLATION
================================================================================
Implements peer-reviewed safeguards (Wadoux et al., 2020; Zayani et al.; Suleymanov et al.):
  1. Multicollinearity Screening across all 45 SCORPAN features:
     - Computes Variance Inflation Factor (VIF) & flags VIF > 5
     - Computes pairwise Pearson |r| & flags |r| > 0.85
     - Benchmarks Extra-Trees, Ridge, and PLSR before vs. after strictly in-fold
       collinearity pruning (zero leakage).
  2. Strict Zero-Leakage In-Fold Feature Selection:
     - SimpleImputer, StandardScaler, PCA (95% variance), RFE, RF-MDI, and TreeSHAP
       executed strictly inside each 5-fold CV training partition.
  3. 6-Tier Zayani Incremental Ablation over the full 45-feature catalog:
     - Bands (12) -> +Indices (20) -> +Topography (27) -> +Climate (34)
       -> +Texture/Space (39) -> +Engineered Interactions & Polynomials (45).
================================================================================
"""

import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestRegressor, ExtraTreesRegressor
from sklearn.linear_model import RidgeCV, LinearRegression
from sklearn.cross_decomposition import PLSRegression
from sklearn.feature_selection import RFE
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import KFold
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
from sklearn.inspection import permutation_importance
try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False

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
    CATEGORIZED_FEATURES,
    UNIFIED_ET_REG_PARAMS,
)

plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
plt.rcParams['font.sans-serif'] = 'Arial'


def compute_vif_table(X_df: pd.DataFrame) -> pd.DataFrame:
    """Computes exact Variance Inflation Factor (VIF = 1 / (1 - R^2_j)) for every feature."""
    cols = X_df.columns.tolist()
    X_vals = X_df.values
    records = []
    for i, col in enumerate(cols):
        y_j = X_vals[:, i]
        X_other = np.delete(X_vals, i, axis=1)
        lr = LinearRegression()
        lr.fit(X_other, y_j)
        r2_j = lr.score(X_other, y_j)
        if r2_j >= 0.999999:
            vif_val = float('inf')
        else:
            vif_val = float(1.0 / (1.0 - r2_j))
        records.append({
            'Feature': col,
            'R2_against_Others': round(float(r2_j), 6),
            'VIF': round(vif_val, 2) if np.isfinite(vif_val) else float('inf'),
            'Exceeds_VIF_5': bool(vif_val > 5.0),
            'Exceeds_VIF_10': bool(vif_val > 10.0),
        })
    return pd.DataFrame(records).sort_values(by='VIF', ascending=False).reset_index(drop=True)


def prune_collinear_features_train_only(X_train_df: pd.DataFrame,
                                        corr_thresh: float = 0.85,
                                        vif_thresh: float = 5.0) -> list:
    """
    Deterministic greedy collinearity pruning fitted strictly on training fold data:
      1. Iteratively drop one variable from pairs exceeding |r| > 0.85 (dropping the one with higher mean |r|).
      2. Iteratively drop the highest-VIF variable until max(VIF) <= 5.0 (or <= 5 features remain).
    """
    cols = list(X_train_df.columns)

    # Step 1: Pairwise |r| > corr_thresh
    while len(cols) > 5:
        corr = X_train_df[cols].corr().abs()
        corr_vals = corr.to_numpy(copy=True)
        np.fill_diagonal(corr_vals, 0.0)
        max_r = corr_vals.max()
        if max_r <= corr_thresh:
            break
        i, j = np.unravel_index(np.argmax(corr_vals), corr_vals.shape)
        c1, c2 = cols[i], cols[j]
        # Drop the feature with larger average correlation to remaining features
        mean_r1 = float(corr_vals[i].mean())
        mean_r2 = float(corr_vals[j].mean())
        drop_col = c1 if mean_r1 >= mean_r2 else c2
        cols.remove(drop_col)

    # Step 2: Iterative VIF > vif_thresh
    while len(cols) > 5:
        vif_df = compute_vif_table(X_train_df[cols])
        top_feat = vif_df.iloc[0]['Feature']
        top_vif = vif_df.iloc[0]['VIF']
        if top_vif <= vif_thresh:
            break
        cols.remove(top_feat)

    return cols


class SoilFeatureSelector:
    def __init__(self, data_dir: Path = None, output_dir: Path = None):
        self.data_dir = Path(data_dir) if data_dir else MODULE_DIR
        self.output_dir = Path(output_dir) if output_dir else (MODULE_DIR / "selection_results")
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.X_raw = None
        self.y = None
        self.targets = ['N', 'P', 'K', 'OC']

    def load_prepared_data(self):
        """Loads unscaled 45-feature matrix X_raw_45_features.csv and y_targets.csv."""
        print("[*] Loading unscaled 45-feature SCORPAN dataset for zero-leakage analysis...")
        x_raw_path = self.data_dir / "X_raw_45_features.csv"
        y_path = self.data_dir / "y_targets.csv"
        if not x_raw_path.exists():
            raise FileNotFoundError(f"Missing {x_raw_path}. Run feature_engineering.py first.")

        self.X_raw = pd.read_csv(x_raw_path)
        self.y = pd.read_csv(y_path)
        assert self.X_raw.shape[1] == 45, f"Expected 45 features, found {self.X_raw.shape[1]}"
        print(f"[+] Loaded X_raw: {self.X_raw.shape[0]} samples x {self.X_raw.shape[1]} features")

    # -------------------------------------------------------------------------
    # 1. MULTICOLLINEARITY SCREENING (VIF & |r| > 0.85) + PRUNING BENCHMARK
    # -------------------------------------------------------------------------
    def run_multicollinearity_screening(self):
        print("\n" + "=" * 75)
        print("MULTICOLLINEARITY SCREENING (45 SCORPAN FEATURES): VIF > 5 & |r| > 0.85")
        print("=" * 75)

        imp = SimpleImputer(strategy='median')
        scl = StandardScaler()
        X_diag = pd.DataFrame(scl.fit_transform(imp.fit_transform(self.X_raw)), columns=self.X_raw.columns)

        # Pairwise |r| > 0.85
        corr = X_diag.corr()
        high_pairs = []
        cols = list(X_diag.columns)
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                r_val = float(corr.iloc[i, j])
                if abs(r_val) > 0.85:
                    high_pairs.append({
                        'Feature_1': cols[i],
                        'Feature_2': cols[j],
                        'Pearson_r': round(r_val, 4),
                        'Abs_r': round(abs(r_val), 4)
                    })
        pairs_df = pd.DataFrame(high_pairs).sort_values(by='Abs_r', ascending=False).reset_index(drop=True)
        pairs_csv = self.output_dir / "collinear_pairs_gt_085.csv"
        pairs_df.to_csv(pairs_csv, index=False)

        # VIF across all 45 features
        vif_df = compute_vif_table(X_diag)
        vif_csv = self.output_dir / "vif_multicollinearity_45_features.csv"
        vif_df.to_csv(vif_csv, index=False)

        n_vif5 = int(vif_df['Exceeds_VIF_5'].sum())
        n_vif10 = int(vif_df['Exceeds_VIF_10'].sum())
        print(f"[+] Features exceeding VIF > 5  : {n_vif5} / 45")
        print(f"[+] Features exceeding VIF > 10 : {n_vif10} / 45")
        print(f"[+] Feature pairs with |r| > 0.85: {len(pairs_df)}")
        print(f"[+] Saved VIF table -> {vif_csv.name} | Collinear pairs -> {pairs_csv.name}")

        # Before vs. After Collinearity Pruning Benchmark (Strictly In-Fold Zero Leakage)
        print("\n[*] Benchmarking Extra-Trees, Ridge, and PLSR: All 45 Features vs. In-Fold Pruned (|r|<=0.85, VIF<=5)...")
        kf = KFold(n_splits=5, shuffle=True, random_state=42)
        bench_records = []

        for target in self.targets:
            y_raw = self.y[target].values
            use_log = target in ['P', 'K']

            preds_before = {'ExtraTrees': np.zeros(len(y_raw)), 'Ridge': np.zeros(len(y_raw)), 'PLSR': np.zeros(len(y_raw))}
            preds_after = {'ExtraTrees': np.zeros(len(y_raw)), 'Ridge': np.zeros(len(y_raw)), 'PLSR': np.zeros(len(y_raw))}
            pruned_counts = []

            for tr_idx, te_idx in kf.split(self.X_raw):
                X_tr_raw, X_te_raw = self.X_raw.iloc[tr_idx], self.X_raw.iloc[te_idx]
                y_tr = np.log1p(y_raw[tr_idx]) if use_log else y_raw[tr_idx]

                imp_f = SimpleImputer(strategy='median')
                scl_f = StandardScaler()
                X_tr_s = pd.DataFrame(scl_f.fit_transform(imp_f.fit_transform(X_tr_raw)), columns=self.X_raw.columns)
                X_te_s = pd.DataFrame(scl_f.transform(imp_f.transform(X_te_raw)), columns=self.X_raw.columns)

                # In-fold collinearity pruning (strictly on training fold)
                kept_cols = prune_collinear_features_train_only(X_tr_s, corr_thresh=0.85, vif_thresh=5.0)
                pruned_counts.append(len(kept_cols))

                for setting_label, col_subset, store in [
                    ('Before', list(self.X_raw.columns), preds_before),
                    ('After', kept_cols, preds_after),
                ]:
                    X_tr_sub = X_tr_s[col_subset].values
                    X_te_sub = X_te_s[col_subset].values

                    et = ExtraTreesRegressor(**UNIFIED_ET_REG_PARAMS)
                    et.fit(X_tr_sub, y_tr)
                    p_et = et.predict(X_te_sub)

                    ridge = RidgeCV(alphas=np.logspace(-3, 3, 20), cv=3)
                    ridge.fit(X_tr_sub, y_tr)
                    p_rd = ridge.predict(X_te_sub)

                    pls = PLSRegression(n_components=min(8, len(col_subset)))
                    pls.fit(X_tr_sub, y_tr)
                    p_pl = pls.predict(X_te_sub).ravel()

                    for m_name, p_arr in [('ExtraTrees', p_et), ('Ridge', p_rd), ('PLSR', p_pl)]:
                        if use_log:
                            p_arr = np.clip(np.expm1(p_arr), 0, None)
                        store[m_name][te_idx] = p_arr

            avg_kept = round(float(np.mean(pruned_counts)), 1)
            for m_name in ['ExtraTrees', 'Ridge', 'PLSR']:
                r2_b = r2_score(y_raw, preds_before[m_name])
                rmse_b = np.sqrt(mean_squared_error(y_raw, preds_before[m_name]))
                mae_b = mean_absolute_error(y_raw, preds_before[m_name])

                r2_a = r2_score(y_raw, preds_after[m_name])
                rmse_a = np.sqrt(mean_squared_error(y_raw, preds_after[m_name]))
                mae_a = mean_absolute_error(y_raw, preds_after[m_name])

                bench_records.append({
                    'Target': target,
                    'Model': m_name,
                    'Before_Features': 45,
                    'Before_R2': round(float(r2_b), 4),
                    'Before_RMSE': round(float(rmse_b), 3),
                    'Before_MAE': round(float(mae_b), 3),
                    'After_Avg_Pruned_Features': avg_kept,
                    'After_R2': round(float(r2_a), 4),
                    'After_RMSE': round(float(rmse_a), 3),
                    'After_MAE': round(float(mae_a), 3),
                    'Delta_R2_After_Minus_Before': round(float(r2_a - r2_b), 4),
                })
                print(f" [+] {target:<3} | {m_name:<10} | 45-Feat R2={r2_b:6.4f} (RMSE={rmse_b:6.2f}) -> "
                      f"Pruned (~{avg_kept:.0f} feat) R2={r2_a:6.4f} (RMSE={rmse_a:6.2f}) | dR2={r2_a - r2_b:+.4f}")

        bench_df = pd.DataFrame(bench_records)
        bench_csv = self.output_dir / "collinearity_pruning_benchmark.csv"
        bench_df.to_csv(bench_csv, index=False)
        print(f"[+] Saved Collinearity Pruning Benchmark -> {bench_csv.name}")
        return vif_df, pairs_df, bench_df

    # -------------------------------------------------------------------------
    # 2. IN-FOLD FEATURE IMPORTANCE (RF-MDI + TreeSHAP) & RFE + 3-PARADIGM BENCHMARK
    # -------------------------------------------------------------------------
    def run_infold_selection_and_comparison(self, target: str = 'OC', top_n: int = 15, top_k: int = 10):
        print(f"\n" + "=" * 75)
        print(f"[*] IN-FOLD ZERO-LEAKAGE SELECTION (RF-MDI, TreeSHAP, RFE, PCA) FOR TARGET: {target}")
        print("=" * 75)

        y_raw = self.y[target].values
        use_log = target in ['P', 'K']
        kf = KFold(n_splits=5, shuffle=True, random_state=42)
        feat_cols = list(self.X_raw.columns)

        fold_importances = []
        fold_rfe_ranks = []
        fold_perm_importances = []
        oof_shap_vals = np.zeros((len(self.X_raw), len(feat_cols))) if HAS_SHAP else None
        oof_X_te_s = np.zeros((len(self.X_raw), len(feat_cols)))

        preds_all = np.zeros(len(y_raw))
        preds_pca = np.zeros(len(y_raw))
        preds_cons = np.zeros(len(y_raw))
        pca_dims = []
        cons_counts = []

        for fold_num, (tr_idx, te_idx) in enumerate(kf.split(self.X_raw), start=1):
            X_tr_raw, X_te_raw = self.X_raw.iloc[tr_idx], self.X_raw.iloc[te_idx]
            y_tr_fit = np.log1p(y_raw[tr_idx]) if use_log else y_raw[tr_idx]
            y_te_fit = np.log1p(y_raw[te_idx]) if use_log else y_raw[te_idx]

            imp_f = SimpleImputer(strategy='median')
            scl_f = StandardScaler()
            X_tr_s = pd.DataFrame(scl_f.fit_transform(imp_f.fit_transform(X_tr_raw)), columns=feat_cols)
            X_te_s = pd.DataFrame(scl_f.transform(imp_f.transform(X_te_raw)), columns=feat_cols)
            oof_X_te_s[te_idx] = X_te_s.values

            # In-fold RF MDI + TreeSHAP / Permutation Importance (strictly fitted on training fold!)
            rf_sel = RandomForestRegressor(n_estimators=200, max_depth=12, random_state=42, n_jobs=1)
            rf_sel.fit(X_tr_s, y_tr_fit)
            fold_importances.append(rf_sel.feature_importances_)

            if HAS_SHAP:
                explainer = shap.TreeExplainer(rf_sel)
                oof_shap_vals[te_idx] = explainer.shap_values(X_te_s)
            else:
                perm_res = permutation_importance(rf_sel, X_te_s, y_te_fit, n_repeats=5, random_state=42, n_jobs=1)
                fold_perm_importances.append(perm_res.importances_mean)

            # In-fold RFE (strictly fitted on training fold!)
            rfe_est = RandomForestRegressor(n_estimators=80, max_depth=10, random_state=42, n_jobs=1)
            rfe_sel = RFE(estimator=rfe_est, n_features_to_select=1, step=2)
            rfe_sel.fit(X_tr_s, y_tr_fit)
            fold_rfe_ranks.append(rfe_sel.ranking_)

            # Consensus subset strictly from this training fold
            top_rf_fold = set(pd.Series(rf_sel.feature_importances_, index=feat_cols).nlargest(top_k).index)
            top_rfe_fold = set(pd.Series(rfe_sel.ranking_, index=feat_cols).nsmallest(top_k).index)
            cons_fold = sorted(list(top_rf_fold.intersection(top_rfe_fold)))
            if len(cons_fold) < 6:
                cons_fold = sorted(list(top_rf_fold.union(top_rfe_fold)))[:top_k]
            cons_counts.append(len(cons_fold))

            # Paradigm 1: All 45 Features
            m1 = ExtraTreesRegressor(**UNIFIED_ET_REG_PARAMS)
            m1.fit(X_tr_s.values, y_tr_fit)
            p1 = m1.predict(X_te_s.values)

            # Paradigm 2: In-fold PCA (95% variance fitted strictly on training fold)
            pca_f = PCA(n_components=0.95, random_state=42)
            X_tr_pca = pca_f.fit_transform(X_tr_s.values)
            X_te_pca = pca_f.transform(X_te_s.values)
            pca_dims.append(pca_f.n_components_)
            m2 = ExtraTreesRegressor(**UNIFIED_ET_REG_PARAMS)
            m2.fit(X_tr_pca, y_tr_fit)
            p2 = m2.predict(X_te_pca)

            # Paradigm 3: In-fold Consensus Subset
            m3 = ExtraTreesRegressor(**UNIFIED_ET_REG_PARAMS)
            m3.fit(X_tr_s[cons_fold].values, y_tr_fit)
            p3 = m3.predict(X_te_s[cons_fold].values)

            if use_log:
                p1 = np.clip(np.expm1(p1), 0, None)
                p2 = np.clip(np.expm1(p2), 0, None)
                p3 = np.clip(np.expm1(p3), 0, None)

            preds_all[te_idx] = p1
            preds_pca[te_idx] = p2
            preds_cons[te_idx] = p3

        # Aggregate cross-validated MDI importances & RFE ranks
        mean_imp = pd.Series(np.mean(fold_importances, axis=0), index=feat_cols).sort_values(ascending=False)
        mean_imp.to_csv(self.output_dir / f"rf_importance_{target}.csv", header=["Mean_Fold_Importance"])

        mean_rfe = pd.DataFrame({
            'Feature': feat_cols,
            'Mean_Fold_RFE_Rank': np.round(np.mean(fold_rfe_ranks, axis=0), 2)
        }).sort_values(by='Mean_Fold_RFE_Rank').reset_index(drop=True)
        mean_rfe.to_csv(self.output_dir / f"rfe_ranking_{target}.csv", index=False)

        # Plot Top N Fold-Averaged Importances
        plt.figure(figsize=(10, 6), dpi=300)
        top_imp = mean_imp.head(top_n).sort_values(ascending=True)
        colors = plt.cm.viridis(np.linspace(0.3, 0.85, len(top_imp)))
        top_imp.plot(kind='barh', color=colors, edgecolor='#333333', linewidth=0.6)
        plt.title(f'Cross-Validated RF Feature Importance (In-Fold Zero-Leakage) — Target: {target}',
                  fontsize=12, fontweight='bold', pad=12)
        plt.xlabel('Mean Fold Impurity Importance (MDI)', fontsize=10, fontweight='bold')
        plt.tight_layout()
        plt.savefig(self.output_dir / f"rf_importance_plot_{target}.png")
        plt.close()

        # Plot Out-of-Fold TreeSHAP or Permutation Importance summary
        plt.figure(figsize=(11, 7), dpi=300)
        if HAS_SHAP:
            oof_X_df = pd.DataFrame(oof_X_te_s, columns=feat_cols)
            shap.summary_plot(oof_shap_vals, oof_X_df, max_display=top_n, show=False)
            plt.title(f'Out-of-Fold TreeSHAP Summary (Zero-Leakage) — Target: {target}',
                      fontsize=12, fontweight='bold', pad=15)
        else:
            mean_perm = pd.Series(np.mean(fold_perm_importances, axis=0), index=feat_cols).sort_values(ascending=False)
            mean_perm.to_csv(self.output_dir / f"oof_permutation_importance_{target}.csv", header=["Mean_OOF_Perm_Importance"])
            top_perm = mean_perm.head(top_n).sort_values(ascending=True)
            top_perm.plot(kind='barh', color='#2b5c8f', edgecolor='#333333', linewidth=0.6)
            plt.title(f'Out-of-Fold Permutation Attribution (Zero-Leakage) — Target: {target}',
                      fontsize=12, fontweight='bold', pad=15)
            plt.xlabel('Mean Validation R² Drop on Permutation', fontsize=10, fontweight='bold')
        plt.tight_layout()
        plt.savefig(self.output_dir / f"shap_summary_{target}.png")
        plt.close()

        # Compile 3-Paradigm Comparison
        comp_rows = []
        for label, preds, dim_val in [
            ("1. All Features (45 SCORPAN)", preds_all, 45),
            (f"2. PCA Components (95% Var, in-fold)", preds_pca, round(float(np.mean(pca_dims)), 1)),
            (f"3. In-Fold Consensus Subset (RF ∩ RFE)", preds_cons, round(float(np.mean(cons_counts)), 1)),
        ]:
            r2 = r2_score(y_raw, preds)
            rmse = float(np.sqrt(mean_squared_error(y_raw, preds)))
            mae = float(mean_absolute_error(y_raw, preds))
            comp_rows.append({
                'Target': target,
                'Feature Strategy': label,
                'Input Dimensions': dim_val,
                'CV R² Score': round(float(r2), 4),
                'RMSE': round(rmse, 4),
                'MAE': round(mae, 4),
            })
            print(f" [+] {label:<38}: Dim={dim_val:<4} | R2={r2:6.4f} | RMSE={rmse:7.3f} | MAE={mae:7.3f}")

        comp_df = pd.DataFrame(comp_rows)
        comp_df.to_csv(self.output_dir / f"three_paradigm_comparison_{target}.csv", index=False)
        return comp_df

    # -------------------------------------------------------------------------
    # 3. 6-TIER ZAYANI INCREMENTAL ABLATION (12 -> 20 -> 27 -> 34 -> 39 -> 45)
    # -------------------------------------------------------------------------
    def run_zayani_incremental_ablation(self, target: str = 'OC') -> pd.DataFrame:
        print(f"\n[*] Running 6-Tier Incremental Ablation (12->20->27->34->39->45) for Target: {target}...")
        bands = CATEGORIZED_FEATURES["Sentinel-2 Multispectral Bands (12)"]
        indices = CATEGORIZED_FEATURES["Remote Sensing Spectral Indices (8)"]
        topo = CATEGORIZED_FEATURES["Topographic / Geomorphometric (7)"]
        climate = CATEGORIZED_FEATURES["Climatic / Environmental (7)"]
        texture = CATEGORIZED_FEATURES["Soil Texture & Spatial Coordinates (5)"]
        engineered = (
            CATEGORIZED_FEATURES["Physical Domain Interactions (3)"]
            + CATEGORIZED_FEATURES["Spatial Trend Geomorphometry (3)"]
        )

        tiers = {
            "1. Sentinel-2 Bands (12)": bands,
            "2. + Spectral Indices (20)": bands + indices,
            "3. + Topography (27)": bands + indices + topo,
            "4. + Climate (34)": bands + indices + topo + climate,
            "5. + Texture & Space (39)": bands + indices + topo + climate + texture,
            "6. + Engineered Terms (45)": bands + indices + topo + climate + texture + engineered,
        }

        y_raw = self.y[target].values
        use_log = target in ['P', 'K']
        kf = KFold(n_splits=5, shuffle=True, random_state=42)
        results = []

        for tier_name, feature_subset in tiers.items():
            preds = np.zeros(len(y_raw))
            for tr_idx, te_idx in kf.split(self.X_raw):
                X_tr = self.X_raw.iloc[tr_idx][feature_subset]
                X_te = self.X_raw.iloc[te_idx][feature_subset]
                y_tr = np.log1p(y_raw[tr_idx]) if use_log else y_raw[tr_idx]

                pipe = Pipeline([
                    ('imputer', SimpleImputer(strategy='median')),
                    ('scaler', StandardScaler()),
                    ('regressor', ExtraTreesRegressor(**UNIFIED_ET_REG_PARAMS))
                ])
                pipe.fit(X_tr, y_tr)
                p = pipe.predict(X_te)
                if use_log:
                    p = np.clip(np.expm1(p), 0, None)
                preds[te_idx] = p

            r2 = r2_score(y_raw, preds)
            rmse = float(np.sqrt(mean_squared_error(y_raw, preds)))
            mae = float(mean_absolute_error(y_raw, preds))
            results.append({
                'Target': target,
                'Stage': tier_name,
                'Num_Features': len(feature_subset),
                'R2_Score': round(float(r2), 4),
                'RMSE': round(rmse, 4),
                'MAE': round(mae, 4),
            })
            print(f"    {tier_name:<28}: R2 = {r2:6.4f} | RMSE = {rmse:7.3f} | MAE = {mae:7.3f}")

        ablation_df = pd.DataFrame(results)
        ablation_df.to_csv(self.output_dir / f"zayani_ablation_results_{target}.csv", index=False)

        # Plot 6-Tier Curve
        fig, ax1 = plt.subplots(figsize=(10, 5), dpi=300)
        x_idx = range(len(ablation_df))
        ax1.plot(x_idx, ablation_df['R2_Score'], color='#1f77b4', marker='o', linewidth=2.5, label='CV R²')
        ax1.set_xticks(x_idx)
        ax1.set_xticklabels(ablation_df['Stage'], rotation=20, ha='right')
        ax1.set_ylabel('Cross-Validated R² Score', color='#1f77b4', fontweight='bold')
        ax1.grid(True, linestyle='--', alpha=0.5)

        ax2 = ax1.twinx()
        ax2.plot(x_idx, ablation_df['RMSE'], color='#d62728', marker='s', linestyle='--', linewidth=2.2, label='RMSE')
        ax2.set_ylabel('RMSE', color='#d62728', fontweight='bold')

        plt.title(f'6-Tier Incremental SCORPAN Ablation (Zero-Leakage 5-Fold CV) — Target: {target}',
                  fontsize=12, fontweight='bold', pad=14)
        plt.tight_layout()
        plt.savefig(self.output_dir / f"zayani_ablation_curve_{target}.png")
        plt.close()
        return ablation_df


def main():
    print("=" * 80)
    print("STARTING ZERO-LEAKAGE FEATURE SELECTION, VIF SCREENING & 6-TIER ABLATION")
    print("=" * 80)

    selector = SoilFeatureSelector()
    selector.load_prepared_data()

    # 1. Multicollinearity Screening (VIF & |r| > 0.85) + Pruning Benchmark
    selector.run_multicollinearity_screening()

    # 2. In-Fold Selection + 6-Tier Incremental Ablation across all 4 targets
    master_comp = []
    master_ablation = []
    for target in ['N', 'P', 'K', 'OC']:
        comp_df = selector.run_infold_selection_and_comparison(target=target, top_n=15, top_k=10)
        abl_df = selector.run_zayani_incremental_ablation(target=target)
        master_comp.append(comp_df)
        master_ablation.append(abl_df)

    master_df = pd.concat(master_comp, ignore_index=True)
    master_df.to_csv(selector.output_dir / "master_comparison_all_nutrients.csv", index=False)

    ablation_master = pd.concat(master_ablation, ignore_index=True)
    ablation_master.to_csv(selector.output_dir / "zayani_ablation_master_45_features.csv", index=False)
    print("\n" + "=" * 80)
    print("ALL ZERO-LEAKAGE FEATURE SELECTION, VIF & ABLATION ANALYSES COMPLETE!")
    print("=" * 80)


if __name__ == "__main__":
    main()
