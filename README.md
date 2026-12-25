# Forecast Uncertainty Lab

A small, reproducible study of uncertainty calibration for sequential
time-series forecasting under distribution shift. All published numbers in
this initial release come from an original, deterministic synthetic pilot;
there are no external benchmark or foundation-model results yet.

## Hypothesis

A trailing calibration window can adapt prediction intervals to changes in
forecast errors more quickly than a frozen interval. This is a measurable
hypothesis, not a distribution-free coverage guarantee under temporal
dependence or nonstationarity. Wider intervals may be undesirable.

## Run locally

Python 3.11+; no third-party dependencies.

```sh
python -m unittest discover -s tests -v
python -m forecast_uncertainty --config configs/pilot.json --output results/pilot.json
```

The JSON includes configuration, canonical data and config SHA-256 hashes,
per-seed metrics and per-scenario aggregate metrics. Python versions/platform
math may differ in floating-point last bits. GitHub Actions runs the unit
tests and CLI smoke check.

## Pilot design

- Four scenarios, five fixed seeds each, 480 time steps per series. Each
  series has a seasonal component and Gaussian innovations. After time 280:
  variance jumps, a level jump, or drift with periodic signed outliers;
  the stationary control has no change.
- Train only on observations 0–119 (the seasonal naive comparator does not
  fit free parameters); chronological calibration on 120–199.
- One-step rolling origins 200–479. At time t, all forecasts use y[:t]; the
  center is y[t-12]. Intervals are issued **before** adding the current error.
  No random splitting or look-ahead.
- Frozen empirical residual quantile (nearest-rank); frozen split-conformal
  absolute residual radius, rank ceil((n+1)(1-alpha)); trailing 40-observation
  conformal radius with the same rank rule. Target coverage is 90%.
  Training/calibration/test, window and alpha are fixed in the committed
  config, not selected on test metrics.
- Width is upper minus lower. Coverage is the inclusive fraction containing
  the outcome. Winkler/interval score = width + 2/alpha times distance beyond
  either endpoint (lower is better).
  MAE is point error; MASE is MAE normalized by the training-only seasonal
  naive error. Constant training yields an undefined MASE recorded as null.
  All methods share the same points, hence identical point metrics.
- Per-seed metrics are averaged equally by scenario (same number of origins).
  The “post_shift” slice includes times 280–479 even for the stationary
  control; it is a matched late-period comparison, not a stationary shift.

## Measured result (late/post-shift slice)

| Scenario | Frozen conformal coverage | Rolling coverage | Frozen → rolling width | Frozen → rolling interval score |
|---|---:|---:|---:|---:|
| Stationary control | 0.908 | 0.910 | 3.229 → 3.291 | 4.025 → 4.132 |
| Variance jump | 0.309 | 0.867 | 3.229 → 12.036 | 37.917 → 16.689 |
| Level jump | 0.852 | 0.899 | 3.229 → 5.812 | 10.397 → 8.661 |
| Drift + outliers | 0.734 | 0.894 | 3.229 → 12.439 | 19.595 → 17.258 |

Rolling improves late-period coverage in all three shift conditions in this
pilot, but misses the 90% target in the variance case and produces much wider
intervals. The stationary-control interval score is slightly worse. Frozen
empirical and full pre/post metrics are included in [results/pilot.json](results/pilot.json).
These observations do not establish statistical significance, generalization
to real time series, or superiority over tuned conformal variants.

Dataset mirror: [Forecast Uncertainty Synthetic Pilot v1](https://huggingface.co/datasets/hzjanuary/forecast-uncertainty-synthetic), containing the original chronological synthetic partitions and data provenance.

## Optional pretrained model research

[notebooks/colab_forecasters.ipynb](notebooks/colab_forecasters.ipynb) describes
a small prefix-only comparison using Chronos-2 and TimesFM 2.5, optionally
with a GPU. This notebook has not been executed here. No GPU performance
metrics, model results, or weights are included. Install the public official
packages, pin the resolved model revisions in the output, and run only as
many origins as the available compute permits. This is not a reproduction
of an official GIFT-Eval leaderboard.

## Data provenance and scope

- Synthetic generator is original source in `forecast_uncertainty/data.py`.
  No user data, external time-series files, or model weights are redistributed.
- Future external validation: [GIFT-Eval official repository](https://github.com/SalesforceAIResearch/gift-eval)
  and [dataset](https://huggingface.co/datasets/Salesforce/GiftEval). Respect the
  dataset-specific source licenses and official evaluation splits. The Monash
  [Tourism Monthly series](https://zenodo.org/records/3898465) is another
  prospective source; no external data was obtained or validated in this run.
- Optional models: [Amazon Chronos-2](https://huggingface.co/amazon/chronos-2)
  and [Google TimesFM 2.5 200M PyTorch](https://huggingface.co/google/timesfm-2.5-200m-pytorch)
  (both list Apache-2.0). Separate model and dataset licenses apply.
- Next experiments: register additional seeds and window lengths before
  evaluation; report uncertainty across independent series; evaluate real
  series on documented splits; compare native quantile intervals and
  conformalized quantile forecasts; measure latency with hardware details.

MIT applies to this repository's original code, not third-party data or models.
