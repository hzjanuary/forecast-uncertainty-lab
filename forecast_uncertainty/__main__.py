import argparse
import hashlib
import json
from pathlib import Path
from statistics import mean

from .core import evaluate
from .data import CONDITIONS, series


def run(config: dict) -> dict:
    cases = []
    data = []
    for condition in config["conditions"]:
        for seed in config["seeds"]:
            y = series(seed, condition, config["length"], config["shift_at"], config["lag"])
            data.append(y)
            result = evaluate(y, train_end=config["train_end"], test_start=config["test_start"],
                              window=config["window"], alpha=config["alpha"], lag=config["lag"], shift_at=config["shift_at"])
            cases.append({"condition": condition, "seed": seed, "summaries": result["summaries"]})
    aggregates = {}
    for condition in config["conditions"]:
        subset = [c["summaries"] for c in cases if c["condition"] == condition]
        aggregates[condition] = {}
        for method in subset[0]:
            aggregates[condition][method] = {}
            for part in subset[0][method]:
                stats = [s[method][part] for s in subset]
                aggregates[condition][method][part] = {k: mean(v[k] for v in stats) if all(v[k] is not None for v in stats) else None for k in stats[0]}
    canonical = lambda obj: json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return {"experiment": "original_synthetic_pilot_v1", "config": config,
            "config_sha256": hashlib.sha256(canonical(config)).hexdigest(),
            "data_sha256": hashlib.sha256(canonical(data)).hexdigest(),
            "aggregation": "unweighted mean across seeds; equal-length one-step series",
            "cases": cases, "aggregate": aggregates}


def main() -> None:
    p = argparse.ArgumentParser(description="Time-ordered uncertainty pilot")
    p.add_argument("--config", type=Path, default=Path("configs/pilot.json"))
    p.add_argument("--output", type=Path, default=Path("results/pilot.json"))
    a = p.parse_args()
    report = run(json.loads(a.config.read_text()))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    for condition, methods in report["aggregate"].items():
        print(condition)
        for method, by_part in methods.items():
            m = by_part.get("post_shift", by_part["overall"])
            print(f"  {method:20s} coverage={m['coverage']:.3f} width={m['mean_width']:.3f} score={m['interval_score']:.3f}")


if __name__ == "__main__":
    main()
