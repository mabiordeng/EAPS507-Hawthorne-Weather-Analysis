from pathlib import Path
import sys

# Allow pytest to import the project module when run from the repository root.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from src.analysis_tools import (load_weather, validate_weather, day_weighted_mean,
                                precipitation_share, seasonal_summary)

DATA = Path(__file__).resolve().parents[1] / 'data' / 'KHHR_monthly_2024.csv'


# Load a fresh dataset for each test so deliberate changes do not carry over.
@pytest.fixture
def weather():
    return load_weather(DATA)


def test_monthly_data(weather):
    # Normal case: verify the expected dimensions and leap-year coverage.
    validate_weather(weather)
    assert weather.sizes == {'time': 12, 'station': 1}
    assert weather.time.dt.days_in_month.sum().item() == 366
    assert len(weather.data_vars) == 13


def test_invalid_temperature(weather):
    # Deliberately put the mean above the daily maximum.
    weather['mean_temp_c'][0, 0] = 100
    with pytest.raises(ValueError, match='Temperature'):
        validate_weather(weather)


def test_missing_month(weather):
    # Removing January should cause the coverage check to fail.
    with pytest.raises(ValueError, match='each month'):
        validate_weather(weather.isel(time=slice(1, None)))


def test_invalid_event_count(weather):
    # January cannot have 32 fog days.
    weather['fog_days'][0, 0] = 32
    with pytest.raises(ValueError, match='event count'):
        validate_weather(weather)


def test_weighted_mean():
    # Compare with a hand calculation for January and February of a leap year.
    data = xr.DataArray([10., 20.], dims='time',
                        coords={'time': pd.date_range('2024-01-01', periods=2, freq='MS')})
    assert day_weighted_mean(data).item() == pytest.approx((31*10 + 29*20)/60)


def test_weighted_mean_vectorized():
    # The function should calculate each station independently without a loop.
    data = xr.DataArray([[10., 20.], [20., 40.]], dims=['time', 'station'],
                        coords={'time': pd.date_range('2024-01-01', periods=2, freq='MS'),
                                'station': ['A', 'B']})
    result = day_weighted_mean(data)
    # Time is reduced, but the station dimension must remain.
    assert result.dims == ('station',)
    np.testing.assert_allclose(result, [(31*10 + 29*20)/60, (31*20 + 29*40)/60])


def test_precipitation_share():
    # A known total of 100 mm makes the expected percentage easy to check.
    data = xr.DataArray([10., 30., 60.], dims='time',
                        coords={'time': pd.date_range('2024-01-01', periods=3, freq='MS')})
    assert precipitation_share(data, [1, 2]).item() == pytest.approx(40)
    # A zero total has no defined share; an invalid month should raise an error.
    assert np.isnan(precipitation_share(data * 0, [1]).item())
    with pytest.raises(ValueError, match='Months'):
        precipitation_share(data, [13])


def test_archive_totals(weather):
    # Published annual totals from the same archive, not independent NOAA data.
    assert weather.precip_mm.sum().item() == pytest.approx(331.70)
    assert weather.rain_days.sum().item() == 61
    assert weather.fog_days.sum().item() == 14
    assert precipitation_share(weather.precip_mm, [1, 2, 3]).item() == pytest.approx(94.640, abs=0.01)


def test_seasonal_totals(weather):
    # Grouping by season must preserve annual precipitation and event totals.
    summary = seasonal_summary(weather)
    xr.testing.assert_allclose(summary.precip_mm.sum('season'), weather.precip_mm.sum('time'))
    xr.testing.assert_allclose(summary.fog_days.sum('season'), weather.fog_days.sum('time'))
