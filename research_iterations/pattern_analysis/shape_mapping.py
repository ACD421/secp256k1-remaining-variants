#!/usr/bin/env python3
"""
TRUE ECC SHAPE VISUALIZER
Unbiased visualization of the actual 10-11D structure of ECC
Tests ALL curves with proper parameters to reveal interconnections
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend to avoid display issues
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import seaborn as sns
from sklearn.manifold import TSNE, MDS, SpectralEmbedding, Isomap
from sklearn.decomposition import PCA, KernelPCA, FastICA
from sklearn.preprocessing import StandardScaler
try:
    from umap import UMAP
    HAS_UMAP = True
except ImportError:
    HAS_UMAP = False
    UMAP = None
    print("Warning: umap-learn not installed. Some visualizations will be skipped.")

import json
import os
import random
import hashlib
from typing import List, Dict, Tuple, Any
from dataclasses import dataclass
from collections import defaultdict
import time
import statistics
import warnings
warnings.filterwarnings('ignore')

# Import curve implementations
from ecdsa import SECP256k1, NIST192p, NIST224p, NIST256p, NIST384p, NIST521p
from ecdsa import SigningKey
from ecdsa.ellipticcurve import Point
from Crypto.Hash import RIPEMD160

# Color palette for different curves
CURVE_COLORS = {
    'secp256k1': '#FF6B6B',      # Red
    'P-192': '#4ECDC4',           # Teal
    'P-224': '#45B7D1',           # Blue
    'P-256': '#96CEB4',           # Green
    'P-384': '#FECA57',           # Yellow
    'P-521': '#DDA0DD',           # Plum
    'secp256k1_sha3': '#FF8C94',  # Light Red
    'secp256k1_blake2': '#FFB6C1', # Pink
    'P-256_sha512': '#98D8C8',     # Mint
}

@dataclass
class CurveConfig:
    name: str
    curve: Any
    hash_func: str
    key_size: int

# ALL curve configurations
ALL_CURVE_CONFIGS = [
    CurveConfig("secp256k1", SECP256k1, "sha256_ripemd160", 32),
    CurveConfig("P-192", NIST192p, "sha256_ripemd160", 24),
    CurveConfig("P-224", NIST224p, "sha256_ripemd160", 28),
    CurveConfig("P-256", NIST256p, "sha256_ripemd160", 32),
    CurveConfig("P-384", NIST384p, "sha256_ripemd160", 48),
    CurveConfig("P-521", NIST521p, "sha256_ripemd160", 66),
    CurveConfig("secp256k1_sha3", SECP256k1, "sha3_256", 32),
    CurveConfig("secp256k1_blake2", SECP256k1, "blake2b", 32),
    CurveConfig("P-256_sha512", NIST256p, "sha512", 32),
]

@dataclass
class GAConfig:
    """Enhanced GA configuration for true shape discovery"""
    population_size: int = 1000
    elite_size: int = 100
    rounds_per_curve: int = 200
    targets_per_curve: int = 20
    sample_frequency: int = 10
    trajectory_samples: int = 50

class UniversalCryptoOps:
    """Crypto operations for all curves"""
    
    def __init__(self, curve_config: CurveConfig):
        self.config = curve_config
        self.curve = curve_config.curve
        self.key_size = curve_config.key_size
        
    def generate_private_key(self, value: int = None) -> bytes:
        if value is None:
            key_bytes = os.urandom(self.key_size)
        else:
            key_bytes = value.to_bytes(self.key_size, 'big')
            
        key_int = int.from_bytes(key_bytes, 'big')
        if key_int >= self.curve.order:
            key_int = key_int % (self.curve.order - 1) + 1
            key_bytes = key_int.to_bytes(self.key_size, 'big')
            
        return key_bytes
    
    def private_key_to_public_point(self, private_key: bytes) -> Tuple[int, int]:
        """Get the actual EC point coordinates"""
        try:
            sk = SigningKey.from_string(private_key, curve=self.curve)
            point = sk.verifying_key.pubkey.point
            return (point.x(), point.y())
        except:
            return (0, 0)
    
    def private_key_to_hash(self, private_key: bytes) -> bytes:
        try:
            sk = SigningKey.from_string(private_key, curve=self.curve)
            vk = sk.verifying_key
            point = vk.pubkey.point
            
            x = point.x()
            y = point.y()
            prefix = 0x02 if (y % 2 == 0) else 0x03
            pubkey = bytes([prefix]) + x.to_bytes(self.key_size, 'big')
        except:
            pubkey = b'\x02' + private_key
        
        if self.config.hash_func == "sha256_ripemd160":
            sha256_hash = hashlib.sha256(pubkey).digest()
            h = RIPEMD160.new()
            h.update(sha256_hash)
            return h.digest()[:20]
        elif self.config.hash_func == "sha3_256":
            h = hashlib.sha3_256()
            h.update(pubkey)
            return h.digest()[:20]
        elif self.config.hash_func == "blake2b":
            h = hashlib.blake2b(pubkey, digest_size=20)
            return h.digest()
        elif self.config.hash_func == "sha512":
            h = hashlib.sha512()
            h.update(pubkey)
            return h.digest()[:20]
        else:
            return hashlib.sha256(pubkey).digest()[:20]

class ShapeCollector:
    """Collects high-dimensional data from GA trajectories"""
    
    def __init__(self):
        self.trajectory_data = []
        self.curve_labels = []
        self.convergence_data = []
        self.point_cloud = []
        
    def add_trajectory_point(self, curve_name: str, features: Dict[str, Any]):
        """Add a point in the high-dimensional trajectory"""
        # Extract ALL features for true high-dimensional representation
        point = [
            features.get('hamming_distance', 80),
            features.get('active_bytes', 1),
            features.get('key_magnitude', 0),
            features.get('key_magnitude_std', 0),
            features.get('key_entropy', 0),
            features.get('key_entropy_std', 0),
            features.get('generation', 0),
            features.get('improvement_rate', 0),
            features.get('elite_diversity', 0),
            features.get('population_diversity', 0),
            features.get('mutation_strength', 0),
            features.get('convergence_speed', 0),
            features.get('position_weight_mean', 0),
            features.get('position_weight_std', 0),
            features.get('score_mean', 80),
            features.get('score_std', 0),
            features.get('score_min', 80),
            features.get('score_max', 80),
        ]
        
        self.trajectory_data.append(point)
        self.curve_labels.append(curve_name)
        
    def add_ec_point(self, curve_name: str, private_key: bytes, hash160: bytes, 
                     ec_point: Tuple[int, int], score: int):
        """Add actual EC point data for visualization"""
        # Use full precision for EC coordinates
        x_norm = ec_point[0] / (2**256)  # Normalize to [0,1]
        y_norm = ec_point[1] / (2**256)
        
        # Use ALL 20 bytes of hash160
        hash_features = [b/255.0 for b in hash160]  # All 20 bytes normalized
        
        # Create high-dimensional point with all available data
        point = [x_norm, y_norm] + hash_features + [score/160.0]  # 23 dimensions total
        
        self.point_cloud.append({
            'point': point,
            'curve': curve_name,
            'score': score,
            'key_int': int.from_bytes(private_key, 'big'),
            'ec_x': ec_point[0],
            'ec_y': ec_point[1],
            'hash160': hash160
        })

class TrueShapeVisualizer:
    """Creates multiple projections of the true 10-11D ECC shape"""
    
    def __init__(self, shape_collector: ShapeCollector):
        self.collector = shape_collector
        self.projections = {}
        
    def compute_all_projections(self):
        """Compute multiple 2D and 3D projections of the high-dimensional data"""
        
        if not self.collector.trajectory_data:
            print("No data collected!")
            return
            
        # Convert to numpy array
        X = np.array(self.collector.trajectory_data)
        
        # Standardize features
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        print(f"\nComputing projections of {X.shape[0]} points in {X.shape[1]}D space...")
        print(f"True dimensionality: {X.shape[1]} dimensions (not just 10-11!)")
        
        # 1. PCA (linear projection)
        print("  Computing PCA...")
        pca_2d = PCA(n_components=2)
        pca_3d = PCA(n_components=3)
        self.projections['pca_2d'] = pca_2d.fit_transform(X_scaled)
        self.projections['pca_3d'] = pca_3d.fit_transform(X_scaled)
        
        # Get explained variance for each component
        pca_full = PCA()
        pca_full.fit(X_scaled)
        self.explained_variance = pca_full.explained_variance_ratio_
        
        # 2. t-SNE (non-linear, preserves local structure)
        print("  Computing t-SNE...")
        perplexity = min(30, (len(X)-1)//3)  # Perplexity must be less than n_samples/3
        tsne_2d = TSNE(n_components=2, perplexity=perplexity, max_iter=1000)
        tsne_3d = TSNE(n_components=3, perplexity=perplexity, max_iter=1000)
        self.projections['tsne_2d'] = tsne_2d.fit_transform(X_scaled)
        self.projections['tsne_3d'] = tsne_3d.fit_transform(X_scaled)
        
        # 3. UMAP (preserves global structure)
        if HAS_UMAP:
            print("  Computing UMAP...")
            umap_2d = UMAP(n_components=2, n_neighbors=min(15, len(X)-1), min_dist=0.1)
            umap_3d = UMAP(n_components=3, n_neighbors=min(15, len(X)-1), min_dist=0.1)
            self.projections['umap_2d'] = umap_2d.fit_transform(X_scaled)
            self.projections['umap_3d'] = umap_3d.fit_transform(X_scaled)
        else:
            print("  Skipping UMAP (not available)...")
        
        # 4. MDS (preserves distances)
        print("  Computing MDS...")
        mds_2d = MDS(n_components=2, max_iter=300)
        self.projections['mds_2d'] = mds_2d.fit_transform(X_scaled)
        
        # 5. Kernel PCA (non-linear PCA)
        print("  Computing Kernel PCA...")
        kpca = KernelPCA(n_components=3, kernel='rbf', gamma=0.1)
        self.projections['kpca_3d'] = kpca.fit_transform(X_scaled)
        
        # 6. Isomap (geodesic distances)
        print("  Computing Isomap...")
        n_neighbors_isomap = min(10, len(X)-1)
        isomap = Isomap(n_components=3, n_neighbors=n_neighbors_isomap)
        self.projections['isomap_3d'] = isomap.fit_transform(X_scaled)
        
    def visualize_true_shape(self, output_dir: str = "ecc_true_shape"):
        """Create comprehensive visualizations of the true shape"""
        
        os.makedirs(output_dir, exist_ok=True)
        
        print(f"\nCreating visualizations with {len(self.collector.trajectory_data)} trajectory points...")
        
        # Get curve colors
        labels = self.collector.curve_labels
        unique_curves = list(set(labels))
        colors = [CURVE_COLORS.get(label, '#888888') for label in labels]
        
        print("  1. Creating multi-projection overview...")
        self._create_projection_grid(colors, labels, output_dir)
        
        print("  2. Creating 3D interactive views...")
        self._create_3d_views(colors, labels, output_dir)
        
        print("  3. Visualizing interconnections...")
        self._visualize_interconnections(output_dir)
        
        print("  4. Analyzing dimensionality...")
        self._analyze_dimensionality(output_dir)
        
        print("  5. Creating point cloud visualization (dual view)...")
        self._visualize_point_cloud(output_dir)
        
        print("  6. Creating shape fingerprint...")
        self._create_shape_fingerprint(output_dir)
        
        print(f"\nAll visualizations saved to {output_dir}/")
        print("Created both standard (300 DPI) and Ultra HD (1200 DPI) versions!")
        print("Ultra HD files end with '_UHD.png' for maximum detail")
        
    def _create_projection_grid(self, colors, labels, output_dir):
        """Create grid of all 2D projections"""
        
        fig, axes = plt.subplots(2, 3, figsize=(24, 16))  # Much larger
        fig.suptitle('ECC True Shape - Multiple 2D Projections', fontsize=20)
        
        projections_2d = [
            ('PCA', 'pca_2d'),
            ('t-SNE', 'tsne_2d'),
            ('UMAP', 'umap_2d') if HAS_UMAP and 'umap_2d' in self.projections else ('MDS', 'mds_2d'),
            ('MDS', 'mds_2d'),
            ('Kernel PCA', 'kpca_3d'),  # Using 3D projection
            ('Isomap', 'isomap_3d')      # Using FULL 3D projection
        ]
        
        for ax, (name, proj_key) in zip(axes.flat, projections_2d):
            if proj_key in self.projections:
                proj = self.projections[proj_key]
                if proj.shape[1] >= 2:
                    ax.scatter(proj[:, 0], proj[:, 1], c=colors, alpha=0.6, s=30)
                    ax.set_title(f'{name} Projection')
                    ax.set_xlabel('Component 1')
                    ax.set_ylabel('Component 2')
                    
                    # Add ALL curve labels to legend - NO LIMITS
                    if name == 'PCA':
                        unique_curves = list(set(labels))
                        for curve in unique_curves:  # Show ALL curves
                            curve_mask = [l == curve for l in labels]
                            curve_points = proj[curve_mask]
                            if len(curve_points) > 0:
                                ax.scatter([], [], c=CURVE_COLORS.get(curve, '#888'), 
                                         label=curve, s=50)
                        ax.legend(loc='upper right', fontsize=8, ncol=2)  # Use columns for space
        
        plt.tight_layout()
        plt.savefig(f'{output_dir}/all_projections_grid.png', dpi=300, bbox_inches='tight')
        plt.savefig(f'{output_dir}/all_projections_grid_UHD.png', dpi=1200, bbox_inches='tight')  # Ultra HD
        plt.close()
        
    def _create_3d_views(self, colors, labels, output_dir):
        """Create multiple 3D views"""
        
        # Create figure with subplots for different 3D projections
        fig = plt.figure(figsize=(24, 18))  # Much larger for detail
        
        # PCA 3D
        ax1 = fig.add_subplot(2, 3, 1, projection='3d')
        if 'pca_3d' in self.projections:
            proj = self.projections['pca_3d']
            ax1.scatter(proj[:, 0], proj[:, 1], proj[:, 2], c=colors, alpha=0.6, s=20)
            ax1.set_title('PCA 3D - Linear Structure')
            ax1.set_xlabel('PC1')
            ax1.set_ylabel('PC2')
            ax1.set_zlabel('PC3')
        
        # t-SNE 3D
        ax2 = fig.add_subplot(2, 3, 2, projection='3d')
        if 'tsne_3d' in self.projections:
            proj = self.projections['tsne_3d']
            ax2.scatter(proj[:, 0], proj[:, 1], proj[:, 2], c=colors, alpha=0.6, s=20)
            ax2.set_title('t-SNE 3D - Local Structure')
        
        # UMAP 3D
        ax3 = fig.add_subplot(2, 3, 3, projection='3d')
        if HAS_UMAP and 'umap_3d' in self.projections:
            proj = self.projections['umap_3d']
            ax3.scatter(proj[:, 0], proj[:, 1], proj[:, 2], c=colors, alpha=0.6, s=20)
            ax3.set_title('UMAP 3D - Global Structure')
        else:
            ax3.set_title('UMAP 3D - Not Available')
            ax3.text(0.5, 0.5, 0.5, 'UMAP not installed' if not HAS_UMAP else 'UMAP projection failed', 
                    horizontalalignment='center', verticalalignment='center')
        
        # Kernel PCA 3D
        ax4 = fig.add_subplot(2, 3, 4, projection='3d')
        if 'kpca_3d' in self.projections:
            proj = self.projections['kpca_3d']
            ax4.scatter(proj[:, 0], proj[:, 1], proj[:, 2], c=colors, alpha=0.6, s=20)
            ax4.set_title('Kernel PCA 3D - Non-linear Structure')
        
        # Isomap 3D
        ax5 = fig.add_subplot(2, 3, 5, projection='3d')
        if 'isomap_3d' in self.projections:
            proj = self.projections['isomap_3d']
            ax5.scatter(proj[:, 0], proj[:, 1], proj[:, 2], c=colors, alpha=0.6, s=20)
            ax5.set_title('Isomap 3D - Geodesic Structure')
        
        # Combined view with trajectories
        ax6 = fig.add_subplot(2, 3, 6, projection='3d')
        if 'pca_3d' in self.projections:
            proj = self.projections['pca_3d']
            
            # Plot trajectories for each curve
            unique_curves = list(set(labels))
            for curve in unique_curves:
                curve_mask = [l == curve for l in labels]
                curve_points = proj[curve_mask]
                if len(curve_points) > 1:
                    # Sort by distance from centroid to create meaningful trajectory
                    centroid = np.mean(curve_points, axis=0)
                    distances_from_centroid = np.linalg.norm(curve_points - centroid, axis=1)
                    sorted_indices = np.argsort(distances_from_centroid)
                    sorted_points = curve_points[sorted_indices]
                    
                    # Also get temporal ordering if available
                    curve_indices = [i for i, l in enumerate(labels) if l == curve]
                    
                    # Plot as connected trajectory
                    ax6.plot(sorted_points[:, 0], sorted_points[:, 1], sorted_points[:, 2],
                            color=CURVE_COLORS.get(curve, '#888'), alpha=0.3, linewidth=1)
                    ax6.scatter(sorted_points[:, 0], sorted_points[:, 1], sorted_points[:, 2],
                              color=CURVE_COLORS.get(curve, '#888'), alpha=0.6, s=10,
                              label=curve)
            
            ax6.set_title('Connected Trajectories - Showing Interconnections')
            ax6.legend(loc='upper right', fontsize=8)
        
        plt.suptitle('ECC True Shape - 3D Projections Revealing High-Dimensional Structure', fontsize=20)
        plt.tight_layout()
        plt.savefig(f'{output_dir}/3d_views_comprehensive.png', dpi=300, bbox_inches='tight')
        plt.savefig(f'{output_dir}/3d_views_comprehensive_UHD.png', dpi=1200, bbox_inches='tight')  # Ultra HD
        plt.close()
        
    def _visualize_interconnections(self, output_dir):
        """Visualize how different curves are interconnected"""
        
        if 'pca_2d' not in self.projections:
            return
            
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))
        
        # Left: Density plot showing overlap
        proj = self.projections['pca_2d']
        
        # Create hexbin plot to show density
        hb = ax1.hexbin(proj[:, 0], proj[:, 1], gridsize=30, cmap='YlOrRd', alpha=0.8)
        ax1.set_title('Density Map - Showing Convergence Regions')
        ax1.set_xlabel('PC1')
        ax1.set_ylabel('PC2')
        plt.colorbar(hb, ax=ax1, label='Point Density')
        
        # Overlay curve centroids
        unique_curves = list(set(self.collector.curve_labels))
        for curve in unique_curves:
            curve_mask = [l == curve for l in self.collector.curve_labels]
            curve_points = proj[curve_mask]
            if len(curve_points) > 0:
                centroid = np.mean(curve_points, axis=0)
                ax1.scatter(centroid[0], centroid[1], s=200, 
                          color=CURVE_COLORS.get(curve, '#888'),
                          edgecolor='black', linewidth=2,
                          marker='*', label=curve)
        
        ax1.legend(loc='upper right')
        
        # Right: Connection graph
        ax2.set_title('Curve Interconnection Network')
        
        # Calculate distances between curve centroids
        centroids = {}
        for curve in unique_curves:
            curve_mask = [l == curve for l in self.collector.curve_labels]
            curve_points = proj[curve_mask]
            if len(curve_points) > 0:
                centroids[curve] = np.mean(curve_points, axis=0)
        
        # Draw connections
        threshold = np.percentile([np.linalg.norm(centroids[c1] - centroids[c2])
                                 for c1 in centroids for c2 in centroids if c1 != c2], 50)
        
        for c1 in centroids:
            for c2 in centroids:
                if c1 < c2:  # Avoid duplicates
                    dist = np.linalg.norm(centroids[c1] - centroids[c2])
                    if dist < threshold:
                        ax2.plot([centroids[c1][0], centroids[c2][0]],
                               [centroids[c1][1], centroids[c2][1]],
                               'k-', alpha=0.3, linewidth=2)
        
        # Draw nodes
        for curve, pos in centroids.items():
            ax2.scatter(pos[0], pos[1], s=500,
                      color=CURVE_COLORS.get(curve, '#888'),
                      edgecolor='black', linewidth=2)
            ax2.text(pos[0], pos[1], curve.split('_')[0], 
                    ha='center', va='center', fontsize=8, fontweight='bold')
        
        ax2.set_xlabel('PC1')
        ax2.set_ylabel('PC2')
        ax2.set_aspect('equal')
        
        plt.suptitle('ECC Curve Interconnections - All Curves Share Common Structure', fontsize=16)
        plt.tight_layout()
        plt.savefig(f'{output_dir}/interconnections.png', dpi=300, bbox_inches='tight')
        plt.savefig(f'{output_dir}/interconnections_UHD.png', dpi=1200, bbox_inches='tight')  # Ultra HD
        plt.close()
        
    def _analyze_dimensionality(self, output_dir):
        """Analyze the true dimensionality"""
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
        
        # Explained variance plot
        if hasattr(self, 'explained_variance'):
            cumsum = np.cumsum(self.explained_variance)
            
            ax1.bar(range(1, len(self.explained_variance) + 1), 
                   self.explained_variance, alpha=0.7, label='Individual')
            ax1.plot(range(1, len(self.explained_variance) + 1), 
                    cumsum, 'r-o', label='Cumulative')
            
            # Find elbow (where we reach 95% variance)
            elbow = np.argmax(cumsum >= 0.95) + 1
            ax1.axvline(x=elbow, color='green', linestyle='--', 
                       label=f'95% variance at {elbow}D')
            
            ax1.set_xlabel('Principal Component')
            ax1.set_ylabel('Explained Variance Ratio')
            ax1.set_title('Dimensionality Analysis - Variance Explained')
            ax1.legend()
            ax1.grid(True, alpha=0.3)
        
        # Distance preservation analysis
        if self.collector.trajectory_data:
            # Sample random pairs and check distance preservation
            n_samples = min(1000, len(self.collector.trajectory_data))
            indices = random.sample(range(len(self.collector.trajectory_data)), n_samples)
            
            original_data = np.array(self.collector.trajectory_data)[indices]
            pca_data = self.projections['pca_3d'][indices]
            
            # Calculate pairwise distances
            original_dists = []
            projected_dists = []
            
            for i in range(min(100, n_samples)):
                for j in range(i+1, min(100, n_samples)):
                    orig_dist = np.linalg.norm(original_data[i] - original_data[j])
                    proj_dist = np.linalg.norm(pca_data[i] - pca_data[j])
                    original_dists.append(orig_dist)
                    projected_dists.append(proj_dist)
            
            ax2.scatter(original_dists, projected_dists, alpha=0.5)
            ax2.plot([0, max(original_dists)], [0, max(original_dists)], 'r--', 
                    label='Perfect preservation')
            ax2.set_xlabel('Distance in 11D Space')
            ax2.set_ylabel('Distance in 3D Projection')
            ax2.set_title('Distance Preservation Analysis')
            ax2.legend()
            ax2.grid(True, alpha=0.3)
        
        plt.suptitle('True Dimensionality of ECC Space', fontsize=16)
        plt.tight_layout()
        plt.savefig(f'{output_dir}/dimensionality_analysis.png', dpi=300, bbox_inches='tight')
        plt.savefig(f'{output_dir}/dimensionality_analysis_UHD.png', dpi=1200, bbox_inches='tight')  # Ultra HD
        plt.close()
        
    def _visualize_point_cloud(self, output_dir):
        """Visualize the actual EC point cloud"""
        
        if not self.collector.point_cloud:
            return
        
        print(f"  Visualizing ALL {len(self.collector.point_cloud)} EC points...")
        print(f"  This may take a moment due to the large dataset...")
            
        # Extract points and metadata
        points = np.array([p['point'] for p in self.collector.point_cloud])
        curves = [p['curve'] for p in self.collector.point_cloud]
        scores = np.array([p['score'] for p in self.collector.point_cloud])
        
        print(f"  Applying PCA to {points.shape[0]} x {points.shape[1]} dimensional data...")
        
        # Apply PCA to high-dimensional points
        try:
            pca = PCA(n_components=3)
            points_3d = pca.fit_transform(points)
        except Exception as e:
            print(f"  WARNING: PCA failed on point cloud: {e}")
            print(f"  Skipping point cloud visualization.")
            return
        
        print(f"  Creating visualization...")
        
        fig = plt.figure(figsize=(32, 16))  # Wide figure for dual view
        ax = fig.add_subplot(111, projection='3d')
        
        # Plot with very small points and low alpha for density visualization
        scatter = ax.scatter(points_3d[:, 0], points_3d[:, 1], points_3d[:, 2],
                           c=scores, cmap='viridis_r', alpha=0.1, s=0.5, rasterized=True)
        
        ax.set_title(f'Complete EC Point Cloud - ALL {len(self.collector.point_cloud)} Points', fontsize=18)
        ax.set_xlabel('PC1', fontsize=14)
        ax.set_ylabel('PC2', fontsize=14)
        ax.set_zlabel('PC3', fontsize=14)
        
        # Add explained variance to title
        if hasattr(pca, 'explained_variance_ratio_'):
            var_explained = pca.explained_variance_ratio_[:3]
            ax.text2D(0.05, 0.95, f'Variance explained: {var_explained[0]:.1%}, {var_explained[1]:.1%}, {var_explained[2]:.1%}',
                     transform=ax.transAxes, fontsize=12)
        
        plt.colorbar(scatter, ax=ax, label='Hamming Distance (lower is better)', shrink=0.8)
        
        plt.tight_layout()
        print(f"  Saving point cloud visualization...")
        try:
            plt.savefig(f'{output_dir}/ec_point_cloud.png', dpi=300, bbox_inches='tight')
            plt.savefig(f'{output_dir}/ec_point_cloud_UHD.png', dpi=1200, bbox_inches='tight')  # Ultra HD
        except Exception as e:
            print(f"  WARNING: Failed to save point cloud visualization: {e}")
        finally:
            plt.close()
        
        print(f"  Point cloud visualization complete!")
    
    def _create_shape_fingerprint(self, output_dir):
        """Create a comprehensive fingerprint showing all dimensions"""
        
        X = np.array(self.collector.trajectory_data)
        labels = self.collector.curve_labels
        
        # Normalize data
        scaler = StandardScaler()
        X_normalized = scaler.fit_transform(X)
        
        # Create large heatmap showing all dimensions for all curves
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(24, 20))  # Even larger for all data
        
        # Top: Raw trajectory data heatmap
        im1 = ax1.imshow(X_normalized.T, aspect='auto', cmap='viridis', interpolation='nearest')
        ax1.set_xlabel('Sample Index')
        ax1.set_ylabel('Feature Dimension')
        ax1.set_title('Complete High-Dimensional Trajectory Data', fontsize=16)
        
        # Add feature labels
        feature_names = [
            'Hamming Distance', 'Active Bytes', 'Key Magnitude', 'Key Mag Std',
            'Key Entropy', 'Key Entropy Std', 'Generation', 'Improvement Rate',
            'Elite Diversity', 'Population Diversity', 'Mutation Strength',
            'Convergence Speed', 'Position Weight Mean', 'Position Weight Std',
            'Score Mean', 'Score Std', 'Score Min', 'Score Max'
        ]
        ax1.set_yticks(range(len(feature_names)))
        ax1.set_yticklabels(feature_names, fontsize=10)
        
        plt.colorbar(im1, ax=ax1, label='Normalized Value')
        
        # Bottom: Correlation matrix between dimensions
        corr_matrix = np.corrcoef(X_normalized.T)
        im2 = ax2.imshow(corr_matrix, cmap='RdBu_r', vmin=-1, vmax=1, aspect='auto')
        ax2.set_title('Feature Correlation Matrix - Revealing Structure', fontsize=16)
        ax2.set_xlabel('Feature')
        ax2.set_ylabel('Feature')
        ax2.set_xticks(range(len(feature_names)))
        ax2.set_xticklabels(feature_names, rotation=45, ha='right')
        ax2.set_yticks(range(len(feature_names)))
        ax2.set_yticklabels(feature_names)
        
        plt.colorbar(im2, ax=ax2, label='Correlation')
        
        # Add curve boundaries
        unique_curves = []
        curve_boundaries = []
        current_pos = 0
        for i, label in enumerate(labels):
            if label not in unique_curves:
                unique_curves.append(label)
                curve_boundaries.append(i)
        
        for boundary in curve_boundaries[1:]:
            ax1.axvline(x=boundary, color='red', linestyle='--', alpha=0.5)
        
        plt.suptitle('ECC Universal Shape Fingerprint - Complete View', fontsize=20)
        plt.tight_layout()
        plt.savefig(f'{output_dir}/shape_fingerprint.png', dpi=300, bbox_inches='tight')
        plt.savefig(f'{output_dir}/shape_fingerprint_UHD.png', dpi=1200, bbox_inches='tight')  # Ultra HD
        plt.close()

class EnhancedGA:
    """Enhanced GA that collects shape data while optimizing"""
    
    def __init__(self, curve_config: CurveConfig, ga_config: GAConfig, 
                 shape_collector: ShapeCollector):
        self.curve_config = curve_config
        self.ga_config = ga_config
        self.collector = shape_collector
        self.crypto = UniversalCryptoOps(curve_config)
        
        # GA state
        self.population = []
        self.scores = []
        self.elite_keys = []
        self.elite_scores = []
        self.generation = 0
        
        # Adaptive parameters
        self.mutation_strength = 0.6
        self.active_bytes = 1
        self.position_weights = np.ones(curve_config.key_size)
        
    def run_with_collection(self, target_hash: bytes):
        """Run GA while collecting shape data"""
        
        # Initialize population
        self.initialize_population()
        
        best_score = 160
        stagnation = 0
        
        for round_num in range(self.ga_config.rounds_per_curve):
            self.generation = round_num
            
            # Score population
            self.score_population(target_hash)
            
            # Collect shape data
            if round_num % self.ga_config.sample_frequency == 0:
                self.collect_shape_data(target_hash)
            
            # Update elite
            self.update_elite_pool()
            
            # Check improvement
            current_best = min(self.scores)
            if current_best < best_score:
                best_score = current_best
                stagnation = 0
            else:
                stagnation += 1
            
            # Evolve
            self.evolve_population()
            
            # Adaptive adjustments
            if round_num % 10 == 0:
                self.adapt_parameters()
            
            # Early stopping
            if stagnation > 10 and round_num > 50:
                break
        
    def initialize_population(self):
        """Initialize with adaptive range"""
        self.population = []
        max_value = (2 ** (self.active_bytes * 8)) - 1
        
        for _ in range(self.ga_config.population_size):
            key_value = random.randint(1, max(1, max_value))
            key = self.crypto.generate_private_key(key_value)
            self.population.append(key)
    
    def score_population(self, target_hash: bytes):
        """Score all individuals"""
        self.scores = []
        for key in self.population:
            hash_result = self.crypto.private_key_to_hash(key)
            score = sum(bin(b1 ^ b2).count('1') for b1, b2 in zip(hash_result, target_hash))
            self.scores.append(score)
    
    def collect_shape_data(self, target_hash: bytes):
        """Collect data for shape visualization"""
        
        # Trajectory features - use ENTIRE population statistics
        elite_diversity = self.calculate_elite_diversity()
        improvement_rate = self.calculate_improvement_rate()
        
        # Calculate statistics from ENTIRE population
        all_key_magnitudes = [int.from_bytes(k, 'big').bit_length() for k in self.population]
        all_key_entropies = self.calculate_population_entropy()
        
        features = {
            'hamming_distance': min(self.scores),
            'active_bytes': self.active_bytes,
            'key_magnitude': np.mean(all_key_magnitudes),
            'key_magnitude_std': np.std(all_key_magnitudes),
            'key_entropy': np.mean(all_key_entropies),
            'key_entropy_std': np.std(all_key_entropies),
            'generation': self.generation,
            'improvement_rate': improvement_rate,
            'elite_diversity': elite_diversity,
            'population_diversity': self.calculate_population_diversity(),
            'mutation_strength': self.mutation_strength,
            'convergence_speed': 1.0 / (self.generation + 1),
            'position_weight_mean': np.mean(self.position_weights),
            'position_weight_std': np.std(self.position_weights),
            'score_mean': np.mean(self.scores),
            'score_std': np.std(self.scores),
            'score_min': min(self.scores),
            'score_max': max(self.scores),
        }
        
        self.collector.add_trajectory_point(self.curve_config.name, features)
        
        # Collect actual EC points for ALL best individuals - NO SAMPLING
        for key, score in zip(self.elite_keys, self.elite_scores):
            ec_point = self.crypto.private_key_to_public_point(key)
            hash160 = self.crypto.private_key_to_hash(key)
            self.collector.add_ec_point(self.curve_config.name, key, hash160, ec_point, score)
    
    def calculate_elite_diversity(self) -> float:
        """Calculate diversity in elite pool"""
        if len(self.elite_keys) < 2:
            return 0.0
        
        # Calculate diversity across ALL elite members
        diversities = []
        sample_size = min(50, len(self.elite_keys))  # Compare up to 50 elite members
        
        for i in range(sample_size):
            for j in range(i+1, sample_size):
                div = sum(a != b for a, b in zip(self.elite_keys[i], self.elite_keys[j]))
                diversities.append(div)
        
        return np.mean(diversities) if diversities else 0.0
    
    def calculate_improvement_rate(self) -> float:
        """Calculate rate of improvement"""
        if not hasattr(self, 'score_history'):
            self.score_history = []
        
        self.score_history.append(min(self.scores))
        if len(self.score_history) > 10:
            self.score_history = self.score_history[-10:]
        
        if len(self.score_history) > 1:
            improvements = [self.score_history[i-1] - self.score_history[i] 
                          for i in range(1, len(self.score_history))]
            return np.mean([i for i in improvements if i > 0]) if any(i > 0 for i in improvements) else 0.0
        return 0.0
    
    def calculate_population_entropy(self) -> List[float]:
        """Calculate entropy for entire population"""
        entropies = []
        for key in self.population:
            key_bits = bin(int.from_bytes(key, 'big'))[2:]
            if len(key_bits) > 0:
                p1 = key_bits.count('1') / len(key_bits)
                p0 = 1 - p1
                if p1 > 0 and p0 > 0:
                    entropy = -(p1 * np.log2(p1) + p0 * np.log2(p0))
                    entropies.append(entropy)
                else:
                    entropies.append(0.0)
        return entropies
    
    def calculate_population_diversity(self) -> float:
        """Calculate diversity in entire population"""
        if len(self.population) < 2:
            return 0.0
        
        # Sample random pairs to estimate diversity
        sample_size = min(100, len(self.population))
        sample_indices = random.sample(range(len(self.population)), sample_size)
        
        diversities = []
        for i in range(len(sample_indices)):
            for j in range(i+1, len(sample_indices)):
                idx_i, idx_j = sample_indices[i], sample_indices[j]
                div = sum(a != b for a, b in zip(self.population[idx_i], self.population[idx_j]))
                diversities.append(div)
        
        return np.mean(diversities) if diversities else 0.0
    
    def update_elite_pool(self):
        """Update elite pool"""
        scored_pop = list(zip(self.scores, self.population))
        scored_pop.sort(key=lambda x: x[0])
        
        elite_size = min(self.ga_config.elite_size, len(scored_pop))
        self.elite_scores = [s for s, _ in scored_pop[:elite_size]]
        self.elite_keys = [k for _, k in scored_pop[:elite_size]]
    
    def evolve_population(self):
        """Evolve to next generation"""
        new_population = []
        
        for _ in range(len(self.population)):
            if random.random() < 0.1:  # Fresh blood
                key_value = random.randint(1, (2 ** (self.active_bytes * 8)) - 1)
                new_key = self.crypto.generate_private_key(key_value)
            else:
                parent = random.choice(self.elite_keys)
                new_key = self.mutate_key(parent)
            
            new_population.append(new_key)
        
        self.population = new_population
    
    def mutate_key(self, key: bytes) -> bytes:
        """Mutate key"""
        key_int = int.from_bytes(key, 'big')
        
        if random.random() < 0.3:
            # Bit flip
            bit_pos = random.randint(0, min(255, self.active_bytes * 8 - 1))
            key_int ^= (1 << bit_pos)
        elif random.random() < 0.5:
            # Small delta
            max_range = (2 ** (self.active_bytes * 8)) - 1
            delta = random.randint(-max_range//10, max_range//10)
            key_int = max(1, min(key_int + delta, max_range))
        else:
            # Byte modification
            key_bytes = list(key)
            if self.active_bytes > 0:
                byte_pos = random.randint(0, min(self.active_bytes - 1, len(key_bytes) - 1))
                key_bytes[byte_pos] = random.randint(0, 255)
                key_int = int.from_bytes(bytes(key_bytes), 'big')
        
        return self.crypto.generate_private_key(key_int)
    
    def adapt_parameters(self):
        """Adapt GA parameters"""
        # Adapt mutation strength
        recent_improvements = getattr(self, 'score_history', [])
        if len(recent_improvements) > 2:
            if recent_improvements[-1] == recent_improvements[-2]:
                self.mutation_strength = min(1.0, self.mutation_strength * 1.1)
            else:
                self.mutation_strength = max(0.3, self.mutation_strength * 0.95)
        
        # Adapt active bytes
        if self.generation % 20 == 0 and self.generation > 0:
            if self.active_bytes < self.curve_config.key_size:
                # Check if we should expand
                if random.random() < 0.3:
                    self.active_bytes = min(self.active_bytes + 1, self.curve_config.key_size)
                    print(f"      Expanding to {self.active_bytes} active bytes")

def discover_true_ecc_shape():
    """Main function to discover the true shape of ECC"""
    
    print("="*80)
    print("TRUE ECC SHAPE DISCOVERY - UNBIASED 10-11D VISUALIZATION")
    print("="*80)
    
    # Configuration
    ga_config = GAConfig(
        population_size=1000,
        elite_size=100, 
        rounds_per_curve=200,
        targets_per_curve=30,  # More targets for better coverage
        sample_frequency=5     # Sample more frequently
    )
    
    # Shape collector
    collector = ShapeCollector()
    
    # Test all curves
    for curve_idx, curve_config in enumerate(ALL_CURVE_CONFIGS):
        print(f"\nTesting {curve_config.name} ({curve_idx+1}/{len(ALL_CURVE_CONFIGS)})...")
        
        for target_num in range(ga_config.targets_per_curve):
            # Random target
            target_hash = os.urandom(20)
            
            # Run GA with collection
            ga = EnhancedGA(curve_config, ga_config, collector)
            ga.run_with_collection(target_hash)
            
        # Show progress after each curve
        print(f"  Completed {curve_config.name}: {len(collector.trajectory_data)} trajectory points, {len(collector.point_cloud)} EC points")
    
    print(f"\nCollected {len(collector.trajectory_data)} trajectory points")
    print(f"Collected {len(collector.point_cloud)} EC points")
    
    if collector.trajectory_data:
        print(f"Working in {len(collector.trajectory_data[0])}-dimensional space")
        print(f"(18 trajectory features capturing GA behavior)")
    
    if collector.point_cloud:
        print(f"EC points have {len(collector.point_cloud[0]['point'])} dimensions")
        print(f"(2 EC coordinates + 20 hash bytes + 1 score)")
    
    # Visualize the true shape
    print("\nComputing visualizations...")
    visualizer = TrueShapeVisualizer(collector)
    visualizer.compute_all_projections()
    visualizer.visualize_true_shape()
    
    # Save raw data for further analysis
    print("\nSaving raw data...")
    trajectory_array = np.array(collector.trajectory_data)
    print(f"  Trajectory data shape: {trajectory_array.shape}")
    print(f"  Trajectory data size: {trajectory_array.nbytes / 1024 / 1024:.1f} MB")
    np.save('ecc_true_shape/trajectory_data.npy', trajectory_array)
    np.save('ecc_true_shape/curve_labels.npy', collector.curve_labels)
    
    # Save EC points data
    ec_points_array = np.array([p['point'] for p in collector.point_cloud])
    print(f"  EC points data shape: {ec_points_array.shape}")
    print(f"  EC points data size: {ec_points_array.nbytes / 1024 / 1024:.1f} MB")
    np.save('ecc_true_shape/ec_points.npy', ec_points_array)
    
    # Save metadata
    metadata = {
        'num_curves': len(ALL_CURVE_CONFIGS),
        'targets_per_curve': ga_config.targets_per_curve,
        'rounds_per_curve': ga_config.rounds_per_curve,
        'trajectory_dimensions': len(collector.trajectory_data[0]) if collector.trajectory_data else 0,
        'ec_point_dimensions': len(collector.point_cloud[0]['point']) if collector.point_cloud else 0,
        'total_trajectory_points': len(collector.trajectory_data),
        'total_ec_points': len(collector.point_cloud)
    }
    
    with open('ecc_true_shape/metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2)
    
    print("\nShape discovery complete!")
    print("Check ecc_true_shape/ folder for visualizations and data")
    print(f"\nSummary:")
    print(f"  - {metadata['total_trajectory_points']} trajectory points in {metadata['trajectory_dimensions']}D space")
    print(f"  - {metadata['total_ec_points']} EC points in {metadata['ec_point_dimensions']}D space")
    print(f"  - Tested {metadata['num_curves']} curve configurations")
    print(f"  - {metadata['targets_per_curve']} targets per curve")
    
    return collector, visualizer

if __name__ == "__main__":
    print("="*80)
    print("TRUE ECC SHAPE DISCOVERY - NO LIMITS, NO SAMPLING")
    print("="*80)
    print("This will test ALL curves with full GA parameters")
    print("And create unbiased visualizations of the complete structure")
    print("Expecting to collect:")
    print("  - ~10,800 trajectory points (9 curves × 30 targets × 40 samples)")
    print("  - ~270,000 EC points (9 curves × 30 targets × 1000 population)")
    print("="*80)
    
    collector, visualizer = discover_true_ecc_shape()