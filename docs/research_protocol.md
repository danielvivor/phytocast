# Phytocast Research Protocol

**Version 1.0 | Written 2026-12-30, before any data has been downloaded or any model trained.**

This protocol fixes the definitions, splits, metrics and decision rules that the evaluation will use. It exists so that results cannot quietly shape the questions. The git history of this file is the evidence of what was decided and when.

**Rules for changing it**
- Items marked **(P)** are provisional. They may be revised by a dated entry in the amendment log (section 12) *before any model is trained*, using training years only.
- Once the first model is trained, only additions are allowed (new analyses, labelled as exploratory). Primary definitions, splits, metrics and thresholds do not change.
- The final test period is used once per frozen model family (section 5.4). Results are reported whatever they show.

## 1. Question and hypotheses

> How well do machine-learning forecasts of satellite vegetation stress transfer to regions and years they were not trained on, and can uncertainty estimates tell users when not to trust them?

| ID | Hypothesis | Status |
|---|---|---|
| H1 | Accuracy and calibration are worse on unseen regions and unseen years than on data like the training data. | Primary |
| H3 | An uncertainty score separates reliable from unreliable forecasts better than a rule that uses only horizon and season. | Primary |
| H4 | A withholding rule fixed in advance lowers the error of issued forecasts, at a measurable cost in coverage. | Primary |
| H2 | Weather, soil moisture and vegetation history improve some horizons over seasonal and persistence baselines. | Secondary |
| H5 | Skill and calibration vary with lead time, ecosystem, season, region and observation quality. | Secondary |

Primary hypotheses are judged with the tests in section 8. Secondary ones are reported with effect sizes and intervals only, and are not described as confirmed or refuted by a p-value.

## 2. Data and units

| Item | Definition |
|---|---|
| Vegetation | MODIS NDVI, 250 m, 16-day composites (product MOD13Q1), 2000 to 2025. |
| Weather and soil | ERA5-Land reanalysis: precipitation, 2 m temperature, soil water of the available layers, and evaporation-related variables. Historical information only. |
| Common grid | ERA5-Land 0.1° cells (about 9 km). NDVI is aggregated up to the grid. |
| Time step | The product's own 16-day composite calendar, used as it comes (23 composites a year; the last composite of each year is shorter because the calendar restarts on 1 January, to be verified in Stage 1). |
| Pilot area | Central Europe and the Iberian Peninsula. Exact bounding boxes are fixed in the configuration file before any download. |
| Land | Vegetated land cells only. Water, bare ground, urban and permanent snow or ice are excluded. The land-cover source is chosen in Stage 1 and recorded in the amendment log. **(P)** |
| Sample | One row is one grid cell, one issue composite and one horizon. |

**Quality handling**
- A pixel counts as good only if the product's pixel-reliability and quality flags say so. The exact flag rule is written into the data dictionary at Stage 1.
- A grid cell and composite has an NDVI value only if at least **50%** of its land pixels are good. Otherwise it is missing. **(P)**
- The cell value is the mean of the good pixels.
- Missing targets are never imputed and the rows are dropped. The share dropped is reported by region, season and year, because cloud cover is not random.

## 3. Anomaly, target and events

**Anomaly (z-score).** For cell *c* and composite-of-year *k*:

`z = (NDVI - mean_ck) / sd_ck`

- `mean_ck` and `sd_ck` come from the **training-eligible years only**: for a development fold, the years in that fold's training set; for the final test, 2000 to 2017. The test years never enter the norm.
- A cell and composite needs at least **10** valid years in the reference period, otherwise it is excluded. **(P)**
- If `sd_ck` is below **0.02** NDVI units the value is flagged and excluded, because the z-score is unstable. **(P)**
- Sensitivity analyses: a robust version (median and median absolute deviation), and an expanding reference period instead of a fixed one.

**Forecast target.** The anomaly `z` at the composite `h` steps after the issue composite, for horizons **h = 1, 2, 3, 4**. These are about 16, 32, 48 and 64 days, covering the 2 to 8 week ambition.

**Issue time.** Issue composite *t* is issued at the end of its period. Everything from composite *t* and earlier counts as available. This is a simplification, because real data arrives with a delay. A sensitivity analysis removes the newest composite from every input.

**Stress event (secondary target).** `z <= -1.0` at the target composite. Event prevalence is always reported next to event metrics. A persistent event (two consecutive composites at or below -1.0) is reported as exploratory.

## 4. Inputs

Allowed inputs, all restricted to information available at issue time:

- Vegetation anomaly of composites *t*, *t-1*, *t-2* and *t-3*.
- Precipitation sums over the last 1, 2 and 4 composites, and temperature and soil-water values, each also as an anomaly against the same training-year norm.
- Seasonal position of the target (sine and cosine of the composite-of-year).
- Static descriptors that do not identify a location, such as land-cover class and elevation, once a source is chosen.

**Coordinates (latitude, longitude, cell identifiers) are not used in the primary models.** They would let a model memorise places and make unseen-region tests look better than they are. A coordinates ablation is reported separately.

## 5. Splits

### 5.1 Time

| Role | Years |
|---|---|
| Development (training, tuning, calibration) | 2000 to 2017 |
| Final test | 2018 to 2025 |

Within development, rolling-origin validation trains on years up to *Y-1* and validates on year *Y* for *Y* = 2008 to 2017. A training sample is allowed only if its **target period ends before the first issue date of the validation period**, so overlapping target windows cannot straddle the boundary.

### 5.2 Space

