# PhytoCast(Forecasting vegetation stress with measurable uncertainty)

Forecasting satellite vegetation anomalies 2 to 8 weeks ahead, and testing honestly how well those forecasts transfer to regions and years they were not trained on.

> **Status: planning (Stage 0).** No data has been assembled, no model has been trained, and nothing here claims any forecasting skill yet. This README grows as the project does; every claim will point to a result that can be reproduced from this repository.

## Research question

How well do machine-learning forecasts of satellite vegetation stress transfer to regions and years they were not trained on, and can uncertainty estimates tell users when not to trust them?

## Approach

- **Target:** vegetation-condition anomaly (observed NDVI against a location- and season-specific norm). An anomaly is a proxy for stress, not proof of drought.
- **Evaluation first:** chronological and geographic holdouts, simple baselines before any complex model, and automated tests that no input uses information from after the forecast is issued.
- **Built in small steps:** the history of this repository is the development log, one change per commit.

## Repository layout

```
src/phyto_cast/   the Python package
tests/           automated tests
docs/            concept, research protocol, decisions (added next)
```

## Licence

To be decided.
