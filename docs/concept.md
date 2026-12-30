# Phytocast: Project Concept

**Version 0.2 | Planning document.** No data has been assembled, no model has been trained, and this document makes no claim about forecasting skill. Definitions that affect results are fixed separately in the research protocol, before any modelling.

## 1. Vision

Select a location in Europe, see how its vegetation condition differs from its seasonal norm, and get a probabilistic forecast of that condition 2 to 8 weeks ahead, together with a clear signal of when the forecast should not be trusted.

## 2. Research question

> How well do machine-learning forecasts of satellite vegetation stress transfer to regions and years they were not trained on, and can uncertainty estimates tell users when not to trust them?

The engineering ambition is an auditable, reproducible path from data to forecast. The scientific ambition is a defensible evaluation of transfer, uncertainty calibration and selective prediction (declining to forecast when evidence is weak). The science comes first; any service or interface is built on top of it later.

## 3. Problem

A raw greenness value is hard to interpret: a value that is low for one place or month can be normal elsewhere. Even a real anomaly does not automatically mean drought, because harvest, land-cover change, phenology, cloud contamination, fire, pests and management also change satellite signals.

Phytocast therefore treats the **vegetation-condition anomaly** as the measured quantity and **stress** as an operational proxy whose meaning has to be examined, not assumed.

## 4. Who might use it

One data and forecasting core could serve several uses, without pretending their decisions are the same.

| Use | Appropriate role | Not claimed |
|---|---|---|
| Agriculture | Regional crop-condition screening, scouting priorities | Field-level yield forecasts |
| Insurance | Portfolio-level anomaly monitoring, exploratory risk signal | Claims decisions or pricing |
| Supply chains | Watching sourcing regions for possible disruption | Shipment forecasts |
| Nature-based carbon projects | Ecosystem-condition monitoring and early warning | Measuring, verifying or certifying carbon stocks |

## 5. Hypotheses

Stated now, tested later, and ranked before any results are seen.

**Primary**
- **H1 (transfer):** accuracy and calibration are worse on unseen regions and unseen years than on data like the training data.
- **H3 (uncertainty):** a well-evaluated uncertainty method separates reliable from unreliable forecasts better than one global error threshold.
- **H4 (selective prediction):** a rule fixed in advance for withholding forecasts lowers the error of the forecasts that are issued, at a measurable cost in coverage.

**Secondary**
- **H2 (information):** weather, soil moisture and recent vegetation history improve some horizons compared with seasonal and persistence baselines.
- **H5 (heterogeneity):** skill and calibration vary with lead time, ecosystem, season, region and observation quality.

## 6. Decisions for version 1

| Decision | Choice | Reason |
|---|---|---|
| Vegetation target | MODIS NDVI, 250 m, 16-day composites (MOD13Q1) | Records from 2000 give 20+ years for seasonal norms and year holdouts. Sentinel-2 has far shorter history, heavy cloud handling and very large downloads. |
| Weather and soil moisture | ERA5-Land reanalysis (historical only) | Long history on a 0.1° grid (about 9 km). It is historical information, not a forecast. |
| Forecast inputs | **None in version 1**; past information only | Avoids forecast-archive access and licence questions, and avoids the 46-day limit of sub-seasonal forecasts, so week 8 stays in scope. Forecast inputs become a later extension that tests H2 directly. |
| Pilot area | Central Europe and the Iberian Peninsula | Two contrasting climates, so tests on unseen regions are meaningful. |
| Time step | 16-day composites; horizons of 1 to 4 composites ahead (about 16, 32, 48 and 64 days) | Matches the native data instead of inventing a weekly series. To be confirmed in the protocol. |
| Common grid | ERA5-Land 0.1°, with NDVI aggregated up using quality flags | A fine satellite pixel does not make coarse weather information fine. |

## 7. Approach

- **Baselines before models:** seasonal norm only, then persistence of the latest anomaly, then seasonal autoregression, then regularised linear models, then tree ensembles. A deep spatiotemporal model only if the evidence justifies it.
- **Splits that respect dependence:** chronological holdouts with a gap, whole-region holdouts, and a final test set that is held out in both place and time. No random pixel splits.
- **Leakage controls as tests:** no input may be available after the forecast issue time, and the seasonal norm uses training years only.
- **Honest uncertainty:** quantile and ensemble methods first, conformal methods evaluated empirically. Coverage must be checked on held-out regions and years, because the usual guarantees can fail under shift.
- **Reporting:** results by horizon and by subgroup, with intervals that respect spatial and temporal dependence.

## 8. Later product ideas (not part of version 1)

After the research result exists, the same pipeline could be served through a versioned API and a Streamlit interface, with a spatial database, container builds and monitoring. The interface would show the anomaly, the forecast, the interval and a visible "why trust or not trust" status with reason codes. Nothing in this section is started or promised.

## 9. Stages

| Stage | Goal | Exit criterion |
|---|---|---|
| 0. Protocol | Fix definitions, splits and metrics before looking at results | Written research protocol and data feasibility notes |
| 1. Observations | One vegetation source and one weather source, quality control, anomaly baseline | Independently checked anomaly series for a pilot area |
| 2. Baselines | Persistence, climatology and simple models under strict splits | Reproducible benchmark report with failure cases |
| 3. Transfer and uncertainty | Region and year holdouts, intervals, abstention | Evidence on the primary hypotheses |
| 4. Extensions | Forecast inputs, optional service and interface | Only if the earlier stages support it |

## 10. Risks and limits

1. **Construct validity:** NDVI anomalies do not uniquely measure stress, drought, yield loss or carbon change.
2. **Forecastability:** long horizons may be too uncertain to serve. Skill is never assumed; it is measured against baselines.
3. **Transfer:** apparent skill can come from neighbouring pixels, shared years or the seasonal cycle instead of a transferable signal.
4. **Uncertainty:** nominal intervals can lose coverage under distribution shift, so empirical failures are reported.
5. **Land use:** harvest, irrigation, forest disturbance and land-cover change can look like stress.
6. **Commercial use:** insurance, carbon and agricultural decisions need domain validation and governance far beyond this project.
7. **Data access and licences:** accounts, download volume and terms of use are checked before each source is adopted.
8. **Scope creep:** no module is added for portfolio breadth. If the science is weak, the result is a research prototype with the evidence stated plainly.
