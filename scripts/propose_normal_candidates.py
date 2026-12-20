"""Propose (never auto-label) normal gate-crossing intervals for human review."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def center(box: list[float]) -> tuple[float, float]:
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, default=root / "results/video_demo/frame_predictions.jsonl")
    parser.add_argument("--annotations", type=Path, default=root / "data/annotations/events.csv")
    parser.add_argument("--output", type=Path, default=root / "results/video_demo/normal_candidates_review.csv")
    parser.add_argument("--line-y", type=float, default=540, help="candidate crossing line in 1920x1080 source pixels")
    args = parser.parse_args()

    with args.annotations.open(encoding="utf-8-sig", newline="") as f:
        anomalies = list(csv.DictReader(f))
    abnormal_windows = [(int(r["start_frame"]), int(r["end_frame"])) for r in anomalies
                        if r.get("start_frame") and r.get("end_frame")]

    tracks: dict[int, list[dict]] = {}
    active: dict[int, tuple[int, float, float]] = {}
    next_id = 1
    for line in args.predictions.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        frame = int(row["frame"])
        dets = row.get("detections", [])
        pts = [(d, *center(d["bbox"])) for d in dets]
        edges = sorted(((((cx-x)**2 + (cy-y)**2)**0.5), tid, j)
                       for tid, (last, x, y) in active.items() if frame-last <= 30
                       for j, (_, cx, cy) in enumerate(pts))
        assigned_tracks: set[int] = set()
        assigned_dets: set[int] = set()
        links = []
        for distance, tid, j in edges:
            if distance <= 150 and tid not in assigned_tracks and j not in assigned_dets:
                assigned_tracks.add(tid); assigned_dets.add(j); links.append((tid, j))
        for tid, j in links:
            det, cx, cy = pts[j]
            tracks[tid].append({"frame": frame, "bbox": det["bbox"], "confidence": det["confidence"]})
            active[tid] = (frame, cx, cy)
        for j, (det, cx, cy) in enumerate(pts):
            if j in assigned_dets:
                continue
            tid = next_id; next_id += 1
            tracks[tid] = [{"frame": frame, "bbox": det["bbox"], "confidence": det["confidence"]}]
            active[tid] = (frame, cx, cy)

    candidates = []
    for tid, history in tracks.items():
        if len(history) < 4:
            continue
        history.sort(key=lambda p: p["frame"])
        for i in range(1, len(history)):
            prev, curr = history[i-1], history[i]
            px, py = center(prev["bbox"]); cx, cy = center(curr["bbox"])
            if (py - args.line_y) * (cy - args.line_y) > 0 or abs(cy-py) < 20:
                continue
            if not (0.42*1920 <= cx <= 0.84*1920):
                continue
            start, end = max(0, prev["frame"]-20), curr["frame"]+20
            if any(not (end < a or start > b) for a, b in abnormal_windows):
                continue
            segment = [p for p in history if start <= p["frame"] <= end]
            candidates.append({"candidate_id": f"N{len(candidates)+1:03d}", "track_hint": tid,
                               "start_frame": start, "end_frame": end,
                               "cross_frame": curr["frame"], "x_center": round(cx),
                               "direction": "toward_camera" if cy > py else "away_from_camera",
                               "observations": len(segment),
                               "review_label": "REVIEW_REQUIRED", "notes": "确认是否实际通过门禁、门状态及动作后再并入 events.csv"})
            break
    candidates.sort(key=lambda x: x["start_frame"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8-sig", newline="") as f:
        fields = list(candidates[0]) if candidates else ["candidate_id", "track_hint", "start_frame", "end_frame", "cross_frame", "x_center", "direction", "observations", "review_label", "notes"]
        writer = csv.DictWriter(f, fieldnames=fields); writer.writeheader(); writer.writerows(candidates)
    print(f"Proposed {len(candidates)} crossing candidates; all require manual review. Saved {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
