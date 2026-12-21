# -*- coding: utf-8 -*-
"""从姿态推理 JSONL 构建每个事件的骨架序列 [T,17,2]。

输入：results/video_demo/frame_predictions.jsonl（YOLO11n-pose 每 10 帧推理一次）
      data/annotations/events.csv
输出：data/processed/skeletons/<event_id>.npz
      results/skeleton_dataset_summary.json

规则：
- 按事件门侧在对应通道区域（左右 lane）内选人，跨帧用最近邻跟踪；
- 只保留置信度 >= 0.3 的关键点，缺失点坐标置 0；
- 以髋中心平移、按人体框高度归一化；
- 插值到 T=32 帧。
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
T = 32
MIN_CONF = 0.3
LANE_X = {"left": (820, 1180), "right": (1180, 1500)}   # 1920 宽下的通道 x 范围
GATE_Y = (380, 720)                                      # 闸机区域 y 范围
MAX_JUMP = 260.0


def center(bbox):
    return ((bbox[0] + bbox[2]) / 2.0, (bbox[1] + bbox[3]) / 2.0)


def pick_track(rows, event):
    side = event["door_side"]
    start, end = int(event["start_frame"]), int(event["end_frame"])
    x0, x1 = LANE_X.get(side, (800, 1600))
    ys, ye = GATE_Y
    frames = [r for r in rows if start <= r["frame"] <= end]
    cand = {}
    for r in frames:
        dets = []
        for d in r["detections"]:
            cx, cy = center(d["bbox"])
            if x0 <= cx <= x1 and ys <= cy <= ye:
                dets.append(d)
        if dets:
            cand[r["frame"]] = dets
    if not cand:
        return [], []
    keys = sorted(cand)
    mid = (start + end) / 2.0
    start_key = min(keys, key=lambda f: abs(f - mid))
    # 起始帧选离窗口中心最近且置信度最高的检测
    chosen = {}
    best = max(cand[start_key], key=lambda d: d["confidence"])
    chosen[start_key] = best
    for direction in (1, -1):
        last = best
        seq = keys[keys.index(start_key) + 1:] if direction == 1 else list(reversed(keys[:keys.index(start_key)]))
        for f in seq:
            pc = center(last["bbox"])
            d = min(cand[f], key=lambda d: (center(d["bbox"])[0] - pc[0]) ** 2 + (center(d["bbox"])[1] - pc[1]) ** 2)
            dc = center(d["bbox"])
            if ((dc[0] - pc[0]) ** 2 + (dc[1] - pc[1]) ** 2) ** 0.5 <= MAX_JUMP:
                chosen[f] = d
                last = d
    frames_sorted = sorted(chosen)
    return frames_sorted, [chosen[f] for f in frames_sorted]


def build_sequence(frames, dets):
    if not frames:
        return None
    fr = np.asarray(frames, dtype=np.float32)
    kp = np.stack([np.asarray(d["keypoints_xy"], dtype=np.float32) for d in dets])   # [N,17,2]
    conf = np.stack([np.asarray(d["keypoint_confidence"], dtype=np.float32) for d in dets])  # [N,17]
    bboxes = np.stack([np.asarray(d["bbox"], dtype=np.float32) for d in dets])       # [N,4]
    kp[conf < MIN_CONF] = 0.0
    # 髋中心（5/11、6/12 为肩/髋）
    hips = (kp[:, 11] + kp[:, 12]) / 2.0
    hip_conf = (conf[:, 11] + conf[:, 12]) / 2.0
    body_center = np.where(hip_conf[:, None] > 0.3, hips, np.stack([(bboxes[:, 0] + bboxes[:, 2]) / 2,
                                                                     (bboxes[:, 1] + bboxes[:, 3]) / 2], axis=1))
    scale = (bboxes[:, 3] - bboxes[:, 1])  # 框高作为尺度
    scale = np.maximum(scale, 20.0)
    kp_norm = (kp - body_center[:, None, :]) / scale[:, None, None]
    # 插值到 T 帧
    t = np.linspace(fr[0], fr[-1], T)
    kp_out = np.zeros((T, 17, 2), dtype=np.float32)
    conf_out = np.zeros((T, 17), dtype=np.float32)
    for j in range(17):
        for k in range(2):
            kp_out[:, j, k] = np.interp(t, fr, kp_norm[:, j, k])
        conf_out[:, j] = np.interp(t, fr, conf[:, j])
    return {"keypoints": kp_out, "scores": conf_out, "frames": t.astype(np.float32),
            "raw_frames": fr, "raw_count": len(fr)}


def main():
    rows = [json.loads(l) for l in (ROOT / "results/video_demo/frame_predictions.jsonl").read_text(encoding="utf-8").splitlines()]
    with (ROOT / "data/annotations/events.csv").open(encoding="utf-8-sig", newline="") as f:
        events = list(csv.DictReader(f))
    out_dir = ROOT / "data/processed/skeletons"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = []
    for ev in events:
        frames, dets = pick_track(rows, ev)
        seq = build_sequence(frames, dets)
        if seq is None:
            summary.append({"event_id": ev["event_id"], "type": ev["type"], "ok": False, "reason": "no detection in lane"})
            continue
        np.savez(out_dir / f"{ev['event_id']}.npz", **seq)
        summary.append({
            "event_id": ev["event_id"], "type": ev["type"], "door_side": ev["door_side"],
            "ok": True, "raw_samples": seq["raw_count"],
            "valid_joint_ratio": float((seq["scores"] >= MIN_CONF).mean()),
        })
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/skeleton_dataset_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    ok = [s for s in summary if s["ok"]]
    print(f"events={len(events)} ok={len(ok)} failed={len(summary)-len(ok)}")
    for s in summary:
        print(s["event_id"], s["type"], "ok" if s["ok"] else "FAIL", s.get("raw_samples"), round(s.get("valid_joint_ratio", 0), 2))


if __name__ == "__main__":
    main()
