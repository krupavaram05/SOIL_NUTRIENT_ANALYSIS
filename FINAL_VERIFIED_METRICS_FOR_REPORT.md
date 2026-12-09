# Final Verified Metrics Summary (`SOIL_NUTRIENT_ANALYSIS`)

> **Verification Status:** All pipelines (`03_Feature_Engineering/`, `04_Model_Validation/`, `05_Production_Models/`) were executed end-to-end with `random_state=42`, unified `ExtraTrees` base learners (`400` trees regressor / `350` trees classifier), strict in-fold spatial centering, train-only Tukey extreme outlier winsorization (`F_train = 404.0 kg/ha`), and zero-leakage historical cross-cycle out-of-fold CQR calibration. Zero project nickname references remain in generated outputs or metadata.

---

## 1. Confirmed Feature Schema & Unified Model Architecture (Table 3.5)

- **Raw Mutual Satellite/Terrain/Climate/Texture Inputs:** `39` baseline covariates (`39` mutual across 3 annual cycles; `45` engineered features on full `N=909` production matrix).
- **Production SCORPAN Feature Count (`N=909`):** **`45`** (`12` Sentinel-2 Bands + `8` Spectral Indices + `7` Topographic/Geomorphometric + `7` ERA5-Land Climate + `5` Soil Texture & Spatial Coordinates + `3` Physical Domain Interactions + `3` Spatial Trend Polynomials).
- **Production Spatial Centering Origin (fitted on full `N=909`):** $(\bar{\phi}, \bar{\lambda}) = (14.664191^\circ\text{ N}, \; 79.777472^\circ\text{ E})$. During 5-fold CV, spatial-block CV, nested tuning, and historical cross-cycle OOF, $(\bar{\phi}_f, \bar{\lambda}_f)$ is fitted **strictly inside each training fold**.

| Component | Algorithm | Unified Hyperparameters | Target Transform / Weighting | Nested `GridSearchCV` Search Grid & Inner CV |
| :--- | :--- | :--- | :--- | :--- |
| **Head A (Continuous Regressor)** | `ExtraTreesRegressor` | `n_estimators=400`, `max_depth=16`, `min_samples_leaf=2`, `max_features=0.65`, `random_state=42` | $\ln(1+y)$ via `TransformedTargetRegressor` for `P` & `K`; raw scale for `N` & `OC` | **Inner CV:** `3-Fold Random Shuffled (seed=42)`<br>**Grid:** `n_estimators: [300, 400]`, `max_depth: [12, 16]`, `max_features: [0.65, 'sqrt']` |
| **Head B (ICAR Tier Classifier)** | `ExtraTreesClassifier` | `n_estimators=350`, `max_depth=14`, `min_samples_leaf=2`, `max_features=0.65`, `random_state=42` | `class_weight='balanced'` | **Inner CV:** `3-Fold Random Shuffled (seed=42)`<br>**Grid:** `n_estimators: [250, 350]`, `max_depth: [12, 14]`, `class_weight: ['balanced']` |
| **Tier 4 Quantile Uncertainty** | Unified `ExtraTreesRegressor` Tree Ensemble (`400` trees) | Same unified regressor (`n_estimators=400`, `max_depth=16`, `min_samples_leaf=2`, `max_features=0.65`) | Empirical quantiles across all 400 fitted estimators + Post-$\Delta$ Historical OOF CQR | Zero target-year calibration split (`q_conf` fitted on `2023–25` cross-cycle OOF `N=1,850`) |

---

## 2. Production 5-Fold Cross-Validation Performance (`N = 909`, `45` SCORPAN Features)

Source: [`05_Production_Models/production_master_metrics_summary.csv`](05_Production_Models/production_master_metrics_summary.csv) & [`05_Production_Models/cross_validation_metrics_45_features.csv`](05_Production_Models/cross_validation_metrics_45_features.csv)

