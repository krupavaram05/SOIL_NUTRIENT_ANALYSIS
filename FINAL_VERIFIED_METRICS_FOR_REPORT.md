# FINAL VERIFIED METRICS FOR REPORT (AgriCare — `SOIL_NUTRIENT_ANALYSIS`)

This document compiles all freshly executed, zero-leakage, reproducible metrics across the **45-feature SCORPAN Dual-Head Extra-Trees** pipeline (`N = 909` Soil Health Card samples across SPSR Nellore District) and multi-year transfer benchmarks (`2023–25` training `N = 1,900`, `2025–26` test `N = 938`).

---

## 1. Confirmed Feature Space & Architecture
- **Raw Input Covariates:** `39` (12 Sentinel-2 bands, 8 spectral indices, 7 geomorphometry with Proxy TWI, 7 ERA5-Land climate variables, 5 soil texture & coordinates)
- **Total Derived SCORPAN Features:** **`45`** (`39` baseline + `3` physical interactions [`Clay_x_Moisture`, `Temp_x_VPD`, `BSI_div_NDVI`] + `3` centered spatial polynomials [`Spatial_Lat2`, `Spatial_Lon2`, `Spatial_Lat_Lon`] centered at $14.6642^\circ\text{ N}, 79.7775^\circ\text{ E}$)
- **Model Architecture:** Dual-Head Extra-Trees (`ExtraTreesRegressor` for continuous estimation; `ExtraTreesClassifier` for ICAR fertility classes)
- **Stoichiometry Mode:**
  - *Paddy:* Coupled DAP-first mass balance from $50\text{ N} : 25\text{ P}_2\text{O}_5 : 16\text{ K}_2\text{O}\text{ kg/acre}$ ($N_{\text{DAP}} = 0.18 \times \text{DAP}$ credited before Urea; MOP $\div 0.60$).
  - *Groundnut / General-Cotton:* Explicit pre-converted commercial fertilizer product baselines in `kg/acre` (Groundnut: 45 DAP, 15 Urea, 25 MOP; General/Cotton: 50 DAP, 45 Urea, 20 MOP) scaled by ICAR tier multipliers (`1.25 / 1.00 / 0.75`).
- **Outlier Rule (2025–26 Cycle):** Tukey extreme fence ($Q_3 + 3\cdot\text{IQR} = 527.0\text{ kg/ha}$ vs. ICAR High $560.0\text{ kg/ha}$) cleanly flags and winsorizes single corrupted record `28_515_shc_2025-26.11535` (Chinthaladevi, row 770): `1796.0 -> 527.0 kg/ha`.

---

## 2. Production 5-Fold Cross-Validation Metrics (N = 909, 45 Features)
*Source:* `05_Production_Models/production_master_metrics_summary.csv`, `04_Model_Validation/results/pedometric_metrics_production_cv.csv`

| Target | Unit | $R^2$ | Adj. $R^2$ ($p=45$) | Pearson $r$ | Norm Acc (%) | **ICAR Acc (%)** | **Safe-Tier (%)** | Tol $\le \pm 15\%$ | **RPIQ** | **RPD** | **Lin's CCC** | RMSE | MAE | MBE |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Nitrogen ($N$)** | kg/ha | **0.5962** | 0.5752 | 0.7731 | 88.25% | **96.70%** | **100.00%** | 80.53% | 2.510 | 1.575 | 0.7377 | 49.805 | 35.647 | +0.204 |
| **Phosphorus ($P$)** | kg/ha | **0.2935** | 0.2567 | 0.5660 | 95.01% | **70.52%** | **93.29%** | 98.35% | 0.709 | 1.190 | 0.4541 | 27.091 | 10.866 | -5.063 |
| **Potassium ($K$)** | kg/ha | **0.6877** | 0.6714 | 0.8390 | 85.03% | **78.33%** | **96.48%** | 79.76% | 2.590 | 1.790 | 0.8123 | 94.913 | 56.258 | -20.875 |
| **Organic Carbon ($OC$)** | % | **0.2968** | 0.2602 | 0.5478 | 93.58% | **86.80%** | **96.81%** | 96.48% | 1.202 | 1.193 | 0.4849 | 0.191 | 0.110 | +0.002 |

---

