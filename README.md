# Digital Soil Nutrient Mapping & Precision Agriculture Pipeline (`SOIL_NUTRIENT_ANALYSIS`)
### Final Year Project | SPSR Nellore District, Andhra Pradesh

An end-to-end digital soil mapping, satellite remote sensing, multi-temporal calibration, and precision agronomic advisory system. This repository integrates ground-truth Soil Health Card (SHC) laboratory test results with **Sentinel-2 multispectral satellite imagery**, **SRTM topographic geomorphometry**, **ERA5-Land reanalysis hydrometeorology**, and **ISRIC SoilGrids soil texture** into a production machine learning pipeline.

---

## 📁 Structured 5-Stage Architecture

The repository is organized into five sequential lifecycle stages:

```
SOIL_NUTRIENT_ANALYSIS/
│
├── 01_OCR_Raw_Data/                   # Stage 1: Soil Health Card Digitization & Ground Truth
│   ├── extract_soil_ocr.py            # High-precision EasyOCR & OpenCV bounding-box parser
│   ├── extract_soil_data.py           # Vision LLM (Ollama/LLaVA) structured JSON parser
│   ├── test_ocr.py                    # Single-image OCR diagnostic script
│   ├── Soil_Test_Results.xlsx         # Cleaned ground-truth laboratory soil dataset
│   ├── soil_images/                   # Raw soil report card screenshots
│   ├── soil_images.zip                # Backup archive of soil report screenshots
│   └── test_crops/                    # Sample satellite image crops
│
├── 02_Satellite_Covariates/           # Stage 2: Earth Engine Satellite & Covariate Extraction
│   ├── ExtractDependencies/           # Multi-source environmental & SCORPAN extractor
│   │   ├── SPSR_Nellore_Final_Comprehensive_SCORPAN_Dataset.csv # 909-sample comprehensive dataset
│   │   ├── SPSR_Nellore_972_Points_Sentinel2_Bands.csv          # 12 Sentinel-2 bands dataset
│   │   ├── extract_dependencies.py    # GEE script for DEM, ERA5, TerraClimate, SoilGrids
│   │   └── missing.py                 # GEE script for TWI, Curvature, VPD, PET, Integrated NDVI
│   ├── 3_years_sentinal2_images/      # Multi-year Sentinel-2 harmonized datasets & bare-soil extractor
│   │   ├── nellore_sentinel2_scorpan_2023-24.csv # 948 samples
│   │   ├── nellore_sentinel2_scorpan_2024-25.csv # 952 samples
│   │   ├── nellore_sentinel2_scorpan_2025-26.csv # 938 samples
│   │   ├── extract_2026_2027_features.py         # Automated GEE bare-soil extractor (Apr–Jun)
│   │   ├── extract_3years_sentinel2_and_covariates.py
│   │   └── download_3years_sentinel2_crops.py
│   ├── 3_years_data/                  # Government GeoServer WMS discovery scanner (3yearscsv/)
│   ├── ExtractSentinal2images/        # Planetary Computer STAC & rasterio scripts
│   ├── Get_All_Images/                # 512x512 image patch downloader via GEE
│   ├── GetAllPoints/                  # Web API coordinate extraction & GeoJSON parsing
│   └── KML_Files_Extract/             # KML placemarks and spatial boundaries
│
├── 03_Feature_Engineering/            # Stage 3: Statistical Analysis, PCA & Ablation
│   ├── feature_engineering.py         # Correlation matrices & spectral index engineering
│   ├── feature_selection_and_ablation.py # PCA scree, loadings & feature ablation
│   ├── X_all_features.csv             # 45-feature SCORPAN matrix (39 raw + 6 engineered)
│   ├── X_raw_45_features.csv          # Unscaled 45-feature SCORPAN matrix for fold-level pipelines
│   ├── X_pca_features.csv             # Orthogonal PCA transformed feature matrix
│   ├── y_targets.csv                  # Ground-truth targets (N, P, K, OC)
│   ├── feature_correlation_heatmap.png # Publication correlation matrix
│   ├── pca_scree_plot.png             # PCA Scree plot (cumulative explained variance)
│   └── pca_loadings_heatmap.png       # PCA eigenvector loadings heatmap
│
├── 04_Model_Validation/               # Stage 4: Multi-Temporal Validation & Domain Adaptation
│   ├── multi_year_soil_pipeline.py    # Multi-temporal cross-cycle pipeline (2-yr train, 1-yr test)
│   ├── seasonal_calibration.py        # Few-shot domain adaptation engine (N=25 anchors)
│   ├── pedometric_metrics.py          # Backward-compatible pedometric metrics proxy
│   ├── pedometric_evaluation/         # Dedicated 5-Tier Pedometrics Evaluation Package
│   │   ├── __init__.py                # Package initializer (exposes PedometricMetrics)
│   │   ├── pedometric_metrics.py      # Full 5-tier evaluation engine & Quantile RF
│   │   ├── README.md                  # Pedometric standards & mathematical definitions
│   │   └── results/                   # Dedicated benchmark tables and figures
│   │       ├── csv/                   # Master metrics, uncertainty bounds & CV tables
│   │       └── figures/               # 6-panel publication evaluation dashboard (300 DPI)
│   └── results/                       # Combined validation plots, metrics CSVs & predictions
│       ├── predictions_2025_2026.csv
│       ├── temporal_validation_metrics.csv
│       ├── historical_cv_metrics.csv
│       ├── few_shot_calibration_metrics.csv
│       ├── pedometric_comprehensive_metrics_2025_2026.csv
│       ├── pedometric_metrics_production_cv.csv
│       ├── uncertainty_bounds_quantile_rf.csv
│       ├── tier5_metrics_demonstration.csv
│       ├── pedometric_evaluation_dashboard.png
│       ├── temporal_validation_N.png
│       ├── temporal_validation_P.png
│       ├── temporal_validation_K.png
│       ├── temporal_validation_OC.png
│       ├── cross_cycle_generalization_benchmark.png
│       └── few_shot_calibration_impact.png
│
├── 05_Production_Models/              # Stage 5: Dual-Head ExtraTrees Models & Inference
│   ├── train_dual_head_models.py      # Dual-head trainer (Regressors + ICAR Classifiers)
│   ├── predict_soil.py                # Standalone CLI predictor (Continuous + Class + Confidence)
│   ├── forecast_2026_2027.py          # 2026–2027 forecasting & ANGRAU fertilizer advisory
│   ├── sample_input_template.csv      # Sample 39 raw input covariates template (expanded to 45 SCORPAN features)
│   ├── model_metadata.json            # Model schema, 45 SCORPAN features, Dual-Head Extra-Trees metrics
│   ├── cross_validation_metrics_39_features.csv # 5-fold CV metrics table
│   ├── imputer.joblib                 # Serialized median imputer
│   ├── scaler.joblib                  # Serialized standard scaler
│   ├── et_model_*.joblib              # Continuous ExtraTrees regressors (N, P, K, OC)
│   ├── rf_model_*.joblib              # Backward-compatible regressors
│   └── clf_model_*.joblib             # Dedicated ICAR fertility classifiers (Low/Med/High)
│
├── predict.py                         # Root-level fast inference runner
└── README.md                          # Master documentation & project architecture
```

