# Final Verified Metrics Summary (`SOIL_NUTRIENT_ANALYSIS`)

> **Verification Status (Commit `3712bbc`):** All pipelines (`03_Feature_Engineering/`, `04_Model_Validation/`, `05_Production_Models/`) were executed end-to-end with `random_state=42`, unified `ExtraTrees` base learners (`400` trees regressor / `350` trees classifier), strict fold-isolated spatial centering and preprocessing, train-only Tukey extreme outlier winsorization (`F_train = 404.0 kg/ha`), and zero-leakage historical cross-cycle out-of-fold CQR calibration. Zero project nickname references remain in generated outputs or metadata.

---

## 0. Complete Data Provenance & Multi-Cycle Pairing

The repository contains two distinct geo-referenced soil-testing corpora covering **SPSR Nellore District, Andhra Pradesh (0–15 cm surface layer)**:

1. **Primary Production & Feature-Engineering Baseline (`N = 909`, `45` SCORPAN features):**
   - **Ground-Truth Digitization (`01_OCR_Raw_Data`):** `973` bilingual Soil Health Card (SHC) scans digitized via OpenCV + EasyOCR into `Soil_Test_Results.xlsx` -> filtered to `972` valid geo-referenced laboratory records (`SPSR_Nellore_972_Points_Sentinel2_Bands.csv`).
   - **GEE Raster Sampling Filter (`972 -> 909`):** When `02_Satellite_Covariates/ExtractDependencies/missing.py` sampled SRTM 30 m (`USGS/SRTMGL1_003`), ERA5-Land (`ECMWF/ERA5_LAND/MONTHLY_BY_HOUR`, `2025-01-01` to `2026-12-30`), and ISRIC SoilGrids (`0–5 cm`, `250 m`) at `30 m` scale, **63 coastal-fringe points** along the Bay of Bengal (`79.96° E – 80.17° E`) lacked complete SoilGrids/raster coverage and were dropped automatically, leaving **`N = 909`** zero-null records in `SPSR_Nellore_Final_Comprehensive_SCORPAN_Dataset.csv` (40 columns: `Point_ID, Latitude, Longitude, N, P, K, OC` + 33 covariates; expanded to 45 features in Stage 3 / Stage 5).
   - **Baseline Satellite Acquisition Window (`extract.py`):** Sentinel-2 Level-2A (`COPERNICUS/S2_SR_HARMONIZED`, `< 20%` scene cloud filter, `10 m` sampling scale) over `2025-01-01` to `2026-06-01`, while the operational forecasting pipeline (`extract_2026_2027_features.py`) enforces the strict pre-sowing bare-soil window (`1 April – 30 June 2026`, `< 25%` cloud cover, `NDVI < 0.25`, `BSI > 0.05`).

2. **Independent Multi-Year Government SHC WMS Longitudinal Datasets (`2023–24`: `948`, `2024–25`: `952`, `2025–26`: `938`):**
   - **Source & Relationship to `N = 909`:** Independently harvested from the AP SHC Web Map Service layers (`28_515_shc_2023-24`, `28_515_shc_2024-25`, `28_515_shc_2025-26` via `discover_all_wms_soil_data.py` and `split_soil_data_by_year.py`). These represent separate annual district sampling cohorts (`D_train = 1,900` pooled `2023–24 + 2024–25`; `D_test = 938` for `2025–26`) rather than subsets of the `N = 909` OCR baseline (exact `(Latitude, Longitude, N)` overlap with `N = 909` is `0` points in `2023–24`, `7` in `2024–25`, and `161` in `2025–26`).
   - **Cycle-Paired Satellite Acquisition Windows (`extract_3years_sentinel2_and_covariates.py`, `< 20%` scene cloud filter, `QA60` cloud/cirrus bitmask, `10 m` median composite):**
     - **2023–24 Cycle (`N = 948`):** `2023-01-01` to `2024-03-31` (encompassing the **April–June 2023** pre-sowing window).
     - **2024–25 Cycle (`N = 952`):** `2024-01-01` to `2025-03-31` (encompassing the **April–June 2024** pre-sowing window).
     - **2025–26 Cycle (`N = 938`):** `2025-01-01` to `2026-12-30` (encompassing the **April–June 2025** and **April–June 2026** pre-sowing windows).
   - **Cross-Cycle Mutual Feature Dimension:** Intersecting columns shared consistently across all 3 cycles (`+ Clay_x_Moisture, BSI_div_NDVI`, and fold-centered spatial polynomials) yield **`39`** mutual covariates (`p = 39`) for temporal generalization and CQR evaluations.