## 3. Unified Hyperparameter Table (Table 3.5)
*Source:* `05_Production_Models/model_metadata.json`, `05_Production_Models/hyperparameter_grid_search_log.csv`

Exact same hyperparameters are used in **both** 5-fold CV (random & spatial-block) and full-dataset production model refitting:

| Component | Parameter | Unified Value | Verification / Audit Note |
| :--- | :--- | :--- | :--- |
| **Head A: `ExtraTreesRegressor`** | `n_estimators` | **400** | Identical across CV, Spatial CV, Multi-Year & Production refit |
| | `max_depth` | **16** | Zero-leakage fold `Pipeline` (`SimpleImputer` + `StandardScaler`) |
| | `min_samples_leaf` | **2** | Target transform $\ln(1+y)$ for skewed `P`, `K` |
| | `max_features` | **0.65** | Verified via in-fold `GridSearchCV` (`hyperparameter_grid_search_log.csv`) |
| **Head B: `ExtraTreesClassifier`** | `n_estimators` | **350** | Identical across CV, Spatial CV & Production refit |
| | `max_depth` | **14** | Statutory ICAR classes: Low (0), Medium (1), High (2) |
| | `min_samples_leaf` | **2** | |
| | `max_features` | **0.65** | |
| | `class_weight` | **`'balanced'`** | Counteracts class imbalance in soil fertility tiers |
| **Global Determinism** | `random_state` | **42** | All splits, clusters, CQR & tree seeds fixed |

---

## 4. Spatial-Block Cross-Validation, Distance, Coordinate Ablation & Moran's I
*Source:* `04_Model_Validation/results/spatial_block_cv_metrics.csv`, `spatial_block_distances_km.csv`, `spatial_coordinate_ablation.csv`, `morans_i_spatial_residuals.csv`

### 4.1 Geographic Separation Across K=5 K-Means Spatial Blocks
- **Minimum adjacent block boundary separation:** **`3.231 km`** (Cluster 0 $\leftrightarrow$ Cluster 4)
- **Minimum centroid-to-centroid separation:** **`24.69 km`** (max centroid separation: **`112.94 km`**)

### 4.2 Spatial-Block CV & Spatial Coordinate Ablation (45 With Coords vs. 40 Physical-Only)

| Target | Random CV $R^2$ (45 Feat) | Random CV $R^2$ (40 No-Coords) | Coord Skill Gain ($\Delta R^2$) | Spatial CV $R^2$ (45 Feat) | Spatial CV $R^2$ (40 No-Coords) | Spatial RMSE (45 / 40) | Spatial ICAR Acc (45 / 40) | Spatial Safe-Tier (45) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **N** | 0.5962 | **0.5614** | +0.0349 | -0.0472 | -0.0406 | 80.208 / 79.956 | **89.00%** / 80.75% | **100.00%** |
| **P** | 0.2935 | **0.2364** | +0.0571 | -0.1077 | -0.1141 | 33.923 / 34.021 | 34.10% / 34.87% | **91.09%** |
| **K** | 0.6877 | **0.6515** | +0.0362 | -0.5452 | **-0.4217** | 211.126 / **202.513** | 29.26% / 29.81% | 56.66% |
| **OC** | 0.2968 | **0.2777** | +0.0191 | -0.0552 | -0.0665 | 0.234 / 0.236 | **85.15%** / 84.93% | **95.05%** |

### 4.3 Global Moran's I on Validation Residuals ($k=8$ Inverse-Distance Weights)

| Target | Random 5-Fold CV Moran's $I$ ($Z$, $p$) | Spatial-Block CV (45 Feat) Moran's $I$ ($Z$, $p$) | Spatial-Block CV (40 Physical-Only) Moran's $I$ ($Z$, $p$) |
| :--- | :---: | :---: | :---: |
| **N** | 0.0975 ($Z=5.133$, $p=2.86\times 10^{-7}$) | 0.6206 ($Z=32.335$, $p<10^{-16}$) | 0.6297 ($Z=32.807$, $p<10^{-16}$) |
| **P** | 0.0674 ($Z=3.970$, $p=7.18\times 10^{-5}$) | 0.4385 ($Z=23.807$, $p<10^{-16}$) | 0.4313 ($Z=23.420$, $p<10^{-16}$) |
| **K** | 0.1498 ($Z=7.865$, $p=3.77\times 10^{-15}$) | 0.8505 ($Z=44.276$, $p<10^{-16}$) | 0.8327 ($Z=43.350$, $p<10^{-16}$) |
| **OC** | 0.0689 ($Z=3.740$, $p=1.84\times 10^{-4}$) | 0.4610 ($Z=24.326$, $p<10^{-16}$) | 0.4602 ($Z=24.290$, $p<10^{-16}$) |

