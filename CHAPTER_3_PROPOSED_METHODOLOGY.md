# CHAPTER 3: PROPOSED METHODOLOGY

This chapter explains, step by step, how the proposed system estimates the nutrient status of agricultural soil from satellite and environmental data and how it turns that estimate into a practical fertilizer recommendation. The explanation moves from the whole to the parts. Section 3.1 gives an overview of the complete system: the problem, the central idea, the data and the way the stages are connected. Section 3.2 takes each stage in turn and describes the reasoning behind it, the mathematical relations it uses, a diagram of its working and a formal algorithm. Section 3.3 joins all the stages into one flowchart that shows the order of execution and the decisions taken on the way.

---

## 3.1 Overview of the Proposed Methodology

### 3.1.1 The Problem and the Central Idea
A crop takes the nutrients it needs from the soil, and the amount that a soil can supply differs from one field to another. Four soil properties describe this supply most directly. Available Nitrogen (N), Available Phosphorus (P) and Available Potassium (K) are the amounts of these three nutrients that plant roots can absorb, expressed in kilograms per hectare (kg/ha). Soil Organic Carbon (OC), expressed as a percentage of the soil mass, measures the decayed plant and animal matter in the soil. It improves the soil structure, holds water and releases nutrients slowly, and it is therefore a general indicator of fertility. A farmer who knows these values can add exactly the right amount of fertilizer: too little lowers the yield, while too much wastes money and pollutes water.

The four values are measured accurately in a laboratory, but a test needs a soil sample to be collected, transported and chemically analysed for every field. This is slow and costly, and it cannot be repeated for every field in every season. The central idea of this work is to overcome the limitation in three moves. First, the laboratory values available at a limited number of sampled locations are paired with information that a satellite and other open sources provide for any location, such as how bare soil reflects sunlight, how steep the land is, and how much rain and moisture the area receives. Second, a machine-learning model learns the relationship between this information and the laboratory values, so that the nutrient values can afterwards be estimated for places that were never sampled. Third, the estimates are converted into a fertility class and finally into the quantity of fertilizer that the farmer should apply. This approach is called digital soil mapping.

---

### 3.1.2 Conceptual Basis: The SCORPAN Framework
The choice of information is guided by the SCORPAN framework. It states that a soil property $S$ at a place is the result of seven groups of factors:
$$S = f(s, c, o, r, p, a, n)$$
where:
* $s$ stands for other properties of the soil itself (topsoil clay, silt, and sand fractions in $\text{g/kg}$);
* $c$ for climate (soil moisture, temperature, rainfall, evaporative demand and aridity);
* $o$ for organisms (multispectral vegetation and soil indices);
* $r$ for relief / terrain (elevation, slope, aspect, hillshade, curvature, and the Topographic Elevation-Slope Proxy Index);
* $p$ for parent material;
* $a$ for age of the soil; and
* $n$ for spatial geographic position.

Parent material and age cannot be seen directly from space, but they change slowly and smoothly across the landscape, so they are captured indirectly by spatial coordinates (latitude, longitude) and centered trend polynomials.

---

### 3.1.3 Study Area and Data Sources
The study area is SPSR Nellore District of Andhra Pradesh, which lies on the southeastern coast of India and has a semi-arid climate. Two contrasting farming systems exist side by side: an irrigated delta, where paddy is the main crop, and rainfed uplands, where cotton, groundnut and maize are grown. This contrast in water supply, terrain and crops produces a wide range of soil conditions, which makes the district a demanding and therefore useful test of the method.

The reference (ground-truth) data are the laboratory results printed on government Soil Health Cards (SHC), a national scheme under which farmers receive an analytical report on the nutrient status of their soil. The results were compiled into a table in which each row is one sampled field described by its latitude, longitude, Available N, P, K ($\text{kg/ha}$) and OC ($\%$). The primary modelling dataset contains 909 geo-referenced records. For the experiments on the change from one season to the next, three further datasets with identical column definitions were prepared for the agricultural cycles 2023–24 (948 samples), 2024–25 (952 samples) and 2025–26 (938 samples).

The explanatory data, from which the model learns to predict the soil values, come from four open sources on Google Earth Engine (GEE):
1. **Sentinel-2 Level-2A imagery (European Space Agency):** 12 bottom-of-atmosphere surface reflectance bands resampled to a uniform 10 m grid.
2. **SRTM Digital Elevation Model (NASA, 30 m):** Elevation from which slope, aspect, hillshade, curvature, and Proxy TWI are derived.
3. **ERA5-Land reanalysis & TerraClimate (ECMWF, ~9 km / 4 km):** Gridded records of soil moisture (0–7 cm), soil and surface temperature, rainfall, PET, aridity, and vapor pressure deficit (VPD).
4. **ISRIC SoilGrids (250 m):** Topsoil (0–5 cm) clay, silt, and sand mineral fractions ($\text{g/kg}$).

All imagery and raster layers are processed on Google Earth Engine (GEE), so that massive archives are processed on remote servers without downloading raw satellite scenes.

---

### 3.1.4 Architecture of the System: The Pipeline from Top to Bottom
The complete system, named **AgriCare**, is organized as four computational stages that follow one another (Figure 3.1); they work on the ground-truth table prepared beforehand (Section 3.1.5). The output of each stage is the input of the next:

