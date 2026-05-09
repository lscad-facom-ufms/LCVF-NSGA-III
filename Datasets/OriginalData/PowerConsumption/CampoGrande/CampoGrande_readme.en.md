Back to root guide: [power-charging-ves_readme.en.md](./../../../../docs/power-charging-ves_readme.en.md)

# CampoGrande — Original Power Consumption Data

> **Location**: `Datasets/OriginalData/PowerConsumption/CampoGrande`
> **File**: `energisaDemanda.csv`

## Description
- Raw feeder/substation demand data used to build the Campo Grande daily profiles.
- Consumed by notebooks in `Codes/B_Inputs/PowerConsumption/` to create 10-minute, 144-TS day schemas (`pc_cgr_*.csv`).

## Expected Usage
1) Keep the raw CSV here unchanged.
2) In the B_Inputs notebooks, set the source path to this folder.
3) Outputs are saved to `Datasets/ProcessedData/Cities/CampoGrande/` with the naming convention `pc_cgr_{yyyymmdd}[_{season}_{dow}][_vN].csv`.

## Metadata to capture (if available)
- Data source/owner (utility), time range, timezone.
- Column meanings/units (ensure power in kW).