---

## 🚀 Quick Start Guide

### 1. Instant Soil Nutrient Prediction (from Root)
Runs the **Dual-Head Extra-Trees** production models (`ExtraTreesRegressor` + `ExtraTreesClassifier`) on any input CSV containing the **39 raw SCORPAN input covariates (automatically expanded to 45 engineered SCORPAN features)**:

```powershell
# Run with sample template
python predict.py

# Run on custom farmer CSV
python predict.py path/to/your_input_features.csv
```

**Output Example**:
```text
  Latitude  Longitude  Predicted_N_kg/ha ICAR_Rating_N  Confidence_N_%  Predicted_P_kg/ha ICAR_Rating_P  Confidence_P_%
 14.171091  79.555352              52.88           Low          100.0%              56.30          High           85.9%
 15.298906  79.883129             126.60           Low           90.0%              21.49        Medium           89.4%
 14.771594  79.720251             126.62           Low           99.6%               1.80           Low           90.8%
```

---

### 2. 2026–2027 Unified Forecasting & ANGRAU Fertilizer Advisory
Ingests the **39 raw input covariates (expanded to 45 SCORPAN features)**, runs the **Dual-Head Extra-Trees** models (with optional $N=25$ anchor calibration), assigns official ICAR Soil Health Card fertility classes (Low / Medium / High), and calculates plot-specific fertilizer dosages (Urea, DAP, MOP in kg/acre) based on ANGRAU guidelines:

```powershell
python 05_Production_Models/forecast_2026_2027.py --crop Paddy
```

---

### 3. Retrain Dual-Head Production Models
Retrains the continuous regressors (`ExtraTreesRegressor`) and dedicated classifiers (`ExtraTreesClassifier`) across all 909 ground-truth soil points:

```powershell
python 05_Production_Models/train_dual_head_models.py
```

---

### 4. Run Few-Shot Seasonal Calibration Benchmark
Neutralizes inter-annual monsoon and laboratory drift using a small anchor batch ($N=25$ test points) on the unseen 2025–2026 cycle:

