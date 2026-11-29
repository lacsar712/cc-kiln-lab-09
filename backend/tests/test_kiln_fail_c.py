"""争用失败测：不合格后双装各留新收据 —— 本支亦亮红。

两路并发抢同一不合格窑位；修复后两路都必须被闸拒，且该窑位不得新增收据。
"""
from __future__ import annotations

import threading

from app.services import 入窑 as 入窑服
from kiln_helpers import 备坯批, 布不合格窑位


def test_不合格后两路抢装均被拒():
    窑位 = "窑位-闸丙"
    布不合格窑位(
        窑位=窑位,
        坯批编号="BP-KC-0",
        入窑编号="IN-KC-0",
        贯验编号="CK-KC-0",
        匣号="BX-KC-0",
    )
    for i in (1, 2):
        备坯批(f"BP-KC-{i}")

    before = [r for r in 入窑服.列表() if r["窑位"] == 窑位]
    barrier = threading.Barrier(2)
    结果: list[str] = []
    锁 = threading.Lock()

    def 抢装(n: int) -> None:
        barrier.wait(timeout=10)
        try:
            入窑服.装载(
                {
                    "编号": f"IN-KC-{n}",
                    "坯批编号": f"BP-KC-{n}",
                    "工艺编号": "CRV-K9",
                    "窑位": 窑位,
                    "实测峰值": 1240,
                }
            )
            with 锁:
                结果.append("装上")
        except ValueError as exc:
            with 锁:
                结果.append(f"拒:{exc}")

    ts = [threading.Thread(target=抢装, args=(n,)) for n in (1, 2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(timeout=30)

    assert 结果.count("装上") == 0, 结果
    assert len(结果) == 2, 结果
    for r in 结果:
        assert r.startswith("拒:"), 结果
        assert "不合格" in r and "阻断" in r, 结果
    after = [r for r in 入窑服.列表() if r["窑位"] == 窑位]
    assert len(after) == len(before), (before, after)
