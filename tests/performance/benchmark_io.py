import time
import sys
import os
import shutil
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, os.getcwd())

try:
    from DiscoveryEngine.utils.atomic_file import atomic_write_json
except ImportError:
    print("Error: Could not import atomic_write_json. Make sure you are running from the repository root.")
    sys.exit(1)

def benchmark_io(num_candidates=100, batch_size=10):
    print(f"Running I/O Benchmark: {num_candidates} items")

    # Setup temp dir
    temp_dir = Path("temp_benchmark")
    temp_dir.mkdir(exist_ok=True)
    file_immediate = temp_dir / "candidates_immediate.json"
    file_batched = temp_dir / "candidates_batched.json"

    # Dummy candidate data
    candidate = {
        "symbol": "EURUSD",
        "timeframe": "H1",
        "trigger": {"name": "TestTrigger", "params": {"p1": 10}},
        "confirm": {"name": "TestConfirm", "params": {"p2": 20}},
        "metrics": {"win_rate": 0.55, "profit": 1000.0},
        "timestamp": "2023-01-01T12:00:00"
    }

    # --- Test 1: Immediate Write (Baseline) ---
    print("\n1. Testing Immediate Write (Baseline)...")
    candidates_list = []
    start_time = time.time()

    for i in range(num_candidates):
        candidates_list.append(candidate)
        # Simulate the bottleneck: write full list every time
        atomic_write_json(file_immediate, candidates_list, indent=2)

    end_time = time.time()
    time_immediate = end_time - start_time
    print(f"   Time taken: {time_immediate:.4f} seconds")

    # --- Test 2: Batched Write (Optimization) ---
    print(f"\n2. Testing Batched Write (Batch Size: {batch_size})...")
    candidates_list = []
    start_time = time.time()

    for i in range(num_candidates):
        candidates_list.append(candidate)
        # Simulate optimization: write only on batch or end
        if (i + 1) % batch_size == 0 or (i + 1) == num_candidates:
            atomic_write_json(file_batched, candidates_list, indent=2)

    end_time = time.time()
    time_batched = end_time - start_time
    print(f"   Time taken: {time_batched:.4f} seconds")

    # --- Results ---
    print("\n--- Results ---")
    print(f"Baseline (Immediate): {time_immediate:.4f}s")
    print(f"Optimized (Batched):  {time_batched:.4f}s")
    if time_batched > 0:
        speedup = time_immediate / time_batched
        print(f"Speedup Factor: {speedup:.2f}x")
    else:
        print("Speedup Factor: Infinite (too fast to measure)")

    # Cleanup
    shutil.rmtree(temp_dir)

if __name__ == "__main__":
    benchmark_io(num_candidates=50, batch_size=10)
