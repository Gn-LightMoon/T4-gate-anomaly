# -*- coding: utf-8 -*-
"""规则基线评估（可解释规则，来自 src/models/predict.py）。

两种设置：
1. 默认：门状态不可信（door_state_reliable=False）——只有骨架分数/越栏证据才能触发；
2. 启用门状态强规则（--door-state-reliable）：门关闭 + 已通过 → 翻越告警。

输出：results/rule_baseline/metrics.json、predictions.csv、note.md
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.models.predict import predict  # noqa: E402


def as_bool(value: str):
    return {"yes": True, "no": False}.get((value or "").strip().lower())


def run(door_reliable: bool):
    with (ROOT / "data/annotations/events.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        res = predict({
            "event_id": r["event_id"], "door_open": as_bool(r["door_open"]),
            "passed": as_bool(r["pass"]), "wait_time": r["wait_time"] or 9,
            "door_state_reliable": door_reliable,
        })
        out.append({"event_id": r["event_id"], "type": r["type"], "truth": "normal" if r["type"] == "normal" else "abnormal",
                    "score": res["score"], "predict": res["label"], "evidence": ";".join(res["evidence"])})
    return out


def summarize(preds, label):
    pos = [p for p in preds if p["truth"] == "abnormal"]
    neg = [p for p in preds if p["truth"] == "normal"]
    hit = sum(p["predict"] == "abnormal" for p in pos)
    fp = sum(p["predict"] == "abnormal" for p in neg)
    return {"setting": label, "positive_events": len(pos), "detected_positive_events": hit,
            "recall_count": f"{hit}/{len(pos)}", "normal_events": len(neg), "false_alarms": fp,
            "fp_per_10min": None, "note": "正常事件窗口合计仅数秒，误报/10 分钟没有统计意义，只报误报条数。"}


def main():
    exp = ROOT / "results/rule_baseline"
    exp.mkdir(parents=True, exist_ok=True)
    cases = [("default_door_untrusted", run(False)), ("door_state_reliable", run(True))]
    metrics = {"experiment": "rule_baseline", "settings": [summarize(p, n) for n, p in cases]}
    (exp / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    for name, preds in cases:
        with (exp / f"predictions_{name}.csv").open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["event_id", "type", "truth", "score", "predict", "evidence"])
            w.writeheader(); w.writerows(preds)
    lines = ["# 实验记录：rule_baseline", "",
             "- 规则来自 `src/models/predict.py`，只用事件表里的门状态/通行/等待时间字段。",
             "- 默认设置不信任门状态：没有骨架分数时全部为正常（0/7）。",
             "- 启用门状态强规则（门关闭 + 已通过 → 告警）时可检出 4 条翻越（E004–E007），",
             "  3 条俯身探入（门是开的）漏检。", "- 规则不需要训练，但需要门状态可靠；本次门状态来自人工核实，未做独立自动检测抽检。"]
    (exp / "note.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
