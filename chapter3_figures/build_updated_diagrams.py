#!/usr/bin/env python3
"""
Regenerates updated Chapter 3 vector-style schematic PNGs (300 DPI, 2250 px wide):
  - fig_3_1.png  (Removes project nickname; reflects fold centering + historical OOF CQR)
  - fig_3_4.png  (Fold-isolated preprocessing + ExtraTrees MDI/RFE + OOF Permutation)
  - fig_3_8.png  (Unified ExtraTrees 400-tree quantiles + Historical OOF CQR, no 20/80 test split)
  - fig_3_9.png  (Fixes Table 3.4 -> Table 3.13 reference)
  - fig_3_10.png (Removes project nickname + fixes Stage 1 box line wrapping & horizontal padding)
"""

from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch

OUT_DIR = Path(__file__).resolve().parent


def draw_box(ax, cx, cy, w, h, fc='#EBF5FB', ec='#1B4F72', lw=1.6, radius=0.018):
    box = FancyBboxPatch(
        (cx - w / 2.0, cy - h / 2.0), w, h,
        boxstyle=f"round,pad=0.0,rounding_size={radius}",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3
    )
    ax.add_patch(box)
    return box


def draw_arrow(ax, x1, y1, x2, y2, color='#34495E', lw=2.0, head_width=0.018):
    ax.annotate(
        '', xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle='-|>,head_width=0.4,head_length=0.6', color=color, lw=lw),
        zorder=2
    )