---

## 1. Confirmed Feature Schema, Unified Model Architecture & `GridSearchCV` Protocol

- **Production SCORPAN Feature Count (`N = 909`):** **`45`** (`12` Sentinel-2 Bands + `8` Spectral Indices + `7` Topographic/Geomorphometric + `7` ERA5-Land Climate + `5` Soil Texture & Spatial Coordinates + `3` Physical Domain Interactions + `3` Spatial Trend Polynomials).
- **Spatial Centering Origin (fitted on full `N = 909`):** $(\bar{\phi}, \bar{\lambda}) = (14.664191^\circ\text{ N}, \; 79.777472^\circ\text{ E})$. During 5-fold CV, spatial-block CV, nested `GridSearchCV`, and historical cross-cycle OOF, $(\bar{\phi}_f, \bar{\lambda}_f)$ is fitted **strictly inside each training fold**.

| Component | Algorithm | Unified Production Hyperparameters | Target Transform / Weighting | Exact `GridSearchCV` Search Grid, Scorer & Inner CV |
| :--- | :--- | :--- | :--- | :--- |
| **Head A (Continuous Regressor)** | `ExtraTreesRegressor` | `n_estimators=400`, `max_depth=16`, `min_samples_leaf=2`, `max_features=0.65`, `random_state=42` | $\ln(1+y)$ via `TransformedTargetRegressor` for `P` & `K`; raw scale for `N` & `OC` | **Inner CV:** `3-Fold Random Shuffled (seed=42)` (random CV, *not* spatial-block CV)<br>**Scorer:** `r2` (`R²` variance explained)<br>**Grid:** `regressor__n_estimators: [300, 400]`, `regressor__max_depth: [12, 16]`, `regressor__max_features: [0.65, 'sqrt']` |
| **Head B (ICAR Tier Classifier)** | `ExtraTreesClassifier` | `n_estimators=350`, `max_depth=14`, `min_samples_leaf=2`, `max_features=0.65`, `random_state=42` | `class_weight='balanced'` | **Inner CV:** `3-Fold Random Shuffled (seed=42)` (random CV, *not* spatial-block CV)<br>**Scorer:** `accuracy` (3-class ICAR tier accuracy)<br>**Grid:** `classifier__n_estimators: [250, 350]`, `classifier__max_depth: [12, 14]`, `classifier__class_weight: ['balanced']` |
| **Tier 4 Quantile Uncertainty** | Unified `ExtraTreesRegressor` Ensemble (`400` trees) | Same unified regressor (`n_estimators=400`, `max_depth=16`, `min_samples_leaf=2`, `max_features=0.65`) | Empirical 5th/95th & 2.5th/97.5th percentiles across all 400 fitted estimators + Post-$\Delta$ Historical OOF CQR | Zero target-year calibration split ($\hat{q}_{\text{conf}} = \max(0, \dots)$ fitted strictly on `2023–25` cross-cycle OOF residuals, `N_hist = 1,850`) |

---

## 2. Production 5-Fold Cross-Validation Performance (`N = 909`, `45` Features, Fold-Isolated Preprocessing)

Source: [`05_Production_Models/production_master_metrics_summary.csv`](05_Production_Models/production_master_metrics_summary.csv) & [`05_Production_Models/cross_validation_metrics_45_features.csv`](05_Production_Models/cross_validation_metrics_45_features.csv)

