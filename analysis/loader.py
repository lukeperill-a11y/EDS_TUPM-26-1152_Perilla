"""Stages 1-2: load, verify and standardize."""
import pandas as pd
from . import config as C


class PipelineError(Exception):
    """Expected, user-readable pipeline failure."""


def load_raw(path=None):
    path = path or C.DATA_FILE
    try:
        df = pd.read_csv(path)
    except FileNotFoundError as e:
        raise PipelineError(f"Dataset file not found: {path}") from e
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as e:
        raise PipelineError(f"Dataset could not be parsed: {e}") from e
    missing = [c for c in C.REQUIRED if c not in df.columns]
    if missing:
        raise PipelineError(f"Required column(s) missing: {', '.join(missing)}")
    return df


def standardize(df):
    """Convert types, rename columns, record conversion failures."""
    log = {}
    out = df.copy()
    out["timestamp"] = pd.to_datetime(out["date"], errors="coerce")
    log["unparseable_timestamps"] = int(out["timestamp"].isna().sum())
    for src, dst in C.RENAME.items():
        out[dst] = pd.to_numeric(out[src], errors="coerce")
        log[f"non_numeric_{dst}"] = int(out[dst].isna().sum() - out[src].isna().sum())
    for col in ("Fan_actuator_ON", "Fan_actuator_OFF", "K"):
        out[col] = pd.to_numeric(out[col], errors="coerce")
    log["raw_rows"] = int(len(df))
    log["units"] = "temperature in degrees Celsius; relative humidity in %"
    return out, log
