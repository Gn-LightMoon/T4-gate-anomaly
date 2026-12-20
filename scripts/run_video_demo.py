"""Run the real-video pose demo and save an annotated MP4 plus JSON outputs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

def main() -> int:
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    from src.demo.run_video import run_video

    course = root.parent
    default_video = course / "数据" / "8栋1层西北出入口10.221.8.25_20261204154516_20261204154834.mp4"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", type=Path, default=default_video)
    parser.add_argument("--weights", type=Path, default=root / "data/processed/weights/yolo11n-pose.pt")
    parser.add_argument("--output", type=Path, default=root / "results/video_demo")
    parser.add_argument("--frame-step", type=int, default=5)
    parser.add_argument("--imgsz", type=int, default=640)
    args = parser.parse_args()
    summary = run_video(args.video, args.output, args.weights, root / "configs/pipeline.yaml",
                        root / "data/annotations/events.csv", args.frame_step, args.imgsz)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
