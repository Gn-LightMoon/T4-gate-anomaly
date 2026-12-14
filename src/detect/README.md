# src/detect —— 负责人：华科特

工作内容：YOLO11n 人体检测 + ByteTrack 跟踪，逐帧输出 `track_id + bbox + conf`。

- 输入：`data/raw/*.mp4`（25 fps，1920×1080）
- 输出：`data/processed/tracks.jsonl`，格式见 `docs/接口文档.md`
- 必须做：检测框先过 `src/common/masks.py` 的反射遮罩，再进跟踪（否则一条轨迹变两条）
- 验收（D2）：全片 tracks 完整，抽检 30 条轨迹，ID 跳变率写进跟踪质量表
