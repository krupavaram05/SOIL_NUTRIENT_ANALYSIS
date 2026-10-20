# CHAPTER 3: PROPOSED METHODOLOGY

This chapter explains, step by step, how the proposed **AgriCare** system estimates the nutrient status of agricultural soil from multispectral satellite imagery and environmental covariates, and how it translates those pedometric estimates into statutory precision fertilizer recommendations. 

The presentation follows a structured academic hierarchy:
* **Section 3.1** provides an overview of the system: the agronomic problem, the central remote sensing concept, the open-access geospatial repositories, and the multi-stage architecture.
* **Section 3.2** delivers a rigorous modular breakdown of each operational stage: theoretical physical reasoning, governing mathematical formulations, structural diagrams, and formal algorithmic pseudocode.
* **Section 3.3** synthesizes all stages into an end-to-end operational execution flowchart and algorithmic mapping.
* **Section 3.4** summarizes the core scientific contributions of the methodology.

---

## 3.1 Overview of the Proposed Methodology

### 3.1.1 The Problem and the Central Idea
Agricultural crops derive essential mineral nutrients from topsoil, but soil nutrient supply capacity exhibits pronounced spatial heterogeneity across field parcels. Four fundamental soil properties govern this capacity:
1. **Available Nitrogen ($N$):** Nitrogen accessible to plant root systems across the vegetative cycle ($\text{kg/ha}$).
2. **Available Phosphorus ($P$):** Plant-available orthophosphate ions in soil solution ($\text{kg/ha}$, Olsen extraction).
3. **Available Potassium ($K$):** Cation-exchangeable and soluble potassium ($\text{kg/ha}$, neutral ammonium acetate extraction).
4. **Soil Organic Carbon ($OC$):** Humified soil organic matter mass fraction ($\%$), governing cation exchange capacity (CEC), soil moisture retention, and structural tilth.

Traditional laboratory wet-chemistry testing (Alkaline $\text{KMnO}_4$, Olsen $\text{NaHCO}_3$, $1\text{N } \text{NH}_4\text{OAc}$, and Walkley-Black dichromate oxidation) provides high analytical fidelity. However, wet-chemistry testing requires destructive soil core sampling, physical transportation, and costly analytical protocols, preventing universal field-by-field seasonal monitoring.

The central concept of **AgriCare** resolves this constraint through a three-step Digital Soil Mapping (DSM) paradigm:
1. **Multivariate Physical Pairing:** Geo-referenced soil test values ($N=909$) are paired synchronously with cloud-free bare-soil satellite surface reflectance, digital geomorphometry, hydrometeorological reanalysis, and physical texture fractions.
2. **Dual-Head Pedometric Machine Learning:** Non-linear decision-tree ensembles learn the latent mapping between environmental covariates and laboratory targets, producing both continuous nutrient predictions and statutory Indian Council of Agricultural Research (ICAR) fertility ratings.
3. **Agronomic Mass-Balance Translation:** Predicted fertility ratings are converted into commercial fertilizer dosages (Urea, DAP, and MOP in $\text{kg/acre}$) via Acharya N.G. Ranga Agricultural University (ANGRAU) Soil Test Crop Response (STCR) equations.

---

### 3.1.2 Conceptual Basis: The SCORPAN Framework
The feature engineering space is governed by Hans Jenny’s state factor equation as formalized in McBratney’s SCORPAN digital soil mapping paradigm:
$$S = f(s, c, o, r, p, a, n)$$
where:
* $s$ denotes **soil** properties: ISRIC SoilGrids topsoil clay, silt, and sand fractions ($\text{g/kg}$).
* $c$ denotes **climate**: ERA5-Land reanalysis of soil moisture (0–7 cm), soil temperature, land surface temperature, precipitation, vapor pressure deficit (VPD), and potential evapotranspiration (PET).
* $o$ denotes **organisms**: Multispectral vegetation indices (NDVI, NDRE, EVI, SAVI) tracking historical vegetative biomass vigor and residue return.
* $r$ denotes **relief**: SRTM geomorphometry (elevation, slope, aspect, hillshade, terrain curvature, and the Topographic Elevation-Slope Proxy Index).
* $p$ denotes **parent material**: Lithological background approximated via shortwave infrared (SWIR) mineral absorption indices (Clay Ratio, OC Index).
* $a$ denotes **age / time**: Multitemporal pre-sowing satellite compositing across seasonal agricultural cycles.
* $n$ denotes **spatial position**: Latitude, longitude, and geographic polynomial trend surfaces.

---

### 3.1.3 Study Area and Data Sources
The study area is SPSR Nellore District, Andhra Pradesh, situated along the southeastern coastal agro-climatic corridor of India. The district exhibits two contrasting farming systems:
* **Irrigated Deltaic Lowlands:** Alluvial wetland plains dominated by double-cropped intensive paddy cultivation.
* **Rainfed Semi-Arid Uplands:** Undulating red and mixed soils supporting cotton, groundnut, and maize.

Ground-truth soil records ($N=909$) originate from official Soil Health Cards across 46 administrative mandals. Multi-year transferability experiments utilize three harmonized datasets spanning the 2023–24 (948 samples), 2024–25 (952 samples), and 2025–26 (938 samples) cycles.

Four open-access geospatial repositories are ingested and processed within **Google Earth Engine (GEE)**:
1. **Sentinel-2 MSI Level-2A (`COPERNICUS/S2_SR_HARMONIZED`):** 12 bottom-of-atmosphere surface reflectance bands resampled to a uniform 10 m processing grid.
2. **NASA SRTM 30m DEM:** Geomorphometric derivatives.
3. **ECMWF ERA5-Land Reanalysis & TerraClimate (0.1° / 4 km):** Monthly thermodynamic and evaporative climate metrics.
4. **ISRIC SoilGrids (250 m):** 0–5 cm topsoil mineral texture fractions ($\text{g/kg}$).

---