### 4.4 Paired t-Tests Across 5 Spatial CV Fold RMSEs (`ExtraTrees` vs. Baselines, $df=4$)
*Source:* `04_Model_Validation/results/spatial_block_paired_ttest.csv`

| Target | Comparison | ET Mean Spatial RMSE | Baseline Mean Spatial RMSE | Mean Diff (ET - Base) | $t$-statistic | $p$-value |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **N** | ExtraTrees vs Random Forest | 80.701 | 79.446 | +1.255 | +0.1463 | 0.89076 |
| **N** | ExtraTrees vs Ridge | 80.701 | 90.098 | -9.397 | -0.7556 | 0.49196 |
| **N** | ExtraTrees vs PLSR | 80.701 | 84.786 | -4.085 | -1.0267 | 0.36260 |
| **P** | ExtraTrees vs Random Forest | 32.480 | 33.059 | -0.579 | -1.6293 | 0.17858 |
| **P** | ExtraTrees vs Ridge | 32.480 | 32.238 | +0.242 | +1.5184 | 0.20352 |
| **P** | ExtraTrees vs PLSR | 32.480 | 35.541 | -3.061 | -2.2908 | 0.08379 |
| **K** | ExtraTrees vs Random Forest | 206.440 | 231.728 | -25.288 | -2.1488 | 0.09812 |
| **K** | ExtraTrees vs Ridge | 206.440 | 238.322 | -31.882 | -1.1283 | 0.32229 |
| **K** | ExtraTrees vs PLSR | 206.440 | 334.068 | -127.628 | -2.3576 | 0.07786 |
| **OC** | ExtraTrees vs Random Forest | 0.226 | 0.247 | -0.022 | -2.1462 | 0.09840 |
| **OC** | ExtraTrees vs Ridge | 0.226 | 0.225 | 0.000 | +0.0651 | 0.95125 |
| **OC** | ExtraTrees vs PLSR | 0.226 | 0.328 | -0.102 | -2.2021 | 0.09244 |

---

## 5. Multicollinearity Screening (`VIF > 5` & `|r| > 0.85`) & Collinearity Pruning Benchmark
*Source:* `03_Feature_Engineering/selection_results/vif_multicollinearity_45_features.csv`, `collinear_pairs_gt_085.csv`, `collinearity_pruning_benchmark.csv`

- **Features exceeding $\text{VIF} > 5$:** **`36 / 45`** (`33 / 45` exceed $\text{VIF} > 10$)
- **Feature pairs exceeding $|r| > 0.85$:** **`47` pairs** (e.g., `NDVI`–`SAVI` $r=1.000$, `VPD_kpa`–`Temp_x_VPD` $r=1.000$, `PET_mm`–`VPD_kpa` $r=0.9924$, `B7`–`B8A` $r=0.9893$)
- **Before (45 Features) vs. After Strictly In-Fold Pruning (`~20.0` Orthogonal Features with $|r| \le 0.85, \text{VIF} \le 5$):**

| Target | Model | Before (45 Feat) $R^2$ | Before RMSE | After (~20 Feat) $R^2$ | After RMSE | $\Delta R^2$ (After - Before) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **N** | ExtraTrees | 0.5962 | 49.805 | **0.6143** | **48.676** | **+0.0181** |
| **N** | Ridge | 0.2834 | 66.352 | 0.2557 | 67.619 | -0.0276 |
| **N** | PLSR | 0.2755 | 66.714 | 0.2537 | 67.711 | -0.0218 |
| **P** | ExtraTrees | **0.2935** | **27.091** | 0.2826 | 27.300 | -0.0109 |
| **P** | Ridge | -0.0380 | 32.837 | -0.0428 | 32.914 | -0.0049 |
| **P** | PLSR | -0.0082 | 32.364 | -0.0049 | 32.310 | +0.0034 |
| **K** | ExtraTrees | **0.6877** | **94.913** | 0.6876 | 94.935 | -0.0002 |
| **K** | Ridge | 0.1740 | 154.364 | 0.1150 | 159.779 | -0.0590 |
| **K** | PLSR | 0.2317 | 148.868 | 0.1362 | 157.854 | -0.0955 |
| **OC** | ExtraTrees | 0.2968 | 0.191 | **0.3087** | **0.190** | **+0.0119** |
| **OC** | Ridge | 0.0434 | 0.223 | 0.0340 | 0.224 | -0.0094 |
| **OC** | PLSR | 0.0340 | 0.224 | 0.0476 | 0.223 | +0.0136 |

