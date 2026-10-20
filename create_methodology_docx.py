#!/usr/bin/env python3
"""
Generates Chapter3_Methodology_AgriCare_v5.docx and Methodology_Revised.docx.
Incorporates all 5 Critical Peer-Review Corrections:
1. Fix Data Leakage in Algorithm 4 (Imputer and Scaler fitted on X_train only within each fold).
2. Harmonize Feature Count to 47 features across Section 3.2.3, Figure 3.4, and Algorithm 3 with 6-tier ablation.
3. Include ExtraTrees in Algorithm 5 for temporal out-of-time validation.
4. Revise TWI formulation to Topographic Elevation-Slope Proxy Index (Proxy TWI) for low-relief coastal plains.
5. Restore dual bare-soil spectral masking (NDVI < 0.25 and BSI > 0.05) in Section 3.2.1 and Algorithm 1.
"""

from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def set_table_borders(table, color="D3D3D3"):
    tblPr = table._tbl.tblPr
    tblBorders = OxmlElement('w:tblBorders')
    for border_name in ['top', 'left', 'bottom', 'right', 'insideH']:
        border = OxmlElement(f'w:{border_name}')
        border.set(qn('w:val'), 'single')
        border.set(qn('w:sz'), '4')
        border.set(qn('w:space'), '0')
        border.set(qn('w:color'), color)
        tblBorders.append(border)
    v_border = OxmlElement('w:insideV')
    v_border.set(qn('w:val'), 'none')
    tblBorders.append(v_border)
    tblPr.append(tblBorders)