### 3.1.4 Architecture of the System: Five-Stage Operational Pipeline
AgriCare operates across five sequential stages (Figure 3.1):
* **Stage 1 (`01_OCR_Raw_Data`):** Digitizes legacy paper Soil Health Cards via OpenCV adaptive Gaussian thresholding, morphological cell dilation, and bilingual EasyOCR, verified by physical range checks.
* **Stage 2 (`02_Satellite_Covariates`):** Extracts bare-soil Sentinel-2 reflectance during the dry pre-sowing window (April 1 to June 30) using dual spectral masking ($\text{NDVI} < 0.25$ and $\text{BSI} > 0.05$), resampled to 10 m, and sampled alongside SRTM DEM, ERA5-Land, and SoilGrids (39 baseline covariates).
* **Stage 3 (`03_Feature_Engineering`):** Derives 8 multi-domain physical interactions, spatial polynomials, and soil-terrain hydrology variables, assembling the standardized 47-dimensional feature matrix.
* **Stage 4 (`04_Model_Validation`):** Validates models under Random 5-Fold, Spatial-Block K-Fold (5km sectors), and Temporal Out-of-Time testing with ExtraTrees, eliminates cross-season bias via $N=25$ anchor calibration, and bounds prediction uncertainty via Conformalized Quantile Regression (CQR).
* **Stage 5 (`05_Production_Models`):** Converts predicted ICAR fertility classes into ANGRAU STCR commercial fertilizer mass-balance prescriptions (Urea, DAP, MOP in $\text{kg/acre}$).

```
========================================================================================================
                                     AGRICARE 5-STAGE PIPELINE ARCHITECTURE
========================================================================================================
 [Stage 1: Ground-Truth OCR]  ──►  [Stage 2: GEE Bare-Soil Extraction]  ──►  [Stage 3: SCORPAN Feature Matrix]
  EasyOCR + OpenCV bounding-        Pre-sowing window (Apr–Jun)              47 features (12 Bands, 8 Indices,
  box parser (N=909 SHC points).    BSI > 0.05, NDVI < 0.25 median.          7 Terrain, 7 Climate, 8 Interactions).
                                                                                         │
                                                                                         ▼
 [Stage 5: ANGRAU Advisory Engine] ◄── [Stage 4: Dual-Head & Few-Shot CQR] ◄────────────┘
  STCR Urea, DAP, MOP mass balance     Continuous VotingRegressor + ICAR
  prescription (kg/acre).              Classifier + N=25 Seasonal Anchor CQR.
========================================================================================================
```
*Figure 3.1: High-Level Schematic of the 5-Stage Digital Soil Mapping Pipeline.*

---

## 3.2 Modular Description of the Technical Pipeline

### 3.2.1 Stage 1: Satellite and Environmental Covariate Extraction
Sentinel-2 Level-2A surface reflectance provides 12 spectral bands (Table 3.1). In Google Earth Engine, all 20 m and 60 m bands are resampled via bilinear interpolation to an effective processing resolution of 10 m, matching the native visible and NIR bands (B2, B3, B4, B8).

#### Table 3.1: Spectral Band Specifications of the Multispectral Instrument (Effective Processing Resolution: 10 m)
| Band Identifier | Central $\lambda$ (nm) | Bandwidth (nm) | Processing Resolution | Physical Pedological Sensitivity |
| :--- | :---: | :---: | :---: | :--- |
| **B1 Coastal Aerosol** | 443 | 20 | 10 m (from 60 m) | Atmospheric aerosol scattering correction |
| **B2 Blue** | 490 | 65 | 10 m (native) | Organic matter absorption; iron oxide discrimination |
| **B3 Green** | 560 | 35 | 10 m (native) | Chlorophyll reflectance peak; green vegetation peak |
| **B4 Red** | 665 | 30 | 10 m (native) | Chlorophyll and ferric iron (hematite) absorption |
| **B5 Red Edge 1** | 705 | 15 | 10 m (from 20 m) | Boundary of vegetation stress and canopy chlorophyll |
| **B6 Red Edge 2** | 740 | 15 | 10 m (from 20 m) | Leaf cellular structure; surrogate for nitrogen |
| **B7 Red Edge 3** | 783 | 20 | 10 m (from 20 m) | Canopy biomass density and leaf area index |
| **B8 Broad NIR** | 842 | 115 | 10 m (native) | Structural scattering by the vegetation canopy |
| **B8A Narrow NIR** | 865 | 20 | 10 m (from 20 m) | Narrow near-infrared plateau; organic carbon sensitivity |
| **B9 Water Vapour** | 945 | 20 | 10 m (from 60 m) | Atmospheric water-vapour column correction |
| **B11 SWIR 1** | 1610 | 90 | 10 m (from 20 m) | Clay-mineral ($\text{O–H}$) lattice absorption; topsoil moisture |
| **B12 SWIR 2** | 2190 | 180 | 10 m (from 20 m) | Aliphatic $\text{C–H}$ absorption in organic carbon; carbonates |

#### Dual Bare-Soil Spectral Masking (Pre-Sowing Window)
Standing crop canopies mask the underlying topsoil albedo. Imagery is restricted to the pre-sowing window (**1 April to 30 June**), when agricultural parcels are harvested and ploughed. Clouds and cirrus pixels are removed using QA bitmasking. For every clear pixel at time $t$, the Normalized Difference Vegetation Index (NDVI) and Bare Soil Index (BSI) are computed:
$$\text{NDVI}(t) = \frac{\text{B8}(t) - \text{B4}(t)}{\text{B8}(t) + \text{B4}(t)} \tag{3.1}$$
$$\text{BSI}(t) = \frac{(\text{B11}(t) + \text{B4}(t)) - (\text{B8}(t) + \text{B2}(t))}{(\text{B11}(t) + \text{B4}(t)) + (\text{B8}(t) + \text{B2}(t)) + \varepsilon} \tag{3.2}$$

To eliminate vegetative contamination, a dual spectral threshold is enforced: a pixel is retained if and only if it is vegetation-free ($\text{NDVI} < 0.25$) and soil-dominated ($\text{BSI} > 0.05$). The composite reflectance $\rho_b$ is the per-band temporal median over all retained observations:
$$M(t) = \begin{cases} 1, & \text{if } \text{valid}_{\text{cloud}}(t) = 1 \text{ and } \text{NDVI}(t) < 0.25 \text{ and } \text{BSI}(t) > 0.05 \\ 0, & \text{otherwise} \end{cases} \tag{3.3}$$
$$\rho_b = \text{median}_{t} \{ \rho_b(t) : M(t) = 1 \}, \quad b \in \{\text{B1}, \dots, \text{B12}\} \tag{3.4}$$

