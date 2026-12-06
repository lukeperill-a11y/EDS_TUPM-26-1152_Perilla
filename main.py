"""Optional stand-alone pipeline runner: python main.py"""
from analysis.pipeline import run_pipeline
from analysis.loader import PipelineError

if __name__ == "__main__":
    try:
        out = run_pipeline()
        print("OK", out["timings"])
    except PipelineError as e:
        raise SystemExit(f"Pipeline error: {e}")