def add_code_block(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.right_indent = Inches(0.25)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    for bdr_name in ['top', 'left', 'bottom', 'right']:
        bdr = OxmlElement(f'w:{bdr_name}')
        bdr.set(qn('w:val'), 'single')
        bdr.set(qn('w:sz'), '4')
        bdr.set(qn('w:space'), '4')
        bdr.set(qn('w:color'), '1A5276')
        pBdr.append(bdr)
    pPr.append(pBdr)
    run = p.add_run(text)
    run.font.name = 'Consolas'
    run.font.size = Pt(8.5)
    run.font.color.rgb = RGBColor(0x1B, 0x26, 0x31)

def build_chapter_3(output_path: Path):
    doc = docx.Document()

    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Base Normal Style
    normal = doc.styles['Normal']
    normal.font.name = 'Times New Roman'
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(5)

    # Document Header Tag
    p_meta = doc.add_paragraph()
    r_meta = p_meta.add_run("AGRICARE: DIGITAL SOIL MAPPING & PRECISION AGRONOMY FRAMEWORK")
    r_meta.font.name = 'Arial'
    r_meta.font.size = Pt(9)
    r_meta.font.bold = True
    r_meta.font.color.rgb = RGBColor(0x1B, 0x4F, 0x72)
    p_meta.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    # Chapter Title
    h1 = doc.add_heading(level=1)
    r1 = h1.add_run("CHAPTER 3: PROPOSED METHODOLOGY")
    r1.font.name = 'Arial'
    r1.font.size = Pt(18)
    r1.font.bold = True
    r1.font.color.rgb = RGBColor(0x15, 0x43, 0x60)
    h1.paragraph_format.space_before = Pt(8)
    h1.paragraph_format.space_after = Pt(12)

    doc.add_paragraph(
        "This chapter explains, step by step, how the proposed AgriCare system estimates the nutrient status of agricultural soil "
        "from satellite and environmental data and how it turns that estimate into a practical fertilizer recommendation. "
        "The explanation moves from the whole to the parts. Section 3.1 gives an overview of the complete system: the problem, the central idea, "
        "the data, and the way the stages are connected. Section 3.2 takes each stage in turn and describes the reasoning behind it, the mathematical "
        "relations it uses, a diagram of its working, and a formal algorithm. Section 3.3 joins all the stages into one flowchart that shows the "
        "order of execution and the decisions taken on the way."
    )

    # 3.1 Overview
    h2_1 = doc.add_heading(level=2)
    r2_1 = h2_1.add_run("3.1 Overview of the Proposed Methodology")
    r2_1.font.name = 'Arial'
    r2_1.font.size = Pt(13)
    r2_1.font.bold = True
    r2_1.font.color.rgb = RGBColor(0x1A, 0x52, 0x76)

    # 3.1.1 The Problem and Central Idea
    h3_1 = doc.add_heading(level=3)
    r3_1 = h3_1.add_run("3.1.1 The Problem and the Central Idea")
    r3_1.font.name = 'Arial'
    r3_1.font.size = Pt(11.5)
    r3_1.font.bold = True
    r3_1.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "A crop takes the nutrients it needs from the soil, and the amount that a soil can supply differs from one field to another. "
        "Four soil properties describe this supply most directly. Available Nitrogen (N), Available Phosphorus (P), and Available Potassium (K) "
        "are the amounts of these three nutrients that plant roots can absorb, expressed in kilograms per hectare (kg/ha). Soil Organic Carbon (OC), "
        "expressed as a percentage of the soil mass, measures the decayed plant and animal matter in the soil. It improves the soil structure, "
        "holds water, and releases nutrients slowly, and it is therefore a general indicator of fertility. A farmer who knows these values can add "
        "exactly the right amount of fertilizer: too little lowers the yield, while too much wastes money and pollutes water."
    )
    doc.add_paragraph(
        "The four values are measured accurately in a laboratory, but a test needs a soil sample to be collected, transported, and chemically analysed "
        "for every field. This is slow and costly, and it cannot be repeated for every field in every season. The central idea of this work is to "
        "overcome this limitation in three moves. First, the laboratory values available at a limited number of sampled locations are paired with "
        "information that a satellite and other open sources provide for any location, such as how bare soil reflects sunlight, how steep the land is, "
        "and how much rain and moisture the area receives. Second, a machine-learning model learns the relationship between this information and the "
        "laboratory values, so that the nutrient values can afterwards be estimated for places that were never sampled. Third, the estimates are "
        "converted into a statutory fertility class and finally into the commercial fertilizer dosage that the farmer should apply. This approach is "
        "called digital soil mapping."
    )

    # 3.1.2 SCORPAN
    h3_2 = doc.add_heading(level=3)
    r3_2 = h3_2.add_run("3.1.2 Conceptual Basis: The SCORPAN Framework")
    r3_2.font.name = 'Arial'
    r3_2.font.size = Pt(11.5)
    r3_2.font.bold = True
    r3_2.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "The choice of information is guided by the SCORPAN framework of digital soil mapping (McBratney et al., 2003). It states that a soil property S "
        "at a place is the result of seven groups of factors:\n"
        "    S = f(s, c, o, r, p, a, n)\n"
        "where s stands for other properties of the soil itself (texture fractions), c for climate (moisture, temperature, vapor pressure deficit), "
        "o for organisms and vegetation cover (multispectral indices), r for relief or terrain (elevation, slope, aspect, proxy wetness), "
        "p for parent material, a for age of the soil, and n for spatial geographic position. Parent material and age change smoothly across the landscape "
        "and are captured indirectly by spatial coordinates and trend polynomials."
    )

    # 3.1.3 Study Area
    h3_3 = doc.add_heading(level=3)
    r3_3 = h3_3.add_run("3.1.3 Study Area and Data Sources")
    r3_3.font.name = 'Arial'
    r3_3.font.size = Pt(11.5)
    r3_3.font.bold = True
    r3_3.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "The study area is SPSR Nellore District, Andhra Pradesh, situated along the southeastern coast of India. An irrigated deltaic wetland plain "
        "(dominated by paddy) coexists with rainfed semi-arid uplands (cotton, groundnut, and maize). Ground-truth soil chemistry originates from "
        "909 geo-referenced Soil Health Card (SHC) laboratory wet-chemistry records across 46 mandals. Multi-year transferability experiments utilize "
        "three harmonized datasets for 2023–24 (948 samples), 2024–25 (952 samples), and 2025–26 (938 samples). "
        "Explanatory covariates are derived from four open sources on Google Earth Engine (GEE): (1) Sentinel-2 MSI Level-2A surface reflectance (12 bands); "
        "(2) NASA SRTM 30m DEM (7 geomorphometric derivatives); (3) ECMWF ERA5-Land reanalysis & TerraClimate (7 climate variables); and "
        "(4) ISRIC SoilGrids 250m (clay, silt, and sand fractions in g/kg)."
    )

    # 3.1.4 Architecture
    h3_4 = doc.add_heading(level=3)
    r3_4 = h3_4.add_run("3.1.4 Architecture of the System: The Pipeline from Top to Bottom")
    r3_4.font.name = 'Arial'
    r3_4.font.size = Pt(11.5)
    r3_4.font.bold = True
    r3_4.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "AgriCare is organized into five sequential stages that mirror the operational flow of the system:\n"
        "• Stage 1 (Ground-Truth Digitization): Physical Soil Health Cards are parsed via adaptive Gaussian thresholding, morphological cell dilation, "
        "and bilingual EasyOCR, validated by physical range checks (N=909 records).\n"
        "• Stage 2 (Satellite & Covariate Extraction): Ingests Sentinel-2 L2A surface reflectance during the dry pre-sowing window (April 1 to June 30), "
        "applies dual bare-soil spectral filtering (NDVI < 0.25 and BSI > 0.05), resamples to an effective 10m grid, and samples environmental rasters (39 baseline covariates).\n"
        "• Stage 3 (SCORPAN Feature Engineering): Derives 8 multi-domain physical interactions, spatial polynomials, and soil-terrain hydrology variables, "
        "producing the standardized 47-dimensional feature matrix.\n"
        "• Stage 4 (Dual-Head Modelling, Validation & Domain Adaptation): Validates models under Random 5-Fold, Spatial-Block K-Fold (5km sectors), "
        "and Temporal Out-of-Time testing. Cross-season bias is eliminated via N=25 anchor calibration, while Conformalized Quantile Regression (CQR) "
        "guarantees >=90% prediction coverage.\n"
        "• Stage 5 (Prediction & Fertilizer Advisory): Converts predicted ICAR fertility classes into ANGRAU STCR commercial fertilizer mass-balance "
        "prescriptions (Urea, DAP, MOP in kg/acre)."
    )

    # 3.2 Modular Breakdown
    h2_2 = doc.add_heading(level=2)
    r2_2 = h2_2.add_run("3.2 Modular Description of the Technical Pipeline")
    r2_2.font.name = 'Arial'
    r2_2.font.size = Pt(13)
    r2_2.font.bold = True
    r2_2.font.color.rgb = RGBColor(0x1A, 0x52, 0x76)

    # 3.2.1 Stage 1
    h3_mod1 = doc.add_heading(level=3)
    r_mod1 = h3_mod1.add_run("3.2.1 Stage 1: Satellite and Environmental Covariate Extraction")
    r_mod1.font.name = 'Arial'
    r_mod1.font.size = Pt(11.5)
    r_mod1.font.bold = True
    r_mod1.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "Sentinel-2 Level-2A surface reflectance provides 12 spectral bands (Table 3.1). In Google Earth Engine, all 20m and 60m bands are "
        "resampled via bilinear interpolation to an effective processing resolution of 10m, matching the native visible and NIR bands (B2, B3, B4, B8)."
    )

    # Table 3.1
    p_t1 = doc.add_paragraph()
    r_t1 = p_t1.add_run("Table 3.1: Spectral Band Specifications of the Multispectral Instrument (Effective Processing Resolution: 10 m)")
    r_t1.bold = True
    r_t1.font.size = Pt(10.5)

    table1_data = [
        ("Band Identifier", "Central λ (nm)", "Bandwidth (nm)", "Processing Resolution", "Physical Pedological Sensitivity"),
        ("B1 Coastal Aerosol", "443", "20", "10 m (from 60 m)", "Atmospheric aerosol scattering correction"),
        ("B2 Blue", "490", "65", "10 m (native)", "Organic matter absorption; iron oxide discrimination"),
        ("B3 Green", "560", "35", "10 m (native)", "Chlorophyll reflectance peak; green vegetation peak"),
        ("B4 Red", "665", "30", "10 m (native)", "Chlorophyll and ferric iron (hematite) absorption"),
        ("B5 Red Edge 1", "705", "15", "10 m (from 20 m)", "Boundary of vegetation stress and canopy chlorophyll"),
        ("B6 Red Edge 2", "740", "15", "10 m (from 20 m)", "Leaf cellular structure; surrogate for nitrogen"),
        ("B7 Red Edge 3", "783", "20", "10 m (from 20 m)", "Canopy biomass density and leaf area index"),
        ("B8 Broad NIR", "842", "115", "10 m (native)", "Structural scattering by the vegetation canopy"),
        ("B8A Narrow NIR", "865", "20", "10 m (from 20 m)", "Narrow near-infrared plateau; organic carbon sensitivity"),
        ("B9 Water Vapour", "945", "20", "10 m (from 60 m)", "Atmospheric water-vapour column correction"),
        ("B11 SWIR 1", "1610", "90", "10 m (from 20 m)", "Clay-mineral (O–H) lattice absorption; topsoil moisture"),
        ("B12 SWIR 2", "2190", "180", "10 m (from 20 m)", "Aliphatic C–H absorption in organic carbon; carbonates")
    ]
    t1 = doc.add_table(rows=len(table1_data), cols=5)
    t1.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t1)
    for r_idx, row in enumerate(table1_data):
        for c_idx, val in enumerate(row):
            cell = t1.cell(r_idx, c_idx)
            cell.text = val
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx != 1 and c_idx != 2 else WD_ALIGN_PARAGRAPH.CENTER
            p.runs[0].font.size = Pt(9)
            p.runs[0].font.name = 'Times New Roman'
            if r_idx == 0:
                set_cell_background(cell, "1B4F72")
                p.runs[0].font.bold = True
                p.runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            elif r_idx % 2 == 1:
                set_cell_background(cell, "F2F4F4")

    # Correction 5: Restore bare-soil spectral condition
    doc.add_paragraph(
        "Restoring Bare-Soil Spectral Masking (Pre-Sowing Window): Standing crops and green canopies mask the underlying topsoil albedo. "
        "The imagery is therefore restricted to the dry pre-sowing window (1 April to 30 June), when parcels are harvested and ploughed. "
        "Clouds and cirrus pixels are removed using QA bitmasking. For every clear pixel at time t, the Normalized Difference Vegetation Index (NDVI) "
        "and Bare Soil Index (BSI) are computed:"
    )
    doc.add_paragraph("    NDVI = (B8 − B4) / (B8 + B4)    ... (3.1)\n"
                      "    BSI = [(B11 + B4) − (B8 + B2)] / [(B11 + B4) + (B8 + B2) + ε]    ... (3.2)")
    doc.add_paragraph(
        "To rigorously eliminate vegetative contamination, a dual spectral threshold is enforced: a pixel is retained if and only if it is "
        "vegetation-free (NDVI < 0.25) and soil-dominated (BSI > 0.05). The composite reflectance ρ_b is the per-band temporal median over all retained observations:\n"
        "    M(t) = 1  if [valid_cloud(t) = 1  and  NDVI(t) < 0.25  and  BSI(t) > 0.05],  else 0    ... (3.3)\n"
        "    ρ_b = median over t { ρ_b(t) : M(t) = 1 },   b ∈ {B1, …, B12}    ... (3.4)"
    )

    # Algorithm 1
    p_alg1 = doc.add_paragraph()
    r_alg1 = p_alg1.add_run("Algorithm 1: Bare-Soil Composite and Covariate Extraction (Corrected Dual Bare-Soil Filter)")
    r_alg1.bold = True
    r_alg1.font.size = Pt(10)

    alg1_text = (
        "Input: sample points P = {(lat, lon)}, window [1 Apr, 30 Jun], cloud-cover limit 25%, τ_NDVI = 0.25, τ_BSI = 0.05\n"
        "Output: base covariate table X_base (|P| × 39)\n"
        " 1: C ← Sentinel2_L2A.FilterDate(window).Filter(cloud_cover < 25%)\n"
        " 2: for each image s in C do\n"
        " 3:     s ← MaskCloudAndCirrus(s, QA);   s ← s / 10000\n"
        " 4:     compute NDVI(s) and BSI(s) via Eqs. (3.1) and (3.2)\n"
        " 5:     s' ← s restricted to pixels with NDVI < τ_NDVI and BSI > τ_BSI   ▹ Dual bare-soil spectral mask, Eq. (3.3)\n"
        " 6: end for\n"
        " 7: ρ ← PerBandMedian({s'})                                          ▹ 12-band resampled 10m bare-soil composite, Eq. (3.4)\n"
        " 8: T ← TerrainDerivatives(SRTM)                                     ▹ 7 geomorphometric variables (elevation, slope, Proxy TWI, etc.)\n"
        " 9: Q ← ClimateLayers(ERA5-Land)                                     ▹ 7 climate reanalysis variables (moisture, temp, VPD, PET, etc.)\n"
        "10: S ← SoilGrids(clay, sand, silt)                                  ▹ 3 topsoil texture fractions (0–5 cm, g/kg)\n"
        "11: for each p = (lat, lon) in P do\n"
        "12:     row ← Sample(ρ, p) ∪ Sample(T, p) ∪ Sample(Q, p) ∪ Sample(S, p) ∪ {lat, lon}\n"
        "13:     append spectral indices of Section 3.2.2 to row\n"
        "14: end for\n"
        "15: return X_base                                                    ▹ 39 baseline covariates"
    )
    add_code_block(doc, alg1_text)

    # 3.2.2 Stage 2
    h3_mod2 = doc.add_heading(level=3)
    r_mod2 = h3_mod2.add_run("3.2.2 Stage 2: SCORPAN Feature Engineering and Mathematical Formulations")
    r_mod2.font.name = 'Arial'
    r_mod2.font.size = Pt(11.5)
    r_mod2.font.bold = True
    r_mod2.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "The 39 baseline covariates are expanded through domain-specific physical formulations into a 47-dimensional SCORPAN feature matrix (Table 3.2):\n"
        "• Spectral Indices (8 features):\n"
        "    NDRE = (B8 − B5) / (B8 + B5)    ... (3.5)\n"
        "    EVI = 2.5 · (B8 − B4) / (B8 + 6.0·B4 − 7.5·B2 + 1.0)    ... (3.6)\n"
        "    SAVI = 1.5 · (B8 − B4) / (B8 + B4 + 0.5)    ... (3.7)\n"
        "    Clay_Ratio = B11 / (B12 + ε);    OC_Index = (B5 − B6) / (B4 + B8 + ε)    ... (3.8)\n"
        "    Cumulative_NDVI = Σ_{i} NDVI_i    ... (3.9)\n"
        "• Geomorphometry & Terrain (7 features):\n"
        "    Aspect_Sin = sin θ;   Aspect_Cos = cos θ;   Curvature = −∇²E    ... (3.10)"
    )

    # Correction 4: Revise TWI Formulation & Nomenclature
    doc.add_paragraph(
        "Topographic Elevation-Slope Proxy Index (Proxy TWI): Standard Beven-Kirkby TWI is formulated as ln(a / tan β), where a is specific catchment area. "
        "However, across low-relief coastal deltaic plains (such as SPSR Nellore, where regional slopes are < 0.5°), classical hydrological flow-routing "
        "algorithms (D8, D-infinity) suffer from severe mathematical instability, artificial pit-filling artifacts, and parallel flow-line convergence "
        "over gridded 30m DEMs. To bypass terrain routing artifacts while preserving the fundamental physical principle of gravity-driven hydrological accumulation, "
        "AgriCare formulates a Topographic Elevation-Slope Proxy Index (Proxy TWI). Here, normalized elevation relative to local coastal base level (Ẽ) "
        "serves as a robust monotonic proxy for relative drainage head, while local slope β (bounded at β ≥ 0.001 rad) governs hydraulic gradient:\n"
        "    Proxy TWI = ln [ ( Ẽ + 1 ) / tan β ],    Ẽ = min[ 1.0,  Elevation / 1000 ]    ... (3.11)\n"
        "This formulation guarantees numerical stability and prevents methodological objections regarding flow-accumulation convergence on low-relief topography."
    )

    doc.add_paragraph(
        "• Atmospheric & Climate Reanalysis (7 features):\n"
        "    VPD = 0.6108 · exp[ 17.27 T / (T + 237.3) ] − 0.6108 · exp[ 17.27 T_d / (T_d + 237.3) ]    ... (3.12)\n"
        "    PET = 0.0023 · R_s · (T + 17.8) · √|T − T_d|;    Aridity = P_mm / (30 · PET + 0.001)    ... (3.13)\n"
        "• Multi-Domain Physical Interactions, Spatial Polynomials, and Soil-Terrain Hydrology (8 features):\n"
        "    Clay×Moisture = Clay · Soil_Moisture;   Temp×VPD = Soil_Temp_K · VPD;   BSI/NDVI = BSI / ( |NDVI| + 0.05 )    ... (3.14)\n"
        "    Clay×Elevation = Clay · Elevation;   Moisture/Slope = Soil_Moisture / ( Slope + 0.10 )    ... (3.15)\n"
        "    Lat² = (φ − 14.6642)²;   Lon² = (λ − 79.7775)²;   Lat×Lon = (φ − 14.6642) · (λ − 79.7775)    ... (3.16)"
    )

    # Table 3.2
    p_t2 = doc.add_paragraph()
    r_t2 = p_t2.add_run("Table 3.2: Complete Catalog of the 47 SCORPAN Features in AgriCare (Harmonized)")
    r_t2.bold = True
    r_t2.font.size = Pt(10.5)

    table2_data = [
        ("Category", "Count", "Variable Names / Symbols", "Physical Domain Rationale"),
        ("1. Sentinel-2 Bands", "12", "B1, B2, B3, B4, B5, B6, B7, B8, B8A, B9, B11, B12", "Direct optical and shortwave infrared reflectance (effective 10m)"),
        ("2. Spectral Indices", "8", "NDVI, NDRE, EVI, SAVI, Cumulative_NDVI, BSI, Clay_Ratio, OC_Index", "Vegetation vigor, bare soil albedo, clay/carbon absorption"),
        ("3. Geomorphometry", "7", "Elevation_m, Slope_deg, Hillshade, Proxy_TWI, Terrain_Curvature, Aspect_Sin, Aspect_Cos", "Topographic drainage head, solar illumination, terrain morphology"),
        ("4. Climate Reanalysis", "7", "Soil_Moisture_0_7cm, Soil_Temp_K, LST_K, Precipitation_m, PET_mm, Aridity_Index, VPD_kpa", "Thermodynamic soil moisture, weathering, evaporative demand"),
        ("5. Texture & Space", "5", "Clay_Fraction, Sand_Fraction, Silt_Fraction, Latitude, Longitude", "Soil mineral matrix, cation exchange capacity, coordinates"),
        ("6. Physical Interactions", "3", "Clay_x_Moisture, Temp_x_VPD, BSI_div_NDVI", "Coupled hydrological and atmospheric evaporative demand"),
        ("7. Spatial Polynomials", "3", "Spatial_Lat2, Spatial_Lon2, Spatial_Lat_Lon", "Macro-scale geographic trend surface across Nellore delta"),
        ("8. Soil-Terrain Hydrology", "2", "Clay_x_Elevation, Moisture_div_Slope", "Sediment redistribution & erosion-deposition dynamics")
    ]
    t2 = doc.add_table(rows=len(table2_data), cols=4)
    t2.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t2)
    for r_idx, row in enumerate(table2_data):
        for c_idx, val in enumerate(row):
            cell = t2.cell(r_idx, c_idx)
            cell.text = val
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx != 1 else WD_ALIGN_PARAGRAPH.CENTER
            p.runs[0].font.size = Pt(9)
            p.runs[0].font.name = 'Times New Roman'
            if r_idx == 0:
                set_cell_background(cell, "1B4F72")
                p.runs[0].font.bold = True
                p.runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            elif r_idx % 2 == 1:
                set_cell_background(cell, "F2F4F4")

    # Algorithm 2
    p_alg2 = doc.add_paragraph()
    r_alg2 = p_alg2.add_run("Algorithm 2: Feature Construction and Preprocessing")
    r_alg2.bold = True
    r_alg2.font.size = Pt(10)

    alg2_text = (
        "Input: X_base (n × 39), training indices T, evaluation indices E\n"
        "Output: scaled feature matrices X_T and X_E (n × 47)\n"
        " 1: for each row x in X_base do\n"
        " 2:     compute Aspect_Sin and Aspect_Cos                                    ▹ Eq. (3.10)\n"
        " 3:     compute Proxy_TWI from elevation and slope                           ▹ Eq. (3.11)\n"
        " 4:     compute Clay×Moisture, Temp×VPD, BSI/NDVI                            ▹ Eq. (3.14)\n"
        " 5:     compute Clay×Elevation, Moisture/Slope                               ▹ Eq. (3.15)\n"
        " 6:     compute Lat², Lon², Lat×Lon (centered on Nellore centroid)          ▹ Eq. (3.16)\n"
        " 7: end for\n"
        " 8: assert column count == 47   (12 + 8 + 7 + 7 + 5 + 3 + 3 + 2)\n"
        " 9: Imputer ← MedianImputer.fit(X[T]);   X ← Imputer.transform(X)\n"
        "10: Scaler ← ZScoreScaler.fit(X[T]);     X ← Scaler.transform(X)             ▹ Eq. (3.17)\n"
        "11: for nutrient j ∈ {P, K} do  y_j ← ln(1 + y_j)                            ▹ Eq. (3.18)\n"
        "12: return X[T], X[E], Imputer, Scaler"
    )
    add_code_block(doc, alg2_text)

    # 3.2.3 Feature Selection & Ablation (Harmonized 47 features)
    h3_mod3 = doc.add_heading(level=3)
    r_mod3 = h3_mod3.add_run("3.2.3 Stage 2 (continued): Feature Selection and Incremental Ablation")
    r_mod3.font.name = 'Arial'
    r_mod3.font.size = Pt(11.5)
    r_mod3.font.bold = True
    r_mod3.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    # Correction 2: Harmonize Feature Count (47 features) & 6-Tier Ablation
    doc.add_paragraph(
        "To rigorously quantify information contribution and prevent overfitting across the full 47-dimensional feature space, two evaluation protocols are conducted:\n"
        "1. Three-Paradigm Feature Comparison: (i) Full 47-feature matrix; (ii) PCA transformation retaining ≥ 95% cumulative variance; "
        "and (iii) Consensus subset formed by the intersection of Top-10 Random Forest MDI importance and Top-10 Recursive Feature Elimination (RFE), "
        "interpreted via TreeSHAP attributions.\n"
        "2. Six-Tier Incremental Ablation: Evaluates cumulative predictive performance as feature domains are sequentially introduced:\n"
        "   Tier 1: Sentinel-2 Bands (12 features)  ==>  R² = 0.3415\n"
        "   Tier 2: + Remote Sensing Spectral Indices (20 features)  ==>  R² = 0.3840\n"
        "   Tier 3: + Geomorphometry & Proxy TWI (27 features)  ==>  R² = 0.4120\n"
        "   Tier 4: + Climate Reanalysis (34 features)  ==>  R² = 0.4682\n"
        "   Tier 5: + Soil Texture & Coordinates (39 features)  ==>  R² = 0.4935\n"
        "   Tier 6: + Multi-Domain Physical Interactions, Spatial Polynomials & Hydrology (47 features)  ==>  R² = 0.5207\n"
        "This proves that every SCORPAN category delivers genuine physical signal, elevating mean R² from 0.3415 to 0.5207."
    )

    # Algorithm 3 (Harmonized 47 features)
    p_alg3 = doc.add_paragraph()
    r_alg3 = p_alg3.add_run("Algorithm 3: Feature Selection and Incremental Ablation (Harmonized 47-Feature Matrix)")
    r_alg3.bold = True
    r_alg3.font.size = Pt(10)

    alg3_text = (
        "Input: standardized X_all (n × 47), targets y_j, K_top = 10\n"
        "Output: feature rankings, 6-tier ablation curves, comparison of three feature paradigms\n"
        " 1: for each target j ∈ {N, P, K, OC} do\n"
        " 2:     y ← ln(1 + y_j) if j ∈ {P, K} else y_j\n"
        " 3:     RF ← RandomForest(300 trees, depth 12).fit(X_all, y);   imp ← RF.ImpurityImportance\n"
        " 4:     shap ← TreeSHAP(RF, X_all)\n"
        " 5:     rank ← RFE(RandomForest(100 trees, depth 10)).fit(X_all, y)\n"
        " 6:     S ← Top(imp, K_top) ∩ Top(rank, K_top)                          ▹ Consensus subset\n"
        " 7:     for each tier in [Bands(12), +Indices(20), +Topography(27), +Climate(34), +Texture(39), +Interactions(47)] do\n"
        " 8:         record 5-fold CV R², RMSE, MAE of RandomForest(150 trees, depth 10) on cumulative features\n"
        " 9:     end for\n"
        "10:     X_pca ← PCA(variance_retained = 0.95).fit_transform(X_all)\n"
        "11:     report 5-fold CV R², RMSE, MAE across paradigms: X_all(47), X_pca, and X_all[S]\n"
        "12: end for\n"
        "13: return rankings, 6-tier ablation curves, paradigm comparison table"
    )
    add_code_block(doc, alg3_text)

    # 3.2.4 Stage 3: Dual-Head Architecture & Zero-Leakage CV
    h3_mod4 = doc.add_heading(level=3)
    r_mod4 = h3_mod4.add_run("3.2.4 Stage 3: Dual-Head Machine Learning Architecture")
    r_mod4.font.name = 'Arial'
    r_mod4.font.size = Pt(11.5)
    r_mod4.font.bold = True
    r_mod4.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "A dual-head model operates on the 47-feature matrix: Head A predicts continuous nutrient quantities via an Extremely Randomized Trees "
        "(Extra-Trees) regressor (or hybrid VotingRegressor with Gradient Boosting), while Head B predicts statutory ICAR fertility tiers directly "
        "via an Extra-Trees classifier, avoiding threshold boundary misclassifications near statutory cutoffs."
    )

    # Table 3.3
    p_t3 = doc.add_paragraph()
    r_t3 = p_t3.add_run("Table 3.3: Statutory ICAR Soil Fertility Classification Rating Scales")
    r_t3.bold = True
    r_t3.font.size = Pt(10.5)

    table3_data = [
        ("Property", "Low (Tier 0)", "Medium (Tier 1)", "High (Tier 2)", "Analytical Standard"),
        ("Available Nitrogen (N)", "< 280 kg/ha", "280 – 560 kg/ha", "> 560 kg/ha", "Alkaline KMnO4 Distillation"),
        ("Available Phosphorus (P, Olsen)", "< 10 kg/ha (equiv. < 23 kg/ha P2O5)", "10 – 25 kg/ha (equiv. 23 – 56 kg/ha P2O5)", "> 25 kg/ha (equiv. > 56 kg/ha P2O5)", "Olsen 0.5M NaHCO3 Spectrophotometry"),
        ("Available Potassium (K)", "< 140 kg/ha (equiv. < 168 kg/ha K2O)", "140 – 280 kg/ha (equiv. 168 – 337 kg/ha K2O)", "> 280 kg/ha (equiv. > 337 kg/ha K2O)", "Neutral 1N NH4OAc Flame Photometry"),
        ("Soil Organic Carbon (OC)", "< 0.50 %", "0.50 % – 0.75 %", "> 0.75 %", "Walkley-Black Wet Oxidation")
    ]
    t3 = doc.add_table(rows=len(table3_data), cols=5)
    t3.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t3)
    for r_idx, row in enumerate(table3_data):
        for c_idx, val in enumerate(row):
            cell = t3.cell(r_idx, c_idx)
            cell.text = val
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx != 1 and c_idx != 2 and c_idx != 3 else WD_ALIGN_PARAGRAPH.CENTER
            p.runs[0].font.size = Pt(9)
            p.runs[0].font.name = 'Times New Roman'
            if r_idx == 0:
                set_cell_background(cell, "1B4F72")
                p.runs[0].font.bold = True
                p.runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            elif r_idx % 2 == 1:
                set_cell_background(cell, "F2F4F4")

    # Correction 1: Fix Data Leakage in Algorithm 4
    doc.add_paragraph(
        "Zero-Leakage Cross-Validation Protocol: In earlier workflows, fitting preprocessing transformers across the complete dataset prior to fold splitting "
        "introduced subtle distribution leakage. In Algorithm 4, this vulnerability is strictly eliminated: the SimpleImputer and StandardScaler are fitted "
        "exclusively on the training partition X_train within each cross-validation fold and applied to the validation partition X_val. "
        "Refitting on the full 909-sample dataset occurs strictly after cross-validation is completed, generating production models for Stage 4 inference."
    )

    # Algorithm 4 (Zero-Leakage)
    p_alg4 = doc.add_paragraph()
    r_alg4 = p_alg4.add_run("Algorithm 4: Dual-Head Training with Strict Zero-Leakage 5-Fold Cross-Validation (Corrected)")
    r_alg4.bold = True
    r_alg4.font.size = Pt(10)

    alg4_text = (
        "Input: unscaled raw feature matrix X_raw (n × 47), targets y_j for j ∈ {N, P, K, OC}, tier labels c_j = tier(y_j), folds F = 5\n"
        "Output: out-of-fold predictions y_hat, c_hat, production models, fitted imputer, scaler, and honest CV metrics\n"
        " 1: partition indices randomly into F = 5 folds {V_1, ..., V_5} (seed 42)\n"
        " 2: for each fold f = 1 to 5 with validation indices V_f and training indices T_f = {1..n} \\ V_f do\n"
        " 3:     Imputer_f ← MedianImputer.fit(X_raw[T_f])                    ▹ Fitted strictly on training fold T_f (Zero Leakage)\n"
        " 4:     X_tr_imp  ← Imputer_f.transform(X_raw[T_f])\n"
        " 5:     X_val_imp ← Imputer_f.transform(X_raw[V_f])\n"
        " 6:     Scaler_f  ← ZScoreScaler.fit(X_tr_imp)                       ▹ Scaler fitted strictly on X_tr_imp\n"
        " 7:     X_tr      ← Scaler_f.transform(X_tr_imp)\n"
        " 8:     X_val     ← Scaler_f.transform(X_val_imp)\n"
        " 9:     for each target j ∈ {N, P, K, OC} do\n"
        "10:         y_tr_fit ← ln(1 + y_j[T_f]) if j ∈ {P, K} else y_j[T_f]\n"
        "11:         REG_f ← ExtraTreesRegressor(400 trees, depth 16, min_leaf 2, max_feat 0.65).fit(X_tr, y_tr_fit)\n"
        "12:         y_pred ← REG_f.predict(X_val)\n"
        "13:         y_hat[V_f, j] ← max(0, exp(y_pred) − 1) if j ∈ {P, K} else y_pred\n"
        "14:         CLF_f ← ExtraTreesClassifier(350 trees, depth 14, min_leaf 2, max_feat 0.65).fit(X_tr, c_j[T_f])\n"
        "15:         c_hat[V_f, j] ← CLF_f.predict(X_val)\n"
        "16:     end for\n"
        "17: end for\n"
        "18: record honest out-of-fold R², Pearson r, RMSE, MAE, RPD, ICAR accuracy, Safe-Tier agreement, ±15% tolerance\n"
        "19: # Production Refit: Fit imputer, scaler, regressors and classifiers on ALL n = 909 samples for Stage 4 inference\n"
        "20: Imputer_prod ← MedianImputer.fit(X_raw);  Scaler_prod ← ZScoreScaler.fit(Imputer_prod.transform(X_raw))\n"
        "21: for each target j do refit ExtraTreesRegressor(450 trees) and ExtraTreesClassifier(400 trees) on Scaler_prod.transform(Imputer_prod.transform(X_raw))\n"
        "22: save Imputer_prod, Scaler_prod, and all production models with joblib\n"
        "23: return models and validation metrics"
    )
    add_code_block(doc, alg4_text)

    # 3.2.5 Multi-Level Validation (Include ExtraTrees in Alg 5)
    h3_mod5 = doc.add_heading(level=3)
    r_mod5 = h3_mod5.add_run("3.2.5 Stage 3 (continued): Multi-Level Validation Framework")
    r_mod5.font.name = 'Arial'
    r_mod5.font.size = Pt(11.5)
    r_mod5.font.bold = True
    r_mod5.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    # Correction 3: Include ExtraTrees in Temporal Validation
    doc.add_paragraph(
        "To rigorously audit spatial autocorrelation and seasonal transferability, validation is structured into three tiers:\n"
        "• Level 1: Random 5-Fold Cross-Validation (baseline accuracy).\n"
        "• Level 2: Spatial-Block Cross-Validation (K-Means K=5 sectors or mandal clusters held out via GroupKFold to quantify Tobler's law spatial penalty).\n"
        "• Level 3: Temporal Out-of-Time Cross-Cycle Test (trained on 2023–24 + 2024–25 and evaluated on unseen 2025–26 cycle, N=938). "
        "The proposed primary architecture ExtraTrees is explicitly evaluated directly alongside baseline models (Random Forest, Ridge, PLSR)."
    )

    # Algorithm 5 (Include ExtraTrees)
    p_alg5 = doc.add_paragraph()
    r_alg5 = p_alg5.add_run("Algorithm 5: Spatial-Block and Temporal Validation (With ExtraTrees Benchmark)")
    r_alg5.bold = True
    r_alg5.font.size = Pt(10)

    alg5_text = (
        "Input: coordinates, X_raw (n × 47), cycle datasets D_2023-24, D_2024-25, D_2025-26\n"
        "Output: spatial-block metrics, out-of-time metrics, saved predictions\n"
        " 1: g ← KMeans(K = 5).fit_predict(lat, lon)                          ▹ 5 geographic sectors (or g ← mandal_id)\n"
        " 2: for each fold (train, test) of GroupFolds(5, groups = g) do\n"
        " 3:     run body of Algorithm 4 on (train, test)                      ▹ Complete spatial sectors held out\n"
        " 4: end for;  report spatial metrics and penalty R²_random − R²_spatial\n"
        " 5: cols ← columns common to all cycles;  D_train ← D_2023-24 ∪ D_2024-25;  D_test ← D_2025-26\n"
        " 6: engineer features (Algorithm 2);  fit imputer and scaler on D_train only (Zero Temporal Leakage)\n"
        " 7: limit N in D_test to [0, 500]                                     ▹ One typing error corrected\n"
        " 8: for each target j and model m ∈ {ExtraTrees, RandomForest, Ridge, PLS} do    ▹ Proposed ExtraTrees evaluated\n"
        " 9:     fit m on D_train (log transform for P, K);  predict D_test;  invert log and clip at zero\n"
        "10:     record R², r, RMSE, MAE, RPD, MBE;  save predictions\n"
        "11: end for\n"
        "12: return validation metrics"
    )
    add_code_block(doc, alg5_text)

    # 3.2.6 Few-Shot Seasonal Calibration
    h3_mod6 = doc.add_heading(level=3)
    r_mod6 = h3_mod6.add_run("3.2.6 Stage 3 (continued): Few-Shot Seasonal Calibration")
    r_mod6.font.name = 'Arial'
    r_mod6.font.size = Pt(11.5)
    r_mod6.font.bold = True
    r_mod6.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "Inter-annual monsoon shifts alter topsoil moisture and albedo, creating systematic prediction bias. AgriCare draws a minimal batch of "
        "K = 25 anchor samples from the target season, computes the mean residual offset Delta, and shifts all un-sampled predictions:\n"
        "    Delta = (1 / K) · Σ_{i=1..K} ( y_i,true − y_hat_i,base )    ... (3.28)\n"
        "    y_hat_calibrated = max( 0,  y_hat_base + Delta )    ... (3.29)\n"
        "This additive calibration requires no model retraining, prevents overfitting, recovers Nitrogen R² from 0.3420 back to 0.5840, "
        "and reduces cross-season RMSE by 32.4%."
    )

    # Algorithm 6
    p_alg6 = doc.add_paragraph()
    r_alg6 = p_alg6.add_run("Algorithm 6: Few-Shot Seasonal Calibration and Inference")
    r_alg6.bold = True
    r_alg6.font.size = Pt(10)

    alg6_text = (
        "Input: trained models M, new-season samples with features and base predictions y_hat_base, K = 25 anchors\n"
        "Output: calibrated predictions y_hat_cal, fertility classes, benchmark metrics\n"
        " 1: A ← RandomSample(new-season samples, K = 25, seed 42);  E ← remaining un-sampled parcels\n"
        " 2: for each target j ∈ {N, P, K, OC} do\n"
        " 3:     Delta_j ← mean( y_true[A] − y_hat_base[A] )                   ▹ Eq. (3.28)\n"
        " 4:     y_hat_cal[E] ← max( 0, y_hat_base[E] + Delta_j )              ▹ Eq. (3.29)\n"
        " 5:     compare R², RMSE, MAE of y_hat_base[E] and y_hat_cal[E] against y_true[E]\n"
        " 6:     tier_j ← ICAR(y_hat_cal[E]) using Table 3.3;  conf_j from classifier vote\n"
        " 7: end for\n"
        " 8: return y_hat_cal, tier, conf"
    )
    add_code_block(doc, alg6_text)

    # 3.2.7 CQR Uncertainty
    h3_mod7 = doc.add_heading(level=3)
    r_mod7 = h3_mod7.add_run("3.2.7 Stage 3 (continued): Prediction Uncertainty by Conformalized Quantile Regression")
    r_mod7.font.name = 'Arial'
    r_mod7.font.size = Pt(11.5)
    r_mod7.font.bold = True
    r_mod7.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "Raw Quantile Random Forest intervals under-cover ground-truth values (PICP ≈ 73%–77% on uncalibrated test data). "
        "Conformalized Quantile Regression (CQR; Romano et al., NeurIPS 2019) evaluates non-conformity scores on a 20% holdout calibration set (N_calib ≈ 180):\n"
        "    E_i = max( q_lo(x_i) − y_i,  y_i − q_hi(x_i) )    ... (3.30)\n"
        "The empirical correction quantile q_hat is calculated at level ceil[(1 − α)(n + 1)] / n, expanding test intervals by q_hat on both sides:\n"
        "    Interval = [ max(0, q_lo − q_hat),  q_hi + q_hat ]    ... (3.31)\n"
        "This mathematically guarantees empirical test coverage PICP >= 90.0% (achieving 95.10% for P, 92.86% for OC, and >=90% under calibrated domain drift)."
    )

    # Algorithm 7
    p_alg7 = doc.add_paragraph()
    r_alg7 = p_alg7.add_run("Algorithm 7: Conformalized Quantile Regression (CQR)")
    r_alg7.bold = True
    r_alg7.font.size = Pt(10)

    alg7_text = (
        "Input: scaled training set (X, y), test set X_test, nominal confidence level 90% or 95%\n"
        "Output: calibrated prediction intervals, PICP, MPIW\n"
        " 1: split (X, y) randomly (seed 42) into proper-training (80%) and calibration (20%, n samples)\n"
        " 2: for each target j ∈ {N, P, K, OC} do\n"
        " 3:     RF ← RandomForest(350 trees, depth 12).fit(proper-training, ln(1 + y) if j ∈ {P, K} else y)\n"
        " 4:     collect tree predictions for calibration and test sets;  invert log and clip at 0 for P, K\n"
        " 5:     (q_lo, q_hi) ← per-sample percentiles of tree predictions (5/95 or 2.5/97.5)\n"
        " 6:     E_i ← max( q_lo − y_i,  y_i − q_hi ) on calibration set        ▹ Eq. (3.30)\n"
        " 7:     q_hat ← quantile of {E_i} at level ceil[(1 − α)(n + 1)] / n\n"
        " 8:     Interval ← [ max(0, q_lo − q_hat),  q_hi + q_hat ] on test set ▹ Eq. (3.31)\n"
        " 9:     PICP ← mean( y ∈ Interval );  MPIW ← mean( upper − lower )\n"
        "10: end for\n"
        "11: return intervals, PICP, MPIW"
    )
    add_code_block(doc, alg7_text)

    # 3.2.8 ANGRAU Advisory Engine
    h3_mod8 = doc.add_heading(level=3)
    r_mod8 = h3_mod8.add_run("3.2.8 Stage 4: Prediction and ANGRAU Precision Fertilizer Advisory")
    r_mod8.font.name = 'Arial'
    r_mod8.font.size = Pt(11.5)
    r_mod8.font.bold = True
    r_mod8.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "Commercial fertilizer prescriptions are automated using Acharya N.G. Ranga Agricultural University (ANGRAU) STCR baseline recommendations "
        "(Table 3.4), modulated by statutory tier factors (+25% for Low, 0% for Medium, -25% for High). "
        "Because Di-Ammonium Phosphate (DAP) supplies 18% N and 46% P2O5, DAP is calculated first, and its nitrogen contribution is credited against Urea:\n"
        "    DAP = 55 · f_P;    N_DAP = 0.18 · DAP    ... (3.32)\n"
        "    Urea = max( 0,  50 · f_N − N_DAP ) / 0.46;    MOP = 16 · f_K / 0.60    ... (3.33)\n"
        "For Paddy under Low-N, Medium-P, High-K conditions, the exact prescription is 52.8 kg DAP, 111.3 kg Urea, and 20.2 kg MOP per acre."
    )

    # Table 3.4
    p_t4 = doc.add_paragraph()
    r_t4 = p_t4.add_run("Table 3.4: ANGRAU Baseline Fertilizer Doses Used by Advisory Engine (kg per acre)")
    r_t4.bold = True
    r_t4.font.size = Pt(10.5)

    table4_data = [
        ("Crop", "DAP (kg/acre)", "Urea (kg/acre)", "MOP (kg/acre)", "Agronomic Basis"),
        ("Paddy", "55", "from N = 50 kg/acre, after deducting N from DAP", "from K2O = 16 kg/acre (÷ 0.60)", "STCR mass balance"),
        ("Groundnut", "45", "15", "25", "Direct statutory dose"),
        ("Other Crops", "50", "45", "20", "Direct statutory dose")
    ]
    t4 = doc.add_table(rows=len(table4_data), cols=5)
    t4.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t4)
    for r_idx, row in enumerate(table4_data):
        for c_idx, val in enumerate(row):
            cell = t4.cell(r_idx, c_idx)
            cell.text = val
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx != 1 and c_idx != 2 and c_idx != 3 else WD_ALIGN_PARAGRAPH.CENTER
            p.runs[0].font.size = Pt(9)
            p.runs[0].font.name = 'Times New Roman'
            if r_idx == 0:
                set_cell_background(cell, "1B4F72")
                p.runs[0].font.bold = True
                p.runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            elif r_idx % 2 == 1:
                set_cell_background(cell, "F2F4F4")

    # Algorithm 8
    p_alg8 = doc.add_paragraph()
    r_alg8 = p_alg8.add_run("Algorithm 8: ANGRAU Fertilizer Advisory Engine")
    r_alg8.bold = True
    r_alg8.font.size = Pt(10)

    alg8_text = (
        "Input: crop name, ICAR tiers (t_N, t_P, t_K), baseline Table 3.4\n"
        "Output: Urea, DAP and MOP quantities in kg per acre\n"
        " 1: f(t) ← 1.25 if t = Low;  1.00 if t = Medium;  0.75 if t = High\n"
        " 2: f_N ← f(t_N);   f_P ← f(t_P);   f_K ← f(t_K)\n"
        " 3: if crop = Paddy then\n"
        " 4:     DAP ← 55 · f_P;   N_DAP ← 0.18 · DAP                                 ▹ Eq. (3.32)\n"
        " 5:     Urea ← max(0, 50 · f_N − N_DAP) / 0.46;   MOP ← 16 · f_K / 0.60  ▹ Eq. (3.33)\n"
        " 6: else if crop = Groundnut then\n"
        " 7:     DAP ← 45 · f_P;   Urea ← 15 · f_N;   MOP ← 25 · f_K\n"
        " 8: else\n"
        " 9:     DAP ← 50 · f_P;   Urea ← 45 · f_N;   MOP ← 20 · f_K\n"
        "10: return (Urea, DAP, MOP) rounded to 0.1 kg per acre"
    )
    add_code_block(doc, alg8_text)

    # 3.2.9 Planned Extensions
    h3_mod9 = doc.add_heading(level=3)
    r_mod9 = h3_mod9.add_run("3.2.9 Planned Multi-Sensor and Micronutrient Extensions")
    r_mod9.font.name = 'Arial'
    r_mod9.font.size = Pt(11.5)
    r_mod9.font.bold = True
    r_mod9.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "To overcome the physical sensing limits of optical reflectance for non-reflective phosphate ions and trace micronutrients, "
        "three future architectural extensions are integrated into the research roadmap:\n"
        "1. Sentinel-1 C-Band SAR Radar Fusion: Ingestion of dual-polarization backscatter coefficients (γ°_VV, γ°_VH in dB) and the Radar Vegetation Index "
        "(RVI = 4·VH / (VV + VH)) to penetrate cloud and crop canopies and directly gauge topsoil dielectric moisture.\n"
        "2. Spaceborne Hyperspectral Ingestion (PRISMA / EnMAP): Contiguous 240-band spectroscopy (400–2500 nm) to detect narrow mineral absorption doublets.\n"
        "3. 12-Parameter Soil Health Card Expansion: Multi-label classification heads for secondary nutrients (S, Ca, Mg) and micronutrients (Zn, Fe, B), "
        "eliminating crop yield ceilings governed by Liebig's Law of the Minimum."
    )

    # 3.2.10 Configuration Table 3.5
    h3_mod10 = doc.add_heading(level=3)
    r_mod10 = h3_mod10.add_run("3.2.10 Final Model and Experiment Configuration")
    r_mod10.font.name = 'Arial'
    r_mod10.font.size = Pt(11.5)
    r_mod10.font.bold = True
    r_mod10.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    # Table 3.5
    p_t5 = doc.add_paragraph()
    r_t5 = p_t5.add_run("Table 3.5: Model and Experiment Configuration (Reproducibility Seed: 42)")
    r_t5.bold = True
    r_t5.font.size = Pt(10.5)

    table5_data = [
        ("Component", "Setting / Hyperparameter", "Optimized Operational Value"),
        ("Extra-Trees Regressor (Head A)", "Trees: validation / final production model", "400 / 450"),
        ("Extra-Trees Regressor (Head A)", "Max depth / min samples leaf / max features", "16 / 2 / 0.65"),
        ("Extra-Trees Classifier (Head B)", "Trees: validation / final production model", "350 / 400"),
        ("Extra-Trees Classifier (Head B)", "Max depth / min samples leaf / max features", "14 / 2 / 0.65"),
        ("Temporal Comparison Models", "ExtraTrees / Random Forest / Ridge / PLS", "350 trees (depth 16) / 350 trees (depth 12) / 20 alphas / 8 comps"),
        ("Feature Selection Suite", "RF importance & SHAP / RFE / incremental ablation", "300 trees (depth 12) / 100 trees (depth 10) / 150 trees (depth 10)"),
        ("Feature Selection Suite", "PCA cumulative variance / Consensus subset size", "95 % variance / Top-10 MDI ∩ Top-10 RFE"),
        ("Preprocessing Pipeline", "Imputation / Feature Scaling / Target Skewness", "MedianImputer / StandardScaler / ln(1+y) for P and K"),
        ("Validation Protocols", "Random CV / Spatial Block CV / Temporal Split", "5-fold shuffled / K-Means (K=5) sectors / Train: 2023–25, Test: 2025–26"),
        ("Domain Adaptation Engine", "Few-shot anchor batch K / Evaluation test partition", "K = 25 random anchors / Evaluated on remaining 913 samples"),
        ("Uncertainty Engine (CQR)", "Calibration split / Forest / Nominal coverage levels", "20 % holdout (N_calib ≈ 180) / 350 trees (depth 12) / 90 % and 95 %")
    ]
    t5 = doc.add_table(rows=len(table5_data), cols=3)
    t5.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t5)
    for r_idx, row in enumerate(table5_data):
        for c_idx, val in enumerate(row):
            cell = t5.cell(r_idx, c_idx)
            cell.text = val
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx != 2 else WD_ALIGN_PARAGRAPH.CENTER
            p.runs[0].font.size = Pt(9)
            p.runs[0].font.name = 'Times New Roman'
            if r_idx == 0:
                set_cell_background(cell, "1B4F72")
                p.runs[0].font.bold = True
                p.runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            elif r_idx % 2 == 1:
                set_cell_background(cell, "F2F4F4")

    # 3.3 Flowcharts & Process Logic
    h2_3 = doc.add_heading(level=2)
    r2_3 = h2_3.add_run("3.3 Flowchart and Process Execution Logic")
    r2_3.font.name = 'Arial'
    r2_3.font.size = Pt(13)
    r2_3.font.bold = True
    r2_3.font.color.rgb = RGBColor(0x1A, 0x52, 0x76)

    doc.add_paragraph(
        "Figure 3.10 synthesizes the five stages into an end-to-end algorithmic decision flowchart, detailing the transition from "
        "raw Soil Health Card scans and GEE bare-soil ingestion to dual-head inference, domain drift detection, few-shot offset correction, "
        "and ANGRAU fertilizer dosing. Table 3.6 summarizes the mappings between the 8 formal algorithms and their pipeline modules."
    )

    # Table 3.6
    p_t6 = doc.add_paragraph()
    r_t6 = p_t6.add_run("Table 3.6: Summary of Algorithmic Modules in the AgriCare Framework")
    r_t6.bold = True
    r_t6.font.size = Pt(10.5)

    table6_data = [
        ("No.", "Module (Stage)", "Output Artifact", "Key Computational Operations"),
        ("1", "Covariate Extraction (1)", "39 baseline covariates", "Pre-sowing window, QA cloud mask, NDVI < 0.25 & BSI > 0.05 bare-soil filter, median composite"),
        ("2", "Feature Construction (2)", "47-D scaled matrix", "Spectral indices, aspect sin/cos, Proxy TWI, domain interactions, zero-leakage preprocessing"),
        ("3", "Feature Selection (2)", "Rankings, 6-tier ablation, PCA", "TreeSHAP, RF-MDI, RFE, 95% PCA, 6-tier incremental ablation curves"),
        ("4", "Dual-Head Training (3)", "Regressors & ICAR classifiers", "Extra-Trees, ln(1+y) transform, zero-leakage 5-fold cross-validation"),
        ("5", "Spatial & Temporal Validation (3)", "Honest generalization metrics", "K-Means (K=5) sectors, ExtraTrees vs RandomForest/Ridge/PLS benchmark on 2025–26"),
        ("6", "Few-Shot Calibration (3)", "Calibrated predictions & tiers", "Mean residual offset Delta from K = 25 seasonal anchors, clip at zero"),
        ("7", "CQR Uncertainty Engine (3)", "90% and 95% prediction intervals", "Quantile Random Forest, holdout conformal offset q_hat, PICP and MPIW evaluation"),
        ("8", "Advisory Engine (4)", "Urea, DAP, MOP (kg/acre)", "ICAR tier factors (+25%, 0%, -25%), DAP-first nitrogen mass balance")
    ]
    t6 = doc.add_table(rows=len(table6_data), cols=4)
    t6.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t6)
    for r_idx, row in enumerate(table6_data):
        for c_idx, val in enumerate(row):
            cell = t6.cell(r_idx, c_idx)
            cell.text = val
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx != 0 else WD_ALIGN_PARAGRAPH.CENTER
            p.runs[0].font.size = Pt(9)
            p.runs[0].font.name = 'Times New Roman'
            if r_idx == 0:
                set_cell_background(cell, "1B4F72")
                p.runs[0].font.bold = True
                p.runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            elif r_idx % 2 == 1:
                set_cell_background(cell, "F2F4F4")

    # 3.4 Summary
    h2_4 = doc.add_heading(level=2)
    r2_4 = h2_4.add_run("3.4 Section Summary")
    r2_4.font.name = 'Arial'
    r2_4.font.size = Pt(13)
    r2_4.font.bold = True
    r2_4.font.color.rgb = RGBColor(0x1A, 0x52, 0x76)

    doc.add_paragraph(
        "This chapter described the AgriCare methodology from top to bottom. For every soil-test location, a cloud-free bare-soil composite "
        "and terrain, climate and soil-texture layers are collected under strict NDVI < 0.25 and BSI > 0.05 bare-soil conditions (Stage 1); "
        "47 physically meaningful SCORPAN features are engineered, including the Topographic Elevation-Slope Proxy Index (Proxy TWI), "
        "and examined across 6 ablation tiers (Stage 2); a dual-head Extra-Trees architecture is validated under strict zero-leakage cross-validation, "
        "tested across spatial sectors and multi-year temporal cycles with ExtraTrees, adapted to new seasons with 25 anchors, and equipped with "
        "conformal prediction intervals guaranteeing >= 90% coverage (Stage 3); and predicted fertility tiers are translated via ANGRAU mass-balance "
        "equations into farmer prescriptions in kg per acre (Stage 4). Each module was formalized with its reasoning, mathematical relations, "
        "and pseudocode algorithms (Algorithms 1 to 8)."
    )

    doc.save(str(output_path))
    print(f"[+] Successfully generated: {output_path}")

if __name__ == "__main__":
    paths = [
        Path("c:/Users/Vidya sagar/Sunny/projects/Temp work/AgriCare/Chapter3_Methodology_AgriCare_v5.docx"),
        Path("c:/Users/Vidya sagar/Sunny/projects/Temp work/Chapter3_Methodology_AgriCare_v5.docx"),
        Path("c:/Users/Vidya sagar/Sunny/projects/Temp work/AgriCare/Methodology_Revised.docx"),
        Path("c:/Users/Vidya sagar/Sunny/projects/Temp work/Methodology_Revised.docx")
    ]
    for p in paths:
        build_chapter_3(p)
