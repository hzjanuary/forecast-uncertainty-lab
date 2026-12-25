# Chronos-2 T4 pilot — measured on 2026-12-25

A capped Colab run using [the pinned notebook](../notebooks/colab_chronos2_capped.ipynb) evaluated one original synthetic variance-jump series (seed 17) with 40 one-step origins: 16 calibration and 24 test, including 16 post-shift test origins. All methods use the identical chronological cohort. Model `amazon/chronos-2`, revision `0f8a440441931157957e2be1a9bce66627d99c76`, float32 on Tesla T4; source generator revision `0267928ccbaa3a8fdc4da10fd93a3e590cff3b3e`.

Nominal interval coverage: 80%. Higher coverage alone is not sufficient: width and interval score matter.

| Method | Test coverage | Post-shift coverage | Post-shift mean width | Post-shift interval score | Test MAE |
|---|---:|---:|---:|---:|---:|
| Chronos native | 54.17% | 56.25% | 4.727 | 11.946 | 1.801 |
| Chronos fixed conformal | 37.50% | 31.25% | 1.689 | 16.981 | 1.801 |
| Chronos rolling conformal | 62.50% | 62.50% | 5.203 | 11.221 | 1.801 |
| Seasonal naive fixed conformal | 16.67% | 6.25% | 1.817 | 20.413 | 2.191 |
| Seasonal naive rolling conformal | 58.33% | 56.25% | 6.175 | 12.158 | 2.191 |

The rolling conformal Chronos interval covered 10/16 post-shift observations versus 5/16 for fixed conformal and 9/16 for the native quantiles. This is a trade-off: rolling mean width rose to 5.203 versus 1.689 for fixed calibration, while the interval score fell from 16.981 to 11.221. It still misses the nominal 80% target. Chronos test MAE 1.801 versus seasonal naive 2.191 is descriptive for this single trajectory; no generalization or significance claim.

Measured forecast wall time 13.073 s for 40 origins; first origin 8.397 s; subsequent median 95.5 ms. Synchronized single-origin end-to-end pipeline timing; no throughput claim. Peak CUDA allocated during forecasts 464.3 MiB including model, not device total. No fine-tuning or TimesFM run.

See [raw JSON report](chronos2-capped-synthetic-report.json) for 40 individual observations and predictions, config, package versions, full summaries, and all latencies. Future evaluation should repeat across the original 20 trajectories and an independently chosen public benchmark before making stronger claims.
