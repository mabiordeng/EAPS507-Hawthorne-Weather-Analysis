"""Run the weather analysis without opening Jupyter."""

from pathlib import Path
from src.analysis_tools import (load_weather, validate_weather, day_weighted_mean,
                                precipitation_share, seasonal_summary, make_figures)


def main():
    # Locate the data relative to this script, independent of the working directory.
    root = Path(__file__).resolve().parent
    ds = load_weather(root / 'data' / 'KHHR_monthly_2024.csv')
    # Stop before calculating results if the dataset fails any checks.
    validate_weather(ds)
    print('Data checks passed.')
    print(ds)

    # Calculate annual means using the number of days in each month.
    weather = ds.sel(station='KHHR')
    for name in ['mean_temp_c', 'mean_wind_kmh', 'mean_visibility_km']:
        mean = day_weighted_mean(weather[name]).item()
        print(f'{name}: {mean:.2f} {weather[name].attrs["units"]}')
    # Precipitation and fog occurrence are monthly totals rather than means.
    print(f'Reported precipitation: {weather.precip_mm.sum().item():.2f} mm')
    print(f'January–March share: {precipitation_share(weather.precip_mm, [1, 2, 3]).item():.2f}%')
    print(f'Reported fog days: {weather.fog_days.sum().item()}')
    # Summarize the four seasonal groups and save the analysis outputs.
    print(seasonal_summary(ds).to_dataframe().round(2))
    ds.to_netcdf(root / 'data' / 'KHHR_monthly_2024.nc')
    make_figures(ds, root / 'figures')
    print('Saved TIFF and PNG figures in the figures folder.')


# Run the analysis only when this file is executed directly.
if __name__ == '__main__':
    main()
