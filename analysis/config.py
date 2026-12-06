"""Central, documented configuration of the approved analysis (AGR-04)."""
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA_FILE = BASE / "data" / "IoTProcessed_Data.csv"
OUT_STATIC = BASE / "outputs" / "static"
OUT_ANIM = BASE / "outputs" / "animations"
OUT_TABLES = BASE / "outputs" / "tables"

TOPIC_ID = "AGR-04"
TITLE = "Micro-Climate Volatility in a Smart Greenhouse"
DATASET_URL = "https://www.kaggle.com/datasets/wisam1985/iot-agriculture-2024"
DATASET_LICENSE = "CC BY-ND 4.0"
DATASET_CREDIT = "M. I. Lifta and W. D. Abdullah, Tikrit University (2023-2024)"

# Approved unique filter (applied at stage 3, after timestamp parsing)
FILTER_START = "2024-01-01 00:00:00"
FILTER_END = "2024-01-31 23:59:59"
REQUIRED = ["date", "tempreature", "humidity", "Fan_actuator_ON", "Fan_actuator_OFF", "K"]
RENAME = {"tempreature": "temperature_c", "humidity": "humidity_pct"}

GRID = "5min"          # nominal sampling interval of the logger
ROLL_WINDOW = 12       # 12 x 5 min = 1 hour rolling volatility window
DDOF = 1               # sample statistics (the log is a sample of a continuous process)
IQR_K = 1.5
MIN_N = 30             # minimum observations for a statistic to be reported
K_MAX_VALID = 255      # documented 0-255 scale for N, P, K