---

## 6. Post-$\Delta$ 80/20 Conformalized Quantile Regression (CQR) Coverage Table
*Source:* `04_Model_Validation/results/uncertainty_bounds_cqr_comparison.csv`  
*Protocol:* $N=25$ anchor shift ($\Delta$) applied to QRF intervals on 2025–2026 (`N=913`), followed by 20%/80% holdout CQR calibration ($N_{\text{calib}}=182$, $N_{\text{test}}=731$).

| Target | Unit | $\Delta$ Shift | 90% Post-$\Delta$ QRF PICP | 90% $\hat{q}_{\text{conf}}$ | **90% CQR PICP** | 90% CQR MPIW | 95% Post-$\Delta$ QRF PICP | 95% $\hat{q}_{\text{conf}}$ | **95% CQR PICP** | 95% CQR MPIW |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **N** | kg/ha | +17.075 | 69.49% | +59.20 | **94.94%** | 295.22 | 75.92% | +46.28 | **95.35%** | 307.60 |
| **P** | kg/ha | +1.145 | 91.66% | +0.64 | **94.53%** | 139.63 | 92.75% | +0.64 | **96.03%** | 158.28 |
| **K** | kg/ha | +110.945 | 54.04% | +126.94 | **93.16%** | 696.27 | 59.10% | +127.77 | **98.36%** | 783.74 |
| **OC** | % | -0.254 | 96.31% | -0.06 | **93.30%** | 0.82 | 98.08% | -0.01 | **97.95%** | 1.14 |

All four targets exceed $\ge 90.0\%$ empirical coverage at the 90% nominal level and $\ge 95.0\%$ at the 95% nominal level.

---

## 7. Multi-Temporal Out-of-Time & Few-Shot Calibration Metrics (2025–2026)
*Source:* `04_Model_Validation/results/temporal_validation_metrics.csv`, `04_Model_Validation/results/few_shot_calibration_metrics.csv`

| Target | Raw Out-of-Time RF $R^2$ | Calibrated ($N=25$) RF $R^2$ | Raw RMSE | Calibrated RMSE | **RMSE Reduction (%)** |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **N** | -0.0900 | -0.0376 | 89.79 | 87.61 | **2.4%** |
| **P** | -0.0432 | -0.0398 | 28.27 | 28.22 | **0.2%** |
| **K** | -0.2319 | -0.0607 | 197.90 | 183.64 | **7.2%** |
| **OC** | -1.2387 | -0.3240 | 0.35 | 0.27 | **23.1%** |

---

## 8. 6-Tier Zayani Incremental Ablation (Zero-Leakage 5-Fold CV, `ExtraTreesRegressor`)
*Source:* `03_Feature_Engineering/selection_results/zayani_ablation_master_45_features.csv`

| Ablation Stage | Dim | **N ($R^2$)** | **P ($R^2$)** | **K ($R^2$)** | **OC ($R^2$)** |
| :--- | :---: | :---: | :---: | :---: | :---: |
| 1. Sentinel-2 Bands | 12 | 0.2005 | 0.0005 | 0.0392 | 0.0477 |
| 2. + Spectral Indices | 20 | 0.2842 | 0.0184 | 0.0482 | 0.1126 |
| 3. + Topography (Proxy TWI) | 27 | 0.3928 | 0.0605 | 0.2109 | 0.1479 |
| 4. + Climate Reanalysis | 34 | 0.5125 | 0.2245 | 0.6123 | 0.2768 |
| 5. + Texture & Coordinates | 39 | 0.5808 | 0.2714 | 0.6715 | **0.2978** |
| 6. + Engineered Terms (Full SCORPAN) | **45** | **0.5962** | **0.2935** | **0.6877** | 0.2968 |