| Target | Unit | $R^2$ | Pearson $r$ | $1 - \text{NRMSE}$ | **ICAR Class Acc (%)** | Safe-Tier Agree (%) | Agronomic Tol ($\le \pm 15\%$) | RMSE | MAE | RPIQ | RPD | Lin's CCC | Bias (MBE) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Nitrogen ($N$)** | kg/ha | **0.5978** | **0.7742** | 88.27% | **96.59%** | **100.00%** | 80.97% | 49.711 | 35.590 | 2.515 | 1.578 | 0.7385 | +0.198 |
| **Phosphorus ($P$)** | kg/ha | **0.2958** | **0.5680** | 95.02% | **70.41%** | **93.18%** | 98.35% | 27.047 | 10.832 | 0.710 | 1.192 | 0.4568 | -5.059 |
| **Potassium ($K$)** | kg/ha | **0.6863** | **0.8382** | 85.00% | **78.66%** | **96.59%** | 79.54% | 95.121 | 56.454 | 2.584 | 1.787 | 0.8114 | -20.911 |
| **Organic Carbon ($OC$)** | % | **0.2936** | **0.5456** | 93.56% | **86.69%** | **96.81%** | 96.26% | 0.192 | 0.110 | 1.199 | 1.190 | 0.4846 | +0.002 |

---

## 3. Nested `GridSearchCV` Outer-Fold Stability (`hyperparameter_grid_search_log.csv`)

- **Nested Protocol:** Outer 5-Fold shuffled CV (`seed=42`, in-fold spatial centering) with inner `3-Fold Random Shuffled (seed=42)` tuning (`scorer = R2` for Head A; `scorer = accuracy` for Head B).
- **Mean Inner 3-Fold Score Ranges:**
  - **Head A (`Regressor`):** `N`: `0.4883 – 0.5299` | `P`: `0.3796 – 0.4631` | `K`: `0.6954 – 0.7303` | `OC`: `0.2343 – 0.2890` (all `max_features=0.65` selected in 20/20 folds; `n_estimators=400` in 14/20 folds; `max_depth=16` in 18/20 folds).
  - **Head B (`Classifier`):** `N`: `0.9492 – 0.9684` | `P`: `0.6410 – 0.7070` | `K`: `0.7606 – 0.7813` | `OC`: `0.8570 – 0.8638` (`class_weight='balanced'`).

---

## 4. Stage 3 Feature Engineering, Multicollinearity (VIF) & 6-Tier Ablation

### 4.1 6-Tier Incremental SCORPAN Ablation (`zayani_ablation_master_45_features.csv`)

Evaluated strictly in-fold with unified 400-tree `ExtraTreesRegressor` ($R^2$):

| Target | Tier 1: S2 Bands (12) | Tier 2: + Indices (20) | Tier 3: + Terrain (27) | Tier 4: + Climate (34) | Tier 5: + Texture/Space (39) | Tier 6: + Interactions/Poly (45) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Nitrogen ($N$)** | 0.2005 | 0.2842 | 0.3928 | 0.5125 | 0.5808 | **0.5978** |
| **Phosphorus ($P$)** | 0.0005 | 0.0184 | 0.0605 | 0.2245 | 0.2714 | **0.2958** |
| **Potassium ($K$)** | 0.0392 | 0.0482 | 0.2109 | 0.6123 | 0.6715 | **0.6863** |
| **Organic Carbon ($OC$)** | 0.0477 | 0.1126 | 0.1479 | 0.2768 | **0.2978** | 0.2936 |

### 4.2 Feature Strategy Comparison (`master_comparison_all_nutrients.csv`)

