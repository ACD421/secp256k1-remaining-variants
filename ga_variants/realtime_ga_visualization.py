#!/usr/bin/env python3
"""
REAL-TIME GA VISUALIZATION DASHBOARD
Comprehensive real-time visualization of your sophisticated GA performance
"""

import time
import random
import math
import hashlib
import struct
import traceback
from typing import List, Tuple, Callable, Optional, Dict, Union
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
import threading
from collections import deque, Counter
import copy
import statistics
import queue

# Import all the original GA components (assuming they're in the same file or imported)
# For this example, I'll include the essential parts and focus on the visualization

# Visualization imports
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.gridspec import GridSpec
import numpy as np
from datetime import datetime
import seaborn as sns

# Set style for better looking plots
plt.style.use('dark_background')
sns.set_palette("husl")

class GAVisualizationDashboard:
    """Real-time visualization dashboard for GA performance"""
    
    def __init__(self, config):
        self.config = config
        
        # Data storage for visualization
        self.rounds = deque(maxlen=200)
        self.best_scores = deque(maxlen=200)
        self.avg_scores = deque(maxlen=200)
        self.mutation_strengths = deque(maxlen=200)
        self.elite_counts = deque(maxlen=200)
        self.evaluations = deque(maxlen=200)
        self.position_weights_history = deque(maxlen=50)
        self.diversity_scores = deque(maxlen=200)
        self.improvement_rates = deque(maxlen=200)
        self.range_bytes_history = deque(maxlen=200)
        
        # Thread-safe queue for receiving updates
        self.update_queue = queue.Queue()
        
        # Create the dashboard
        self.setup_dashboard()
        
        # Animation control
        self.animation = None
        self.is_running = False
        
    def setup_dashboard(self):
        """Create the comprehensive dashboard layout"""
        # Create figure with subplots
        self.fig = plt.figure(figsize=(16, 12))
        self.fig.suptitle('🔥 Sophisticated GA Real-Time Performance Dashboard', 
                         fontsize=16, fontweight='bold', color='white')
        
        # Create grid layout
        gs = GridSpec(4, 3, figure=self.fig, hspace=0.3, wspace=0.3)
        
        # Main performance curve (top left, spans 2 columns)
        self.ax_main = self.fig.add_subplot(gs[0, :2])
        self.ax_main.set_title('🎯 Best Score Evolution', fontweight='bold')
        self.ax_main.set_xlabel('Round')
        self.ax_main.set_ylabel('Hamming Distance (bits)')
        self.ax_main.grid(True, alpha=0.3)
        
        # Population statistics (top right)
        self.ax_pop = self.fig.add_subplot(gs[0, 2])
        self.ax_pop.set_title('📊 Population Stats', fontweight='bold')
        self.ax_pop.set_xlabel('Round')
        self.ax_pop.set_ylabel('Count/Score')
        self.ax_pop.grid(True, alpha=0.3)
        
        # Mutation strength adaptation (middle left)
        self.ax_mutation = self.fig.add_subplot(gs[1, 0])
        self.ax_mutation.set_title('🧬 Mutation Strength', fontweight='bold')
        self.ax_mutation.set_xlabel('Round')
        self.ax_mutation.set_ylabel('Strength')
        self.ax_mutation.grid(True, alpha=0.3)
        
        # Position weights heatmap (middle center)
        self.ax_heatmap = self.fig.add_subplot(gs[1, 1])
        self.ax_heatmap.set_title('🧠 Position Weights', fontweight='bold')
        self.ax_heatmap.set_xlabel('Byte Position')
        self.ax_heatmap.set_ylabel('Time')
        
        # Diversity and range adaptation (middle right)
        self.ax_diversity = self.fig.add_subplot(gs[1, 2])
        self.ax_diversity.set_title('🔄 Diversity & Range', fontweight='bold')
        self.ax_diversity.set_xlabel('Round')
        self.ax_diversity.set_ylabel('Value')
        self.ax_diversity.grid(True, alpha=0.3)
        
        # Performance metrics (bottom left)
        self.ax_perf = self.fig.add_subplot(gs[2, 0])
        self.ax_perf.set_title('⚡ Performance Metrics', fontweight='bold')
        self.ax_perf.set_xlabel('Round')
        self.ax_perf.set_ylabel('Evaluations/sec')
        self.ax_perf.grid(True, alpha=0.3)
        
        # Improvement rate (bottom center)
        self.ax_improvement = self.fig.add_subplot(gs[2, 1])
        self.ax_improvement.set_title('📈 Improvement Rate', fontweight='bold')
        self.ax_improvement.set_xlabel('Round')
        self.ax_improvement.set_ylabel('Rate')
        self.ax_improvement.grid(True, alpha=0.3)
        
        # Elite pool analysis (bottom right)
        self.ax_elite = self.fig.add_subplot(gs[2, 2])
        self.ax_elite.set_title('🏆 Elite Pool', fontweight='bold')
        self.ax_elite.set_xlabel('Elite Index')
        self.ax_elite.set_ylabel('Score')
        self.ax_elite.grid(True, alpha=0.3)
        
        # Statistics text panel (bottom spanning all)
        self.ax_stats = self.fig.add_subplot(gs[3, :])
        self.ax_stats.axis('off')
        self.stats_text = self.ax_stats.text(0.02, 0.8, '', transform=self.ax_stats.transAxes,
                                           fontsize=10, verticalalignment='top',
                                           bbox=dict(boxstyle='round', facecolor='black', alpha=0.8))
        
    def update_data(self, ga_state: dict):
        """Update visualization data from GA state"""
        try:
            # Add to queue for thread-safe updates
            self.update_queue.put(ga_state)
        except Exception as e:
            print(f"Error updating visualization data: {e}")
    
    def process_updates(self):
        """Process all pending updates from the queue"""
        try:
            updates_processed = 0
            while not self.update_queue.empty() and updates_processed < 10:
                try:
                    ga_state = self.update_queue.get_nowait()
                    self._process_single_update(ga_state)
                    updates_processed += 1
                except queue.Empty:
                    break
                except Exception as e:
                    print(f"Error processing update: {e}")
                    continue
        except Exception as e:
            print(f"Error in process_updates: {e}")
    
    def _process_single_update(self, ga_state: dict):
        """Process a single GA state update"""
        try:
            # Extract data safely
            round_num = ga_state.get('round', len(self.rounds))
            best_score = ga_state.get('best_score', 160)
            avg_score = ga_state.get('avg_score', 160)
            mutation_strength = ga_state.get('mutation_strength', 0.6)
            elite_count = ga_state.get('elite_count', 0)
            evaluations = ga_state.get('evaluations', 0)
            position_weights = ga_state.get('position_weights', [0.5] * 32)
            diversity = ga_state.get('diversity', 0.0)
            improvement_rate = ga_state.get('improvement_rate', 0.0)
            range_bytes = ga_state.get('range_bytes', 32)
            elite_scores = ga_state.get('elite_scores', [])
            
            # Append to data structures
            self.rounds.append(round_num)
            self.best_scores.append(best_score)
            self.avg_scores.append(avg_score)
            self.mutation_strengths.append(mutation_strength)
            self.elite_counts.append(elite_count)
            self.evaluations.append(evaluations)
            self.diversity_scores.append(diversity)
            self.improvement_rates.append(improvement_rate)
            self.range_bytes_history.append(range_bytes)
            
            # Store position weights for heatmap
            if len(position_weights) >= 32:
                self.position_weights_history.append(position_weights[:32])
            
        except Exception as e:
            print(f"Error processing GA state: {e}")
    
    def animate(self, frame):
        """Animation function called by matplotlib"""
        try:
            # Process any pending updates
            self.process_updates()
            
            if len(self.rounds) == 0:
                return []
            
            # Clear all axes
            self.ax_main.clear()
            self.ax_pop.clear()
            self.ax_mutation.clear()
            self.ax_heatmap.clear()
            self.ax_diversity.clear()
            self.ax_perf.clear()
            self.ax_improvement.clear()
            self.ax_elite.clear()
            
            # Convert deques to lists for plotting
            rounds = list(self.rounds)
            best_scores = list(self.best_scores)
            avg_scores = list(self.avg_scores)
            
            # 1. Main performance curve
            self.ax_main.set_title('🎯 Best Score Evolution', fontweight='bold')
            if len(rounds) > 0:
                self.ax_main.plot(rounds, best_scores, 'cyan', linewidth=2, label='Best Score')
                self.ax_main.plot(rounds, avg_scores, 'yellow', linewidth=1, alpha=0.7, label='Avg Score')
                self.ax_main.fill_between(rounds, best_scores, avg_scores, alpha=0.2, color='cyan')
                self.ax_main.legend()
                self.ax_main.set_ylim(0, 160)
            self.ax_main.set_xlabel('Round')
            self.ax_main.set_ylabel('Hamming Distance (bits)')
            self.ax_main.grid(True, alpha=0.3)
            
            # 2. Population statistics
            self.ax_pop.set_title('📊 Population Stats', fontweight='bold')
            if len(rounds) > 0:
                self.ax_pop.plot(rounds, list(self.elite_counts), 'lime', label='Elite Count')
                if len(self.evaluations) > 1:
                    # Calculate evaluation rate
                    eval_rates = []
                    for i in range(1, len(self.evaluations)):
                        rate = self.evaluations[i] - self.evaluations[i-1]
                        eval_rates.append(rate)
                    if eval_rates:
                        self.ax_pop.plot(rounds[1:], eval_rates, 'orange', alpha=0.7, label='Eval Rate')
                self.ax_pop.legend()
            self.ax_pop.set_xlabel('Round')
            self.ax_pop.set_ylabel('Count')
            self.ax_pop.grid(True, alpha=0.3)
            
            # 3. Mutation strength
            self.ax_mutation.set_title('🧬 Mutation Strength', fontweight='bold')
            if len(rounds) > 0:
                self.ax_mutation.plot(rounds, list(self.mutation_strengths), 'magenta', linewidth=2)
                self.ax_mutation.axhline(y=0.6, color='white', linestyle='--', alpha=0.5, label='Initial')
                self.ax_mutation.legend()
            self.ax_mutation.set_xlabel('Round')
            self.ax_mutation.set_ylabel('Strength')
            self.ax_mutation.grid(True, alpha=0.3)
            
            # 4. Position weights heatmap
            self.ax_heatmap.set_title('🧠 Position Weights', fontweight='bold')
            if len(self.position_weights_history) > 0:
                weights_matrix = np.array(list(self.position_weights_history))
                im = self.ax_heatmap.imshow(weights_matrix, aspect='auto', cmap='viridis', 
                                          interpolation='nearest')
                self.ax_heatmap.set_xlabel('Byte Position')
                self.ax_heatmap.set_ylabel('Time Steps')
                
                # Add colorbar if not exists
                if not hasattr(self, 'cbar'):
                    self.cbar = plt.colorbar(im, ax=self.ax_heatmap)
                    self.cbar.set_label('Weight Value')
            
            # 5. Diversity and range adaptation
            self.ax_diversity.set_title('🔄 Diversity & Range', fontweight='bold')
            if len(rounds) > 0:
                self.ax_diversity.plot(rounds, list(self.diversity_scores), 'cyan', label='Diversity')
                # Plot range bytes on secondary y-axis
                ax2 = self.ax_diversity.twinx()
                ax2.plot(rounds, list(self.range_bytes_history), 'red', label='Range Bytes')
                ax2.set_ylabel('Range Bytes', color='red')
                ax2.tick_params(axis='y', labelcolor='red')
                self.ax_diversity.legend(loc='upper left')
                ax2.legend(loc='upper right')
            self.ax_diversity.set_xlabel('Round')
            self.ax_diversity.set_ylabel('Diversity')
            self.ax_diversity.grid(True, alpha=0.3)
            
            # 6. Performance metrics
            self.ax_perf.set_title('⚡ Performance Metrics', fontweight='bold')
            if len(self.evaluations) > 1:
                # Calculate moving average of evaluation rate
                window_size = min(10, len(self.evaluations))
                if window_size > 1:
                    eval_ma = []
                    for i in range(window_size, len(self.evaluations)):
                        rate = (self.evaluations[i] - self.evaluations[i-window_size]) / window_size
                        eval_ma.append(rate)
                    if eval_ma:
                        self.ax_perf.plot(rounds[window_size:], eval_ma, 'lime', linewidth=2)
            self.ax_perf.set_xlabel('Round')
            self.ax_perf.set_ylabel('Evaluations/Round')
            self.ax_perf.grid(True, alpha=0.3)
            
            # 7. Improvement rate
            self.ax_improvement.set_title('📈 Improvement Rate', fontweight='bold')
            if len(rounds) > 0:
                self.ax_improvement.plot(rounds, list(self.improvement_rates), 'yellow', linewidth=2)
                # Add trend line
                if len(self.improvement_rates) > 5:
                    z = np.polyfit(rounds[-10:], list(self.improvement_rates)[-10:], 1)
                    p = np.poly1d(z)
                    self.ax_improvement.plot(rounds[-10:], p(rounds[-10:]), 'white', 
                                           linestyle='--', alpha=0.7, label='Trend')
                    self.ax_improvement.legend()
            self.ax_improvement.set_xlabel('Round')
            self.ax_improvement.set_ylabel('Rate')
            self.ax_improvement.grid(True, alpha=0.3)
            
            # 8. Elite pool analysis
            self.ax_elite.set_title('🏆 Elite Pool', fontweight='bold')
            # Get the latest elite scores from the queue data
            if hasattr(self, '_last_elite_scores') and self._last_elite_scores:
                elite_indices = range(len(self._last_elite_scores))
                self.ax_elite.bar(elite_indices, self._last_elite_scores, color='gold', alpha=0.7)
                self.ax_elite.set_ylim(0, 160)
            self.ax_elite.set_xlabel('Elite Index')
            self.ax_elite.set_ylabel('Score')
            self.ax_elite.grid(True, alpha=0.3)
            
            # 9. Statistics text
            if len(rounds) > 0:
                current_round = rounds[-1]
                current_best = best_scores[-1]
                current_avg = avg_scores[-1]
                total_evals = self.evaluations[-1] if self.evaluations else 0
                current_mutation = self.mutation_strengths[-1] if self.mutation_strengths else 0
                current_range = self.range_bytes_history[-1] if self.range_bytes_history else 32
                
                stats_text = f"""
🔥 GA Performance Dashboard - Live Statistics

Round: {current_round:>6} | Best Score: {current_best:>6.1f} bits | Avg Score: {current_avg:>6.1f} bits
Total Evaluations: {total_evals:>8,} | Mutation Strength: {current_mutation:>6.3f} | Active Range: {current_range:>2} bytes

🎯 Progress: {max(0, 160-current_best)/160*100:5.1f}% complete | 
⚡ Efficiency: {total_evals/(current_round+1):>6.0f} evals/round | 
🧠 Learning: {len(self.position_weights_history):>3} adaptations

{datetime.now().strftime("%H:%M:%S")} - Dashboard refreshed every 100ms
                """
                
                self.stats_text.set_text(stats_text.strip())
            
        except Exception as e:
            print(f"Error in animation frame: {e}")
            return []
    
    def start_animation(self):
        """Start the real-time animation"""
        try:
            self.is_running = True
            self.animation = animation.FuncAnimation(
                self.fig, self.animate, interval=100, blit=False, cache_frame_data=False
            )
            plt.tight_layout()
            plt.show()
        except Exception as e:
            print(f"Error starting animation: {e}")
    
    def stop_animation(self):
        """Stop the animation"""
        try:
            self.is_running = False
            if self.animation:
                self.animation.event_source.stop()
        except Exception as e:
            print(f"Error stopping animation: {e}")

