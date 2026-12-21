# -*- coding: utf-8 -*-
"""Draw the LOAO detection chart used by PPT / report (docs/assets/results_chart.png)."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets" / "results_chart.png"

labels = ["规则基线\n(默认)", "规则基线\n(门状态)", "骨架 GRU\n(LOAO)", "骨架 ∪ 规则"]
values = [0, 4, 5, 6]
colors = ["#9BB3BF", "#F1A84B", "#19B4A5", "#102B3D"]

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
fig, ax = plt.subplots(figsize=(7.2, 3.8), dpi=200)
bars = ax.bar(labels, values, color=colors, width=0.58)
for b, v in zip(bars, values):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.12, f"{v}/7", ha="center", va="bottom",
            fontsize=12, fontweight="bold", color="#18374E")
ax.set_ylim(0, 8)
ax.set_ylabel("异常事件检出数（共 7 条）", fontsize=11)
ax.set_title("7 折留一异常实例评估下的检出情况", fontsize=13, pad=10)
ax.spines[["top", "right"]].set_visible(False)
ax.tick_params(axis="x", labelsize=10)
ax.grid(axis="y", alpha=0.25)
fig.text(0.99, 0.01, "误报：规则 0/14，骨架 GRU 0/28（正常测试样本极少，仅供参考）",
         ha="right", fontsize=8, color="#597080")
fig.tight_layout(rect=[0, 0.04, 1, 1])
OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, bbox_inches="tight")
print(OUT)
