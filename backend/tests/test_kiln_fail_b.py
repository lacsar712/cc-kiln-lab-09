"""窑火失败测乙：齐套灯把不合格装载影误标合格绿 —— 本支再亮红。

断言：只要窑位贯验不合格（即便有人把装载影漏进在窑），齐套灯不得为绿；
阻断明细须带匣号，且对拍结论与再装闸同口径。
"""
from __future__ import annotations

from datetime import datetime

from app.db import 连接
from app.services import 入窑 as 入窑服
from app.services import 贯验 as 贯验服
from app.services import 统计 as 统计服
from app.services import 窑位 as 窑位服
from kiln_helpers import 布不合格窑位


def test_齐套灯不把不合格影标绿():
    窑位 = "窑位-闸乙"
    布不合格窑位(
        窑位=窑位,
        坯批编号="BP-KB-1",
        入窑编号="IN-KB-1",
        贯验编号="CK-KB-1",
        匣号="BX-KB-1",
    )

    # 模拟闸尚未兜住时漏进来的「不合格装载影」：直接落一行在窑收据。
    now = datetime.now().isoformat(timespec="seconds")
    conn = 连接()
    try:
        conn.execute(
            "INSERT INTO 入窑批(编号,坯批编号,工艺编号,窑位,装载于,状态,实测峰值,备注) "
            "VALUES (?,?,?,?,?,?,?,?)",
            ("IN-KB-SHADOW", "BP-KB-1", "CRV-K9", 窑位, now, "在窑", 1240, "漏影"),
        )
        conn.commit()
    finally:
        conn.close()

    水 = 统计服.水位()
    assert 水["齐套灯"] != "绿", 水
    assert 水["齐套灯"] == "红", 水
    assert 水.get("不合格装载", 0) >= 1, 水
    assert 水.get("不合格窑位", 0) >= 1, 水

    摘要 = 窑位服.摘要()
    阻断 = [r for r in 摘要["阻断"] if r["窑位"] == 窑位]
    assert 阻断, 摘要
    assert 阻断[0]["匣号"] == "BX-KB-1", 阻断
    assert "不合格" in 阻断[0]["阻断中文"], 阻断
    assert "阻断" in 阻断[0]["阻断中文"], 阻断

    拍 = 贯验服.对拍("IN-KB-1")
    assert "不合格" in 拍["账实"], 拍
    assert 入窑服.详情("IN-KB-1") is not None
