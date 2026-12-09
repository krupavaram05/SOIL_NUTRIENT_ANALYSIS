# CHAPTER 3: PROPOSED METHODOLOGY

This chapter specifies the proposed framework methodology for estimating available nitrogen (N), phosphorus (P), potassium (K) and soil organic carbon (OC) from satellite and environmental covariates, and for converting the estimates into crop-specific fertilizer advisories. Section 3.1 presents the problem formulation, the SCORPAN basis, data provenance and system architecture. Section 3.2 describes each computational stage with its equations, algorithm and validation protocol, and Section 3.3 integrates the stages into a single execution flowchart. Section 3.4 summarizes the chapter.

---

## 3.1 Overview of the Proposed Methodology

### 3.1.1 Problem Formulation and Approach
Laboratory determination of available N, P and K (kg/ha) and OC (%) is costly and cannot be repeated for every parcel in every season. The proposed system addresses this limitation within the digital soil mapping paradigm (McBratney et al., 2003): the relationship between laboratory values at sampled locations and covariates retrievable at any location is learned by a dual-head Extra-Trees model, applied at unsampled locations, and the resulting fertility classes are converted into crop-specific fertilizer doses. Operationally, the model is validated for **within-network interpolation** across the district sampling distribution rather than geographic extrapolation into unvisited regions, and outputs parcel/point-level predictions and tabular advisory files in CSV format; continuous wall-to-wall raster surfaces (e.g., GeoTIFF) are not generated.

---

### 3.1.2 Conceptual Basis: The SCORPAN Framework
Covariate selection follows the factorial model of soil formation of Jenny (1941), $S = f(cl, o, r, p, t)$, generalized for quantitative prediction by McBratney et al. (2003):
$$S = f(s, c, o, r, p, a, n)$$
where:
* $s$ represents other soil properties (ISRIC SoilGrids 0–5 cm clay, silt, and sand fractions in $\text{g/kg}$);
* $c$ represents climate (ERA5-Land soil moisture, soil and surface temperature, rainfall, evaporative demand, aridity, and vapour pressure deficit);
* $o$ represents organisms (Sentinel-2 bare-soil reflectance and spectral vegetation/soil indices);
* $r$ represents relief / terrain (SRTM elevation, slope, aspect, hillshade, curvature, and the Topographic Elevation-Slope Proxy Index);
* $p$ and $a$ represent parent material and soil age, captured indirectly via $n$;
* $n$ represents spatial position (latitude, longitude, and fold-centered quadratic spatial trend polynomials).

---

### 3.1.3 Study Area and Data Provenance
The study area is SPSR Nellore District, Andhra Pradesh, a coastal district with a semi-arid climate in which an irrigated delta (predominantly paddy) adjoins rainfed uplands (cotton, groundnut and maize).

**Reference Data & Provenance:** Laboratory values are printed on government Soil Health Cards (SHC; ICAR, 2015) representing the 0–15 cm surface horizon: Available N via alkaline $\text{KMnO}_4$ (Subbiah and Asija, 1956), Available P via Olsen’s method (Olsen et al., 1954), Available K via neutral normal ammonium acetate extraction (Hanway and Heidel, 1952), and OC via Walkley–Black wet oxidation (Walkley and Black, 1934).
1. **Primary Production Baseline ($N = 909$):** Derived from 973 OCR-digitized SHC records (`01_OCR_Raw_Data/Soil_Test_Results.xlsx`), filtered to 972 valid geocoded points, and reduced to **`N = 909`** complete non-null observations after Google Earth Engine raster sampling excluded 63 eastern coastal-fringe records ($79.96^\circ\text{ E} - 80.17^\circ\text{ E}$) lacking complete ISRIC SoilGrids/raster boundary coverage (`SPSR_Nellore_Final_Comprehensive_SCORPAN_Dataset.csv`). These constitute legacy/convenience agricultural sampling rather than a probability-based design (assessed via model-based validation; Wadoux et al., 2020).
2. **Independent Multi-Year Government WMS Longitudinal Cohorts:** Separate annual cohorts harvested independently from the Andhra Pradesh SHC Web Map Service cover cycles **2023–24** ($N = 948$), **2024–25** ($N = 952$), and **2025–26** ($N = 938$). They share only 0, 7, and 161 exact coordinate–nutrient pairs with the $N = 909$ baseline, respectively, and support temporal out-of-time, few-shot adaptation, and zero-leakage CQR evaluations across their 39 mutual covariates.

**Explanatory Data Sources (Google Earth Engine):**
1. **Sentinel-2 Level-2A surface reflectance (ESA):** 12 bands resampled onto a common 10 m grid.
2. **SRTM Digital Elevation Model (NASA, 30 m):** Elevation and terrain derivatives.
3. **ERA5-Land reanalysis (ECMWF, $\approx 9\text{ km}$):** Topsoil moisture and temperature (0–7 cm), skin temperature, precipitation, PET proxy, aridity, and VPD.
4. **ISRIC SoilGrids (250 m):** Topsoil clay, silt, and sand fractions (0–5 cm, g/kg).

---

