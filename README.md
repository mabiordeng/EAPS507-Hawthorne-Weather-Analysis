# Weather variability at Hawthorne Municipal Airport, 2024

EAPS 50700 final project | Mabior Deng Kuer Mabior

## Question

How did surface temperature, wind, precipitation, visibility and fog vary at
Hawthorne Municipal Airport during 2024? The discussion considers what these
patterns mean for future advanced air mobility planning.

## Data

The CSV contains 12 monthly summaries for KHHR from the Tutiempo archive
(station 722956), which attributes its data to NOAA. The original monthly
values were transcribed manually and each row retains its source URL.

- Annual archive: https://en.tutiempo.net/climate/2024/ws-722956.html
- NOAA station record: https://www.ncei.noaa.gov/cdo-web/datasets/GHCND/stations/GHCND:USW00003167/detail

See `data/README.md` for the variable definitions and limitations. The CSV is
an input, not an output of the analysis. Raw daily or hourly observations
were not independently checked.

## Run the project

From the repository directory, preferably in a Python virtual environment:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python run_analysis.py
jupyter notebook notebooks/final_analysis.ipynb
```

Run the notebook from top to bottom. It uses the same functions as the
command-line script. Both produce the NetCDF dataset and four figures. The figures are saved as publication-quality TIFF files at 700 dpi and as PNG copies for GitHub preview.

## Files

- `data/KHHR_monthly_2024.csv`: extracted monthly observations.
- `src/analysis_tools.py`: loading, validation, calculations and plotting.
- `tests/test_analysis_tools.py`: normal, invalid-input and vectorized tests.
- `notebooks/final_analysis.ipynb`: analysis and interpretation.
- `run_analysis.py`: command-line version of the analysis.
- `figures/`: four scientific figures saved as TIFF files at 700 dpi, plus PNG copies for easy viewing.

## Interpretation

The annual means are estimates weighted by calendar days, not recalculations
from individual observations. The DJF group combines January, February and
December 2024, rather than one continuous winter. Precipitation zeros may
include unreported measurements. One station and one year cannot establish
climate trends or aircraft-specific operational availability.
