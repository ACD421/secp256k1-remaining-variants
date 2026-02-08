#!/usr/bin/env python3
"""
ULTIMATE FIBER STRUCTURE ANALYSIS
Going for broke - testing EVERYTHING about the trapped orbit structure
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import matplotlib.gridspec as gridspec
import os
from datetime import datetime
import random
from multiprocessing import Pool, cpu_count, freeze_support, shared_memory
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore')

if __name__ == '__main__':
    freeze_support()

# secp256k1 parameters
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F

# Try gmpy2 for SPEED
try:
    import gmpy2
    GMPY_AVAILABLE = True
    N_gmpy = gmpy2.mpz(N)
    
    # Pre-compute ALL the operations
    ADD_N128 = gmpy2.mpz(N // 128)
    ADD_N256 = gmpy2.mpz(N // 256)
    ADD_N512 = gmpy2.mpz(N // 512)
    ADD_N1024 = gmpy2.mpz(N // 1024)
    ADD_N65536 = gmpy2.mpz(N // 65536)
    MUL_2 = gmpy2.mpz(2)
    MUL_3 = gmpy2.mpz(3)
    MUL_5 = gmpy2.mpz(5)
    INV_2 = gmpy2.invert(2, N_gmpy)
    
    print("✅ GMPY2 loaded - MAXIMUM SPEED!")
except:
    GMPY_AVAILABLE = False
    print("⚠️ No GMPY2 - will be slower")

def key_to_torus_coords(key, R=3.0, r=1.0):
    """Map key to torus coordinates"""
    theta = (key % (N // 256)) / (N // 256) * 2 * np.pi
    phi = ((key // (N // 256)) % 256) / 256 * 2 * np.pi
    
    x = (R + r * np.cos(phi)) * np.cos(theta)
    y = (R + r * np.cos(phi)) * np.sin(theta)
    z = r * np.sin(phi)
    
    return x, y, z, theta, phi

def get_fiber_id(key):
    """Get which vertical fiber/band a key belongs to"""
    # The theta coordinate determines the fiber
    theta_normalized = (key % (N // 256)) / (N // 256)
    # Quantize to 256 fibers
    return int(theta_normalized * 256)

def mega_orbit_trace(args):
    """Trace orbit with multiple operations up to MILLIONS of steps"""
    start_key, operation, max_steps = args
    
    # Define operations
    if GMPY_AVAILABLE:
        ops = {
            'add_n/128': lambda x: int((gmpy2.mpz(x) + ADD_N128) % N_gmpy),
            'add_n/256': lambda x: int((gmpy2.mpz(x) + ADD_N256) % N_gmpy),
            'add_n/512': lambda x: int((gmpy2.mpz(x) + ADD_N512) % N_gmpy),
            'add_n/1024': lambda x: int((gmpy2.mpz(x) + ADD_N1024) % N_gmpy),
            'add_n/65536': lambda x: int((gmpy2.mpz(x) + ADD_N65536) % N_gmpy),
            'double': lambda x: int((gmpy2.mpz(x) * MUL_2) % N_gmpy),
            'triple': lambda x: int((gmpy2.mpz(x) * MUL_3) % N_gmpy),
            'times_5': lambda x: int((gmpy2.mpz(x) * MUL_5) % N_gmpy),
            'half': lambda x: int((gmpy2.mpz(x) * INV_2) % N_gmpy),
        }
    else:
        ops = {
            'add_n/256': lambda x: (x + N // 256) % N,
            'double': lambda x: (x * 2) % N,
            # Add more as needed
        }
    
    op_func = ops.get(operation, lambda x: (x + N // 256) % N)
    
    # Track everything
    seen = {}
    current = start_key
    fiber_changes = 0
    prev_fiber = get_fiber_id(current)
    
    # Sample coordinates for visualization
    sample_interval = max_steps // 1000 if max_steps > 1000 else 1
    path_sample = []
    
    for step in range(max_steps):
        if current in seen:
            # FOUND CYCLE!
            cycle_start = seen[current]
            return {
                'start_key': start_key,
                'operation': operation,
                'closed': True,
                'orbit_length': step,
                'cycle_start': cycle_start,
                'cycle_length': step - cycle_start,
                'fiber_changes': fiber_changes,
                'start_fiber': get_fiber_id(start_key),
                'path_sample': path_sample
            }
        
        seen[current] = step
        
        # Sample path
        if step % sample_interval == 0:
            _, _, _, theta, phi = key_to_torus_coords(current)
            path_sample.append((theta, phi))
        
        # Check fiber changes
        current_fiber = get_fiber_id(current)
        if current_fiber != prev_fiber:
            fiber_changes += 1
            prev_fiber = current_fiber
        
        # Apply operation
        current = op_func(current)
        
        # Progress updates for long traces
        if step > 0 and step % 100000 == 0:
            print(f"   {operation}: {step:,} steps, {fiber_changes} fiber changes")
    
    # Didn't close
    return {
        'start_key': start_key,
        'operation': operation,
        'closed': False,
        'orbit_length': max_steps,
        'cycle_length': -1,
        'fiber_changes': fiber_changes,
        'start_fiber': get_fiber_id(start_key),
        'final_fiber': get_fiber_id(current),
        'path_sample': path_sample
    }

def analyze_fiber_boundaries():
    """Map the exact boundaries between fibers"""
    print("\n🔬 Analyzing fiber boundaries...")
    
    boundaries = []
    
    # Test keys near fiber boundaries
    for fiber in range(256):
        # Theoretical boundary
        boundary = fiber * (N // 256)
        
        # Test keys around boundary
        for offset in [-10, -1, 0, 1, 10]:
            key = (boundary + offset) % N
            fiber_id = get_fiber_id(key)
            
            # Apply operations and see if fiber changes
            results = {}
            
            # Test add_n/256
            new_key = (key + N // 256) % N
            new_fiber = get_fiber_id(new_key)
            results['add_n/256'] = (new_fiber != fiber_id)
            
            # Test doubling
            new_key = (key * 2) % N
            new_fiber = get_fiber_id(new_key)
            results['double'] = (new_fiber != fiber_id)
            
            boundaries.append({
                'fiber': fiber,
                'offset': offset,
                'key': key,
                'fiber_id': fiber_id,
                'escapes': results
            })
    
    return boundaries

def analyze_inter_fiber_connections(n_samples=1000):
    """Find which operations can jump between fibers"""
    print("\n🌉 Finding inter-fiber connections...")
    
    connections = defaultdict(set)
    
    operations = {
        'add_n/256': lambda x: (x + N // 256) % N,
        'add_n/128': lambda x: (x + N // 128) % N,
        'double': lambda x: (x * 2) % N,
        'triple': lambda x: (x * 3) % N,
        'square': lambda x: (x * x) % N,
        'inv': lambda x: pow(x, N-2, N) if x != 0 else 0,
    }
    
    for _ in range(n_samples):
        key = random.randint(1, N-1)
        start_fiber = get_fiber_id(key)
        
        for op_name, op_func in operations.items():
            try:
                new_key = op_func(key)
                end_fiber = get_fiber_id(new_key)
                
                if start_fiber != end_fiber:
                    connections[op_name].add((start_fiber, end_fiber))
            except:
                pass
    
    return connections

def create_mega_visualizations(results, boundaries, connections, output_dir):
    """Create comprehensive visualizations of everything"""
    print("\n🎨 Creating ULTIMATE visualizations...")
    
    # Create giant figure with subplots
    fig = plt.figure(figsize=(24, 20))
    gs = gridspec.GridSpec(4, 3, figure=fig)
    
    # 1. Orbit closure by operation
    ax1 = fig.add_subplot(gs[0, 0])
    
    op_results = defaultdict(lambda: {'closed': 0, 'open': 0})
    for r in results:
        if r['closed']:
            op_results[r['operation']]['closed'] += 1
        else:
            op_results[r['operation']]['open'] += 1
    
    operations = list(op_results.keys())
    closed_counts = [op_results[op]['closed'] for op in operations]
    open_counts = [op_results[op]['open'] for op in operations]
    
    x = np.arange(len(operations))
    width = 0.35
    
    ax1.bar(x - width/2, closed_counts, width, label='Closed', color='green')
    ax1.bar(x + width/2, open_counts, width, label='Open', color='red')
    ax1.set_xlabel('Operation')
    ax1.set_ylabel('Count')
    ax1.set_title('Orbit Closure by Operation')
    ax1.set_xticks(x)
    ax1.set_xticklabels(operations, rotation=45, ha='right')
    ax1.legend()
    
    # 2. Cycle lengths for closed orbits
    ax2 = fig.add_subplot(gs[0, 1])
    
    closed_orbits = [r for r in results if r['closed']]
    if closed_orbits:
        cycle_data = defaultdict(list)
        for r in closed_orbits:
            cycle_data[r['operation']].append(r['cycle_length'])
        
        # Box plot
        ax2.boxplot([cycle_data[op] for op in operations if op in cycle_data],
                    labels=[op for op in operations if op in cycle_data])
        ax2.set_ylabel('Cycle length')
        ax2.set_title('Cycle Length Distribution')
        ax2.set_yscale('log')
        ax2.tick_params(axis='x', rotation=45)
    
    # 3. Fiber changes visualization
    ax3 = fig.add_subplot(gs[0, 2])
    
    fiber_change_data = defaultdict(list)
    for r in results:
        fiber_change_data[r['operation']].append(r['fiber_changes'])
    
    ax3.boxplot([fiber_change_data[op] for op in operations],
                labels=operations)
    ax3.set_ylabel('Fiber changes')
    ax3.set_title('Fiber Jumping by Operation')
    ax3.tick_params(axis='x', rotation=45)
    
    # 4. Fiber connection network
    ax4 = fig.add_subplot(gs[1, :])
    
    # Create network visualization of fiber connections
    if connections:
        # Find most connected operation
        best_op = max(connections.keys(), key=lambda k: len(connections[k]))
        
        # Create adjacency matrix for best operation
        adj_matrix = np.zeros((256, 256))
        for start, end in connections[best_op]:
            adj_matrix[start, end] = 1
        
        im4 = ax4.imshow(adj_matrix, cmap='hot', aspect='auto')
        ax4.set_xlabel('End fiber')
        ax4.set_ylabel('Start fiber')
        ax4.set_title(f'Fiber Connections: {best_op} operation')
        plt.colorbar(im4, ax=ax4)
    
    # 5. Sample paths on torus (unwrapped)
    ax5 = fig.add_subplot(gs[2, 0])
    
    # Plot paths from different operations
    colors = plt.cm.rainbow(np.linspace(0, 1, len(operations)))
    
    for op, color in zip(operations, colors):
        op_results = [r for r in results if r['operation'] == op and r['path_sample']]
        if op_results and op_results[0]['path_sample']:
            path = op_results[0]['path_sample'][:500]  # First 500 points
            thetas, phis = zip(*path)
            ax5.plot(thetas, phis, color=color, alpha=0.6, linewidth=1, label=op)
    
    ax5.set_xlabel('θ')
    ax5.set_ylabel('φ')
    ax5.set_title('Orbit Paths by Operation')
    ax5.legend(fontsize=8)
    ax5.grid(True, alpha=0.3)
    
    # 6. Fiber escape analysis
    ax6 = fig.add_subplot(gs[2, 1])
    
    escape_counts = defaultdict(int)
    for b in boundaries:
        for op, escapes in b['escapes'].items():
            if escapes:
                escape_counts[op] += 1
    
    if escape_counts:
        ops = list(escape_counts.keys())
        counts = list(escape_counts.values())
        ax6.bar(ops, counts)
        ax6.set_xlabel('Operation')
        ax6.set_ylabel('Boundary escapes')
        ax6.set_title('Fiber Escape Capability')
    
    # 7. 3D Torus with fiber structure
    ax7 = fig.add_subplot(gs[2, 2], projection='3d')
    
    # Draw torus
    u = np.linspace(0, 2 * np.pi, 30)
    v = np.linspace(0, 2 * np.pi, 30)
    U, V = np.meshgrid(u, v)
    
    R, r = 3.0, 1.0
    X = (R + r * np.cos(V)) * np.cos(U)
    Y = (R + r * np.cos(V)) * np.sin(U)
    Z = r * np.sin(V)
    
    ax7.plot_surface(X, Y, Z, alpha=0.1, color='gray')
    
    # Highlight some fibers
    for fiber in range(0, 256, 32):  # Every 32nd fiber
        theta = fiber / 256 * 2 * np.pi
        phi_range = np.linspace(0, 2 * np.pi, 100)
        
        x = (R + r * np.cos(phi_range)) * np.cos(theta)
        y = (R + r * np.cos(phi_range)) * np.sin(theta)
        z = r * np.sin(phi_range)
        
        ax7.plot(x, y, z, linewidth=2, alpha=0.8)
    
    ax7.set_title('Fiber Structure on Torus')
    ax7.set_box_aspect([1,1,0.3])
    
    # 8. Operation effectiveness heatmap
    ax8 = fig.add_subplot(gs[3, :2])
    
    # Create effectiveness matrix
    effectiveness = np.zeros((len(operations), 4))
    
    for i, op in enumerate(operations):
        op_results = [r for r in results if r['operation'] == op]
        if op_results:
            # Closure rate
            closure_rate = sum(1 for r in op_results if r['closed']) / len(op_results)
            effectiveness[i, 0] = closure_rate
            
            # Average fiber changes
            avg_changes = np.mean([r['fiber_changes'] for r in op_results])
            effectiveness[i, 1] = avg_changes
            
            # Average cycle length (for closed)
            closed = [r['cycle_length'] for r in op_results if r['closed']]
            effectiveness[i, 2] = np.log10(np.mean(closed)) if closed else 0
            
            # Fiber diversity
            fibers = set()
            for r in op_results:
                fibers.add(r['start_fiber'])
                if 'final_fiber' in r:
                    fibers.add(r['final_fiber'])
            effectiveness[i, 3] = len(fibers) / 256
    
    im8 = ax8.imshow(effectiveness.T, cmap='viridis', aspect='auto')
    ax8.set_xticks(range(len(operations)))
    ax8.set_xticklabels(operations, rotation=45, ha='right')
    ax8.set_yticks(range(4))
    ax8.set_yticklabels(['Closure rate', 'Avg fiber jumps', 'Log10(cycle len)', 'Fiber diversity'])
    ax8.set_title('Operation Effectiveness Matrix')
    
    # Add values as text
    for i in range(len(operations)):
        for j in range(4):
            text = ax8.text(i, j, f'{effectiveness[i, j]:.2f}',
                           ha="center", va="center", color="white", fontsize=8)
    
    plt.colorbar(im8, ax=ax8)
    
    # 9. Key findings text
    ax9 = fig.add_subplot(gs[3, 2])
    ax9.axis('off')
    
    findings_text = "🔍 KEY FINDINGS:\n\n"
    
    # Find best operations
    if closed_orbits:
        shortest_cycle = min(closed_orbits, key=lambda r: r['cycle_length'])
        findings_text += f"✓ Shortest cycle: {shortest_cycle['cycle_length']} steps\n"
        findings_text += f"  Operation: {shortest_cycle['operation']}\n\n"
    
    # Fiber escape analysis
    total_escapes = sum(r['fiber_changes'] for r in results)
    if total_escapes > 0:
        findings_text += f"✓ Fiber escapes detected!\n"
        best_escape_op = max(operations, key=lambda op: 
                            sum(r['fiber_changes'] for r in results if r['operation'] == op))
        findings_text += f"  Best: {best_escape_op}\n\n"
    else:
        findings_text += "✗ Keys trapped in fibers!\n\n"
    
    # Add more findings
    findings_text += f"Total experiments: {len(results)}\n"
    findings_text += f"Operations tested: {len(operations)}\n"
    
    ax9.text(0.1, 0.9, findings_text, transform=ax9.transAxes, 
             fontsize=10, verticalalignment='top', fontfamily='monospace')
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'ultimate_fiber_analysis.png'), 
                dpi=300, bbox_inches='tight')
    plt.close()
    
    print("💾 Saved: ultimate_fiber_analysis.png")

def main():
    print("🚀 ULTIMATE FIBER STRUCTURE ANALYSIS")
    print("=" * 60)
    print("Going for broke - testing EVERYTHING!")
    
    # Setup
    output_dir = f"ultimate_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    os.makedirs(output_dir, exist_ok=True)
    print(f"📁 Output directory: {output_dir}")
    
    # CPU setup
    n_workers = min(cpu_count() - 2, 16)  # Cap at 16 to avoid memory issues
    print(f"⚡ Using {n_workers} workers")
    
    # Test configurations
    operations = [
        'add_n/128',
        'add_n/256', 
        'add_n/512',
        'add_n/1024',
        'add_n/65536',
        'double',
        'triple',
        'times_5',
        'half'
    ]
    
    # Generate test cases
    print("\n📋 Preparing test matrix...")
    test_cases = []
    
    # Test each operation with different keys
    for op in operations:
        # Random keys
        for _ in range(5):
            key = random.randint(1, N-1)
            test_cases.append((key, op, 1000000))  # 1 MILLION steps!
        
        # Keys from different fibers
        for fiber in [0, 64, 128, 192, 255]:
            key = fiber * (N // 256) + random.randint(0, N // 256 - 1)
            test_cases.append((key, op, 1000000))
    
    print(f"   - Testing {len(operations)} operations")
    print(f"   - {len(test_cases)} total experiments")
    print(f"   - Up to 1,000,000 steps each!")
    
    # WARNING
    print("\n⚠️  WARNING: This will take significant time!")
    print("   Tracing millions of steps for each orbit...")
    input("   Press Enter to UNLEASH THE BEAST... ")
    
    # Run mega orbit traces
    print("\n🌀 Tracing orbits...")
    start_time = datetime.now()
    
    with Pool(processes=n_workers) as pool:
        results = pool.map(mega_orbit_trace, test_cases)
    
    elapsed = (datetime.now() - start_time).total_seconds()
    print(f"✅ Orbit tracing complete in {elapsed:.1f} seconds")
    
    # Analyze fiber boundaries
    boundaries = analyze_fiber_boundaries()
    
    # Find inter-fiber connections
    connections = analyze_inter_fiber_connections(n_samples=2000)
    
    # Print summary
    print("\n📊 RESULTS SUMMARY:")
    
    closed_count = sum(1 for r in results if r['closed'])
    print(f"   - Closed orbits: {closed_count}/{len(results)}")
    
    if closed_count > 0:
        cycle_lengths = [r['cycle_length'] for r in results if r['closed']]
        print(f"   - Min cycle: {min(cycle_lengths):,}")
        print(f"   - Max cycle: {max(cycle_lengths):,}")
        print(f"   - Average: {np.mean(cycle_lengths):,.1f}")
    
    # Fiber analysis
    total_fiber_changes = sum(r['fiber_changes'] for r in results)
    print(f"\n🌉 FIBER ANALYSIS:")
    print(f"   - Total fiber changes: {total_fiber_changes}")
    
    for op in operations:
        op_changes = sum(r['fiber_changes'] for r in results if r['operation'] == op)
        if op_changes > 0:
            print(f"   - {op}: {op_changes} fiber escapes!")
    
    # Create visualizations
    create_mega_visualizations(results, boundaries, connections, output_dir)
    
    # Generate detailed report
    report = f"""# ULTIMATE FIBER STRUCTURE REPORT
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## CONFIGURATION:
- Operations tested: {', '.join(operations)}
- Max steps per orbit: 1,000,000
- Total experiments: {len(results)}

