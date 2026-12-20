# T4 基于视频的人体时序动作分析

课程设计（第 8 组）代码仓库。目标：从 8 栋一层西北出入口的 198 秒监控里，自动切出每一次过门禁事件，
并判断这次进入是否正常——正常是刷脸/刷卡后门开、正面通过；异常是外侧遮挡 + 内侧触发/翻越护栏进入。

完整分工与排期见上一级目录的 `T4小组课程设计分工与两周进度方案.docx`，本仓库只放代码、配置与标注。

## 目录结构

```
t4-gate-anomaly/
├─ configs/                  # 配置（ROI、窗口、模型超参、随机种子）
├─ data/                     # 数据（大文件不进 Git）
│  ├─ raw/                   #   原始视频，放这里
│  ├─ annotations/           #   events.csv、split.json
│  ├─ processed/             #   tracks.jsonl、骨架序列、片段包
│  └─ evidence/              #   异常证据帧（截图，可进 Git）
├─ src/
│  ├─ common/                # 公共工具：路径、日志、帧号换算、评估接口定义
│  ├─ detect/                # 人体检测与跟踪（华科特）
│  ├─ events/                # 闸机/护栏 ROI、通行事件分割（华科特）
│  ├─ pose/                  # 骨架提取与归一化（华科特）
│  ├─ models/                # 骨架动作模型、外观对照、训练（罗绍岭）
│  ├─ eval/                  # 指标、LOAO 7 折、误报率（韩朴）
│  └─ demo/                  # 端到端演示与录制（覃昀哲）
├─ docs/                     # 接口文档、字段说明（D1 交）
├─ results/                  # 每次实验一个文件夹：config + metrics + 一句话说明
└─ scripts/                  # 一键跑全流程的脚本，放这里
```

## 数据入口

- 原始视频**不进 Git**，放在 `data/raw/`。当前文件位置：`../数据/8栋1层西北出入口10.221.8.25_20261204154516_20261204154834.mp4`
  （老师给的唯一素材；`data/raw/README` 里有说明）。
- 7 条异常实例的时间点、帧号、门侧、动作类型见 `data/README.md` 与上级目录的附录 A。
- 标注字段按文档表 3，`data/annotations/README.md` 里有字段表和填写规则。

## 关键约定（来自方案文档，别各写各的）

- 帧号 = 秒 × 25（30 s → 750，76 s → 1900）。
- 异常共 6 个时间点、**7 条实例**（01:16 左右各一条），评估用 **7 折 LOAO**。
- 主指标：7/7 检出、误报次数/10 分钟；**不报准确率与 F1**。
- 三个硬接口 D1 冻结：`events.csv` 字段、`tracks.jsonl` 与骨架序列格式、`predict(event) -> score`。
- 每人的模块只吃约定输入、只吐约定输出，改动要先在群里通告并升版本号。

## 已知问题

- **玻璃反射**：画面左侧（x≈0–0.40）是一面玻璃墙，会把闸机前的人整条反射进画面，YOLO 会把倒影当成真人。
  检测结果必须先过 `src/common/masks.py` 的遮罩再进入跟踪，否则一个人变成两条轨迹、还会误判“通道内两人”。
  实测第 750 帧：原始 4 个框，过滤反射后剩 2 个真人框。
- 夜间红外、近景人头遮挡、柱子遮挡：会丢关键点，见 `results/` 里的错例记录。

## 环境

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
pip install -r requirements.txt
```

CPU 环境即可：骨架模型（ST-GCN / GRU）训练很快，片段模型用 112 或 160 像素、T=32、batch 8。

## 当前可运行基线

- `src/common/masks.py`：跟踪前过滤玻璃反光区域。
- `src/models/predict.py`：实现冻结的 `predict(event) -> dict` 接口，输出异常分数、类别、动作建议与触发证据。门状态默认不可信，需显式通过 `--door-state-reliable` 才能用于强规则。
- `src/eval/metrics.py`：生成 LOAO 折并汇总事件级检出数与误报/10 分钟。
- `src/demo/run_video.py` 与 `scripts/run_video_demo.py`：对完整监控视频运行预训练 YOLO11n-pose，按采样帧输出行人框、17 点姿态、JSONL 和 MP4；标注文字只用于与 `events.csv` 对照。
- `scripts/propose_normal_candidates.py`：从姿态推理结果生成可能的过门候选供人工复核；候选不会自动进入训练标注。
- `scripts/score_events.py`：对现有事件表回放规则基线：`python scripts/score_events.py`。
- `scripts/build_report.py` 与 `scripts/build_slides.mjs`：生成课程汇报 DOCX 和 9 页答辩 PPTX。

视频 demo 使用官方预训练姿态权重，不代表在本项目数据上训练出的异常动作分类器。首次运行需联网下载 `yolo11n-pose.pt`；运行 `python scripts/run_video_demo.py`，结果写入 `results/video_demo/`，该目录被 `.gitignore` 排除。事件标注文字来自 CSV，不能当作模型动作预测。当前正常事件标注仍为空，规则回放也不等于深度模型实验；不能据此声称取得 7/7 检出或给出误报率。相关结果须在补齐正常事件、骨架序列和逐折预测后写入 `results/`。
