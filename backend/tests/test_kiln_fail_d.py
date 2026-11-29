"""废品窗放大：匣底废品窗放大时，再装闸仍留阻断中文，匣号同票。

不合格后先入匣（废品窗放大），再拿泥坯抢同一火位，必须被拒。
"""
from __future__ import annotations

import pytest

from app.services import 入窑 as 入窑服
from app.services import 旁路 as 旁路服
from kiln_helpers import 备坯批, 布不合格窑位


def test_匣底废品窗放大仍阻断同火位():
    窑位 = "窑位-废品窗"
    布不合格窑位(
        窑位=窑位,
        坯批编号="BP-KD-1",
        入窑编号="IN-KD-1",
        贯验编号="CK-KD-1",
        匣号="BX-KD-1",
    )
    备坯批("BP-KD-2")

    with pytest.raises(ValueError) as ei:
        入窑服.装载(
            {
                "编号": "IN-KD-2",
                "坯批编号": "BP-KD-2",
                "工艺编号": "CRV-K9",
                "窑位": 窑位,
                "实测峰值": 1240,
            }
        )
    中文 = str(ei.value)
    assert "阻断" in 中文 and "泥坯不得再进同一火位" in 中文, 中文
    assert "BX-KD-1" in 中文, 中文
    assert 入窑服.详情("IN-KD-2") is None
    assert 旁路服.匣号("IN-KD-1") == "BX-KD-1"