| Target | All 45 SCORPAN ($R^2$) | In-Fold PCA 95% Var (`~15.8` dims, $R^2$) | In-Fold Consensus `ET-MDI ∩ ET-RFE` (Avg Dims, $R^2$) |
| :--- | :---: | :---: | :---: |
| **Nitrogen ($N$)** | 0.5978 (RMSE 49.711) | 0.4393 (RMSE 58.693) | **0.6044** (`8.8` feats, RMSE 49.300) |
| **Phosphorus ($P$)** | 0.2958 (RMSE 27.047) | 0.1733 (RMSE 29.306) | **0.3171** (`8.0` feats, RMSE 26.635) |
| **Potassium ($K$)** | 0.6863 (RMSE 95.121) | 0.4413 (RMSE 126.949) | **0.7184** (`8.4` feats, RMSE 90.131) |
| **Organic Carbon ($OC$)** | **0.2936** (RMSE 0.192) | 0.2029 (RMSE 0.204) | 0.2727 (`7.4` feats, RMSE 0.195) |

### 4.3 Multicollinearity Screening & Pruning Benchmark (`vif_multicollinearity_45_features.csv` & `collinearity_pruning_benchmark.csv`)

- **VIF Summary (`45` features):** **`36 / 45`** features exceed $\text{VIF} > 5$; **`33 / 45`** exceed $\text{VIF} > 10$; **`47`** pairs exceed $|r| > 0.85$.
- **Unconstrained Non-Collinear Features ($\text{VIF} \le 5$):** `Aspect_Sin` (4.95), `Hillshade` (4.93), `B1` (4.33), `Cumulative_Integral_NDVI` (3.44), `TWI` (2.99), `EVI` (2.98), `Slope_deg` (2.85), `Aspect_Cos` (1.24), `Terrain_Curvature` (1.10).

| Target | ExtraTrees `45 -> ~20` ($\Delta R^2$) | Ridge `45 -> ~20` ($\Delta R^2$) | PLSR `45 -> ~20` ($\Delta R^2$) |
| :--- | :---: | :---: | :---: |
| **Nitrogen ($N$)** | $0.5978 \to 0.6129$ (**+0.0152**) | $0.2834 \to 0.2558$ (-0.0275) | $0.2756 \to 0.2538$ (-0.0218) |
| **Phosphorus ($P$)** | $0.2958 \to 0.2850$ (-0.0108) | $-0.0379 \to -0.0428$ (-0.0048) | $-0.0082 \to -0.0049$ (+0.0034) |
| **Potassium ($K$)** | $0.6863 \to 0.6873$ (**+0.0010**) | $0.1739 \to 0.1149$ (-0.0590) | $0.2319 \to 0.1364$ (-0.0955) |
| **Organic Carbon ($OC$)** | $0.2936 \to 0.3040$ (**+0.0104**) | $0.0434 \to 0.0340$ (-0.0094) | $0.0341 \to 0.0476$ (+0.0135) |

---

## 5. Spatial-Block CV, Coordinate Ablation, Moran's I & Paired t-Tests

### 5.1 Spatial Block Partitioning & Separation Distance (`spatial_block_cv_metrics.csv`)

- **K-Means Spatial Clusters (`K=5`):** Cluster sizes `112, 209, 190, 256, 142` across SPSR Nellore District.
- **Minimum boundary separation across adjacent spatial blocks:** **`3.231 km`**.
- **Centroid-to-centroid separation:** Minimum **`24.69 km`**, Maximum **`112.94 km`**.

| Target | Unit | Random CV $R^2$ | **Spatial Block CV $R^2$** | Spatial $R^2$ Penalty | Random ICAR Acc | **Spatial ICAR Acc** | Random Safe-Tier | **Spatial Safe-Tier** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Nitrogen ($N$)** | kg/ha | 0.5978 | -0.2046 | 0.8023 | 96.59% | **80.53%** | 100.00% | **100.00%** |
| **Phosphorus ($P$)** | kg/ha | 0.2958 | -0.1151 | 0.4109 | 70.41% | **35.20%** | 93.18% | **91.86%** |
| **Potassium ($K$)** | kg/ha | 0.6863 | -0.5739 | 1.2602 | 78.66% | **28.93%** | 96.59% | **56.66%** |
| **Organic Carbon ($OC$)** | % | 0.2936 | -0.0376 | 0.3312 | 86.69% | **85.26%** | 96.81% | **95.05%** |

