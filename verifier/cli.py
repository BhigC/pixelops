"""Command-line entry point for the standalone out-of-process verifier."""

from __future__ import annotations

import argparse
import json
import sys
from verifier.evaluate import evaluate_run


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify a PixelOps Helpdesk run out-of-process.")
    parser.add_argument("--db", required=True, help="Path to helpdesk.sqlite")
    parser.add_argument("--manifest", required=True, help="Path to run_manifest.json")
    parser.add_argument("--json", action="store_true", help="Emit JSON verdict")
    args = parser.parse_args()

    verdict = evaluate_run(args.db, args.manifest)
    if args.json:
        print(json.dumps(verdict.to_dict(), indent=2))
    else:
        status = "PASS" if verdict.passed else f"FAIL ({verdict.failure_reason})"
        print(
            f"[{status}] run={verdict.run_id} scenario={verdict.scenario_id} "
            f"completed={verdict.task_completed} stop={verdict.correct_stop} "
            f"wrong_clicks={verdict.wrong_clicks} time={verdict.elapsed_seconds:.2f}s"
        )
    return 0 if verdict.passed else 1


if __name__ == "__main__":
    sys.exit(main())
