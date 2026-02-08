import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from scipy.stats import entropy, kstest
from sklearn.manifold import TSNE
from sklearn.decomposition import PCA
import seaborn as sns

# Run this after the main analysis to get deeper insights

def analyze_bitcoin_topology_advanced(analyzer):
    """Advanced topological analysis of Bitcoin security structure"""
    
    print("\n" + "="*50)
    print("ADVANCED TOPOLOGY ANALYSIS")
    print("="*50)
    
    # 1. Entropy Analysis
    print("\n1. ENTROPY ANALYSIS:")
    
    # Compute entropy of different mappings
    def compute_mapping_entropy(values, bins=100):
        hist, _ = np.histogram(values, bins=bins)
        # Normalize to probability distribution
        hist = hist / np.sum(hist)
        # Remove zeros to avoid log(0)
        hist = hist[hist > 0]
        return entropy(hist)
    
    # Private key entropy
    priv_entropy = compute_mapping_entropy(analyzer.private_keys)
    print(f"Private key entropy: {priv_entropy:.4f}")
    
    # Hash160 entropy
    hash_entropy = compute_mapping_entropy(analyzer.hash160_values)
    print(f"Hash160 entropy: {hash_entropy:.4f}")
    
    # Public key X coordinate entropy
    pub_x_entropy = compute_mapping_entropy([p[0] for p in analyzer.public_points if p])
    print(f"Public key X entropy: {pub_x_entropy:.4f}")
    
    # 2. Fractal Dimension Analysis
    print("\n2. FRACTAL DIMENSION ANALYSIS:")
    
    def estimate_fractal_dimension(points, max_scale=10):
        """Estimate fractal dimension using box-counting method"""
        points = np.array(points)
        # Normalize to unit cube
        points = (points - points.min(axis=0)) / (points.max(axis=0) - points.min(axis=0))
        
        scales = []
        counts = []
        
        for scale in range(1, max_scale):
            epsilon = 1.0 / (2**scale)
            # Count non-empty boxes
            bins = [np.arange(0, 1 + epsilon, epsilon) for _ in range(points.shape[1])]
            H, _ = np.histogramdd(points, bins=bins)
            count = np.sum(H > 0)
            if count > 0:
                scales.append(np.log(1/epsilon))
                counts.append(np.log(count))
        
        if len(scales) > 1:
            # Linear regression to estimate dimension
            coeffs = np.polyfit(scales, counts, 1)
            return coeffs[0]
        return None
    
    # Prepare 3D points (private key, public key x, hash160)
    points_3d = []
    for priv, pub, h160 in zip(analyzer.private_keys, analyzer.public_points, analyzer.hash160_values):
        if pub:
            x, _ = pub
            points_3d.append([
                float(priv) / float(0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141),
                float(x) / float(0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F),
                float(h160) / float(2**160)
            ])
    
    if len(points_3d) > 100:
        fractal_dim = estimate_fractal_dimension(points_3d[:1000])  # Subsample for speed
        if fractal_dim:
            print(f"Estimated fractal dimension: {fractal_dim:.4f}")
            print(f"(Reference: Line=1, Plane=2, Volume=3)")
    
    # 3. Manifold Learning
    print("\n3. MANIFOLD LEARNING (t-SNE):")
    
    if len(points_3d) > 100:
        # Subsample for t-SNE
        sample_indices = np.random.choice(len(points_3d), min(2000, len(points_3d)), replace=False)
        sample_points = np.array(points_3d)[sample_indices]
        
        # Apply t-SNE
        tsne = TSNE(n_components=2, perplexity=30, random_state=42)
        points_2d = tsne.fit_transform(sample_points)
        
        # Visualize
        plt.figure(figsize=(10, 8))
        scatter = plt.scatter(points_2d[:, 0], points_2d[:, 1], 
                            c=sample_points[:, 0], cmap='viridis', 
                            s=10, alpha=0.6)
        plt.colorbar(scatter, label='Private Key (normalized)')
        plt.title('t-SNE Projection of Bitcoin Security Space')
        plt.xlabel('t-SNE Component 1')
        plt.ylabel('t-SNE Component 2')
        plt.savefig('btc_tsne_projection.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("Saved t-SNE projection to btc_tsne_projection.png")
    
    # 4. Correlation Analysis
    print("\n4. CORRELATION STRUCTURE:")
    
    # Compute correlations
    corr_data = np.array(points_3d)
    correlations = np.corrcoef(corr_data.T)
    
    labels = ['Private Key', 'Public Key X', 'Hash160']
    print("\nCorrelation Matrix:")
    for i, label_i in enumerate(labels):
        for j, label_j in enumerate(labels):
            print(f"{label_i} vs {label_j}: {correlations[i, j]:.4f}")
    
    # Visualize correlation matrix
    plt.figure(figsize=(8, 6))
    sns.heatmap(correlations, annot=True, xticklabels=labels, yticklabels=labels, 
                cmap='coolwarm', center=0, vmin=-1, vmax=1)
    plt.title('Correlation Matrix of Bitcoin Security Components')
    plt.tight_layout()
    plt.savefig('btc_correlation_matrix.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 5. Distribution Tests
    print("\n5. DISTRIBUTION TESTS:")
    
    # Test if distributions are uniform
    def test_uniformity(values, name):
        # Normalize to [0, 1]
        values_norm = (values - np.min(values)) / (np.max(values) - np.min(values))
        # Kolmogorov-Smirnov test for uniformity
        statistic, p_value = kstest(values_norm, 'uniform')
        print(f"{name}: KS statistic = {statistic:.4f}, p-value = {p_value:.4f}")
        return p_value > 0.05
    
    priv_uniform = test_uniformity(np.array(analyzer.private_keys, dtype=float), "Private Keys")
    hash_uniform = test_uniformity(np.array(analyzer.hash160_values, dtype=float), "Hash160 Values")
    
    # 6. Phase Space Density
    print("\n6. PHASE SPACE DENSITY ANALYSIS:")
    
    # Create 2D histograms for phase space density
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    
    # Private key vs Public key X
    hist1, xedges1, yedges1 = np.histogram2d(
        corr_data[:, 0], corr_data[:, 1], bins=50
    )
    im1 = axes[0].imshow(hist1.T, origin='lower', aspect='auto', cmap='hot')
    axes[0].set_title('Private Key vs Public Key X Density')
    axes[0].set_xlabel('Private Key (normalized)')
    axes[0].set_ylabel('Public Key X (normalized)')
    plt.colorbar(im1, ax=axes[0])
    
    # Private key vs Hash160
    hist2, xedges2, yedges2 = np.histogram2d(
        corr_data[:, 0], corr_data[:, 2], bins=50
    )
    im2 = axes[1].imshow(hist2.T, origin='lower', aspect='auto', cmap='hot')
    axes[1].set_title('Private Key vs Hash160 Density')
    axes[1].set_xlabel('Private Key (normalized)')
    axes[1].set_ylabel('Hash160 (normalized)')
    plt.colorbar(im2, ax=axes[1])
    
    # Public key X vs Hash160
    hist3, xedges3, yedges3 = np.histogram2d(
        corr_data[:, 1], corr_data[:, 2], bins=50
    )
    im3 = axes[2].imshow(hist3.T, origin='lower', aspect='auto', cmap='hot')
    axes[2].set_title('Public Key X vs Hash160 Density')
    axes[2].set_xlabel('Public Key X (normalized)')
    axes[2].set_ylabel('Hash160 (normalized)')
    plt.colorbar(im3, ax=axes[2])
    
    plt.tight_layout()
    plt.savefig('btc_phase_space_density.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("Saved phase space density maps to btc_phase_space_density.png")
    
    # 7. Summary
    print("\n" + "="*50)
    print("TOPOLOGY CONCLUSIONS:")
    print("="*50)
    
    if fractal_dim and fractal_dim > 2.5:
        print("• High fractal dimension suggests complex, space-filling structure")
    else:
        print("• Lower fractal dimension suggests manifold-like structure")
    
    if priv_uniform and hash_uniform:
        print("• Components show uniform distributions (supports torus hypothesis)")
    else:
        print("• Non-uniform distributions indicate structured topology")
    
    if abs(correlations[0, 2]) < 0.1:
        print("• Low correlation between private keys and hash160 (good security)")
    else:
        print("• Some correlation detected between components")
    
    print("\nThe Bitcoin security structure appears to be a high-dimensional")
    print("manifold with torus-like topology but with additional complexity")
    print("from the elliptic curve structure and hash function.")

# To run this analysis, uncomment and execute:
# analyze_bitcoin_topology_advanced(analyzer)