## ORBIT CLOSURE:
- Closed orbits found: {closed_count}
- Open orbits: {len(results) - closed_count}

## CYCLE LENGTHS:
"""
    
    if closed_count > 0:
        for op in operations:
            op_cycles = [r['cycle_length'] for r in results if r['closed'] and r['operation'] == op]
            if op_cycles:
                report += f"\n{op}:\n"
                report += f"  - Count: {len(op_cycles)}\n"
                report += f"  - Min: {min(op_cycles):,}\n"
                report += f"  - Max: {max(op_cycles):,}\n"
                report += f"  - Average: {np.mean(op_cycles):,.1f}\n"
    
    report += f"""
## FIBER STRUCTURE:
- Total fiber changes: {total_fiber_changes}
- Operations that escape fibers:
"""
    
    for op in operations:
        op_changes = sum(r['fiber_changes'] for r in results if r['operation'] == op)
        if op_changes > 0:
            report += f"  - {op}: {op_changes} escapes\n"
    
    report += "\n## KEY DISCOVERIES:\n"
    
    if total_fiber_changes == 0:
        report += "- ❌ Keys are COMPLETELY TRAPPED in vertical fibers!\n"
        report += "- ❌ No operation can escape the fiber structure!\n"
    else:
        report += "- ✅ Some operations CAN escape fibers!\n"
        report += "- ✅ Inter-fiber travel is possible!\n"
    
    if closed_count > 0:
        report += f"- ✅ Orbits DO close, but take up to {max(cycle_lengths):,} steps!\n"
    else:
        report += "- ❌ No orbits closed even in 1 million steps!\n"
    
    # Save report
    with open(os.path.join(output_dir, 'ultimate_report.txt'), 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n📄 Detailed report saved to {output_dir}/ultimate_report.txt")
    print("\n✅ ULTIMATE ANALYSIS COMPLETE!")
    print("🎯 Check visualizations for the full picture!")

if __name__ == '__main__':
    main()