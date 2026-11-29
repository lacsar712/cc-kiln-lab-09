# 窑火台 · cc-kiln-lab

**领域**：其他垂类行业 · **其他**  
**题号前缀**：`kiln-*`  
**端口**：9000  
**登录**：admin / 123456

## 主链（与衡尺盘 / 桥索台正交）

坯批名册 → 温曲线工艺锁定 → 入窑装载 → 裂窑旁路匣 → 出窑硬度贯验 → 窑规

离线样本与夹具驱动，**不接真窑 PLC / 真传感器总线**。禁止做成量化回测或跨链锁定换皮。

## 不合格阻断再装（kiln-09）

贯验不合格的窑位当场拒绝再装，泥坯不得再进同一火位。装载闸读最新贯验结论
（甲口：窑火快照表 `出窑检` 的「不合格窑位集合」），匣号从匣簿单查同票，
不与正式簿合并对账；齐套灯遇不合格装载影转红；匣册（不合格／待处置）与
正式合格簿分流。失败测：`test_kiln_fail_a/b/c/d.py`，夹具 `入窑样例_不合格再装.json`。

## 技术栈

- 后端：Flask + Waitress + SQLite
- 前端：多 HTML 真翻页 + 顶栏胶囊（炭灰底朱砂强调）
- 测试：pytest

## 自检

```powershell
python scripts/_baseline_thickness.py cc-kiln-lab
python scripts/_smoke_lab_access.py --dir claude-workspace/cc-kiln-lab
```
