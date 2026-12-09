"""
================================================================================
FINAL YEAR PROJECT: DIGITAL SOIL NUTRIENT MAPPING USING REMOTE SENSING (MBU)
MODULE: DUAL-HEAD HIGH-ACCURACY PRODUCTION MODELS (REGRESSION + CLASSIFICATION)
================================================================================
Trains dual-head ExtraTrees production models on SCORPAN + Domain + Spatial features:
  1. Continuous Regressors (ExtraTreesRegressor):
     - Predicts continuous N, P, K (kg/ha) and OC (%)
  2. Dedicated ICAR Classifiers (ExtraTreesClassifier):
     - Predicts official ICAR Soil Health Card fertility classes (Low / Medium / High)
     - Outputs class probabilities and model confidence scores
Total Derived Features: 45 (Derived automatically from standard 39 SCORPAN inputs)
================================================================================
"""

import sys
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.ensemble import ExtraTreesRegressor, ExtraTreesClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import KFold, cross_val_predict, GridSearchCV
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error, accuracy_score
from scipy.stats import pearsonr

if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# ==============================================================================
# UNIFIED CANONICAL HYPERPARAMETERS (Shared identically across CV, Spatial CV & Production)
# ==============================================================================
UNIFIED_ET_REG_PARAMS = {
    'n_estimators': 400,
    'max_depth': 16,
    'min_samples_leaf': 2,
    'max_features': 0.65,
    'random_state': 42,
    'n_jobs': -1,
}

UNIFIED_ET_CLF_PARAMS = {
    'n_estimators': 350,
    'max_depth': 14,
    'min_samples_leaf': 2,
    'max_features': 0.65,
    'class_weight': 'balanced',
    'random_state': 42,
    'n_jobs': -1,
}


CATEGORIZED_FEATURES = {
    "Sentinel-2 Multispectral Bands (12)": [
        'B1', 'B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'B8', 'B8A', 'B9', 'B11', 'B12'
    ],
    "Remote Sensing Spectral Indices (8)": [
        'NDVI', 'NDRE', 'EVI', 'SAVI', 'Cumulative_Integral_NDVI', 'BSI', 'Clay_Ratio', 'OC_Index'
    ],
    "Topographic / Geomorphometric (7)": [
        'Elevation_m', 'Slope_deg', 'Hillshade', 'TWI', 'Terrain_Curvature', 'Aspect_Sin', 'Aspect_Cos'
    ],
    "Climatic / Environmental (7)": [
        'Soil_Moisture_0_7cm', 'Soil_Temp_0_7cm_K', 'LST_K', 'Precipitation_Mean_m', 'PET_mm', 'Aridity_Index', 'VPD_kpa'
    ],
    "Soil Texture & Spatial Coordinates (5)": [
        'Clay_Fraction_g_kg', 'Sand_Fraction_g_kg', 'Silt_Fraction_g_kg', 'Latitude', 'Longitude'
    ],
    "Physical Domain Interactions (3)": [
        'Clay_x_Moisture', 'Temp_x_VPD', 'BSI_div_NDVI'
    ],
    "Spatial Trend Geomorphometry (3)": [
        'Spatial_Lat2', 'Spatial_Lon2', 'Spatial_Lat_Lon'
    ]
}

# Flat list of all 45 model features in order
ALL_MODEL_FEATURES = []
for feats in CATEGORIZED_FEATURES.values():
    ALL_MODEL_FEATURES.extend(feats)

# 42 features prior to training-fold spatial polynomial centering
BASE_42_NO_POLY_FEATURES = [
    f for f in ALL_MODEL_FEATURES
    if f not in CATEGORIZED_FEATURES["Spatial Trend Geomorphometry (3)"]
]

# Base 39 features expected in raw user inputs
BASE_39_FEATURES = [
    f for f in ALL_MODEL_FEATURES 
    if f not in CATEGORIZED_FEATURES["Physical Domain Interactions (3)"] 
    and f not in CATEGORIZED_FEATURES["Spatial Trend Geomorphometry (3)"]
]


