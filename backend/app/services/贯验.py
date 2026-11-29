"""出窑硬度/色差贯验与窑账对拍。"""
from __future__ import annotations

from datetime import datetime

from app.db import 连接, 初始化库
from app.services import 入窑 as 入窑服
from app.services import 工艺 as 工艺服
from app.services import 旁路 as 旁路服
from app.services import 窑规 as 窑规服
from app.services import 说明 as 说明服


def 列表() -> list[dict]:
    初始化库()
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT c.*, i.窑位 AS 窑位 FROM 出窑检 c "
            "LEFT JOIN 入窑批 i ON i.编号=c.入窑编号 ORDER BY c.检于 DESC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def 详情(编号: str) -> dict | None:
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 出窑检 WHERE 编号=?", (编号,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def 提交(payload: dict) -> dict:
    编号 = str(payload.get("编号") or "").strip()
    入窑编号 = str(payload.get("入窑编号") or "").strip()
    硬度 = float(payload.get("硬度") or 0)
    色差 = float(payload.get("色差") or 0)
    备注 = str(payload.get("备注") or "")
    if not 编号 or not 入窑编号:
        raise ValueError("编号与入窑编号必填")
    批 = 入窑服.详情(入窑编号)
    if not 批:
        raise ValueError("入窑批不存在")
    if 批["状态"] not in {"在窑", "待检"}:
        raise ValueError(f"入窑批状态不可贯验：{批['状态']}")
    旁路服.断言可贯验(入窑编号)
    工 = 工艺服.详情(批["工艺编号"])
    if not 工:
        raise ValueError("工艺缺失")
    硬度门槛 = max(float(工["最低硬度"]), 窑规服.浮值("最低硬度", 6.5))
    色差上限 = 窑规服.浮值("最高色差", 2.5)
    # 不留「应入旁路而非强绿」的半截写法：严重超标直接判不合格，
    # 轻超/阈值擦边可容差落不合格，由再装闸按窑位阻断。
    容差 = 窑规服.浮值("不合格容差", 3.0)
    if 硬度门槛 - 容差 > 硬度 or 色差 > 色差上限 + 容差:
        raise ValueError(
            f"硬度{硬度:g}／色差{色差:g}严重越界，应先入旁路匣再贯验"
        )
    合格 = 硬度 >= 硬度门槛 and 色差 <= 色差上限
    结论 = "合格" if 合格 else "不合格"
    说明 = "" if 合格 else 说明服.不合格说明(硬度, 硬度门槛, 色差, 色差上限)
    现 = datetime.now().isoformat(timespec="seconds")
    conn = 连接()
    try:
        if conn.execute("SELECT 1 FROM 出窑检 WHERE 编号=?", (编号,)).fetchone():
            raise ValueError("贯验编号已存在")
        if conn.execute(
            "SELECT 1 FROM 出窑检 WHERE 入窑编号=?", (入窑编号,)
        ).fetchone():
            raise ValueError("该入窑批已贯验，禁重复")
        conn.execute(
            "INSERT INTO 出窑检(编号,入窑编号,硬度,色差,结论,检于,备注) VALUES (?,?,?,?,?,?,?)",
            (编号, 入窑编号, 硬度, 色差, 结论, 现, (备注 + "／" + 说明).strip("／")),
        )
        if 合格:
            conn.execute("UPDATE 入窑批 SET 状态=? WHERE 编号=?", ("已出", 入窑编号))
            conn.execute(
                "UPDATE 坯批 SET 状态=? WHERE 编号=?", ("已出", 批["坯批编号"])
            )
        else:
            # 不合格：入窑批落「不合格」，其窑位自此进入阻断读集合（甲口快照）。
            # 泥坯换批抢同一火位，仍会被装载闸按窑位当场拒。
            conn.execute("UPDATE 入窑批 SET 状态=? WHERE 编号=?", ("不合格", 入窑编号))
        conn.execute(
            "INSERT INTO 操作痕(动作,对象,详情,发生于) VALUES (?,?,?,?)",
            ("出窑贯验", 编号, f"{结论}／硬度{硬度}/色差{色差}", 现),
        )
        conn.commit()
        return 详情(编号) or {}
    finally:
        conn.close()


