# Data description

This folder contains the manually extracted monthly weather summaries used in the
project. The source is the Tutiempo archive for station 722956, which attributes
its records to NOAA.

## File

- `KHHR_monthly_2024.csv`: Monthly summaries for Hawthorne Municipal Airport
  (KHHR) for January-December 2024.

## Variables

- `time`: First day of each month.
- `mean_temp_c`: Monthly mean air temperature (°C).
- `mean_daily_max_temp_c`: Mean daily maximum temperature (°C).
- `mean_daily_min_temp_c`: Mean daily minimum temperature (°C).
- `mean_slp_hpa`: Mean sea-level pressure (hPa).
- `mean_rh_pct`: Mean relative humidity (%).
- `precip_mm`: Reported monthly precipitation total (mm).
- `mean_visibility_km`: Mean visibility (km).
- `mean_wind_kmh`: Monthly mean wind speed (km/h).
- `mean_daily_max_sustained_wind_kmh`: Mean of daily maximum sustained wind
  speed (km/h).
- `rain_days`: Number of rain days reported in the month.
- `snow_days`: Number of snow days reported in the month.
- `thunderstorm_days`: Number of thunderstorm days reported in the month.
- `fog_days`: Number of fog days reported in the month.
- `station`: Station identifier.
- `source_url`: Monthly source page used for transcription.

## Limitations

The project uses monthly summaries rather than raw hourly observations. The data
were manually transcribed from the public archive, so users should independently
check the original source if exact regulatory or operational decisions depend on
these values. Reported zero precipitation may include months with no measured
precipitation as well as potential archive limitations.
