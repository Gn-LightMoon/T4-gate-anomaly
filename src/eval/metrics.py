"""课程设计约定的事件级评估指标。"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any


def summarize(predictions: Iterable[dict[str, Any]], duration_seconds: float) -> dict[str, Any]:
    """汇总逐实例检出和正常事件误报；需提供真实标签与预测标签。

    不输出 accuracy/F1：当前数据极不平衡，且正常事件标注尚未齐备。
    """
    rows = list(predictions)
    positives = [r for r in rows if r.get("truth") == "abnormal"]
    negatives = [r for r in rows if r.get("truth") == "normal"]
    hits = sum(r.get("prediction") == "abnormal" for r in positives)
    false_alarms = sum(r.get("prediction") == "abnormal" for r in negatives)
    minutes = max(float(duration_seconds) / 60.0, 1e-9)
    return {
        "positive_events": len(positives),
        "detected_positive_events": hits,
        "recall_count": f"{hits}/{len(positives)}" if positives else "不可计算",
        "normal_events": len(negatives),
        "false_alarms": false_alarms,
        "fp_per_10min": round(false_alarms / minutes * 10, 4) if negatives else None,
        "duration_seconds": float(duration_seconds),
        "note": "误报率仅在正常事件完成标注后有意义；不报告 accuracy/F1。",
    }


def loao_folds(event_ids: Iterable[str]) -> list[dict[str, Any]]:
    """按异常实例留一，确保同一实例不会同时进入训练和测试。"""
    ids = list(event_ids)
    if len(ids) != len(set(ids)):
        raise ValueError("event_id 必须唯一")
    return [
        {"fold": i + 1, "test_event": event_id, "train_events": [x for x in ids if x != event_id]}
        for i, event_id in enumerate(ids)
    ]