| Target | Unit | $R^2$ | Adjusted $R^2$ ($p=45$) | Pearson $r$ | $1 - \text{NRMSE}$ | **ICAR Class Acc (%)** | Safe-Tier Agree (%) | Agronomic Tol ($\le \pm 15\%$) | RMSE | MAE | RPIQ | RPD | Lin's CCC | Bias (MBE) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Nitrogen ($N$)** | kg/ha | **0.5978** | 0.5768 | **0.7742** | 88.27% | **96.59%** | **100.00%** | 80.97% | 49.711 | 35.590 | 2.515 | 1.578 | 0.7385 | +0.198 |
| **Phosphorus ($P$)** | kg/ha | **0.2958** | 0.2591 | **0.5680** | 95.02% | **70.41%** | **93.18%** | 98.35% | 27.047 | 10.832 | 0.710 | 1.192 | 0.4568 | -5.059 |
| **Potassium ($K$)** | kg/ha | **0.6863** | 0.6699 | **0.8382** | 85.00% | **78.66%** | **96.59%** | 79.54% | 95.121 | 56.454 | 2.584 | 1.787 | 0.8114 | -20.911 |
| **Organic Carbon ($OC$)** | % | **0.2936** | 0.2568 | **0.5456** | 93.56% | **86.69%** | **96.81%** | 96.26% | 0.192 | 0.110 | 1.199 | 1.190 | 0.4846 | +0.002 |