* **Stage 1: Satellite and Environmental Covariate Extraction:** For every sample location, the reflectance of the bare soil is obtained from Sentinel-2 images of the pre-sowing season (April–June) passing dual spectral filtering ($\text{NDVI} < 0.25$ and $\text{BSI} > 0.05$), and terrain, climate and soil-texture values are read from their layers. The result is a table of 39 baseline covariates.
* **Stage 2: Feature Engineering and Selection:** Six further features are calculated (3 physical domain interactions and 3 centered spatial polynomials), giving 45 features; missing values are filled, the features are standardized via zero-leakage fold pipelines, target skewness is corrected via $\ln(1+y)$, and feature contributions are evaluated via PCA, RFE, TreeSHAP, and ablation.
* **Stage 3: Dual-Head Modelling, Validation and Domain Adaptation:** Two complementary Extra-Trees models are trained: Head A (ExtraTreesRegressor) for continuous nutrient quantities and Head B (ExtraTreesClassifier) for statutory ICAR fertility classes. They are tested under random 5-fold, spatial-block, and temporal out-of-time validation, adapted to a new season with $K=25$ anchor samples, and bounded by Conformalized Quantile Regression (CQR) intervals.
* **Stage 4: Prediction and Fertilizer Advisory:** The predicted fertility class is converted into the dose of urea, di-ammonium phosphate (DAP) and muriate of potash (MOP) for the selected crop via ANGRAU STCR mass-balance equations.

```
========================================================================================================
                                AGRICARE FOUR-STAGE PIPELINE ARCHITECTURE
========================================================================================================
 [Ground-Truth Digitization (Repository Stage 1)] ──► 909 Bilingual SHCs -> Geo-referenced Table
                                                               │
                                                               ▼
 [Stage 1: Covariate Extraction] ────────────────► Sentinel-2 Bare-Soil Composite (NDVI<0.25, BSI>0.05)
                                                   + SRTM DEM + ERA5-Land + SoilGrids -> 39 Baseline Covariates
                                                               │
                                                               ▼
 [Stage 2: Feature Engineering] ─────────────────► 39 Baseline + 6 Engineered (3 Physical + 3 Spatial)
                                                   = 45-D SCORPAN Matrix -> Fold-Level Scaling & Imputation
                                                               │
                                                               ▼
 [Stage 3: Dual-Head ML & CQR] ──────────────────► Head A: ExtraTreesRegressor (Continuous N, P, K, OC)
                                                   Head B: ExtraTreesClassifier (ICAR Low/Med/High)
                                                   + K=25 Seasonal Offset + CQR Prediction Intervals
                                                               │
                                                               ▼
 [Stage 4: ANGRAU Advisory Engine] ──────────────► STCR Mass Balance -> Farmer Prescription (kg/acre)
                                                   DAP first -> N credit (0.18*DAP) -> Urea -> MOP
========================================================================================================
```
*Figure 3.1: High-Level Schematic of the Four-Stage AgriCare Pipeline.*

---

### 3.1.5 Ground-Truth Digitization and the Five-Stage Project Layout
The four computational stages of this chapter work on a table of laboratory values, and that table must first exist in digital form. A preparatory step, which is Stage 1 of the five-stage layout of the project repository (`01_OCR_Raw_Data`), converts the cards into numbers. The 909 bilingual (Telugu and English) cards are scanned; the images are cleaned by OpenCV adaptive thresholding; table cells are parsed by EasyOCR; coordinates, Available N, P, K and OC are extracted by pattern rules; and each record is accepted only if all values fall within physical bounds.

**Repository Layout:** The five folders of the repository map to the project lifecycle:
* `01_OCR_Raw_Data`: Ground-truth digitization and parsing ($N=909$).
* `02_Satellite_Covariates`: Stage 1 bare-soil extraction and covariate sampling (39 baseline covariates).
* `03_Feature_Engineering`: Stage 2 feature engineering (45-dimensional SCORPAN matrix).
* `04_Model_Validation`: Stage 3 validation (random 5-fold, spatial-block, temporal, CQR, and few-shot calibration).
* `05_Production_Models`: Stage 3 & 4 production inference and ANGRAU precision fertilizer advisory engine.

---

## 3.2 Modular Description of the Technical Pipeline

### 3.2.1 Stage 1: Satellite and Environmental Covariate Extraction

#### Spectral Bands and Spatial Alignment
Sentinel-2 records reflected sunlight across 12 spectral bands (Table 3.1). All 20 m and 60 m bands are resampled to a common 10 m grid by bilinear interpolation to match the native resolution of bands B2, B3, B4, and B8.

**Table 3.1: Spectral Band Specifications of Sentinel-2 MSI (Effective Processing Resolution: 10 m)**
| Band Identifier | Central $\lambda$ (nm) | Bandwidth (nm) | Processing Resolution | Pedological Sensitivity |
| :--- | :--- | :--- | :--- | :--- |
| **B1 Coastal Aerosol** | 443 | 20 | 10 m (from 60 m) | Atmospheric aerosol scattering correction |
| **B2 Blue** | 490 | 65 | 10 m (native) | Organic matter absorption; iron oxide discrimination |
| **B3 Green** | 560 | 35 | 10 m (native) | Chlorophyll reflectance peak |
| **B4 Red** | 665 | 30 | 10 m (native) | Chlorophyll and ferric iron (hematite) absorption |
| **B5 Red Edge 1** | 705 | 15 | 10 m (from 20 m) | Boundary of vegetation stress and canopy chlorophyll |
| **B6 Red Edge 2** | 740 | 15 | 10 m (from 20 m) | Leaf cellular structure; surrogate for nitrogen |
| **B7 Red Edge 3** | 783 | 20 | 10 m (from 20 m) | Canopy biomass density and leaf area |
| **B8 Broad NIR** | 842 | 115 | 10 m (native) | Structural scattering by vegetation canopy |
| **B8A Narrow NIR** | 865 | 20 | 10 m (from 20 m) | Narrow NIR plateau; organic carbon sensitivity |
| **B9 Water Vapour** | 945 | 20 | 10 m (from 60 m) | Atmospheric water-vapour column correction |
| **B11 SWIR 1** | 1610 | 90 | 10 m (from 20 m) | Clay-mineral (O–H) lattice absorption; topsoil moisture |
| **B12 SWIR 2** | 2190 | 180 | 10 m (from 20 m) | Aliphatic C–H absorption in organic carbon; carbonates |

