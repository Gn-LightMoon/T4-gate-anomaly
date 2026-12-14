# 标注文件（events.csv / split.json）

字段与填写规则以方案文档「表 3 事件表字段说明」为准，D1 接口冻结后不要改字段名。

## 当前进度（2026-12-14）

- `events.csv`：7 条异常实例已写入（时间点、门侧、类型、门开、进入），**start_frame / end_frame 待 D1 核帧会填**；
- `split.json`：7 折 LOAO 骨架已生成，`normal_train / normal_val / normal_test` 等 D2 正常事件标完后填；
- 正常事件（≥ 40 条）待 D2 集中标注；
- 已知规律：俯身探入 3 条门都开着，跨越护栏 4 条门都没开 → 「门未开却有人通过」可作为跨越型的强规则。

## events.csv

| 字段 | 取值 | 谁来填 |
|---|---|---|
| event_id | E001 递增 | 简俊腾 |
| video | 视频文件名 | 简俊腾 |
| start_frame / end_frame | 25 fps 帧号 | 标注人 |
| door_side | left / right / both | 标注人 |
| type | normal / climb / step_over / reach_in / unclear | 标注人 |
| n_person | 1 / 2 / 3+ | 标注人 |
| door_open | yes / no / unknown（默认 unknown，可选证据） | 华科特抽检 |
| pass | yes / no（由轨迹穿线自动生成，人工核对） | 华科特生成 |
| wait_time | 闸机前停留秒数 | 标注人 |
| annotator | 标注人姓名 | 标注人 |
| notes | 动作细节、遮挡情况 | 标注人 |

> 复核不再单独设列：复核意见写进 `notes` 或以「复核通过」的口头结论为准，避免多一列维护成本。

## split.json

- 7 条异常实例全部进 LOAO 轮换池：每次留 1 条做测试，其余 6 条 + 全部正常做训练，共 7 折。
- 正常事件按时间块划分：前段训练、中段验证、后段测试，测试集只评一次。
- 同一条异常实例的所有滑窗片段必须落在同一折。

```json
{
  "loao": [
    {"fold": 1, "test_event": "E001", "train_events": ["E002", "..."], "normal_train": ["..."], "normal_val": ["..."]}
  ],
  "normal_test": ["..."]
}
```

## D2 标注工作流（避免 5 个人抢一个文件）

1. 各人复制 `events_template.csv` 成 `tmp/events_<姓名>.csv`（`tmp/` 已被 `.gitignore` 忽略，不会冲突）；
2. 只填自己负责的 40 秒片段：`event_id` 自己编号（姓名首字母 + 序号，如 `J01`），其余字段照表填；
3. 收工前简俊腾把所有人的文件合并进 `events.csv`，统一改 `event_id` 为 `E001...`，补 `annotator`；
4. 合并后删除 `tmp/`，只留 `events.csv` 一个真源。
