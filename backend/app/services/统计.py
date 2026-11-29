"""总览水位与窑位占用。"""
from __future__ import annotations

from app.db import 连接, 初始化库
from app.services import 贯验 as 贯验服


def 水位() -> dict:
    初始化库()
    conn = 连接()
    try:
        def _c(sql: str, args: tuple = ()) -> int:
            return int(conn.execute(sql, args).fetchone()[0])

        在窑 = _c("SELECT COUNT(*) FROM 入窑批 WHERE 状态 IN ('在窑','待检')")
        旁路 = _c("SELECT COUNT(*) FROM 旁路匣 WHERE 状态='待处置'")
        已出 = _c("SELECT COUNT(*) FROM 出窑检")
        待装 = _c("SELECT COUNT(*) FROM 坯批 WHERE 状态='待装'")
        启用工艺 = _c("SELECT COUNT(*) FROM 工艺曲线 WHERE 状态='启用'")
        # 不合格装载影：不合格窑位上又出现的在窑/待检收据（闸漏影），
        # 按窑位（火位）对齐，而非按单一入窑编号。
        不合格装载影 = _c(
            "SELECT COUNT(*) FROM 入窑批 i WHERE i.状态 IN ('在窑','待检') "
            "AND EXISTS (SELECT 1 FROM 出窑检 c JOIN 入窑批 j ON j.编号=c.入窑编号 "
            "            WHERE c.结论='不合格' AND j.窑位=i.窑位)"
        )
        不合格窑位 = len(贯验服.不合格窑位集合())
        窑位行 = conn.execute(
            "SELECT 窑位, COUNT(*) AS 数 FROM 入窑批 "
            "WHERE 状态 IN ('在窑','待检') GROUP BY 窑位"
        ).fetchall()
        if 不合格装载影 or 不合格窑位:
            齐套灯 = "红"
        elif 旁路:
            齐套灯 = "琥珀"
        else:
            齐套灯 = "绿"
        return {
            "待装坯批": 待装,
            "在窑批": 在窑,
            "旁路待处置": 旁路,
            "已出窑检": 已出,
            "启用工艺": 启用工艺,
            "窑位占用": [dict(r) for r in 窑位行],
            "不合格装载": 不合格装载影,
            "不合格窑位": 不合格窑位,
            "阻断明细": 贯验服.阻断明细(),
            "齐套灯": 齐套灯,
        }
    finally:
        conn.close()


def 近痕(限: int = 20) -> list[dict]:
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT * FROM 操作痕 ORDER BY 编号 DESC LIMIT ?", (限,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
