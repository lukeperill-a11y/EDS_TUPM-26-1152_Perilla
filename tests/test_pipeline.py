import numpy as np, pandas as pd, pytest
from analysis import stats, loader, cleaner, config as C


def test_describe_matches_numpy():
    x = np.arange(1, 101, dtype=float)
    d = stats.describe(x)
    assert d["n"] == 100 and d["mean"] == pytest.approx(50.5) and d["std"] == pytest.approx(np.std(x, ddof=1))
    assert d["skewness"] == pytest.approx(0.0, abs=1e-9)


def test_insufficient_data_reported_not_zero():
    assert "error" in stats.describe([1, 2, 3])


def test_constant_variable_correlation_undefined():
    r = stats.correlation(np.ones(50), np.arange(50))
    assert "error" in r and "pearson" not in r


def test_rolling_std_nan_window():
    a = np.arange(30, dtype=float); a[10] = np.nan
    r = stats.rolling_std(a, 12)
    assert np.isnan(r[:11]).all() and np.isnan(r[10:22]).all() and np.isfinite(r[25])


def test_missing_column(tmp_path):
    p = tmp_path / "x.csv"; pd.DataFrame({"date": ["2024-01-01"]}).to_csv(p, index=False)
    with pytest.raises(loader.PipelineError):
        loader.load_raw(p)


def test_missing_file():
    with pytest.raises(loader.PipelineError):
        loader.load_raw("nope.csv")


def test_empty_subset_error():
    df = pd.DataFrame({"timestamp": pd.to_datetime(["2020-01-01"])})
    with pytest.raises(loader.PipelineError):
        cleaner.filter_subset(df)
