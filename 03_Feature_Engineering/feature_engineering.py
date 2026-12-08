#!/usr/bin/env python3
"""
================================================================================
FINAL YEAR PROJECT: DIGITAL SOIL NUTRIENT MAPPING USING REMOTE SENSING (MBU)
MODULE: FEATURE ENGINEERING & DIMENSIONALITY REDUCTION (45 SCORPAN FEATURES)
================================================================================
Objective:
  1. Ingest raw soil ground-truth data (N, P, K, OC) and 39 baseline covariates.
  2. Compute remote sensing spectral indices, circular Aspect (Sin/Cos), 3 physical
     domain interactions (Clay_x_Moisture, Temp_x_VPD, BSI_div_NDVI), and 3
     centered spatial trend polynomials (Spatial_Lat2, Spatial_Lon2, Spatial_Lat_Lon),
     yielding the exact 45-dimensional SCORPAN feature space.
  3. Export BOTH:
       - X_raw_45_features.csv (unscaled 45-feature matrix for zero-leakage CV pipelines)
       - X_all_features.csv    (45-feature diagnostic standardized space)
       - X_pca_features.csv    (diagnostic PCA components >=95% variance)
       - y_targets.csv         (Ground-truth N, P, K, OC)
  4. Produce academic diagnostic figures (PCA Scree Plot, Correlation Matrix, Loadings).
     Note: Predictive CV pipelines fit Imputer, Scaler, and PCA strictly inside training folds.
================================================================================
"""

import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer

MODULE_DIR = Path(__file__).resolve().parent
BASE_DIR = MODULE_DIR.parent
sys.path.append(str(BASE_DIR / "05_Production_Models"))

from train_dual_head_models import (
    ALL_MODEL_FEATURES,
    BASE_39_FEATURES,
    engineer_raw_features,
)

# Academic figure styling
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
plt.rcParams['font.sans-serif'] = 'Arial'
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.8


