# configs —— 负责人：华科特（感知）、罗绍岭（模型）

- `pipeline.yaml`（华科特）：检测/跟踪/遮罩/ROI/事件分割参数。
  输入：原视频；输出：`data/processed/tracks.jsonl`、事件清单。
  验收：D3 标定完左右闸机与护栏线；D5 抽检 20 个事件边界。
- `model.yaml`（罗绍岭）：骨架模型、训练超参、增广、评估协议。
  输入：`data/processed/skeletons/` + 片段；输出：权重、`results/<exp>/metrics.json`。
  验收：T=32、7 折 LOAO；配置改动必须写进 results 的 note。

> 改配置先看 `docs/接口文档.md`：字段与坐标约定 D1 冻结，改了就升版本号。
