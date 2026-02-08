import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import hashlib
from scipy.spatial import ConvexHull, Delaunay
from scipy.spatial.distance import pdist, squareform
from sklearn.decomposition import PCA
from sklearn.cluster import DBSCAN
from sklearn.neighbors import NearestNeighbors
import warnings
warnings.filterwarnings('ignore')

# Bitcoin secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
a = 0
b = 7

class BitcoinTrueGeometryFinder:
    def __init__(self, sample_size=10000):
        self.sample_size = sample_size
        self.point_cloud = None
        self.geometric_properties = {}
        
    def mod_inverse(self, a, m):
        """Modular inverse using extended Euclidean algorithm"""
        if a < 0:
            a = (a % m + m) % m
        g, x, _ = self.extended_gcd(a, m)
        if g != 1:
            raise Exception('Modular inverse does not exist')
        return x % m
    
    def extended_gcd(self, a, b):
        if a == 0:
            return b, 0, 1
        gcd, x1, y1 = self.extended_gcd(b % a, a)
        x = y1 - (b // a) * x1
        y = x1
        return gcd, x, y
    
    def point_add(self, p1, p2):
        """Add two points on the elliptic curve"""
        if p1 is None:
            return p2
        if p2 is None:
            return p1
        
        x1, y1 = p1
        x2, y2 = p2
        
        if x1 == x2:
            if y1 == y2:
                s = (3 * x1 * x1 + a) * self.mod_inverse(2 * y1, p) % p
            else:
                return None
        else:
            s = (y2 - y1) * self.mod_inverse(x2 - x1, p) % p
        
        x3 = (s * s - x1 - x2) % p
        y3 = (s * (x1 - x3) - y1) % p
        
        return (x3, y3)
    
    def scalar_mult(self, k, point):
        """Scalar multiplication on elliptic curve"""
        if k == 0:
            return None
        if k == 1:
            return point
        
        result = None
        addend = point
        
        while k:
            if k & 1:
                result = self.point_add(result, addend)
            addend = self.point_add(addend, addend)
            k >>= 1
        
        return result
    
    def hash160(self, data):
        """SHA256 followed by RIPEMD160"""
        sha256_hash = hashlib.sha256(data).digest()
        ripemd160 = hashlib.new('ripemd160')
        ripemd160.update(sha256_hash)
        return ripemd160.digest()
    
    def generate_point_cloud(self):
        """Generate 3D point cloud using all three components"""
        print("Generating Bitcoin security point cloud...")
        import random
        
        points = []
        for i in range(self.sample_size):
            if i % 1000 == 0:
                print(f"Processing {i}/{self.sample_size}")
            
            # Generate random private key
            priv_key = random.randint(1, n - 1)
            
            # Generate public key
            pub_point = self.scalar_mult(priv_key, (Gx, Gy))
            
            if pub_point:
                x_pub, y_pub = pub_point
                
                # Generate hash160
                prefix = b'\x02' if y_pub % 2 == 0 else b'\x03'
                pub_key_bytes = prefix + x_pub.to_bytes(32, 'big')
                h160 = self.hash160(pub_key_bytes)
                h160_int = int.from_bytes(h160, 'big')
                
                # Create normalized 3D point
                point = [
                    float(priv_key) / float(n),           # Private key normalized
                    float(x_pub) / float(p),              # Public key X normalized
                    float(h160_int) / float(2**160)       # Hash160 normalized
                ]
                points.append(point)
        
        self.point_cloud = np.array(points)
        print(f"Generated {len(self.point_cloud)} points in 3D space")
    
    def calculate_intrinsic_dimension(self):
        """Estimate the intrinsic dimension of the point cloud"""
        print("\nCalculating intrinsic dimension...")
        
        # Method 1: Correlation dimension
        def correlation_dimension(points, max_neighbors=100):
            nbrs = NearestNeighbors(n_neighbors=min(max_neighbors, len(points)-1))
            nbrs.fit(points)
            distances, _ = nbrs.kneighbors(points)
            
            # Log-log plot of cumulative distribution
            dims = []
            for k in range(2, min(50, len(points)//10)):
                r = distances[:, k]
                r = r[r > 0]  # Remove zeros
                if len(r) > 0:
                    # Estimate local dimension
                    log_r = np.log(r)
                    log_k = np.log(k)
                    dim = log_k / np.mean(log_r)
                    dims.append(dim)
            
            return np.median(dims) if dims else None
        
        # Method 2: PCA-based dimension
        pca = PCA()
        pca.fit(self.point_cloud)
        explained_var_ratio = pca.explained_variance_ratio_
        cumsum = np.cumsum(explained_var_ratio)
        effective_dim = np.argmax(cumsum > 0.95) + 1
        
        # Method 3: Maximum likelihood estimation
        corr_dim = correlation_dimension(self.point_cloud[:1000])  # Subsample for speed
        
        self.geometric_properties['pca_dimension'] = effective_dim
        self.geometric_properties['correlation_dimension'] = corr_dim
        self.geometric_properties['explained_variance'] = explained_var_ratio[:10]
        
        print(f"PCA effective dimension (95% variance): {effective_dim}")
        print(f"Correlation dimension: {corr_dim:.3f}" if corr_dim else "Could not compute")
        
        # Visualize PCA components
        plt.figure(figsize=(10, 6))
        plt.subplot(1, 2, 1)
        plt.plot(range(1, min(11, len(explained_var_ratio)+1)), 
                explained_var_ratio[:10], 'bo-')
        plt.xlabel('Principal Component')
        plt.ylabel('Explained Variance Ratio')
        plt.title('PCA Scree Plot')
        plt.grid(True)
        
        plt.subplot(1, 2, 2)
        plt.plot(range(1, min(11, len(cumsum)+1)), cumsum[:10], 'ro-')
        plt.axhline(y=0.95, color='g', linestyle='--', label='95% threshold')
        plt.xlabel('Number of Components')
        plt.ylabel('Cumulative Explained Variance')
        plt.title('Cumulative Variance Explained')
        plt.legend()
        plt.grid(True)
        
        plt.tight_layout()
        plt.savefig('btc_intrinsic_dimension.png', dpi=300, bbox_inches='tight')
        plt.close()
    
    def analyze_topology(self):
        """Analyze topological properties without assumptions"""
        print("\nAnalyzing topological properties...")
        
        # 1. Convex hull analysis
        print("Computing convex hull...")
        hull = ConvexHull(self.point_cloud)
        self.geometric_properties['hull_volume'] = hull.volume
        self.geometric_properties['hull_area'] = hull.area
        self.geometric_properties['num_hull_vertices'] = len(hull.vertices)
        self.geometric_properties['num_hull_faces'] = len(hull.simplices)
        
        # 2. Density analysis
        print("Analyzing density distribution...")
        nbrs = NearestNeighbors(n_neighbors=10)
        nbrs.fit(self.point_cloud)
        distances, _ = nbrs.kneighbors(self.point_cloud)
        local_density = 1.0 / (distances.mean(axis=1) + 1e-10)
        
        self.geometric_properties['density_mean'] = local_density.mean()
        self.geometric_properties['density_std'] = local_density.std()
        self.geometric_properties['density_ratio'] = local_density.max() / local_density.min()
        
        # 3. Clustering analysis
        print("Detecting natural clusters...")
        clustering = DBSCAN(eps=0.05, min_samples=50).fit(self.point_cloud)
        n_clusters = len(set(clustering.labels_)) - (1 if -1 in clustering.labels_ else 0)
        n_noise = list(clustering.labels_).count(-1)
        
        self.geometric_properties['num_clusters'] = n_clusters
        self.geometric_properties['noise_points'] = n_noise
        
        print(f"Found {n_clusters} natural clusters")
        print(f"Noise points: {n_noise}")
    
    def analyze_curvature(self):
        """Analyze local curvature properties"""
        print("\nAnalyzing curvature...")
        
        # Sample points for curvature analysis
        sample_size = min(500, len(self.point_cloud))
        sample_indices = np.random.choice(len(self.point_cloud), sample_size, replace=False)
        
        curvatures = []
        for idx in sample_indices:
            # Find nearest neighbors
            nbrs = NearestNeighbors(n_neighbors=20)
            nbrs.fit(self.point_cloud)
            distances, indices = nbrs.kneighbors([self.point_cloud[idx]])
            
            # Local PCA to estimate curvature
            local_points = self.point_cloud[indices[0]]
            local_pca = PCA(n_components=3)
            local_pca.fit(local_points)
            
            # Curvature estimated from eigenvalue ratios
            eigenvalues = local_pca.explained_variance_
            if eigenvalues[0] > 0:
                curvature = (eigenvalues[1] + eigenvalues[2]) / eigenvalues[0]
                curvatures.append(curvature)
        
        self.geometric_properties['mean_curvature'] = np.mean(curvatures)
        self.geometric_properties['curvature_std'] = np.std(curvatures)
        
        print(f"Mean curvature: {np.mean(curvatures):.4f}")
        print(f"Curvature std: {np.std(curvatures):.4f}")
    
    def visualize_true_geometry(self):
        """Create multiple visualizations of the true geometry"""
        print("\nVisualizing true geometry...")
        
        # 1. Raw point cloud
        fig = plt.figure(figsize=(20, 15))
        
        # 3D scatter plot
        ax1 = fig.add_subplot(2, 3, 1, projection='3d')
        sample_indices = np.random.choice(len(self.point_cloud), 
                                        min(5000, len(self.point_cloud)), 
                                        replace=False)
        sample_points = self.point_cloud[sample_indices]
        
        scatter = ax1.scatter(sample_points[:, 0], sample_points[:, 1], sample_points[:, 2],
                            c=sample_points[:, 0], cmap='viridis', s=1, alpha=0.6)
        ax1.set_xlabel('Private Key (normalized)')
        ax1.set_ylabel('Public Key X (normalized)')
        ax1.set_zlabel('Hash160 (normalized)')
        ax1.set_title('Raw Point Cloud')
        
        # 2. Convex hull
        ax2 = fig.add_subplot(2, 3, 2, projection='3d')
        hull = ConvexHull(sample_points)
        for simplex in hull.simplices[:100]:  # Limit for visualization
            triangle = sample_points[simplex]
            poly3d = [[triangle[j] for j in range(3)]]
            ax2.add_collection3d(Axes3D.art3d.Poly3DCollection(poly3d, alpha=0.1))
        ax2.scatter(sample_points[:, 0], sample_points[:, 1], sample_points[:, 2],
                   s=0.1, alpha=0.3, c='blue')
        ax2.set_xlabel('Private Key')
        ax2.set_ylabel('Public Key X')
        ax2.set_zlabel('Hash160')
        ax2.set_title('Convex Hull Structure')
        
        # 3. Density visualization
        ax3 = fig.add_subplot(2, 3, 3, projection='3d')
        nbrs = NearestNeighbors(n_neighbors=10)
        nbrs.fit(sample_points)
        distances, _ = nbrs.kneighbors(sample_points)
        density = 1.0 / (distances.mean(axis=1) + 1e-10)
        
        scatter3 = ax3.scatter(sample_points[:, 0], sample_points[:, 1], sample_points[:, 2],
                              c=density, cmap='hot', s=1, alpha=0.6)
        ax3.set_xlabel('Private Key')
        ax3.set_ylabel('Public Key X')
        ax3.set_zlabel('Hash160')
        ax3.set_title('Density Distribution')
        plt.colorbar(scatter3, ax=ax3, label='Local Density')
        
        # 4-6. 2D projections
        projections = [
            ('Private Key', 'Public Key X', 0, 1),
            ('Private Key', 'Hash160', 0, 2),
            ('Public Key X', 'Hash160', 1, 2)
        ]
        
        for i, (xlabel, ylabel, idx1, idx2) in enumerate(projections):
            ax = fig.add_subplot(2, 3, 4 + i)
            ax.hexbin(self.point_cloud[:, idx1], self.point_cloud[:, idx2], 
                     gridsize=50, cmap='YlOrRd')
            ax.set_xlabel(xlabel)
            ax.set_ylabel(ylabel)
            ax.set_title(f'{xlabel} vs {ylabel}')
        
        plt.tight_layout()
        plt.savefig('btc_true_geometry_visualization.png', dpi=300, bbox_inches='tight')
        plt.close()
    
    def identify_geometric_signature(self):
        """Identify the geometric signature of the structure"""
        print("\n" + "="*50)
        print("GEOMETRIC SIGNATURE ANALYSIS")
        print("="*50)
        
        # Analyze properties to identify shape
        dim = self.geometric_properties.get('correlation_dimension', 3)
        pca_dim = self.geometric_properties.get('pca_dimension', 3)
        clusters = self.geometric_properties.get('num_clusters', 0)
        density_ratio = self.geometric_properties.get('density_ratio', 1)
        mean_curv = self.geometric_properties.get('mean_curvature', 0)
        
        print(f"\nKey Geometric Properties:")
        print(f"- Intrinsic dimension: {dim:.2f}")
        print(f"- PCA effective dimension: {pca_dim}")
        print(f"- Natural clusters: {clusters}")
        print(f"- Density variation: {density_ratio:.2f}x")
        print(f"- Mean curvature: {mean_curv:.4f}")
        
        # Geometric interpretation
        print("\nGeometric Interpretation:")
        
        if 1.8 < dim < 2.2 and pca_dim <= 2:
            print("• Structure is essentially 2-dimensional (surface-like)")
            if mean_curv < 0.1:
                print("• Low curvature suggests flat or cylindrical topology")
            else:
                print("• Significant curvature indicates closed surface")
        elif 2.5 < dim < 3:
            print("• Structure has fractal properties between 2D and 3D")
        elif dim >= 3:
            print("• Structure fills 3D space volumetrically")
        
        if density_ratio > 10:
            print("• High density variation indicates non-uniform structure")
        else:
            print("• Relatively uniform density distribution")
        
        if clusters > 1:
            print(f"• Multiple components detected ({clusters} clusters)")
        else:
            print("• Single connected component")
        
        # Save detailed analysis
        with open('btc_geometric_signature.txt', 'w') as f:
            f.write("BITCOIN SECURITY GEOMETRIC SIGNATURE\n")
            f.write("="*50 + "\n\n")
            for key, value in self.geometric_properties.items():
                f.write(f"{key}: {value}\n")
    
    def test_specific_hypotheses(self):
        """Test specific geometric hypotheses based on initial findings"""
        print("\nTesting specific geometric hypotheses...")
        
        # Test 1: Is it a product space (S1 × S1 × S1)?
        # Check if coordinates are independent
        corr_matrix = np.corrcoef(self.point_cloud.T)
        max_correlation = np.max(np.abs(corr_matrix[np.triu_indices(3, k=1)]))
        
        print(f"\nIndependence test (product space):")
        print(f"Maximum correlation between axes: {max_correlation:.4f}")
        if max_correlation < 0.1:
            print("→ Supports product space hypothesis (S¹ × S¹ × S¹)")
        
        # Test 2: Periodic structure test
        # Check for periodicity in each dimension
        for i, name in enumerate(['Private Key', 'Public Key X', 'Hash160']):
            fft = np.fft.fft(self.point_cloud[:, i])
            power = np.abs(fft)**2
            # Look for dominant frequencies
            freqs = np.fft.fftfreq(len(power))
            dominant_freq_idx = np.argmax(power[1:len(power)//2]) + 1
            if power[dominant_freq_idx] > np.mean(power) * 10:
                print(f"\n{name} shows periodicity at frequency {freqs[dominant_freq_idx]:.4f}")
    
    def run_complete_analysis(self):
        """Run the complete unbiased geometric analysis"""
        self.generate_point_cloud()
        self.calculate_intrinsic_dimension()
        self.analyze_topology()
        self.analyze_curvature()
        self.visualize_true_geometry()
        self.test_specific_hypotheses()
        self.identify_geometric_signature()
        
        print("\n" + "="*50)
        print("ANALYSIS COMPLETE!")
        print("Check the generated files for visualizations and detailed results.")
        print("="*50)

# Run the unbiased analysis
if __name__ == "__main__":
    finder = BitcoinTrueGeometryFinder(sample_size=10000)
    finder.run_complete_analysis()