class SoilFeatureEngineer:
    def __init__(self, data_path: str = None, output_dir: str = None):
        """
        Initializes the 45-Feature SCORPAN Engineering Pipeline.
        """
        self.data_path = data_path
        self.output_dir = Path(output_dir) if output_dir else MODULE_DIR
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.raw_df = None
        self.processed_df = None
        self.X_raw = None
        self.X_all = None
        self.X_pca = None
        self.y = None
        self.pca_model = None
        self.scaler = None
        self.feature_names = list(ALL_MODEL_FEATURES)
        self.target_names = ['N', 'P', 'K', 'OC']

    def load_data(self) -> pd.DataFrame:
        """Loads the canonical 909-sample SCORPAN dataset from repository relative paths."""
        if self.data_path and os.path.exists(self.data_path):
            print(f"[*] Loading dataset from: {self.data_path}")
            self.raw_df = pd.read_csv(self.data_path) if self.data_path.endswith('.csv') else pd.read_excel(self.data_path)
        else:
            candidates = [
                BASE_DIR / '02_Satellite_Covariates' / 'ExtractDependencies' / 'SPSR_Nellore_Final_Comprehensive_SCORPAN_Dataset.csv',
                BASE_DIR / '02_Satellite_Covariates' / 'ExtractDependencies' / 'SPSR_Nellore_972_Points_Sentinel2_Bands.csv',
                BASE_DIR / '01_OCR_Raw_Data' / 'Soil_Test_Results.xlsx',
            ]
            for c in candidates:
                if c.exists():
                    print(f"[*] Found repository dataset: {c}")
                    self.raw_df = pd.read_csv(c) if c.suffix == '.csv' else pd.read_excel(c)
                    break
            if self.raw_df is None:
                raise FileNotFoundError("Could not locate canonical SCORPAN dataset in 02_Satellite_Covariates/.")

        print(f"[+] Loaded {len(self.raw_df)} rows and {len(self.raw_df.columns)} raw columns.")
        return self.raw_df

    def engineer_features(self) -> pd.DataFrame:
        """
        Computes spectral indices, Aspect Sin/Cos, 3 physical interactions, and 3 centered spatial polynomials,
        producing the exact 45-dimensional SCORPAN covariate space.
        """
        print("[*] Computing 45 SCORPAN Features (39 baseline covariates + 6 engineered terms)...")
        self.processed_df = engineer_raw_features(self.raw_df)
        missing = [f for f in self.feature_names if f not in self.processed_df.columns]
        if missing:
            raise ValueError(f"Missing required SCORPAN features after engineering: {missing}")
        assert len(self.feature_names) == 45, f"Expected 45 features, got {len(self.feature_names)}"
        print(f"[+] Verified exact 45-feature SCORPAN matrix alignment.")
        return self.processed_df

    def prepare_feature_spaces(self, variance_threshold: float = 0.95):
        """
        Prepares unscaled X_raw (45 features) for zero-leakage CV pipelines,
        plus diagnostic standardized X_all and PCA spaces for exploratory visualization.
        """
        available_targets = [t for t in self.target_names if t in self.processed_df.columns]
        if not available_targets:
            raise ValueError(f"None of the target columns {self.target_names} found in dataset.")

        self.y = self.processed_df[available_targets].copy()
        self.X_raw = self.processed_df[self.feature_names].copy()

        # Diagnostic standardized + PCA space (exploratory figures only; CV fits inside folds)
        imputer = SimpleImputer(strategy='median')
        X_imp = imputer.fit_transform(self.X_raw)
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X_imp)
        self.X_all = pd.DataFrame(X_scaled, columns=self.feature_names)

        self.pca_model = PCA(n_components=variance_threshold, random_state=42)
        X_pca_matrix = self.pca_model.fit_transform(X_scaled)
        n_components = self.pca_model.n_components_
        self.X_pca = pd.DataFrame(X_pca_matrix, columns=[f"PC_{i+1}" for i in range(n_components)])

        cum_var = np.cumsum(self.pca_model.explained_variance_ratio_) * 100
        print(f"[+] Diagnostic PCA Summary (exploratory only):")
        print(f"    Original Dimensions : {len(self.feature_names)} features")
        print(f"    Reduced Dimensions  : {n_components} Principal Components ({cum_var[-1]:.2f}% variance)")

    def export_datasets(self):
        """Saves unscaled 45-feature matrix, diagnostic matrices, and ground-truth targets."""
        raw_path = self.output_dir / "X_raw_45_features.csv"
        all_path = self.output_dir / "X_all_features.csv"
        pca_path = self.output_dir / "X_pca_features.csv"
        y_path = self.output_dir / "y_targets.csv"

        self.X_raw.to_csv(raw_path, index=False)
        self.X_all.to_csv(all_path, index=False)
        self.X_pca.to_csv(pca_path, index=False)
        self.y.to_csv(y_path, index=False)

        print(f"\n[+] Saved 45-Feature SCORPAN Datasets:")
        print(f"    1. Unscaled 45-Feature Matrix (CV Zero-Leakage) -> {raw_path}")
        print(f"    2. Standardized 45-Feature Diagnostic Matrix    -> {all_path}")
        print(f"    3. Diagnostic PCA Components                    -> {pca_path}")
        print(f"    4. Ground Truth Targets                         -> {y_path}")

    def plot_academic_figures(self):
        """Generates Scree Plot, 45-Feature Correlation Heatmap, and PCA Loadings Heatmap."""
        print("\n[*] Generating 45-feature diagnostic figures...")

        # 1. Scree Plot
        fig, ax1 = plt.subplots(figsize=(10, 5), dpi=300)
        n_comps = self.pca_model.n_components_
        ind_var = self.pca_model.explained_variance_ratio_ * 100
        cum_var = np.cumsum(ind_var)
        comps = np.arange(1, n_comps + 1)

        ax1.bar(comps, ind_var, color='#2b5c8f', alpha=0.75, width=0.6, label='Individual Variance (%)')
        ax1.set_xlabel('Principal Component (PC Index)', fontsize=11, fontweight='bold')
        ax1.set_ylabel('Variance Explained (%)', color='#2b5c8f', fontsize=11, fontweight='bold')
        ax1.set_xticks(comps)
        ax1.grid(axis='y', linestyle='--', alpha=0.5)

        ax2 = ax1.twinx()
        ax2.plot(comps, cum_var, color='#d95f02', marker='o', linewidth=2.2, label='Cumulative Variance (%)')
        ax2.axhline(95, color='gray', linestyle=':', linewidth=1.5, label='95% Threshold Cutoff')
        ax2.set_ylabel('Cumulative Variance (%)', color='#d95f02', fontsize=11, fontweight='bold')
        ax2.set_ylim(0, 105)

        plt.title('Principal Component Analysis (PCA) Scree Plot (45 SCORPAN Features)\n'
                  'Dimensionality Compression across Remote Sensing & Environmental Covariates',
                  fontsize=12, fontweight='bold', pad=15)
        plt.tight_layout()
        scree_path = self.output_dir / "pca_scree_plot.png"
        plt.savefig(scree_path)
        plt.close()

        # 2. Correlation Heatmap (45 Features)
        plt.figure(figsize=(16, 13), dpi=300)
        corr_matrix = self.X_all.corr()
        mask = np.triu(np.ones_like(corr_matrix, dtype=bool))
        sns.heatmap(corr_matrix, mask=mask, cmap='vlag', vmin=-1, vmax=1,
                    annot=False, square=True, linewidths=0.4, cbar_kws={"shrink": 0.8})
        plt.title('45-Feature SCORPAN Correlation Matrix\nDiagnosis of Multicollinearity across Sentinel-2, Terrain, Climate & Interactions',
                  fontsize=13, fontweight='bold', pad=15)
        plt.tight_layout()
        corr_path = self.output_dir / "feature_correlation_heatmap.png"
        plt.savefig(corr_path)
        plt.close()

        # 3. PCA Loadings Heatmap
        plt.figure(figsize=(15, 7), dpi=300)
        loadings = pd.DataFrame(
            self.pca_model.components_[:5],
            columns=self.feature_names,
            index=[f"PC_{i+1}" for i in range(min(5, n_comps))]
        )
        sns.heatmap(loadings, cmap='coolwarm', center=0, annot=False, linewidths=0.5, cbar_kws={"shrink": 0.6})
        plt.title('PCA Factor Loadings Matrix (Top 5 Principal Components across 45 Features)',
                  fontsize=13, fontweight='bold', pad=15)
        plt.xticks(rotation=60, ha='right', fontsize=8)
        plt.tight_layout()
        loadings_path = self.output_dir / "pca_loadings_heatmap.png"
        plt.savefig(loadings_path)
        plt.close()
        print(f" [+] Figures saved to {self.output_dir}")


def main():
    print("=" * 80)
    print("STARTING 45-FEATURE SCORPAN ENGINEERING PIPELINE (MBU FINAL YEAR PROJECT)")
    print("=" * 80)
    engineer = SoilFeatureEngineer()
    engineer.load_data()
    engineer.engineer_features()
    engineer.prepare_feature_spaces(variance_threshold=0.95)
    engineer.export_datasets()
    engineer.plot_academic_figures()
    print("\n" + "=" * 80)
    print("45-FEATURE ENGINEERING COMPLETE!")
    print("=" * 80)


if __name__ == "__main__":
    main()
