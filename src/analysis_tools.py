"""Functions for the monthly weather analysis at Hawthorne Airport."""

from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
import matplotlib.pyplot as plt

# Keep the original units with each variable when exporting to NetCDF.
UNITS = {
    'mean_temp_c': 'degC',
    'mean_daily_max_temp_c': 'degC',
    'mean_daily_min_temp_c': 'degC',
    'mean_slp_hpa': 'hPa',
    'mean_rh_pct': '%',
    'precip_mm': 'mm',
    'mean_visibility_km': 'km',
    'mean_wind_kmh': 'km h-1',
    'mean_daily_max_sustained_wind_kmh': 'km h-1',
    'rain_days': 'days',
    'snow_days': 'days',
    'thunderstorm_days': 'days',
    'fog_days': 'days',
}


def load_weather(csv_path):
    """Read the monthly CSV and return an xarray Dataset."""
    # Parse dates so xarray can group observations by month and season.
    df = pd.read_csv(csv_path, parse_dates=['time'])
    # Use time and station as dimensions; retain the URL for each record.
    df = df.set_index(['time', 'station']).sort_index()
    ds = df[list(UNITS)].to_xarray()
    ds = ds.assign_coords(source_url=df['source_url'].to_xarray())
    # Coordinates of the NOAA station, rather than the rounded archive location.
    ds = ds.assign_coords(latitude=('station', [33.92353]),
                          longitude=('station', [-118.33291]))
    # Store geographic units and variable metadata with the dataset.
    ds.latitude.attrs['units'] = 'degrees_north'
    ds.longitude.attrs['units'] = 'degrees_east'
    for name, unit in UNITS.items():
        ds[name].attrs['units'] = unit
    ds.attrs['source'] = 'Tutiempo, station 722956 (NOAA-derived monthly summaries)'
    ds.attrs['precipitation_note'] = 'Reported zeros may include missing measurements.'
    return ds


def validate_weather(ds):
    """Check monthly coverage and basic physical consistency for 2024."""
    # The study covers all 12 months of 2024 at one airport.
    expected = pd.date_range('2024-01-01', periods=12, freq='MS')
    if not pd.DatetimeIndex(ds.time.values).equals(expected):
        raise ValueError('Expected one record for each month of 2024.')
    if list(ds.station.values) != ['KHHR']:
        raise ValueError('Expected the KHHR station.')
    # Check numeric values before averaging or summing them.
    if not np.isfinite(ds.to_array().values).all():
        raise ValueError('Missing or non-finite weather values.')
    # The monthly mean should lie between the means of daily minima and maxima.
    if not ((ds.mean_daily_min_temp_c <= ds.mean_temp_c) &
            (ds.mean_temp_c <= ds.mean_daily_max_temp_c)).all().item():
        raise ValueError('Temperature values are out of order.')
    # Humidity is a percentage; the following weather quantities cannot be negative.
    if not ((ds.mean_rh_pct >= 0) & (ds.mean_rh_pct <= 100)).all().item():
        raise ValueError('Relative humidity must be between 0 and 100%.')
    for name in ['precip_mm', 'mean_visibility_km', 'mean_wind_kmh',
                 'mean_daily_max_sustained_wind_kmh']:
        if (ds[name] < 0).any().item():
            raise ValueError(f'{name} cannot be negative.')
    # Mean sustained wind should not exceed the mean of daily maxima.
    if (ds.mean_wind_kmh > ds.mean_daily_max_sustained_wind_kmh).any().item():
        raise ValueError('Mean wind exceeds mean daily maximum sustained wind.')
    # Event counts must be whole days and cannot exceed the length of a month.
    for name in ['rain_days', 'snow_days', 'thunderstorm_days', 'fog_days']:
        days = ds[name]
        if ((days < 0) | (days > ds.time.dt.days_in_month) |
                (days != np.floor(days))).any().item():
            raise ValueError(f'Invalid monthly event count: {name}.')


def day_weighted_mean(data):
    """Average monthly means using calendar days as weights along time."""
    # Longer months contribute more; February has 29 days in 2024.
    # These weights assume the published means represent the entire month.
    weights = data.time.dt.days_in_month
    # Reduce only time, retaining any other dimensions such as station.
    return data.weighted(weights).mean('time', skipna=False)


def precipitation_share(precip, months):
    """Return the percentage of reported precipitation in selected months."""
    if ((precip < 0) | ~np.isfinite(precip)).any().item():
        raise ValueError('Precipitation must be finite and nonnegative.')
    if not months or any(month not in range(1, 13) for month in months):
        raise ValueError('Months must be integers from 1 to 12.')
    # Sum the reported monthly totals, then select the requested calendar months.
    total = precip.sum('time')
    selected = precip.where(precip.time.dt.month.isin(months), drop=True)
    if not selected.sizes['time']:
        raise ValueError('No matching months in the dataset.')
    # A zero annual total has no defined percentage.
    return 100 * selected.sum('time') / total.where(total > 0)