*Operational Scope Note:* Random 5-fold CV estimates performance under **within-network spatial interpolation**; because field locations are spatially clustered, these metrics cannot be interpreted as extrapolation to unsampled geographic sectors (see Section 5 for spatial-block CV and Moran's $I$).

---

## 3. Nested `GridSearchCV` Outer-Fold Stability (`hyperparameter_grid_search_log.csv`)

- **Nested Protocol:** Outer 5-fold random shuffled CV (`seed=42`, fold-isolated spatial centering/imputation/scaling) with inner `3-Fold Random Shuffled (seed=42)` grid search.
- **Inner 3-Fold Score Ranges & Selected Winners Across 20 Outer Fits (4 targets $\times$ 5 folds):**
  - **Head A (`Regressor`, `r2`):** `N`: `0.4883 – 0.5299` | `P`: `0.3796 – 0.4631` | `K`: `0.6954 – 0.7303` | `OC`: `0.2343 – 0.2890` (`max_features=0.65` selected in 20/20 folds; `max_depth=16` in 18/20 folds; `n_estimators=400` in 14/20 folds).
  - **Head B (`Classifier`, `accuracy`):** `N`: `0.9492 – 0.9684` | `P`: `0.6410 – 0.7070` | `K`: `0.7606 – 0.7813` | `OC`: `0.8570 – 0.8638` (`class_weight='balanced'`).

---

## 4. Stage 3 Feature Engineering, Multicollinearity (VIF) & 6-Tier Ablation

### 4.1 6-Tier Incremental SCORPAN Ablation (`zayani_ablation_master_45_features.csv`)

Evaluated under fold-isolated preprocessing 5-fold CV with unified 400-tree `ExtraTreesRegressor` ($R^2$):

| Target | Tier 1: S2 Bands (12) | Tier 2: + Indices (20) | Tier 3: + Terrain (27) | Tier 4: + Climate (34) | Tier 5: + Texture/Space (39) | Tier 6: + Interactions/Poly (45) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Nitrogen ($N$)** | 0.2005 | 0.2842 | 0.3928 | 0.5125 | 0.5808 | **0.5978** |
| **Phosphorus ($P$)** | 0.0005 | 0.0184 | 0.0605 | 0.2245 | 0.2714 | **0.2958** |
| **Potassium ($K$)** | 0.0392 | 0.0482 | 0.2109 | 0.6123 | 0.6715 | **0.6863** |
| **Organic Carbon ($OC$)** | 0.0477 | 0.1126 | 0.1479 | 0.2768 | **0.2978** | 0.2936 |

### 4.2 Feature Strategy Comparison (`master_comparison_all_nutrients.csv`)

| Target | All 45 SCORPAN ($R^2$, RMSE) | In-Fold PCA 95% Var (`15.8` dims, $R^2$, RMSE) | In-Fold Consensus `ET-MDI ∩ ET-RFE` (Avg Dims, $R^2$, RMSE) |
| :--- | :---: | :---: | :---: |
| **Nitrogen ($N$)** | 0.5978 (`49.711`) | 0.4393 (`58.693`) | **0.6044** (`8.8` feats, `49.300`) |
| **Phosphorus ($P$)** | 0.2958 (`27.047`) | 0.1733 (`29.306`) | **0.3171** (`8.0` feats, `26.635`) |
| **Potassium ($K$)** | 0.6863 (`95.121`) | 0.4413 (`126.949`) | **0.7184** (`8.4` feats, `90.131`) |
| **Organic Carbon ($OC$)** | **0.2936** (`0.192`) | 0.2029 (`0.204`) | 0.2727 (`7.4` feats, `0.195`) |

### 4.3 Multicollinearity Screening & In-Fold Collinearity Pruning (`vif_multicollinearity_45_features.csv` & `collinearity_pruning_benchmark.csv`)

- **VIF Summary (`45` features):** **`36 / 45`** features exceed $\text{VIF} > 5$; **`33 / 45`** exceed $\text{VIF} > 10$; **`47`** pairs exceed $|r| > 0.85$.
- **Features with $\text{VIF} \le 5$:** `Aspect_Sin` (4.95), `Hillshade` (4.93), `B1` (4.33), `Cumulative_Integral_NDVI` (3.44), `TWI` (2.99), `EVI` (2.98), `Slope_deg` (2.85), `Aspect_Cos` (1.24), `Terrain_Curvature` (1.10).
- **In-Fold Pruning Protocol (`|r| <= 0.85`, `VIF <= 5`):** Retains an average of **`20.0`** orthogonal features inside training folds (after in-fold collinearity pruning).

| Target | Model | Before (`45`) $R^2$ | Before RMSE | After (`20.0`) $R^2$ | After RMSE | $\Delta R^2$ (After − Before) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Nitrogen ($N$)** | `ExtraTrees` | 0.5978 | 49.711 | **0.6129** | 48.765 | **+0.0152** |
| **Nitrogen ($N$)** | `Ridge` | 0.2834 | 66.351 | 0.2558 | 67.615 | -0.0275 |
| **Nitrogen ($N$)** | `PLSR` | 0.2756 | 66.710 | 0.2538 | 67.707 | -0.0218 |
| **Phosphorus ($P$)** | `ExtraTrees` | **0.2958** | 27.047 | 0.2850 | 27.254 | -0.0108 |
| **Phosphorus ($P$)** | `Ridge` | -0.0379 | 32.837 | -0.0428 | 32.914 | -0.0048 |
| **Phosphorus ($P$)** | `PLSR` | -0.0082 | 32.364 | -0.0049 | 32.310 | +0.0034 |
| **Potassium ($K$)** | `ExtraTrees` | 0.6863 | 95.121 | **0.6873** | 94.975 | **+0.0010** |
| **Potassium ($K$)** | `Ridge` | 0.1739 | 154.371 | 0.1149 | 159.784 | -0.0590 |
| **Potassium ($K$)** | `PLSR` | 0.2319 | 148.855 | 0.1364 | 157.838 | -0.0955 |
| **Organic Carbon ($OC$)** | `ExtraTrees` | 0.2936 | 0.192 | **0.3040** | 0.190 | **+0.0104** |
| **Organic Carbon ($OC$)** | `Ridge` | 0.0434 | 0.223 | 0.0340 | 0.224 | -0.0094 |
| **Organic Carbon ($OC$)** | `PLSR` | 0.0341 | 0.224 | 0.0476 | 0.223 | +0.0135 |

---

## 5. Spatial-Block CV (`GroupKFold`), Coordinate Ablation, Moran's I & Paired t-Tests

### 5.1 Spatial Block Partitioning & Full Metrics (`spatial_block_cv_metrics.csv`)

- **K-Means Spatial Clusters (`K=5`):** Cluster sizes `112, 209, 190, 256, 142` across SPSR Nellore District.
- **Minimum adjacent block-boundary separation:** **`3.231 km`**.
- **Centroid-to-centroid separation:** **`24.69 km` min** to **`112.94 km` max**.

| Target | Unit | Random CV $R^2$ | **Spatial Block CV $R^2$** | Spatial $R^2$ Penalty | Random RMSE | **Spatial RMSE** | Random MAE | **Spatial MAE** | Spatial Pearson $r$ | Random ICAR Acc | **Spatial ICAR Acc** | **Spatial Safe-Tier** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Nitrogen ($N$)** | kg/ha | 0.5978 | **-0.2046** | 0.8023 | 49.711 | **86.026** | 35.590 | **68.379** | 0.2133 | 96.59% | **80.53%** | **100.00%** |
| **Phosphorus ($P$)** | kg/ha | 0.2958 | **-0.1151** | 0.4109 | 27.047 | **34.036** | 10.832 | **17.817** | -0.1465 | 70.41% | **35.20%** | **91.86%** |
| **Potassium ($K$)** | kg/ha | 0.6863 | **-0.5739** | 1.2602 | 95.121 | **213.079** | 56.454 | **172.425** | -0.3599 | 78.66% | **28.93%** | **56.66%** |
| **Organic Carbon ($OC$)** | % | 0.2936 | **-0.0376** | 0.3312 | 0.192 | **0.233** | 0.110 | **0.162** | 0.0526 | 86.69% | **85.26%** | **95.05%** |

### 5.2 Spatial Coordinate Ablation (`45` With Coords vs. `40` Physical-Only, `spatial_coordinate_ablation.csv`)

Dropping the 5 position terms (`Latitude`, `Longitude`, `Spatial_Lat2`, `Spatial_Lon2`, `Spatial_Lat_Lon`):

| Target | Random $R^2$ (45 vs. 40) | Random Coord Gain ($\Delta R^2$) | Spatial $R^2$ (45 vs. 40) | Spatial RMSE (45 vs. 40) | Spatial ICAR Acc (45 vs. 40) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Nitrogen ($N$)** | 0.5978 vs. 0.5614 | +0.0364 | -0.2046 vs. **-0.0406** | 86.026 vs. **79.956** | 80.53% vs. **80.75%** |
| **Phosphorus ($P$)** | 0.2958 vs. 0.2364 | +0.0594 | -0.1151 vs. **-0.1141** | 34.036 vs. **34.021** | **35.20%** vs. 34.87% |
| **Potassium ($K$)** | 0.6863 vs. 0.6515 | +0.0348 | -0.5739 vs. **-0.4217** | 213.079 vs. **202.513** | 28.93% vs. **29.81%** |
| **Organic Carbon ($OC$)** | 0.2936 vs. 0.2777 | +0.0159 | **-0.0376** vs. -0.0665 | **0.233** vs. 0.236 | **85.26%** vs. 84.93% |

### 5.3 Moran's I Spatial Autocorrelation on Validation Residuals (`morans_i_spatial_residuals.csv`, $k = 8$ Inverse-Distance Weights)

| Target | Random 5-Fold CV ($I$, $Z$, $p$) | Spatial-Block 45-Feat ($I$, $Z$, $p$) | Spatial-Block 40-Physical ($I$, $Z$, $p$) |
| :--- | :---: | :---: | :---: |
| **Nitrogen ($N$)** | $I = 0.0980$, $Z = 5.161$, $p = 2.46 \times 10^{-7}$ | $I = 0.6569$, $Z = 34.223$, $p < 10^{-16}$ | $I = 0.6297$, $Z = 32.807$, $p < 10^{-16}$ |
| **Phosphorus ($P$)** | $I = 0.0663$, $Z = 3.906$, $p = 9.39 \times 10^{-5}$ | $I = 0.4427$, $Z = 24.027$, $p < 10^{-16}$ | $I = 0.4313$, $Z = 23.420$, $p < 10^{-16}$ |
| **Potassium ($K$)** | $I = 0.1456$, $Z = 7.648$, $p = 2.04 \times 10^{-14}$ | $I = 0.8529$, $Z = 44.402$, $p < 10^{-16}$ | $I = 0.8327$, $Z = 43.350$, $p < 10^{-16}$ |
| **Organic Carbon ($OC$)** | $I = 0.0644$, $Z = 3.498$, $p = 4.68 \times 10^{-4}$ | $I = 0.4527$, $Z = 23.895$, $p < 10^{-16}$ | $I = 0.4602$, $Z = 24.290$, $p < 10^{-16}$ |

### 5.4 Paired t-Tests Across 5 Spatial CV Fold RMSEs (`spatial_block_paired_ttest.csv`, `df = 4`)

All differences are **directional** rather than statistically significant at $\alpha = 0.05$ (`p > 0.05` for all 12 comparisons, `df = 4`):

| Target | `ExtraTrees` Mean Spatial RMSE | `Random Forest` (Mean RMSE, $t$, $p$) | `Ridge` (Mean RMSE, $t$, $p$) | `PLSR` (Mean RMSE, $t$, $p$) |
| :--- | :---: | :---: | :---: | :---: |
| **Nitrogen ($N$)** | **85.308** | 94.960 ($t = -1.0480$, $p = 0.3538$) | 94.609 ($t = -0.5701$, $p = 0.5991$) | 105.975 ($t = -2.5752$, $p = 0.0616$) |
| **Phosphorus ($P$)** | 32.584 | 32.747 ($t = -0.3163$, $p = 0.7676$) | **32.129** ($t = +1.4669$, $p = 0.2163$) | 37.176 ($t = -2.5149$, $p = 0.0657$) |
| **Potassium ($K$)** | **207.564** | 229.348 ($t = -1.5973$, $p = 0.1855$) | 264.358 ($t = -1.5165$, $p = 0.2040$) | 347.846 ($t = -2.3410$, $p = 0.0793$) |
| **Organic Carbon ($OC$)** | **0.223** | 0.243 ($t = -2.2147$, $p = 0.0912$) | 0.227 ($t = -0.6784$, $p = 0.5347$) | 0.339 ($t = -2.1894$, $p = 0.0938$) |

---

## 6. Out-of-Time Temporal Generalization (`2023–25` $\to$ `2025–26`) & Few-Shot Calibration (`K = 25`)

- **Train-Only Tukey Extreme Fence (`D_train` `N = 1,900`, zero test-set peeking):** $Q_1 = 100.0$, $Q_3 = 176.0$, $\text{IQR} = 76.0 \implies F_{\text{train}} = Q_3 + 3 \cdot \text{IQR} = \mathbf{404.0\text{ kg/ha}}$. Applied identically to `D_test` (`N = 938`), flagging and winsorizing 7 extreme Nitrogen records (including one anomalous Nitrogen record of `1796.0 kg/ha` in the `2025–26` cycle winsorized to `404.0 kg/ha`).
- **Mutual Multi-Year Feature Set:** **`39`** covariates (`12` bands + mutual indices/topography/climate/texture + `Clay_x_Moisture` + `BSI_div_NDVI` + train-centered / fold-centered spatial polynomials).

### 6.1 Uncalibrated Out-of-Time `2025–26` Benchmark (`N = 938`, `temporal_validation_metrics.csv`)

| Target | Model | $R^2$ | Pearson $r$ | RMSE | MAE | RPD |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Nitrogen ($N$)** | **`ExtraTrees`** | -0.0609 | -0.1207 | 85.724 | 68.693 | 0.971 |
| **Nitrogen ($N$)** | `Random Forest` | -0.0583 | -0.0002 | 85.621 | 68.133 | 0.972 |
| **Nitrogen ($N$)** | `Ridge` | **-0.0113** | -0.0088 | **83.699** | **67.218** | **0.994** |
| **Nitrogen ($N$)** | `PLSR` | -0.0212 | -0.0298 | 84.105 | 68.036 | 0.990 |
| **Phosphorus ($P$)** | **`ExtraTrees`** | -0.0807 | -0.0356 | 28.609 | 20.260 | 0.962 |
| **Phosphorus ($P$)** | `Random Forest` | **-0.0432** | -0.0256 | **28.108** | **17.639** | **0.979** |
| **Phosphorus ($P$)** | `Ridge` | -0.3039 | +0.0811 | 31.425 | 26.182 | 0.876 |
| **Phosphorus ($P$)** | `PLSR` | -0.6250 | +0.0803 | 35.081 | 30.533 | 0.784 |
| **Potassium ($K$)** | **`ExtraTrees`** | -0.2948 | -0.1364 | 203.610 | 160.734 | 0.879 |
| **Potassium ($K$)** | `Random Forest` | -0.2990 | -0.0185 | 203.940 | 158.726 | 0.877 |
| **Potassium ($K$)** | `Ridge` | -0.2120 | -0.2402 | 196.986 | **155.476** | 0.908 |
| **Potassium ($K$)** | `PLSR` | **-0.1052** | -0.1534 | **188.108** | 155.949 | **0.951** |
| **Organic Carbon ($OC$)** | **`ExtraTrees`** | -0.8714 | -0.0703 | 0.315 | 0.276 | 0.731 |
| **Organic Carbon ($OC$)** | `Random Forest` | -1.5039 | -0.0850 | 0.365 | 0.315 | 0.632 |
| **Organic Carbon ($OC$)** | `Ridge` | **-0.6523** | -0.0904 | **0.296** | **0.259** | **0.778** |
| **Organic Carbon ($OC$)** | `PLSR` | -1.1474 | -0.0925 | 0.338 | 0.296 | 0.682 |

### 6.2 Few-Shot $K = 25$ Seasonal Anchor Adaptation (`few_shot_calibration_metrics.csv`, `N = 913` Remaining)

| Model | Target | Seasonal Offset ($\Delta$) | Raw $R^2$ | Calibrated $R^2$ | Raw RMSE | Calibrated RMSE | **RMSE Red (%)** | Raw MAE | Calibrated MAE | Pearson $r$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`ExtraTrees`** | **Nitrogen ($N$)** | $+3.6452$ kg/ha | -0.0626 | **-0.0559** | 86.26 | **85.99** | **0.3%** | 69.08 | 69.14 | -0.1254 |
| **`ExtraTrees`** | **Phosphorus ($P$)** | $-5.4101$ kg/ha | -0.0777 | **-0.0656** | 28.73 | **28.57** | **0.6%** | 20.28 | **18.37** | -0.0326 |
| **`ExtraTrees`** | **Potassium ($K$)** | $+112.7024$ kg/ha | -0.2956 | **-0.1001** | 202.96 | **187.01** | **7.9%** | 159.99 | 164.92 | -0.1460 |
| **`ExtraTrees`** | **Organic Carbon ($OC$)** | $-0.1876$ % | -0.8607 | **-0.1994** | 0.32 | **0.25** | **19.7%** | 0.28 | **0.20** | -0.0649 |
| `Random Forest` | Nitrogen ($N$) | $+12.1370$ kg/ha | -0.0578 | -0.0262 | 86.06 | 84.77 | 1.5% | 68.41 | 68.33 | +0.0015 |
| `Random Forest` | Phosphorus ($P$) | $+1.8184$ kg/ha | -0.0429 | -0.0362 | 28.26 | 28.17 | 0.3% | 17.64 | 18.23 | -0.0252 |
| `Random Forest` | Potassium ($K$) | $+122.6224$ kg/ha | -0.2971 | -0.0639 | 203.07 | 183.91 | 9.4% | 157.79 | 162.05 | -0.0215 |
| `Random Forest` | Organic Carbon ($OC$) | $-0.2610$ % | -1.4802 | -0.4222 | 0.36 | 0.28 | 24.3% | 0.31 | 0.21 | -0.0783 |

---

## 7. Zero-Leakage Historical OOF Post-$\Delta$ Conformalized Quantile Regression (CQR)

Source: [`uncertainty_bounds_cqr_comparison.csv`](04_Model_Validation/pedometric_evaluation/results/csv/uncertainty_bounds_cqr_comparison.csv) & [`uncertainty_bounds_quantile_rf.csv`](04_Model_Validation/pedometric_evaluation/results/csv/uncertainty_bounds_quantile_rf.csv)

- **Zero-Leakage Protocol:** $\hat{q}_{\text{conf}} = \max(0, \dots)$ is fitted strictly on **historical cross-cycle out-of-fold post-$\Delta$ residuals** (`2023–24 <-> 2024–25`, pooled $N_{\text{hist}} = 1,850$) using empirical percentiles of all `400` trees from the unified `ExtraTreesRegressor`, leaving zero leakage from the 2025–26 evaluation year ($N_{\text{test}} = 913$ remaining records after the $K = 25$ anchor draw).
- **Advisory Guardrail:** Wide Potassium uncertainty intervals (`MPIW > 600 kg/ha`) trigger `"Laboratory soil test recommended"` automatically in the uncertainty output metadata; observed 90% Potassium `MPIW` is `476.498 kg/ha` (`Standard uncertainty bounds`).

| Target | Unit | $\Delta$ | Nominal Target | Post-$\Delta$ Raw ET PICP (%) | Post-$\Delta$ Raw ET MPIW | Historical OOF $\hat{q}_{\text{conf}}$ | **CQR Calibrated PICP (%)** | CQR Calibrated MPIW | Coverage Status & Advisory |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Nitrogen ($N$)** | kg/ha | +3.645 | **90.0%** | 63.86% | 166.271 | **+20.1845** | **76.23%** | 206.640 | Under-covers 90% (2025–26 variance > 2023–25) |
| **Nitrogen ($N$)** | kg/ha | +3.645 | **95.0%** | 73.27% | 195.606 | **+27.8861** | **84.99%** | 251.370 | Under-covers 95% (2025–26 variance > 2023–25) |
| **Phosphorus ($P$)** | kg/ha | -5.410 | **90.0%** | 98.69% | 140.907 | **+47.9082** | **99.67%** | 188.838 | **Full Coverage ($\ge 90\%$)** |
| **Phosphorus ($P$)** | kg/ha | -5.410 | **95.0%** | 99.56% | 152.153 | **+58.6979** | **99.67%** | 210.851 | **Full Coverage ($\ge 95\%$)** |
| **Potassium ($K$)** | kg/ha | +112.702 | **90.0%** | 44.91% | 370.115 | **+53.1916** | **63.31%** | 476.498 | Under-covers 90%; Standard bounds (`MPIW <= 600`) |
| **Potassium ($K$)** | kg/ha | +112.702 | **95.0%** | 51.48% | 432.520 | **+62.4194** | **73.82%** | 557.358 | Under-covers 95%; Standard bounds (`MPIW <= 600`) |
| **Organic Carbon ($OC$)** | % | -0.188 | **90.0%** | 94.96% | 0.885 | **+0.0875** | **96.93%** | 0.984 | **Full Coverage ($\ge 90\%$)** |
| **Organic Carbon ($OC$)** | % | -0.188 | **95.0%** | 96.93% | 1.028 | **+0.1013** | **98.25%** | 1.131 | **Full Coverage ($\ge 95\%$)** |

*Honest Coverage Assessment:* Under strict zero-leakage historical calibration, `P` (`99.67%` at 90% and 95%) and `OC` (`96.93%` / `98.25%`) achieve full nominal coverage, whereas `N` (`76.23%` / `84.99%`) and `K` (`63.31%` / `73.82%`) remain below nominal 90% / 95% targets because out-of-time 2025–26 residual dispersion exceeds historical 2023–25 cross-cycle variance (exchangeability shift).

---

## 8. Tier 5 MAPE Pathology Verification (`tier5_metrics_demonstration.csv`)

- **Organic Carbon (`<= 0.19 %`):** Low-range $\text{MAE} = 0.414\%$, **$\text{MAPE} = 424.0\%$** vs. upper-range $\text{MAE} = 0.229\%$, $\text{MAPE} = 69.1\%$.
- **Phosphorus (`<= 8.40 kg/ha`):** Low-range $\text{MAE} = 23.928\text{ kg/ha}$, **$\text{MAPE} = 1062.0\%$** vs. upper-range $\text{MAE} = 18.964\text{ kg/ha}$, $\text{MAPE} = 75.7\%$.

---

## 9. ANGRAU Stoichiometry & Production CLI Verification (`forecast_2026_2027.py`)

Verified across `Paddy`, `Groundnut`, and `Cotton` using `sample_input_template.csv` (`3` farm plots):
- **Paddy:** Coupled DAP-first mass balance (`50 N : 25 P2O5 : 16 K2O kg/acre`; $N_{\text{DAP}} = 0.18 \times \text{DAP}$ credited before Urea $\div 0.46$; MOP $\div 0.60$). Plot 0 (`Low N, High P, High K`): `119.7 Urea, 41.2 DAP, 20.0 MOP kg/acre`.
- **Groundnut:** Pre-converted commercial baseline (`45 DAP, 15 Urea, 25 MOP kg/acre` scaled by ICAR tier multipliers `1.25 / 1.00 / 0.75`). Plot 0 (`Low N, High P, High K`): `18.8 Urea, 33.8 DAP, 18.8 MOP kg/acre`.
- **Cotton / General:** Pre-converted commercial baseline (`50 DAP, 45 Urea, 20 MOP kg/acre` scaled by `1.25 / 1.00 / 0.75`). Plot 0 (`Low N, High P, High K`): `56.2 Urea, 37.5 DAP, 15.0 MOP kg/acre`.
