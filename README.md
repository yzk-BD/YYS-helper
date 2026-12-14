# 阴阳师助手（YYS Helper）

一款 Windows 桌面端的《阴阳师》多开挂机面板：Tkinter 自绘界面 + ADB 驱动雷电 9 / MuMu 模拟器，按场次自动跑御魂、御灵、道馆突破、结界突破、契灵、百鬼夜行等玩法，支持多实例批量启动、定时提醒与跑完关机。

![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-blue)
![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-lightgrey)
![UI](https://img.shields.io/badge/UI-Tkinter-c9a24b)

---

## 功能一览

| 模块 | 说明 |
| --- | --- |
| 自动启动 | 多实例批量拉起：启动实例 → 主页进入游戏 → 跳过 CG → 到庭院后停止，可「每排四个 / 每排两个 / 不排列」排布窗口 |
| 御魂 | 御魂副本挂机，支持命名队伍（队长/队员双人、单人多组），可选层数、按场次停 |
| 御灵 | 准备页自动点挑战、自动战斗，按场次停 |
| 道馆突破 | 连续攻破：准备/挑战亮起即点，失败点空白退回再挑战 |
| 结界突破 | 寮突破 / 个人突破可切换：列表点对手 → 弹窗进攻 → 自动战斗结算 → 空白推进；战败或打不过的对手自动跳过，场次可设或无限 |
| 契灵 | 契灵结契，双人组队（队长/队员异步优先级），按票数运行 |
| 秘闻/日常 | 签到、吉闻、经验妖怪、式神寄养、秘闻副本 |
| 百鬼夜行 | v1.6 正式版：SSR/SP 狂砸、SR 只砸一次、R/N 不砸；概率 UP / 好友 UP / 豆子获取灯笼也砸；建议每轮 5 票 |
| 通用工具 | adb 路径自动定位、模拟器后端切换（雷电/MuMu）、设备列表刷新、倒计时提醒与固定时点提醒 |
| 关机计划 | 完成后关机 / N 分钟后定时关机；先停引擎、关模拟器再倒计时关机，180 秒宽限内可 `shutdown /a` 撤销 |

界面为浅色国风主题（宣纸底 + 圆角按钮 + 高 DPI 适配），窗口可置顶。

## 运行环境

- Windows 10 / 11 64 位
- Python 3.10 ~ 3.12（需带 tkinter，官方安装包默认包含）
- 第三方库：`Pillow` 必需；`opencv-python` + `numpy` 可选（图像模板匹配，缺失时相关识别自动降级）
- 模拟器：雷电模拟器 9 或 MuMu 模拟器 12，实例统一 **1280×720**
  - 御魂 / 御灵 / 道馆 / 结界突破 / 契灵 / 自动启动：雷电 `1280×720 / dpi 160`
  - 百鬼夜行：建议 MuMu `720p / 240dpi`
- adb：优先用模拟器自带（雷电在 `LDPlayer9\adb.exe`），程序会自动探测环境变量 → 注册表 `InstallDir` → 常见安装路径

## 快速开始

1. 安装依赖：

   ```bat
   python -m pip install pillow opencv-python numpy
   ```

2. 准备模拟器：雷电 9 多开，每个实例设为 `1280×720 / dpi 160`，并确认游戏已登录到庭院。
3. 启动面板：双击 **`启动助手.bat`**（无黑框，启动前会跑 `_bootstrap.py` 自检）；排错时用 `调试启动.bat` 保留控制台。
4. 首次进入「通用工具」页：
   - 点「自动定位」找 adb；
   - 选择模拟器后端（自动 / 雷电 / MuMu）；
   - 「刷新设备」→ 选中实例 → 「设为当前设备」。
5. 回到玩法页，填场次，点「开始」。

> 想直接跑脚本也可以：
> `python helper_720p\main.py`，或双人契灵无界面批跑
> `python helper_720p\run_keiling3.py 2`。

## 目录结构

```text
阴阳师助手/
├─ 启动助手.bat            唯一入口：先自检再拉起面板（无控制台）
├─ 调试启动.bat            带控制台启动，排错用
├─ _bootstrap.py           启动自检：修 venv home、纠正失效的 adb 路径、轮转日志
├─ helper_720p/
│  ├─ main.py              面板主程序（玩法页 / 工具页 / 关机计划）
│  ├─ emu_backend.py       模拟器后端抽象（雷电 ldconsole / MuMu）
│  ├─ run_keiling3.py      契灵无界面批跑入口（按票数）
│  ├─ config.json          本地配置（首次运行自动生成，不入库）
│  ├─ assets/bg.png        界面底图
│  ├─ refs_寄养/ refs_结界/ 模板匹配用的小图（寄养箭头/眼睛、结界数字 0）
│  └─ ref_prep.png         准备页判定模板（勿删）
├─ hya_tool/
│  ├─ main.py              百鬼夜行可视化工具（选设备 / 阴阳师 / 次数，日志实时回显）
│  ├─ run_batch.py         百鬼夜行无界面批跑入口
│  └─ *.bat                对应启动脚本
├─ refs_oas/               OAS 自动化引擎（第三方，未随仓库发布，见下）
├─ runtime/                内置 Python 运行时（python312 / python310，未随仓库发布）
├─ tools/adb/              兜底 adb（未随仓库发布）
└─ logs/                   启动与运行日志
```

## 配置说明

配置全部由界面读写 `helper_720p/config.json`，首次运行自动生成，**仓库内不含任何个人配置**（账号、设备号、命名队伍、寄养预设都只存在你本地这份 json 里，且已被 `.gitignore` 排除）。下表只是字段含义，方便手动排查。

| 字段 | 含义 |
| --- | --- |
| `adb_path` / `ld_adb_path` | adb 可执行文件路径，失效时 `_bootstrap.py` 自动重选 |
| `backend` | 模拟器后端：`auto` / `ld`（雷电）/ `mumu` |
| `current_device` | 当前操作实例，如 `emulator-5554` |
| `yuhun_mode` / `yuhun_layer` | 御魂模式与层数 |
| `yuhun_teams` | 命名队伍：`size` + `members[]`（`serial`、`label`、`name`、`role` = 队长/队员） |
| `keiling_mode` / `keiling_team` | 契灵模式（单人/双人）与所用队伍名 |
| `jiejie_mode` | `寮突破` / `个人突破` |
| `jiyang_presets` | 寄养预设（实例序号数组），如「全部实例」= `[0,1,2,3]` |
| `hya_onmyoji` / `rounds_百鬼夜行` | 百鬼夜行的阴阳师与票数 |
| `rounds_*` | 各玩法上次填写的场次，会记住 |

## 百鬼夜行 · 无界面批跑

```bat
refs_oas\.venv\Scripts\python.exe -u hya_tool\run_batch.py --serial 127.0.0.1:16384 --count 5 --onmyoji 神乐 --log out.txt
```

`--serial` 为 adb 设备号（雷电 9 多开形如 `emulator-5554`，MuMu 形如 `127.0.0.1:16384`）。

## 关于 `refs_oas`（OAS 引擎）

仓库只发布**面板与工具层**。以下内容体积过大或属于第三方，不随仓库发布：

- `refs_oas/`：OAS（[OnmyojiAutoScript](https://github.com/runhey/OnmyojiAutoScript)）引擎，约 748 MB，遵循 **GPL-3.0**，版权归其作者；
- `runtime/`：内置 Python 3.12 / 3.10 运行时，约 303 MB；
- `tools/adb/`：兜底 adb。

百鬼夜行、契灵等基于 OAS 任务的玩法需要它：自行获取 OAS 放到本仓库同级 `refs_oas/`，并在 `refs_oas\.venv` 建好 Python 3.10 虚拟环境。`_bootstrap.py` 会把 `pyvenv.cfg` 的 `home` 改到包内运行时，因此整套目录可以随意换盘、换机器。

> 作者的完整便携包约 **1.05 GB / 2.5 万文件**（运行时 + OAS + adb 全内置），整目录拷贝即可在任意电脑双击运行——这一份不放在 GitHub 上，需要时用 Release 附件分发。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 设备列表为空 | 模拟器没开、或 adb 版本不匹配 → 「通用工具」里点「自动定位」；雷电可用自带 adb |
| 点了没反应 / 识别失败 | 分辨率或 dpi 不符。雷电必须是 1280×720 + dpi 160；百鬼夜行用 MuMu 720p/240dpi |
| 面板能开，玩法不推进 | 未「设为当前设备」，或游戏不在庭院/准备页 |
| 提示缺少 cv2 | `python -m pip install opencv-python numpy` |
| 换机器后 adb 报错 | 删掉 `config.json` 里的 `adb_path`，或直接跑一次 `启动助手.bat` 让自检修正 |
| 日志在哪 | `logs\bootstrap.log`、`helper_720p\runner_out.txt` / `runner_err.txt` |

## 免责声明

本项目仅供个人学习、Tkinter/ADB 自动化技术研究与自用挂机，请遵守《阴阳师》用户协议及相关法律法规。使用本工具可能带来的账号风险与后果由使用者自行承担。

## 许可

本仓库暂未指定开源协议。引用的第三方组件 OAS 遵循 GPL-3.0，请遵守其条款。
