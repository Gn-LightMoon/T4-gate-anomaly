# 实验记录：loao_skeleton_gru

- 模型：2 层 GRU（hidden 64）+ 线性分类头
- 输入：32 帧 × 17 关键点 × (x, y, score) = 51 维
- 训练：6 条异常 + normal_train（7 条）；阈值固定 0.5（normal_val 仅作观察）
- 结果：异常检出 5/7，误报 0/28（fp/10min≈0.0）

样本只有 7 条异常，结果波动大，不要外推。