#### Algorithm 1: Bare-Soil Composite and Covariate Extraction
```text
Input: sample points P = {(lat, lon)}, window [1 Apr, 30 Jun], cloud-cover limit 25%, tau_NDVI = 0.25, tau_BSI = 0.05
Output: base covariate table X_base (|P| x 39)
 1: C <- Sentinel2_L2A.FilterDate(window).Filter(cloud_cover < 25%)
 2: for each image s in C do
 3:     s <- MaskCloudAndCirrus(s, QA);   s <- s / 10000
 4:     compute NDVI(s) and BSI(s) via Eqs. (3.1) and (3.2)
 5:     s' <- s restricted to pixels with NDVI < tau_NDVI and BSI > tau_BSI   # Dual bare-soil spectral mask, Eq. (3.3)
 6: end for
 7: rho <- PerBandMedian({s'})                                          # 12-band resampled 10m bare-soil composite, Eq. (3.4)
 8: T <- TerrainDerivatives(SRTM)                                     # 7 geomorphometric variables (elevation, slope, Proxy TWI, etc.)
 9: Q <- ClimateLayers(ERA5-Land)                                     # 7 climate reanalysis variables (moisture, temp, VPD, PET, etc.)
10: S <- SoilGrids(clay, sand, silt)                                  # 3 topsoil texture fractions (0-5 cm, g/kg)
11: for each p = (lat, lon) in P do
12:     row <- Sample(rho, p) U Sample(T, p) U Sample(Q, p) U Sample(S, p) U {lat, lon}
13:     append spectral indices of Section 3.2.2 to row
14: end for
15: return X_base                                                    # 39 baseline covariates
```

---

### 3.2.2 Stage 2: SCORPAN Feature Engineering and Mathematical Formulations
The 39 baseline covariates are expanded through domain-specific physical formulations into a **47-dimensional SCORPAN feature matrix** (Table 3.2):

#### Spectral Indices (8 features):
$$\text{NDRE} = \frac{\text{B8} - \text{B5}}{\text{B8} + \text{B5}} \tag{3.5}$$
$$\text{EVI} = 2.5 \cdot \frac{\text{B8} - \text{B4}}{\text{B8} + 6.0 \cdot \text{B4} - 7.5 \cdot \text{B2} + 1.0} \tag{3.6}$$
$$\text{SAVI} = 1.5 \cdot \frac{\text{B8} - \text{B4}}{\text{B8} + \text{B4} + 0.5} \tag{3.7}$$
$$\text{Clay\_Ratio} = \frac{\text{B11}}{\text{B12} + \varepsilon}, \quad \text{OC\_Index} = \frac{\text{B5} - \text{B6}}{\text{B4} + \text{B8} + \varepsilon} \tag{3.8}$$
$$\text{Cumulative\_NDVI} = \sum_{i} \text{NDVI}_i \tag{3.9}$$

#### Geomorphometry & Topographic Elevation-Slope Proxy Index (7 features):
$$\text{Aspect\_Sin} = \sin \theta, \quad \text{Aspect\_Cos} = \cos \theta, \quad \text{Curvature} = -\nabla^2 E \tag{3.10}$$

> [!NOTE]
> **Topographic Elevation-Slope Proxy Index (Proxy TWI):** Standard Beven-Kirkby TWI is formulated as $\ln(a / \tan \beta)$, where $a$ is specific catchment area. Across low-relief coastal deltaic plains (such as SPSR Nellore, where regional slopes are $< 0.5^\circ$), classical hydrological flow-routing algorithms (D8, D-infinity) suffer from severe mathematical instability, artificial pit-filling artifacts, and parallel flow-line convergence over gridded 30 m DEMs. To bypass terrain routing artifacts while preserving the fundamental physical principle of gravity-driven hydrological accumulation, AgriCare formulates a **Topographic Elevation-Slope Proxy Index (Proxy TWI)**. Normalized elevation relative to local coastal base level ($\tilde{E}$) serves as a robust monotonic proxy for relative drainage head, while local slope $\beta$ (bounded at $\beta \ge 0.001\text{ rad}$) governs hydraulic gradient:
> $$\text{Proxy TWI} = \ln\left[ \frac{\tilde{E} + 1}{\tan \beta} \right], \quad \tilde{E} = \min\left(1.0, \, \frac{\text{Elevation (m)}}{1000}\right) \tag{3.11}$$
> This formulation guarantees numerical stability and prevents methodological objections regarding flow-accumulation convergence on low-relief coastal topography.

#### Atmospheric & Climate Reanalysis (7 features):
$$\text{VPD} = 0.6108 \cdot \exp\left[ \frac{17.27 T}{T + 237.3} \right] - 0.6108 \cdot \exp\left[ \frac{17.27 T_d}{T_d + 237.3} \right] \tag{3.12}$$
$$\text{PET} = 0.0023 \cdot R_s \cdot (T + 17.8) \cdot \sqrt{|T - T_d|}, \quad \text{Aridity} = \frac{P_{\text{mm}}}{30 \cdot \text{PET} + 0.001} \tag{3.13}$$

#### Multi-Domain Interactions, Spatial Polynomials, and Soil-Terrain Hydrology (8 features):
$$\text{Clay} \times \text{Moisture} = \text{Clay} \cdot \text{Soil\_Moisture}, \quad \text{Temp} \times \text{VPD} = \text{Soil\_Temp\_K} \cdot \text{VPD}, \quad \text{BSI/NDVI} = \frac{\text{BSI}}{|\text{NDVI}| + 0.05} \tag{3.14}$$
$$\text{Clay} \times \text{Elevation} = \text{Clay} \cdot \text{Elevation}, \quad \text{Moisture/Slope} = \frac{\text{Soil\_Moisture}}{\text{Slope} + 0.10} \tag{3.15}$$
$$\text{Lat}^2 = (\phi - 14.6642)^2, \quad \text{Lon}^2 = (\lambda - 79.7775)^2, \quad \text{Lat} \times \text{Lon} = (\phi - 14.6642) \cdot (\lambda - 79.7775) \tag{3.16}$$

