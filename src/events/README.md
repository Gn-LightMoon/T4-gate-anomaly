# src/events —— 负责人：华科特

工作内容：标定左右闸机通道与护栏线，把轨迹切成人可读的「通行事件」。

- 输入：`data/processed/tracks.jsonl`
- 输出：事件清单（起止帧、door_side、是否越过护栏线、是否通过），落到 `data/annotations/events.csv`
- 规则：踝/膝关键点越过护栏高度且未停留 → 候选翻越；穿过通道线 → `pass=yes`
- 验收（D3）：7 条异常实例全部能在候选里出现；D5 抽检 20 个事件边界，误切率 < 20%