class ScorpanSpatialPolynomialTransformer(BaseEstimator, TransformerMixin):
    """
    Computes centered 2nd-order spatial trend polynomials (Spatial_Lat2, Spatial_Lon2, Spatial_Lat_Lon)
    using the geographic centroid (lat_mean_, lon_mean_) fitted STRICTLY on training fold data
    to prevent any spatial centering data leakage across CV folds.
    """
    def __init__(self, feature_order=None):
        self.feature_order = feature_order if feature_order is not None else list(ALL_MODEL_FEATURES)

    def fit(self, X, y=None):
        df_x = X if isinstance(X, pd.DataFrame) else pd.DataFrame(X)
        self.lat_mean_ = float(np.nanmean(df_x['Latitude'].values))
        self.lon_mean_ = float(np.nanmean(df_x['Longitude'].values))
        return self

    def transform(self, X):
        df_x = X.copy() if isinstance(X, pd.DataFrame) else pd.DataFrame(X).copy()
        lat_c = df_x['Latitude'].values - self.lat_mean_
        lon_c = df_x['Longitude'].values - self.lon_mean_
        df_x['Spatial_Lat2'] = lat_c ** 2
        df_x['Spatial_Lon2'] = lon_c ** 2
        df_x['Spatial_Lat_Lon'] = lat_c * lon_c
        return df_x[self.feature_order].values

# ICAR Fertility Class Definitions (0: Low, 1: Medium, 2: High)
ICAR_CLASS_LABELS = {0: 'Low', 1: 'Medium', 2: 'High'}

def get_icar_class(nutrient: str, val):
    """Maps continuous soil test values into ICAR Fertility Classes (0: Low, 1: Medium, 2: High)."""
    if nutrient == 'N':
        return np.where(val < 280, 0, np.where(val <= 560, 1, 2))
    elif nutrient == 'P':
        return np.where(val < 10, 0, np.where(val <= 25, 1, 2))
    elif nutrient == 'K':
        return np.where(val < 140, 0, np.where(val <= 280, 1, 2))
    elif nutrient == 'OC':
        return np.where(val < 0.50, 0, np.where(val <= 0.75, 1, 2))
    return np.zeros_like(val, dtype=int)


def engineer_raw_features(df: pd.DataFrame, lat_origin: float = None, lon_origin: float = None,
                          include_spatial_poly: bool = True) -> pd.DataFrame:
    """Computes spectral indices, aspect sin/cos, domain interactions, and (optionally) centered spatial trend terms."""
    res = df.copy()
    eps = 1e-6
    if 'BSI' not in res.columns and all(b in res.columns for b in ['B11', 'B4', 'B8', 'B2']):
        res['BSI'] = ((res['B11'] + res['B4']) - (res['B8'] + res['B2'])) / \
                     ((res['B11'] + res['B4']) + (res['B8'] + res['B2']) + eps)
    if 'Clay_Ratio' not in res.columns and all(b in res.columns for b in ['B11', 'B12']):
        res['Clay_Ratio'] = res['B11'] / (res['B12'] + eps)
    if 'OC_Index' not in res.columns and all(b in res.columns for b in ['B5', 'B6', 'B4', 'B8']):
        res['OC_Index'] = (res['B5'] - res['B6']) / (res['B4'] + res['B8'] + eps)
    if 'Aspect_Sin' not in res.columns and 'Aspect_deg' in res.columns:
        rad = np.radians(res['Aspect_deg'])
        res['Aspect_Sin'] = np.sin(rad)
        res['Aspect_Cos'] = np.cos(rad)

    # Physical Domain Interactions
    if 'Clay_x_Moisture' not in res.columns and all(c in res.columns for c in ['Clay_Fraction_g_kg', 'Soil_Moisture_0_7cm']):
        res['Clay_x_Moisture'] = res['Clay_Fraction_g_kg'] * res['Soil_Moisture_0_7cm']
    if 'Temp_x_VPD' not in res.columns and all(c in res.columns for c in ['Soil_Temp_0_7cm_K', 'VPD_kpa']):
        res['Temp_x_VPD'] = res['Soil_Temp_0_7cm_K'] * res['VPD_kpa']
    if 'BSI_div_NDVI' not in res.columns and all(c in res.columns for c in ['BSI', 'NDVI']):
        res['BSI_div_NDVI'] = res['BSI'] / (np.abs(res['NDVI']) + 0.05)

    # Spatial Trend Geomorphometry (strictly centered using training-set origin when provided)
    if include_spatial_poly and all(c in res.columns for c in ['Latitude', 'Longitude']):
        lat0 = float(lat_origin) if lat_origin is not None else float(np.nanmean(res['Latitude'].values))
        lon0 = float(lon_origin) if lon_origin is not None else float(np.nanmean(res['Longitude'].values))
        if 'Spatial_Lat2' not in res.columns or lat_origin is not None:
            lat_c = res['Latitude'] - lat0
            lon_c = res['Longitude'] - lon0
            res['Spatial_Lat2'] = lat_c ** 2
            res['Spatial_Lon2'] = lon_c ** 2
            res['Spatial_Lat_Lon'] = lat_c * lon_c

    return res


