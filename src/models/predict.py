"""可解释的门禁异常规则基线。

此版本实现冻结的 ``predict(event) -> dict`` 接口。骨架分数和越栏证据由
上游模块给入；没有检测到可靠证据时返回低分，避免把缺失当成异常。
"""

from __future__ import annotations

from typing import Any


def predict(event: dict[str, Any]) -> dict[str, Any]:
    """对一个已分割事件评分，返回 score、label、action 和触发证据。

    可选输入：door_open (bool/yes/no)、passed (bool)、ankle_over_rail
    (bool)、skeleton_score (0..1)、wait_time (秒)。
    """
    score = 0.0
    evidence: list[str] = []

    door_open = event.get("door_open")
    if isinstance(door_open, str):
        door_open = {"yes": True, "no": False}.get(door_open.lower())
    passed = event.get("passed", event.get("pass"))
    if isinstance(passed, str):
        passed = {"yes": True, "no": False}.get(passed.lower())

    # 门状态只有在上游验证达到配置门槛后才能作为强证据。
    door_reliable = bool(event.get("door_state_reliable", False))
    if door_reliable and door_open is False and passed is True:
        score = max(score, 1.0)
        evidence.append("门关闭且轨迹穿越通道线")

    if event.get("ankle_over_rail") is True and float(event.get("wait_time", 9.0)) < 0.5:
        score = max(score, 0.9)
        evidence.append("踝点越过护栏且几乎未停留")

    skeleton_score = event.get("skeleton_score")
    if skeleton_score is not None:
        skeleton_score = max(0.0, min(1.0, float(skeleton_score)))
        if passed is True and door_open is True and skeleton_score >= 0.6:
            score = max(score, 0.8 * skeleton_score)
            evidence.append(f"探入动作骨架分数 {skeleton_score:.2f}")

    threshold = float(event.get("threshold", 0.5))
    abnormal = score >= threshold
    return {
        "score": round(score, 4),
        "label": "abnormal" if abnormal else "normal",
        "action": "告警并保存事件片段" if abnormal else "记录为正常候选",
        "evidence": evidence,
    }