- The pilot area is divided into **5° by 5° blocks**.
- A fixed share of **25%** of blocks is held out for the spatial test, chosen once by random draw with seed **20261230**, recorded in a split manifest. Development uses block-wise four-fold validation inside the remaining blocks.
- All cells within **2°** of any held-out block are removed from training. **(P)** Sensitivity analyses use 1° and 0°. In Stage 1 the spatial correlation range of the anomaly is measured on training years only; if it is larger than 2°, the buffer is increased, never reduced.

### 5.3 Three evaluation regimes

| Regime | Places | Years | What it measures |
|---|---|---|---|
| A | Seen | Unseen | Transfer in time |
| B | Unseen | Seen | Transfer in space |
| C | Unseen | Unseen | Joint transfer; the final test |

### 5.4 Use of the final test

Model families, features and thresholds are chosen on development data only. Once frozen and recorded with a commit hash, the final test is evaluated once per model family. If a mistake is found afterwards, the fix is documented in the amendment log and the original result is reported alongside the corrected one.

## 6. Models

| ID | Model | Purpose |
|---|---|---|
| B0 | Seasonal norm (predicts z = 0) | Reference climatology |
| B1 | Persistence: latest anomaly carried forward | Reference persistence |
| B2 | Damped persistence: a per-horizon, per-season linear fit on the latest anomaly | Strong simple baseline |
| M1 | Regularised linear model with weather and soil inputs | Interpretable model |
| M2 | Gradient-boosted trees (point and quantile versions) | Flexible model |

A deep spatiotemporal model is considered only if M2 clearly beats B2 in development and the data volume supports it. Each horizon is modelled directly, with its own model.

## 7. Metrics

**Headline (primary):** the **mean-squared-error skill score against B0** for each horizon, `1 - MSE_model / MSE_B0`, in each regime. The same is reported against B1 and B2.

| Goal | Measures |
|---|---|
| Point forecast | MAE, RMSE, bias, skill scores. |
| Events | Precision, recall, PR-AUC, Brier score, reliability curve, with prevalence. |
| Probabilistic | Coverage and mean width of the 80% and 90% intervals, pinball loss at the 5, 10, 50, 90 and 95% quantiles. |
| Transfer | Skill in regimes B and C minus skill in regime A and in development validation. |
| Withholding | Risk-coverage curve, error of issued forecasts, share withheld by region, season and year. |

All averages weight cells by the cosine of latitude. Results are reported by horizon, regime, region block, season and year, never only as one pooled number.

## 8. Uncertainty, withholding and inference

**Methods.** Quantile gradient boosting, and split-conformal intervals calibrated on development data that is separated from training in both time and space. Conformal coverage is never assumed; it is measured.

**Calibration criterion (P).** An 80% interval is called acceptably calibrated in a regime if its empirical coverage lies within **5 percentage points** of 80%.

**Withholding rule (H4).** An uncertainty score `s` (the predicted interval width, and separately a distance-from-training-data score) is compared with a threshold `tau`.
- `tau` is chosen on development validation data so that **80%** of forecasts are issued and the 20% with the highest score are withheld.
- The same `tau` is then applied unchanged to the final test.
- The full risk-coverage curve is also reported.

**Comparison rule (H3).** The reference withholding rule withholds by the average training error of the forecast's horizon and month. H3 asks whether the uncertainty score gives lower error on issued forecasts than that reference at the same coverage.

**Inference.**
- Intervals come from a **cluster bootstrap that resamples spatial blocks and years**, 2000 replicates, fixed seed. Neighbouring cells and consecutive composites are not treated as independent.
- Primary hypotheses are tested at α = 0.05 with the **Holm correction** across the four horizons within each hypothesis, always with an effect size.
- H1 is judged by the difference in skill between regime A or B and the development validation skill; H4 by the difference in error between issued forecasts and all forecasts.

## 9. Leakage controls

Each rule becomes an automated test in the repository.

| Rule | Statement |
|---|---|
| L1 | No input has `available_at` later than the issue time. |
| L2 | Norms, scalers and any fitted preprocessing use training-eligible data only. |
| L3 | No training target period ends after the first issue date of the evaluation period. |
| L4 | No training cell lies inside the buffer of a held-out block. |
| L5 | Held-out blocks never appear in training, tuning or calibration. |
| L6 | Primary models receive no coordinates or cell identifiers. |
| L7 | The final test is not read until the freeze in section 5.4. |

## 10. Sensitivity analyses

Robust anomaly; expanding reference period; spatial buffers of 0, 1 and 2 degrees; removing the newest composite; adding coordinates; 25% versus 50% good-pixel threshold. A conclusion that depends on one of these choices is reported as fragile.

## 11. Reporting and limits

- Negative and null results are reported as clearly as positive ones.
- Every reported number is traceable to a commit, a configuration and a split manifest.
- Satellite NDVI anomalies are a proxy for vegetation condition, not a measurement of drought, physiological stress, yield or carbon. No operational claim is made.
- Reanalysis inputs are historical. They are not forecasts, and version 1 uses no forecast weather.
- Data access, licences and terms of use are checked for each source before adoption.

## 12. Amendment log

| Date | Item | Change | Reason |
|---|---|---|---|
| 2026-12-30 | All | Version 1.0 written | Initial protocol |
| 2027-01-01 | 5.2 | The held-out share is applied per region (Iberia 2 of 6 blocks, Central Europe 2 of 8, rounded half up), so both climates are always represented; overall this holds out 4 of 14 blocks (29%) instead of exactly 25%. The draw ranks blocks by a SHA-256 hash of the seed and block name instead of a library random generator, so it is identical on every machine and Python version. The result is saved in `configs/spatial_split.json`. | Clarifies the method before any data exists or any model is trained; a single overall draw could have put every held-out block in one region. |
| 2027-01-01 | 2 | Region boxes include their lower edges and exclude their upper edges. | Matches how blocks are cut, so a box ending on a block boundary does not create a one-row sliver block. |
