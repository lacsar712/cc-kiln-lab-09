"""窑火失败测甲：不合格窑位仍新装载成功 —— 本支先亮红。

断言：同窑位再装必须被拒，且拒因中文含「不合格 / 阻断 / 泥坯不得再进同一火位」，
并且不许留下新的入窑收据。
"""
from __future__ import annotations

import pytest

from app.services import 入窑 as 入窑服
from kiln_helpers import 备坯批, 布不合格窑位


def test_不合格窑位再装被拒不留收据():
    窑位 = "窑位-闸甲"
    布不合格窑位(
        窑位=窑位,
        坯批编号="BP-KA-1",
        入窑编号="IN-KA-1",
        贯验编号="CK-KA-1",
        匣号="BX-KA-1",
    )
    备坯批("BP-KA-2")

    with pytest.raises(ValueError) as ei:
        入窑服.装载(
            {
                "编号": "IN-KA-2",
                "坯批编号": "BP-KA-2",
                "工艺编号": "CRV-K9",
                "窑位": 窑位,
                "实测峰值": 1240,
            }
        )
    中文 = str(ei.value)
    assert "不合格" in 中文, 中文
    assert "阻断" in 中文, 中文
    assert "泥坯不得再进同一火位" in 中文, 中文
    assert "BX-KA-1" in 中文, 中文
    assert 入窑服.详情("IN-KA-2") is None