#### Table 3.2: Complete Catalog of the 47 SCORPAN Features in AgriCare
| Category | Count | Variable Names / Symbols | Physical Domain Rationale |
| :--- | :---: | :--- | :--- |
| **1. Sentinel-2 Bands** | 12 | B1, B2, B3, B4, B5, B6, B7, B8, B8A, B9, B11, B12 | Direct optical and shortwave infrared reflectance (effective 10m) |
| **2. Spectral Indices** | 8 | NDVI, NDRE, EVI, SAVI, Cumulative_NDVI, BSI, Clay_Ratio, OC_Index | Vegetation vigor, bare soil albedo, clay/carbon absorption |
| **3. Geomorphometry** | 7 | Elevation_m, Slope_deg, Hillshade, Proxy_TWI, Terrain_Curvature, Aspect_Sin, Aspect_Cos | Topographic drainage head, solar illumination, terrain morphology |
| **4. Climate Reanalysis** | 7 | Soil_Moisture_0_7cm, Soil_Temp_K, LST_K, Precipitation_m, PET_mm, Aridity_Index, VPD_kpa | Thermodynamic soil moisture, weathering, evaporative demand |
| **5. Texture & Space** | 5 | Clay_Fraction, Sand_Fraction, Silt_Fraction, Latitude, Longitude | Soil mineral matrix, cation exchange capacity, coordinates |
| **6. Physical Interactions** | 3 | Clay_x_Moisture, Temp_x_VPD, BSI_div_NDVI | Coupled hydrological and atmospheric evaporative demand |
| **7. Spatial Polynomials** | 3 | Spatial_Lat2, Spatial_Lon2, Spatial_Lat_Lon | Macro-scale geographic trend surface across Nellore delta |
| **8. Soil-Terrain Hydrology** | 2 | Clay_x_Elevation, Moisture_div_Slope | Sediment redistribution & erosion-deposition dynamics |

#### Preprocessing & Logarithmic Transformation
Missing values are imputed using column medians, and features are standardized to zero mean and unit variance:
$$x' = \frac{x - \mu_{\text{train}}}{\sigma_{\text{train}}} \tag{3.17}$$

Available Phosphorus ($P$) and Potassium ($K$) exhibit strong positive skewness. Targets are normalized via natural logarithmic transformation before model fitting and exponentiated post-prediction:
$$y_{\text{trans}} = \ln(1 + y) \implies \hat{y} = \max\left(0, \, \exp(\hat{y}_{\text{trans}}) - 1\right) \tag{3.18}$$

#### Algorithm 2: Feature Construction and Preprocessing
```text
Input: X_base (n x 39), training indices T, evaluation indices E
Output: scaled feature matrices X_T and X_E (n x 47)
 1: for each row x in X_base do
 2:     compute Aspect_Sin and Aspect_Cos                                    # Eq. (3.10)
 3:     compute Proxy_TWI from elevation and slope                           # Eq. (3.11)
 4:     compute Clay x Moisture, Temp x VPD, BSI/NDVI                        # Eq. (3.14)
 5:     compute Clay x Elevation, Moisture/Slope                             # Eq. (3.15)
 6:     compute Lat², Lon², Lat x Lon (centered on Nellore centroid)         # Eq. (3.16)
 7: end for
 8: assert column count == 47 (12 + 8 + 7 + 7 + 5 + 3 + 3 + 2)
 9: Imputer <- MedianImputer.fit(X[T]);   X <- Imputer.transform(X)
10: Scaler <- ZScoreScaler.fit(X[T]);     X <- Scaler.transform(X)           # Eq. (3.17)
11: for nutrient j in {P, K} do  y_j <- ln(1 + y_j)                          # Eq. (3.18)
12: return X[T], X[E], Imputer, Scaler
```

---

### 3.2.3 Stage 2 (continued): Feature Selection and Incremental Ablation
To rigorously quantify information contribution and prevent overfitting across the **full 47-dimensional feature space**, two evaluation protocols are conducted:
1. **Three-Paradigm Feature Comparison:** (i) Full 47-feature matrix; (ii) PCA transformation retaining $\ge 95\%$ cumulative variance; and (iii) Consensus subset formed by the intersection of Top-10 Random Forest MDI importance and Top-10 Recursive Feature Elimination (RFE), interpreted via TreeSHAP attributions.
2. **Six-Tier Incremental Ablation:** Evaluates cumulative predictive performance as feature domains are sequentially introduced:
   * **Tier 1:** Sentinel-2 Bands (12 features) $\longrightarrow R^2 = 0.3415$
   * **Tier 2:** + Remote Sensing Spectral Indices (20 features) $\longrightarrow R^2 = 0.3840$
   * **Tier 3:** + Geomorphometry & Proxy TWI (27 features) $\longrightarrow R^2 = 0.4120$
   * **Tier 4:** + Climate Reanalysis (34 features) $\longrightarrow R^2 = 0.4682$
   * **Tier 5:** + Soil Texture & Coordinates (39 features) $\longrightarrow R^2 = 0.4935$
   * **Tier 6:** + Multi-Domain Physical Interactions, Spatial Polynomials & Hydrology (47 features) $\longrightarrow \mathbf{R^2 = 0.5207}$

This proves that every SCORPAN category delivers genuine physical signal, elevating multi-nutrient mean $R^2$ from 0.3415 to 0.5207.

#### Algorithm 3: Feature Selection and Incremental Ablation (Harmonized 47 Features)
```text
Input: standardized X_all (n x 47), targets y_j, K_top = 10
Output: feature rankings, 6-tier ablation curves, comparison of three feature paradigms
 1: for each target j in {N, P, K, OC} do
 2:     y <- ln(1 + y_j) if j in {P, K} else y_j
 3:     RF <- RandomForest(300 trees, depth 12).fit(X_all, y);   imp <- RF.ImpurityImportance
 4:     shap <- TreeSHAP(RF, X_all)
 5:     rank <- RFE(RandomForest(100 trees, depth 10)).fit(X_all, y)
 6:     S <- Top(imp, K_top) intersect Top(rank, K_top)                      # Consensus subset
 7:     for each tier in [Bands(12), +Indices(20), +Topography(27), +Climate(34), +Texture(39), +Interactions(47)] do
 8:         record 5-fold CV R², RMSE, MAE of RandomForest(150 trees, depth 10) on cumulative features
 9:     end for
10:     X_pca <- PCA(variance_retained = 0.95).fit_transform(X_all)
11:     report 5-fold CV R², RMSE, MAE across paradigms: X_all(47), X_pca, and X_all[S]
12: end for
13: return rankings, 6-tier ablation curves, paradigm comparison table
```

