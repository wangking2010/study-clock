# 学习钟 · StudyClock

[![Release](https://img.shields.io/github/v/release/wangking2010/study-clock?style=flat-square&label=release)](https://github.com/wangking2010/study-clock/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-66E9B2?style=flat-square)](LICENSE)
![Platform: Windows 10+](https://img.shields.io/badge/platform-Windows%2010%2B-66E9B2?style=flat-square)
![Dependencies: 0](https://img.shields.io/badge/dependencies-0-66E9B2?style=flat-square)

**一个能被 AI 一句话排课、也能一键排轮次的 Windows 置顶学习钟。** 它实时读取系统时间，自动判断此刻该学习、休息还是空档，用倒计时、进度条和下一段提示把安排钉在桌面角落。到点会用提示音和桌面通知提醒你，窗口可收进系统托盘常驻后台；不想麻烦 AI 时，点「轮次」或「＋计划」就能手动排好。它还内置了一个 **内网网页控制台**：浏览器里实时看倒计时、管理目标日倒计时、用一句话排课。

[**下载 exe（免 Python）**](https://github.com/wangking2010/study-clock/releases/latest/download/StudyClock.exe) ｜ [最新 Release](https://github.com/wangking2010/study-clock/releases/latest) ｜ [下载源码 ZIP](https://github.com/wangking2010/study-clock/archive/refs/heads/main.zip)

![StudyClock 演示：学习倒计时结束后进入空档，用「轮次」一键生成 3 轮数学学习与休息，保存后立即开始，再进入全屏专注](docs/demo.gif)

*演示：学习倒计时归零 → 自动切入空档 → 点「轮次」一键生成 3 轮 → 保存后立即生效 → 进入全屏专注*

## 下载与启动

| 方式 | 适合 | 使用 |
| --- | --- | --- |
| **免安装 exe（推荐）** | 电脑没装 Python，或想双击即用 | 到 [Releases](https://github.com/wangking2010/study-clock/releases/latest) 下载 `StudyClock.exe`，放进任意文件夹（想配合 Skill 时建议 `D:\StudyClock`）后双击。首次启动会在 exe 同目录自动创建 `plan.json`。 |
| **源码运行** | 已安装 Python 3.8+ | [下载源码 ZIP](https://github.com/wangking2010/study-clock/archive/refs/heads/main.zip) 解压或 `git clone`，双击 `启动学习钟.cmd`。 |

- 支持 **Windows 10 / 11**。exe 是单文件、免安装程序；计划文件就在程序旁边，删掉程序即可，不装服务，只有你主动勾选「开机自启」时才会写入当前用户的启动项。
- exe 未做代码签名，首次启动若出现 SmartScreen 提示，点「更多信息 → 仍要运行」即可。
- 想用自然语言排课：把仓库里的 `study-clock` 文件夹复制到 `C:\Users\<你的用户名>\.workbuddy\skills\study-clock`，在 WorkBuddy 里直接说计划即可（Skill 默认读写 `D:\StudyClock\plan.json`，因此请把程序放在 `D:\StudyClock`）。

> 示例：「今晚 8 点开始，先学 45 分钟数学，休息 10 分钟，再学 40 分钟英语，最后学一小时物理，导入学习钟。」AI 会整理成时间表写入计划，小窗自动刷新；手动录入和 AI 导入可以混用。

## 为什么是它

多数番茄钟 App 要登录、要开会员、弹窗催你，或把日程同步到云端。学习钟只做一件事：**到点提醒你该做什么，其余时间安静地待在屏幕角落**。

- 默认 286 × 176，可缩成 286 × 44 迷你条，也能一键全屏专注
- 到点提示音 + 桌面通知，支持提前 1 分钟预告，可单独关闭任意一项
- 系统托盘常驻：托盘图标直接显示当前状态与进度，右键菜单可快调、改设置；关闭窗口默认收进托盘继续提醒
- 一键生成学习轮次：学习 X 分钟 + 休息 Y 分钟 × N 轮，自动排进当天计划
- 学习中途可「顺延 +5」「跳过」「提前休息」，不用重新排表
- 纯 Python 标准库 + Windows GDI，零第三方依赖，不联网
- 计划保存在本地 JSON，手动填写、AI 导入、按天/星期/日期重复都支持
- 个人作息与设置文件被 `.gitignore` 排除，不会随着仓库上传

## 界面

| 主窗口 | 生成学习轮次 | 手动添加计划 | 全屏专注 |
| --- | --- | --- | --- |
| ![主窗口：学习状态、倒计时与底部快捷按钮](docs/screenshot-main.png) | ![生成学习轮次面板](docs/screenshot-rounds.png) | ![手动计划面板](docs/screenshot-manual.png) | ![全屏专注模式](docs/screenshot-fullscreen.png) |

## 到点提醒与系统托盘

| 场景 | 提醒方式 |
| --- | --- |
| 开始学习 / 进入休息 | 播放对应的提示音 + 桌面通知（科目、结束时间、时长） |
| 距离本段结束还有 1 分钟 | 播放预告音 + 通知「还有 1 分钟」（短于 2 分钟的时段不预告） |
| 本段结束进入空档 | 提示音 + 通知「本段结束 · 现在是空档」，并告诉你下一段安排 |
| 启动程序时 | 不会为已经进行中的时段补发提醒，避免一打开就连响 |

- **托盘图标**：用颜色区分学习 / 休息 / 空档，并带一圈进度环；鼠标悬停可看到「学习 39:58 · 数学」这样的状态与倒计时。
- **关闭到托盘**：点窗口的「×」默认只收起到托盘，计时与提醒继续运行；第一次收起会弹一次说明气泡。左键单击托盘图标切换显示/隐藏，右键打开菜单。
- **开机自启**：在托盘右键菜单勾选「开机自启」即可，启动时自动最小化到托盘；取消勾选会移除启动项。
- **可调开关**：提示音、桌面通知、提前 1 分钟预告、关闭时最小化到托盘，都可以在托盘右键菜单里单独开关；「试听提示音」可立即试听。设置保存在程序同目录的 `settings.json`（不进仓库）。

## 生成学习轮次与快调

**轮次面板**：点主窗口或全屏顶部的「轮次」（或托盘菜单「生成学习轮次…」），填写名称、学习时长、休息时长、轮数和开始时间，面板会实时预览结束时间，例如「今天 16:10 开始，共 3 轮，18:40 结束」。点「生成并保存」后自动按「学习 → 休息 → 学习 …」交替排入**当天**计划，最后一轮学习后不再追加休息；支持 1–600 分钟、1–12 轮，超出当天 24:00 或与已有安排重叠时会拦截并提示，不会覆盖原有计划。

**快调按钮**：主窗口底部和全屏底部都有同样一排按钮，只改动正在进行的当天安排，不会污染每天或按星期的重复计划。

## 内网网页控制台

学习钟会在本机 **8765 端口**自动开启一个网页控制台（托盘菜单可随时开关或打开页面）：本机访问 `http://127.0.0.1:8765`，同一局域网的手机 / 平板 / 其他电脑访问 `http://<这台电脑的IP>:8765` 即可，无需安装任何东西。界面与桌面端同一套深色暖色设计，零外部资源、完全离线。

![内网网页控制台：实时倒计时、目标日、一句话排课](docs/screenshot-web.png)

| 模块 | 说明 |
| --- | --- |
| **实时状态** | 每秒刷新的倒计时、进度条、状态色和下一段提示，与桌面小窗完全同步（同一份 `plan.json`） |
| **今日安排** | 时间线浏览任意日期的时段，可添加、编辑、删除；与桌面端共用同一套重叠校验 |
| **目标日倒计时** | 添加「期末考试」这类目标日期，卡片显示 D-Day 天数与时间进度条，支持删除；保存在程序同目录 `goals.json` |
| **一句话排课** | 输入「今晚8点开始，先学45分钟数学，休息10分钟，再学40分钟英语」，离线规则解析器即刻拆成时段并预览，确认后写入计划；支持今天/明天/后天、「上午/下午/晚上」、「9点到11点」区间、「一小时/半小时」等说法，识别不到的部分会给出提醒 |

网页只读写本机文件、不联网，适合宿舍 / 家庭 / 小团队内网使用；请注意它默认对局域网开放且无鉴权，请勿把该端口暴露到公网。也可不启动桌面程序，单独运行 `启动学习钟网页.cmd` 只用网页。

| 按钮 | 作用 |
| --- | --- |
| 顺延 +5 | 当前段延长 5 分钟；若与后续时段冲突，后续时段依次顺推，各段时长保持不变 |
| 跳过 | 立即结束当前段，下一段马上开始，之后的安排整体前移；当前段刚开始不到 1 分钟则直接移除 |
| 提前休息 | 学习段立刻结束并进入 15 分钟休息：若下一段本来就是休息，就把它提前；否则插入一段「休息」并顺移后续安排 |

## 按钮、快捷键与托盘菜单

| 操作 | 位置 | 说明 |
| --- | --- | --- |
| 添加计划 | 「＋计划」 | 打开手动输入面板，选择学习或休息，填日期、起止时间和名称 |
| 生成轮次 | 「轮次」 | 打开轮次面板，一键生成多轮学习 + 休息 |
| 全屏 / 还原 | 「全屏」、`F11`、`Esc` | 占满整个屏幕，包括任务栏区域；`Esc` 或「退出全屏」恢复原来的大小和位置 |
| 迷你条 | 「−」/「＋」 | 在 286 × 44 迷你条和 286 × 176 普通小窗之间切换 |
| 移动窗口 | 拖动窗口空白处 | 放到屏幕任意位置 |
| 显示 / 隐藏 | `Ctrl+Alt+S` | 全局快捷键，任何时候都能把学习钟唤回或收起 |
| 顺延 5 分钟 | `Ctrl+Alt+E` | 等同于「顺延 +5」 |
| 跳过当前段 | `Ctrl+Alt+N` | 等同于「跳过」 |
| 打开菜单 / 关闭 | 窗口右键 / 「×」 | 右键弹出托盘菜单同款菜单；「×」默认收起到托盘，可在菜单里改成直接退出；菜单最后一项「退出学习钟」彻底退出 |
| 再次启动 | 双击 exe 或启动脚本 | 不会重复开两个窗口，而是把已运行的窗口唤回前台 |

全屏模式下保留当前状态颜色、倒计时、进度条、当前时间和下一项安排，顶部同样有「轮次」「＋计划」，底部同样有快调按钮。

## 它能做什么

- **自动识别时段**：依据系统时间切换「学习」「休息」「空档」三种状态，配色与倒计时同步变化；没有安排的时间明确显示为「空档」，不会误报成休息。
- **手动录入，不依赖 AI**：点击「＋计划」，默认填好今天、下一分钟开始、15 分钟后的结束时间；只改起止时间也能保存。日期和时间自动补齐 `-`、`:` 格式，输入 `20261231`、`2035` 即可。支持 `Tab` 切换、`Backspace` 删除、`Delete` 清空、`Ctrl+V` 粘贴、`Enter` 保存、`Esc` 取消；重叠时段会被拦截并提示。轮次面板支持同样的键盘操作。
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
| `启动学习钟网页.cmd` | 单独启动内网网页控制台（无需桌面程序） |
| `clock.pyw` | 置顶小窗、全屏模式、手动计划面板、轮次面板、提醒与快调 |
| `plan.py` | 计划校验、导入、时段匹配、顺延/跳过/提前休息/轮次生成与备份 |
| `win_tray.py` | 系统托盘图标与气泡、提示音合成、开机自启读写 |
| `web.py` | 内网网页服务：API、一句话排课解析器、目标日存储 |
| `web/index.html` | 网页控制台界面（单文件、零外部资源） |
| `study-clock/SKILL.md` | WorkBuddy 自然语言导入技能 |
| `示例.json` | 可直接导入的计划示例 |
| `docs/` | 演示动图与界面截图 |
| `LICENSE` | MIT 许可证 |

运行时会在程序同目录生成 `plan.json`、`plan.bak`、`settings.json`、`goals.json`，它们属于个人数据，已被 `.gitignore` 忽略。

## English

**StudyClock** is a tiny, always-on-top Windows study/rest timer that turns plain-language plans (or a manual form) into a schedule pinned to your desktop.

- **Live schedule awareness** — reads the system clock and switches automatically between *study*, *break*, and *unscheduled* states, with a countdown, progress bar, and next-up hint.
- **Alerts that reach you** — synthesized chimes and desktop notifications when a session starts or ends, plus an optional one-minute warning. Each alert type can be toggled independently, and nothing fires for sessions already in progress at launch.
- **Lives in the system tray** — the tray icon shows the current state and a progress ring. Closing the window minimizes to the tray by default so reminders keep running; a right-click tray menu controls everything, including optional launch-at-login.
- **One-click rounds** — generate *study X min + break Y min × N rounds* starting at any time and save it straight into today's plan, with live end-time preview and overlap checks.
- **Quick adjustments** — extend the current block by 5 minutes (`Ctrl+Alt+E`), skip it (`Ctrl+Alt+N`), or take a 15-minute break early; later blocks shift automatically and other days are untouched. `Ctrl+Alt+S` shows or hides the window from anywhere.
- **Manual entry, no AI required** — click `＋计划`, pick study or break, fill in date, start/end time and a title. Inputs are auto-formatted and overlapping slots are rejected.
- **Three layouts** — a 286 × 176 always-on-top card, a 286 × 44 mini bar, and a fullscreen focus mode (`F11` to enter, `Esc` to leave).
- **Flexible recurrence** — `daily`, weekdays `"1"`–`"7"`, or specific `YYYY-MM-DD` dates; the most specific key wins for that day.
- **Zero dependencies, fully offline** — pure Python standard library plus Win32 GDI. No account, no network calls, no telemetry. Your plan stays in a local `plan.json` next to the app.
- **Built-in LAN web console** — the app serves a dashboard on port 8765: a live per-second countdown synced with the desktop window, a timeline editor for any date, D-day countdown cards (`goals.json`), and an offline rule-based parser that turns *"今晚8点开始，先学45分钟数学，休息10分钟，再学40分钟英语"* into schedule rows with a preview before applying. Open `http://<this PC's IP>:8765` from any device on the same network — nothing to install.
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
