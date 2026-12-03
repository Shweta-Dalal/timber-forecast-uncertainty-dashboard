# Timber Forecast Uncertainty Dashboard

**Live application:** [Streamlit Dashboard](https://timber-forecast-uncertainty-dashboard-shwetadalal.streamlit.app)

An interactive scientific dashboard demonstrating how measurement uncertainty in forest inventory inputs, such as top height and diameter at breast height (DBH), propagates into timber-volume forecasts using Monte Carlo simulation.

The project includes a reusable Python package, `timber_model`, which separates scientific modelling and uncertainty propagation from the application interface.

## Features

- Deterministic timber-volume forecasting.
- Monte Carlo propagation of measurement uncertainty.
- Reproducible simulations using configurable random seeds.
- Percentile-based uncertainty bands (80% and 95%).
- Interactive geographical and statistical visualisations.
- Independently installable scientific Python library.

## Installation

The scientific package requires Python >= 3.10, NumPy and pandas.

Install directly from GitHub:

```bash
python -m pip install git+https://github.com/Shweta-Dalal/timber-forecast-uncertainty-dashboard.git
```

Alternatively, clone the repository and install locally:

```bash
git clone https://github.com/Shweta-Dalal/timber-forecast-uncertainty-dashboard.git
cd timber-forecast-uncertainty-dashboard
python -m pip install .
```

## Usage

The scientific functions can be used independently of Streamlit:

```python
from timber_model.growth import forecast_tree_groups
from timber_model.simulate import (
    run_monte_carlo,
    summarize_simulations,
)

forecast = forecast_tree_groups(
    forest, years, start_year=2026
)

simulations = run_monte_carlo(
    input_df=forest,
    years=years,
    n=100,
    seed_value=42,
    start_year=2026,
    top_height_sigma_m=1.0,
    dbh_sigma_cm=1.0,
)

summary = summarize_simulations(simulations)
```

Here, `forest` is a pandas DataFrame containing the forest inventory measurements, and `years` contains the forecast years.

## Run the Dashboard

From the repository directory, within an active Python environment:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

The application is also deployed through Streamlit Community Cloud.

## Project Structure

```text
.
├── app.py
├── timber_model/
│   ├── __init__.py
│   ├── growth.py
│   └── simulate.py
├── tests/
├── .github/workflows/ci.yml
├── .streamlit/config.toml
├── pyproject.toml
├── poetry.lock
├── requirements.txt
└── README.md
```

- `growth.py`: Deterministic growth modelling and standing-volume calculations.
- `simulate.py`: Monte Carlo simulation, forecast aggregation and statistical summaries.
- `app.py`: User interface, synthetic data and interactive visualisations.

## Development

Dependency management and packaging are handled using Poetry.

```bash
# Install the package and development dependencies
poetry install --extras dev

# Run automated tests
poetry run python -m pytest

# Build wheel and source distributions
poetry build
```

Continuous integration is implemented using GitHub Actions, with automated syntax and pytest checks on pushes and pull requests to `main`.

## Limitations

The project uses synthetic forest inventory data and simplified growth equations. Top-height and DBH measurement uncertainties are sampled independently.

The software is intended for demonstration and educational purposes, rather than operational timber forecasting.