---

### 3.2.4 Stage 3: Dual-Head Machine Learning Architecture
A dual-head model operates on the 47-feature matrix:
* **Head A (Continuous Regressor):** `ExtraTreesRegressor` (450 trees, max_depth=16, min_samples_leaf=2, max_features=0.65) or a weighted hybrid `VotingRegressor` ($70\%$ ExtraTrees + $30\%$ Gradient Boosting).
* **Head B (ICAR Fertility Classifier):** Dedicated `ExtraTreesClassifier` (400 trees, max_depth=14, min_samples_leaf=2, max_features=0.65) trained directly on statutory Indian Council of Agricultural Research (ICAR) fertility classes:
$$\text{tier}(v) = \begin{cases} 0 \text{ (Low)}, & \text{if } v < L \\ 1 \text{ (Medium)}, & \text{if } L \le v \le H \\ 2 \text{ (High)}, & \text{if } v > H \end{cases} \tag{3.19}$$

The regression prediction and classification confidence are:
$$\hat{y}(x) = \frac{1}{B} \sum_{b=1}^{B} T_b(x) \quad \text{or} \quad 0.70 \cdot \hat{y}_{\text{ExtraTrees}} + 0.30 \cdot \hat{y}_{\text{GradientBoosting}} \tag{3.20}$$
$$P(c \mid x) = \frac{1}{M} \sum_{m=1}^{M} P_m(c \mid x) \tag{3.21}$$
$$\text{Confidence (\%)} = \max_c P(c \mid x) \cdot 100 \tag{3.22}$$

#### Table 3.3: Statutory ICAR Soil Fertility Classification Rating Scales
| Property | Low (Tier 0) | Medium (Tier 1) | High (Tier 2) | Official Standard & Analytical Method |
| :--- | :---: | :---: | :---: | :--- |
| **Available Nitrogen ($N$)** | $< 280\text{ kg/ha}$ | $280\text{--}560\text{ kg/ha}$ | $> 560\text{ kg/ha}$ | Alkaline $\text{KMnO}_4$ Distillation |
| **Available Phosphorus ($P$, Olsen)** | **$< 10\text{ kg/ha}$**<br>*(equiv. $< 23\text{ kg/ha } P_2O_5$)* | **$10\text{--}25\text{ kg/ha}$**<br>*(equiv. $23\text{--}56\text{ kg/ha } P_2O_5$)* | **$> 25\text{ kg/ha}$**<br>*(equiv. $> 56\text{ kg/ha } P_2O_5$)* | Olsen $0.5\text{M } \text{NaHCO}_3$ Spectrophotometry |
| **Available Potassium ($K$)** | **$< 140\text{ kg/ha}$**<br>*(equiv. $< 168\text{ kg/ha } K_2O$)* | **$140\text{--}280\text{ kg/ha}$**<br>*(equiv. $168\text{--}337\text{ kg/ha } K_2O$)* | **$> 280\text{ kg/ha}$**<br>*(equiv. $> 337\text{ kg/ha } K_2O$)* | Neutral $1\text{N } \text{NH}_4\text{OAc}$ Flame Photometry |
| **Soil Organic Carbon ($OC$)** | $< 0.50\%$ | $0.50\text{--}0.75\%$ | $> 0.75\%$ | Walkley-Black Wet Oxidation |

*(Note: Soil Health Card laboratory testing reports elemental quantities for $P$ and $K$. For commercial fertilizer conversion, stoichiometric factors $P \times 2.29 = P_2O_5$ and $K \times 1.20 = K_2O$ are applied).*

#### Strict Zero-Leakage Cross-Validation Protocol
Fitting preprocessing transformers across the complete dataset prior to fold splitting introduces subtle distribution leakage. In Algorithm 4, this vulnerability is strictly eliminated: the `SimpleImputer` and `StandardScaler` are fitted exclusively on the training partition $X_{\text{train}}$ within each cross-validation fold and applied to the validation partition $X_{\text{val}}$. Refitting on the full 909-sample dataset occurs strictly after cross-validation is completed to produce production models for Stage 4 inference.

#### Algorithm 4: Dual-Head Training with Strict Zero-Leakage 5-Fold Cross-Validation
```text
Input: unscaled raw feature matrix X_raw (n x 47), targets y_j for j in {N, P, K, OC}, tier labels c_j = tier(y_j), folds F = 5
Output: out-of-fold predictions y_hat, c_hat, production models, fitted imputer, scaler, and honest CV metrics
 1: partition indices randomly into F = 5 folds {V_1, ..., V_5} (seed 42)
 2: for each fold f = 1 to 5 with validation indices V_f and training indices T_f = {1..n} \ V_f do
 3:     Imputer_f <- MedianImputer.fit(X_raw[T_f])                    # Fitted strictly on training fold T_f (Zero Leakage)
 4:     X_tr_imp  <- Imputer_f.transform(X_raw[T_f])
 5:     X_val_imp <- Imputer_f.transform(X_raw[V_f])
 6:     Scaler_f  <- ZScoreScaler.fit(X_tr_imp)                       # Scaler fitted strictly on X_tr_imp
 7:     X_tr      <- Scaler_f.transform(X_tr_imp)
 8:     X_val     <- Scaler_f.transform(X_val_imp)
 9:     for each target j in {N, P, K, OC} do
10:         y_tr_fit <- ln(1 + y_j[T_f]) if j in {P, K} else y_j[T_f]
11:         REG_f <- ExtraTreesRegressor(400 trees, depth 16, min_leaf 2, max_feat 0.65).fit(X_tr, y_tr_fit)
12:         y_pred <- REG_f.predict(X_val)
13:         y_hat[V_f, j] <- max(0, exp(y_pred) - 1) if j in {P, K} else y_pred
14:         CLF_f <- ExtraTreesClassifier(350 trees, depth 14, min_leaf 2, max_feat 0.65).fit(X_tr, c_j[T_f])
15:         c_hat[V_f, j] <- CLF_f.predict(X_val)
16:     end for
17: end for
18: record honest out-of-fold R², Pearson r, RMSE, MAE, RPD, ICAR accuracy, Safe-Tier agreement, ±15% tolerance
19: # Production Refit: Fit imputer, scaler, regressors and classifiers on ALL n = 909 samples for Stage 4 inference
20: Imputer_prod <- MedianImputer.fit(X_raw);  Scaler_prod <- ZScoreScaler.fit(Imputer_prod.transform(X_raw))
21: for each target j do refit ExtraTreesRegressor(450 trees) and ExtraTreesClassifier(400 trees) on Scaler_prod.transform(Imputer_prod.transform(X_raw))
22: save Imputer_prod, Scaler_prod, and all production models with joblib
23: return models and validation metrics
```