#### Dual Bare-Soil Spectral Masking
To prevent standing vegetation, crop stubble, or weeds from biasing soil reflectance, imagery is acquired during the dry pre-sowing window (1 April to 30 June). Each pixel observation must pass a dual spectral condition:
$$\rho_b(t) = \frac{\text{DN}_b(t)}{10000} \tag{3.1}$$
$$M(t) = \begin{cases} 1 & \text{if } \text{bit10}(\text{QA})=0 \land \text{bit11}(\text{QA})=0 \land \text{NDVI}(t) < 0.25 \land \text{BSI}(t) > 0.05 \\ 0 & \text{otherwise} \end{cases}$$
The final composite band reflectance is the temporal median over all retained cloud-free bare-soil observations:
$$\rho_b = \text{median}_{t} \{ \rho_b(t) : M(t) = 1 \}, \quad b \in \{\text{B1}, \dots, \text{B12}\} \tag{3.2}$$

```
========================================================================================
Algorithm 1: Bare-Soil Composite and Covariate Extraction
========================================================================================
Input: Sample points P = {(lat, lon)}, window [1 Apr, 30 Jun], cloud limit 25%,
       thresholds τ_NDVI = 0.25 and τ_BSI = 0.05
Output: Base covariate table X_base (|P| × 39)
 1: C ← Sentinel2_L2A.FilterDate(window).Filter(cloud_cover < 25%)
 2: for each image s in C do
 3:     s ← MaskCloudAndCirrus(s, QA);   s ← s / 10000
 4:     compute NDVI(s) and BSI(s) via Eqs. (3.3) and (3.4)
 5:     s' ← pixels of s with NDVI < τ_NDVI and BSI > τ_BSI   ▹ Dual bare-soil mask, Eq. (3.1)
 6: end for
 7: ρ ← PerBandMedian({s'})                                   ▹ 12-band 10m bare-soil composite, Eq. (3.2)
 8: T ← TerrainDerivatives(SRTM)                              ▹ Elevation, slope, hillshade, aspect, proxy TWI, curvature
 9: Q ← ClimateLayers(ERA5-Land)                              ▹ Moisture, temp, LST, rainfall, PET, aridity, VPD
10: S ← SoilGrids(clay, sand, silt)                           ▹ Topsoil mineral fractions (0-5 cm, g/kg)
11: for each p = (lat, lon) in P do
12:     row ← Sample(ρ, p) ∪ Sample(T, p) ∪ Sample(Q, p) ∪ Sample(S, p) ∪ {lat, lon}
13:     append spectral indices of Section 3.2.2 to row
14: end for
15: return X_base                                             ▹ 39 baseline covariates
========================================================================================
```

---

### 3.2.2 Stage 2: SCORPAN Feature Engineering and Mathematical Formulations
The 39 baseline covariates comprise 12 bands, 8 spectral indices, 7 terrain variables, 7 climate variables, and 5 texture and coordinate variables. Six engineered features (3 physical interactions and 3 centered spatial polynomials) are derived, creating the standardized **45-dimensional feature matrix**.

#### Spectral Indices (8 features)
$$\text{NDVI} = \frac{\text{B8} - \text{B4}}{\text{B8} + \text{B4}} \tag{3.3}$$
$$\text{BSI} = \frac{(\text{B11} + \text{B4}) - (\text{B8} + \text{B2})}{(\text{B11} + \text{B4}) + (\text{B8} + \text{B2}) + \varepsilon} \tag{3.4}$$
$$\text{NDRE} = \frac{\text{B8} - \text{B5}}{\text{B8} + \text{B5}} \tag{3.5}$$
$$\text{EVI} = 2.5 \times \frac{\text{B8} - \text{B4}}{\text{B8} + 6.0\,\text{B4} - 7.5\,\text{B2} + 1.0} \tag{3.6}$$
$$\text{SAVI} = 1.5 \times \frac{\text{B8} - \text{B4}}{\text{B8} + \text{B4} + 0.5} \tag{3.7}$$
$$\text{Clay\_Ratio} = \frac{\text{B11}}{\text{B12} + \varepsilon}; \quad \text{OC\_Index} = \frac{\text{B5} - \text{B6}}{\text{B4} + \text{B8} + \varepsilon} \tag{3.8}$$
$$\text{Cumulative\_NDVI} = \sum_{i} \text{NDVI}_i \tag{3.9}$$

#### Geomorphometry and Topographic Wetness Index Proxy (7 features)
$$\text{Aspect\_Sin} = \sin \theta; \quad \text{Aspect\_Cos} = \cos \theta; \quad \text{Curvature} = -\nabla^2 E \tag{3.10}$$
In low-relief coastal plains like SPSR Nellore (slopes $< 0.5^\circ$), classical upslope area flow routing produces severe artifacts on 30m DEMs. AgriCare defines a **Topographic Elevation-Slope Proxy Index (Proxy TWI)**:
$$\text{Proxy TWI} = \ln \left[ \frac{\tilde{E} + 1}{\tan \beta} \right], \quad \tilde{E} = \min\left(1.0, \frac{\text{Elevation}}{1000}\right) \tag{3.11}$$
where $\tilde{E}$ is relative elevation above base level (0–1000 m) representing hydraulic head, and $\beta$ is slope in radians ($\beta \ge 0.001$).