# Enhanced GA Engine with Visualization Integration
class VisualizedGAEngine:
    """GA Engine with integrated real-time visualization"""
    
    def __init__(self, config):
        self.config = config
        self.dashboard = GAVisualizationDashboard(config)
        # Include all your original GA components here
        
    def run_with_visualization(self, target_hash: bytes):
        """Run GA optimization with real-time visualization"""
        
        # Start the dashboard in a separate thread
        import threading
        viz_thread = threading.Thread(target=self.dashboard.start_animation)
        viz_thread.daemon = True
        viz_thread.start()
        
        # Initialize your GA here (using your existing code)
        # This is a simplified example - integrate with your full GA
        
        try:
            for round_num in range(self.config.MAX_ROUNDS):
                # Your GA optimization logic here
                
                # Simulate GA state for demonstration
                ga_state = {
                    'round': round_num,
                    'best_score': max(0, 160 - round_num * 2 + random.randint(-5, 5)),
                    'avg_score': max(0, 160 - round_num * 1.5 + random.randint(-10, 10)),
                    'mutation_strength': 0.6 * (0.99 ** round_num),
                    'elite_count': min(50, round_num * 2),
                    'evaluations': round_num * 1000 + random.randint(0, 200),
                    'position_weights': [0.5 + 0.3 * np.sin(round_num * 0.1 + i * 0.2) for i in range(32)],
                    'diversity': 20 + 10 * np.sin(round_num * 0.2),
                    'improvement_rate': max(0, 1.0 - round_num * 0.02 + random.random() * 0.1),
                    'range_bytes': min(32, max(1, 16 + int(5 * np.sin(round_num * 0.1)))),
                    'elite_scores': [random.randint(0, 100) for _ in range(min(20, round_num + 1))]
                }
                
                # Store elite scores for visualization
                self.dashboard._last_elite_scores = ga_state['elite_scores']
                
                # Update dashboard
                self.dashboard.update_data(ga_state)
                
                # Simulate processing time
                time.sleep(0.05)
                
                # Early termination condition
                if ga_state['best_score'] <= 10:
                    break
                    
        except KeyboardInterrupt:
            print("Analysis interrupted by user")
        finally:
            self.dashboard.stop_animation()
            
        return "Analysis completed with visualization"