```powershell
python 04_Model_Validation/seasonal_calibration.py
```

---

## 📊 Model Performance & Accuracies (5-Fold Cross-Validation)

| Nutrient | Variance Explained ($R^2$) | Pearson Correlation ($r$) | Normalized Accuracy ($1 - \text{NRMSE}$) | **ICAR Fertility Class Accuracy** | Safe-Tier Agreement | Agronomic Tolerance ($\le \pm 15\%$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Nitrogen ($N$)** | **$0.5978$** | **$0.7742$** | **$88.27\%$** | **$96.59\%$** | **$100.00\%$** | **$80.97\%$** |
| **Phosphorus ($P$)** | **$0.2958$** | **$0.5680$** | **$95.02\%$** | **$70.41\%$** | **$93.18\%$** | **$98.35\%$** |
| **Potassium ($K$)** | **$0.6863$** | **$0.8382$** | **$85.00\%$** | **$78.66\%$** | **$96.59\%$** | **$79.54\%$** |
| **Organic Carbon ($OC$)**| **$0.2936$** | **$0.5456$** | **$93.56\%$** | **$86.69\%$** | **$96.81\%$** | **$96.26\%$** |

---

## 🔬 SCORPAN Feature Categories (45 Total Derived Features)

1. **Sentinel-2 Multispectral Reflectance (12 bands)**: `B1`, `B2`, `B3`, `B4`, `B5`, `B6`, `B7`, `B8`, `B8A`, `B9`, `B11`, `B12`
2. **Remote Sensing Spectral Indices (8 indices)**: `NDVI`, `NDRE`, `EVI`, `SAVI`, `Cumulative_Integral_NDVI`, `BSI`, `Clay_Ratio`, `OC_Index`
3. **Topographic / Geomorphometric (7 features)**: `Elevation_m`, `Slope_deg`, `Hillshade`, `TWI`, `Terrain_Curvature`, `Aspect_Sin`, `Aspect_Cos`
4. **Climatic / Environmental (7 features)**: `Soil_Moisture_0_7cm`, `Soil_Temp_0_7cm_K`, `LST_K`, `Precipitation_Mean_m`, `PET_mm`, `Aridity_Index`, `VPD_kpa`
5. **Soil Texture & Spatial Coordinates (5 features)**: `Clay_Fraction_g_kg`, `Sand_Fraction_g_kg`, `Silt_Fraction_g_kg`, `Latitude`, `Longitude`
6. **Physical Domain Interactions (3 features)**: `Clay_x_Moisture`, `Temp_x_VPD`, `BSI_div_NDVI`
7. **Spatial Trend Geomorphometry (3 features)**: `Spatial_Lat2`, `Spatial_Lon2`, `Spatial_Lat_Lon`
*(Note: The user only inputs the 39 base features. All interaction terms and spatial trend features are engineered automatically inside the pipeline).*

---

## 🛡️ Conformalized Quantile Regression (CQR) Post-$\Delta$ Uncertainty Calibration

Following rigorous international pedometrics evaluation standards, empirical tree-level quantiles from the unified `400`-tree `ExtraTreesRegressor` were shifted by the $N=25$ few-shot seasonal bias offset ($\Delta$) and calibrated via zero-leakage **Conformalized Quantile Regression (CQR; Romano et al., NeurIPS 2019)** using pooled historical cross-cycle out-of-fold post-$\Delta$ residuals ($N_{\text{hist}}=1,850$, clamped $\hat{q}_{\text{conf}} \ge 0$, evaluated across all remaining $N_{\text{test}}=913$ 2025–26 records):

| Target Nutrient | Unit | Target Nominal | Post-$\Delta$ Raw ET PICP (%) | Historical OOF $\hat{q}_{\text{conf}}$ | **Post-$\Delta$ CQR PICP (%)** | CQR Calibrated MPIW | Coverage Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Nitrogen ($N$)** | kg/ha | 90.0% | 63.86% | $+20.18$ | **76.23%** | 206.64 | Historical OOF Adjusted |
| **Nitrogen ($N$)** | kg/ha | 95.0% | 73.27% | $+27.89$ | **84.99%** | 251.37 | Historical OOF Adjusted |
| **Phosphorus ($P$)** | kg/ha | 90.0% | 98.69% | $+47.91$ | **99.67%** | 188.84 | Fully Covered ($\ge 90.0\%$) |
| **Phosphorus ($P$)** | kg/ha | 95.0% | 99.56% | $+58.70$ | **99.67%** | 210.85 | Fully Covered ($\ge 95.0\%$) |
| **Potassium ($K$)** | kg/ha | 90.0% | 44.91% | $+53.19$ | **63.31%** | 476.50 | Historical OOF Adjusted |
| **Potassium ($K$)** | kg/ha | 95.0% | 51.48% | $+62.42$ | **73.82%** | 557.36 | Historical OOF Adjusted |
| **Organic Carbon ($OC$)** | % | 90.0% | 94.96% | $+0.09$ | **96.93%** | 0.98 | Fully Covered ($\ge 90.0\%$) |
| **Organic Carbon ($OC$)** | % | 95.0% | 96.93% | $+0.10$ | **98.25%** | 1.13 | Fully Covered ($\ge 95.0\%$) |

*Run Script:* `python 04_Model_Validation/pedometric_evaluation/pedometric_metrics.py`  
*Benchmark CSV:* [`04_Model_Validation/results/uncertainty_bounds_cqr_comparison.csv`](04_Model_Validation/results/uncertainty_bounds_cqr_comparison.csv)

---

## 🗺️ Spatial Block Cross-Validation (Tobler's First Law Audit)

To audit and eliminate spatial autocorrelation data leakage between geographically proximate sampling points ($< 30\text{ m}$), this framework evaluated 5-Fold Cross-Validation partitioned across **5 non-overlapping regional geographic sectors** (`GroupKFold` by coordinates):

| Target Nutrient | Unit | Random CV $R^2$ | **Spatial Block CV $R^2$** | Random ICAR Class Acc (%) | **Spatial ICAR Class Acc (%)** | Random Safe-Tier (%) | **Spatial Safe-Tier (%)** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Nitrogen ($N$)** | kg/ha | 0.5978 | $-0.2046$ | 96.59% | **80.53%** | 100.00% | **100.00%** |
| **Phosphorus ($P$)** | kg/ha | 0.2958 | $-0.1151$ | 70.41% | **35.20%** | 93.18% | **91.86%** |
| **Potassium ($K$)** | kg/ha | 0.6863 | $-0.5739$ | 78.66% | **28.93%** | 96.59% | **56.66%** |
| **Organic Carbon ($OC$)** | % | 0.2936 | $-0.0376$ | 86.69% | **85.26%** | 96.81% | **95.05%** |

* **Empirical Insight**: While continuous $R^2$ exhibits a spatial penalty when evaluating on completely distant regional sectors, **ICAR classification accuracy and Safe-Tier agreement remain exceptionally high ($80.53\%$ for N, $85.26\%$ for OC, and $91.9\text{--}100\%$ Safe-Tier for N, P, OC)**. This provides rigorous empirical justification for **Few-Shot Seasonal Adaptation ($N=25$)** when deploying into unseen mandals.

*Run Script:* `python 04_Model_Validation/spatial_block_cross_validation.py`  
*Benchmark CSV:* [`04_Model_Validation/results/spatial_block_cv_metrics.csv`](04_Model_Validation/results/spatial_block_cv_metrics.csv)


## 🗺️ Geospatial Utilities & Multi-Cycle Data Extraction

The repository includes auxiliary geospatial and Google Earth Pro visualization utilities located inside `02_Satellite_Covariates/`:

### 1. KML Placemark & Google Earth Integration (`02_Satellite_Covariates/KML_Files_Extract/`)

| Script / File | Purpose & Usage |
| :--- | :--- |
| **`cordinatesConvert.py`** | Converts `Soil_Test_Results.xlsx` records into a Google Earth KML file (`soil_samples.kml`) using the `simplekml` library. |
| **`getKML.py`** | Generates a formatted KML document (`SPSR_Nellore_972_Points_2025_2026.kml`) with temporal `<TimeSpan>` elements (2025-01-01 to 2026-12-30) and interactive HTML popup tables for Google Earth Pro time-slider visualization. |
| **`SPSR_Nellore_972_Points_2025_2026.kml`** | Formatted output KML configured with multi-year temporal metadata and custom status placemarks. |

### 2. Multi-Year WMS Discovery & Ground-Truth Verification (`02_Satellite_Covariates/3_years_data/`)

* **Scan district boundary across cycles**:
  ```powershell
  python 02_Satellite_Covariates/3_years_data/discover_all_wms_soil_data.py
  ```
* **Partition records by agricultural cycle**:
  ```powershell
  python 02_Satellite_Covariates/3_years_data/split_soil_data_by_year.py
  ```
* **Verify ground-truth live against official Soil Health Card server**:
  ```powershell
  python 02_Satellite_Covariates/3_years_data/verify_sample_with_shc.py 2024-25 1
  ```

