"""Monte Carlo uncertainty propagation and forecast summaries.

Uses the deterministic growth model to propagate measurement uncertainty
and aggregate simulated volumes by species and regional total.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .growth import forecast_tree_groups


def aggregate_forecast(forecast_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    by_species = forecast_df.groupby(["year", "species"], as_index=False)["volume_m3"].sum()
    total = forecast_df.groupby("year", as_index=False)["volume_m3"].sum()
    return by_species, total


def run_monte_carlo(
    input_df: pd.DataFrame, years: np.ndarray, n: int, seed_value: int,
    start_year: int, top_height_sigma_m: float, dbh_sigma_cm: float,
) -> pd.DataFrame:
    """Propagate measurement uncertainty through timber-volume forecasts.

    Parameters
    ----------
    input_df : pandas.DataFrame
        Tree-group inputs, including species, area_ha, planting_year,
        yield_class, top_height_m, top_height_sd_m, dbh_cm, stems_per_ha,
        region, forest_box and tree_group_id.
    years : numpy.ndarray
        Calendar years for the forecast.
    n : int
        Number of Monte Carlo realisations (positive).
    seed_value : int
        Seed for the NumPy random number generator.
    start_year : int
        Reference year of the initial measurements.
    top_height_sigma_m : float
        Top-height uncertainty control in metres. Each tree-group standard
        deviation is multiplied by this value relative to a 1 m reference.
    dbh_sigma_cm : float
        DBH measurement-error standard deviation in centimetres.

    Returns
    -------
    pandas.DataFrame
        Long-format results with year, series, volume_m3 and simulation
        columns, including species and regional total for each realisation.

    Notes
    -----
    Gaussian errors are sampled independently for top height and DBH and
    across tree groups. Sampled heights and diameters are clipped at 0.1 m
    and 1.0 cm, respectively. Each realisation uses the same deterministic
    forecast model across all requested years. The model is synthetic.
    """
    rng = np.random.default_rng(seed_value)
    all_summaries = []

    th_sigma = np.maximum(input_df["top_height_sd_m"].to_numpy(dtype=float), 0.0)
    # Scale component-specific uncertainty by sidebar factor relative to the synthetic default.
    th_sigma = th_sigma * (top_height_sigma_m / 1.0)

    for sim_id in range(n):
        sample = input_df.copy()
        sample["top_height_m"] = rng.normal(
            loc=input_df["top_height_m"].to_numpy(dtype=float), scale=th_sigma
        ).clip(0.1, None)
        sample["dbh_cm"] = rng.normal(
            loc=input_df["dbh_cm"].to_numpy(dtype=float), scale=dbh_sigma_cm
        ).clip(1.0, None)

        fc = forecast_tree_groups(sample, years, start_year)

        by_species = fc.groupby(["year", "species"], as_index=False)["volume_m3"].sum()
        by_species = by_species.rename(columns={"species": "series"})

        total = fc.groupby("year", as_index=False)["volume_m3"].sum()
        total["series"] = "Total"

        sim_summary = pd.concat(
            [
                by_species[["year", "series", "volume_m3"]],
                total[["year", "series", "volume_m3"]],
            ],
            ignore_index=True,
        )
        sim_summary["simulation"] = sim_id
        all_summaries.append(sim_summary)

    return pd.concat(all_summaries, ignore_index=True)


def deterministic_series_table(by_species: pd.DataFrame, total_forecast: pd.DataFrame) -> pd.DataFrame:
    """Return deterministic forecast in the same long format as the Monte Carlo output."""
    species_series = by_species.rename(columns={"species": "series"})[["year", "series", "volume_m3"]]
    total_series = total_forecast.copy()
    total_series["series"] = "Total"
    total_series = total_series[["year", "series", "volume_m3"]]
    return pd.concat([species_series, total_series], ignore_index=True)


def summarize_simulations(sims: pd.DataFrame) -> pd.DataFrame:
    """Summarise Monte Carlo forecasts for each plotted series."""
    return (
        sims.groupby(["series", "year"])["volume_m3"]
        .agg(
            median="median",
            p10=lambda x: np.percentile(x, 10),
            p90=lambda x: np.percentile(x, 90),
            p2_5=lambda x: np.percentile(x, 2.5),
            p97_5=lambda x: np.percentile(x, 97.5),
        )
        .reset_index()
    )