#### Climate and Environmental Reanalysis (7 features)
$$\text{VPD} = 0.6108 \cdot \exp\left[\frac{17.27 T}{T + 237.3}\right] - 0.6108 \cdot \exp\left[\frac{17.27 T_d}{T_d + 237.3}\right] \tag{3.12}$$
$$\text{PET} = 0.0023 \cdot R_s \cdot (T + 17.8) \cdot \sqrt{|T - T_d|}; \quad \text{Aridity} = \frac{P_{\text{mm}}}{30 \cdot \text{PET} + 0.001} \tag{3.13}$$

#### Engineered Physical Interactions and Centered Spatial Polynomials (6 features)
Three physical domain interactions capture non-linear hydrological and thermodynamic coupling:
$$\text{Clay}\times\text{Moisture} = \text{Clay} \cdot \text{Soil\_Moisture}$$
$$\text{Temp}\times\text{VPD} = \text{Soil\_Temp\_K} \cdot \text{VPD}$$
$$\text{BSI/NDVI} = \frac{\text{BSI}}{|\text{NDVI}| + 0.05} \tag{3.14}$$
Three spatial trend polynomials are centered on the district centroid ($14.6642^\circ\text{ N}, 79.7775^\circ\text{ E}$):
$$\text{Lat}^2 = (\phi - 14.6642)^2; \quad \text{Lon}^2 = (\lambda - 79.7775)^2$$
$$\text{Lat}\times\text{Lon} = (\phi - 14.6642) \cdot (\lambda - 79.7775) \tag{3.15}$$

**Table 3.2: Complete Catalog of the 45 SCORPAN Features in AgriCare**
| Category | Count | Variables | Physical Rationale |
| :--- | :--- | :--- | :--- |
| **1. Sentinel-2 Bands** | 12 | B1–B9, B8A, B11, B12 | Direct optical and shortwave-infrared reflectance |
| **2. Spectral Indices** | 8 | NDVI, NDRE, EVI, SAVI, Cumulative_NDVI, BSI, Clay_Ratio, OC_Index | Vegetation vigour, bare soil albedo, clay/carbon absorption |
| **3. Geomorphometry** | 7 | Elevation_m, Slope_deg, Hillshade, Proxy_TWI, Terrain_Curvature, Aspect_Sin, Aspect_Cos | Topographic accumulation, illumination, drainage |
| **4. Climate Reanalysis** | 7 | Soil_Moisture_0_7cm, Soil_Temp_0_7cm_K, LST_K, Precipitation_Mean_m, PET_mm, Aridity_Index, VPD_kpa | Soil moisture, weathering, evaporative demand |
| **5. Texture and Space** | 5 | Clay_Fraction_g_kg, Sand_Fraction_g_kg, Silt_Fraction_g_kg, Latitude, Longitude | Mineral matrix, cation exchange capacity, coordinates |
| **6. Physical Interactions** | 3 | Clay_x_Moisture, Temp_x_VPD, BSI_div_NDVI | Coupled hydrological and atmospheric evaporative demand |
| **7. Spatial Trend** | 3 | Spatial_Lat2, Spatial_Lon2, Spatial_Lat_Lon | Centered macro-scale geographic trend surfaces |

#### Zero-Leakage Preprocessing
To strictly prevent data leakage, `MedianImputer` and `StandardScaler` are fitted exclusively on the training split $\mathcal{T}$ of each cross-validation fold:
$$x' = \frac{x - \mu_{\text{train}}}{\sigma_{\text{train}}} \tag{3.16}$$
Logarithmic transformation compresses the right-skewed tail of P and K targets:
$$y_{\text{trans}} = \ln(1 + y); \quad \hat{y} = \max(0, \exp(\hat{y}_{\text{trans}}) - 1) \tag{3.17}$$

```
========================================================================================
Algorithm 2: Feature Construction and Preprocessing
========================================================================================
Input: X_base (n × 39), training indices 𝒯, evaluation indices ℰ
Output: Scaled feature matrices X_𝒯 and X_ℰ (n × 45)
 1: for each row x in X_base do
 2:     compute Aspect_Sin and Aspect_Cos                                ▹ Eq. (3.10)
 3:     compute Clay×Moisture, Temp×VPD, BSI/NDVI                      ▹ Eq. (3.14)
 4:     compute Lat², Lon², Lat×Lon (centred on 14.6642° N, 79.7775° E) ▹ Eq. (3.15)
 5: end for
 6: assert column count = 45   (12 + 8 + 7 + 7 + 5 + 3 + 3)
 7: Imputer ← MedianImputer.fit(X[𝒯]);   X ← Imputer.transform(X)
 8: Scaler ← ZScoreScaler.fit(X[𝒯]);   X ← Scaler.transform(X)         ▹ Eq. (3.16)
 9: for nutrient j ∈ {P, K} do  y_j ← ln(1 + y_j)                        ▹ Eq. (3.17)
10: return X[𝒯], X[ℰ], Imputer, Scaler
========================================================================================
```

---

### 3.2.3 Stage 2 (continued): Feature Selection and Incremental Ablation
Covariate utility is evaluated across two systematic frameworks:
1. **Incremental Ablation:** Feature groups are added hierarchically: Bands (12) $\rightarrow$ + Indices (20) $\rightarrow$ + Topography (27) $\rightarrow$ + Climate (34) $\rightarrow$ + Texture/Space (39) $\rightarrow$ + Engineered Interactions & Polynomials (45).
2. **Three-Paradigm Comparison:** Evaluates: (i) Full 45-feature space; (ii) PCA dimensional compression (retaining $\ge 95\%$ variance); and (iii) Consensus subset selected by intersection of Top-10 Random Forest MDI importance and Recursive Feature Elimination (RFE), interpreted via TreeSHAP.

