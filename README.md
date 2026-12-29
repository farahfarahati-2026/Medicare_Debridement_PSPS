# Economics of Medicare Debridement in Aggregate Claims: reproducible analysis

This repository holds two analyses: the 2025 scenario tables (below) and the [2013 to 2024 spending growth and break-even analysis](#spending-growth-and-break-even-analysis-2013-to-2024).

Code and data that reproduce Tables 1 to 6 of the manuscript "Economics of Medicare Debridement in Aggregate Claims: A Scenario Framework" (Farahati and Rahimian), using calendar year 2025 public data.

## Data

| Source | Where | In this repository? |
|---|---|---|
| CMS Physician/Supplier Procedure Summary (PSPS), CY2025, public use file (free). Full file: 14,474,585 rows. Downloaded October 23, 2026. https://data.cms.gov/summary-statistics-on-use-and-payments/physiciansupplier-procedure-summary | CMS | No (330 MB zip). Download it yourself. |
| Eight-code extract of the PSPS file (139,875 rows: HCPCS 11042, 11043, 11044, 11045, 11046, 11047, 97597, 97598) | `PSPS25_8codes.csv` | Yes |
| U.S. Census Bureau 2023 National Population Projections, main series, `np2023_d1_mid.csv`. https://www2.census.gov/programs-surveys/popproj/datasets/2023/2023-popproj/np2023_d1_mid.csv | Census | Yes (repository root) |

Do not use the paid Limited Data Set page. Columns used: `HCPCS_CD`, `PLACE_OF_SERVICE_CD`, `PSPS_SUBMITTED_SERVICE_CNT`, `PSPS_NCH_PAYMENT_AMT`.

## Run

Command line (use the extract, or the full CMS zip):

```
pip install -r requirements.txt
python psps_debridement.py --psps PSPS25_8codes.csv --census np2023_d1_mid.csv --out results
```

Google Colab: open `PSPS_Debridement_Colab.ipynb`, upload the PSPS file (extract or full zip) when prompted, and run all cells.

Outputs: one CSV per table and `psps_tables.xlsx` in the output folder.

An Excel version with live formulas, built step by step from the same raw data, is in `PSPS25_Steps.xlsx`.

## Check the install

```
python test_pipeline.py
```

This builds a synthetic file that matches the CY2025 aggregates behind the manuscript, runs the pipeline, and confirms the published numbers. It needs no download.

## Method in brief

- Primary codes 11042, 11043, 11044, 97597 are modeled. Add-on codes 11045, 11046, 11047, 97598 are descriptive only.
- Visible-cell basis: services and payments are limited to cells with an unsuppressed service count. Suppressed cells (shown as `*`, 1 to 10 services) still carry payment.
- Upper bound: each suppressed cell holds at most 10 services.
- Setting groups: Office (POS 11); Hospital outpatient department, HOPD (POS 19, 22); Home and nursing facility (POS 12 home, 13 assisted living, 31 skilled nursing, 32 nursing facility).
- Demographic scenarios scale services and payments by growth in the 65+ population relative to 2025, holding use per person, coding, and prices constant.
- Break-even reduction in service frequency = 1 - 1/m for demographic multiplier m.

## Key results (CY2025)

3,495,453 visible primary-code services and $240.3 million in NCH payments across the three settings; at most 563,060 additional services in suppressed cells; 2040 multiplier 1.24; break-even reduction 19.1%.

## Spending growth and break-even analysis (2013 to 2024)

A second analysis asks what drove growth in Medicare fee-for-service payments for the four primary codes, and how many services a claim review must prevent to cover its own cost.

```
pip install -r requirements.txt
python spending_growth_breakeven.py --out results_growth
```

It runs in seconds, needs no download, checks that the terms add to the total change, and writes one CSV per table.

| Output file | Table |
|---|---|
| `table1_and_A1_annual_measures.csv` | Table 1 and Appendix Table A1 |
| `table2_decomposition.csv` | Table 2 and Figure 1, Panel A |
| `table3_settings.csv` | Table 3 and Figure 1, Panel B |
| `table4_clinicians.csv`, `clinician_by_setting.csv` | Table 4 and clinician results by setting |
| `table5_breakeven.csv` | Table 5 |
| `tableA2_inputs.csv` | Appendix Table A2 |
| `sensitivity_*.csv` | Sensitivity results in the text |

### Data for this analysis

All extracts come from the public CMS data interface, December 28, 2026.

| File | Content | Source |
|---|---|---|
| `geography_service_2013_2024.csv` | National rows by code and place-of-service group (F facility, O nonfacility) | Medicare Physician & Other Practitioners by Geography and Service |
| `part_b_enrollment_2013_2024.csv` | Original Medicare Part B enrollees, annual, national (`B_ORGNL_MDCR_BENES`) | Medicare Monthly Enrollment |
| `psps_by_setting_2013_2019_2024_2025.csv` | PSPS totals by code and setting | PSPS |
| `psps_by_clinician_2013_2024.csv` | PSPS totals by setting for specialty 48 (podiatry), 50 (nurse practitioner), 97 (physician assistant) | PSPS |

The two PSPS files are sums of the public rows, not the rows themselves. Settings: OFF or OFFICE = POS 11; HOPD = 19, 22; NF31 = 31; NF32 = 32; HOME = 12, 13; NF_HOME = 12, 13, 31, 32; OTH or OTHER = all others. `nch_visible` is payment in cells with a visible service count; `nch_suppressed` is payment in cells whose count is hidden (`*`).

### Check the extracts against CMS

Open this address in a web browser, with a dataset ID from the table and any of the four codes. It returns the two national rows (F and O) for that year.

`https://data.cms.gov/data-api/v1/dataset/DATASET_ID/data?filter[HCPCS_Cd]=11042&filter[Rndrng_Prvdr_Geo_Lvl]=National&size=10`

| Year | Dataset ID | Year | Dataset ID |
|---|---|---|---|
| 2013 | 3c2a4756-0a8c-4e4d-845a-6ad169cb13d3 | 2019 | 673030ae-ceed-4561-8fca-b1275395a86a |
| 2014 | 28181bd2-b377-4003-b73a-4bd92d1db4a9 | 2020 | 31eb3018-43e0-4259-a0d8-e7a1112ffd08 |
| 2015 | dbee9609-2c90-43ca-b1b8-161bd9cfcdb2 | 2021 | f00f462f-bb61-48b1-a321-1c50d78ce175 |
| 2016 | c7d3f18c-2f00-4553-8cd1-871b727d5cdd | 2022 | 87304f15-9ed0-41dc-a141-6141a0327453 |
| 2017 | 8e96a9f2-ce6e-46fd-b30d-8c695c756bfd | 2023 | ddee9e22-7889-4bef-975a-7853e4cd0fbb |
| 2018 | 05a85700-052f-4509-af43-7042b9b35868 | 2024 | 0c75b0b3-b40f-4007-a5ac-f9f2fed95862 |

- Enrollment: dataset `d7fabe1e-d19b-4333-9eff-e80e0643f2fd`, filters `YEAR`, `MONTH=Year`, `BENE_GEO_LVL=National`.
- PSPS: filter `HCPCS_CD`, 5,000 rows a page (`size`, `offset`). 2013 `53027e7f-1b1d-4628-a286-03b0bc0b5f2f`; 2019 `0ce67ad8-524b-4d4f-8ac8-55f4a68f0711`; 2024 `647c8fa8-5dd6-460d-a2ec-18faf15b3fb2`; 2025 `aa28896d-e502-4742-8b8d-65177ff45c7a`.
- The script checks that the 2025 totals equal the ones that `PSPS25_8codes.csv` gives (3,608,047 visible services; $249,512,970).

### Method in brief

- Payment = Part B enrollment x treated beneficiaries per enrollee x code mix x setting mix x services per treated beneficiary x payment per service, decomposed with the additive logarithmic mean Divisia index (Ang, 2005, https://doi.org/10.1016/j.enpol.2003.10.010).
- Beneficiary counts are summed over code and place group, so a person can be counted more than once.
- Break-even = review cost per claim / Medicare payment per service. Review costs: GAO-16-394, page 26 (https://www.gao.gov/assets/gao-16-394.pdf), adjusted to 2024 dollars with the CPI-U.
- The results are descriptive. They do not identify causes or measure whether services were necessary.

## Citation

Farahati F, Rahimian M. Economics of Medicare Debridement in Aggregate Claims: A Scenario Framework. Manuscript submitted to Applied Health Economics and Health Policy, 2026.

## License

Code: MIT License (see `LICENSE`). Copyright (c) 2026 Farah Farahati, Global Wellness Advisors LLC.

Data: the CMS PSPS file and the Census projections are U.S. government public data and remain subject to the terms of their publishers. The extract in the repository root contains only rows from the public CMS file.