### 5.2 Spatial Coordinate Ablation (`45` With Coords vs. `40` Physical-Only, `spatial_coordinate_ablation.csv`)

Removing the 5 coordinate features (`Latitude`, `Longitude`, `Spatial_Lat2`, `Spatial_Lon2`, `Spatial_Lat_Lon`) tests true pedological generalization vs. spatial interpolation:

| Target | Random CV $R^2$ (45 Coords) | Random CV $R^2$ (40 Physical) | Random Coord Skill Gain | Spatial CV RMSE (45 Coords) | Spatial CV RMSE (40 Physical) | Spatial ICAR Acc (45 vs. 40) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Nitrogen ($N$)** | 0.5978 | 0.5614 | +0.0364 | 86.026 | **79.956** | 80.53% vs. **80.75%** |
| **Phosphorus ($P$)** | 0.2958 | 0.2364 | +0.0594 | 34.036 | **34.021** | **35.20%** vs. 34.87% |
| **Potassium ($K$)** | 0.6863 | 0.6515 | +0.0348 | 213.079 | **202.513** | 28.93% vs. **29.81%** |
| **Organic Carbon ($OC$)** | 0.2936 | 0.2777 | +0.0159 | **0.233** | 0.236 | **85.26%** vs. 84.93% |

*Finding:* On 5-fold random CV, pure physical SCORPAN covariates retain almost all explanatory power (`R² = 0.5614` for `N`, `0.6515` for `K`), while under spatial-block holdout, dropping coordinates **reduces** RMSE for `N` (`86.03 -> 79.96`), `P` (`34.04 -> 34.02`), and `K` (`213.08 -> 202.51`) by eliminating coordinate extrapolation drift.

### 5.3 Moran's I Spatial Autocorrelation on Validation Residuals (`morans_i_spatial_residuals.csv`)

| Target | Random 5-Fold CV ($I$, $Z$, $p$) | Spatial-Block 45-Feat ($I$, $Z$, $p$) | Spatial-Block 40-Physical ($I$, $Z$, $p$) |
| :--- | :---: | :---: | :---: |
| **Nitrogen ($N$)** | $I = 0.0980$, $Z = 5.161$, $p = 2.46 \times 10^{-7}$ | $I = 0.6569$, $Z = 34.223$, $p < 10^{-15}$ | $I = 0.6297$, $Z = 32.807$, $p < 10^{-15}$ |
| **Phosphorus ($P$)** | $I = 0.0663$, $Z = 3.906$, $p = 9.39 \times 10^{-5}$ | $I = 0.4427$, $Z = 24.027$, $p < 10^{-15}$ | $I = 0.4313$, $Z = 23.420$, $p < 10^{-15}$ |
| **Potassium ($K$)** | $I = 0.1456$, $Z = 7.648$, $p = 2.04 \times 10^{-14}$ | $I = 0.8529$, $Z = 44.402$, $p < 10^{-15}$ | $I = 0.8327$, $Z = 43.350$, $p < 10^{-15}$ |
| **Organic Carbon ($OC$)** | $I = 0.0644$, $Z = 3.498$, $p = 4.68 \times 10^{-4}$ | $I = 0.4527$, $Z = 23.895$, $p < 10^{-15}$ | $I = 0.4602$, $Z = 24.290$, $p < 10^{-15}$ |

### 5.4 Paired t-Tests Across 5 Spatial CV Fold RMSEs (`spatial_block_paired_ttest.csv`)