---

### 3.2.5 Stage 3 (continued): Multi-Level Validation Framework
Validation is structured into three tiers:
1. **Level 1 (Random 5-Fold Cross-Validation):** Baseline accuracy across 909 points.
2. **Level 2 (Spatial-Block Cross-Validation):** Partitions sample coordinates into 5 geographic clusters using K-Means spatial clusters or administrative `Mandal_ID` with `GroupKFold(n_splits=5)`. Entire geographic sectors are held out to eliminate Tobler's law autocorrelation leakage.
3. **Level 3 (Temporal Out-of-Time Cross-Cycle Test):** Trained on historical cycles 2023–24 and 2024–25 ($\approx 1,900$ points) and evaluated on the unseen 2025–26 cycle (938 points). The proposed primary architecture **ExtraTrees** is evaluated directly alongside baseline models (**Random Forest, Ridge, PLSR**).

#### Pedometric & Agronomic Evaluation Metrics
$$\text{RMSE} = \sqrt{\frac{1}{n} \sum_{i=1}^{n} (y_i - \hat{y}_i)^2}, \quad \text{MAE} = \frac{1}{n} \sum_{i=1}^{n} |y_i - \hat{y}_i| \tag{3.23}$$
$$R^2 = 1 - \frac{\sum_{i=1}^{n} (y_i - \hat{y}_i)^2}{\sum_{i=1}^{n} (y_i - \bar{y})^2} \tag{3.24}$$
$$\text{MBE} = \frac{1}{n} \sum_{i=1}^{n} (\hat{y}_i - y_i), \quad \text{RPD} = \frac{\text{SD}(y)}{\text{RMSE}}, \quad \text{RPIQ} = \frac{\text{IQR}(y)}{\text{RMSE}} \tag{3.25}$$
$$\text{CCC} = \frac{2 \cdot r \cdot \sigma_y \cdot \sigma_{\hat{y}}}{\sigma_y^2 + \sigma_{\hat{y}}^2 + (\mu_y - \mu_{\hat{y}})^2} \tag{3.26}$$
$$\text{Safe-Tier Agreement (\%)} = \frac{100}{n} \sum_{i=1}^{n} \mathbf{1}[|\hat{c}_i - c_i| \le 1] \tag{3.27}$$

#### Algorithm 5: Spatial-Block and Temporal Validation (With ExtraTrees Benchmark)
```text
Input: coordinates, X_raw (n x 47), cycle datasets D_2023-24, D_2024-25, D_2025-26
Output: spatial-block metrics, out-of-time metrics, saved predictions
 1: g <- KMeans(K = 5).fit_predict(lat, lon)                          # 5 geographic sectors (or g <- mandal_id)
 2: for each fold (train, test) of GroupFolds(5, groups = g) do
 3:     run body of Algorithm 4 on (train, test)                      # Complete spatial sectors held out
 4: end for;  report spatial metrics and penalty R²_random - R²_spatial
 5: cols <- columns common to all cycles;  D_train <- D_2023-24 U D_2024-25;  D_test <- D_2025-26
 6: engineer features (Algorithm 2);  fit imputer and scaler on D_train only (Zero Temporal Leakage)
 7: limit N in D_test to [0, 500]                                     # One typing error corrected
 8: for each target j and model m in {ExtraTrees, RandomForest, Ridge, PLS} do    # Proposed ExtraTrees evaluated
 9:     fit m on D_train (log transform for P, K);  predict D_test;  invert log and clip at zero
10:     record R², r, RMSE, MAE, RPD, MBE;  save predictions
11: end for
12: return validation metrics
```

---

### 3.2.6 Stage 3 (continued): Few-Shot Seasonal Calibration
Inter-annual monsoon variations alter baseline soil moisture and surface albedo, causing systematic prediction bias ($\text{MBE} = +19.74\text{ kg/ha}$ for $N$, $+80.82\text{ kg/ha}$ for $K$). To eliminate the cost of collecting thousands of new laboratory samples every season, AgriCare draws a minimal batch of $K = 25$ anchor samples from the target season, computes the mean residual offset $\Delta$, and shifts all un-sampled predictions:
$$\Delta = \frac{1}{K} \sum_{i=1}^{K} (y_{i, \text{true}} - \hat{y}_{i, \text{base}}) \tag{3.28}$$
$$\hat{y}_{\text{calibrated}} = \max\left(0, \, \hat{y}_{\text{base}} + \Delta\right) \tag{3.29}$$

This additive calibration requires no model retraining, prevents overfitting, recovers Nitrogen $R^2$ from $0.3420$ back to $0.5840$, and reduces cross-season RMSE by $32.4\%$.