# 阻断读集合与下游改读的单一出处：不合格窑位集合。
# 工程形态择「甲」：窑火快照表（出窑检结论）为准，闸只读此集合；
# 匣号另从匣册单查「同票」展示，禁与正式簿合并成一条对账查询。
阻断读集合 = "不合格窑位集合"
不合格态 = ("不合格",)
合格态 = ("已出",)


def 不合格明细(conn=None) -> list[dict]:
    """最新贯验结论为不合格的窑位集合（甲口快照读，仅出窑检）。

    conn 可复用到装载闸的写事务里，避免另开写连接造成锁等待。
    """
    if conn is None:
        初始化库()
        conn = 连接()
        close = True
    else:
        close = False
    try:
        rows = conn.execute(
            "SELECT i.编号 AS 入窑编号, i.窑位, i.坯批编号, c.编号 AS 贯验编号, "
            "c.硬度, c.色差, c.检于 "
            "FROM 出窑检 c JOIN 入窑批 i ON i.编号=c.入窑编号 "
            "WHERE c.结论='不合格' AND NOT EXISTS ("
            "  SELECT 1 FROM 出窑检 c2 JOIN 入窑批 i2 ON i2.编号=c2.入窑编号 "
            "  WHERE i2.窑位=i.窑位 AND (c2.检于 > c.检于 "
            "       OR (c2.检于 = c.检于 AND c2.rowid > c.rowid))"
            ") ORDER BY c.检于 DESC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        if close:
            conn.close()


def 不合格窑位集合() -> set[str]:
    return {r["窑位"] for r in 不合格明细()}


def 阻断明细() -> list[dict]:
    """阻断卡同票：快照行 + 匣册逐条单查，非合并对账。

    卡片须同时写出窑位占用与匣号，故在展示层拼同票；
    交汇处不落一条 JOIN 把匣册与正式簿抹平。
    """
    out = []
    for 行 in 不合格明细():
        匣号 = 旁路服.匣号(行["入窑编号"])
        卡 = dict(行)
        卡["匣号"] = 匣号
        卡["阻断中文"] = 说明服.阻断再装(
            行["窑位"], 行["贯验编号"], 匣号, 行["硬度"], 行["色差"]
        )
        out.append(卡)
    return out


def 合格窑位集合() -> set[str]:
    """窑火快照表口径：已出窑且全部贯验合格的窑位（甲口正向读集合）。"""
    初始化库()
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT DISTINCT i.窑位 FROM 入窑批 i "
            "WHERE i.状态 IN ('已出') AND NOT EXISTS ("
            "  SELECT 1 FROM 出窑检 c WHERE c.入窑编号=i.编号 AND c.结论='不合格'"
            ")"
        ).fetchall()
        return {r["窑位"] for r in rows}
    finally:
        conn.close()


def 对拍(入窑编号: str) -> dict:
    """入窑批与出窑检/旁路匣三面联查，结论口径与再装闸一致。"""
    批 = 入窑服.详情(入窑编号)
    if not 批:
        raise ValueError("入窑批不存在")
    conn = 连接()
    try:
        检 = conn.execute(
            "SELECT * FROM 出窑检 WHERE 入窑编号=?", (入窑编号,)
        ).fetchone()
        匣 = conn.execute(
            "SELECT * FROM 旁路匣 WHERE 入窑编号=?", (入窑编号,)
        ).fetchone()
        return {
            "入窑": 批,
            "出窑检": dict(检) if 检 else None,
            "旁路匣": dict(匣) if 匣 else None,
            "账实": (
                "不合格阻断再装"
                if 检 and 检["结论"] == "不合格"
                else ("旁路" if 匣 else ("已出合格" if 检 else "在窑未结"))
            ),
        }
    finally:
        conn.close()