| Target | `ExtraTrees` Mean Spatial RMSE | `Random Forest` ($t$, $p$) | `Ridge` ($t$, $p$) | `PLSR` ($t$, $p$) |
| :--- | :---: | :---: | :---: | :---: |
| **Nitrogen ($N$)** | **85.308** | 94.960 ($t = -1.0480$, $p = 0.3538$) | 94.609 ($t = -0.5701$, $p = 0.5991$) | 105.975 ($t = -2.5752$, $p = 0.0616$) |
| **Phosphorus ($P$)** | **32.584** | 32.747 ($t = -0.3163$, $p = 0.7676$) | 32.129 ($t = +1.4669$, $p = 0.2163$) | 37.176 ($t = -2.5149$, $p = 0.0657$) |
| **Potassium ($K$)** | **207.564** | 229.348 ($t = -1.5973$, $p = 0.1855$) | 264.358 ($t = -1.5165$, $p = 0.2040$) | 347.846 ($t = -2.3410$, $p = 0.0793$) |
| **Organic Carbon ($OC$)** | **0.223** | 0.243 ($t = -2.2147$, $p = 0.0912$) | 0.227 ($t = -0.6784$, $p = 0.5347$) | 0.339 ($t = -2.1894$, $p = 0.0938$) |

---

## 6. Out-of-Time Temporal Generalization (`2023–25` $\to$ `2025–26`) & Few-Shot Anchor Adaptation

- **Train-Only Tukey Extreme Fence (`D_train` `N=1,900`, zero test-set peeking):** $Q_1 = 100.0$, $Q_3 = 176.0$, $\text{IQR} = 76.0 \implies F_{\text{train}} = Q_3 + 3 \cdot \text{IQR} = \mathbf{404.0\text{ kg/ha}}$. Applied to `D_test` (`N=938`), flagging and winsorizing 7 extreme Nitrogen records (rows `111, 141, 160, 656, 661, 770 [Chinthaladevi: 1796.0 -> 404.0 kg/ha], 807`).
- **Mutual Multi-Year Feature Set:** **`39`** covariates (`12` bands + indices/topography/climate/texture + `Clay_x_Moisture` + `BSI_div_NDVI` + train/in-fold centered spatial polynomials).

### 6.1 Uncalibrated Out-of-Time `2025–26` Benchmark (`N = 938`, `temporal_validation_metrics.csv`)

| Target | `ExtraTrees` ($R^2$, RMSE) | `Random Forest` ($R^2$, RMSE) | `Ridge` ($R^2$, RMSE) | `PLSR` ($R^2$, RMSE) |
| :--- | :---: | :---: | :---: | :---: |
| **Nitrogen ($N$)** | -0.0609 (`85.724`) | -0.0583 (`85.621`) | -0.0113 (`83.699`) | -0.0212 (`84.105`) |
| **Phosphorus ($P$)** | -0.0807 (`28.609`) | -0.0432 (`28.108`) | -0.3039 (`31.424`) | -0.6250 (`35.081`) |
| **Potassium ($K$)** | -0.2948 (`203.610`) | -0.2990 (`203.940`) | -0.2120 (`196.986`) | -0.1052 (`188.108`) |
| **Organic Carbon ($OC$)** | -0.8714 (`0.315`) | -1.5039 (`0.365`) | -0.6523 (`0.296`) | -1.1474 (`0.338`) |

### 6.2 Few-Shot $N=25$ Seasonal Anchor Adaptation (`few_shot_calibration_metrics.csv`, `N = 913` Remaining)

| Model | Target | Seasonal Anchor Offset ($\Delta$) | Raw RMSE | Calibrated RMSE | **RMSE Reduction (%)** |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`ExtraTrees`** | **Nitrogen ($N$)** | $+3.6452$ kg/ha | 86.26 | **85.99** | **0.3%** |
| **`ExtraTrees`** | **Phosphorus ($P$)** | $-5.4101$ kg/ha | 28.73 | **28.57** | **0.6%** |
| **`ExtraTrees`** | **Potassium ($K$)** | $+112.7024$ kg/ha | 202.96 | **187.01** | **7.9%** |
| **`ExtraTrees`** | **Organic Carbon ($OC$)** | $-0.1876$ % | 0.32 | **0.25** | **19.7%** |
| `Random Forest` | Nitrogen ($N$) | $+12.1370$ kg/ha | 86.06 | 84.77 | 1.5% |
| `Random Forest` | Phosphorus ($P$) | $+1.8184$ kg/ha | 28.26 | 28.17 | 0.3% |
| `Random Forest` | Potassium ($K$) | $+122.6224$ kg/ha | 203.07 | 183.91 | 9.4% |
| `Random Forest` | Organic Carbon ($OC$) | $-0.2610$ % | 0.36 | 0.28 | 24.3% |