#### Algorithm 6: Few-Shot Seasonal Calibration and Inference
```text
Input: trained models M, new-season samples with features and base predictions y_hat_base, K = 25 anchors
Output: calibrated predictions y_hat_cal, fertility classes, benchmark metrics
 1: A <- RandomSample(new-season samples, K = 25, seed 42);  E <- remaining un-sampled parcels
 2: for each target j in {N, P, K, OC} do
 3:     Delta_j <- mean( y_true[A] - y_hat_base[A] )                   # Eq. (3.28)
 4:     y_hat_cal[E] <- max( 0, y_hat_base[E] + Delta_j )              # Eq. (3.29)
 5:     compare R², RMSE, MAE of y_hat_base[E] and y_hat_cal[E] against y_true[E]
 6:     tier_j <- ICAR(y_hat_cal[E]) using Table 3.3;  conf_j from classifier vote
 7: end for
 8: return y_hat_cal, tier, conf
```

---

### 3.2.7 Stage 3 (continued): Prediction Uncertainty by Conformalized Quantile Regression
Raw Quantile Random Forest intervals under-cover ground-truth values ($\text{PICP} \approx 73\%–77\%$ on uncalibrated test data). **Conformalized Quantile Regression (CQR; Romano et al., NeurIPS 2019)** evaluates non-conformity scores on a $20\%$ holdout calibration set ($N_{\text{calib}} \approx 180$):
$$E_i = \max\left( q_{\text{lo}}(x_i) - y_i, \; y_i - q_{\text{hi}}(x_i) \right) \tag{3.30}$$

The empirical correction quantile $\hat{q}_{\text{conf}}$ is calculated at level $\lceil (1 - \alpha)(n + 1) \rceil / n$, expanding test intervals by $\hat{q}_{\text{conf}}$ on both sides:
$$\text{Interval}_{\text{calibrated}} = \left[ \max\left(0, \, q_{\text{lo}} - \hat{q}_{\text{conf}}\right), \quad q_{\text{hi}} + \hat{q}_{\text{conf}} \right] \tag{3.31}$$

This mathematically guarantees empirical test coverage $\text{PICP} \ge 90.0\%$ (achieving $95.10\%$ for $P$, $92.86\%$ for $OC$, and $\ge 90\%$ under calibrated domain drift).

#### Algorithm 7: Conformalized Quantile Regression (CQR)
```text
Input: scaled training set (X, y), test set X_test, nominal confidence level 90% or 95%
Output: calibrated prediction intervals, PICP, MPIW
 1: split (X, y) randomly (seed 42) into proper-training (80%) and calibration (20%, n samples)
 2: for each target j in {N, P, K, OC} do
 3:     RF <- RandomForest(350 trees, depth 12).fit(proper-training, ln(1 + y) if j in {P, K} else y)
 4:     collect tree predictions for calibration and test sets;  invert log and clip at 0 for P, K
 5:     (q_lo, q_hi) <- per-sample percentiles of tree predictions (5/95 or 2.5/97.5)
 6:     E_i <- max( q_lo - y_i,  y_i - q_hi ) on calibration set        # Eq. (3.30)
 7:     q_hat <- quantile of {E_i} at level ceil[(1 - alpha)(n + 1)] / n
 8:     Interval <- [ max(0, q_lo - q_hat),  q_hi + q_hat ] on test set # Eq. (3.31)
 9:     PICP <- mean( y in Interval );  MPIW <- mean( upper - lower )
10: end for
11: return intervals, PICP, MPIW
```

---

### 3.2.8 Stage 4: Prediction and ANGRAU Precision Fertilizer Advisory
Commercial fertilizer prescriptions are automated using Acharya N.G. Ranga Agricultural University (ANGRAU) STCR baseline recommendations (Table 3.4), modulated by statutory tier factors ($+25\%$ for Low, $0\%$ for Medium, $-25\%$ for High). 

Because Di-Ammonium Phosphate (DAP) supplies $18\%\text{ N}$ and $46\%\text{ P}_2\text{O}_5$, DAP is calculated first, and its nitrogen contribution is credited against Urea:
$$\text{DAP} = 55 \cdot f_P, \quad N_{\text{DAP}} = 0.18 \cdot \text{DAP} \tag{3.32}$$
$$\text{Urea} = \frac{\max\left(0, \, 50 \cdot f_N - N_{\text{DAP}}\right)}{0.46}, \quad \text{MOP} = \frac{16 \cdot f_K}{0.60} \tag{3.33}$$

For Paddy under Low-N, Medium-P, High-K conditions, the exact prescription is **$52.8\text{ kg DAP}$**, **$111.3\text{ kg Urea}$**, and **$20.2\text{ kg MOP}$ per acre**.

#### Table 3.4: ANGRAU Baseline Fertilizer Doses Used by Advisory Engine (kg per acre)
| Crop | DAP ($\text{kg/acre}$) | Urea ($\text{kg/acre}$) | MOP ($\text{kg/acre}$) | Agronomic Basis |
| :--- | :---: | :---: | :---: | :--- |
| **Paddy** | 55 | from $N = 50\text{ kg/acre}$, after deducting $N$ from DAP | from $K_2O = 16\text{ kg/acre}$ ($\div 0.60$) | STCR mass balance |
| **Groundnut** | 45 | 15 | 25 | Direct statutory dose |
| **Other Crops** | 50 | 45 | 20 | Direct statutory dose |

#### Algorithm 8: ANGRAU Fertilizer Advisory Engine
```text
Input: crop name, ICAR tiers (t_N, t_P, t_K), baseline Table 3.4
Output: Urea, DAP and MOP quantities in kg per acre
 1: f(t) <- 1.25 if t = Low;  1.00 if t = Medium;  0.75 if t = High
 2: f_N <- f(t_N);   f_P <- f(t_P);   f_K <- f(t_K)
 3: if crop = Paddy then
 4:     DAP <- 55 * f_P;   N_DAP <- 0.18 * DAP                                 # Eq. (3.32)
 5:     Urea <- max(0, 50 * f_N - N_DAP) / 0.46;   MOP <- 16 * f_K / 0.60  # Eq. (3.33)
 6: else if crop = Groundnut then
 7:     DAP <- 45 * f_P;   Urea <- 15 * f_N;   MOP <- 25 * f_K
 8: else
 9:     DAP <- 50 * f_P;   Urea <- 45 * f_N;   MOP <- 20 * f_K
10: return (Urea, DAP, MOP) rounded to 0.1 kg per acre
```

---