```
========================================================================================
Algorithm 3: Feature Selection and Incremental Ablation
========================================================================================
Input: Standardized X_all (n × 45), targets y_j, K_top = 10
Output: Feature rankings, ablation curve, comparison of three paradigms
 1: for each target j ∈ {N, P, K, OC} do
 2:     y ← ln(1 + y_j) if j ∈ {P, K} else y_j
 3:     RF ← RandomForest(300 trees, depth 12).fit(X_all, y);  imp ← RF.ImpurityImportance
 4:     shap ← TreeSHAP(RF, X_all)
 5:     rank ← RFE(RandomForest(100 trees, depth 10)).fit(X_all, y)
 6:     S ← Top(imp, K_top) ∩ Top(rank, K_top)      ▹ Consensus subset
 7:     for each tier in [bands, +indices, +topography, +climate, +texture, +engineered] do
 8:         record R², RMSE and MAE of Random Forest (150 trees, depth 10) under 5-fold CV
 9:     end for
10:     X_pca ← PCA(variance retained = 0.95).fit_transform(X_all)
11:     report 5-fold R², RMSE and MAE of X_all, X_pca and X_all[S]
12: end for
13: return rankings, ablation tables and comparison table
========================================================================================
```

---

### 3.2.4 Stage 3: Dual-Head Machine Learning Architecture
To overcome threshold-boundary errors where small regression inaccuracies produce catastrophic agronomic misclassifications, AgriCare deploys a **Dual-Head Extra-Trees Architecture**:
* **Head A (Continuous Regression):** ExtraTreesRegressor predicting continuous nutrient quantities (Available N, P, K in kg/ha, OC in %).
* **Head B (Statutory Classification):** ExtraTreesClassifier mapping nutrients directly into Indian Council of Agricultural Research (ICAR) fertility tiers (Low, Medium, High).

$$\text{tier}(v) = \begin{cases} 0 \text{ (Low)} & \text{if } v < L \\ 1 \text{ (Medium)} & \text{if } L \le v \le H \\ 2 \text{ (High)} & \text{if } v > H \end{cases} \tag{3.18}$$

**Table 3.3: Statutory ICAR Soil Fertility Classification Scales**
| Property | Low (0) | Medium (1) | High (2) | Regulatory Source |
| :--- | :--- | :--- | :--- | :--- |
| **Available Nitrogen (N)** | $< 280\text{ kg/ha}$ | $280 - 560\text{ kg/ha}$ | $> 560\text{ kg/ha}$ | ICAR |
| **Available Phosphorus (P)** | $< 10\text{ kg/ha}$ | $10 - 25\text{ kg/ha}$ | $> 25\text{ kg/ha}$ | ICAR |
| **Available Potassium (K)** | $< 140\text{ kg/ha}$ | $140 - 280\text{ kg/ha}$ | $> 280\text{ kg/ha}$ | ICAR |
| **Soil Organic Carbon (OC)** | $< 0.50\%$ | $0.50 - 0.75\%$ | $> 0.75\%$ | ICAR |

*Note: P and K elemental testing limits correspond to oxide fertilizer equivalents: $\text{P}_2\text{O}_5 = 2.29 \times \text{P}$ and $\text{K}_2\text{O} = 1.20 \times \text{K}$.*

#### Mathematical Formulation of Extra-Trees Heads
Head A averages $B$ randomized trees ($B \in [350, 400]$):
$$\hat{y}(x) = \frac{1}{B} \sum_{b=1}^{B} T_b(x) \tag{3.19}$$
Head B aggregates class probability votes across $M$ trees ($M \in [300, 350]$):
$$P(c \mid x) = \frac{1}{M} \sum_{m=1}^{M} P_m(c \mid x) \tag{3.20}$$
$$\text{Confidence (\%)} = \max_c P(c \mid x) \times 100 \tag{3.21}$$

```
========================================================================================
Algorithm 4: Dual-Head Training with Random 5-Fold Validation (Fold-Level Zero-Leakage)
========================================================================================
Input: Unscaled feature matrix X_raw (n × 45), targets y_j for j ∈ {N, P, K, OC},
       tier labels c_j = tier(y_j), folds F = 5
Output: Out-of-fold predictions, fitted regressors & classifiers, production imputer & scaler
 1: partition sample indices at random into F = 5 folds 𝒱₁ … 𝒱₅ (seed 42)
 2: for f = 1 to 5 do, with training indices 𝒯_f = all indices except 𝒱_f
 3:     Imputer_f ← MedianImputer.fit(X_raw[𝒯_f])                ▹ fitted strictly on training fold
 4:     X_tr ← Imputer_f.transform(X_raw[𝒯_f]);   X_val ← Imputer_f.transform(X_raw[𝒱_f])
 5:     Scaler_f ← ZScoreScaler.fit(X_tr);   X_tr ← Scaler_f.transform(X_tr);   X_val ← Scaler_f.transform(X_val)
 6:     for each target j ∈ {N, P, K, OC} do
 7:         y' ← ln(1 + y_j[𝒯_f]) if j ∈ {P, K} else y_j[𝒯_f]
 8:         REG ← ExtraTrees(400 trees, depth 16, min_leaf 2, max_features 0.65).fit(X_tr, y')
 9:         ŷ[𝒱_f, j] ← REG.predict(X_val);   if j ∈ {P, K} then ŷ ← max(0, exp(ŷ) − 1)
10:         CLF ← ExtraTreesClassify(350 trees, depth 14, min_leaf 2, max_features 0.65).fit(X_tr, c_j[𝒯_f])
11:         ĉ[𝒱_f, j] ← CLF.predict(X_val)
12:     end for
13: end for
14: compute R², r, RMSE, MAE, RPD, ICAR accuracy, and Safe-Tier agreement from out-of-fold predictions
15: refit imputer, scaler, regressors (450 trees) and classifiers (400 trees) on all 909 samples for Stage 4
16: return models and validation metrics
========================================================================================
```