---

## 7. Zero-Leakage Historical OOF Post-$\Delta$ Conformalized Quantile Regression (CQR)

Source: [`uncertainty_bounds_cqr_comparison.csv`](04_Model_Validation/pedometric_evaluation/results/csv/uncertainty_bounds_cqr_comparison.csv) & [`uncertainty_bounds_quantile_rf.csv`](04_Model_Validation/pedometric_evaluation/results/csv/uncertainty_bounds_quantile_rf.csv)

- **Zero-Leakage Protocol:** Instead of splitting 20% of the 2025–26 test year, $\hat{q}_{\text{conf}}$ is computed strictly from **historical cross-cycle out-of-fold post-$\Delta$ residuals** (`2023–24 <-> 2024–25`, pooled $N_{\text{hist}} = 1,850$), clamped as $\hat{q}_{\text{conf}} = \max(0, \hat{q}_{\text{conf}})$ to prevent interval shrinkage, and evaluated on all remaining $N = 913$ records from 2025–26. Empirical tree quantiles come directly from the unified `400`-tree `ExtraTreesRegressor`.
- **Advisory Guardrail:** Wide Potassium uncertainty intervals (`MPIW > 600 kg/ha`) trigger `"Laboratory soil test recommended"` automatically in the uncertainty output metadata; observed 90% Potassium `MPIW` is `476.498 kg/ha` (`Standard uncertainty bounds`).

| Target | Unit | $\Delta$ | Nominal Target | Post-$\Delta$ Raw ET PICP (%) | Post-$\Delta$ Raw ET MPIW | **Historical OOF $\hat{q}_{\text{conf}}$** | **CQR Calibrated PICP (%)** | CQR Calibrated MPIW | Advisory Note |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Nitrogen ($N$)** | kg/ha | +3.645 | **90.0%** | 63.86% | 166.271 | **+20.1845** | **76.23%** | 206.640 | Standard uncertainty bounds |
| **Nitrogen ($N$)** | kg/ha | +3.645 | **95.0%** | 73.27% | 195.606 | **+27.8861** | **84.99%** | 251.370 | Standard uncertainty bounds |
| **Phosphorus ($P$)** | kg/ha | -5.410 | **90.0%** | 98.69% | 140.907 | **+47.9082** | **99.67%** | 188.838 | Standard uncertainty bounds |
| **Phosphorus ($P$)** | kg/ha | -5.410 | **95.0%** | 99.56% | 152.153 | **+58.6979** | **99.67%** | 210.851 | Standard uncertainty bounds |
| **Potassium ($K$)** | kg/ha | +112.702 | **90.0%** | 44.91% | 370.115 | **+53.1916** | **63.31%** | 476.498 | Standard uncertainty bounds |
| **Potassium ($K$)** | kg/ha | +112.702 | **95.0%** | 51.48% | 432.520 | **+62.4194** | **73.82%** | 557.358 | Standard uncertainty bounds |
| **Organic Carbon ($OC$)** | % | -0.188 | **90.0%** | 94.96% | 0.885 | **+0.0875** | **96.93%** | 0.984 | Standard uncertainty bounds |
| **Organic Carbon ($OC$)** | % | -0.188 | **95.0%** | 96.93% | 1.028 | **+0.1013** | **98.25%** | 1.131 | Standard uncertainty bounds |

*Methodological Interpretation:* Under strict zero-leakage historical calibration, CQR guarantees $\ge 90\%$ nominal coverage for `P` (`99.67%`) and `OC` (`96.93%`), and improves coverage across `N` (`63.86% -> 76.23%`) and `K` (`44.91% -> 63.31%`), while accurately exposing remaining non-exchangeable residual variance amplification during the 2025–26 monsoon transition.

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