def main():
    base_dir = Path(__file__).resolve().parent.parent
    data_file = base_dir / "02_Satellite_Covariates" / "ExtractDependencies" / "SPSR_Nellore_Final_Comprehensive_SCORPAN_Dataset.csv"
    model_dir = Path(__file__).resolve().parent
    model_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 80)
    print("MBU DIGITAL SOIL MAPPING: TRAINING DUAL-HEAD PRODUCTION MODELS (REGRESSION + CLASSIFICATION)")
    print("=" * 80)
    print(f"[*] Loading raw SCORPAN dataset: {data_file}")

    df_raw = pd.read_csv(data_file)
    print(f"[+] Loaded {len(df_raw)} samples.")

    # 1. Feature Engineering (compute non-spatial base + interactions; spatial polynomials centered strictly in-fold)
    df_proc = engineer_raw_features(df_raw, include_spatial_poly=False)
    
    missing = [f for f in BASE_42_NO_POLY_FEATURES if f not in df_proc.columns]
    if missing:
        raise ValueError(f"Missing required features: {missing}")

    X_base_no_poly = df_proc[BASE_42_NO_POLY_FEATURES].copy()
    targets = ['N', 'P', 'K', 'OC']
    y = df_proc[targets].copy()

    print(f"[+] Confirmed all {len(ALL_MODEL_FEATURES)} features (with in-fold spatial centering) across {len(X_base_no_poly)} sample points.")
    for cat, flist in CATEGORIZED_FEATURES.items():
        print(f"    - {cat:<40}: {len(flist)} features")

    # 2. Fit Full-Dataset Production Spatial Origin, SimpleImputer & StandardScaler (ONLY after CV splits are defined cleanly)
    prod_spatial_transformer = ScorpanSpatialPolynomialTransformer(ALL_MODEL_FEATURES)
    X_full_45 = prod_spatial_transformer.fit_transform(X_base_no_poly)
    prod_lat_origin = prod_spatial_transformer.lat_mean_
    prod_lon_origin = prod_spatial_transformer.lon_mean_
    print(f"\n[*] Production Spatial Centering Origin (fitted on N={len(X_base_no_poly)}): ({prod_lat_origin:.6f} N, {prod_lon_origin:.6f} E)")

    print(f"[*] Fitting and Exporting StandardScaler & Imputer on {len(ALL_MODEL_FEATURES)} features...")
    imputer = SimpleImputer(strategy='median')
    X_imp = imputer.fit_transform(X_full_45)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_imp)

    joblib.dump(imputer, model_dir / "imputer.joblib")
    joblib.dump(scaler, model_dir / "scaler.joblib")
    print(f"[+] Saved imputer: {model_dir / 'imputer.joblib'}")
    print(f"[+] Saved scaler : {model_dir / 'scaler.joblib'}")

    # 3. 5-Fold Cross-Validation on Both Heads (Strict In-Fold Spatial Centering + GridSearchCV Logging)
    print("\n" + "=" * 80)
    print("EVALUATING 5-FOLD CROSS-VALIDATION (IN-FOLD SPATIAL CENTERING + UNIFIED ET + GRID LOG)")
    print("=" * 80)

    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    inner_cv = KFold(n_splits=3, shuffle=True, random_state=42)
    cv_records = []
    master_records = []
    pedometric_cv_records = []
    grid_log_records = []

    val_results_dir = base_dir / "04_Model_Validation" / "results"
    pedo_csv_dir = base_dir / "04_Model_Validation" / "pedometric_evaluation" / "results" / "csv"
    val_results_dir.mkdir(parents=True, exist_ok=True)
    pedo_csv_dir.mkdir(parents=True, exist_ok=True)

    reg_param_grid = {
        'regressor__n_estimators': [300, 400],
        'regressor__max_depth': [12, 16],
        'regressor__max_features': [0.65, 'sqrt'],
    }
    clf_param_grid = {
        'classifier__n_estimators': [250, 350],
        'classifier__max_depth': [12, 14],
        'classifier__class_weight': ['balanced'],
    }

    for t in targets:
        y_raw = y[t].values
        use_log = t in ['P', 'K']
        y_fit = np.log1p(y_raw) if use_log else y_raw
        y_cat = get_icar_class(t, y_raw)

        # In-fold nested GridSearchCV logging (strictly on outer training folds via 3-Fold Random Shuffled Inner CV)
        for fold_idx, (tr_idx, val_idx) in enumerate(kf.split(X_base_no_poly), start=1):
            X_tr_fold = X_base_no_poly.iloc[tr_idx]
            y_tr_fit = y_fit[tr_idx]
            y_tr_cat = y_cat[tr_idx]

            gs_reg_pipe = Pipeline([
                ('spatial_poly', ScorpanSpatialPolynomialTransformer(ALL_MODEL_FEATURES)),
                ('imputer', SimpleImputer(strategy='median')),
                ('scaler', StandardScaler()),
                ('regressor', ExtraTreesRegressor(min_samples_leaf=2, random_state=42, n_jobs=1)),
            ])
            gs_reg = GridSearchCV(gs_reg_pipe, reg_param_grid, cv=inner_cv, scoring='r2', n_jobs=-1)
            gs_reg.fit(X_tr_fold, y_tr_fit)
            grid_log_records.append({
                'Target': t,
                'Head': 'Regressor (Head A)',
                'Outer_Fold': fold_idx,
                'Inner_CV_Scheme': '3-Fold Random Shuffled (seed=42)',
                'Search_Grid': str(reg_param_grid),
                'Best_Params': str(gs_reg.best_params_),
                'Inner_3Fold_Score': round(float(gs_reg.best_score_), 4),
            })

            gs_clf_pipe = Pipeline([
                ('spatial_poly', ScorpanSpatialPolynomialTransformer(ALL_MODEL_FEATURES)),
                ('imputer', SimpleImputer(strategy='median')),
                ('scaler', StandardScaler()),
                ('classifier', ExtraTreesClassifier(min_samples_leaf=2, max_features=0.65, random_state=42, n_jobs=1)),
            ])
            gs_clf = GridSearchCV(gs_clf_pipe, clf_param_grid, cv=inner_cv, scoring='accuracy', n_jobs=-1)
            gs_clf.fit(X_tr_fold, y_tr_cat)
            grid_log_records.append({
                'Target': t,
                'Head': 'Classifier (Head B)',
                'Outer_Fold': fold_idx,
                'Inner_CV_Scheme': '3-Fold Random Shuffled (seed=42)',
                'Search_Grid': str(clf_param_grid),
                'Best_Params': str(gs_clf.best_params_),
                'Inner_3Fold_Score': round(float(gs_clf.best_score_), 4),
            })

        # Head 1: Continuous Regressor with unified production hyperparameters + in-fold spatial centering
        et_cv = ExtraTreesRegressor(**UNIFIED_ET_REG_PARAMS)
        reg_pipe = Pipeline([
            ('spatial_poly', ScorpanSpatialPolynomialTransformer(ALL_MODEL_FEATURES)),
            ('imputer', SimpleImputer(strategy='median')),
            ('scaler', StandardScaler()),
            ('regressor', et_cv)
        ])
        y_pred = cross_val_predict(reg_pipe, X_base_no_poly, y_fit, cv=kf)

        if use_log:
            y_pred = np.expm1(y_pred)
            y_pred = np.clip(y_pred, 0, None)

        r2 = r2_score(y_raw, y_pred)
        rmse = float(np.sqrt(mean_squared_error(y_raw, y_pred)))
        mae = float(mean_absolute_error(y_raw, y_pred))
        rpd = float(np.std(y_raw, ddof=1) / (rmse + 1e-6))
        q75, q25 = np.percentile(y_raw, [75, 25])
        rpiq = float((q75 - q25) / (rmse + 1e-6))
        r_val, _ = pearsonr(y_raw, y_pred)
        nrmse_range = float((rmse / (np.max(y_raw) - np.min(y_raw))) * 100)
        nrmse_mean = float((rmse / np.mean(y_raw)) * 100)
        nrmse_acc = 100.0 - nrmse_range
        rmsle = float(np.sqrt(np.mean((np.log1p(np.clip(y_pred, 0, None)) - np.log1p(np.clip(y_raw, 0, None))) ** 2)))
        n_samp = len(y_raw)
        p_feat = len(ALL_MODEL_FEATURES)
        adj_r2 = float(1.0 - ((1.0 - r2) * (n_samp - 1) / (n_samp - p_feat - 1)))
        bias_mbe = float(np.mean(y_pred - y_raw))
        cov = np.cov(y_raw, y_pred)[0, 1]
        ccc = float((2.0 * cov) / (np.var(y_raw, ddof=1) + np.var(y_pred, ddof=1) + (np.mean(y_raw) - np.mean(y_pred)) ** 2))
        mape = float(np.mean(np.abs((y_raw - y_pred) / np.maximum(np.abs(y_raw), 1e-6))) * 100.0)
        alpha_kge = np.std(y_pred) / (np.std(y_raw) + 1e-9)
        beta_kge = np.mean(y_pred) / (np.mean(y_raw) + 1e-9)
        kge = float(1.0 - np.sqrt((r_val - 1.0) ** 2 + (alpha_kge - 1.0) ** 2 + (beta_kge - 1.0) ** 2))

        # Head 2: Dedicated ICAR Fertility Classifier with unified balanced hyperparameters + in-fold spatial centering
        clf_cv = ExtraTreesClassifier(**UNIFIED_ET_CLF_PARAMS)
        clf_pipe = Pipeline([
            ('spatial_poly', ScorpanSpatialPolynomialTransformer(ALL_MODEL_FEATURES)),
            ('imputer', SimpleImputer(strategy='median')),
            ('scaler', StandardScaler()),
            ('classifier', clf_cv)
        ])
        cat_pred = cross_val_predict(clf_pipe, X_base_no_poly, y_cat, cv=kf)
        clf_acc = float(accuracy_score(y_cat, cat_pred) * 100)
        safe_tier_acc = float(np.mean(np.abs(y_cat - cat_pred) <= 1) * 100)
        within_15_tol = float(np.mean(np.abs(y_raw - y_pred) <= 0.15 * (np.max(y_raw) - np.min(y_raw))) * 100)

        cv_records.append({
            'Target': t,
            'Features_Count': p_feat,
            'CV_R2_Score': round(r2, 4),
            'Pearson_r': round(r_val, 4),
            'Normalized_Accuracy_%': round(nrmse_acc, 2),
            'ICAR_Class_Accuracy_%': round(clf_acc, 2),
            'Safe_Tier_Agreement_%': round(safe_tier_acc, 2),
            'Agronomic_Tolerance_%': round(within_15_tol, 2),
            'RMSE': round(rmse, 3),
            'MAE': round(mae, 3),
            'RPD': round(rpd, 3)
        })

        full_name_map = {'N': 'Nitrogen', 'P': 'Phosphorus', 'K': 'Potassium', 'OC': 'Organic Carbon'}
        unit_str = '%' if t == 'OC' else 'kg/ha'
        master_records.append({
            'Target': t,
            'Nutrient_Name': full_name_map[t],
            'Unit': unit_str,
            'Model': 'ExtraTrees (Dual-Head Production)',
            'Sample_Count': n_samp,
            'Feature_Count': p_feat,
            'R2_Variance_Explained': round(r2, 4),
            'Pearson_r': round(r_val, 4),
            'Normalized_Accuracy_%': round(nrmse_acc, 2),
            'ICAR_Class_Accuracy_%': round(clf_acc, 2),
            'Safe_Tier_Agreement_%': round(safe_tier_acc, 2),
            'Agronomic_Tolerance_%': round(within_15_tol, 2),
            'RPIQ': round(rpiq, 3),
            'RPD': round(rpd, 3),
            'Lins_CCC': round(ccc, 4),
            'RMSE': round(rmse, 3),
            'MAE': round(mae, 3),
            'Bias_MBE': round(bias_mbe, 3)
        })

        pedometric_cv_records.append({
            'R2': round(r2, 4),
            'RMSE': round(rmse, 3),
            'MAE': round(mae, 3),
            'RPIQ': round(rpiq, 3),
            'RPD': round(rpd, 3),
            'CCC': round(ccc, 4),
            'Bias_MBE': round(bias_mbe, 3),
            'NRMSE_Range_%': round(nrmse_range, 2),
            'NRMSE_Mean_%': round(nrmse_mean, 2),
            'RMSLE': round(rmsle, 4),
            'Adjusted_R2': round(adj_r2, 4),
            'MAPE_%': round(mape, 2),
            'NSE': round(r2, 4),
            'KGE': round(kge, 4),
            'Evaluation_Scope': f'Production 5-Fold CV ({p_feat} Features, {n_samp} pts)',
            'Model': 'ExtraTreesRegressor (Production)',
            'Target': t,
            'Unit': unit_str,
            'Sample_Count': n_samp,
            'Feature_Count': p_feat
        })

        print(f" [+] {t:<3} -> R2 = {r2:6.4f} | r = {r_val:6.4f} | 1-NRMSE = {nrmse_acc:5.2f}% | ICAR Class Acc = {clf_acc:5.2f}% | Safe Tier = {safe_tier_acc:5.2f}%")

    cv_df = pd.DataFrame(cv_records)
    cv_csv = model_dir / "cross_validation_metrics_39_features.csv"
    cv_csv_45 = model_dir / "cross_validation_metrics_45_features.csv"
    cv_df.to_csv(cv_csv, index=False)
    cv_df.to_csv(cv_csv_45, index=False)

    master_df = pd.DataFrame(master_records)
    master_df.to_csv(model_dir / "production_master_metrics_summary.csv", index=False)
    master_df.to_csv(val_results_dir / "production_master_metrics_summary.csv", index=False)
    master_df.to_csv(pedo_csv_dir / "production_master_metrics_summary.csv", index=False)

    pedo_cv_df = pd.DataFrame(pedometric_cv_records)
    pedo_cv_df.to_csv(val_results_dir / "pedometric_metrics_production_cv.csv", index=False)
    pedo_cv_df.to_csv(pedo_csv_dir / "pedometric_metrics_production_cv.csv", index=False)

    grid_log_df = pd.DataFrame(grid_log_records)
    grid_log_df.to_csv(model_dir / "hyperparameter_grid_search_log.csv", index=False)
    grid_log_df.to_csv(val_results_dir / "hyperparameter_grid_search_log.csv", index=False)

    print(f"\n[+] Saved Comprehensive CV Metrics: {cv_csv_45} (and {cv_csv.name})")
    print(f"[+] Saved Master & Pedometric Summaries + In-Fold Grid Search Log")

    # 4. Train and Serialize Final Production Models (Dual Heads - IDENTICAL Unified Hyperparameters)
    print("\n" + "=" * 80)
    print("TRAINING FINAL PRODUCTION DUAL-HEAD MODELS ON FULL DATASET (UNIFIED PARAMS)")
    print("=" * 80)

    for t in targets:
        y_raw = y[t].values
        use_log = t in ['P', 'K']
        y_fit = np.log1p(y_raw) if use_log else y_raw

        # Train Regressor using exact same hyperparameters as CV
        et_reg = ExtraTreesRegressor(**UNIFIED_ET_REG_PARAMS)
        et_reg.fit(X_scaled, y_fit)

        # Train Classifier using exact same balanced hyperparameters as CV
        y_cat = get_icar_class(t, y_raw)
        et_clf = ExtraTreesClassifier(**UNIFIED_ET_CLF_PARAMS)
        et_clf.fit(X_scaled, y_cat)

        # Export models
        model_path_et = model_dir / f"et_model_{t}.joblib"
        model_path_rf = model_dir / f"rf_model_{t}.joblib"
        model_path_clf = model_dir / f"clf_model_{t}.joblib"
        
        joblib.dump(et_reg, model_path_et)
        joblib.dump(et_reg, model_path_rf)
        joblib.dump(et_clf, model_path_clf)
        
        print(f"[+] Exported Dual-Head Models for {t:<3}: {model_path_et.name} & {model_path_clf.name}")

    # 5. Export Feature Schema & Metadata
    meta = {
        "project": "MBU Digital Soil Nutrient Mapping",
        "district": "SPSR Nellore, Andhra Pradesh",
        "training_samples": len(df_raw),
        "total_features": len(ALL_MODEL_FEATURES),
        "base_features": len(BASE_39_FEATURES),
        "SCORPAN_Feature_Count": len(ALL_MODEL_FEATURES),
        "Effective_Resolution": "10m",
        "regressor_architecture": "Dual-Head ExtraTreesRegressor (n_estimators=400, max_depth=16, min_samples_leaf=2, max_features=0.65)",
        "classifier_architecture": "Dual-Head ExtraTreesClassifier (n_estimators=350, max_depth=14, min_samples_leaf=2, max_features=0.65, class_weight='balanced')",
        "unified_hyperparameters": {
            "ExtraTreesRegressor": {k: v for k, v in UNIFIED_ET_REG_PARAMS.items() if k != 'n_jobs'},
            "ExtraTreesClassifier": {k: v for k, v in UNIFIED_ET_CLF_PARAMS.items() if k != 'n_jobs'},
        },
        "spatial_centering_origin": {
            "lat_mean": round(prod_lat_origin, 6),
            "lon_mean": round(prod_lon_origin, 6),
            "fitted_on": "Full N=909 Training Dataset (CV folds fit their own in-fold origin)"
        },
        "advisory_engine": "ANGRAU_STCR_v2026",
        "feature_categories": CATEGORIZED_FEATURES,
        "feature_names_in_order": ALL_MODEL_FEATURES,
        "base_feature_names": BASE_39_FEATURES,
        "targets": targets,
        "icar_class_labels": ICAR_CLASS_LABELS,
        "skew_corrected_targets": ["P", "K"],
        "cv_performance": cv_records
    }
    meta_file = model_dir / "model_metadata.json"
    with open(meta_file, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print(f"[+] Exported Metadata Schema: {meta_file.name}")

    # 6. Standalone Dual-Head Predictor Tool
    predictor_script = model_dir / "predict_soil.py"
    code = '''#!/usr/bin/env python3
"""
MBU Digital Soil Mapping - Standalone Dual-Head Predictor
Loads trained ExtraTrees Regressors and ICAR Classifiers.
Outputs both continuous nutrient quantities (kg/ha, %) AND official ICAR fertility classes with confidence scores.
"""

import sys
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd

if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

MODEL_DIR = Path(__file__).resolve().parent

with open(MODEL_DIR / "model_metadata.json", "r", encoding="utf-8") as f:
    META = json.load(f)

FEATURE_NAMES = META["feature_names_in_order"]
TARGETS = META["targets"]
CLASS_LABELS = {int(k): v for k, v in META["icar_class_labels"].items()}

IMPUTER = joblib.load(MODEL_DIR / "imputer.joblib")
SCALER = joblib.load(MODEL_DIR / "scaler.joblib")

REG_MODELS = {}
CLF_MODELS = {}
for t in TARGETS:
    et_path = MODEL_DIR / f"et_model_{t}.joblib"
    rf_path = MODEL_DIR / f"rf_model_{t}.joblib"
    clf_path = MODEL_DIR / f"clf_model_{t}.joblib"
    REG_MODELS[t] = joblib.load(et_path if et_path.exists() else rf_path)
    if clf_path.exists():
        CLF_MODELS[t] = joblib.load(clf_path)

def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Ensures spectral indices, aspect sin/cos, domain interactions, and spatial trend terms are computed."""
    res = df.copy()
    eps = 1e-6
    if 'BSI' not in res.columns and all(b in res.columns for b in ['B11', 'B4', 'B8', 'B2']):
        res['BSI'] = ((res['B11'] + res['B4']) - (res['B8'] + res['B2'])) / \\
                     ((res['B11'] + res['B4']) + (res['B8'] + res['B2']) + eps)
    if 'Clay_Ratio' not in res.columns and all(b in res.columns for b in ['B11', 'B12']):
        res['Clay_Ratio'] = res['B11'] / (res['B12'] + eps)
    if 'OC_Index' not in res.columns and all(b in res.columns for b in ['B5', 'B6', 'B4', 'B8']):
        res['OC_Index'] = (res['B5'] - res['B6']) / (res['B4'] + res['B8'] + eps)
    if 'Aspect_Sin' not in res.columns and 'Aspect_deg' in res.columns:
        rad = np.radians(res['Aspect_deg'])
        res['Aspect_Sin'] = np.sin(rad)
        res['Aspect_Cos'] = np.cos(rad)

    # Physical Domain Interactions
    if 'Clay_x_Moisture' not in res.columns and all(c in res.columns for c in ['Clay_Fraction_g_kg', 'Soil_Moisture_0_7cm']):
        res['Clay_x_Moisture'] = res['Clay_Fraction_g_kg'] * res['Soil_Moisture_0_7cm']
    if 'Temp_x_VPD' not in res.columns and all(c in res.columns for c in ['Soil_Temp_0_7cm_K', 'VPD_kpa']):
        res['Temp_x_VPD'] = res['Soil_Temp_0_7cm_K'] * res['VPD_kpa']
    if 'BSI_div_NDVI' not in res.columns and all(c in res.columns for c in ['BSI', 'NDVI']):
        res['BSI_div_NDVI'] = res['BSI'] / (np.abs(res['NDVI']) + 0.05)

    # Spatial Trend Geomorphometry (using fitted training-set centroid from model_metadata.json)
    if 'Spatial_Lat2' not in res.columns and all(c in res.columns for c in ['Latitude', 'Longitude']):
        origin = META.get("spatial_centering_origin", {})
        lat0 = float(origin.get("lat_mean", np.nanmean(res['Latitude'].values)))
        lon0 = float(origin.get("lon_mean", np.nanmean(res['Longitude'].values)))
        lat_c = res['Latitude'] - lat0
        lon_c = res['Longitude'] - lon0
        res['Spatial_Lat2'] = lat_c ** 2
        res['Spatial_Lon2'] = lon_c ** 2
        res['Spatial_Lat_Lon'] = lat_c * lon_c

    return res

def predict_soil_nutrients(df_input: pd.DataFrame) -> pd.DataFrame:
    """Predicts continuous values, ICAR fertility ratings, and confidence scores for any input DataFrame."""
    df_engineered = engineer_features(df_input)
    missing = [f for f in FEATURE_NAMES if f not in df_engineered.columns]
    if missing:
        raise ValueError(f"Missing required features in input: {missing}")
        
    X = df_engineered[FEATURE_NAMES]
    X_imp = IMPUTER.transform(X)
    X_scaled = SCALER.transform(X_imp)
    
    results = pd.DataFrame(index=df_input.index)
    
    # Retain spatial coordinates if provided
    for col in ['Latitude', 'Longitude']:
        if col in df_input.columns:
            results[col] = df_input[col]
            
    for t in TARGETS:
        # 1. Continuous Prediction
        unit = '%' if t == 'OC' else 'kg/ha'
        pred_reg = REG_MODELS[t].predict(X_scaled)
        if t in META["skew_corrected_targets"]:
            pred_reg = np.expm1(pred_reg)
            pred_reg = np.clip(pred_reg, 0, None)
        results[f"Predicted_{t}_{unit}"] = np.round(pred_reg, 2)
        
        # 2. ICAR Classification & Confidence Score
        if t in CLF_MODELS:
            pred_cat_idx = CLF_MODELS[t].predict(X_scaled)
            pred_probs = CLF_MODELS[t].predict_proba(X_scaled)
            confidences = np.max(pred_probs, axis=1) * 100
            
            results[f"ICAR_Rating_{t}"] = [CLASS_LABELS.get(i, 'Unknown') for i in pred_cat_idx]
            results[f"Confidence_{t}_%"] = np.round(confidences, 1)
        
    return results

if __name__ == "__main__":
    if len(sys.argv) > 1:
        csv_file = sys.argv[1]
        print(f"[*] Running dual-head inference on {csv_file}...")
        df_in = pd.read_csv(csv_file)
        preds = predict_soil_nutrients(df_in)
        out_csv = Path(csv_file).stem + "_dual_head_predictions.csv"
        preds.to_csv(out_csv, index=False)
        print(f"[+] Saved predictions to: {out_csv}\\n")
        print(preds.to_string())
    else:
        print("Usage: python predict_soil.py <input_features.csv>")
'''
    with open(predictor_script, "w", encoding="utf-8") as f:
        f.write(code)
    print(f"[+] Updated Predictor Tool: {predictor_script.name}")

    print("\n" + "=" * 80)
    print("SUCCESS: DUAL-HEAD PRODUCTION MODELS TRAINED & SAVED!")
    print(f"Directory: {model_dir}")
    print("=" * 80)


if __name__ == "__main__":
    main()
