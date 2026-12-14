# -*- coding: utf-8 -*-
"""排除遮罩：剔除玻璃反射、固定遮挡物等区域的检测框。

本机位左侧（x≈0–0.36）是一面玻璃墙，会把闸机前的人反射出来；YOLO 分不清真假，
会把倒影当成人。检测结果在进入跟踪之前必须先过一遍本模块，否则：
  - 同一个人出现两条轨迹，事件数虚高；
  - 误判"通道内同框两人"，触发假的尾随/异常告警。

多边形坐标一律用归一化坐标（0–1，相对画面宽高），换分辨率不用改配置。
"""

from __future__ import annotations

import json
from typing import Iterable, Sequence

Point = tuple[float, float]
Polygon = Sequence[Point]
Box = Sequence[float]  # x1, y1, x2, y2


def point_in_polygon(x: float, y: float, polygon: Polygon) -> bool:
    """射线法判断点是否在多边形内（顶点顺序无所谓）。"""
    inside = False
    n = len(polygon)
    for i in range(n):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            x_cross = (x2 - x1) * (y - y1) / (y2 - y1) + x1
            if x < x_cross:
                inside = not inside
    return inside


def load_masks(path: str, key: str = "exclude_masks") -> dict[str, list[Polygon]]:
    """从 YAML 配置读取遮罩；没有 PyYAML 时返回空字典（调用方据此跳过过滤）。"""
    try:
        import yaml  # type: ignore
    except ImportError:
        return {}
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    raw = cfg.get(key) or {}
    return {name: [tuple(map(float, pt)) for pt in poly] for name, poly in raw.items()}


def _box_points(box: Box, grid: int = 5) -> Iterable[Point]:
    """在框内均匀采样 grid×grid 个点，用于估算框与遮罩的重叠比例。"""
    x1, y1, x2, y2 = box
    for i in range(grid):
        for j in range(grid):
            yield (x1 + (x2 - x1) * (i + 0.5) / grid, y1 + (y2 - y1) * (j + 0.5) / grid)


def box_in_masks(
    box: Box,
    width: int,
    height: int,
    masks: dict[str, list[Polygon]],
    mode: str = "center",
    overlap: float = 0.5,
) -> str | None:
    """判断检测框是否落在排除区。

    返回命中的遮罩名字，未命中返回 None。
    mode="center"  只看框中心点（快，适合反射区完全覆盖框的情况）
    mode="overlap" 采样估算重叠比例，超过 overlap 才剔除（适合框一半在区内的情况）
    """
    x1, y1, x2, y2 = box
    cx, cy = (x1 + x2) / 2 / width, (y1 + y2) / 2 / height
    for name, poly in masks.items():
        if mode == "center":
            if point_in_polygon(cx, cy, poly):
                return name
        else:
            pts = [(x / width, y / height) for x, y in _box_points(box)]
            hit = sum(point_in_polygon(px, py, poly) for px, py in pts) / len(pts)
            if hit >= overlap:
                return name
    return None


def filter_detections(
    detections: Iterable[dict],
    width: int,
    height: int,
    masks: dict[str, list[Polygon]],
    mode: str = "center",
    overlap: float = 0.5,
) -> list[dict]:
    """过滤检测结果，detections 每项需含 bbox=[x1,y1,x2,y2]（像素坐标）。

    被剔除的框会带上 dropped_by 字段返回，便于核对是反射还是漏检。
    """
    kept, dropped = [], []
    for det in detections:
        name = box_in_masks(det["bbox"], width, height, masks, mode=mode, overlap=overlap)
        if name:
            det["dropped_by"] = name
            dropped.append(det)
        else:
            kept.append(det)
    return kept


if __name__ == "__main__":  # 自测：用第 750 帧跑一遍前后对比
    import sys

    import cv2
    from ultralytics import YOLO

    cfg = sys.argv[1] if len(sys.argv) > 1 else "configs/pipeline.yaml"
    video = sys.argv[2] if len(sys.argv) > 2 else (
        "data/raw/8栋1层西北出入口10.221.8.25_20261204154516_20261204154834.mp4"
    )
    frame_no = int(sys.argv[3]) if len(sys.argv) > 3 else 750

    masks = load_masks(cfg)
    cap = cv2.VideoCapture(video)
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_no)
    ok, frame = cap.read()
    h, w = frame.shape[:2]
    res = YOLO("yolo11n.pt").predict(frame, classes=[0], conf=0.35, verbose=False)[0]
    dets = [
        {"bbox": b.xyxy[0].tolist(), "conf": float(b.conf[0])}
        for b in res.boxes
    ]
    kept = filter_detections(dets, w, h, masks)
    print(f"frame {frame_no}: raw={len(dets)}  after_mask={len(kept)}")
    for d in dets:
        state = "KEEP" if d in kept else "DROP(" + d.get("dropped_by", "?") + ")"
        print(f"  {state:>12}  conf={d['conf']:.2f}  bbox={[round(v) for v in d['bbox']]}")