---

### 3.2.5 Stage 3 (continued): Multi-Level Validation Framework
To guard against spatial autocorrelation leakage (Tobler's First Law of Geography), AgriCare validates across three tiers:
* **Level 1 (Random 5-Fold CV):** Establishes baseline cross-validation performance.
* **Level 2 (Spatial-Block CV):** Coordinates are partitioned into 5 spatial clusters via K-Means (or administrative mandals); complete geographic blocks are held out to quantify spatial generalization penalties.
* **Level 3 (Temporal Out-of-Time Validation):** Models are trained on cycles 2023–24 and 2024–25 (~1,900 samples) and evaluated on the unseen 2025–26 cycle (938 samples). Evaluates ExtraTrees alongside Random Forest, Ridge, and PLS baselines.

#### Accuracy and Pedometric Performance Metrics
$$\text{RMSE} = \sqrt{\frac{1}{n} \sum_{i=1}^{n} (y_i - \hat{y}_i)^2}; \quad \text{MAE} = \frac{1}{n} \sum_{i=1}^{n} |y_i - \hat{y}_i| \tag{3.22}$$
$$R^2 = 1 - \frac{\sum (y_i - \hat{y}_i)^2}{\sum (y_i - \bar{y})^2} \tag{3.23}$$
$$\text{MBE} = \frac{1}{n} \sum (\hat{y}_i - y_i); \quad \text{RPD} = \frac{\text{SD}(y)}{\text{RMSE}}; \quad \text{RPIQ} = \frac{\text{IQR}(y)}{\text{RMSE}} \tag{3.24}$$
$$\text{CCC} = \frac{2 r \sigma_y \sigma_{\hat{y}}}{\sigma_y^2 + \sigma_{\hat{y}}^2 + (\mu_y - \mu_{\hat{y}})^2} \tag{3.25}$$
$$\text{Safe-Tier (\%)} = \frac{100}{n} \sum_{i=1}^{n} \mathbf{1}[|\hat{c}_i - c_i| \le 1] \tag{3.26}$$

```
========================================================================================
Algorithm 5: Spatial-Block and Temporal Validation
========================================================================================
Input: Coordinates, X (n × 45), cycle datasets D_2023-24, D_2024-25, D_2025-26
Output: Spatial-block metrics, out-of-time metrics, saved predictions
 1: g ← KMeans(K = 5).fit_predict(lat, lon)                ▹ 5 geographic sectors (or g ← mandal id)
 2: for each fold (train, test) of GroupFolds(5, groups = g) do
 3:     run body of Algorithm 4 on (train, test)             ▹ whole sectors held out
 4: end for;  report metrics and spatial penalty R²_random − R²_spatial
 5: cols ← columns common to all cycles;  D_train ← D_2023-24 ∪ D_2024-25;  D_test ← D_2025-26
 6: engineer features (Algorithm 2);  fit imputer and scaler on D_train only
 7: limit N in D_test to [0, 500]                                         ▹ one typing error
 8: for each target j and model m ∈ {ExtraTrees, RandomForest, Ridge, PLS} do
 9:     fit m on D_train (log transform for P, K);  predict D_test;  invert log & clip at 0
10:     record R², r, RMSE, MAE, RPD, MBE
11: end for
12: return metrics
========================================================================================
```

---

### 3.2.6 Stage 3 (continued): Few-Shot Seasonal Calibration
Inter-annual rainfall fluctuations, soil moisture shifts, and sensor atmospheric variance cause domain shift across crop cycles. To adapt models without costly re-sampling, a minimal batch of $K = 25$ seasonal anchor samples is collected. The mean residual offset $\Delta$ is computed and added to all base predictions:
$$\Delta = \frac{1}{K} \sum_{i=1}^{K} (y_{i,\text{true}} - \hat{y}_{i,\text{base}}) \tag{3.27}$$
$$\hat{y}_{\text{calibrated}} = \max(0, \hat{y}_{\text{base}} + \Delta) \tag{3.28}$$

```
========================================================================================
Algorithm 6: Few-Shot Seasonal Calibration and Inference
========================================================================================
Input: Trained models 𝓜, new-season samples with features and base predictions ŷ_base, K = 25
Output: Calibrated predictions ŷ_cal, tiers and benchmark metrics
 1: A ← RandomSample(new-season samples, K = 25, seed 42);  E ← remaining samples
 2: for each target j ∈ {N, P, K, OC} do
 3:     Δ_j ← mean( y_true[A] − ŷ_base[A] )                                   ▹ Eq. (3.27)
 4:     ŷ_cal[E] ← max( 0, ŷ_base[E] + Δ_j )                                 ▹ Eq. (3.28)
 5:     compare R², RMSE and MAE of ŷ_base[E] and ŷ_cal[E] with y_true[E]
 6:     tier_j ← ICAR(ŷ_cal[E]) using Table 3.3;  conf_j from Eq. (3.21)
 7: end for
 8: return ŷ_cal, tier, conf
========================================================================================
```

---

### 3.2.7 Stage 3 (continued): Prediction Uncertainty by Conformalized Quantile Regression
AgriCare bounds prediction uncertainty using Conformalized Quantile Regression (CQR), guaranteeing distribution-free finite-sample coverage:
1. **Quantile Random Forest:** Computes empirical 5th and 95th percentiles ($q_{\text{lo}}, q_{\text{hi}}$).
2. **Conformal Offset:** Non-conformity scores are evaluated on a 20% holdout calibration set:
$$E_i = \max(q_{\text{lo}}(x_i) - y_i, \, y_i - q_{\text{hi}}(x_i)) \tag{3.29}$$
$$\hat{q} = \text{Quantile}\left(\{E_i\}, \, \frac{\lceil(1-\alpha)(n+1)\rceil}{n}\right); \quad \text{Interval} = [\max(0, q_{\text{lo}} - \hat{q}), \, q_{\text{hi}} + \hat{q}] \tag{3.30}$$

```
========================================================================================
Algorithm 7: Conformalized Quantile Regression
========================================================================================
Input: Scaled training set (X, y), test set X_test, nominal level 90% or 95%
Output: Calibrated intervals, PICP and MPIW
 1: split (X, y) at random (seed 42) into proper-training (80%) and calibration (20%)
 2: for each target j ∈ {N, P, K, OC} do
 3:     RF ← RandomForest(350 trees, depth 12).fit(proper-training, ln(1+y) if j ∈ {P, K})
 4:     collect tree predictions for calibration and test sets;  invert log & clip at 0 for P, K
 5:     (q_lo, q_hi) ← per-sample percentiles of tree predictions   ▹ 5/95 or 2.5/97.5
 6:     E_i ← max( q_lo − y_i , y_i − q_hi ) on calibration set         ▹ Eq. (3.29)
 7:     q̂ ← quantile of E at level ceil[(1 − α)(n + 1)] / n
 8:     interval ← [ max(0, q_lo − q̂) ,  q_hi + q̂ ] on test set         ▹ Eq. (3.30)
 9:     PICP ← mean( y ∈ interval );   MPIW ← mean( upper − lower )
10: end for
11: return intervals, PICP, MPIW
========================================================================================
```

---

### 3.2.8 Stage 4: Prediction and ANGRAU Precision Fertilizer Advisory
The advisory engine converts predicted ICAR fertility classes into actionable commercial fertilizer dosages based on Acharya N.G. Ranga Agricultural University (ANGRAU) Soil Test Crop Response (STCR) guidelines.

**Table 3.4: ANGRAU Baseline Fertilizer Doses Used by the Advisory Engine (kg per acre)**
| Crop | DAP (kg/acre) | Urea (kg/acre) | MOP (kg/acre) | Recommendation Basis |
| :--- | :--- | :--- | :--- | :--- |
| **Paddy** | 55 | Derived from N = 50 kg/acre, deducting N from DAP | Derived from $\text{K}_2\text{O} = 16\text{ kg/acre}$ | Coupled mass balance |
| **Groundnut** | 45 | 15 | 25 | Direct commercial doses |
| **Other Crops** | 50 | 45 | 20 | Direct commercial doses |

Statutory adjustments scale baseline requirements: $+25\%$ for Low ($f=1.25$), $100\%$ for Medium ($f=1.00$), and $-25\%$ for High ($f=0.75$).

#### DAP-First Mass Balance Formulation
Because commercial fertilizers are compound carriers (Urea: 46% N; DAP: 18% N, 46% $\text{P}_2\text{O}_5$; MOP: 60% $\text{K}_2\text{O}$), DAP is computed first to satisfy the phosphorus requirement. The nitrogen supplied by DAP ($0.18 \times \text{DAP}$) is credited before Urea is calculated.

For Paddy, with baseline requirements in kg per acre ($50\text{ N} : 25\text{ P}_2\text{O}_5 : 16\text{ K}_2\text{O}$ per acre, corresponding to $120 : 60 : 40\text{ kg/ha}$):
$$\text{DAP}_{\text{kg/acre}} = 55 \times f_P; \quad N_{\text{DAP}} = 0.18 \times \text{DAP}_{\text{kg/acre}} \tag{3.31}$$
$$\text{Urea}_{\text{kg/acre}} = \frac{\max(0, \, 50 \times f_N - N_{\text{DAP}})}{0.46}; \quad \text{MOP}_{\text{kg/acre}} = \frac{16 \times f_K}{0.60} \tag{3.32}$$

*Worked Example:* For paddy with N Low ($f_N=1.25$), P Medium ($f_P=1.00$), and K High ($f_K=0.75$):
* $\text{DAP} = 55 \times 1.00 = 55.0\text{ kg/acre}$ (supplying $0.18 \times 55.0 = 9.9\text{ kg N}$).
* $\text{Urea} = (50 \times 1.25 - 9.9) / 0.46 = (62.5 - 9.9) / 0.46 = 114.3\text{ kg/acre}$.
* $\text{MOP} = 16 \times 0.75 / 0.60 = 20.0\text{ kg/acre}$.

```
========================================================================================
Algorithm 8: ANGRAU Fertilizer Advisory
========================================================================================
Input: Crop name, ICAR tiers (t_N, t_P, t_K), baseline Table 3.4
Output: Urea, DAP and MOP quantities in kg per acre
 1: f(t) ← 1.25 if t = Low;  1.00 if t = Medium;  0.75 if t = High
 2: f_N ← f(t_N);   f_P ← f(t_P);   f_K ← f(t_K)
 3: if crop = Paddy then
 4:     DAP ← 55 · f_P;   N_DAP ← 0.18 · DAP                                  ▹ Eq. (3.31)
 5:     Urea ← max(0, 50 · f_N − N_DAP) / 0.46;   MOP ← 16 · f_K / 0.60   ▹ Eq. (3.32)
 6: else if crop = Groundnut then
 7:     DAP ← 45 · f_P;   Urea ← 15 · f_N;   MOP ← 25 · f_K
 8: else
 9:     DAP ← 50 · f_P;   Urea ← 45 · f_N;   MOP ← 20 · f_K
10: return (Urea, DAP, MOP) rounded to 0.1 kg                          ▹ kg per acre
========================================================================================
```

---

### 3.2.9 Planned Multi-Sensor and Micronutrient Extensions
Future extensions include: (1) Sentinel-1 C-band SAR fusion (VV, VH, VH/VV, and RVI radar vegetation index) for all-weather penetration; (2) Spaceborne hyperspectral imaging (PRISMA, EnMAP) across 240 contiguous bands; and (3) Extension to secondary nutrients (S, Ca, Mg) and micronutrients (Zn, Fe, B) for full 12-parameter Soil Health Card generation.

---

### 3.2.10 Final Model Configuration
**Table 3.5: Final Model and Experimental Hyperparameter Configuration**
| Component | Hyperparameter / Setting | Verified Value |
| :--- | :--- | :--- |
| **Extra-Trees Regressor (Head A)** | Trees: validation / final production model | 400 / 450 |
| | Max depth / Min samples per leaf / Max features | 16 / 2 / 0.65 |
| **Extra-Trees Classifier (Head B)** | Trees: validation / final production model | 350 / 400 |
| | Max depth / Min samples per leaf / Max features | 14 / 2 / 0.65 |
| **Comparison Models (Temporal Test)** | Extra-Trees / Random Forest / Ridge / PLS | 350 trees (d=16) / 350 trees (d=12) / 20 alphas / 8 comp. |
| **Feature Selection** | TreeSHAP & MDI / RFE / Incremental ablation | 300 trees (d=12) / 100 trees (d=10) / 150 trees (d=10) |
| | PCA variance threshold / Consensus size | 95% / Top-10 MDI $\cap$ Top-10 RFE |
| **Preprocessing Pipeline** | Imputation / Standardization / Target transform | SimpleImputer(median) / StandardScaler / $\ln(1+y)$ for P, K |
| **Validation Protocol** | Random / Spatial-Block | 5 shuffled folds (seed 42) / 5 K-Means spatial sectors |
| | Temporal out-of-time split | Train 2023–24 & 2024–25; Evaluate on unseen 2025–26 |
| **Few-Shot Seasonal Calibration** | Anchor batch size $K$ | 25 random samples; evaluation on remaining 913 |
| **CQR Uncertainty Engine** | Calibration split / Quantile forest | 20% holdout / 350 trees, depth 12; 90% and 95% levels |

---

## 3.3 Flowchart and Process Execution Logic
Figure 3.10 and Table 3.6 synthesize the end-to-end algorithmic execution logic from raw data ingestion to farmer prescription delivery.

**Table 3.6: Summary of Algorithmic Modules in the AgriCare Framework**
| No. | Module (Stage) | Output Artifact | Key Computational Operations |
| :--- | :--- | :--- | :--- |
| **1** | Covariate Extraction (1) | 39 baseline covariates | Pre-sowing window, QA cloud mask, NDVI < 0.25 & BSI > 0.05 bare-soil filter, median composite |
| **2** | Feature Construction (2) | 45-D scaled matrix | Spectral indices, aspect sin/cos, Proxy TWI, domain interactions, zero-leakage preprocessing |
| **3** | Feature Selection (2) | Rankings, 6-tier ablation, PCA | TreeSHAP, RF-MDI, RFE, 95% PCA, 6-tier incremental ablation curves |
| **4** | Dual-Head Training (3) | Regressors & ICAR classifiers | Extra-Trees, $\ln(1+y)$ transform, zero-leakage 5-fold cross-validation |
| **5** | Spatial & Temporal Validation (3) | Honest generalization metrics | K-Means ($K=5$) sectors, ExtraTrees vs RandomForest/Ridge/PLS benchmark on 2025–26 |
| **6** | Few-Shot Calibration (3) | Calibrated predictions & tiers | Mean residual offset $\Delta$ from $K=25$ seasonal anchors, clip at zero |
| **7** | CQR Uncertainty Engine (3) | 90% and 95% prediction intervals | Quantile Random Forest, holdout conformal offset $\hat{q}$, PICP and MPIW evaluation |
| **8** | Advisory Engine (4) | Urea, DAP, MOP (kg/acre) | ICAR tier factors (+25%, 0%, -25%), DAP-first nitrogen mass balance |

---

## 3.4 Section Summary
This chapter described the AgriCare methodology from top to bottom. On the digitized ground truth of 909 Soil Health Cards (Section 3.1.5), a cloud-free, vegetation-free bare-soil composite and the terrain, climate and soil-texture layers are collected for every soil-test location (Stage 1); 45 physically meaningful features are engineered, standardized via zero-leakage fold pipelines, and tested (Stage 2); a dual-head Extra-Trees model gives exact nutrient values and fertility classes, validated at three levels, adapted to a new season with 25 anchors, and equipped with conformal prediction intervals (Stage 3); and the predicted class is converted into an actionable commercial fertilizer prescription in kg per acre (Stage 4). Every module was explained with physical reasoning, formal equations (3.1 to 3.32), structural diagrams, and formal pseudocode (Algorithms 1 to 8). The next chapter describes the experimental setup used to implement and evaluate the methodology.
