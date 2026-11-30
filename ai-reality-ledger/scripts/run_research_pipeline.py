"""Run the pipeline from a repository checkout."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.pipeline import DEFAULT_CONFIG, DEFAULT_MARKET, run


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--market", type=Path, default=DEFAULT_MARKET)
    parser.add_argument("--snapshot")
    args = parser.parse_args()
    result = run(args.config, args.market, args.snapshot)
    keys = ("snapshot", "companies", "announcements", "claims", "candidate_evidence", "documented_progress")
    print(json.dumps({k: result[k] for k in keys} | {"market_events": result["finance"]["eligible_n"]}, indent=2))
