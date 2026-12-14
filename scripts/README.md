# scripts —— 负责人：覃昀哲（全组可用）

工作内容：把「检测 → 事件 → 骨架 → 训练 → 评估 → demo」串起来的一键脚本。

- `run_pipeline.ps1`：处理全片，产出 tracks/skeletons/events（华科特提供参数）
- `run_eval.ps1`：跑 7 折 LOAO 并出结果表（韩朴提供协议）
- 规则：脚本只调用 `src/` 里的模块，不复制粘贴逻辑；参数一律从 `configs/` 读
- 验收（D12）：复现包里的脚本在别人机器上能跑通