def make_fig_3_1():
    fig, ax = plt.subplots(figsize=(7.5, 10.1), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    fig.patch.set_facecolor('white')

    ax.text(0.5, 0.965, "Four-Stage Digital Soil Mapping Pipeline",
            ha='center', va='center', fontsize=12.5, fontweight='bold', color='#1B4F72', fontfamily='Arial')

    # Ground-truth prep header
    draw_box(ax, 0.5, 0.905, 0.86, 0.068, fc='#EAECEE', ec='#5D6D7E', lw=1.5, radius=0.012)
    ax.text(0.5, 0.922, "Ground-Truth Digitization (repository stage 1: 01_OCR_Raw_Data)",
            ha='center', va='center', fontsize=9.0, fontweight='bold', color='#2C3E50', zorder=4)
    ax.text(0.5, 0.888, "909 validated Soil Health Cards -> geo-referenced table of N, P, K and OC",
            ha='center', va='center', fontsize=7.8, color='#34495E', zorder=4)

    draw_arrow(ax, 0.5, 0.870, 0.5, 0.835, '#34495E')
    ax.text(0.515, 0.853, "validated ground truth (N = 909)", ha='left', va='center', fontsize=7.2, color='#555555', style='italic')

    stages = [
        (0.745, '#E8F6F3', '#117864', "Satellite and Environmental Covariate Extraction", "STAGE\n1",
         [("Pre-sowing images\n(Apr-Jun, cloud < 25%)", 0.34),
          ("Cloud & bare-soil masks,\nmedian composite, 10 m", 0.56),
          ("Terrain, climate & soil\ntexture sampled at points", 0.78)],
         "Input: latitude and longitude of soil-test points, with laboratory N, P, K and OC",
         "39 baseline covariates"),
        (0.545, '#FEF5E7', '#B9770E', "Feature Engineering and Selection", "STAGE\n2",
         [("39 baseline + 6 engineered\nterms = 45 features", 0.34),
          ("Median imputation, fold\ncentering, z-score, ln(1+y)", 0.56),
          ("PCA, ET importance, RFE,\nvIF & ablation tests", 0.78)],
         "Input: raw band values and environmental layers",
         "45-feature matrix (909 x 45)"),
        (0.345, '#EBF5FB', '#1B4F72', "Dual-Head Modelling, Validation & Domain Adaptation", "STAGE\n3",
         [("Dual-head Extra-Trees:\nregressor + ICAR classifier", 0.34),
          ("Random, spatial-block &\ntemporal validation", 0.56),
          ("25-anchor seasonal offset\n+ historical OOF CQR", 0.78)],
         "Input: 45-feature SCORPAN matrix",
         "calibrated values, tiers and intervals"),
        (0.145, '#FDEDEC', '#922B21', "Prediction and Fertilizer Advisory", "STAGE\n4",
         [("Predicted ICAR tier\nper nutrient (Low/Med/High)", 0.34),
          ("Tier factor: +-25% on\ncrop baseline dose", 0.56),
          ("Mass balance -> Urea,\nDAP and MOP (kg/acre)", 0.78)],
         "Input: calibrated predictions and selected farmer crop",
         None),
    ]

    for y_c, fc, ec, title, badge, subboxes, footer, out_lbl in stages:
        draw_box(ax, 0.5, y_c, 0.90, 0.162, fc=fc, ec=ec, lw=1.8, radius=0.015)
        ax.text(0.54, y_c + 0.064, title, ha='center', va='center', fontsize=9.2, fontweight='bold', color=ec, zorder=4)
        draw_box(ax, 0.125, y_c + 0.004, 0.11, 0.095, fc=ec, ec=ec, lw=1.0, radius=0.015)
        ax.text(0.125, y_c + 0.004, badge, ha='center', va='center', fontsize=8.8, fontweight='bold', color='white', zorder=4)

        for txt, sx in subboxes:
            draw_box(ax, sx, y_c + 0.004, 0.20, 0.072, fc='white', ec=ec, lw=1.1, radius=0.012)
            ax.text(sx, y_c + 0.004, txt, ha='center', va='center', fontsize=7.0, color='#1C2833', zorder=4)
        draw_arrow(ax, 0.44, y_c + 0.004, 0.46, y_c + 0.004, ec, lw=1.5)
        draw_arrow(ax, 0.66, y_c + 0.004, 0.68, y_c + 0.004, ec, lw=1.5)

        ax.text(0.54, y_c - 0.056, footer, ha='center', va='center', fontsize=7.2, color='#2C3E50', style='italic', zorder=4)
        if out_lbl:
            draw_arrow(ax, 0.5, y_c - 0.081, 0.5, y_c - 0.118, '#34495E')
            ax.text(0.515, y_c - 0.099, out_lbl, ha='left', va='center', fontsize=7.2, color='#555555', style='italic')

    plt.tight_layout(pad=0.3)
    plt.savefig(OUT_DIR / "fig_3_1.png", dpi=300, facecolor='white')
    plt.close()


def make_fig_3_4():
    fig, ax = plt.subplots(figsize=(7.5, 6.7), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    fig.patch.set_facecolor('white')

    ax.text(0.5, 0.955, "Stage 2: Feature Selection and Incremental Ablation",
            ha='center', va='center', fontsize=12.0, fontweight='bold', color='#1B4F72', fontfamily='Arial')

    draw_box(ax, 0.5, 0.855, 0.72, 0.105, fc='#EBF5FB', ec='#1B4F72', lw=1.8, radius=0.015)
    ax.text(0.5, 0.875, "Fold-Isolated 45-Feature Matrix (X_raw[T_f])",
            ha='center', va='center', fontsize=9.5, fontweight='bold', color='#1B4F72', zorder=4)
    ax.text(0.5, 0.835, "in-fold spatial centering + median imputation + z-score; ln(1 + y) for P and K",
            ha='center', va='center', fontsize=7.6, color='#2C3E50', zorder=4)

    # Branching arrows
    for bx in [0.22, 0.5, 0.78]:
        draw_arrow(ax, 0.5, 0.802, bx, 0.715, '#2C3E50', lw=1.8)

    pboxes = [
        (0.20, 0.25, '#E8F6F3', '#117864', "Paradigm 1: All Features", "45 SCORPAN features"),
        (0.48, 0.25, '#FEF5E7', '#B9770E', "Paradigm 2: PCA", "components retaining\n>= 95 % of variance"),
        (0.78, 0.29, '#EBF5FB', '#1B4F72', "Paradigm 3:\nConsensus Subset", "Top-10 ET-MDI ∩ Top-10 ET-RFE\n(OOF Permutation / SHAP)"),
    ]
    for bx, bw, fc, ec, title, desc in pboxes:
        draw_box(ax, bx, 0.64, bw, 0.155, fc=fc, ec=ec, lw=1.6, radius=0.015)
        ax.text(bx, 0.678, title, ha='center', va='center', fontsize=7.6, fontweight='bold', color=ec, zorder=4)
        ax.text(bx, 0.610, desc, ha='center', va='center', fontsize=6.7, color='#2C3E50', zorder=4)
        draw_arrow(ax, bx, 0.562, 0.5, 0.485, '#2C3E50', lw=1.6)

    draw_box(ax, 0.5, 0.425, 0.76, 0.115, fc='#FDEDEC', ec='#922B21', lw=1.8, radius=0.015)
    ax.text(0.5, 0.447, "Compare by fold-isolated 5-fold cross-validation + VIF <= 5 check",
            ha='center', va='center', fontsize=8.0, fontweight='bold', color='#922B21', zorder=4)
    ax.text(0.5, 0.402, "R², RMSE and MAE per nutrient -> retain 45-feature SCORPAN set",
            ha='center', va='center', fontsize=7.2, color='#2C3E50', zorder=4)

    # Incremental ablation strip
    draw_box(ax, 0.5, 0.165, 0.92, 0.23, fc='#F8F9F9', ec='#808B96', lw=1.3, radius=0.015)
    ax.text(0.5, 0.248, "Incremental ablation (feature groups added sequentially; R², RMSE and MAE tracked via 400-tree ExtraTrees)",
            ha='center', va='center', fontsize=6.9, fontweight='bold', color='#2C3E50', zorder=4)

    tiers = [
        (0.135, "Bands\n(12)"),
        (0.281, "+ Indices\n(20)"),
        (0.427, "+ Topography\n(27)"),
        (0.573, "+ Climate\n(34)"),
        (0.719, "+ Texture\n/ space (39)"),
        (0.865, "+ Engineered\n(45)"),
    ]
    for idx, (tx, tlbl) in enumerate(tiers):
        draw_box(ax, tx, 0.145, 0.118, 0.11, fc='#EBF5FB' if idx == 5 else 'white', ec='#1B4F72', lw=1.2, radius=0.012)
        ax.text(tx, 0.145, tlbl, ha='center', va='center', fontsize=7.0, fontweight='bold' if idx == 5 else 'normal', color='#1B4F72', zorder=4)
        if idx < 5:
            draw_arrow(ax, tx + 0.059, 0.145, tiers[idx + 1][0] - 0.059, 0.145, '#1B4F72', lw=1.3)

    plt.tight_layout(pad=0.3)
    plt.savefig(OUT_DIR / "fig_3_4.png", dpi=300, facecolor='white')
    plt.close()


def make_fig_3_8():
    fig, ax = plt.subplots(figsize=(7.5, 5.7), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    fig.patch.set_facecolor('white')

    ax.text(0.5, 0.945, "Unified Extra-Trees Ensemble with Historical OOF Conformal Calibration (CQR)",
            ha='center', va='center', fontsize=11.0, fontweight='bold', color='#1B4F72', fontfamily='Arial')

    top_boxes = [
        (0.14, '#E8F6F3', '#117864', "1", "Historical Cycles", "2023-24 & 2024-25 (1,900)\n1,850 cross-cycle OOF pts"),
        (0.38, '#EBF5FB', '#1B4F72', "2", "ExtraTreesRegressor", "400 trees, depth 16\nmin_leaf 2, max_feat 0.65"),
        (0.62, '#EBF5FB', '#1B4F72', "3", "Per-Tree Quantiles", "5 / 95% and 2.5 / 97.5%\nacross 400 fitted trees"),
        (0.86, '#FEF5E7', '#B9770E', "4", "Post-Delta Interval", "[q_lo + Delta, q_hi + Delta]\non 913 unseen 2025-26 pts"),
    ]
    for bx, fc, ec, num, title, desc in top_boxes:
        draw_box(ax, bx, 0.74, 0.21, 0.21, fc=fc, ec=ec, lw=1.6, radius=0.015)
        circ = patches.Circle((bx - 0.092, 0.838), 0.022, facecolor=ec, edgecolor='white', lw=1.0, zorder=5)
        ax.add_patch(circ)
        ax.text(bx - 0.092, 0.838, num, ha='center', va='center', fontsize=7.5, fontweight='bold', color='white', zorder=6)
        ax.text(bx, 0.79, title, ha='center', va='center', fontsize=8.2, fontweight='bold', color=ec, zorder=4)
        ax.text(bx, 0.70, desc, ha='center', va='center', fontsize=6.9, color='#2C3E50', zorder=4)

    for x1, x2 in [(0.245, 0.275), (0.485, 0.515), (0.725, 0.755)]:
        draw_arrow(ax, x1, 0.74, x2, 0.74, '#34495E', lw=1.8)

    # Vertical arrow from step 4 to row 2
    draw_arrow(ax, 0.86, 0.635, 0.86, 0.535, '#34495E', lw=2.0)
    ax.text(0.875, 0.585, "applied to\n913 unseen\ntest pts", ha='left', va='center', fontsize=6.8, color='#555555', style='italic')

    # Row 2: zero-leakage historical OOF CQR
    draw_box(ax, 0.16, 0.42, 0.25, 0.22, fc='#E8F6F3', ec='#117864', lw=1.6, radius=0.015)
    ax.text(0.16, 0.485, "Historical OOF Calibration", ha='center', va='center', fontsize=8.2, fontweight='bold', color='#117864', zorder=4)
    ax.text(0.16, 0.40, "E_i = max(q_lo - y_i, y_i - q_hi)\ncomputed strictly on 2023-24 <->\n2024-25 post-Delta OOF (N=1,850)", ha='center', va='center', fontsize=6.8, color='#2C3E50', zorder=4)

    draw_box(ax, 0.50, 0.42, 0.30, 0.22, fc='#FEF5E7', ec='#B9770E', lw=1.6, radius=0.015)
    ax.text(0.50, 0.485, "Non-Negative Offset q_hat", ha='center', va='center', fontsize=8.2, fontweight='bold', color='#B9770E', zorder=4)
    ax.text(0.50, 0.40, "q_hat = max(0, quantile of E_i at\nceil((1 - alpha)(n + 1)) / n)\nprevents interval shrinkage", ha='center', va='center', fontsize=6.9, color='#2C3E50', zorder=4)

    draw_box(ax, 0.84, 0.42, 0.25, 0.22, fc='#EBF5FB', ec='#1B4F72', lw=1.6, radius=0.015)
    ax.text(0.84, 0.485, "CQR Test Interval", ha='center', va='center', fontsize=8.2, fontweight='bold', color='#1B4F72', zorder=4)
    ax.text(0.84, 0.40, "[max(0, q_lo - q_hat), q_hi + q_hat]\nK MPIW > 600 kg/ha triggers\n'Laboratory soil test recommended'", ha='center', va='center', fontsize=6.7, color='#2C3E50', zorder=4)

    draw_arrow(ax, 0.285, 0.42, 0.350, 0.42, '#34495E', lw=1.8)
    draw_arrow(ax, 0.650, 0.42, 0.715, 0.42, '#34495E', lw=1.8)

    # Bottom evaluation box
    draw_arrow(ax, 0.84, 0.310, 0.84, 0.205, '#922B21', lw=2.0)
    draw_box(ax, 0.5, 0.145, 0.88, 0.11, fc='#FDEDEC', ec='#922B21', lw=1.8, radius=0.015)
    ax.text(0.5, 0.145, "Evaluate on Remaining Unseen 2025-26 Cohort (N = 913): Observed PICP (%) & MPIW",
            ha='center', va='center', fontsize=8.0, fontweight='bold', color='#922B21', zorder=4)

    plt.tight_layout(pad=0.3)
    plt.savefig(OUT_DIR / "fig_3_8.png", dpi=300, facecolor='white')
    plt.close()


def make_fig_3_9():
    fig, ax = plt.subplots(figsize=(7.5, 6.4), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    fig.patch.set_facecolor('white')

    ax.text(0.5, 0.945, "Stage 4: ANGRAU Precision Fertilizer Advisory Engine",
            ha='center', va='center', fontsize=11.5, fontweight='bold', color='#1B4F72', fontfamily='Arial')

    draw_box(ax, 0.14, 0.77, 0.21, 0.16, fc='#EBF5FB', ec='#1B4F72', lw=1.6, radius=0.015)
    ax.text(0.14, 0.815, "Predicted ICAR Tier", ha='center', va='center', fontsize=8.2, fontweight='bold', color='#1B4F72', zorder=4)
    ax.text(0.14, 0.745, "per nutrient (N, P, K):\nLow / Medium / High", ha='center', va='center', fontsize=7.0, color='#2C3E50', zorder=4)

    draw_box(ax, 0.14, 0.50, 0.21, 0.16, fc='#EBF5FB', ec='#1B4F72', lw=1.6, radius=0.015)
    ax.text(0.14, 0.545, "Crop Selection", ha='center', va='center', fontsize=8.2, fontweight='bold', color='#1B4F72', zorder=4)
    ax.text(0.14, 0.475, "Paddy - Groundnut -\nGeneral / Cotton", ha='center', va='center', fontsize=7.0, color='#2C3E50', zorder=4)

    draw_box(ax, 0.39, 0.77, 0.19, 0.16, fc='#FEF5E7', ec='#B9770E', lw=1.6, radius=0.015)
    ax.text(0.39, 0.815, "Tier Factor f", ha='center', va='center', fontsize=8.2, fontweight='bold', color='#B9770E', zorder=4)
    ax.text(0.39, 0.745, "Low x 1.25\nMedium x 1.00\nHigh x 0.75", ha='center', va='center', fontsize=7.0, color='#2C3E50', zorder=4)

    draw_box(ax, 0.39, 0.50, 0.19, 0.16, fc='#E8F6F3', ec='#117864', lw=1.6, radius=0.015)
    ax.text(0.39, 0.545, "ANGRAU Baseline", ha='center', va='center', fontsize=8.2, fontweight='bold', color='#117864', zorder=4)
    ax.text(0.39, 0.475, "baseline doses per crop,\nkg per acre (Table 3.13)", ha='center', va='center', fontsize=7.0, color='#2C3E50', zorder=4)

    draw_arrow(ax, 0.245, 0.77, 0.295, 0.77, '#34495E', lw=1.6)
    draw_arrow(ax, 0.245, 0.50, 0.295, 0.50, '#34495E', lw=1.6)

    draw_box(ax, 0.62, 0.635, 0.17, 0.26, fc='#E8F6F3', ec='#117864', lw=1.6, radius=0.015)
    ax.text(0.62, 0.70, "Adjusted Nutrient\nRequirement", ha='center', va='center', fontsize=8.0, fontweight='bold', color='#117864', zorder=4)
    ax.text(0.62, 0.59, "dose = baseline x f\nfor N, P and K\n(coupled for Paddy)", ha='center', va='center', fontsize=6.9, color='#2C3E50', zorder=4)

    draw_arrow(ax, 0.485, 0.75, 0.535, 0.68, '#34495E', lw=1.6)
    draw_arrow(ax, 0.485, 0.52, 0.535, 0.59, '#34495E', lw=1.6)

    draw_box(ax, 0.85, 0.81, 0.22, 0.145, fc='#EBF5FB', ec='#1B4F72', lw=1.6, radius=0.015)
    ax.text(0.85, 0.845, "DAP", ha='center', va='center', fontsize=8.5, fontweight='bold', color='#1B4F72', zorder=4)
    ax.text(0.85, 0.78, "baseline x f_P\n(supplies 18% N)", ha='center', va='center', fontsize=6.9, color='#2C3E50', zorder=4)

    draw_box(ax, 0.85, 0.59, 0.22, 0.145, fc='#EBF5FB', ec='#1B4F72', lw=1.6, radius=0.015)
    ax.text(0.85, 0.625, "Urea", ha='center', va='center', fontsize=8.5, fontweight='bold', color='#1B4F72', zorder=4)
    ax.text(0.85, 0.56, "(50*f_N - 0.18*DAP) / 0.46\n(or pre-converted baseline)", ha='center', va='center', fontsize=6.4, color='#2C3E50', zorder=4)

    draw_box(ax, 0.85, 0.37, 0.22, 0.145, fc='#EBF5FB', ec='#1B4F72', lw=1.6, radius=0.015)
    ax.text(0.85, 0.405, "MOP", ha='center', va='center', fontsize=8.5, fontweight='bold', color='#1B4F72', zorder=4)
    ax.text(0.85, 0.34, "16 * f_K / 0.60\n(or pre-converted baseline)", ha='center', va='center', fontsize=6.6, color='#2C3E50', zorder=4)

    draw_arrow(ax, 0.705, 0.69, 0.740, 0.79, '#34495E', lw=1.6)
    draw_arrow(ax, 0.705, 0.635, 0.740, 0.60, '#34495E', lw=1.6)
    draw_arrow(ax, 0.705, 0.56, 0.740, 0.40, '#34495E', lw=1.6)
    draw_arrow(ax, 0.85, 0.737, 0.85, 0.663, '#1B4F72', lw=1.6)
    ax.text(0.835, 0.70, "N credit", ha='right', va='center', fontsize=6.6, color='#1B4F72', style='italic')

    # Summary strip
    for bx in [0.14, 0.39, 0.62]:
        pass
    draw_arrow(ax, 0.85, 0.297, 0.85, 0.225, '#922B21', lw=1.8)
    draw_box(ax, 0.5, 0.165, 0.88, 0.115, fc='#FDEDEC', ec='#922B21', lw=1.8, radius=0.015)
    ax.text(0.5, 0.165, "Parcel-Level CSV Advisory: Recommended Urea, DAP and MOP (kg/acre)",
            ha='center', va='center', fontsize=9.0, fontweight='bold', color='#922B21', zorder=4)

    plt.tight_layout(pad=0.3)
    plt.savefig(OUT_DIR / "fig_3_9.png", dpi=300, facecolor='white')
    plt.close()


def make_fig_3_10():
    fig, ax = plt.subplots(figsize=(7.5, 9.65), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    fig.patch.set_facecolor('white')

    ax.text(0.52, 0.962, "End-to-End Algorithmic and Data Processing Flowchart",
            ha='center', va='center', fontsize=12.0, fontweight='bold', color='#1B4F72', fontfamily='Arial')

    # Stage sidebars (left)
    sidebars = [
        (0.755, 0.19, '#117864', "STAGE\n1"),
        (0.610, 0.08, '#B9770E', "STAGE\n2"),
        (0.325, 0.44, '#1B4F72', "STAGE\n3"),
        (0.065, 0.08, '#922B21', "STAGE\n4"),
    ]
    for cy, sh, col, lbl in sidebars:
        draw_box(ax, 0.09, cy, 0.095, sh, fc=col, ec=col, lw=1.0, radius=0.016)
        ax.text(0.09, cy, lbl, ha='center', va='center', fontsize=8.0, fontweight='bold', color='white', zorder=4)

    # Top ground truth box
    draw_box(ax, 0.54, 0.90, 0.68, 0.062, fc='#EAECEE', ec='#5D6D7E', lw=1.5, radius=0.012)
    ax.text(0.54, 0.90, "Digitized ground truth: 909 validated Soil Health Cards\n(GPS coordinates, N, P, K, OC; screened via physical range checks)",
            ha='center', va='center', fontsize=7.2, fontweight='bold', color='#2C3E50', zorder=4)
    draw_arrow(ax, 0.54, 0.869, 0.54, 0.841, '#34495E', lw=1.8)

    # Stage 1 box 1 (WIDENED & WRAPPED cleanly to fix clipping!)
    draw_box(ax, 0.54, 0.798, 0.74, 0.086, fc='#E8F6F3', ec='#117864', lw=1.6, radius=0.014)
    ax.text(0.54, 0.798,
            "Sentinel-2 images (1 Apr – 30 Jun, cloud < 25 %)\n"
            "cloud / cirrus mask -> bare-soil mask (NDVI < 0.25, BSI > 0.05)\n"
            "per-band median composite at 10 m processing grid",
            ha='center', va='center', fontsize=7.1, fontweight='bold', color='#117864', zorder=4)
    draw_arrow(ax, 0.54, 0.755, 0.54, 0.728, '#34495E', lw=1.8)

    # Stage 1 box 2
    draw_box(ax, 0.54, 0.694, 0.68, 0.068, fc='#E8F6F3', ec='#117864', lw=1.6, radius=0.014)
    ax.text(0.54, 0.694, "Terrain (SRTM 30 m), climate (ERA5-Land ~9 km) & soil-texture\n(SoilGrids 250 m) layers sampled -> 39 baseline covariates",
            ha='center', va='center', fontsize=7.1, fontweight='bold', color='#117864', zorder=4)
    draw_arrow(ax, 0.54, 0.660, 0.54, 0.638, '#34495E', lw=1.8)

    # Stage 2 box
    draw_box(ax, 0.54, 0.604, 0.74, 0.068, fc='#FEF5E7', ec='#B9770E', lw=1.6, radius=0.014)
    ax.text(0.54, 0.604, "Feature engineering: 39 baseline + 6 engineered = 45 features\nfold-isolated centering, median imputation, z-score, ln(1 + y) for P, K",
            ha='center', va='center', fontsize=7.0, fontweight='bold', color='#B9770E', zorder=4)
    draw_arrow(ax, 0.54, 0.570, 0.54, 0.545, '#34495E', lw=1.8)

    # Stage 3 model box
    draw_box(ax, 0.54, 0.508, 0.72, 0.072, fc='#EBF5FB', ec='#1B4F72', lw=1.6, radius=0.014)
    ax.text(0.54, 0.508, "Dual-head Extra-Trees (400 / 350 trees): regressors (N, P, K, OC)\n+ ICAR classifiers; random, spatial-block & temporal validation",
            ha='center', va='center', fontsize=7.1, fontweight='bold', color='#1B4F72', zorder=4)
    draw_arrow(ax, 0.54, 0.472, 0.54, 0.440, '#34495E', lw=1.8)

    # Decision diamond
    diamond = patches.Polygon(
        [(0.54, 0.440), (0.71, 0.375), (0.54, 0.310), (0.37, 0.375)],
        closed=True, facecolor='#FEF5E7', edgecolor='#B9770E', linewidth=1.8, zorder=3
    )
    ax.add_patch(diamond)
    ax.text(0.54, 0.375, "New crop season\nor domain shift?", ha='center', va='center', fontsize=7.4, fontweight='bold', color='#935116', zorder=4)

    # Branch NO -> Direct prediction
    draw_arrow(ax, 0.71, 0.375, 0.80, 0.375, '#34495E', lw=1.6)
    ax.text(0.752, 0.390, "no", ha='center', va='center', fontsize=7.4, fontweight='bold', color='#34495E')
    draw_box(ax, 0.875, 0.375, 0.145, 0.068, fc='#EBF5FB', ec='#1B4F72', lw=1.5, radius=0.014)
    ax.text(0.875, 0.375, "Stationary\nHead A + Head B", ha='center', va='center', fontsize=6.9, fontweight='bold', color='#1B4F72', zorder=4)

    # Branch YES -> Few-shot calibration
    draw_arrow(ax, 0.54, 0.310, 0.54, 0.278, '#34495E', lw=1.6)
    ax.text(0.558, 0.294, "yes", ha='left', va='center', fontsize=7.4, fontweight='bold', color='#34495E')
    draw_box(ax, 0.54, 0.245, 0.64, 0.065, fc='#E8F6F3', ec='#117864', lw=1.6, radius=0.014)
    ax.text(0.54, 0.245, "Few-shot calibration: offset Delta from K = 25 anchors, clip at zero",
            ha='center', va='center', fontsize=7.1, fontweight='bold', color='#117864', zorder=4)
    draw_arrow(ax, 0.54, 0.212, 0.54, 0.184, '#34495E', lw=1.6)

    # ICAR + CQR box
    draw_box(ax, 0.54, 0.148, 0.70, 0.070, fc='#EBF5FB', ec='#1B4F72', lw=1.6, radius=0.014)
    ax.text(0.54, 0.148, "ICAR fertility tier + historical OOF CQR interval (q_hat >= 0)\n(Potassium MPIW > 600 kg/ha -> 'Laboratory soil test recommended')",
            ha='center', va='center', fontsize=6.9, fontweight='bold', color='#1B4F72', zorder=4)

    # Merge arrow from NO branch cleanly into right edge of ICAR + CQR box
    ax.plot([0.915, 0.915, 0.892], [0.341, 0.148, 0.148], color='#34495E', lw=1.6, zorder=2)
    draw_arrow(ax, 0.915, 0.148, 0.890, 0.148, '#34495E', lw=1.6)

    draw_arrow(ax, 0.54, 0.113, 0.54, 0.095, '#34495E', lw=1.8)

    # Stage 4 bottom box
    draw_box(ax, 0.54, 0.062, 0.70, 0.065, fc='#FDEDEC', ec='#922B21', lw=1.8, radius=0.014)
    ax.text(0.54, 0.062, "ANGRAU advisory -> Parcel-level CSV: Urea, DAP & MOP (kg/acre)",
            ha='center', va='center', fontsize=7.6, fontweight='bold', color='#922B21', zorder=4)

    plt.tight_layout(pad=0.3)
    plt.savefig(OUT_DIR / "fig_3_10.png", dpi=300, facecolor='white')
    plt.close()


if __name__ == "__main__":
    make_fig_3_1()
    make_fig_3_4()
    make_fig_3_8()
    make_fig_3_9()
    make_fig_3_10()
    print("[+] Regenerated fig_3_1, fig_3_4, fig_3_8, fig_3_9, fig_3_10 in", OUT_DIR)