### 3.1.4 System Architecture
The proposed pipeline comprises four sequential computational stages (Figure 3.1) operating on the digitized ground-truth table:
* **Stage 1 (Covariate Extraction):** Sentinel-2 compositing and terrain, climate, and texture sampling (39 baseline covariates).
* **Stage 2 (Feature Engineering & Selection):** Derived physical interactions and fold-centered spatial trend terms expanding the matrix to **45 SCORPAN features**, fold-isolated imputation and standardization, $\ln(1+y)$ target transforms, VIF collinearity screening, and 6-tier incremental ablation.
* **Stage 3 (Dual-Head Modelling, Validation & Domain Adaptation):** Unified Dual-Head Extra-Trees (`400` trees Regressor / `350` trees Classifier), fold-isolated random CV, spatial-block CV with Moran's $I$ and paired $t$-tests, temporal validation, $K = 25$ seasonal calibration, and zero-leakage historical OOF CQR intervals.
* **Stage 4 (ANGRAU Precision Fertilizer Advisory):** Translating fertility tiers into crop-specific Urea, DAP, and MOP recommendations (kg/acre CSV output).

---

### 3.1.5 Ground-Truth Digitization and Repository-to-Stage Mapping
A total of 973 bilingual (Telugu and English) SHC scans were processed in `01_OCR_Raw_Data` via OpenCV adaptive thresholding, EasyOCR cell-wise parsing, pattern matching, and physical range-validity checks (yielding 972 valid geocoded points and $N = 909$ complete GEE records). Transcription accuracy was verified strictly through physical range-validity filtering rather than a manual Character Error Rate (CER) or Word Error Rate (WER) character-level benchmark against raw scanned cards, so OCR noise remaining inside physically admissible bounds cannot be ruled out.

**Repository Mapping:** `01_OCR_Raw_Data` (digitized $N=909$ targets) $\to$ `02_Satellite_Covariates` (Stage 1: 39 baseline covariates) $\to$ `03_Feature_Engineering` (Stage 2: 45 SCORPAN features, VIF & ablation) $\to$ `04_Model_Validation` & `05_Production_Models` (Stage 3: validation, CQR & unified Extra-Trees training) $\to$ `05_Production_Models` (Stage 4: parcel-level CSV advisory).

---

## 3.2 Modular Description of the Technical Pipeline

### 3.2.1 Stage 1: Satellite and Environmental Covariate Extraction

#### Spectral Resolution, Topsoil Proxies, and Scale Caveats
All 12 Sentinel-2 bands (Table 3.1) are processed on a 10 m grid via bilinear interpolation for the 20 m and 60 m bands; resampling geometrically aligns pixels without creating sub-pixel spatial detail in coarser bands. ISRIC SoilGrids (0–5 cm, 250 m) and ERA5-Land topsoil layers (0–7 cm, $\approx 9\text{ km}$) serve as surface topsoil proxies for the 0–15 cm SHC laboratory sampling horizon. Users must note the multi-scale mismatch across predictors (10 m Sentinel-2 vs. 30 m SRTM vs. 250 m SoilGrids vs. $\approx 9\text{ km}$ ERA5-Land), wherein coarse soil and climate fields vary smoothly at regional scale relative to 10 m field spectra.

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
| **B12 SWIR 2** | 2190 | 180 | 10 m (from 20 m) | C–H absorption in organic carbon; carbonates |

#### Bare-Soil Masking and Multi-Cycle Acquisition Windows
In the operational bare-soil protocol (`extract_2026_2027_features.py`), pre-sowing imagery is filtered to **1 April–30 June** ($< 25\%$ cloud cover) with dual bare-soil conditions ($\text{NDVI} < 0.25$ and $\text{BSI} > 0.05$):
$$\rho_b(t) = \frac{\text{DN}_b(t)}{10000} \tag{3.1}$$
$$M(t) = \begin{cases} 1 & \text{if } \text{bit10}(\text{QA})=0 \land \text{bit11}(\text{QA})=0 \land \text{NDVI}(t) < 0.25 \land \text{BSI}(t) > 0.05 \\ 0 & \text{otherwise} \end{cases}$$
$$\rho_b = \text{median}_{t} \{ \rho_b(t) : M(t) = 1 \}, \quad b \in \{\text{B1}, \dots, \text{B12}\} \tag{3.2}$$

In the repository extractions, the $N = 909$ baseline pairs Sentinel-2 imagery over `2025-01-01` to `2026-06-01` ($< 20\%$ cloud cover) with ERA5-Land climate means over `2025-01-01` to `2026-12-30`, whereas the multi-year WMS cohorts use cycle-paired windows in `extract_3years_sentinel2_and_covariates.py` ($< 20\%$ cloud cover, `QA60` mask, 10 m median): `2023-01-01` to `2024-03-31` for **2023–24** (encompassing **April–June 2023**), `2024-01-01` to `2025-03-31` for **2024–25** (encompassing **April–June 2024**), and `2025-01-01` to `2026-12-30` for **2025–26** (encompassing **April–June 2025 and 2026**).

```
========================================================================================
Algorithm 1: Bare-Soil Composite and Covariate Extraction
========================================================================================
Input: Sample points P = {(lat, lon)}, window [1 Apr, 30 Jun], cloud limit 25%,
       thresholds τ_NDVI = 0.25 and τ_BSI = 0.05 (or cycle window)
Output: Base covariate table X_base (|P| × 39)
 1: C ← Sentinel2_L2A.FilterDate(window).Filter(cloud_cover < 25%)
 2: for each image s in C do
 3:     s ← MaskCloudAndCirrus(s, QA);   s ← s / 10000
 4:     compute NDVI(s) and BSI(s) via Eqs. (3.3) and (3.4)
 5:     s' ← pixels of s with NDVI < τ_NDVI and BSI > τ_BSI   ▹ Dual bare-soil mask, Eq. (3.1)
 6: end for
 7: ρ ← PerBandMedian({s'})                                   ▹ 12-band 10m bare-soil composite, Eq. (3.2)
 8: T ← TerrainDerivatives(SRTM)                              ▹ Elevation, slope, hillshade, aspect, Proxy TWI, curvature
 9: Q ← ClimateLayers(ERA5-Land)                              ▹ Moisture, temp, LST, rainfall, PET, aridity, VPD (0-7 cm)
10: S ← SoilGrids(clay, sand, silt)                           ▹ Topsoil mineral fractions (0-5 cm, g/kg)
11: for each p = (lat, lon) in P do
12:     row ← Sample(ρ, p) ∪ Sample(T, p) ∪ Sample(Q, p) ∪ Sample(S, p) ∪ {lat, lon}
13:     append spectral indices of Section 3.2.2 to row
14: end for
15: return X_base
========================================================================================
```

