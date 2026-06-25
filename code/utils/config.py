"""Shared experiment configuration for LNHF-Transformer.

Single source of truth for site metadata, ERA5 variable list, and the
column grouping convention used across the data pipeline and models.
"""
from __future__ import annotations

# ── Sites (DKASC + ERA5 grid point) ──────────────────────────────
# Coordinates are the DKASC site locations; ERA5 is extracted at the
# nearest 0.25-degree grid point.
SITES = {
    "alice_springs": {"lat": -23.762, "lon": 133.875, "climate": "arid"},
    "yulara":        {"lat": -25.240, "lon": 130.989, "climate": "semi-arid"},
    "tennant_creek": {"lat": -19.648, "lon": 134.189, "climate": "tropical"},
}

# DKASC NT sites record in local standard time (ACST, UTC+9:30, no DST).
# Used to convert DKASC timestamps to UTC for alignment with ERA5.
DKASC_TZ = "Australia/Darwin"

# Year range used in the paper (2018-2022).
YEAR_START = 2018
YEAR_END = 2022

# ── ERA5 NWP variables (M = 7) ───────────────────────────────────
# (CDS short name, output column name). Order defines the NWP channel order.
ERA5_VARS = [
    ("surface_solar_radiation_downwards", "ssrd"),
    ("2m_temperature",                    "t2m"),
    ("2m_dewpoint_temperature",           "d2m"),
    ("total_cloud_cover",                 "tcc"),
    ("10m_u_component_of_wind",           "u10"),
    ("10m_v_component_of_wind",           "v10"),
    ("surface_pressure",                  "sp"),
]
NWP_COLS = [c for _, c in ERA5_VARS]          # 7 corrected/raw NWP channels
M = len(NWP_COLS)

# ── Historical co-located measurement channels ───────────────────
# Target power + C co-located meteorological measurements from DKASC.
POWER_COL = "power"
# DKASC on-site sensors mapped to the same physical quantities as ERA5
# so the correction module can use historical weather context. Restricted to
# variables populated at BOTH Alice Springs and Yulara across 2018-2022 so a
# single architecture serves every site. Yulara has no humidity sensor, and
# Alice Springs' Wind_Speed channel is empty for the entire 2018-2022 export
# (only a handful of 2016 values exist) -> wind is excluded; ghi + temp remain.
HIST_WX_COLS = ["ghi", "temp"]                             # C = 2
HIST_COLS = [POWER_COL] + HIST_WX_COLS                      # C + 1 channels

# ── Time / horizon settings (paper) ──────────────────────────────
FREQ = "1h"            # resample target resolution
SEQ_LEN = 168          # L: historical context window (1 week)
PATCH_LEN = 24         # P: patch length (1 day) -> N_p = 7
HORIZONS = [24, 48, 96]

# ── Split (chronological) ────────────────────────────────────────
TRAIN_RATIO = 0.70
VAL_RATIO = 0.10
TEST_RATIO = 0.20
