# 学习钟 · StudyClock

![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue?style=flat-square)
![Windows](https://img.shields.io/badge/Windows-10%2B-blue?style=flat-square)
![Zero dependencies](https://img.shields.io/badge/dependencies-0-green?style=flat-square)

一个安静、克制、始终置顶在桌面上的学习休息计时器。它实时读取电脑系统时间，自动判断当下该学习还是该休息，用清晰的倒计时、进度条和下一段提示，把注意力交还给手头的事。

不需要账号，不需要联网，不常驻后台服务；所有计划只保存在本机。

> **StudyClock** — A tiny always-on-top study/rest timer for Windows. It reads your system clock, switches between study and break states automatically, and stays out of your way. No account, no network, no third-party packages.

![主界面：学习状态与倒计时](docs/screenshot-main.png)

## 为什么是它

多数番茄钟 App 要登录、要开会员、弹窗催你，或把日程同步到云端。学习钟只做一件事：**在屏幕角落安静地告诉你现在该做什么、还剩多久**。

- 默认 286 × 142，可缩成 286 × 44 迷你条，也能一键全屏专注
- 纯 Python 标准库 + Windows GDI，解压即用，放 D 盘或 U 盘都能跑
- 计划保存在本地 JSON，支持手动填写，也支持用自然语言告诉 WorkBuddy 导入
- 个人作息文件被 `.gitignore` 排除，不会随着仓库上传

## 三种界面

| 主窗口 | 手动添加计划 | 全屏专注 |
| --- | --- | --- |
| ![主窗口](docs/screenshot-main.png) | ![手动面板](docs/screenshot-manual.png) | ![全屏](docs/screenshot-fullscreen.png) |

## 它能做什么

- **置顶小窗**：默认约 286 × 142，可一键收成 286 × 44 的迷你条；按「全屏」或 F11 占满屏幕，Esc 还原。
- **自动识别时段**：依据系统时间切换「学习」「休息」「空档」三种状态，配色与倒计时同步变化。
- **手动录入，不依赖 AI**：点击右上角「＋计划」，选择学习或休息，填日期、开始时间、结束时间和名称即可保存；日期与时间自动补格式，重叠时段会被拦下。
- **自然语言导入**：附带 WorkBuddy Skill `study-clock`，可以直接说「今晚 8 点学 45 分钟数学，休息 10 分钟……」，由它整理成固定格式导入。
- **灵活的重复规则**：支持每天、按星期、指定日期三种键，优先级为 指定日期 > 星期 > 每天，适合固定课表与临时调课并存。
- **零第三方依赖**：不安装任何额外包，不发起网络请求。

## 快速开始

1. 下载 [最新 Release 压缩包](../../releases/latest)，或克隆本仓库到任意本地文件夹（例如 `D:\StudyClock`）。
2. 双击 `启动学习钟.cmd`。程序会优先使用 WorkBuddy 自带的 Python，找不到时回退到系统的 `pythonw.exe`（需 Python 3.8+）。
3. 点击右上角「＋计划」手动添加第一段，或在 WorkBuddy 中说出计划让它导入。
4. 计划文件保存后，已经打开的小窗会在半秒内自动刷新，无需重启。

窗口按钮说明：`＋计划` 手动添加时段 · `全屏 / F11` 占满屏幕 · `− / ＋` 迷你条切换 · `×` 关闭。全屏下按 Esc 退出。

## 计划文件格式

`plan.json` 是一个按日期分组的 UTF-8 JSON 对象。每个时段严格为 `[开始, 结束, 类型, 名称]` 四个字符串，24 小时 `HH:MM`，左闭右开，`24:00` 只能作终点；类型为 `学习` 或 `休息`，同一天内不可重叠，未安排的时间显示为「空档」。

```json
{
  "daily": [
    ["08:00", "08:45", "学习", "英语精读"],
    ["08:45", "09:00", "休息", "喝水走动"]
  ],
  "1": [
    ["19:00", "19:40", "学习", "周一晚自习"]
  ],
  "2027-01-01": [
    ["08:45", "09:20", "学习", "物理作业"],
    ["09:20", "09:35", "休息", "走动喝水"]
  ]
}
```

键的含义：`daily` 每天生效；`"1"` 到 `"7"` 对应周一到周日；`YYYY-MM-DD` 只在某一天生效。高优先级键会整体替代该日低优先级的安排。首次运行不需要预先创建 `plan.json`。

## 目录结构

| 文件 | 说明 |
| --- | --- |
| `启动学习钟.cmd` | 无控制台启动入口 |
| `clock.pyw` | 置顶小窗、全屏与手动计划面板 |
| `plan.py` | 计划校验、导入、时段匹配与备份 |
| `study-clock/SKILL.md` | WorkBuddy 自然语言导入技能 |
| `示例.json` | 可直接导入的计划示例 |
| `docs/` | 界面截图 |

## 隐私说明

`plan.json`、`plan.bak` 与 `incoming.json` 均已加入 `.gitignore`，个人作息和导入记录不会随本仓库公开。本程序不发起任何网络请求。