---

### 3.2.2 Stage 2: SCORPAN Feature Engineering
The production feature space comprises **45 derived SCORPAN features**: 39 baseline covariates (12 bands, 8 spectral indices, 7 terrain variables including Proxy TWI, 7 climate variables, 5 texture & coordinates) plus 6 engineered terms (3 physical interactions and 3 fold-centered spatial polynomials).

#### Spectral Indices (8 features)
$$\text{NDVI} = \frac{\text{B8} - \text{B4}}{\text{B8} + \text{B4}} \tag{3.3}$$
$$\text{BSI} = \frac{(\text{B11} + \text{B4}) - (\text{B8} + \text{B2})}{(\text{B11} + \text{B4}) + (\text{B8} + \text{B2}) + \varepsilon} \tag{3.4}$$
$$\text{NDRE} = \frac{\text{B8} - \text{B5}}{\text{B8} + \text{B5}} \tag{3.5}$$
$$\text{EVI} = 2.5 \times \frac{\text{B8} - \text{B4}}{\text{B8} + 6.0\,\text{B4} - 7.5\,\text{B2} + 1.0} \tag{3.6}$$
$$\text{SAVI} = 1.5 \times \frac{\text{B8} - \text{B4}}{\text{B8} + \text{B4} + 0.5} \tag{3.7}$$
$$\text{Clay\_Ratio} = \frac{\text{B11}}{\text{B12} + \varepsilon}; \quad \text{OC\_Index} = \frac{\text{B5} - \text{B6}}{\text{B4} + \text{B8} + \varepsilon} \tag{3.8}$$
$$\text{Cumulative\_NDVI} = \sum_{i} \text{NDVI}_i \tag{3.9}$$
Here $\varepsilon = 10^{-6}$, and $\text{OC\_Index}$ contrasts the red-edge inflection between 705 nm (B5) and 740 nm (B6) normalized by red ferric/organic absorption (B4) and NIR albedo (B8), complementing broadband SWIR C–H features for exposed topsoil organic matter.

#### Geomorphometry and Topographic Elevation-Slope Proxy Index (Proxy TWI)
$$\text{Aspect\_Sin} = \sin \theta; \quad \text{Aspect\_Cos} = \cos \theta; \quad \text{Curvature} = -\nabla^2 E \tag{3.10}$$
In the low-relief coastal delta of SPSR Nellore (typical slope $< 0.5^\circ$), classical D8 flow-accumulation routing on a 30 m SRTM DEM stalls across flat fields, micro-embankments, and paddy bunds. It is replaced by a **Topographic Elevation-Slope Proxy Index (`Proxy_TWI`)**:
$$\text{Proxy TWI} = \ln \left[ \frac{\tilde{E} + 1}{\tan \beta} \right], \quad \tilde{E} = \min\left(\max\left(\frac{\text{Elevation}}{1000}, 0\right), 1\right) \tag{3.11}$$
where $\tilde{E}$ acts as a relative drainage-head surrogate above coastal base level and slope $\beta$ (radians) is floored at $0.001\text{ rad}$ to ensure numerical stability on zero-gradient delta fields.

#### Climate and Environmental Reanalysis (7 features)
$$\text{VPD} = 0.6108 \cdot \exp\left[\frac{17.27 T}{T + 237.3}\right] - 0.6108 \cdot \exp\left[\frac{17.27 T_d}{T_d + 237.3}\right] \tag{3.12}$$
$$\text{PET} = 0.0023 \cdot R_s \cdot (T + 17.8) \cdot \sqrt{|T - T_d|}; \quad \text{Aridity} = \frac{P_{\text{mm}}}{30 \cdot \text{PET} + 0.001} \tag{3.13}$$

#### Engineered Physical Interactions & Fold-Centered Spatial Polynomials (6 features)
$$\text{Clay}\times\text{Moisture} = \text{Clay} \cdot \text{Soil\_Moisture}; \quad \text{Temp}\times\text{VPD} = \text{Soil\_Temp\_K} \cdot \text{VPD}; \quad \text{BSI/NDVI} = \frac{\text{BSI}}{|\text{NDVI}| + 0.05} \tag{3.14}$$
$$\text{Lat}^2 = (\phi - \bar{\phi}_f)^2; \quad \text{Lon}^2 = (\lambda - \bar{\lambda}_f)^2; \quad \text{Lat}\times\text{Lon} = (\phi - \bar{\phi}_f)(\lambda - \bar{\lambda}_f) \tag{3.15}$$
During CV, spatial-block CV, nested tuning, and historical OOF evaluation, $(\bar{\phi}_f, \bar{\lambda}_f)$ is computed **strictly on the training fold**; only the final $N=909$ production refit uses $(14.664191^\circ\text{ N}, 79.777472^\circ\text{ E})$.

