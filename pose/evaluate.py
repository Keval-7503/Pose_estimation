"""Evaluation runner for both baselines; exports simple CSV/PNG under reports/DATESTAMP."""
from __future__ import annotations
import argparse
import csv
import os
from datetime import datetime

from . import metrics
from . import pnp_baseline
from . import depth_icp_baseline


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=str, default="..\\dataset")
    parser.add_argument("--preset", type=str, default="both")
    parser.add_argument("--report", type=str, default="..\\reports")
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()

    out_dir = os.path.join(args.report, datetime.now().strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out_dir, exist_ok=True)

    if args.preset in ["pnp", "both"]:
        pnp_baseline.main()
    if args.preset in ["icp", "both"]:
        depth_icp_baseline.main()

    # Placeholder CSV to confirm pipeline
    with open(os.path.join(out_dir, "summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["method", "images", "notes"])
        w.writerow(["pnp", args.limit, "placeholder"])
        w.writerow(["depth_icp", args.limit, "placeholder"])
    print(f"[evaluate] Report written to: {out_dir}")


if __name__ == "__main__":
    main()
