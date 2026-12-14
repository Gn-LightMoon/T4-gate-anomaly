# src/pose —— 负责人：华科特

工作内容：YOLO11n-pose 取 17 关键点，做成可训练的骨架序列。

- 输入：事件窗口内的原视频帧
- 输出：`data/processed/skeletons/<event_id>.npz`，键 `keypoints[T,17,2]`、`scores[T,17]`、`frames[T]`
- 归一化：以髋中心平移、按身高校正缩放；置信度 < 0.3 的点置 0 并记 score=0
- 验收（D4/M2）：每条异常实例的关键点缺失不超过 3 帧；骨架完整率 ≥ 90%
