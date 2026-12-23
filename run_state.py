"""Run date shared by all stages, saved so reruns use the same date windows.

To start a new run, delete data/run_date.json, data/raw_repos.json and cache/github/.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import config


def get_run_time() -> datetime:
    """Return the saved run time, creating it on the first call.

    A new file takes its time from data/raw_repos.json if present, else now.
    """
    if config.RUN_DATE_PATH.exists():
        saved = json.loads(config.RUN_DATE_PATH.read_text(encoding="utf-8"))
        return datetime.fromisoformat(saved["run_time"])

    if config.RAW_REPOS_PATH.exists():
        raw = json.loads(config.RAW_REPOS_PATH.read_text(encoding="utf-8"))
        run_time = datetime.fromisoformat(raw["generated_at"])
    else:
        run_time = datetime.now(timezone.utc)

    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.RUN_DATE_PATH.write_text(
        json.dumps({"run_time": run_time.isoformat()}, indent=2), encoding="utf-8"
    )
    return run_time
