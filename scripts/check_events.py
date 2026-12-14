# -*- coding: utf-8 -*-
"""校验 events.csv：表头、必填项、枚举值、帧号范围、起止顺序、重复编号。

用法：
    python scripts/check_events.py                      # 默认检查 data/annotations/events.csv
    python scripts/check_events.py tmp/events_张三.csv   # 检查某人分头标注的临时文件

退出码：0 = 通过（可能有待填警告）；1 = 有错误，必须修。
"""

from __future__ import annotations

import csv
import sys

HEADER = [
    "event_id", "video", "start_frame", "end_frame", "door_side", "type",
    "n_person", "door_open", "pass", "wait_time", "annotator", "notes",
]
DOOR_SIDE = {"left", "right", "both"}
TYPE = {"normal", "climb", "step_over", "reach_in", "unclear"}
YESNO = {"yes", "no", "unknown"}
VIDEO_FRAMES = 4950  # 198 s × 25 fps


def main(path: str) -> int:
    errors: list[str] = []
    warns: list[str] = []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        header = list(reader.fieldnames or [])
        rows = list(reader)

    if header != HEADER:
        errors.append(f"表头不对：期望 {HEADER}，实际 {header}")
        return report(errors, warns, len(rows))

    ids: list[str] = []
    pending = 0
    for i, r in enumerate(rows, start=2):
        eid = (r["event_id"] or "").strip()
        if not eid:
            errors.append(f"第 {i} 行 event_id 为空")
        elif eid in ids:
            errors.append(f"第 {i} 行 event_id 重复：{eid}")
        ids.append(eid)

        if (r["door_side"] or "").strip() not in DOOR_SIDE:
            errors.append(f"{eid}: door_side 必须是 {sorted(DOOR_SIDE)}")
        if (r["type"] or "").strip() not in TYPE:
            errors.append(f"{eid}: type 必须是 {sorted(TYPE)}")
        for col in ("door_open", "pass"):
            if (r[col] or "").strip() not in YESNO:
                errors.append(f"{eid}: {col} 必须是 {sorted(YESNO)}")

        s, e = (r["start_frame"] or "").strip(), (r["end_frame"] or "").strip()
        if not s or not e:
            pending += 1
            continue
        try:
            si, ei = int(s), int(e)
        except ValueError:
            errors.append(f"{eid}: start/end 必须是整数帧号")
            continue
        if not (0 <= si < ei <= VIDEO_FRAMES):
            errors.append(f"{eid}: 帧号越界或顺序反了（0 ≤ start < end ≤ {VIDEO_FRAMES}）")
        if ei - si < 15:
            warns.append(f"{eid}: 事件只有 {ei - si} 帧（<0.6 s），确认没标漏")

    if pending:
        warns.append(f"{pending} 行 start/end 还没填（D1 核帧会的任务）")
    return report(errors, warns, len(rows))


def report(errors: list[str], warns: list[str], n: int) -> int:
    print(f"检查完成：{n} 行")
    for w in warns:
        print(f"  [警告] {w}")
    for e in errors:
        print(f"  [错误] {e}")
    if errors:
        print(f"\n{len(errors)} 个错误，必须修完再合并")
        return 1
    print("没有错误，可以提交" if not warns else "没有错误；警告项确认后即可提交")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "data/annotations/events.csv"))
