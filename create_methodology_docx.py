#!/usr/bin/env python3
"""
Generates Chapter3_Methodology_Final.docx cleanly with updated figures (chapter3_figures/fig_3_*.png)
and unified post-3712bbc metrics, equations, algorithms, and citations:
1. Fold-isolated spatial centering, MedianImputer, and StandardScaler fitted on X_train only.
2. Exact 45 SCORPAN features (39 baseline + 3 physical interactions + 3 centered spatial polynomials).
3. Unified ExtraTreesRegressor (400 trees, depth 16) across CV, feature selection, temporal, and CQR.
4. Train-only Tukey extreme fence (Q3 + 3*IQR = 404.0 kg/ha computed on 2023-25 D_train).
5. Zero-leakage historical out-of-fold post-Delta CQR (N_hist=1,850, N_test=913, q_hat >= 0).
6. Harmonized ANGRAU fertilizer stoichiometry (Paddy DAP-first mass balance; Groundnut/Cotton baselines).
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

def add_figure_callout(doc, fig_title, fig_desc, img_name=None):
    fig_dir = Path(__file__).resolve().parent / "chapter3_figures"
    if img_name and (fig_dir / img_name).exists():
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(6)
        p_img.paragraph_format.space_after = Pt(2)
        p_img.add_run().add_picture(str(fig_dir / img_name), width=Inches(6.15))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (img_name and (fig_dir / img_name).exists()) else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(6)
    r_title = p.add_run(f"{fig_title}\n" if not (img_name and (fig_dir / img_name).exists()) else fig_title)
    r_title.bold = True
    r_title.font.name = 'Times New Roman'
    r_title.font.size = Pt(9.5)
    r_title.font.color.rgb = RGBColor(0x15, 0x43, 0x60)

    if not (img_name and (fig_dir / img_name).exists()):
        r_desc = p.add_run(fig_desc)
        r_desc.italic = True
        r_desc.font.name = 'Times New Roman'
        r_desc.font.size = Pt(9)
        r_desc.font.color.rgb = RGBColor(0x33, 0x33, 0x33)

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
    r_meta = p_meta.add_run("CHAPTER 3: DIGITAL SOIL NUTRIENT & CARBON PREDICTION METHODOLOGY")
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
        "This chapter explains, step by step, how the proposed system estimates the nutrient status of agricultural soil "
        "from satellite and environmental data and how it turns that estimate into a practical fertilizer recommendation. "
        "The explanation moves from the whole to the parts. Section 3.1 gives an overview of the complete system: the problem, the central idea, "
        "data provenance, operational bounds (within-network interpolation; parcel-level CSV output), and the pipeline architecture. "
        "Section 3.2 specifies each computational stage with equations, diagnostics, and algorithms. Section 3.3 integrates all stages into one flowchart."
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
        "and are captured indirectly by spatial coordinates and centered trend polynomials."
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
        "(dominated by paddy) coexists with rainfed semi-arid uplands (cotton, groundnut, and maize). Primary ground-truth soil chemistry originates from "
        "N = 909 geo-referenced Soil Health Card (SHC; 0–15 cm; ICAR, 2015) records filtered from 973 digitized SHC cards (972 valid geocoded points reduced to "
        "909 complete non-null observations after GEE raster sampling excluded 63 eastern coastal-fringe records lacking SoilGrids/raster coverage). "
        "These legacy/convenience samples support model-based validation for within-network interpolation (Wadoux et al., 2020). Three separate district-level "
        "WMS SHC cohorts cover cycles 2023–24 (948 samples; GEE window 2023-01-01 to 2024-03-31 encompassing April–June 2023), 2024–25 (952 samples; "
        "2024-01-01 to 2025-03-31 encompassing April–June 2024), and 2025–26 (938 samples; 2025-01-01 to 2026-12-30 encompassing April–June 2025/2026), sharing "
        "only 0, 7, and 161 coordinate–nutrient matches with the N=909 baseline respectively. Explanatory covariates derive from four open GEE sources: "
        "(1) Sentinel-2 L2A reflectance (12 bands, 10 m grid); (2) NASA SRTM 30 m DEM; (3) ECMWF ERA5-Land reanalysis (≈ 9 km, 0–7 cm topsoil proxies); "
        "and (4) ISRIC SoilGrids (250 m, 0–5 cm topsoil texture proxies in g/kg)."
    )

    # 3.1.4 Architecture
    h3_4 = doc.add_heading(level=3)
    r3_4 = h3_4.add_run("3.1.4 Architecture of the System: The Pipeline from Top to Bottom")
    r3_4.font.name = 'Arial'
    r3_4.font.size = Pt(11.5)
    r3_4.font.bold = True
    r3_4.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "The proposed pipeline is organized into four sequential computational stages (Figure 3.1), operating on the validated ground-truth dataset "
        "prepared in the initial digitization phase:\n"
        "• Stage 1 (Satellite and Environmental Covariate Extraction): Bare-soil Sentinel-2 reflectance during the dry pre-sowing window (April–June) "
        "passing dual spectral filtering (NDVI < 0.25 and BSI > 0.05), resampled to 10 m, and sampled alongside SRTM DEM, ERA5-Land, and SoilGrids (39 baseline covariates).\n"
        "• Stage 2 (Feature Engineering and Selection): Derives 6 physical interaction and fold-centered spatial polynomial terms, producing the "
        "45-dimensional SCORPAN feature matrix; performs fold-isolated imputation and scaling, and evaluates feature utility via PCA, ET-RFE, OOF Permutation/SHAP, VIF pruning, and ablation.\n"
        "• Stage 3 (Dual-Head Modelling, Validation and Domain Adaptation): Trains a unified ExtraTreesRegressor (400 trees) and ExtraTreesClassifier (350 trees); "
        "validates under fold-isolated random 5-fold CV, 5-block spatial CV, and temporal out-of-time splits; adapts to new seasons using K=25 anchors, and bounds "
        "uncertainty via zero-leakage historical out-of-fold CQR (N_hist=1,850, q_hat >= 0; Potassium MPIW > 600 triggers lab soil test warning).\n"
        "• Stage 4 (Prediction and Fertilizer Advisory): Converts predicted ICAR fertility classes into ANGRAU STCR commercial fertilizer prescriptions "
        "delivered strictly as parcel-level CSV outputs (Urea, DAP, MOP in kg/acre)."
    )
    add_figure_callout(
        doc,
        "Figure 3.1: High-Level Schematic of the Four-Stage Digital Soil Mapping Pipeline",
        "The diagram displays the end-to-end data progression from digitized Soil Health Cards (N=909) through Stage 1 covariate sampling (39 baseline), "
        "Stage 2 feature engineering (45-D matrix), Stage 3 dual-head Extra-Trees modeling and calibration, to Stage 4 ANGRAU precision fertilizer dosing.",
        img_name="fig_3_1.png"
    )

    # 3.1.5 Ground-Truth Digitization
    h3_5 = doc.add_heading(level=3)
    r3_5 = h3_5.add_run("3.1.5 Ground-Truth Digitization and the Five-Stage Project Layout")
    r3_5.font.name = 'Arial'
    r3_5.font.size = Pt(11.5)
    r3_5.font.bold = True
    r3_5.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "The four computational stages operate on laboratory values parsed from physical Soil Health Cards. In the preparatory stage "
        "(01_OCR_Raw_Data), 973 bilingual Soil Health Cards are scanned, cleaned via OpenCV adaptive thresholding, parsed by EasyOCR, "
        "and screened by physical range checks (972 valid geocoded records; N = 909 complete non-null SCORPAN points after GEE coastal raster masking). "
        "Transcription quality relies on domain range filtering rather than a manual EasyOCR CER/WER benchmark against raw card scans. "
        "The remaining four repository folders (02_Satellite_Covariates, 03_Feature_Engineering, 04_Model_Validation, and 05_Production_Models) map directly to Stages 1–4."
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
        "Sentinel-2 Level-2A surface reflectance provides 12 spectral bands (Table 3.1). All 20m and 60m bands are resampled via bilinear "
        "interpolation to an effective processing resolution of 10m, matching the native visible and NIR bands (B2, B3, B4, B8)."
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

    doc.add_paragraph(
        "Why bare soil, and how it is obtained: Imagery is restricted to the pre-sowing window (1 April to 30 June) when crop fields are ploughed and exposed. "
        "To eliminate late-rabi stubble and summer weeds, every cloud-free observation is required to pass a dual spectral condition: NDVI must be below 0.25 "
        "(non-green) and BSI must be above 0.05 (mineral soil dominance). The composite reflectance ρ_b is the per-band temporal median over all retained observations:\n"
        "    ρ_b(t) = DN_b(t) / 10000;    M(t) = 1  if [bit10(QA)=0  and  bit11(QA)=0  and  NDVI(t) < 0.25  and  BSI(t) > 0.05],  else 0    ... (3.1)\n"
        "    ρ_b = median over t { ρ_b(t) : M(t) = 1 },   b ∈ {B1, …, B12}    ... (3.2)"
    )
    add_figure_callout(
        doc,
        "Figure 3.2: Bare-Soil Compositing and Covariate Extraction (Stage 1)",
        "The top row depicts the Sentinel-2 seasonal filtering, cloud masking, dual bare-soil spectral filtering (NDVI < 0.25, BSI > 0.05), and temporal median compositing. "
        "The bottom row illustrates sampling of SRTM DEM (7 geomorphometry), ERA5-Land (7 climate), and SoilGrids (3 texture) rasters at the 909 sample coordinates to assemble 39 baseline covariates.",
        img_name="fig_3_2.png"
    )

    # Algorithm 1
    p_alg1 = doc.add_paragraph()
    r_alg1 = p_alg1.add_run("Algorithm 1: Bare-Soil Composite and Covariate Extraction")
    r_alg1.bold = True
    r_alg1.font.size = Pt(10)

    alg1_text = (
        "Input: sample points P = {(lat, lon)}, window [1 Apr, 30 Jun], cloud-cover limit 25%, τ_NDVI = 0.25, τ_BSI = 0.05\n"
        "Output: base covariate table X_base (|P| × 39)\n"
        " 1: C ← Sentinel2_L2A.FilterDate(window).Filter(cloud_cover < 25%)\n"
        " 2: for each image s in C do\n"
        " 3:     s ← MaskCloudAndCirrus(s, QA);   s ← s / 10000\n"
        " 4:     compute NDVI(s) and BSI(s) via Eqs. (3.3) and (3.4)\n"
        " 5:     s' ← pixels of s with NDVI < τ_NDVI and BSI > τ_BSI   ▹ Dual bare-soil spectral mask, Eq. (3.1)\n"
        " 6: end for\n"
        " 7: ρ ← PerBandMedian({s'})                                          ▹ 12-band resampled 10m bare-soil composite, Eq. (3.2)\n"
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
        "The 39 baseline covariates are expanded through domain-specific physical formulations into a 45-dimensional SCORPAN feature matrix (Table 3.2):\n"
        "• Spectral Indices (8 features):\n"
        "    NDVI = (B8 − B4) / (B8 + B4)    ... (3.3)\n"
        "    BSI = [(B11 + B4) − (B8 + B2)] / [(B11 + B4) + (B8 + B2) + ε]    ... (3.4)\n"
        "    NDRE = (B8 − B5) / (B8 + B5)    ... (3.5)\n"
        "    EVI = 2.5 · (B8 − B4) / (B8 + 6.0·B4 − 7.5·B2 + 1.0)    ... (3.6)\n"
        "    SAVI = 1.5 · (B8 − B4) / (B8 + B4 + 0.5)    ... (3.7)\n"
        "    Clay_Ratio = B11 / (B12 + ε);    OC_Index = (B5 − B6) / (B4 + B8 + ε)    ... (3.8)\n"
        "    Cumulative_NDVI = Σ_{i} NDVI_i    ... (3.9)\n"
        "• Geomorphometry & Topographic Wetness Index Proxy (7 features):\n"
        "    Aspect_Sin = sin θ;   Aspect_Cos = cos θ;   Curvature = −∇²E    ... (3.10)\n"
        "    Proxy TWI = ln [ ( Ẽ + 1 ) / tan β ],    Ẽ = min[ 1.0,  Elevation / 1000 ]    ... (3.11)\n"
        "• Atmospheric & Climate Reanalysis (7 features):\n"
        "    VPD = 0.6108 · exp[ 17.27 T / (T + 237.3) ] − 0.6108 · exp[ 17.27 T_d / (T_d + 237.3) ]    ... (3.12)\n"
        "    PET = 0.0023 · R_s · (T + 17.8) · √|T − T_d|;    Aridity = P_mm / (30 · PET + 0.001)    ... (3.13)\n"
        "• Physical Domain Interactions & Spatial Trend Polynomials (6 features):\n"
        "    Clay×Moisture = Clay · Soil_Moisture;   Temp×VPD = Soil_Temp_K · VPD;   BSI/NDVI = BSI / ( |NDVI| + 0.05 )    ... (3.14)\n"
        "    Lat² = (φ − 14.6642)²;   Lon² = (λ − 79.7775)²;   Lat×Lon = (φ − 14.6642) · (λ − 79.7775)    ... (3.15)"
    )
    add_figure_callout(
        doc,
        "Figure 3.3: Assembly of the 45-Dimensional SCORPAN Feature Matrix (Stage 2)",
        "The diagram shows the synthesis of 39 baseline covariates (12 bands, 8 indices, 7 geomorphometry, 7 climate, 5 texture/space) with 6 engineered terms "
        "(3 physical domain interactions and 3 centered spatial polynomials), assembling the complete 909 × 45 feature matrix.",
        img_name="fig_3_3.png"
    )

    # Table 3.2
    p_t2 = doc.add_paragraph()
    r_t2 = p_t2.add_run("Table 3.2: Complete Catalog of the 45 SCORPAN Features")
    r_t2.bold = True
    r_t2.font.size = Pt(10.5)

    table2_data = [
        ("Covariate Category", "Count", "Variable Identifiers / Symbols", "Pedological & Biophysical Rationale"),
        ("1. Sentinel-2 Bands", "12", "B1–B9, B8A, B11, B12", "Direct optical and shortwave-infrared surface reflectance"),
        ("2. Spectral Indices", "8", "NDVI, NDRE, EVI, SAVI, Cumulative_NDVI, BSI, Clay_Ratio, OC_Index", "Vegetation vigour, bare soil albedo, clay and carbon absorption"),
        ("3. Geomorphometry", "7", "Elevation_m, Slope_deg, Hillshade, Proxy_TWI, Terrain_Curvature, Aspect_Sin, Aspect_Cos", "Topographic accumulation, illumination, drainage"),
        ("4. Climate Reanalysis", "7", "Soil_Moisture_0_7cm, Soil_Temp_0_7cm_K, LST_K, Precipitation_Mean_m, PET_mm, Aridity_Index, VPD_kpa", "Thermodynamic soil moisture, weathering, evaporative demand"),
        ("5. Texture and Space", "5", "Clay_Fraction_g_kg, Sand_Fraction_g_kg, Silt_Fraction_g_kg, Latitude, Longitude", "Mineral matrix, cation exchange capacity, geographic position"),
        ("6. Physical Interactions", "3", "Clay_x_Moisture, Temp_x_VPD, BSI_div_NDVI", "Coupled hydrological and atmospheric evaporative demand"),
        ("7. Spatial Trend", "3", "Spatial_Lat2, Spatial_Lon2, Spatial_Lat_Lon", "Centered macro-scale geographic trend surfaces (14.6642° N, 79.7775° E)")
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

    doc.add_paragraph(
        "Fold-Isolated Preprocessing Protocol: In all cross-validation procedures, spatial trend centering, MedianImputer, and StandardScaler are fitted strictly "
        "on the training partition of each fold and transformed on validation data:\n"
        "    x' = ( x − μ_train ) / σ_train    ... (3.16)\n"
        "    y_trans = ln(1 + y);     ŷ = max( 0,  exp( ŷ_trans ) − 1 )    ... (3.17)"
    )

    # Algorithm 2
    p_alg2 = doc.add_paragraph()
    r_alg2 = p_alg2.add_run("Algorithm 2: Feature Construction and Fold-Isolated Preprocessing")
    r_alg2.bold = True
    r_alg2.font.size = Pt(10)

    alg2_text = (
        "Input: X_base (n × 39), training indices 𝒯, evaluation indices ℰ\n"
        "Output: Scaled feature matrices X_𝒯 and X_ℰ (n × 45), fitted centroid, Imputer, Scaler\n"
        " 1: for each row x in X_base do\n"
        " 2:     compute Aspect_Sin and Aspect_Cos                                 ▹ Eq. (3.10)\n"
        " 3:     compute Clay×Moisture, Temp×VPD, BSI/NDVI                         ▹ Eq. (3.14)\n"
        " 4: end for\n"
        " 5: (φ̄_T, λ̄_T) ← mean(Latitude, Longitude) on X[𝒯] only                 ▹ fold-isolated centroid\n"
        " 6: compute Lat², Lon², Lat×Lon relative to (φ̄_T, λ̄_T)                  ▹ Eq. (3.15)\n"
        " 7: assert column count = 45   (12 + 8 + 7 + 7 + 5 + 3 + 3)\n"
        " 8: Imputer ← MedianImputer.fit(X[𝒯]);   X ← Imputer.transform(X)\n"
        " 9: Scaler ← ZScoreScaler.fit(X[𝒯]);   X ← Scaler.transform(X)          ▹ Eq. (3.16)\n"
        "10: for nutrient j ∈ {P, K} do  y_j ← ln(1 + y_j)                         ▹ Eq. (3.17)\n"
        "11: return X[𝒯], X[ℰ], (φ̄_T, λ̄_T), Imputer, Scaler"
    )
    add_code_block(doc, alg2_text)

    # 3.2.3 Stage 2 continued
    h3_mod2b = doc.add_heading(level=3)
    r_mod2b = h3_mod2b.add_run("3.2.3 Stage 2 (continued): Feature Selection and Incremental Ablation")
    r_mod2b.font.name = 'Arial'
    r_mod2b.font.size = Pt(11.5)
    r_mod2b.font.bold = True
    r_mod2b.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "Under fold-isolated preprocessing 5-fold CV using the unified ExtraTreesRegressor (400 trees, depth 16), two evaluation protocols run inside training folds: "
        "(1) a 6-tier incremental ablation (12->20->27->34->39->45: N reaches 0.5978, P 0.2958, K 0.6863, OC 0.2936); and (2) three-paradigm comparison against 95% PCA "
        "(15.8 comps), ET-MDI ∩ ET-RFE consensus subsets (OOF permutation / TreeSHAP), and in-fold VIF <= 5 collinearity pruning (~20 orthogonal features; Bandak et al., 2026)."
    )
    add_figure_callout(
        doc,
        "Figure 3.4: Feature Selection and Incremental Ablation Workflow",
        "The diagram depicts the three-paradigm feature comparison and six-tier incremental ablation using unified 400-tree ExtraTreesRegressor.",
        img_name="fig_3_4.png"
    )

    # Algorithm 3
    p_alg3 = doc.add_paragraph()
    r_alg3 = p_alg3.add_run("Algorithm 3: In-Fold Feature Selection and Incremental Ablation")
    r_alg3.bold = True
    r_alg3.font.size = Pt(10)

    alg3_text = (
        "Input: unscaled X_raw (n × 45), targets y_j, F = 5 folds, K_top = 10\n"
        "Output: per-fold rankings, ablation table, VIF pruning benchmark, comparison of paradigms\n"
        " 1: for fold f = 1 to 5 do (𝒯_f training, 𝒱_f validation; seed 42)\n"
        " 2:     fit spatial centroid, Imputer_f, Scaler_f strictly on X_raw[𝒯_f]; transform X_tr, X_val\n"
        " 3:     for each target j ∈ {N, P, K, OC} do\n"
        " 4:         y ← ln(1 + y_j[𝒯_f]) if j ∈ {P, K} else y_j[𝒯_f]\n"
        " 5:         ET ← ExtraTreesRegressor(400 trees, depth 16, min leaf 2, max feat 0.65).fit(X_tr, y)\n"
        " 6:         imp ← ET.ImpurityImportance;  attr ← OOF_Permutation_or_TreeSHAP(ET, X_val)\n"
        " 7:         rank ← RFE(ExtraTreesRegressor(400 trees, depth 16), step=3).fit(X_tr, y)\n"
        " 8:         S_f ← Top(imp, K_top) ∩ Top(rank, K_top);  P_f ← Prune(X_tr; |r| ≤ 0.85, VIF ≤ 5)\n"
        " 9:         evaluate 6 ablation tiers, X_pca (95%), X_all[S_f] and X_all[P_f] on 𝒱_f\n"
        "10:     end for\n"
        "11: end for\n"
        "12: return aggregated rankings, ablation tables, VIF pruning benchmark and paradigm comparison"
    )
    add_code_block(doc, alg3_text)

    # 3.2.4 Stage 3
    h3_mod3 = doc.add_heading(level=3)
    r_mod3 = h3_mod3.add_run("3.2.4 Stage 3: Dual-Head Machine Learning Architecture")
    r_mod3.font.name = 'Arial'
    r_mod3.font.size = Pt(11.5)
    r_mod3.font.bold = True
    r_mod3.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "The system trains two complementary heads on the fold-isolated 45-feature pipeline: Head A (ExtraTreesRegressor, 400 trees, depth 16) for continuous nutrient estimation, "
        "and Head B (ExtraTreesClassifier, 350 trees, depth 14, class_weight='balanced') for stationary within-network ICAR fertility classification (Table 3.3). "
        "When calibrated for non-stationary cross-season domain shift via K=25 anchors, classes derive from ICAR(ŷ_cal). Nested GridSearchCV verifies hyperparameters via "
        "3-Fold Random Shuffled CV (seed=42, scoring r2 / accuracy; random rather than spatial-block CV)."
    )
    add_figure_callout(
        doc,
        "Figure 3.5: Dual-Head Machine Learning Architecture (Stage 3)",
        "The diagram shows the 45-D feature matrix feeding into Head A (continuous ExtraTreesRegressor with log target transforms and inverse clipping) "
        "and Head B (ExtraTreesClassifier outputting ICAR fertility tiers with calibrated confidence scores).",
        img_name="fig_3_5.png"
    )

    doc.add_paragraph(
        "    tier(v) = 0 (Low) if v < L;   1 (Medium) if L ≤ v ≤ H;   2 (High) if v > H    ... (3.18)"
    )

    # Table 3.3
    p_t3 = doc.add_paragraph()
    r_t3 = p_t3.add_run("Table 3.3: Statutory ICAR Soil Fertility Classification Scales")
    r_t3.bold = True
    r_t3.font.size = Pt(10.5)

    table3_data = [
        ("Soil Nutrient Target", "Low Tier (0)", "Medium Tier (1)", "High Tier (2)", "Statutory Reference"),
        ("Available Nitrogen (N)", "< 280 kg/ha", "280 – 560 kg/ha", "> 560 kg/ha", "ICAR Soil Testing Manual"),
        ("Available Phosphorus (P)", "< 10 kg/ha", "10 – 25 kg/ha", "> 25 kg/ha", "ICAR Soil Testing Manual"),
        ("Available Potassium (K)", "< 140 kg/ha", "140 – 280 kg/ha", "> 280 kg/ha", "ICAR Soil Testing Manual"),
        ("Soil Organic Carbon (OC)", "< 0.50 %", "0.50 – 0.75 %", "> 0.75 %", "ICAR Soil Testing Manual")
    ]
    t3 = doc.add_table(rows=len(table3_data), cols=5)
    t3.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t3)
    for r_idx, row in enumerate(table3_data):
        for c_idx, val in enumerate(row):
            cell = t3.cell(r_idx, c_idx)
            cell.text = val
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 or c_idx == 4 else WD_ALIGN_PARAGRAPH.CENTER
            p.runs[0].font.size = Pt(9)
            p.runs[0].font.name = 'Times New Roman'
            if r_idx == 0:
                set_cell_background(cell, "1B4F72")
                p.runs[0].font.bold = True
                p.runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            elif r_idx % 2 == 1:
                set_cell_background(cell, "F2F4F4")

    doc.add_paragraph(
        "Continuous Regression Head (Head A): The continuous predictor is formulated as an optimized Extra-Trees Regressor (350–400 trees, max_depth=16, "
        "min_samples_leaf=2, max_features=0.65). Extremely randomized split points minimize prediction variance on the 45 correlated satellite covariates:\n"
        "    ŷ(x) = (1 / B) · Σ_{b=1..B} T_b(x)    ... (3.19)\n"
        "Classification Head (Head B): A dedicated Extra-Trees Classifier (300–350 trees, max_depth=14) estimates class posterior probabilities and prediction confidence:\n"
        "    P(c | x) = (1 / M) · Σ_{m=1..M} P_m(c | x)    ... (3.20)\n"
        "    Confidence (%) = max_c P(c | x) · 100    ... (3.21)"
    )

    # Algorithm 4
    p_alg4 = doc.add_paragraph()
    r_alg4 = p_alg4.add_run("Algorithm 4: Dual-Head Training with Fold-Isolated Preprocessing 5-Fold Validation")
    r_alg4.bold = True
    r_alg4.font.size = Pt(10)

    alg4_text = (
        "Input: unscaled feature matrix X_raw (n × 45), targets y_j for j ∈ {N, P, K, OC}, tier labels c_j = tier(y_j), folds F = 5\n"
        "Output: out-of-fold predictions, unified regressors (400 trees) & classifiers (350 trees), production origin, imputer, scaler\n"
        " 1: partition the sample indices at random into F = 5 folds 𝒱₁ … 𝒱₅ (seed 42)\n"
        " 2: for f = 1 to 5 do, with training indices 𝒯_f = all indices except 𝒱_f\n"
        " 3:     (φ̄_f, λ̄_f) ← mean(Latitude, Longitude) on 𝒯_f; construct Spatial_Lat2, Spatial_Lon2, Spatial_Lat_Lon\n"
        " 4:     Imputer_f ← MedianImputer.fit(X_raw[𝒯_f]);   Scaler_f ← ZScoreScaler.fit(Imputer_f.transform(X_raw[𝒯_f]))\n"
        " 5:     for each target j ∈ {N, P, K, OC} do\n"
        " 6:         y' ← ln(1 + y_j[𝒯_f]) if j ∈ {P, K} else y_j[𝒯_f]\n"
        " 7:         REG ← ExtraTreesRegressor(400 trees, depth 16, min leaf 2, max features 0.65).fit(X_tr, y')\n"
        " 8:         ŷ[𝒱_f, j] ← REG.predict(X_val);   if j ∈ {P, K} then ŷ ← max(0, exp(ŷ) − 1)\n"
        " 9:         CLF ← ExtraTreesClassifier(350 trees, depth 14, min leaf 2, max features 0.65, balanced).fit(X_tr, c_j[𝒯_f])\n"
        "10:         ĉ[𝒱_f, j] ← CLF.predict(X_val)\n"
        "11:     end for\n"
        "12: end for\n"
        "13: compute R², Adjusted R², r, RMSE, MAE, RPD, RPIQ, CCC, ICAR accuracy, Safe-Tier agreement and tolerance\n"
        "14: refit production origin (14.664191° N, 79.777472° E), imputer, scaler, REG (400 trees), and CLF (350 trees) on all 909 samples\n"
        "15: return models and validation metrics"
    )
    add_code_block(doc, alg4_text)

    # 3.2.5 Stage 3 continued
    h3_mod3b = doc.add_heading(level=3)
    r_mod3b = h3_mod3b.add_run("3.2.5 Stage 3 (continued): Multi-Level Validation Framework")
    r_mod3b.font.name = 'Arial'
    r_mod3b.font.size = Pt(11.5)
    r_mod3b.font.bold = True
    r_mod3b.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "To guard against spatial autocorrelation leakage (Tobler's First Law of Geography), validation proceeds across three tiers: "
        "(1) Level 1 (Fold-Isolated Random 5-Fold CV) for within-network interpolation; (2) Level 2 (Spatial-Block CV) holding out 5 K-Means clusters "
        "(min boundary distance 3.231 km; centroids 24.69–112.94 km) alongside coordinate ablation, Moran's I, and paired t-tests (df=4, directional p > 0.05); "
        "and (3) Level 3 (Temporal Validation) training on 2023–25 (N=1,900) and testing on 2025–26 (N=938) with a train-only Tukey fence (404.0 kg/ha) "
        "treating one anomalous nitrogen record (1796.0 kg/ha)."
    )
    add_figure_callout(
        doc,
        "Figure 3.6: Three-Level Validation Framework (Stage 3)",
        "The diagram outlines the progression from Level 1 random 5-fold CV, Level 2 spatial-block CV (K-Means sectors), to Level 3 temporal "
        "cross-year testing, along with the complete pedometric evaluation metric suite.",
        img_name="fig_3_6.png"
    )

    doc.add_paragraph(
        "    RMSE = √[ (1/n) Σ ( y_i − ŷ_i )² ];     MAE = (1/n) Σ | y_i − ŷ_i |    ... (3.22)\n"
        "    R² = 1 − Σ ( y_i − ŷ_i )² / Σ ( y_i − ȳ )²    ... (3.23)\n"
        "    MBE = (1/n) Σ ( ŷ_i − y_i );   RPD = SD(y) / RMSE;   RPIQ = IQR(y) / RMSE    ... (3.24)\n"
        "    CCC = 2 r σ_y σ_ŷ / [ σ_y² + σ_ŷ² + (μ_y − μ_ŷ)² ]    ... (3.25)\n"
        "    Safe-Tier (%) = 100 · (1/n) Σ 1[ | ĉ_i − c_i | ≤ 1 ]    ... (3.26)"
    )

    # Algorithm 5
    p_alg5 = doc.add_paragraph()
    r_alg5 = p_alg5.add_run("Algorithm 5: Spatial-Block and Temporal Validation")
    r_alg5.bold = True
    r_alg5.font.size = Pt(10)

    alg5_text = (
        "Input: coordinates, X (n × 45), cycle datasets D_2023-24, D_2024-25, D_2025-26\n"
        "Output: spatial-block metrics, coordinate ablation, Moran's I, paired t-tests, out-of-time metrics\n"
        " 1: g ← KMeans(K = 5).fit_predict(lat, lon)                 ▹ 5 blocks (min boundary sep. 3.231 km)\n"
        " 2: for each fold (train, test) of GroupKFold(5, groups = g) do\n"
        " 3:     run fold-isolated Algorithm 4 on 45-feature and 40-physical-only sets\n"
        " 4: end for;  compute Moran's I (k = 8) & paired t-tests (df = 4) vs RF, Ridge, PLSR\n"
        " 5: cols ← 39 mutual cross-cycle features;  D_train ← D_2023-24 ∪ D_2024-25;  D_test ← D_2025-26\n"
        " 6: F_train ← Q₃ + 3·IQR of N in D_train (404.0 kg/ha);  y_N[D_test] ← min(y_N[D_test], F_train)\n"
        " 7: fit spatial centering, imputer and scaler strictly on D_train\n"
        " 8: for each target j and model m ∈ {ExtraTrees, RandomForest, Ridge, PLSR} do\n"
        " 9:     fit m on D_train (ln(1+y) for P, K);  predict D_test;  invert log & clip at 0\n"
        "10:     record R², r, RMSE, MAE, RPD, MBE\n"
        "11: end for\n"
        "12: return metrics"
    )
    add_code_block(doc, alg5_text)

    # 3.2.6 Few-Shot Calibration
    h3_mod3c = doc.add_heading(level=3)
    r_mod3c = h3_mod3c.add_run("3.2.6 Stage 3 (continued): Few-Shot Seasonal Calibration")
    r_mod3c.font.name = 'Arial'
    r_mod3c.font.size = Pt(11.5)
    r_mod3c.font.bold = True
    r_mod3c.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "Inter-annual variations in monsoon onset and soil moisture induce domain shift across agricultural seasons. The pipeline corrects "
        "seasonal bias via Few-Shot Calibration: a batch of K=25 anchor samples is tested in the laboratory, and their mean prediction "
        "residual Δ is added to all base predictions across the district (reducing ExtraTrees 2025–26 RMSE by 0.3% N, 0.6% P, 7.9% K, and 19.7% OC):\n"
        "    Δ = (1 / K) · Σ_{i=1..K} ( y_i,true − ŷ_i,base )    ... (3.27)\n"
        "    ŷ_calibrated = max( 0,  ŷ_base + Δ )    ... (3.28)"
    )
    add_figure_callout(
        doc,
        "Figure 3.7: Few-Shot Seasonal Calibration Workflow",
        "Step 1 estimates seasonal offset Δ from K=25 anchors using the pre-trained frozen model. Step 2 applies Δ across remaining parcels.",
        img_name="fig_3_7.png"
    )

    # Algorithm 6
    p_alg6 = doc.add_paragraph()
    r_alg6 = p_alg6.add_run("Algorithm 6: Few-Shot Seasonal Calibration and Inference")
    r_alg6.bold = True
    r_alg6.font.size = Pt(10)

    alg6_text = (
        "Input: trained models 𝓜, new-season samples with features and base predictions ŷ_base, K = 25\n"
        "Output: calibrated predictions ŷ_cal, tiers and benchmark metrics\n"
        " 1: A ← RandomSample(new-season samples, K = 25, seed 42);  E ← remaining samples (913 in 2025–26)\n"
        " 2: for each target j ∈ {N, P, K, OC} do\n"
        " 3:     Δ_j ← mean( y_true[A] − ŷ_base[A] )                                    ▹ Eq. (3.27)\n"
        " 4:     ŷ_cal[E] ← max( 0, ŷ_base[E] + Δ_j )                                  ▹ Eq. (3.28)\n"
        " 5:     compare R², RMSE and MAE of ŷ_base[E] and ŷ_cal[E] with y_true[E]\n"
        " 6:     tier_j ← ICAR(ŷ_cal[E]) using Table 3.3;  conf_j from Eq. (3.21)\n"
        " 7: end for\n"
        " 8: return ŷ_cal, tier, conf"
    )
    add_code_block(doc, alg6_text)

    # 3.2.7 CQR Uncertainty
    h3_mod3d = doc.add_heading(level=3)
    r_mod3d = h3_mod3d.add_run("3.2.7 Stage 3 (continued): Zero-Leakage Historical OOF Conformalized Quantile Regression")
    r_mod3d.font.name = 'Arial'
    r_mod3d.font.size = Pt(11.5)
    r_mod3d.font.bold = True
    r_mod3d.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "The system computes uncertainty intervals via zero-leakage Conformalized Quantile Regression (CQR; Romano et al., 2019) directly across "
        "all 400 fitted trees of the unified ExtraTreesRegressor. Non-conformity scores E_i are evaluated exclusively on historical cross-cycle out-of-fold "
        "post-Δ residuals (2023–24 <-> 2024–25, N_hist = 1,850, zero 2025–26 split leakage), and q̂ is clamped >= 0 before evaluating all N_test = 913 "
        "remaining 2025–26 samples (achieving full coverage for P 99.67% and OC 96.93%/98.25%, while N 76.23%/84.99% and K 63.31%/73.82% under-cover "
        "because 2025–26 variance exceeds 2023–25 variance; Potassium MPIW > 600 kg/ha triggers 'Laboratory soil test recommended'):\n"
        "    E_i = max( q_lo(x_i) − y_i ,  y_i − q_hi(x_i) )    ... (3.29)\n"
        "    q̂ = max(0, quantile of {E_i} at level ceil[(1 − α)(n + 1)] / n);     Interval = [ max(0, q_lo − q̂) ,  q_hi + q̂ ]    ... (3.30)"
    )
    add_figure_callout(
        doc,
        "Figure 3.8: Unified Extra-Trees Ensemble with Historical OOF Conformal Calibration (CQR)",
        "Displays unified 400-tree ExtraTrees quantiles, zero-leakage historical OOF CQR (N_hist=1,850, q_hat >= 0), and evaluation on N=913 remaining test samples.",
        img_name="fig_3_8.png"
    )

    # Algorithm 7
    p_alg7 = doc.add_paragraph()
    r_alg7 = p_alg7.add_run("Algorithm 7: Zero-Leakage Historical OOF Post-Δ Conformalized Quantile Regression")
    r_alg7.bold = True
    r_alg7.font.size = Pt(10)

    alg7_text = (
        "Input: historical cycles D_2023-24, D_2024-25, remaining 2025–26 test set (n = 913), shifts Δ_j, nominal levels 90% and 95%\n"
        "Output: calibrated intervals, PICP, MPIW, and advisory guardrail flag\n"
        " 1: for each target j ∈ {N, P, K, OC} do\n"
        " 2:     for (D_tr, D_va) ∈ {(D_23-24, D_24-25), (D_24-25, D_23-24)} do\n"
        " 3:         fit spatial centering, imputer, scaler & ExtraTrees(400 trees, depth 16) on D_tr\n"
        " 4:         collect per-tree quantiles on D_va; invert ln(1+y) for P, K; apply historical anchor shift Δ_c\n"
        " 5:         collect post-Δ OOF residuals E_i = max(q_lo − y_i, y_i − q_hi)  ▹ pooled N_hist = 1,850\n"
        " 6:     end for\n"
        " 7:     q̂ ← max(0, quantile of pooled historical E at level ceil[(1 − α)(n + 1)] / n)  ▹ Eq. (3.30)\n"
        " 8:     fit unified 400-tree ExtraTrees on full 2023–25; shift test quantiles by Δ_j\n"
        " 9:     interval ← [ max(0, q_lo − q̂), q_hi + q̂ ] on N = 913 test points; compute PICP & MPIW\n"
        "10:     if j = K and MPIW_90% > 600 kg/ha then flag 'Laboratory soil test recommended'\n"
        "11: end for\n"
        "12: return intervals, PICP, MPIW, flag"
    )
    add_code_block(doc, alg7_text)

    # 3.2.8 Stage 4 Advisory Engine
    h3_mod4 = doc.add_heading(level=3)
    r_mod4 = h3_mod4.add_run("3.2.8 Stage 4: Prediction and ANGRAU Precision Fertilizer Advisory")
    r_mod4.font.name = 'Arial'
    r_mod4.font.size = Pt(11.5)
    r_mod4.font.bold = True
    r_mod4.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "The advisory engine translates predicted ICAR fertility ratings into commercial fertilizer dosages (parcel-level CSV output only) based on official Soil Test Crop Response (STCR) "
        "guidelines published by Acharya N.G. Ranga Agricultural University (ANGRAU, 2024) and statutory ICAR tier multipliers (ICAR, 2015; Table 3.4): "
        "f = 1.25 for Low (+25%), 1.00 for Medium (100%), and 0.75 for High (−25%)."
    )
    add_figure_callout(
        doc,
        "Figure 3.9: ANGRAU Precision Fertilizer Advisory Engine (Stage 4)",
        "The flow illustrates the translation of predicted ICAR tiers into statutory adjustment factors, crop baseline selection, DAP-first mass balance, "
        "nitrogen crediting (0.18 × DAP), and final commercial fertilizer recommendation in kg per acre.",
        img_name="fig_3_9.png"
    )

    # Table 3.4
    p_t4 = doc.add_paragraph()
    r_t4 = p_t4.add_run("Table 3.4: ANGRAU Baseline Fertilizer Doses Used by the Advisory Engine (kg per acre)")
    r_t4.bold = True
    r_t4.font.size = Pt(10.5)

    table4_data = [
        ("Target Crop", "DAP (kg/acre)", "Urea (kg/acre)", "MOP (kg/acre)", "Agronomic Recommendation Basis"),
        ("Paddy", "55", "from N = 50 kg/acre, after deducting N from DAP", "from K₂O = 16 kg/acre (÷ 0.60)", "Coupled mass balance (50:25:16 kg/acre)"),
        ("Groundnut", "45", "15", "25", "Direct commercial doses"),
        ("Other Crops", "50", "45", "20", "Direct commercial doses")
    ]
    t4 = doc.add_table(rows=len(table4_data), cols=5)
    t4.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t4)
    for r_idx, row in enumerate(table4_data):
        for c_idx, val in enumerate(row):
            cell = t4.cell(r_idx, c_idx)
            cell.text = val
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 or c_idx == 4 else WD_ALIGN_PARAGRAPH.CENTER
            p.runs[0].font.size = Pt(9)
            p.runs[0].font.name = 'Times New Roman'
            if r_idx == 0:
                set_cell_background(cell, "1B4F72")
                p.runs[0].font.bold = True
                p.runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            elif r_idx % 2 == 1:
                set_cell_background(cell, "F2F4F4")

    doc.add_paragraph(
        "Coupled Mass Balance Formulation: Commercial fertilizers supply multiple nutrients: Urea (46% N), Di-Ammonium Phosphate / DAP (18% N, 46% P₂O₅), "
        "and Muriate of Potash / MOP (60% K₂O). DAP is calculated first to satisfy the phosphorus requirement; the nitrogen supplied by DAP (18% of DAP mass) "
        "is deducted before Urea is computed. For Paddy, with tier factors f_N, f_P, and f_K, the dosages in kg per acre are:\n"
        "    DAP = 55 · f_P;     N_DAP = 0.18 · DAP    ... (3.31)\n"
        "    Urea = max( 0,  50 · f_N − N_DAP ) / 0.46;     MOP = 16 · f_K / 0.60    ... (3.32)\n"
        "Worked Example: For paddy with N classified Low, P Medium, and K High: f_N = 1.25, f_P = 1.00, f_K = 0.75.\n"
        "    DAP = 55 × 1.00 = 55.0 kg/acre (supplying 0.18 × 55.0 = 9.9 kg N)\n"
        "    Urea = (50 × 1.25 − 9.9) / 0.46 = (62.5 − 9.9) / 0.46 = 114.3 kg/acre\n"
        "    MOP = 16 × 0.75 / 0.60 = 20.0 kg/acre."
    )

    # Algorithm 8
    p_alg8 = doc.add_paragraph()
    r_alg8 = p_alg8.add_run("Algorithm 8: ANGRAU Fertilizer Advisory")
    r_alg8.bold = True
    r_alg8.font.size = Pt(10)

    alg8_text = (
        "Input: crop name, ICAR tiers (t_N, t_P, t_K), baseline Table 3.4\n"
        "Output: Urea, DAP and MOP quantities in kg per acre\n"
        " 1: f(t) ← 1.25 if t = Low;  1.00 if t = Medium;  0.75 if t = High\n"
        " 2: f_N ← f(t_N);   f_P ← f(t_P);   f_K ← f(t_K)\n"
        " 3: if crop = Paddy then\n"
        " 4:     DAP ← 55 · f_P;   N_DAP ← 0.18 · DAP                                    ▹ Eq. (3.31)\n"
        " 5:     Urea ← max(0, 50 · f_N − N_DAP) / 0.46;   MOP ← 16 · f_K / 0.60     ▹ Eq. (3.32)\n"
        " 6: else if crop = Groundnut then   DAP ← 45 · f_P;   Urea ← 15 · f_N;   MOP ← 25 · f_K\n"
        " 7: else   DAP ← 50 · f_P;   Urea ← 45 · f_N;   MOP ← 20 · f_K\n"
        " 8: return (Urea, DAP, MOP) rounded to 0.1 kg            ▹ kg per acre"
    )
    add_code_block(doc, alg8_text)

    # 3.2.9 Multi-Sensor Extensions
    h3_mod5 = doc.add_heading(level=3)
    r_mod5 = h3_mod5.add_run("3.2.9 Planned Multi-Sensor and Micronutrient Extensions")
    r_mod5.font.name = 'Arial'
    r_mod5.font.size = Pt(11.5)
    r_mod5.font.bold = True
    r_mod5.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    doc.add_paragraph(
        "Three planned future enhancements include: (1) Sentinel-1 C-band synthetic-aperture radar (SAR) fusion (VV, VH, VH/VV, and RVI radar vegetation index) "
        "to penetrate cloud cover and crop canopies; (2) Spaceborne hyperspectral imaging (PRISMA, EnMAP) across 240 contiguous narrow bands (400–2500 nm) "
        "to resolve diagnostic soil mineral absorption features; and (3) Extension to secondary nutrients (S, Ca, Mg) and micronutrients (Zn, Fe, B) for full "
        "12-parameter Soil Health Card generation."
    )

    # 3.2.10 Final Model Configuration
    h3_mod6 = doc.add_heading(level=3)
    r_mod6 = h3_mod6.add_run("3.2.10 Final Model Configuration")
    r_mod6.font.name = 'Arial'
    r_mod6.font.size = Pt(11.5)
    r_mod6.font.bold = True
    r_mod6.font.color.rgb = RGBColor(0x21, 0x61, 0x8C)

    # Table 3.5
    p_t5 = doc.add_paragraph()
    r_t5 = p_t5.add_run("Table 3.5: Final Model and Experiment Hyperparameter Configuration")
    r_t5.bold = True
    r_t5.font.size = Pt(10.5)

    table5_data = [
        ("Framework Component", "Hyperparameter / Setting Key", "Empirical Selected Value"),
        ("Extra-Trees Regressor (Head A)", "trees / depth / leaf / features", "400 / 16 / 2 / 0.65 (3-Fold Random GridSearchCV, r2)"),
        ("Extra-Trees Classifier (Head B)", "trees / depth / leaf / weight", "350 / 14 / 2 / balanced (3-Fold Random GridSearchCV, accuracy)"),
        ("Comparison Models (Temporal)", "Extra-Trees / Random Forest / Ridge / PLSR", "400 trees (d=16) / 350 trees (d=12) / RidgeCV / 8 comps"),
        ("Feature Selection", "importance & OOF perm / RFE / ablation", "400 trees (d=16) / step=3 RFE / 400 trees (d=16); VIF<=5 pruning (~20)"),
        ("Feature Selection", "PCA variance / consensus size", "95% (~15.8 comps) / top-10 ET-MDI ∩ top-10 ET-RFE"),
        ("Preprocessing Pipeline", "spatial origin / imputer / scaler / target", "in-fold centroid / median / z-score / ln(1 + y) for P, K"),
        ("Validation Protocol", "random / spatial-block CV", "5 shuffled folds (within-network) / K-Means K = 5 (min sep 3.231 km)"),
        ("Validation Protocol", "temporal split / train-only Tukey fence", "train 2023–25 (1,900), test 2025–26 (938); F_train = 404.0 kg/ha"),
        ("Few-Shot Calibration", "anchor sample batch size K", "25 random (seed 42); evaluation on remaining 913 test parcels"),
        ("CQR Uncertainty Engine", "calibration source / forest", "Historical OOF (2023–25, N_hist=1,850); 400-tree ET quantiles; q_hat >= 0")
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
        "Figure 3.10 synthesizes the four stages into an end-to-end algorithmic decision flowchart, detailing the transition from "
        "raw Soil Health Card digitization and GEE bare-soil ingestion to dual-head inference, domain drift detection, few-shot offset correction, "
        "and ANGRAU fertilizer dosing. Table 3.6 summarizes the mappings between the 8 formal algorithms and their pipeline modules."
    )
    add_figure_callout(
        doc,
        "Figure 3.10: Complete Algorithmic and Data Processing Flowchart of the Proposed Pipeline",
        "The end-to-end decision flowchart traces the computational flow from digitized ground-truth cards (N=909) through Stage 1 satellite extraction, "
        "Stage 2 45-D feature engineering, Stage 3 dual-head Extra-Trees prediction, seasonal domain drift decision branching, to Stage 4 ANGRAU parcel CSV advisory.",
        img_name="fig_3_10.png"
    )

    # Table 3.6
    p_t6 = doc.add_paragraph()
    r_t6 = p_t6.add_run("Table 3.6: Summary of Algorithmic Modules in the Proposed Framework")
    r_t6.bold = True
    r_t6.font.size = Pt(10.5)

    table6_data = [
        ("No.", "Module (Stage)", "Output Artifact", "Key Computational Operations"),
        ("1", "Covariate Extraction (1)", "39 baseline covariates", "Pre-sowing window, QA cloud mask, NDVI < 0.25 & BSI > 0.05 bare-soil filter, median composite"),
        ("2", "Feature Construction (2)", "45-D scaled matrix", "Spectral indices, aspect sin/cos, Proxy TWI, domain interactions, fold-isolated preprocessing"),
        ("3", "Feature Selection (2)", "Rankings, ablation, VIF pruning", "ET-MDI (400 trees), OOF Permutation/SHAP, ET-RFE, 95% PCA, 6-tier ablation, VIF <= 5"),
        ("4", "Dual-Head Training (3)", "Regressors & ICAR classifiers", "Unified Extra-Trees (400/350), ln(1+y) transform, fold-isolated 5-fold cross-validation"),
        ("5", "Spatial & Temporal Validation (3)", "Generalization & spatial diagnostics", "K-Means (K=5) sectors, Moran's I, paired t-tests (df=4), train-only Tukey fence, 2025–26 test"),
        ("6", "Few-Shot Calibration (3)", "Calibrated predictions & tiers", "Mean residual offset Delta from K = 25 seasonal anchors, clip at zero"),
        ("7", "CQR Uncertainty Engine (3)", "90% and 95% prediction intervals", "400-tree ExtraTrees quantiles, post-Delta shift, historical OOF q_hat >= 0, PICP/MPIW"),
        ("8", "Advisory Engine (4)", "Urea, DAP, MOP (kg/acre CSV)", "ICAR tier factors (+25%, 0%, -25%), DAP-first mass balance (Paddy), baselines (others)")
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
        "This chapter described the proposed methodology from top to bottom. On the validated ground truth of 909 Soil Health Cards (Section 3.1.5), "
        "a bare-soil composite and terrain, climate and soil-texture layers are collected for every soil-test location (Stage 1); "
        "45 physically meaningful features are engineered, standardized via fold-isolated pipelines, and screened (Stage 2); a unified dual-head Extra-Trees model "
        "provides exact nutrient values and fertility classes, validated at three levels, adapted to a new season with K=25 anchors, and equipped with zero-leakage historical OOF CQR "
        "prediction intervals (Stage 3); and predicted classes convert into parcel-level CSV fertilizer prescriptions in kg per acre (Stage 4). "
        "Key references cited in this chapter include Bandak et al. (2026, Scientific Reports 16(1), https://doi.org/10.1038/s41598-026-59967-w), "
        "Wadoux et al. (2020), Roberts et al. (2017), Romano et al. (2019), ANGRAU (2024), and ICAR (2015). "
        "The next chapter describes the experimental setup used to implement and evaluate the methodology."
    )

    doc.save(str(output_path))
    print(f"Successfully generated: {output_path}")

if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent
    build_chapter_3(base_dir / "Chapter3_Methodology_Final.docx")