def seasonal_summary(ds):
    """Summarize calendar-month groups (DJF, MAM, JJA and SON)."""
    # Average temperature, wind and visibility, but add precipitation and fog days.
    means = ['mean_temp_c', 'mean_wind_kmh', 'mean_visibility_km']
    totals = ['precip_mm', 'fog_days']
    # DJF combines Jan, Feb and Dec of this year, not a continuous winter.
    averaged = ds[means].groupby('time.season').map(day_weighted_mean)
    summed = ds[totals].groupby('time.season').sum('time')
    # Combine the results and arrange seasons in calendar order.
    return xr.merge([averaged, summed]).sel(season=['DJF', 'MAM', 'JJA', 'SON'])


def make_figures(ds, folder):
    """Save the four figures as TIFF (700 dpi) and PNG copies."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    # Select the airport and convert dates to short month labels for plotting.
    weather = ds.sel(station='KHHR')
    months = weather.time.dt.strftime('%b').values
    plt.rcParams.update({
        'font.size': 10,
        'axes.spines.top': False,
        'axes.spines.right': False,
        'axes.titlesize': 11,
        'axes.labelsize': 10,
        'legend.fontsize': 9,
        'xtick.labelsize': 9,
        'ytick.labelsize': 9,
    })

    fig, ax = plt.subplots(figsize=(8, 3.7))
    # Figure 1: monthly means of temperature and daily extremes, not absolute extremes.
    ax.plot(months, weather.mean_daily_max_temp_c, marker='o', linestyle='--', label='Mean daily maximum')
    ax.plot(months, weather.mean_temp_c, marker='o', linestyle='-', label='Monthly mean')
    ax.plot(months, weather.mean_daily_min_temp_c, marker='o', linestyle=':', label='Mean daily minimum')
    ax.set(ylabel='Temperature (°C)', xlabel='Month (2024)', title='Monthly temperature conditions at KHHR')
    ax.legend(frameon=False, ncol=3, loc='upper center', bbox_to_anchor=(0.5, 1.18))
    save_figure(fig, folder / '01_temperature')

    fig, ax = plt.subplots(figsize=(8, 3.7))
    # Figure 2: compare mean wind with mean daily maximum sustained wind (not gusts).
    ax.plot(months, weather.mean_wind_kmh, marker='o', linestyle='-', label='Monthly mean wind')
    ax.plot(months, weather.mean_daily_max_sustained_wind_kmh, marker='s', linestyle='--',
            label='Mean daily maximum sustained wind')
    ax.set(ylabel='Wind speed (km/h)', xlabel='Month (2024)', ylim=(0, 30),
           title='Monthly wind conditions at KHHR')
    ax.legend(frameon=False, loc='upper left')
    save_figure(fig, folder / '02_wind')

    fig, ax = plt.subplots(figsize=(8, 3.7))
    # Figure 3: monthly precipitation is a total, so use bars.
    # Keep reported zeros; the archive does not distinguish all missing measurements.
    ax.bar(months, weather.precip_mm)
    ax.set(ylabel='Reported precipitation (mm)', xlabel='Month (2024)',
           title='Monthly reported precipitation at KHHR')
    save_figure(fig, folder / '03_precipitation')

    # Figure 4: plot visibility and fog separately because their units differ.
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8))
    axes[0].plot(months, weather.mean_visibility_km, marker='o', linestyle='-')
    axes[0].set(ylabel='Mean visibility (km)', title='(a) Visibility', ylim=(0, 18))
    axes[1].bar(months, weather.fog_days)
    axes[1].set(ylabel='Reported fog days', title='(b) Fog occurrence', ylim=(0, 9))
    # Label every other month to avoid crowding the smaller panels.
    for ax in axes:
        ax.set_xticks(range(0, 12, 2), months[::2])
        ax.set_xlabel('Month (2024)')
    fig.suptitle('Visibility and fog conditions at KHHR')
    save_figure(fig, folder / '04_visibility_fog')


def save_figure(fig, base_path, dpi_tiff=700, dpi_png=300):
    """Apply common formatting and save TIFF and PNG versions of a figure."""
    for ax in fig.axes:
        ax.set_axisbelow(True)
        ax.grid(axis='y', alpha=0.25)
    # Save high-resolution TIFF files for the paper and PNG copies for GitHub preview.
    fig.tight_layout()
    fig.savefig(str(base_path) + '.tiff', format='tiff', dpi=dpi_tiff,
                bbox_inches='tight', pil_kwargs={'compression': 'tiff_lzw'})
    fig.savefig(str(base_path) + '.png', format='png', dpi=dpi_png,
                bbox_inches='tight')
    plt.close(fig)
