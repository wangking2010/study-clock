# 学习钟 · StudyClock

[![Release](https://img.shields.io/github/v/release/wangking2010/study-clock?style=flat-square&label=release)](https://github.com/wangking2010/study-clock/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-66E9B2?style=flat-square)](LICENSE)
![Platform: Windows 10+](https://img.shields.io/badge/platform-Windows%2010%2B-66E9B2?style=flat-square)
![Dependencies: 0](https://img.shields.io/badge/dependencies-0-66E9B2?style=flat-square)

**一个能被 AI 一句话排课的 Windows 置顶学习钟。** 它实时读取系统时间，自动判断此刻该学习、休息还是空档，用倒计时、进度条和下一段提示把安排钉在桌面角落；也可以完全不用 AI，点「＋计划」手动填写起止时间。零第三方依赖，离线运行，所有计划只保存在本机。

[**下载 exe（免 Python）**](https://github.com/wangking2010/study-clock/releases/latest/download/StudyClock.exe) ｜ [最新 Release](https://github.com/wangking2010/study-clock/releases/latest) ｜ [下载源码 ZIP](https://github.com/wangking2010/study-clock/archive/refs/heads/main.zip)

![StudyClock 演示：学习倒计时归零后自动切换空档，点击＋计划手动添加数学学习，随后进入全屏专注](docs/demo.gif)

*演示：学习倒计时归零 → 自动切换空档 → 点「＋计划」手动录入数学 → 保存后立即生效 → 进入全屏专注*

## 下载与启动

| 方式 | 适合 | 使用 |
| --- | --- | --- |
| **免安装 exe（推荐）** | 电脑没装 Python，或想双击即用 | 到 [Releases](https://github.com/wangking2010/study-clock/releases/latest) 下载 `StudyClock.exe`，放进任意文件夹（想配合 Skill 时建议 `D:\StudyClock`）后双击。首次启动会在 exe 同目录自动创建 `plan.json`。 |
| **源码运行** | 已安装 Python 3.8+ | [下载源码 ZIP](https://github.com/wangking2010/study-clock/archive/refs/heads/main.zip) 解压或 `git clone`，双击 `启动学习钟.cmd`。 |

- 支持 **Windows 10 / 11**。exe 是单文件、免安装程序；计划文件就在程序旁边，删掉程序即可，不写注册表、不装服务。
- exe 未做代码签名，首次启动若出现 SmartScreen 提示，点「更多信息 → 仍要运行」即可。
- 想用自然语言排课：把仓库里的 `study-clock` 文件夹复制到 `C:\Users\<你的用户名>\.workbuddy\skills\study-clock`，在 WorkBuddy 里直接说计划即可（Skill 默认读写 `D:\StudyClock\plan.json`，因此请把程序放在 `D:\StudyClock`）。

> 示例：「今晚 8 点开始，先学 45 分钟数学，休息 10 分钟，再学 40 分钟英语，最后学一小时物理，导入学习钟。」AI 会整理成时间表写入计划，小窗自动刷新；手动录入和 AI 导入可以混用。

## 为什么是它

多数番茄钟 App 要登录、要开会员、弹窗催你，或把日程同步到云端。学习钟只做一件事：**在屏幕角落安静地告诉你现在该做什么、还剩多久**。

- 默认 286 × 142，可缩成 286 × 44 迷你条，也能一键全屏专注
- 纯 Python 标准库 + Windows GDI，零第三方依赖，不联网
- 计划保存在本地 JSON，手动填写、AI 导入、按天/星期/日期重复都支持
- 个人作息文件被 `.gitignore` 排除，不会随着仓库上传

## 界面

| 主窗口 | 手动添加计划 | 全屏专注 |
| --- | --- | --- |
| ![主窗口：学习状态与倒计时](docs/screenshot-main.png) | ![手动计划面板](docs/screenshot-manual.png) | ![全屏专注模式](docs/screenshot-fullscreen.png) |

## 按钮与快捷键

| 操作 | 位置 | 说明 |
| --- | --- | --- |
| 添加计划 | 「＋计划」 | 打开手动输入面板，选择学习或休息，填日期、起止时间和名称 |
| 全屏 / 还原 | 「全屏」、`F11`、`Esc` | 占满整个屏幕，包括任务栏区域；`Esc` 或「退出全屏」恢复原来的大小和位置 |
| 迷你条 | 「−」/「＋」 | 在 286 × 44 迷你条和普通小窗之间切换 |
| 移动窗口 | 拖动窗口空白处 | 放到屏幕任意位置 |
| 关闭 | 「×」 | 退出程序 |

全屏模式下保留当前状态颜色、倒计时、进度条、当前时间和下一项安排，同样可以点「＋计划」。

## 它能做什么

- **自动识别时段**：依据系统时间切换「学习」「休息」「空档」三种状态，配色与倒计时同步变化；没有安排的时间明确显示为「空档」，不会误报成休息。
- **手动录入，不依赖 AI**：点击「＋计划」，默认填好今天、下一分钟开始、15 分钟后的结束时间；只改起止时间也能保存。日期和时间自动补齐 `-`、`:` 格式，输入 `20261231`、`2035` 即可。支持 `Tab` 切换、`Backspace` 删除、`Delete` 清空、`Ctrl+V` 粘贴、`Enter` 保存、`Esc` 取消；重叠时段会被拦截并提示。
- **保存立即生效**：计划写入后，已经打开的小窗会在半秒内自动刷新，不需要重启。
- **灵活的重复规则**：支持每天、按星期、指定日期三种键，优先级为 指定日期 > 星期 > 每天，适合固定课表与临时调课并存。
- **离线、零依赖**：不安装任何额外包，不发起网络请求。

## 计划文件格式

`plan.json` 是一个按日期分组的 UTF-8 JSON 对象。每个时段严格为 `[开始, 结束, 类型, 名称]` 四个字符串，使用 24 小时制 `HH:MM`，区间左闭右开，`24:00` 只能作终点；类型为 `学习` 或 `休息`，同一天内不可重叠，未安排的时间显示为「空档」。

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

键的含义：`daily` 每天生效；`"1"` 到 `"7"` 对应周一到周日；`YYYY-MM-DD` 只在某一天生效。高优先级键会整体替代该日低优先级的安排。首次运行不需要预先创建 `plan.json`；每次保存会把上一份计划备份为 `plan.bak`。

## 目录结构

| 文件 | 说明 |
| --- | --- |
| `StudyClock.exe` | Release 附件：免 Python 的单文件程序（不在源码仓库中） |
| `启动学习钟.cmd` | 源码版无控制台启动入口 |
| `clock.pyw` | 置顶小窗、全屏模式与手动计划面板 |
| `plan.py` | 计划校验、导入、时段匹配与备份 |
| `study-clock/SKILL.md` | WorkBuddy 自然语言导入技能 |
| `示例.json` | 可直接导入的计划示例 |
| `docs/` | 演示动图与界面截图 |
| `LICENSE` | MIT 许可证 |

## English

**StudyClock** is a tiny, always-on-top Windows study/rest timer that turns plain-language plans (or a manual form) into a schedule pinned to your desktop.

- **Live schedule awareness** — reads the system clock and switches automatically between *study*, *break*, and *unscheduled* states, with a countdown, progress bar, and next-up hint.
- **Manual entry, no AI required** — click `＋计划`, pick study or break, fill in date, start/end time and a title. Inputs are auto-formatted and overlapping slots are rejected.
- **Three layouts** — a 286 × 142 always-on-top card, a 286 × 44 mini bar, and a fullscreen focus mode (`F11` to enter, `Esc` to leave).
- **Flexible recurrence** — `daily`, weekdays `"1"`–`"7"`, or specific `YYYY-MM-DD` dates; the most specific key wins for that day.
- **Zero dependencies, fully offline** — pure Python standard library plus Win32 GDI. No account, no network calls, no telemetry. Your plan stays in a local `plan.json` next to the app.
- **Optional natural-language import** — a WorkBuddy Skill (`study-clock/SKILL.md`) converts a sentence like *"Study math for 45 minutes at 8 pm, take a 10-minute break, then English for 40 minutes"* into the JSON plan.

### Download & run

Download **`StudyClock.exe`** from the [latest release](https://github.com/wangking2010/study-clock/releases/latest) — no Python installation needed — and double-click it. On first launch, `plan.json` is created next to the executable. Alternatively, with Python 3.8+ installed, download the source and run `启动学习钟.cmd`.

The executable is unsigned; if Windows SmartScreen shows a warning on first launch, choose **More info → Run anyway**.

### Plan format

`plan.json` maps a schedule key to a list of `[start, end, type, title]` rows. `type` is `学习` (study) or `休息` (break); times are 24-hour `HH:MM`, left-closed and right-open, and rows must not overlap. Keys are `daily`, `"1"`–`"7"` (Monday–Sunday), or `YYYY-MM-DD`.

```json
{
  "daily": [
    ["08:00", "08:45", "学习", "English reading"],
    ["08:45", "09:00", "休息", "Water & stretch"]
  ]
}
```

The interface itself is in Chinese. Licensed under the [MIT License](LICENSE).