# Example usage function
def run_visualized_analysis():
    """Run the GA analysis with real-time visualization"""
    
    print("🔥 SOPHISTICATED GA WITH REAL-TIME VISUALIZATION")
    print("=" * 60)
    print("🎯 Real-time performance curves")
    print("🧠 Position weight learning visualization") 
    print("📊 Comprehensive dashboard with 8 metrics")
    print("⚡ Live statistics and performance monitoring")
    print("=" * 60)
    
    # Create configuration
    @dataclass
    class VisualizationConfig:
        NUM_TARGETS: int = 1
        K_POOL: int = 1000
        ELITE_SIZE: int = 50
        MAX_ROUNDS: int = 100
        
        # Your existing parameters
        MIN_ELITE_DIVERSITY: float = 8.0
        DIVERSITY_THRESHOLD: float = 12.0
        MUTATION_STRENGTH: float = 0.6
        MUTATION_DECAY: float = 0.97
        MUTATION_INCREASE: float = 1.3
        MUTATION_MIN: float = 0.15
        MUTATION_MAX: float = 1.2
        STAGNATION_ROUNDS: int = 4
        DIVERSITY_INJECTION_RATE: float = 0.4
        
        INITIAL_RANGE_MODE: str = "full"
        POSITION_LEARNING_RATE: float = 0.08
        POSITION_DECAY: float = 0.98
        GLOBAL_WEIGHT_DECAY: float = 0.998
        MIN_POSITION_WEIGHT: float = 0.05
        MAX_POSITION_WEIGHT: float = 0.75
        DETAILED_LOGGING: bool = False
        
        SUCCESS_THRESHOLD: int = 60
        CHI_SIGNIFICANCE: float = 0.01
        MIN_SAMPLES_FOR_ANALYSIS: int = 50
    
    config = VisualizationConfig()
    
    # Generate a random target
    target_hash = bytes([random.randint(0, 255) for _ in range(20)])
    print(f"🎯 Target: {target_hash.hex()}")
    
    # Create and run the visualized GA
    ga_engine = VisualizedGAEngine(config)
    result = ga_engine.run_with_visualization(target_hash)
    
    print(f"✅ {result}")

if __name__ == "__main__":
    # Install required packages if needed
    try:
        import matplotlib.pyplot as plt
        import seaborn as sns
    except ImportError:
        print("Installing visualization packages...")
        import subprocess
        import sys
        subprocess.check_call([sys.executable, "-m", "pip", "install", "matplotlib", "seaborn"])
        import matplotlib.pyplot as plt
        import seaborn as sns
    
    run_visualized_analysis()