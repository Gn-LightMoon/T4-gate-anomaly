# -*- coding: utf-8 -*-
"""骨架时序动作分类：LOAO 7 折训练与评估。

输入：data/processed/skeletons/<event_id>.npz（scripts/build_skeleton_dataset.py 生成）
      data/annotations/events.csv、split.json
输出：results/loao_skeleton_gru/
      - metrics.json（逐实例检出、误报、fp/10min）
      - predictions.csv（每次 fold 的测试事件分数）
      - note.md（实验记录）
"""
from __future__ import annotations

import csv
import json
import random
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "results" / "loao_skeleton_gru"
SEED = 42
T = 32


def load_events():
    with (ROOT / "data/annotations/events.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    split = json.loads((ROOT / "data/annotations/split.json").read_text(encoding="utf-8"))
    return rows, split


def load_seq(eid):
    d = np.load(ROOT / "data/processed/skeletons" / f"{eid}.npz")
    kp = d["keypoints"]          # [T,17,2]
    sc = d["scores"]             # [T,17]
    feat = np.concatenate([kp, sc[..., None]], axis=2).reshape(T, 51)
    return torch.tensor(feat, dtype=torch.float32)


class GRUClassifier(nn.Module):
    def __init__(self, hidden=64):
        super().__init__()
        self.gru = nn.GRU(51, hidden, batch_first=True, num_layers=2, dropout=0.2)
        self.head = nn.Linear(hidden, 2)

    def forward(self, x):
        out, _ = self.gru(x)
        return self.head(out[:, -1])


def augment(x):
    """随机抖动、关节 dropout；镜像可选（镜像会改变左右语义，这里只用噪声）。"""
    x = x.clone()
    x[:, :34] += torch.randn_like(x[:, :34]) * 0.01
    return x


def train_fold(train_items, val_items, seed=SEED):
    torch.manual_seed(seed)
    random.seed(seed)
    model = GRUClassifier()
    opt = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-4)
    crit = nn.CrossEntropyLoss()
    X = torch.stack([x for x, y in train_items])
    Y = torch.tensor([y for x, y in train_items], dtype=torch.long)
    model.train()
    for epoch in range(120):
        opt.zero_grad()
        logits = model(augment(X))
        loss = crit(logits, Y)
        loss.backward()
        opt.step()
    model.eval()
    with torch.no_grad():
        def score(items):
            if not items:
                return []
            xs = torch.stack([x for x, y in items])
            probs = torch.softmax(model(xs), dim=1)[:, 1].detach().numpy()
            return probs
    return model, score


def main():
    EXP.mkdir(parents=True, exist_ok=True)
    rows, split = load_events()
    type_of = {r["event_id"]: ("abnormal" if r["type"] != "normal" and r["type"] != "unclear" else r["type"]) for r in rows}
    cache = {}

    def item(eid):
        if eid not in cache:
            cache[eid] = load_seq(eid)
        return cache[eid], (1 if type_of[eid] == "abnormal" else 0)

    preds = []
    for fold in split["loao"]:
        train_ids = fold["train_events"] + fold["normal_train"]
        val_ids = fold["normal_val"]
        test_ids = [fold["test_event"]] + split["normal_test"]
        train_items = [item(e) for e in train_ids]
        val_items = [item(e) for e in val_ids]
        model, score = train_fold(train_items, val_items, seed=SEED + fold["fold"])
        val_scores = score(val_items)
        # 阈值固定 0.5（先验设定，避免在仅 3 条正常验证样本上过拟合阈值）
        thr = 0.5
        # 用同一阈值评测试集
        test_items = [(item(e)[0], item(e)[1]) for e in test_ids]
        xs = torch.stack([x for x, y in test_items])
        with torch.no_grad():
            probs = torch.softmax(model(xs), dim=1)[:, 1].detach().numpy()
        for eid, p in zip(test_ids, probs):
            preds.append({
                "fold": fold["fold"], "event_id": eid, "truth": type_of[eid],
                "score": round(float(p), 4), "predict": "abnormal" if p >= thr else "normal",
                "threshold": round(thr, 4),
            })

    # 汇总：7 条异常各被评一次；正常测试事件在每折都评一次
    pos = [p for p in preds if p["truth"] == "abnormal"]
    neg = [p for p in preds if p["truth"] == "normal"]
    hits = sum(p["predict"] == "abnormal" for p in pos)
    fp = sum(p["predict"] == "abnormal" for p in neg)
    # 正常测试时长：每折 normal_test 事件窗口总长（25 fps）
    dur = 0
    for eid in split["normal_test"]:
        r = next(x for x in rows if x["event_id"] == eid)
        dur += (int(r["end_frame"]) - int(r["start_frame"])) / 25.0
    total_min = dur * len(split["loao"]) / 60.0
    metrics = {
        "experiment": "loao_skeleton_gru",
        "protocol": "LOAO 7-fold, fixed threshold=0.5",
        "seed": SEED,
        "positive_events": len(pos),
        "detected_positive_events": hits,
        "recall_count": f"{hits}/{len(pos)}",
        "normal_test_evaluations": len(neg),
        "false_alarms": fp,
        "normal_test_duration_seconds_per_fold": round(dur, 2),
        "fp_per_10min": round(fp / max(total_min, 1e-9) * 10, 4) if len(neg) else None,
        "per_event": sorted(
            ({"event_id": p["event_id"], "truth": p["truth"], "fold": p["fold"], "score": p["score"],
              "predict": p["predict"]} for p in pos), key=lambda x: x["event_id"]),
        "note": "样本极少，正常事件来自姿态候选自动复核；结果仅供课程设计内部对比，不代表部署效果。",
    }
    (EXP / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    with (EXP / "predictions.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["fold", "event_id", "truth", "score", "threshold", "predict"])
        w.writeheader(); w.writerows(preds)
    (EXP / "note.md").write_text(
        f"# 实验记录：loao_skeleton_gru\n\n- 模型：2 层 GRU（hidden 64）+ 线性分类头\n"
        f"- 输入：32 帧 × 17 关键点 × (x, y, score) = 51 维\n"
        f"- 训练：6 条异常 + normal_train（{len(split['loao'][0]['normal_train'])} 条）；"
        f"阈值固定 0.5（normal_val 仅作观察）\n"
        f"- 结果：异常检出 {hits}/{len(pos)}，误报 {fp}/{len(neg)}"
        f"（fp/10min≈{metrics['fp_per_10min']}）\n\n"
        f"样本只有 7 条异常，结果波动大，不要外推。\n",
        encoding="utf-8",
    )
    print(json.dumps({k: metrics[k] for k in ("recall_count", "false_alarms", "normal_test_evaluations", "fp_per_10min")}, ensure_ascii=False))
    for p in pos:
        print(p["event_id"], p["fold"], p["score"], p["predict"])


if __name__ == "__main__":
    main()
