"""Run pretrained person-pose inference on the course video.

The exported video contains model detections and keypoints. Event captions are
explicitly sourced from the supplied annotation CSV; they are not predictions.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from ultralytics import YOLO

from src.common.masks import filter_detections, load_masks

COCO_LINKS = (
    (5, 7), (7, 9), (6, 8), (8, 10), (5, 6), (5, 11), (6, 12),
    (11, 12), (11, 13), (13, 15), (12, 14), (14, 16),
)


def read_events(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def active_events(events: list[dict[str, str]], frame: int) -> list[dict[str, str]]:
    result = []
    for event in events:
        try:
            if int(event["start_frame"]) <= frame <= int(event["end_frame"]):
                result.append(event)
        except (KeyError, ValueError):
            continue
    return result


def draw_pose(frame: np.ndarray, box: list[float], points: np.ndarray, scores: np.ndarray, label: str) -> None:
    x1, y1, x2, y2 = map(int, box)
    cv2.rectangle(frame, (x1, y1), (x2, y2), (50, 220, 165), 2)
    cv2.putText(frame, label, (x1, max(22, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.58,
                (50, 220, 165), 2, cv2.LINE_AA)
    for a, b in COCO_LINKS:
        if scores[a] >= 0.25 and scores[b] >= 0.25:
            cv2.line(frame, tuple(np.round(points[a]).astype(int)),
                     tuple(np.round(points[b]).astype(int)), (40, 190, 255), 2, cv2.LINE_AA)
    for (x, y), conf in zip(points, scores):
        if conf >= 0.25:
            cv2.circle(frame, (int(x), int(y)), 3, (255, 190, 40), -1, cv2.LINE_AA)


def run_video(
    video: Path,
    output_dir: Path,
    weights: Path,
    config: Path,
    annotations: Path,
    frame_step: int = 5,
    image_size: int = 640,
    confidence: float = 0.25,
) -> dict[str, Any]:
    """Write a pose-overlay MP4, per-sampled-frame JSONL and event snapshots."""
    output_dir.mkdir(parents=True, exist_ok=True)
    weights.parent.mkdir(parents=True, exist_ok=True)
    snapshots = output_dir / "snapshots"
    snapshots.mkdir(exist_ok=True)
    events = read_events(annotations)
    masks = load_masks(str(config))
    model = YOLO(str(weights))
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise OSError(f"无法打开视频：{video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    out_fps = fps / frame_step
    movie = output_dir / "pose_demo.mp4"
    writer = cv2.VideoWriter(str(movie), cv2.VideoWriter_fourcc(*"mp4v"), out_fps, (width, height))
    if not writer.isOpened():
        cap.release()
        raise OSError(f"无法创建演示视频：{movie}")

    jsonl_path = output_dir / "frame_predictions.jsonl"
    counts = {"frames_inferred": 0, "raw_person_boxes": 0, "boxes_after_masks": 0}
    snapshot_done: set[str] = set()
    last_rows: list[dict[str, Any]] = []
    last_annotations: list[dict[str, str]] = []
    frame_index = 0

    with jsonl_path.open("w", encoding="utf-8") as log:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if frame_index % frame_step:
                frame_index += 1
                continue
            result = model.predict(frame, imgsz=image_size, conf=confidence, verbose=False)[0]
            boxes = result.boxes.xyxy.cpu().numpy() if result.boxes is not None else np.empty((0, 4))
            confs = result.boxes.conf.cpu().numpy() if result.boxes is not None else np.empty((0,))
            raw = [{"index": i, "bbox": box.tolist(), "conf": float(confs[i])}
                   for i, box in enumerate(boxes)]
            kept = filter_detections(raw, width, height, masks, mode="center")
            kps = result.keypoints.data.cpu().numpy() if result.keypoints is not None else np.empty((0, 17, 3))
            last_rows = []
            for det in kept:
                i = int(det["index"])
                points, scores = kps[i, :, :2], kps[i, :, 2]
                last_rows.append({"bbox": det["bbox"], "confidence": det["conf"],
                                  "keypoints_xy": points.round(1).tolist(),
                                  "keypoint_confidence": scores.round(3).tolist()})
            last_annotations = active_events(events, frame_index)
            counts["frames_inferred"] += 1
            counts["raw_person_boxes"] += len(raw)
            counts["boxes_after_masks"] += len(kept)
            log.write(json.dumps({"frame": frame_index, "time_seconds": round(frame_index / fps, 3),
                                  "detections": last_rows,
                                  "annotation_markers": [e["event_id"] for e in last_annotations]},
                                 ensure_ascii=False) + "\n")
            if counts["frames_inferred"] % 50 == 0:
                print(f"Inference {counts['frames_inferred']} frames / {total // frame_step} planned", flush=True)

            rendered = frame.copy()
            for i, row in enumerate(last_rows, start=1):
                draw_pose(rendered, row["bbox"], np.asarray(row["keypoints_xy"]),
                          np.asarray(row["keypoint_confidence"]), f"person {i}  {row['confidence']:.2f}")
            stamp = f"PRETRAINED YOLO POSE | frame {frame_index} | {frame_index/fps:05.1f}s"
            cv2.rectangle(rendered, (22, 20), (920, 61), (18, 38, 52), -1)
            cv2.putText(rendered, stamp, (34, 49), cv2.FONT_HERSHEY_SIMPLEX, 0.72,
                        (240, 248, 250), 2, cv2.LINE_AA)
            if last_annotations:
                labels = "CSV annotation: " + ", ".join(
                    f"{e['event_id']} {e['type']} {e['door_side']}" for e in last_annotations
                )
                cv2.rectangle(rendered, (22, 72), (min(width - 22, 1120), 112), (18, 38, 52), -1)
                cv2.putText(rendered, labels[:110], (34, 100), cv2.FONT_HERSHEY_SIMPLEX,
                            0.66, (80, 235, 205), 2, cv2.LINE_AA)
            writer.write(rendered)
            for event in events:
                eid = event.get("event_id", "event")
                mid = (int(event.get("start_frame") or 0) + int(event.get("end_frame") or 0)) // 2
                if eid not in snapshot_done and abs(frame_index - mid) <= frame_step // 2:
                    snap = rendered.copy()
                    cv2.imwrite(str(snapshots / f"{eid}.jpg"), snap, [cv2.IMWRITE_JPEG_QUALITY, 92])
                    snapshot_done.add(eid)
            frame_index += 1

    cap.release(); writer.release()
    summary = {
        "source_video": str(video), "source_fps": fps, "source_frames": total,
        "source_size": [width, height], "inference_frame_step": frame_step,
        "output_fps": out_fps, "pose_model": weights.name,
        "weights_sha256": hashlib.sha256(weights.read_bytes()).hexdigest(),
        "image_size": image_size, "confidence_threshold": confidence,
        "model_is_official_pretrained_pose": True,
        "action_classifier_trained_on_course_data": False,
        "annotation_markers_from_csv_not_predictions": True,
        "annotation_events": len(events), "snapshot_events": sorted(snapshot_done),
        **counts,
        "note": "Boxes/keypoints are model inference. Event labels are supplied annotations; no course-trained action classifier is claimed.",
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary
