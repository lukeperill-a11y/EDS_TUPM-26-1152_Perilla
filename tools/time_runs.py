import sys, platform, os, statistics as st
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analysis.pipeline import run_pipeline

times = []
for i in range(5):
    t = run_pipeline()["timings"]["total_seconds"]
    times.append(t)
    print(f"Run {i+1}: {t} s")

print(f"Mean {st.mean(times):.2f} s | min {min(times):.2f} s | max {max(times):.2f} s")
print("Python", platform.python_version(), "|", platform.platform(), "| CPU cores:", os.cpu_count())