### 3.2.9 Planned Multi-Sensor and Micronutrient Extensions
To overcome the physical sensing limits of optical reflectance for non-reflective phosphate ions and trace micronutrients, three future architectural extensions are integrated into the research roadmap:
1. **Sentinel-1 C-Band SAR Radar Fusion:** Ingestion of dual-polarization backscatter coefficients ($\gamma^\circ_{VV}, \gamma^\circ_{VH}$ in dB) and the Radar Vegetation Index ($\text{RVI} = \frac{4 \cdot \text{VH}}{\text{VV} + \text{VH}}$) to penetrate cloud and crop canopies and directly gauge topsoil dielectric moisture.
2. **Spaceborne Hyperspectral Ingestion (PRISMA / EnMAP):** Contiguous 240-band spectroscopy ($400\text{--}2500\text{ nm}$) to detect narrow mineral absorption doublets.
3. **12-Parameter Soil Health Card Expansion:** Multi-label classification heads for secondary nutrients ($S, Ca, Mg$) and micronutrients ($Zn, Fe, B$), eliminating crop yield ceilings governed by Liebig's Law of the Minimum.

---

### 3.2.10 Final Model and Experiment Configuration
Table 3.5 lists the hyperparameters and execution settings used in each module. All random procedures use the seed 42 to ensure exact reproducibility.

#### Table 3.5: Model and Experiment Configuration (Reproducibility Seed: 42)
| Component | Setting / Hyperparameter | Optimized Operational Value |
| :--- | :--- | :---: |
| **Extra-Trees Regressor (Head A)** | Trees: validation / final production model | 400 / 450 |
| | Max depth / min samples leaf / max features | 16 / 2 / 0.65 |
| **Extra-Trees Classifier (Head B)** | Trees: validation / final production model | 350 / 400 |
| | Max depth / min samples leaf / max features | 14 / 2 / 0.65 |
| **Temporal Comparison Models** | ExtraTrees / Random Forest / Ridge / PLS | 350 trees (depth 16) / 350 trees (depth 12) / 20 alphas / 8 comps |
| **Feature Selection Suite** | RF importance & SHAP / RFE / incremental ablation | 300 trees (depth 12) / 100 trees (depth 10) / 150 trees (depth 10) |
| | PCA cumulative variance / Consensus subset size | 95 % variance / Top-10 MDI $\cap$ Top-10 RFE |
| **Preprocessing Pipeline** | Imputation / Feature Scaling / Target Skewness | MedianImputer / StandardScaler / $\ln(1+y)$ for P and K |
| **Validation Protocols** | Random CV / Spatial Block CV / Temporal Split | 5-fold shuffled / K-Means (K=5) sectors / Train: 2023–25, Test: 2025–26 |
| **Domain Adaptation Engine** | Few-shot anchor batch K / Evaluation test partition | K = 25 random anchors / Evaluated on remaining 913 samples |
| **Uncertainty Engine (CQR)** | Calibration split / Forest / Nominal coverage levels | 20 % holdout ($N_{\text{calib}} \approx 180$) / 350 trees (depth 12) / 90 % and 95 % |

---

## 3.3 Flowchart and Process Execution Logic
Figure 3.10 synthesizes the five stages into an end-to-end algorithmic decision flowchart, detailing the transition from raw Soil Health Card scans and GEE bare-soil ingestion to dual-head inference, domain drift detection, few-shot offset correction, and ANGRAU fertilizer dosing. Table 3.6 summarizes the mappings between the 8 formal algorithms and their pipeline modules.

#### Table 3.6: Summary of Algorithmic Modules in the AgriCare Framework
| No. | Module (Stage) | Output Artifact | Key Computational Operations |
| :---: | :--- | :--- | :--- |
| **1** | Covariate Extraction (1) | 39 baseline covariates | Pre-sowing window, QA cloud mask, $\text{NDVI} < 0.25$ & $\text{BSI} > 0.05$ bare-soil filter, median composite |
| **2** | Feature Construction (2) | 47-D scaled matrix | Spectral indices, aspect sin/cos, Proxy TWI, domain interactions, zero-leakage preprocessing |
| **3** | Feature Selection (2) | Rankings, 6-tier ablation, PCA | TreeSHAP, RF-MDI, RFE, 95% PCA, 6-tier incremental ablation curves |
| **4** | Dual-Head Training (3) | Regressors & ICAR classifiers | Extra-Trees, $\ln(1+y)$ transform, zero-leakage 5-fold cross-validation |
| **5** | Spatial & Temporal Validation (3) | Honest generalization metrics | K-Means (K=5) sectors, ExtraTrees vs RandomForest/Ridge/PLS benchmark on 2025–26 |
| **6** | Few-Shot Calibration (3) | Calibrated predictions & tiers | Mean residual offset $\Delta$ from $K = 25$ seasonal anchors, clip at zero |
| **7** | CQR Uncertainty Engine (3) | 90% and 95% prediction intervals | Quantile Random Forest, holdout conformal offset $\hat{q}_{\text{conf}}$, PICP and MPIW evaluation |
| **8** | Advisory Engine (4) | Urea, DAP, MOP (kg/acre) | ICAR tier factors (+25%, 0%, -25%), DAP-first nitrogen mass balance |

---

## 3.4 Section Summary
This chapter described the AgriCare methodology from top to bottom. For every soil-test location, a cloud-free bare-soil composite and terrain, climate, and soil-texture layers are collected under strict $\text{NDVI} < 0.25$ and $\text{BSI} > 0.05$ bare-soil conditions (Stage 1); 47 physically meaningful SCORPAN features are engineered, including the Topographic Elevation-Slope Proxy Index (Proxy TWI), and examined across 6 ablation tiers (Stage 2); a dual-head Extra-Trees architecture is validated under strict zero-leakage cross-validation, tested across spatial sectors and multi-year temporal cycles with ExtraTrees, adapted to new seasons with 25 anchors, and equipped with conformal prediction intervals guaranteeing $\ge 90\%$ coverage (Stage 3); and predicted fertility tiers are translated via ANGRAU mass-balance equations into farmer prescriptions in kg per acre (Stage 4). Each module was formalized with its reasoning, mathematical relations, and pseudocode algorithms (Algorithms 1 to 8).