**Table 3.2: Complete Catalog of the 45 SCORPAN Features**
| Category | Count | Variables | Physical Rationale |
| :--- | :--- | :--- | :--- |
| **1. Sentinel-2 Bands** | 12 | B1–B9, B8A, B11, B12 | Direct optical and shortwave-infrared reflectance |
| **2. Spectral Indices** | 8 | NDVI, NDRE, EVI, SAVI, Cumulative_NDVI, BSI, Clay_Ratio, OC_Index | Vegetation vigour, bare soil albedo, clay/carbon absorption |
| **3. Geomorphometry** | 7 | Elevation_m, Slope_deg, Hillshade, Proxy_TWI, Terrain_Curvature, Aspect_Sin, Aspect_Cos | Topographic accumulation, illumination, drainage |
| **4. Climate Reanalysis** | 7 | Soil_Moisture_0_7cm, Soil_Temp_0_7cm_K, LST_K, Precipitation_Mean_m, PET_mm, Aridity_Index, VPD_kpa | Soil moisture, weathering, evaporative demand |
| **5. Texture and Space** | 5 | Clay_Fraction_g_kg, Sand_Fraction_g_kg, Silt_Fraction_g_kg, Latitude, Longitude | Mineral matrix, cation exchange capacity, coordinates |
| **6. Physical Interactions** | 3 | Clay_x_Moisture, Temp_x_VPD, BSI_div_NDVI | Coupled hydrological and atmospheric evaporative demand |
| **7. Spatial Trend** | 3 | Spatial_Lat2, Spatial_Lon2, Spatial_Lat_Lon | Fold-centered quadratic spatial trend surfaces |

#### Fold-Isolated Preprocessing
Spatial centering, `SimpleImputer(strategy='median')`, and `StandardScaler()` are fitted strictly on training indices $\mathcal{T}_f$:
$$x' = \frac{x - \mu_{\text{train}}}{\sigma_{\text{train}}} \tag{3.16}$$
$$y_{\text{trans}} = \ln(1 + y); \quad \hat{y} = \max(0, \exp(\hat{y}_{\text{trans}}) - 1) \tag{3.17}$$

```
========================================================================================
Algorithm 2: Feature Construction and Fold-Isolated Preprocessing
========================================================================================
Input: X_base (n × 39), training indices 𝒯, evaluation indices ℰ
Output: Scaled feature matrices X_𝒯 and X_ℰ (n × 45), fitted origin/imputer/scaler
 1: for each row x in X_base do
 2:     compute Aspect_Sin and Aspect_Cos                                ▹ Eq. (3.10)
 3:     compute Clay×Moisture, Temp×VPD, BSI/NDVI                      ▹ Eq. (3.14)
 4: end for
 5: (φ̄_T, λ̄_T) ← mean(Latitude, Longitude) on X[𝒯] only                ▹ fold-isolated origin
 6: compute Lat², Lon², Lat×Lon relative to (φ̄_T, λ̄_T)                 ▹ Eq. (3.15)
 7: assert column count = 45   (12 + 8 + 7 + 7 + 5 + 3 + 3)
 8: Imputer ← MedianImputer.fit(X[𝒯]);   X ← Imputer.transform(X)
 9: Scaler ← ZScoreScaler.fit(X[𝒯]);   X ← Scaler.transform(X)         ▹ Eq. (3.16)
10: for nutrient j ∈ {P, K} do  y_j ← ln(1 + y_j)                        ▹ Eq. (3.17)
11: return X[𝒯], X[ℰ], (φ̄_T, λ̄_T), Imputer, Scaler
========================================================================================
```

---

### 3.2.3 Stage 2 (continued): Feature Selection, Ablation & Multicollinearity
All feature-screening benchmarks operate under **fold-isolated preprocessing 5-fold CV** using the unified **`ExtraTreesRegressor (400 trees, max_depth=16, min_samples_leaf=2, max_features=0.65)`** (`random_state=42`):

