"""Deterministic forest growth and standing-volume forecasting.

Contains the synthetic species parameters, growth equations and tree-group
forecast model used by the dashboard. This is a demonstration model.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class SpeciesParams:
    display_name: str
    group: str
    h_max: float
    k_base: float
    shape_m: float
    form_factor: float
    dbh_height_elasticity: float


SPECIES_PARAMS: dict[str, SpeciesParams] = {
    "Norway spruce": SpeciesParams(
        display_name="Norway spruce", group="Conifer",
        h_max=39.0, k_base=0.030, shape_m=1.55,
        form_factor=0.45, dbh_height_elasticity=0.72,
    ),
    "Oak": SpeciesParams(
        display_name="Oak", group="Broadleaf",
        h_max=32.0, k_base=0.022, shape_m=1.35,
        form_factor=0.48, dbh_height_elasticity=0.58,
    ),
}


def richards_top_height(age: np.ndarray | float, species: str, yield_class: int) -> np.ndarray | float:
    """
    Chapman-Richards-style top-height curve: H(age) = Hmax * (1 - exp(-k * age))^m

    A toy growth curve. Yield class changes k, so higher productivity reaches
    height faster.
    """
    p = SPECIES_PARAMS[species]
    age_arr = np.maximum(np.asarray(age, dtype=float), 0.0)
    yc_factor = 0.80 + 0.055 * float(yield_class)
    k = p.k_base * yc_factor
    return p.h_max * np.power(1.0 - np.exp(-k * age_arr), p.shape_m)


def future_top_height_from_current(
    current_height: float, current_age: float, future_age: float,
    species: str, yield_class: int,
) -> float:
    """Use Richards curve increment from current age to future age, anchored to observed current height."""
    curve_now = float(richards_top_height(current_age, species, yield_class))
    curve_future = float(richards_top_height(future_age, species, yield_class))
    increment = max(curve_future - curve_now, 0.0)
    return max(current_height + increment, 0.1)


def future_dbh_from_height(
    current_dbh_cm: float, current_height_m: float, future_height_m: float, species: str,
) -> float:
    """Simple DBH response to top-height growth."""
    p = SPECIES_PARAMS[species]
    ratio = max(future_height_m, 0.1) / max(current_height_m, 0.1)
    return max(current_dbh_cm * ratio ** p.dbh_height_elasticity, 0.1)


def standing_volume_per_ha(
    species: pd.Series | np.ndarray | list[str],
    top_height_m: pd.Series | np.ndarray,
    dbh_cm: pd.Series | np.ndarray,
    stems_per_ha: pd.Series | np.ndarray,
) -> np.ndarray:
    """Approximate stand volume using tree form factor × basal area × height × stems."""
    species_arr = np.asarray(species)
    h = np.maximum(np.asarray(top_height_m, dtype=float), 0.1)
    dbh_m = np.maximum(np.asarray(dbh_cm, dtype=float), 0.1) / 100.0
    stems = np.maximum(np.asarray(stems_per_ha, dtype=float), 0.0)
    form_factors = np.array([SPECIES_PARAMS[str(s)].form_factor for s in species_arr], dtype=float)
    basal_area_tree = math.pi * (dbh_m / 2.0) ** 2
    tree_volume = form_factors * basal_area_tree * h
    return tree_volume * stems


def forecast_tree_groups(input_df: pd.DataFrame, years: np.ndarray, start_year: int) -> pd.DataFrame:
    """Run deterministic forecast for every synthetic tree group."""
    rows = []
    for _, row in input_df.iterrows():
        species = row["species"]
        yield_class = int(row["yield_class"])
        area_ha = float(row["area_ha"])
        planting_year = int(row["planting_year"])
        current_age = max(start_year - planting_year, 1)
        current_height = float(row["top_height_m"])
        current_dbh = float(row["dbh_cm"])
        stems = float(row["stems_per_ha"])

        for year in years:
            age = max(year - planting_year, 1)
            height = future_top_height_from_current(current_height, current_age, age, species, yield_class)
            dbh = future_dbh_from_height(current_dbh, current_height, height, species)
            volume_m3_ha = standing_volume_per_ha([species], [height], [dbh], [stems])[0]
            rows.append(
                {
                    "year": int(year),
                    "region": row["region"],
                    "forest_box": row["forest_box"],
                    "tree_group_id": row["tree_group_id"],
                    "species": species,
                    "species_group": SPECIES_PARAMS[species].group,
                    "area_ha": area_ha,
                    "yield_class": yield_class,
                    "top_height_m": height,
                    "dbh_cm": dbh,
                    "volume_m3_ha": volume_m3_ha,
                    "volume_m3": volume_m3_ha * area_ha,
                }
            )
    return pd.DataFrame(rows)
