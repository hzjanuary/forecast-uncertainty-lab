"""Replay the frozen CPU pilot and fail on changed archived results."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from .__main__ import run

PILOT_SHA256 = "2c7f06b436591a845a6c4be92ca81e2dddf3a083c5d503c0ee6ace57baa6cfcf"


def compare(expected, observed, path="$", *, permit_data_hash_drift=False):
    """Compare shape, identities and full metrics with narrow float tolerance."""
    if path == "$.data_sha256" and permit_data_hash_drift:
        if not isinstance(observed, str) or len(observed) != 64 or any(c not in "0123456789abcdef" for c in observed):
            raise ValueError(f"Invalid digest at {path}")
        return
    if type(expected) is not type(observed):
        raise ValueError(f"Type mismatch at {path}")
    if isinstance(expected, dict):
        if expected.keys() != observed.keys():
            raise ValueError(f"Key mismatch at {path}")
        for key in expected:
            compare(expected[key], observed[key], f"{path}.{key}", permit_data_hash_drift=permit_data_hash_drift)
    elif isinstance(expected, list):
        if len(expected) != len(observed):
            raise ValueError(f"Length mismatch at {path}")
        for index, (a, b) in enumerate(zip(expected, observed)):
            compare(a, b, f"{path}[{index}]", permit_data_hash_drift=permit_data_hash_drift)
    elif isinstance(expected, float):
        if not math.isfinite(expected) or not math.isfinite(observed) or not math.isclose(expected, observed, rel_tol=1e-12, abs_tol=1e-12):
            raise ValueError(f"Numeric mismatch at {path}")
    elif expected != observed:
        raise ValueError(f"Value mismatch at {path}")


def verify(archive: Path, config: Path, *, permit_data_hash_drift=False):
    raw = archive.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PILOT_SHA256:
        raise ValueError("Frozen pilot archive SHA-256 mismatch")
    expected = json.loads(raw)
    actual = run(json.loads(config.read_text()))
    compare(expected, actual, permit_data_hash_drift=permit_data_hash_drift)
    return {"cases": len(actual["cases"]), "data_hash_matches": expected["data_sha256"] == actual["data_sha256"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("results/pilot.json"))
    parser.add_argument("--config", type=Path, default=Path("configs/pilot.json"))
    parser.add_argument("--permit-data-hash-drift", action="store_true", help="Diagnostic only for platform-specific float representation; never used in CI")
    args = parser.parse_args()
    try:
        result = verify(args.archive, args.config, permit_data_hash_drift=args.permit_data_hash_drift)
    except ValueError as exc:
        parser.exit(1, f"Replay failed: {exc}\n")
    print(f"Verified {result['cases']} archived cases and all aggregate metrics; data SHA-256 match: {result['data_hash_matches']}")


if __name__ == "__main__":
    main()