**Table 3.3: Six-Tier Incremental Ablation (Fold-Isolated Preprocessing 5-Fold CV, Unified ExtraTreesRegressor; $R^2$)**
| Ablation Stage | Dim | Nitrogen ($N$) | Phosphorus ($P$) | Potassium ($K$) | Organic Carbon ($OC$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| 1. Sentinel-2 bands | 12 | 0.2005 | 0.0005 | 0.0392 | 0.0477 |
| 2. + Spectral indices | 20 | 0.2842 | 0.0184 | 0.0482 | 0.1126 |
| 3. + Topography (Proxy TWI) | 27 | 0.3928 | 0.0605 | 0.2109 | 0.1479 |
| 4. + Climate reanalysis | 34 | 0.5125 | 0.2245 | 0.6123 | 0.2768 |
| 5. + Texture & coordinates | 39 | 0.5808 | 0.2714 | 0.6715 | **0.2978** |
| **6. + Engineered terms (Full SCORPAN)** | **45** | **0.5978** | **0.2958** | **0.6863** | 0.2936 |

**Multicollinearity Screening & In-Fold Pruning (Bandak et al., 2026):** Across the 45-feature matrix, 36/45 features exceed $\text{VIF} > 5$ (33/45 exceed $\text{VIF} > 10$) and 47 pairs exceed $|r| > 0.85$. An in-fold collinearity-pruning benchmark retaining an average of `20.0` orthogonal features ($|r| \le 0.85$, $\text{VIF} \le 5$) changes unified ExtraTrees $R^2$ marginally ($N +0.0152$, $P -0.0108$, $K +0.0010$, $OC +0.0104$) while degrading linear Ridge and PLSR baselines on N and K (Table 3.4); thus all 45 SCORPAN features are retained for production.

**Table 3.4: In-Fold Collinearity-Pruning Benchmark (Before = 45 Features, After $\approx$ 20.0 Features)**
| Target | Model | Before $R^2$ | Before RMSE | After $R^2$ | After RMSE | $\Delta R^2$ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| N | ExtraTrees | 0.5978 | 49.711 | **0.6129** | 48.765 | +0.0152 |
| N | Ridge | 0.2834 | 66.351 | 0.2558 | 67.615 | −0.0275 |
| N | PLSR | 0.2756 | 66.710 | 0.2538 | 67.707 | −0.0218 |
| P | ExtraTrees | **0.2958** | 27.047 | 0.2850 | 27.254 | −0.0108 |
| P | Ridge | −0.0379 | 32.837 | −0.0428 | 32.914 | −0.0048 |
| P | PLSR | −0.0082 | 32.364 | −0.0049 | 32.310 | +0.0034 |
| K | ExtraTrees | 0.6863 | 95.121 | **0.6873** | 94.975 | +0.0010 |
| K | Ridge | 0.1739 | 154.371 | 0.1149 | 159.784 | −0.0590 |
| K | PLSR | 0.2319 | 148.855 | 0.1364 | 157.838 | −0.0955 |
| OC | ExtraTrees | 0.2936 | 0.192 | **0.3040** | 0.190 | +0.0104 |
| OC | Ridge | 0.0434 | 0.223 | 0.0340 | 0.224 | −0.0094 |
| OC | PLSR | 0.0341 | 0.224 | 0.0476 | 0.223 | +0.0135 |

```
========================================================================================
Algorithm 3: In-Fold Feature Selection and Incremental Ablation
========================================================================================
Input: Unscaled raw matrix X_raw (n × 45), targets y_j, F = 5 folds, K_top = 10
Output: Per-fold rankings, ablation table, pruning benchmark, paradigm comparison
 1: partition indices at random into F = 5 folds (seed 42)
 2: for f = 1 to 5 do, with training indices 𝒯_f and validation indices 𝒱_f
 3:     run fold-isolated spatial centering, Imputer_f, Scaler_f on X_raw[𝒯_f]
 4:     for each target j ∈ {N, P, K, OC} do
 5:         y' ← ln(1 + y_j[𝒯_f]) if j ∈ {P, K} else y_j[𝒯_f]
 6:         ET ← ExtraTreesRegressor(400 trees, depth 16, min leaf 2, max features 0.65).fit(X_tr, y')
 7:         imp ← ET.ImpurityImportance;   attr ← OOF_Permutation_or_TreeSHAP(ET, X_val)
 8:         rank ← RFE(ExtraTreesRegressor(400 trees, depth 16), step=3).fit(X_tr, y')
 9:         S_f ← Top(imp, K_top) ∩ Top(rank, K_top)       ▹ Consensus subset
10:         PCA_f ← PCA(0.95).fit(X_tr);   P_f ← Prune(X_tr; |r| ≤ 0.85, VIF ≤ 5)
11:         evaluate 6 incremental tiers, X_all, X_pca (~15.8), X_all[S_f], X_all[P_f] on 𝒱_f
12:     end for
13: end for
14: return aggregated rankings, Table 3.3, Table 3.4, and paradigm comparison
========================================================================================
```

---

### 3.2.4 Stage 3: Dual-Head Extra-Trees Architecture
Two unified Extra-Trees ensembles (Geurts et al., 2006) share the fold-isolated 45-feature pipeline:
* **Head A (`ExtraTreesRegressor`, $B=400$, depth 16, min\_samples\_leaf 2, max\_features 0.65):** Forecasts continuous quantities (N, P, K in kg/ha; OC in %), with $\ln(1+y)$ transform on P and K.
* **Head B (`ExtraTreesClassifier`, $M=350$, depth 14, min\_samples\_leaf 2, max\_features 0.65, `class_weight='balanced'`):** Predicts statutory ICAR fertility tiers directly during **stationary within-network inference** (Table 3.5), avoiding threshold-boundary misclassifications near tier cutoffs; under **non-stationary cross-season domain shift** calibrated via $K=25$ anchors (Section 3.2.6), tiers are assigned via $\text{ICAR}(\hat{y}_{\text{cal}})$.

$$\text{tier}(v) = \begin{cases} 0 \text{ (Low)} & \text{if } v < L \\ 1 \text{ (Medium)} & \text{if } L \le v \le H \\ 2 \text{ (High)} & \text{if } v > H \end{cases} \tag{3.18}$$

**Table 3.5: Statutory ICAR Soil Fertility Classification Scales (ICAR, 2015)**
| Property | Low (0) | Medium (1) | High (2) | Source |
| :--- | :--- | :--- | :--- | :--- |
| **Available Nitrogen (N)** | $< 280\text{ kg/ha}$ | $280 - 560\text{ kg/ha}$ | $> 560\text{ kg/ha}$ | ICAR |
| **Available Phosphorus (P)** | $< 10\text{ kg/ha}$ | $10 - 25\text{ kg/ha}$ | $> 25\text{ kg/ha}$ | ICAR |
| **Available Potassium (K)** | $< 140\text{ kg/ha}$ | $140 - 280\text{ kg/ha}$ | $> 280\text{ kg/ha}$ | ICAR |
| **Soil Organic Carbon (OC)** | $< 0.50\%$ | $0.50 - 0.75\%$ | $> 0.75\%$ | ICAR |

$$\hat{y}(x) = \frac{1}{B} \sum_{b=1}^{B} T_b(x); \quad P(c \mid x) = \frac{1}{M} \sum_{m=1}^{M} P_m(c \mid x); \quad \text{Confidence (\%)} = \max_c P(c \mid x) \times 100 \tag{3.19–3.21}$$

**Unified Hyperparameters & `GridSearchCV` Protocol (Table 3.6):** Verified via nested `GridSearchCV` running inside outer training folds with **`3-Fold Random Shuffled CV (random_state=42)`** (random CV, *not* spatial-block CV), scoring `r2` for Head A over `n_estimators: [300, 400]`, `max_depth: [12, 16]`, `max_features: [0.65, 'sqrt']` and classification `accuracy` for Head B over `n_estimators: [250, 350]`, `max_depth: [12, 14]`, `class_weight: ['balanced']`.

**Table 3.7: Production 5-Fold Cross-Validation Metrics ($N = 909$, 45 Features, Fold-Isolated Preprocessing)**
| Metric | N (kg/ha) | P (kg/ha) | K (kg/ha) | OC (%) |
| :--- | :---: | :---: | :---: | :---: |
| **$R^2$** | **0.5978** | **0.2958** | **0.6863** | **0.2936** |
| **Adjusted $R^2$ ($p=45$)** | 0.5768 | 0.2591 | 0.6699 | 0.2568 |
| **Pearson $r$** | 0.7742 | 0.5680 | 0.8382 | 0.5456 |
| **Normalized Accuracy (%)** | 88.27 | 95.02 | 85.00 | 93.56 |
| **ICAR Accuracy (%)** | **96.59** | **70.41** | **78.66** | **86.69** |
| **Safe-Tier Agreement (%)** | **100.00** | **93.18** | **96.59** | **96.81** |
| **Tolerance $\le \pm 15\%$ (%)** | 80.97 | 98.35 | 79.54 | 96.26 |
| **RPIQ / RPD** | 2.515 / 1.578 | 0.710 / 1.192 | 2.584 / 1.787 | 1.199 / 1.190 |
| **Lin's CCC** | 0.7385 | 0.4568 | 0.8114 | 0.4846 |
| **RMSE / MAE / MBE** | 49.711 / 35.590 / +0.198 | 27.047 / 10.832 / −5.059 | 95.121 / 56.454 / −20.911 | 0.192 / 0.110 / +0.002 |

```
========================================================================================
Algorithm 4: Dual-Head Training with Fold-Isolated Preprocessing 5-Fold Validation
========================================================================================
Input: Unscaled X_raw (n × 45), targets y_j, ICAR labels c_j = tier(y_j), F = 5
Output: Out-of-fold predictions, unified production models, imputer & scaler
 1: partition indices at random into F = 5 folds 𝒱₁ … 𝒱₅ (seed 42)
 2: for f = 1 to 5 do, with 𝒯_f = all indices except 𝒱_f
 3:     fit spatial origin (φ̄_f, λ̄_f), MedianImputer_f, StandardScaler_f strictly on 𝒯_f
 4:     for each target j ∈ {N, P, K, OC} do
 5:         y' ← ln(1 + y_j[𝒯_f]) if j ∈ {P, K} else y_j[𝒯_f]
 6:         REG ← ExtraTreesRegressor(400, depth 16, min leaf 2, max feat 0.65).fit(X_tr, y')
 7:         ŷ[𝒱_f, j] ← REG.predict(X_val);   if j ∈ {P, K} then ŷ ← max(0, exp(ŷ) − 1)
 8:         CLF ← ExtraTreesClassifier(350, depth 14, min leaf 2, max feat 0.65, balanced).fit(X_tr, c_j[𝒯_f])
 9:     end for
10: end for
11: compute R², Adjusted R², r, RMSE, MAE, MBE, RPD, RPIQ, CCC, ICAR Acc, Safe-Tier
12: refit spatial origin (14.664191° N, 79.777472° E), imputer, scaler, REG(400), CLF(350) on all 909 points
13: return models and validation metrics
========================================================================================
```

---

### 3.2.5 Stage 3 (continued): Multi-Level Validation & Diagnostics
Validation proceeds across three levels: random 5-fold CV (within-network interpolation), spatial-block CV (`GroupKFold` across 5 K-Means spatial blocks; min adjacent boundary separation `3.231 km`, centroid separation `24.69–112.94 km`), and temporal out-of-time validation (`2023–25 -> 2025–26`), evaluated using Eqs. (3.22)–(3.26) (Roberts et al., 2017; Bandak et al., 2026).

**Table 3.8: Random vs. Spatial-Block CV & Coordinate Ablation (45 vs. 40 Physical-Only Features)**
| Metric | N | P | K | OC |
| :--- | :---: | :---: | :---: | :---: |
| Random CV $R^2$ (45 / 40 features) | 0.5978 / 0.5614 | 0.2958 / 0.2364 | 0.6863 / 0.6515 | 0.2936 / 0.2777 |
| Coordinate Gain $\Delta R^2$ (random) | +0.0364 | +0.0594 | +0.0348 | +0.0159 |
| Spatial CV $R^2$ (45 / 40 features) | −0.2046 / −0.0406 | −0.1151 / −0.1141 | −0.5739 / −0.4217 | −0.0376 / −0.0665 |
| Spatial RMSE (45 / 40 features) | 86.026 / 79.956 | 34.036 / 34.021 | 213.079 / 202.513 | 0.233 / 0.236 |
| Spatial ICAR Acc, % (45 / 40) | 80.53 / 80.75 | 35.20 / 34.87 | 28.93 / 29.81 | 85.26 / 84.93 |
| Spatial Safe-Tier, % (45) | 100.00 | 91.86 | 56.66 | 95.05 |

**Residual Moran's $I$ ($k=8$ inverse-distance weights):** Random CV exhibits modest residual spatial autocorrelation ($I = 0.0644 - 0.1456$), whereas spatial-block CV shows strong residual clustering ($I = 0.4427 - 0.8529, p < 10^{-16}$) even after removing coordinate variables ($I = 0.4313 - 0.8327$).

**Spatial Paired $t$-Tests ($df = 4$):** Across the 5 spatial folds, Extra-Trees achieves the lowest mean spatial RMSE for N (`85.308 vs. 94.960 RF, 94.609 Ridge, 105.975 PLSR`), K (`207.564 vs. 229.348 RF, 264.358 Ridge, 347.846 PLSR`), and OC (`0.223 vs. 0.243 RF, 0.227 Ridge, 0.339 PLSR`), while Ridge is marginally lower for P (`32.129 vs. 32.584 ET`). No pairwise test reaches statistical significance at $\alpha = 0.05$ ($p > 0.05$ for all 12 comparisons; smallest $p = 0.06164$ for N vs. PLSR and $p = 0.06572$ for P vs. PLSR); performance comparisons across spatial blocks are therefore directional rather than statistically significant.

**Train-Only Tukey Extreme Fence:** To prevent test-set quantile leakage, $F_{\text{train}} = Q_3(D_{\text{train}}) + 3 \cdot \text{IQR}(D_{\text{train}}) = 176.0 + 3(76.0) = \mathbf{404.0\text{ kg/ha}}$ (Eq. 3.26) is computed strictly from `2023–25` Nitrogen values ($N=1,900$) and applied unchanged to `2025–26` ($N=938$), winsorizing seven extreme Nitrogen observations including one anomalous nitrogen record (`1796.0 kg/ha`) in the `2025–26` test cycle.

---

### 3.2.6 Stage 3 (continued): Few-Shot Seasonal Calibration ($K = 25$)
Using $K = 25$ random anchor samples from the new season (`seed=42`), the mean residual offset $\Delta = \frac{1}{K}\sum_{i=1}^K(y_{i,\text{true}} - \hat{y}_{i,\text{base}})$ (Eq. 3.27) shifts all remaining test predictions ($\hat{y}_{\text{cal}} = \max(0, \hat{y}_{\text{base}} + \Delta)$, Eq. 3.28) across $N = 913$ points.

**Table 3.11: Out-of-Time (2025–26) and Few-Shot Calibration ($K = 25$) Metrics, Unified ExtraTrees**
| Target | $\Delta$ Offset | Raw $R^2$ | Calibrated $R^2$ | Raw RMSE | Calibrated RMSE | RMSE Reduction (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **N (kg/ha)** | +3.645 | −0.0626 | **−0.0559** | 86.26 | **85.99** | **0.3%** |
| **P (kg/ha)** | −5.410 | −0.0777 | **−0.0656** | 28.73 | **28.57** | **0.6%** |
| **K (kg/ha)** | +112.702 | −0.2956 | **−0.1001** | 202.96 | **187.01** | **7.9%** |
| **OC (%)** | −0.188 | −0.8607 | **−0.1994** | 0.32 | **0.25** | **19.7%** |

---

### 3.2.7 Stage 3 (continued): Zero-Leakage Historical OOF Post-$\Delta$ Conformalized Quantile Regression (CQR)
Instead of splitting 20% of the target test year, empirical 5th/95th and 2.5th/97.5th quantiles are extracted directly across the **400 fitted trees of the unified `ExtraTreesRegressor`**, and non-conformity scores $E_i = \max(q_{\text{lo}}(x_i) - y_i, \, y_i - q_{\text{hi}}(x_i))$ (Eq. 3.29) are computed exclusively on **historical cross-cycle out-of-fold post-$\Delta$ residuals** (`2023–24 <-> 2024–25`, pooled $N_{\text{hist}} = 1,850$). The conformal quantile is clamped at zero ($\hat{q} = \max(0, \text{Quantile}_{\lceil(1-\alpha)(n+1)\rceil/n}(\{E_i\}))$, Eq. 3.30) and applied across all $N_{\text{test}} = 913$ remaining 2025–26 evaluation points. Whenever Potassium CQR interval width exceeds `600 kg/ha`, an automated `"Laboratory soil test recommended"` flag is emitted.

**Table 3.12: Zero-Leakage Historical OOF Post-$\Delta$ CQR Coverage ($N_{\text{hist}} = 1,850$, $N_{\text{test}} = 913$)**
| Target | $\Delta$ Shift | Level | Post-$\Delta$ Raw ET PICP | Historical $\hat{q}$ | CQR PICP | CQR MPIW | Unit |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **N** | +3.645 | 90 % | 63.86 % | +20.1845 | **76.23 %** | 206.64 | kg/ha |
| **N** | | 95 % | 73.27 % | +27.8861 | **84.99 %** | 251.37 | kg/ha |
| **P** | −5.410 | 90 % | 98.69 % | +47.9082 | **99.67 %** | 188.84 | kg/ha |
| **P** | | 95 % | 99.56 % | +58.6979 | **99.67 %** | 210.85 | kg/ha |
| **K** | +112.702 | 90 % | 44.91 % | +53.1916 | **63.31 %** | 476.50 | kg/ha |
| **K** | | 95 % | 51.48 % | +62.4194 | **73.82 %** | 557.36 | kg/ha |
| **OC** | −0.188 | 90 % | 94.96 % | +0.0875 | **96.93 %** | 0.98 | % |
| **OC** | | 95 % | 96.93 % | +0.1013 | **98.25 %** | 1.13 | % |

Under strict zero-leakage historical calibration, `P` (`99.67%`) and `OC` (`96.93%` / `98.25%`) achieve full nominal coverage, whereas `N` (`76.23%` / `84.99%`) and `K` (`63.31%` / `73.82%`) under-cover because 2025–26 out-of-time residual dispersion exceeds historical 2023–25 variance.

---

### 3.2.8 Stage 4: ANGRAU Precision Fertilizer Advisory
Grounded in ANGRAU STCR recommendations (ANGRAU, 2024) and ICAR tier multipliers ($f = 1.25$ Low, $1.00$ Medium, $0.75$ High; ICAR, 2015), **Paddy** applies a coupled DAP-first mass balance from `50 N : 25 P₂O₅ : 16 K₂O kg/acre`:
$$\text{DAP} = 55 \cdot f_P; \quad N_{\text{DAP}} = 0.18 \cdot \text{DAP} \tag{3.31}$$
$$\text{Urea} = \frac{\max(0, 50 \cdot f_N - N_{\text{DAP}})}{0.46}; \quad \text{MOP} = \frac{16 \cdot f_K}{0.60} \tag{3.32}$$
**Groundnut** (`45 DAP, 15 Urea, 25 MOP kg/acre`) and **General/Cotton** (`50 DAP, 45 Urea, 20 MOP kg/acre`) scale pre-converted ANGRAU commercial-product baselines directly by $f_P$, $f_N$, and $f_K$. Advisories are exported strictly as parcel-level CSV files.

---

### References Cited in Chapter 3
* ANGRAU (2024). *Vyavasaya Panchangam & Soil Test Crop Response (STCR) Fertilizer Recommendations for Andhra Pradesh*. Acharya N.G. Ranga Agricultural University, Lam, Guntur.
* Bandak, S., Boali, A., Komaki, C. B., Ghorbani, K. and Alinejad, M. (2026). Machine learning-based estimation and spatial mapping of soil phosphorus and potassium using Sentinel-2 and environmental covariates. *Scientific Reports*, 16(1). https://doi.org/10.1038/s41598-026-59967-w
* Bellon-Maurel, V., Fernandez-Ahumada, E., Palagos, B., Roger, J.-M. and McBratney, A. (2010). Critical review of chemometric indicators commonly used for assessing the quality of the prediction of soil attributes by NIR spectroscopy. *TrAC Trends in Analytical Chemistry*, 29(9), 1073–1081.
* Geurts, P., Ernst, D. and Wehenkel, L. (2006). Extremely randomized trees. *Machine Learning*, 63(1), 3–42.
* Gitelson, A. and Merzlyak, M. N. (1994). Spectral reflectance changes associated with autumn senescence of *Aesculus hippocastanum* L. and *Acer platanoides* L. leaves. *Journal of Photochemistry and Photobiology B*, 22(3), 247–252.
* Hanway, J. J. and Heidel, H. (1952). Soil analyses methods as used in the Iowa State College Soil Testing Laboratory. *Iowa Agriculture Bulletin*, 57, 1–31.
* Huete, A. R. (1988). A soil-adjusted vegetation index (SAVI). *Remote Sensing of Environment*, 25(3), 295–309.
* Huete, A., Didan, K., Miura, T., Rodriguez, E. P., Gao, X. and Ferreira, L. G. (2002). Overview of the radiometric and biophysical performance of the MODIS vegetation indices. *Remote Sensing of Environment*, 83(1–2), 195–213.
* ICAR (2015). *Soil Health Card Scheme: Laboratory Analytical Methods and Nutrient Fertility Rating Thresholds*. Indian Council of Agricultural Research, New Delhi.
* Jenny, H. (1941). *Factors of Soil Formation: A System of Quantitative Pedology*. McGraw-Hill, New York.
* Lin, L. I.-K. (1989). A concordance correlation coefficient to evaluate reproducibility. *Biometrics*, 45(1), 255–268.
* Lundberg, S. M. and Lee, S.-I. (2017). A unified approach to interpreting model predictions. *Advances in Neural Information Processing Systems*, 30.
* McBratney, A. B., Mendonça Santos, M. L. and Minasny, B. (2003). On digital soil mapping. *Geoderma*, 117(1–2), 3–52.
* Meinshausen, N. (2006). Quantile regression forests. *Journal of Machine Learning Research*, 7, 983–999.
* Moran, P. A. P. (1950). Notes on continuous stochastic phenomena. *Biometrika*, 37(1–2), 17–23.
* Olsen, S. R., Cole, C. V., Watanabe, F. S. and Dean, L. A. (1954). Estimation of available phosphorus in soils by extraction with sodium bicarbonate. *USDA Circular*, 939.
* Rikimaru, A., Roy, P. S. and Miyatake, S. (2002). Tropical forest cover density mapping. *Tropical Ecology*, 43(1), 39–47.
* Roberts, D. R. et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40(8), 913–929.
* Romano, Y., Patterson, E. and Candès, E. J. (2019). Conformalized quantile regression. *Advances in Neural Information Processing Systems*, 32.
* Rouse, J. W., Haas, R. H., Schell, J. A. and Deering, D. W. (1974). Monitoring vegetation systems in the Great Plains with ERTS. *Third ERTS Symposium*, NASA SP-351, 309–317.
* Subbiah, B. V. and Asija, G. L. (1956). A rapid procedure for the estimation of available nitrogen in soils. *Current Science*, 25, 259–260.
* Tukey, J. W. (1977). *Exploratory Data Analysis*. Addison-Wesley, Reading, MA.
* Wadoux, A. M. J.-C., Minasny, B. and McBratney, A. B. (2020). Machine learning for digital soil mapping: Applications, challenges and suggested solutions. *Earth-Science Reviews*, 210, 103359.
* Walkley, A. and Black, I. A. (1934). An examination of the Degtjareff method for determining soil organic matter. *Soil Science*, 37(1), 29–38.
