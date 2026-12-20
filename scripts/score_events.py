"""对 CSV 中已具备规则特征的事件运行可解释基线。"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from src.models.predict import predict


def as_bool(value: str) -> bool | None:
    return {"yes": True, "no": False, "true": True, "false": False, "": None}.get(value.strip().lower())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", nargs="?", default="data/annotations/events.csv")
    parser.add_argument("--door-state-reliable", action="store_true", help="仅在门状态抽检准确率≥80%后启用")
    args = parser.parse_args()
    with Path(args.csv_path).open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    output = []
    for row in rows:
        result = predict({
            "event_id": row["event_id"], "door_open": as_bool(row["door_open"]),
            "passed": as_bool(row["pass"]), "wait_time": row["wait_time"] or 9,
            "door_state_reliable": args.door_state_reliable,
        })
        output.append({"event_id": row["event_id"], **result})
    print(json.dumps(output, ensure_ascii=False, indent=2))
    print("规则基线只用当前事件表中的门状态与通行字段；骨架证据尚未接入。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
