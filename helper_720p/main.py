# -*- coding: utf-8 -*-
"""
阴阳师助手 - 多功能挂机主菜单（浅色国风外观版）
顶部横向玩法分类选项卡，每面板统一次数框 + 开始/停止（先占位，不接运行脚本）。
通用工具：ADB设备管理 / 定时提醒 / 屏幕取色拾取（占位）。
外观：宣纸浅底 + 底部淡色水墨背景条 + 圆角按钮。
依赖：tkinter + Pillow（已安装）。
"""
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageDraw, ImageTk
from io import BytesIO
import json, os, subprocess, random, threading, time, datetime, re, ctypes
try:
    import emu_backend as emu
except Exception:
    emu = None

# 当前模拟器后端：'ld'（雷电）/ 'mumu'（MuMu）；由 App 按配置设置
BACKEND = {'name': 'ld'}
try:
    import cv2, numpy as np
    _CV2 = True
except Exception:
    _CV2 = False

# ----------------------------------------------------------------------------
# 高 DPI 支持：必须在创建 Tk 之前声明，否则窗口会被系统位图拉伸导致文字发虚
def _init_dpi():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

def _screen_scale(root):
    """按物理 DPI 返回缩放系数（96dpi=1.0，150%屏约 1.5）"""
    try:
        dpi = root.winfo_fpixels('1i')
        if dpi and dpi > 60:
            return dpi / 96.0
    except Exception:
        pass
    return 1.0

# ----------------------------------------------------------------------------
# 基础路径 / 配置
_ADB_LOCK_GUARD = threading.Lock()
_ADB_LOCKS = {}


def _adb_lock(dev):
    """按设备分锁。原来所有设备共用一把全局锁，队长端点击密集时会把队员端
    的截图/点击全排在后面（队员表现为「点了没反应、慢半拍」）。分锁后两端互不排队。"""
    key = dev or ''
    with _ADB_LOCK_GUARD:
        lk = _ADB_LOCKS.get(key)
        if lk is None:
            lk = threading.Lock()
            _ADB_LOCKS[key] = lk
        return lk
BASE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE, 'config.json')
ASSETS = os.path.join(BASE, 'assets')
# 百鬼夜行依赖上级 yy_helper 的 refs_oas / hya_tool；独立拷贝时回退到本目录
ROOT_YY = BASE
_parent = os.path.dirname(BASE)
if os.path.isdir(os.path.join(_parent, 'refs_oas')):
    ROOT_YY = _parent

# 配色（宣纸浅色系）
C_BG       = '#f3eee4'   # 窗口底
C_CARD     = '#fffdf8'    # 卡片
C_INK      = '#3d3428'    # 主文字
C_SUB      = '#8a7f6c'   # 次要文字
C_GOLD     = '#b8893a'    # 强调金
C_BTN      = '#c9a24b'    # 按钮主色
C_BTN_HOVER= '#d9b45f'   # 按钮悬停
C_LINE     = '#e6ddc9'    # 分隔线
C_FIELD    = '#fffdf7'    # 输入框底
C_FIELD_BD = '#dcd1bb'    # 输入框浅棕边
C_ON_GOLD  = '#4a3b1e'    # 金底上的深字

# 玩法分类标签（顶部横向排列）；说明仅占位
GAMEMODES = [
    ('自动启动', '多实例自动拉起：自动拉起实例→主页进游戏→跳过CG→进入庭院后停止'),
    ('御魂', '刷御魂副本，挂机点待标定'),
    ('御灵', '御灵挂机：准备页自动点挑战、自动战斗，按场次停'),
    ('道馆突破', '道馆连续攻破：准备/挑战亮起即点，失败点空白退回再挑战'),
    ('结界突破', '可切换寮突破/个人突破：列表点对手→弹窗进攻→自动战斗结算→空白推进，战败/打不过对手自动跳过，可设场次或无限'),
    ('契灵', '契灵结契（现有 ADB 脚本所在）'),
    ('秘闻/日常', '秘闻副本与日常任务，待定'),
    ('百鬼夜行', '百鬼夜行 v1.6 正式版：SSR/SP 狂砸、SR 只砸一次、R/N 不砸；概率UP/好友UP/豆子获取灯笼要砸；建议每轮 5 票'),
]

# 便携包根目录（helper_720p 的上一级）：内置运行时 tools\adb 都在这里，
# 整个文件夹拷到任意路径/任意电脑都能跑，不再依赖 D:\运行库。
PKG_ROOT = os.path.dirname(BASE)
BUNDLED_ADB = os.path.join(PKG_ROOT, 'tools', 'adb', 'adb.exe')


def ld_home():
    """自动探测雷电模拟器 9 安装目录；探测不到返回 ''。
    顺序：环境变量 → 注册表 InstallDir → 常见安装路径。"""
    cands = []
    for k in ('LDPLAYER_HOME', 'LD_PLAYER_HOME', 'LDPLAYER9_HOME'):
        v = os.environ.get(k)
        if v:
            cands.append(v)
    try:
        import winreg
        for hive, sub in ((winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\leidian\ldplayer9'),
                          (winreg.HKEY_LOCAL_MACHINE,
                           r'SOFTWARE\WOW6432Node\leidian\ldplayer9'),
                          (winreg.HKEY_CURRENT_USER, r'SOFTWARE\leidian\ldplayer9')):
            try:
                with winreg.OpenKey(hive, sub) as kk:
                    d = winreg.QueryValueEx(kk, 'InstallDir')[0]
                    if d:
                        cands.append(d)
            except OSError:
                pass
    except Exception:
        pass
    cands += [r'C:\leidian\LDPlayer9', r'D:\leidian\LDPlayer9',
              r'C:\Program Files\LDPlayer\LDPlayer9',
              r'D:\Program Files\LDPlayer\LDPlayer9',
              r'C:\Program Files (x86)\LDPlayer\LDPlayer9']
    for c in cands:
        if c and os.path.isdir(c):
            return c.rstrip('\\/')
    return ''


def adb_candidates():
    """adb 候选：本机雷电优先（版本与模拟器一致最稳），最后才用包内自带 adb。"""
    out = []
    h = ld_home()
    if h:
        out.append(os.path.join(h, 'adb.exe'))
    out += [r'C:\leidian\LDPlayer9\adb.exe',
            r'D:\leidian\LDPlayer9\adb.exe',
            r'C:\leidian\wujie\bin\adb.exe',
            r'C:\Program Files\Nox\bin\nox_adb.exe',
            r'C:\Program Files\Netease\MuMuPlayer-12.0\shell\adb.exe',
            r'C:\Program Files (x86)\Netease\MuMuPlayer-12.0\shell\adb.exe']
    if os.path.exists(BUNDLED_ADB):
        out.append(BUNDLED_ADB)
    return out


# 兼容旧名字：界面 locate_adb() 直接遍历这个列表
ADB_CANDIDATES = adb_candidates()


def load_config():
    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def save_config(cfg):
    try:
        with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ----------------------------------------------------------------------------
# 雷电实例名解析：vms/config/leidianN.config 的 playerName -> 端口 5554+2N
# 返回 {adb端口号: 实例配置名}；非雷电或读不到时返回 {}
def ld_instance_names(adb_path):
    names = {}
    if emu and BACKEND['name'] == 'mumu':
        for i in emu.list_instances('mumu'):
            if i.get('port'):
                nm = i['name'] or ''
                if not nm or nm == 'MuMu安卓设备':
                    nm = 'MuMu#%d' % i['index']
                names[i['port']] = nm
        return names
    base = os.path.dirname(adb_path or '')
    _lh = ld_home()
    for cfg_dir in (os.path.join(base, 'vms', 'config'),
                    (os.path.join(_lh, 'vms', 'config') if _lh else ''),
                    r'C:\leidian\LDPlayer9\vms\config',
                    r'D:\leidian\LDPlayer9\vms\config'):
        if not os.path.isdir(cfg_dir):
            continue
        try:
            files = os.listdir(cfg_dir)
        except Exception:
            continue
        for fn in files:
            m = re.match(r'leidian(\d+)\.config$', fn)
            if not m:
                continue
            idx = int(m.group(1))
            try:
                with open(os.path.join(cfg_dir, fn), 'r', encoding='utf-8',
                          errors='ignore') as f:
                    txt = f.read()
            except Exception:
                continue
            mm = re.search(r'"statusSettings\.playerName":\s*"([^"]*)"', txt)
            name = mm.group(1).strip() if mm else ''
            if not name:
                name = '雷电模拟器' if idx == 0 else f'雷电模拟器-{idx}'
            names[5554 + idx * 2] = name
        break
    return names


def ld_instances(adb_path):
    """返回 [{index, port, serial, name}]，按 index 排序；读不到返回 []。
    雷电端口 = 5554 + 2*index，串口 emulator-{port}；MuMu 走 MuMuManager info。"""
    if emu and BACKEND['name'] == 'mumu':
        return emu.list_instances('mumu')
    out = []
    base = os.path.dirname(adb_path or '')
    _lh = ld_home()
    cfg_dirs = [os.path.join(base, 'vms', 'config'),
                (os.path.join(_lh, 'vms', 'config') if _lh else ''),
                r'C:\leidian\LDPlayer9\vms\config',
                r'D:\leidian\LDPlayer9\vms\config']
    cfg_dir = next((d for d in cfg_dirs if os.path.isdir(d)), None)
    if not cfg_dir:
        return out
    try:
        files = os.listdir(cfg_dir)
    except Exception:
        return out
    for fn in files:
        m = re.match(r'leidian(\d+)\.config$', fn)
        if not m:
            continue
        idx = int(m.group(1))
        name = ''
        try:
            with open(os.path.join(cfg_dir, fn), 'r', encoding='utf-8',
                      errors='ignore') as f:
                txt = f.read()
            mm = re.search(r'"statusSettings\.playerName":\s*"([^"]*)"', txt)
            name = mm.group(1).strip() if mm else ''
        except Exception:
            pass
        if not name:
            name = '雷电模拟器' if idx == 0 else f'雷电模拟器-{idx}'
        port = 5554 + idx * 2
        out.append({'index': idx, 'port': port,
                    'serial': f'emulator-{port}', 'name': name})
    out.sort(key=lambda x: x['index'])
    return out


# 窗口布局：每窗 641x394，列距 639、行距 410，按每排 N 个自动换行（支持多实例）
LD_WIN_SIZE = (641, 394)
LD_COL_STEP = 639
LD_ROW_STEP = 410
LAYOUT_OPTIONS = ('每排四个', '每排两个', '不排列')


def arrange_ld_windows(layout='每排四个'):
    """按所选布局排列雷电游戏窗；'不排列'直接返回。按每排 N 个自动换行，支持多实例。"""
    per_row = 2 if layout == '每排两个' else (0 if layout == '不排列' else 4)
    if per_row == 0:
        return 0
    if emu and BACKEND['name'] == 'mumu':
        return emu.sort_windows('mumu', layout)
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    class RECT(ctypes.Structure):
        _fields_ = [('left', ctypes.c_long), ('top', ctypes.c_long),
                    ('right', ctypes.c_long), ('bottom', ctypes.c_long)]

    def _pid_name(pid):
        h = kernel32.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
        if not h:
            return ''
        try:
            buf = ctypes.create_unicode_buffer(1024)
            size = ctypes.c_ulong(1024)
            kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
            return os.path.basename(buf.value).lower()
        finally:
            kernel32.CloseHandle(h)

    results = []
    enum_proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def _enum(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if _pid_name(pid.value) != 'dnplayer.exe':
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length == 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        if buf.value == '新通知':
            return True
        rect = RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        results.append((hwnd, pid.value, rect.left))
        return True

    user32.EnumWindows(enum_proc(_enum), 0)
    results.sort(key=lambda r: (r[2], r[1]))
    swp = 0x0004 | 0x0010  # NOZORDER | NOACTIVATE
    w, h = LD_WIN_SIZE
    for i, (hwnd, _pid, _left) in enumerate(results):
        row, col = divmod(i, per_row)
        x, y = col * LD_COL_STEP, row * LD_ROW_STEP
        user32.SetWindowPos(hwnd, 0, x, y, w, h, swp)
    return len(results)


def device_label(serial, names):
    """把 emulator-5564 / 127.0.0.1:16384 转成 '实例名（串口）' 便于识别"""
    m = re.match(r'emulator-(\d+)$', serial or '')
    if m:
        name = names.get(int(m.group(1)))
        if name:
            return f'{name}（{serial}）'
        return serial
    m = re.match(r'127\.0\.0\.1:(\d+)$', serial or '')
    if m:
        name = names.get(int(m.group(1)))
        if name:
            return f'{name}（{serial}）'
    return serial


# ----------------------------------------------------------------------------
# 圆角按钮（Pillow 渲染圆角底图 + Canvas 叠字，悬停变色）
_IMG_CACHE = {}

def _rounded_image(w, h, radius, fill):
    key = (w, h, radius, fill)
    if key in _IMG_CACHE:
        return _IMG_CACHE[key]
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=fill)
    photo = ImageTk.PhotoImage(im)
    _IMG_CACHE[key] = photo
    return photo


class RoundedButton(tk.Canvas):
    SCALE = 1.0   # 由 App 按屏幕 DPI 设置

    def __init__(self, master, text, command=None, width=120, height=38, radius=14,
                 fill=C_BTN, hover=C_BTN_HOVER, fg='#ffffff', font=None):
        sc = RoundedButton.SCALE
        width, height, radius = int(width * sc), int(height * sc), int(radius * sc)
        parent_bg = self._parent_bg(master)
        super().__init__(master, width=width, height=height, bg=parent_bg,
                         highlightthickness=0, relief='flat', bd=0)
        self.command = command
        self.text = text
        self.radius = radius
        self.fill = fill
        self.hover = hover
        self.fg = fg
        self.w, self.h = width, height
        self.font = font or ('Microsoft YaHei UI', 10)
        self._draw(fill)
        self.bind('<Button-1>', self._click)
        self.bind('<Enter>', lambda e: self._draw(self.hover))
        self.bind('<Leave>', lambda e: self._draw(self.fill))

    @staticmethod
    def _parent_bg(master):
        try:
            return master.cget('bg')
        except Exception:
            return C_BG

    def _draw(self, color):
        self.delete('all')
        img = _rounded_image(self.w, self.h, self.radius, color)
        self.create_image(self.w // 2, self.h // 2, image=img)
        self._ref = img  # 防回收
        self.create_text(self.w // 2, self.h // 2, text=self.text,
                         fill=self.fg, font=self.font)

    def _click(self, _):
        if self.command:
            self.command()


# --- 自绘分段选择器（替代原生单选圆点） --------------------------------------
def _seg_pil(w, h, radius, fill, border, seg_w, pad, n, idx):
    S = 4
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * S - 1, h * S - 1], radius=radius * S,
                        fill=C_FIELD, outline=border, width=S)
    if 0 <= idx < n:
        x0 = pad * S + idx * seg_w * S + 1 * S
        x1 = pad * S + (idx + 1) * seg_w * S - 1 * S
        d.rounded_rectangle([x0, 1 * S, x1, h * S - 1 * S],
                            radius=max(3, radius - 1) * S, fill=fill)
    return im.resize((w, h), Image.LANCZOS)


def _seg_image(w, h, radius, fill, border, seg_w, pad, n, idx):
    key = ('seg', w, h, radius, fill, border, seg_w, pad, n, idx)
    if key in _IMG_CACHE:
        return _IMG_CACHE[key]
    photo = ImageTk.PhotoImage(_seg_pil(w, h, radius, fill, border, seg_w, pad, n, idx))
    _IMG_CACHE[key] = photo
    return photo


class SegmentedControl(tk.Canvas):
    SCALE = 1.0

    def __init__(self, master, variable, options, on_change=None,
                 seg_w=68, height=32, radius=9, fill=C_BTN,
                 font=None):
        sc = SegmentedControl.SCALE
        self.seg_w = int(seg_w * sc)
        self.h = int(height * sc)
        self.radius = int(radius * sc)
        self.pad = int(2 * sc)
        w = self.seg_w * len(options) + self.pad * 2
        parent_bg = RoundedButton._parent_bg(master)
        super().__init__(master, width=w, height=self.h, bg=parent_bg,
                         highlightthickness=0, relief='flat', bd=0)
        self.variable = variable
        self.options = list(options)
        self.on_change = on_change
        self.fill = fill
        self.w = w
        self.font = font or ('Microsoft YaHei UI', 10)
        self._redraw()
        self.bind('<Button-1>', self._click)
        try:
            self.variable.trace_add('write', lambda *a: self._redraw())
        except Exception:
            pass

    def _redraw(self):
        self.delete('all')
        try:
            idx = self.options.index(self.variable.get())
        except ValueError:
            idx = -1
        img = _seg_image(self.w, self.h, self.radius, self.fill,
                         C_FIELD_BD, self.seg_w, self.pad, len(self.options), idx)
        self.create_image(self.w // 2, self.h // 2, image=img)
        self._ref = img
        for i, opt in enumerate(self.options):
            cx = self.pad + self.seg_w * (i + 0.5)
            self.create_text(cx, self.h // 2, text=opt, font=self.font,
                             fill=C_ON_GOLD if i == idx else C_INK)

    def _click(self, e):
        i = int((e.x - self.pad) // self.seg_w)
        i = max(0, min(len(self.options) - 1, i))
        if self.options[i] != self.variable.get():
            self.variable.set(self.options[i])
        if self.on_change:
            self.on_change()


def styled_entry(master, width=10, font=None, **kw):
    """统一样式的输入框：米白底 + 1px 浅棕边，去掉系统 3D 凹边"""
    sc = RoundedButton.SCALE
    return tk.Entry(master, width=width, relief='flat', bd=0,
                    highlightthickness=1, highlightbackground=C_FIELD_BD,
                    highlightcolor=C_GOLD, bg=C_FIELD, fg=C_INK,
                    insertbackground=C_INK,
                    font=font or ('Microsoft YaHei UI', 10), **kw)


# ----------------------------------------------------------------------------
# 契灵结契挂机引擎（ADB 注入，移植自 PS 版）
# 流程：准备页点挑战 -> 自动战斗 -> 失败点放弃结契 -> 奖励页右侧空白推进 -> 回准备页循环
# 点击：swipe 同坐标带 60-120ms 按压（input tap 在本机型不被识别）
# 动作前等待 1-5s 随机；落点在区域内随机偏移。
class KeilingEngine:
    # 落点区域（设备坐标 1920x1080）
    Z_FIGHT  = (1157, 593, 1190, 613)   # 挑战按钮
    Z_GIVEUP  = (373, 607, 573, 667)    # 放弃结契
    Z_READY   = (1120, 597, 1220, 640)   # 组队准备"准备"鼓
    Z_BLANK   = (867, 200, 1167, 567)   # 右侧空白推进
    Z_UNFOLD  = (1175, 625, 1240, 680)  # 庭院右下大红卷轴筒：展开/收起底部横排（720p 真机 tapcyl 标定 收起态中心1207,650 / 展开态1213,660）

    def __init__(self, adb_path, device, max_rounds, log_cb, stop_event):
        self.adb = adb_path
        self.device = device
        self.max_rounds = max_rounds          # 0=无限
        self.log = log_cb
        self.stop = stop_event
        self._adb_lock = threading.Lock()     # adb 调用串行化，避免多实例并发拥塞
        self.fight_count = 0
        self.armed = False
        self.was_prep = False
        self.protect_until = 0
        self.idle_since = time.time()
        self._fail_streak = 0          # 连续判失败的帧数，用于过滤战斗特效的瞬时误判
        # 准备页标题栏参考图 ref_prep.png
        self.ref = None
        ref_path = os.path.join(BASE, 'ref_prep.png')
        if os.path.exists(ref_path):
            try:
                self.ref = Image.open(ref_path).convert('RGB')
            except Exception:
                self.ref = None
        # 庭院右下循环箭头模板（模板匹配判庭院）；不可用则回退米白占比
        self._court_tpl = None
        self._court_tpl_new = None
        self._eye_tpl = None
        if _CV2:
            tpl_path = os.path.join(BASE, 'refs_寄养', 'tpl_arrow.png')
            if os.path.exists(tpl_path):
                try:
                    self._court_tpl = np.array(Image.open(tpl_path).convert('L'))
                except Exception:
                    self._court_tpl = None
            tpl_new = os.path.join(BASE, 'refs_寄养', 'tpl_arrow_new.png')
            if os.path.exists(tpl_new):
                try:
                    self._court_tpl_new = np.array(Image.open(tpl_new).convert('L'))
                except Exception:
                    self._court_tpl_new = None
            eye_path = os.path.join(BASE, 'refs_寄养', 'tpl_eye.png')
            if os.path.exists(eye_path):
                try:
                    self._eye_tpl = np.array(Image.open(eye_path).convert('L'))
                except Exception:
                    self._eye_tpl = None
            else:
                self._eye_tpl = None

    # ---------- ADB 调用 ----------
    def _adb(self, args):
        cmd = [self.adb]
        if self.device:
            cmd += ['-s', self.device]
        cmd += args
        try:
            with _adb_lock(self.device):
                p = subprocess.run(cmd, capture_output=True, timeout=12,
                                   creationflags=0x08000000)
            return p.returncode == 0
        except Exception:
            return False

    def tap(self, x, y):
        hold = random.randint(60, 120)
        self._adb(['shell', 'input', 'swipe', str(x), str(y),
                   str(x), str(y), str(hold)])

    def tap_once(self, x, y):
        for _ in range(3):
            if self._adb(['shell', 'input', 'tap', str(x), str(y)]):
                return True
        return False

    @staticmethod
    def _pt(z):
        return random.randint(z[0], z[2]), random.randint(z[1], z[3])

    @staticmethod
    def _randwait():
        time.sleep(random.uniform(1.0, 5.0))

    # ---------- 抓帧 ----------
    def grab(self):
        cmd = [self.adb]
        if self.device:
            cmd += ['-s', self.device]
        cmd += ['exec-out', 'screencap', '-p']
        try:
            with _adb_lock(self.device):
                p = subprocess.run(cmd, capture_output=True, timeout=12,
                                   creationflags=0x08000000)
            data = p.stdout or b''
            # MuMu 多 display 会在 PNG 前插 "[Warning] Multiple displays..." 文本，按 PNG 魔数切片
            i = data.find(b'\x89PNG\r\n\x1a\n')
            if i < 0:
                return None
            return Image.open(BytesIO(data[i:])).convert('RGB')
        except Exception:
            return None

    # ---------- 画面识别 ----------
    @staticmethod
    def _hit(im, x0, y0, x1, y1, step, cond):
        # 坐标自动裁剪到帧范围内，避免 1080p 遗留区在 720p 帧上索引越界
        px = im.load()
        w, h = im.size
        x0 = max(0, min(x0, w - 1)); x1 = max(x0, min(x1, w))
        y0 = max(0, min(y0, h - 1)); y1 = max(y0, min(y1, h))
        hit = 0
        for x in range(x0, x1, step):
            for y in range(y0, y1, step):
                r, g, b = px[x, y][:3]
                if cond(r, g, b):
                    hit += 1
        return hit

    @staticmethod
    def _ratio(im, z, step, cond):
        """区域内满足颜色条件的像素占比（坐标自动裁剪到帧范围内）"""
        px = im.load()
        w, h = im.size
        x0 = max(0, min(z[0], w - 1)); x1 = max(x0, min(z[2], w))
        y0 = max(0, min(z[1], h - 1)); y1 = max(y0, min(z[3], h))
        c = 0
        n = 0
        for x in range(x0, x1, step):
            for y in range(y0, y1, step):
                r, g, b = px[x, y][:3]
                n += 1
                if cond(r, g, b):
                    c += 1
        return (c / n) if n else 0.0

    def is_failure(self, im):
        # 失败弹窗橙色"放弃结契"钮：720p 按钮本体区（1080p 旧区 (480,870,960,975) 中心×2/3≈(480,615) 后收窄）
        hit = self._hit(im, 420, 592, 540, 640, 2,
                        lambda r, g, b: r > 200 and 90 < g < 190
                        and b < 170 and (r - b) > 60)
        return hit > 720     # 50% 面积：实测战斗帧仅 0~2.4%，故不误判；失败按钮整片橙色才触发

    def is_ready(self, im):
        # 组队准备页"准备"鼓高亮：1080p 旧区 (1620,860,1900,1000) 按 2/3 换签到 720p
        hit = self._hit(im, 1080, 573, 1267, 667, 4,
                        lambda r, g, b: r > 225 and g > 195
                        and b > 150 and (r - b) < 90)
        return hit > 267     # 阈值按采样面积比例 600→267，待真机准备帧复核

    def is_prep(self, im):
        # 准备页：顶部标题栏区域与 ref_prep.png 平均通道差 <40
        if self.ref is None:
            return False
        pa = self.ref.load()
        pb = im.load()
        s = 0
        n = 0
        for x in range(40, 347, 5):
            for y in range(10, 63, 5):
                a = pa[x, y]
                b = pb[x, y]
                s += abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])
                n += 1
        return (s / n) < 40

    # ---------- 主循环 ----------
    def run(self):
        while not self.stop.is_set():
            im = self.grab()
            if im:
                fail = self.is_failure(im)
                # 连续 2 帧（间隔 1.5s）都判失败才动作：失败弹窗会持续数秒，战斗特效只是一瞬
                self._fail_streak = (self._fail_streak + 1) if fail else 0
                ready = self.is_ready(im)
                prep = self.is_prep(im)

                if self._fail_streak >= 2:
                    self._randwait()
                    x, y = self._pt(self.Z_GIVEUP)
                    self.tap(x, y)
                    self.log(f'检测到失败 -> 点放弃结契 ({x},{y})')
                    self.idle_since = time.time()
                    self.was_prep = False
                elif ready:
                    self._randwait()
                    x, y = self._pt(self.Z_READY)
                    self.tap(x, y)
                    self.log('组队准备页 -> 点准备开战')
                    self.protect_until = time.time() + 10
                    self.idle_since = time.time()
                    self.was_prep = False
                elif prep:
                    if self.armed:
                        self.fight_count += 1
                        self.armed = False
                        self.log(f'本轮完成 -> 已完成 {self.fight_count}/{self.max_rounds} 次')
                    if time.time() > self.protect_until:
                        self._randwait()
                        x, y = self._pt(self.Z_FIGHT)
                        self.tap(x, y)
                        self.log(f'准备页 -> 点挑战发起战斗 ({x},{y})')
                        self.protect_until = time.time() + 10
                        self.idle_since = time.time()
                    self.was_prep = True
                else:
                    if self.was_prep:
                        self.armed = True
                    if time.time() - self.idle_since > 20:
                        self._randwait()
                        x, y = self._pt(self.Z_BLANK)
                        self.tap(x, y)
                        self.log('未识别界面 -> 右侧空白随机推进')
                        self.idle_since = time.time()
                    self.was_prep = False

            if self.max_rounds > 0 and self.fight_count >= self.max_rounds:
                self.log(f'已达目标 {self.max_rounds} 次，自动停止')
                break
            self.stop.wait(1.5)


# ----------------------------------------------------------------------------
# 自动启动引擎：拉起实例 -> 主页开游戏 -> 跳过 CG -> 进入庭院后停止。
# 继承 KeilingEngine，复用 _adb / tap / grab / _hit。
# 后续寮结界寄养相关坐标与方法保留备用，本流程不再调用。
class JiyangEngine(KeilingEngine):
    # —— 落点区域（设备坐标 1920x1080）；全 0 = 未标定，运行跳过不乱点 ——
    Z_GAME_ICON = (709, 143, 756, 183)  # 主页第4格 阴阳师图标（已标定）
    Z_SKIP      = (1115, 33, 1239, 77)   # CG 右上角「跳过」
    Z_LOGIN     = (557, 580, 733, 617)   # 登录页「进入游戏」核心热区
    Z_AGREE     = (567, 613, 713, 660)  # 协议隐私页底部绿色「确认」（需先滚动到底）
    Z_PERM      = (723, 373, 763, 397) # 系统权限弹窗「允许」
    Z_BILI      = (553, 370, 727, 403) # B站渠道登录弹窗蓝色「登录」按钮
    Z_NOTICE    = (1137, 77, 1243, 133) # 公告/邮箱弹窗右上角星光「X」关闭落点（公告约1835,143 邮箱约1753,170）
    Z_NOTICE_PANEL = (200, 147, 1133, 547) # 公告大面板米白覆盖区（检测）
    Z_SCAN_BOX    = (413, 153, 867, 587) # 扫一扫取景框浅绿检测区
    Z_SCAN_BACK   = (3, 3, 30, 27)         # 扫一扫左上角返回箭头落点
    Z_MENU_ROI    = (693, 373, 880, 507)  # 角色外观菜单「观察」眼睛图标检测区
    Z_MENU_CLOSE  = (133, 320, 280, 427)    # 左侧空白关闭落点（避开左下纸人/图标）
    EYE_SCORE     = 0.60                     # 眼睛模板匹配达标线
    # v2 精简链路：固定时点与识别阈值
    Z_CENTER      = (600, 327, 680, 393)  # 屏幕正中（推进 CG）
    SKIP_PURPLE   = 0.14                    # 跳过钮紫色占比阈值
    LOGIN_GOLD    = 0.10                    # 进入游戏金/白占比阈值
    NOTICE_RATIO  = 0.35                    # 公告面板米白占比阈值
    COURT_RATIO   = 0.06                    # 庭院浅色场景米白占比阈值（过渡/桌面/弹回低于此值）
    HOME_WAIT     = 10.0                    # 上线后等主页加载
    SKIP_WAIT     = 60                      # 等跳过钮出现超时
    LOGIN_WAIT    = 360                     # 等登录页出现并进入庭院总超时（覆盖长CG+高负载慢加载）

    def __init__(self, adb_path, device, index, log_cb, stop_event):
        super().__init__(adb_path, device, 0, log_cb, stop_event)
        self.index = index
        self.done = False
        self.fostered = False

    # ---------- 雷电实例拉起 / 设备上线 ----------
    def _ldconsole(self):
        base = os.path.dirname(self.adb or '')
        _lh = ld_home()
        for c in (os.path.join(base, 'ldconsole.exe'),
                  os.path.join(base, 'dnconsole.exe'),
                  (os.path.join(_lh, 'ldconsole.exe') if _lh else ''),
                  r'C:\leidian\LDPlayer9\ldconsole.exe',
                  r'D:\leidian\LDPlayer9\ldconsole.exe'):
            if c and os.path.exists(c):
                return c
        return None

    def _adb_text(self, args):
        cmd = [self.adb]
        if self.device:
            cmd += ['-s', self.device]
        cmd += args
        try:
            with _adb_lock(self.device):
                p = subprocess.run(cmd, capture_output=True, text=True, timeout=12,
                                   creationflags=0x08000000)
            return p.stdout
        except Exception:
            return None

    def _device_online(self):
        out = self._adb_text(['devices'])
        if not out:
            return False
        return any(self.device in ln and '\tdevice' in ln
                   for ln in out.splitlines())

    def _game_running(self):
        """阴阳师进程是否已在运行（pidof 非空）；按后端逐个试渠道包名。"""
        pkgs = emu.game_packages(BACKEND['name']) if emu else ['com.netease.onmyoji.bili']
        for pkg in pkgs:
            out = self._adb_text(['shell', 'pidof', pkg])
            if out and out.strip():
                return True
        return False

    def _wait_home_ready(self, timeout=12):
        """等主页帧可抓（桌面已渲染），超时返回 False。"""
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.stop.is_set():
                return False
            if self.grab() is not None:
                return True
            self.stop.wait(1)
        return False

    def _ensure_game_launched(self, tap_retry=2, per_wait=25):
        """点图标拉起游戏，并轮询进程是否起来；失败重试点图标。"""
        if self._game_running():
            self.log('游戏已在运行，跳过点图标')
            return True
        for attempt in range(tap_retry + 1):
            if self.stop.is_set():
                return False
            self._click_zone('Z_GAME_ICON', '主页启动阴阳师', 0)
            deadline = time.time() + per_wait
            while time.time() < deadline:
                if self.stop.is_set():
                    return False
                if self._game_running():
                    self.log('游戏进程已拉起')
                    return True
                self.stop.wait(1.5)
            self.log(f'图标点击后游戏未响应（第 {attempt + 1} 次）')
        return False

    def _launch_and_wait(self, timeout=150):
        if emu and BACKEND['name'] == 'mumu':
            self.log(f'拉起 MuMu 实例 #{self.index} ...')
            if not emu.launch('mumu', self.index):
                self.log('未找到 MuMuManager，假定实例已在运行')
        else:
            console = self._ldconsole()
            if console:
                self.log(f'拉起实例 #{self.index} ...')
                try:
                    subprocess.run([console, 'launch', '--index', str(self.index)],
                                   capture_output=True, timeout=20,
                                   creationflags=0x08000000)
                except Exception:
                    self.log('拉起实例命令执行异常')
            else:
                self.log('未找到 ldconsole，假定实例已在运行')
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.stop.is_set():
                return False
            if self._device_online():
                self.log(f'实例 {self.device} 已上线')
                return True
            self.stop.wait(3)
        self.log(f'实例 {self.device} 上线超时')
        return False

    # ---------- 阶段点击辅助 ----------
    def _click_zone(self, attr, label, wait=2.0):
        if self.stop.is_set():
            return False
        z = getattr(self, attr)
        if z[2] > 0 and z[3] > 0:
            x, y = self._pt(z)
            self.tap(x, y)
            self.log(f'{label} -> 点击 ({x},{y})')
            self.stop.wait(wait)
            return True
        self.log(f'{label}: 坐标待标定，已跳过')
        self.stop.wait(wait)
        return False

    # ---------- 界面识别 ----------
    # ---------- v2 界面识别 ----------
    def _skip_purple(self, im):
        """CG 右上「跳过」钮：紫色发光占比达标。"""
        if im is None:
            return False
        return self._ratio(im, self.Z_SKIP, 4,
            lambda r, g, b: (b > 110 and r > 90 and b >= g and r >= g - 20)
                             or (r > 120 and b > 120 and g < 110)) >= self.SKIP_PURPLE

    def _login_btn(self, im):
        """登录页「进入游戏」钮：金/白发光占比达标。"""
        if im is None:
            return False
        return self._ratio(im, self.Z_LOGIN, 4,
            lambda r, g, b: (r > 190 and g > 150 and b < 150 and r - b > 50)
                             or (r > 220 and g > 210 and b > 190)) >= self.LOGIN_GOLD

    def _notice_panel(self, im):
        """游戏公告弹窗：大面板米白覆盖占比达标。"""
        if im is None:
            return False
        return self._ratio(im, self.Z_NOTICE_PANEL, 6,
            lambda r, g, b: r > 226 and g > 214 and b > 190 and abs(r - g) < 28) >= self.NOTICE_RATIO

    def _arrow_hit(self, arr, tpl):
        roi = arr[500:573, 1133:1253]
        th, tw = tpl.shape
        if roi.shape[0] < th or roi.shape[1] < tw:
            return False
        r = cv2.matchTemplate(roi, tpl, cv2.TM_CCOEFF_NORMED)
        return float(r.max()) >= 0.70

    def _court_home(self, im):
        """已进庭院：非登录钮，且右下循环箭头模板（旧/新皮肤任一）匹配达标。"""
        if im is None:
            return False
        if self._login_btn(im):
            return False
        arr = np.array(im.convert('L'))
        for tpl in (self._court_tpl, self._court_tpl_new):
            if tpl is not None and self._arrow_hit(arr, tpl):
                return True
        if self._court_tpl is None and self._court_tpl_new is None:
            return self._ratio(im, self.Z_NOTICE_PANEL, 6,
                               lambda r, g, b: r > 226 and g > 214 and b > 190 and abs(r - g) < 28) >= self.COURT_RATIO
        return False

    def _swipe(self, x0, y0, x1, y1, dur=200):
        self._adb(['shell', 'input', 'swipe', str(x0), str(y0),
                   str(x1), str(y1), str(dur)])

    def _handle_agreement(self):
        """协议隐私弹窗兜底：检测到绿色「确认」先上滑到底，再点确认；循环至关闭。"""
        deadline = time.time() + 25
        while time.time() < deadline:
            if self.stop.is_set():
                return
            im = self.grab()
            if im is None:
                self.stop.wait(2)
                continue
            green = self._ratio(im, self.Z_AGREE, 4,
                lambda r, g, b: g > 120 and r < 110 and b < 110)
            if green <= 0.02:
                return  # 无协议弹窗
            self.log('检测到用户协议弹窗：滚动到底后确认')
            for _ in range(3):
                self._swipe(640, 567, 640, 167, 250)
                self.stop.wait(0.8)
            self._click_zone('Z_AGREE', '同意协议', 2.0)
            self.stop.wait(2.0)

    def _handle_permission(self):
        """安卓系统权限弹窗（拍照/录视频等）兜底：点「允许」。"""
        deadline = time.time() + 12
        while time.time() < deadline:
            if self.stop.is_set():
                return
            im = self.grab()
            if im is None:
                self.stop.wait(2)
                continue
            green = self._ratio(im, self.Z_PERM, 2,
                lambda r, g, b: g > 95 and g - r > 10 and g - b > 10)
            if green <= 0.003:
                return  # 无权限弹窗
            self.log('检测到系统权限弹窗：点允许')
            self._click_zone('Z_PERM', '允许权限', 2.0)
            self.stop.wait(2.0)

    def _handle_bili_login(self):
        """B站渠道登录弹窗：检测到蓝色「登录」按钮则点击。"""
        deadline = time.time() + 12
        while time.time() < deadline:
            if self.stop.is_set():
                return
            im = self.grab()
            if im is None:
                self.stop.wait(2)
                continue
            blue = self._ratio(im, self.Z_BILI, 2,
                lambda r, g, b: b > 150 and b - r > 50 and b - g > 20)
            if blue <= 0.05:
                return  # 无渠道登录弹窗
            self.log('检测到渠道登录弹窗：点登录')
            self._click_zone('Z_BILI', '渠道登录', 2.0)
            self.stop.wait(2.0)

    def _handle_notice(self):
        """游戏公告弹窗：检测到大面板米白覆盖则点右上角 X 关闭。"""
        deadline = time.time() + 12
        while time.time() < deadline:
            if self.stop.is_set():
                return
            im = self.grab()
            if im is None:
                self.stop.wait(2)
                continue
            panel = self._ratio(im, self.Z_NOTICE_PANEL, 6,
                lambda r, g, b: r > 226 and g > 214 and b > 190 and abs(r - g) < 28)
            if panel <= 0.35:
                return  # 无公告弹窗
            self.log('检测到游戏公告弹窗：点右上角关闭')
            self._click_zone('Z_NOTICE', '关闭公告', 2.0)
            self.stop.wait(2.0)

    def _handle_scan(self):
        """误入扫一扫相机页兜底：检测到取景框浅绿则点左上角返回。"""
        deadline = time.time() + 12
        while time.time() < deadline:
            if self.stop.is_set():
                return
            im = self.grab()
            if im is None:
                self.stop.wait(2)
                continue
            green = self._ratio(im, self.Z_SCAN_BOX, 6,
                lambda r, g, b: g > 190 and g - r > 25 and g - b > 5)
            if green <= 0.35:
                return  # 非扫一扫页
            self.log('误入扫一扫相机页：点左上角返回')
            self._click_zone('Z_SCAN_BACK', '返回扫一扫', 2.0)
            self.stop.wait(2.0)

    def _role_menu(self, im):
        """角色外观菜单：「观察」眼睛图标模板匹配达标。"""
        if im is None or self._eye_tpl is None:
            return False
        arr = np.array(im.convert('L'))
        x0, y0, x1, y1 = self.Z_MENU_ROI
        roi = arr[y0:y1, x0:x1]
        th, tw = self._eye_tpl.shape
        if roi.shape[0] < th or roi.shape[1] < tw:
            return False
        r = cv2.matchTemplate(roi, self._eye_tpl, cv2.TM_CCOEFF_NORMED)
        return float(r.max()) >= self.EYE_SCORE

    def _handle_role_menu(self):
        """检测到角色外观菱形菜单则点左侧空白收起。"""
        deadline = time.time() + 12
        while time.time() < deadline:
            if self.stop.is_set():
                return
            im = self.grab()
            if im is None:
                self.stop.wait(2)
                continue
            if not self._role_menu(im):
                return
            self.log('检测到角色外观菜单：点空白关闭')
            self._click_zone('Z_MENU_CLOSE', '关闭外观菜单', 2.0)
            self.stop.wait(2.0)

    # ---------- 主流程（v2 精简：检测到按钮再点，不循环盲点）----------
    def run(self):
        self.log(f'=== 自动启动任务开始：实例 #{self.index} {self.device} ===')
        # 1 拉起实例并等上线
        if not self._launch_and_wait():
            self.done = True
            return
        # 2 等主页就绪，确认游戏进程拉起（图标点击闭环重试）
        if not self._wait_home_ready(timeout=12):
            self.log('主页加载超时，本轮结束')
            self.done = True
            return
        if not self._ensure_game_launched():
            self.log('游戏未能启动，本轮结束')
            self.done = True
            return
        # 3 冷却 20s，正中点一次
        self.stop.wait(20)
        if self.stop.is_set():
            return
        cx, cy = self._pt(self.Z_CENTER)
        self.tap(cx, cy)
        self.log(f'屏幕正中点击 ({cx},{cy})')
        self.stop.wait(1)
        # 4 轮询跳过钮：未出现则 1s 后再点正中，循环直至出现；已到登录页则直接进登录闭环
        deadline = time.time() + self.SKIP_WAIT
        skip_hit = False
        while time.time() < deadline:
            if self.stop.is_set():
                return
            im = self.grab()
            if im is not None and self._skip_purple(im):
                self._click_zone('Z_SKIP', '跳过 CG', 0)
                skip_hit = True
                break
            if im is not None and self._login_btn(im):
                break
            self.stop.wait(1)
            if self.stop.is_set():
                return
            cx, cy = self._pt(self.Z_CENTER)
            self.tap(cx, cy)
            self.log(f'未出跳过钮，补点正中 ({cx},{cy})')
        if not skip_hit:
            self.log('等待跳过钮超时，继续等待登录')
        # 5 登录页闭环：先等到登录页出现（seen_login），点进入游戏后复核是否
        #    离开登录页（数据加载中→庭院）；没见过登录钮前仍在 CG，不能误判离开。
        deadline = time.time() + self.LOGIN_WAIT
        grace_until = None
        entered = False
        seen_login = False
        login_retries = 0
        left_since = None
        while True:
            if self.stop.is_set():
                return
            im = self.grab()
            if im is None:
                self.stop.wait(2)
                continue
            if self._notice_panel(im):
                self._click_zone('Z_NOTICE', '关闭公告', 0)
                self.stop.wait(1.5)
                continue
            if self._login_btn(im):
                seen_login = True
                if login_retries < 6:
                    z = self.Z_LOGIN
                    lx = (z[0] + z[2]) // 2
                    ly = (z[1] + z[3]) // 2
                    self.tap_once(lx, ly)
                    self.log(f'进入游戏 -> 点击 ({lx},{ly})')
                    login_retries += 1
                left_since = None
                self.stop.wait(8)
                continue
            # 非登录页
            if not seen_login:
                # CG / 过渡阶段，登录页尚未出现；主超时到点才判失败
                if time.time() > deadline:
                    break
                self.stop.wait(2)
                continue
            # 见过登录钮并点击后离开：复核是否真进庭院
            self._handle_agreement()
            self._handle_permission()
            self._handle_bili_login()
            self._handle_scan()
            self._handle_role_menu()
            if self._court_home(im):
                if left_since is None:
                    left_since = time.time()
                if time.time() - left_since >= 12:
                    entered = True
                    break
            else:
                # 仍在加载 / 弹回登录页 / 退回桌面：不计入庭院计时
                left_since = None
                if not self._game_running():
                    self.log('游戏进程退出，尝试重新拉起')
                    self._ensure_game_launched()
            # 已点进入游戏、正在加载：主超时后再给 90s 宽限等庭院
            if time.time() > deadline:
                if grace_until is None:
                    grace_until = time.time() + 90
                if time.time() > grace_until:
                    break
            self.stop.wait(2)
        if not entered:
            self.log('等待进入游戏钮超时，未确认进入庭院')
            self.done = True
            return
        self._handle_role_menu()
        self.log('已进入庭院，本轮自动启动完成')
        self.fostered = True
        self.log('=== 自动启动流程结束 ===')
        self.done = True


# ----------------------------------------------------------------------------
# 道馆连续攻破引擎：右下角「准备/挑战」亮起即点，胜利直接进下一场继续点。
# 失败页点空白 2 次退回主页面，再点挑战。道馆限时，所以检测要快、冷却要短。
# 坐标按 961x541 参考帧等比换算到 1920x1080（待真实帧校准）
class DaoguanEngine(KeilingEngine):
    Z_TAP     = (1080, 553, 1200, 667)   # 右下准备/挑战按钮点击区（重合）
    Z_BTN_CHK = (1060, 527, 1220, 673)   # 按钮米白鼓面检测区
    Z_FAIL    = (640, 133, 873, 233)     # 中央“失败”大字
    Z_BLANK   = (587, 433, 707, 547)     # 失败页空白点击区

    def __init__(self, adb_path, device, max_rounds, log_cb, stop_event):
        super().__init__(adb_path, device, max_rounds, log_cb, stop_event)
        self.sessions = 0
        self.fails = 0

    def _h_btn(self, im):
        # 亮起的按钮：米白/奶油鼓面（低饱和、高亮）
        return self._ratio(im, self.Z_BTN_CHK, 6,
                           lambda r, g, b: r > 185 and g > 170 and b > 135
                           and r - b > 18 and abs(r - g) < 45) >= 0.15

    def _h_fail(self, im):
        # 失败页：中央纯白“失败”大字（准备页同位有立绘，实测 0.092 / 0.138）
        return self._ratio(im, self.Z_FAIL, 6,
                           lambda r, g, b: r > 160 and g > 160 and b > 150
                           and max(r, g, b) - min(r, g, b) < 30) >= 0.11

    def run(self):
        self.log('道馆挂机启动：识别右下按钮，亮起即点；失败点空白2次退回')
        click_cd = 0
        fail_cd = 0
        while not self.stop.is_set():
            im = self.grab()
            now = time.time()
            if im:
                # 按钮优先：只要按钮亮着就只点按钮，绝不当成失败页
                if self._h_btn(im):
                    if now > click_cd:
                        x, y = self._pt(self.Z_TAP)
                        self.tap(x, y)
                        self.sessions += 1
                        click_cd = now + 1.2
                        self.log(f'按钮亮起 -> 点击 ({x},{y}) 第 {self.sessions} 次')
                        if self.max_rounds > 0 and self.sessions >= self.max_rounds:
                            self.log(f'已达目标 {self.max_rounds} 次点击，自动停止')
                            break
                elif now > fail_cd and self._h_fail(im):
                    for _ in range(2):
                        x, y = self._pt(self.Z_BLANK)
                        self.tap(x, y)
                        time.sleep(0.7)
                    fail_cd = now + 2.0
                    self.fails += 1
                    self.log(f'失败页 -> 点空白2次退回主页面（累计失败 {self.fails} 次）')
            self.stop.wait(0.15)


# ----------------------------------------------------------------------------
# 阴阳寮·结界突破引擎（极简版）
# 列表点对手 -> 弹窗点进攻 -> 冷却5s -> 识图结算宝箱 -> 点空白回列表换下一张；
# 战败带金红标注的对手自动跳过；胜/负不细分，均点空白推进。1920x1080 实测标定。
class JiejieEngine(KeilingEngine):
    # ---- 720p 坐标标定（2026-12-01 实例13 寮突破真机帧复核）----
    # 落点固定在头像右侧名字/卡面区，禁止点角色头像本体（点头像会弹出对手个人资料卡）
    CARD_X = [530, 900]            # 卡片两列名字区落点（头像圆右缘之后）
    CARD_Y = [190, 320, 455, 590]  # 卡片四行名字中心（深色文字行峰实测）
    CARD_N = 8
    Z_BLANK = (600, 333, 667, 400)  # 结算/失败页空白推进区（中心 950,550，±50 浮动）
    Z_BOX = (509, 428, 789, 629)   # 结算红金达摩罐检测区
    Z_REWARD = (307, 267, 820, 573)  # 战后增益/奖励弹窗：中央深色半透明框
    Z_ATTACK = (659, 365)           # 弹窗「进攻」钮固定圆心（回退）
    Z_FIRE_BAND = (300, 307, 1100, 667)  # 弹窗双按钮检测区（左右两种弹窗位置 + 随卡片行上下浮动；个人左弹窗进攻钮偏左，左界扩到300）
    MAX_SWIPE = 5              # 连续翻页上限：超过仍全标注则停止，避免空翻死循环
    SWIPE_UP = (640, 547, 640, 253)  # 列表上滑翻下一批轨迹（x0,y0,x1,y1）
    Z_READY     = (1080, 540, 1220, 680)      # 出战准备页右下「准备」鼓面检测区（准备帧0.472，列表/弹窗≤0.035）
    Z_READY_PT  = (1120, 560, 1210, 650)      # 准备鼓点击区（鼓中心约1165,605）

    # ---- 进攻确认参数（A 方案：点完只锁短保护期，逐帧确认，点空即补点）----
    ATTACK_MIN_AGE = 0.5   # 点卡后至少 0.5s 才允许点进攻（等弹窗入场动画，防点空）
    ATTACK_GUARD   = 3.0   # 点进攻后的短保护期（等转场）；确认生效后再延到 QUIET
    ATTACK_CONFIRM = 1.2   # 首次补点前的最小间隔
    ATTACK_TRIES   = 3     # 快速补点次数上限，超过转慢速
    ATTACK_SLOW    = 2.5   # 慢速补点间隔
    ATTACK_STABLE  = 34    # 连两帧进攻点位曼哈顿差超过该值 = 弹窗还在动，本帧不点
    QUIET          = 16    # 确认进入战斗后的静默时长（沿用原 16s）
    STOP_FRAMES    = 3     # 「无可击破对手」需要连续识别的次数
    STOP_GAP       = 2.0   # 每次识别之间的等待（秒）：等画面彻底静下来再判一次

    def __init__(self, adb_path, device, max_rounds, log_cb, stop_event):
        super().__init__(adb_path, device, max_rounds, log_cb, stop_event)
        self.log = self.log or (lambda m: print(m))
        self.sessions = 0      # 已发起进攻场次
        self.cur = 0           # 当前候选卡片序号
        self.fighting = False  # 是否已进战斗（等回列表复位）
        self.card_at = time.time()  # 上次点卡片时刻
        self.protect = 0.0     # 进攻后冷却截止时刻
        self.cd = 0.0          # 点击冷却
        self.page_swipes = 0   # 连续翻页次数（全标注换页计数）
        self.page_cd = 0.0     # 翻页动画冷却截止时刻
        self.done = False
        self.attack_at = 0.0   # 上次点进攻时刻
        self.attack_try = 0    # 本轮已点进攻次数（0=还没点）
        self.attack_ok = False # 本轮进攻是否已确认生效
        self.attack_pt = None  # 上一帧进攻点位（稳定性校验用）
        self.attack_fails = 0  # 累计补点次数（诊断用）
        self.diag_left = 5     # 进攻诊断帧剩余保存次数（标红落点，复核取点是否压在钮内）
        self.diag_seq = 0
        self.no_target = 0     # 连续识别到"全页无可打对手"的次数（满 STOP_FRAMES 才停）
        self.full_frames = 0   # 连续识别到"突破进度 100%+全标注"的次数（满 STOP_FRAMES 才停）

    def tap(self, x, y):
        # 本机结界场景实测：input swipe 同点按压在卡片小热区/按钮上不被识别，
        # 改用纯 input tap（重试 3 次）。仅覆写结界，不影响御灵/御魂/契灵等基类 swipe 逻辑。
        for _ in range(3):
            if self._adb(['shell', 'input', 'tap', str(x), str(y)]):
                return

    def _swipe(self, x0, y0, x1, y1, dur=200):
        # 列表翻页滑动（基类未提供 _swipe，结界本地实现）
        self._adb(['shell', 'input', 'swipe', str(x0), str(y0),
                   str(x1), str(y1), str(dur)])

    # ---------------- 颜色识别 ----------------
    @staticmethod
    def _orange(r, g, b):
        # 弹窗橙底按钮
        return r > 190 and 100 < g < 185 and b < 105 and r - b > 85

    def _fire_blocks(self, im):
        """弹窗底部按钮横带内的橙色横块，返回 [(x0,x1,xc,yc)]，按 x 排序。
        只扫下半按钮带，避开头像区；先合并按钮白色文字造成的窄间隙，合并后宽≥100 才算按钮。"""
        px = im.load()
        bx0, by0, bx1, by1 = self.Z_FIRE_BAND
        rows = {}
        for y in range(by0, by1, 2):
            c = 0
            for x in range(bx0, bx1, 2):
                if self._orange(*px[x, y][:3]):
                    c += 1
            if c >= 12:
                rows[y] = c
        if not rows:
            return []
        # 取橙点最密集的峰值行（避免被上下零星橙元素拉偏到空白行）
        yc = max(rows, key=lambda k: rows[k])
        xs = [x for x in range(bx0, bx1, 2) if self._orange(*px[x, yc][:3])]
        raw, cur = [], []
        for x in xs:
            if cur and x - cur[-1] <= 14:
                cur.append(x)
            else:
                if cur:
                    raw.append(cur)
                cur = [x]
        if cur:
            raw.append(cur)
        # 合并被按钮文字打断、间隙≤18 的相邻段（寮弹窗组队/进攻双钮间距窄，
        # 旧 40 会把两钮连成一块，导致 _is_popup 双块判据失效）
        merged = []
        for s in raw:
            if merged and s[0] - merged[-1][-1] <= 18:
                merged[-1].extend(s)
            else:
                merged.append(list(s))
        return [(m[0], m[-1], (m[0] + m[-1]) // 2, yc)
                for m in merged if m[-1] - m[0] >= 100]

    def _is_popup(self, im):
        # 弹窗：必须有两个横向并排的按钮块（间距 150~320px）；兼容左/右两种弹窗位置，
        # 同时排除战斗场地零星橙块或单大块误判。
        blocks = self._fire_blocks(im)
        if len(blocks) < 2:
            return False
        blocks = sorted(blocks, key=lambda b: b[2])
        gap = blocks[-1][2] - blocks[0][2]
        return 150 < gap < 320

    @staticmethod
    def _warm(r, g, b):
        # 按钮整体（橙底 + 橙边 + 边缘过渡行）。比 _orange 宽：
        # 上边框与填充之间有一行过渡色（如 190,102,45）会被 _orange 判否，扫描会断在那儿
        return r >= 150 and b <= 160 and (r - b) >= 60 and g >= 55

    def _button_y(self, px, bx0, bx1, yc):
        """按钮竖直范围（上边~下边）并返回中点。
        橙块峰值行常常落在按钮「上边框」细线上（真机帧实测 y=351，按钮实体 349~412），
        直接按峰值行点会压在上沿，±6 抖动一偏就点到弹窗底板把弹窗关掉。"""
        lo = max(0, self.Z_FIRE_BAND[1] - 45)
        hi = min(718, self.Z_FIRE_BAND[3] + 45)
        samples = list(range(bx0, bx1, 3))
        if not samples:
            return yc, yc
        need = max(4, len(samples) // 5)

        def row_n(y):
            c = 0
            for x in samples:
                if self._warm(*px[x, y][:3]):
                    c += 1
            return c

        top = yc
        while top - 1 >= lo and row_n(top - 1) >= need:
            top -= 1
        bot = yc
        while bot + 1 <= hi and row_n(bot + 1) >= need:
            bot += 1
        return top, bot

    def _attack_pt(self, im=None):
        # 进攻钮 = 最右侧橙块中心（组队钮在左、进攻钮在右；不限 x 下限，兼容寮双钮窄间距）
        # y：取按钮竖直范围的中点，不用峰值行（峰值行=上边框，会压边点空）
        blocks = self._fire_blocks(im) if im is not None else []
        if blocks:
            bx0, bx1, xc, yc = sorted(blocks, key=lambda b: b[2])[-1]
            try:
                top, bot = self._button_y(im.load(), bx0, bx1, yc)
                if bot - top >= 30:
                    yc = (top + bot) // 2
                else:
                    yc += 24   # 认不到下边界时退到钮内偏下，避免压上边框
            except Exception:
                yc += 24
            return xc + random.randint(-10, 10), yc + random.randint(-6, 6)
        x, y = self.Z_ATTACK
        return x + random.randint(-10, 10), y + random.randint(-8, 8)

    def _progress_full(self, im):
        """突破进度条是否已满（100%）。真机 720p：进度条 y≈390~397，
        左段 150~235、中间被 "100.00%" 白字压住、右段 306~365。
        未满时右段是暗底轨道，满时右段是红/橙填充 —— 只看右段可绕开文字的干扰。
        左右两段都要满：战斗中零星红橙特效只容易落在某一段，两段同时满足才算真满。"""
        px = im.load()
        for x0, x1 in ((165, 228), (306, 366)):
            c = n = 0
            for x in range(x0, x1, 3):
                for y in (390, 392, 394, 396):
                    r, g, b = px[x, y][:3]
                    n += 1
                    if r > 150 and g < 145 and b < 115 and r - b > 70:
                        c += 1
            if not n or c / n < 0.60:
                return False
        return True

    def _list_frame(self, im):
        """寮突破列表页的外框特征：左侧「加成/皮肤展示」米色竖条。
        真机实测 列表帧 亮度103/米白0.31，阵容弹窗帧 42/0.00，战斗帧 26/0.00，结算页更暗。
        终局列表里 8 张卡全带破标、没有亮卡，_is_list 会判否，但仍能靠外框确认"这是列表页"，
        从而把"进度满+全标注"的停止判定牢牢限制在列表页内。"""
        px = im.load()
        n = 0
        lum = 0.0
        cream = 0
        for x in range(40, 88, 2):
            for y in range(140, 430, 2):
                r, g, b = px[x, y][:3]
                n += 1
                lum += r * 0.3 + g * 0.59 + b * 0.11
                if r > 185 and g > 165 and b > 130 and r - b > 25:
                    cream += 1
        if not n:
            return False
        return cream / n >= 0.15 and 80 <= lum / n <= 135

    def _cells(self, im, step=3):
        """逐卡位判「亮卡 / 压暗卡」，结果按 idx = row*2+col 排列（与 _card_pt/_tagged 一致）。
        亮卡 = 没打过、可以点；压暗卡 = 已被攻破（真机帧 米白 0.00、平均亮度 89~102）。"""
        px = im.load()
        out = []
        for cy in self.CARD_Y:
            for cx in self.CARD_X:
                c = n = tot = 0
                for x in range(cx - 88, cx + 120, step):
                    for y in range(cy - 52, cy + 18, step):
                        r, g, b = px[x, y][:3]
                        n += 1
                        tot += (r + g + b) // 3
                        if r > 212 and g > 200 and b > 172 and r - b > 18:
                            c += 1
                ratio = (c / n) if n else 0.0
                lum = (tot / n) if n else 0.0
                out.append((ratio >= 0.25, ratio < 0.10 and 70 <= lum <= 145))
        return out

    def _all_defeated(self, im):
        """全页 8 张卡都已压暗（全部带「破」标注）= 本寮已无可击破对手。
        真机终局帧：8 格米白=0.00、平均亮度 89~102。只在进度条满格时才调用，
        战斗中不会走到这里，避免战斗帧被误判成"全灭列表"进而乱点。"""
        cells = self._cells(im, step=6)
        bright = sum(1 for b, _ in cells if b)
        dim = sum(1 for _, d in cells if d)
        return bright == 0 and dim >= 7

    def _is_list(self, im):
        # 战败卡会被整块压暗（米白 0、亮度 95 左右），全部标注后整屏米白比例从 0.16 掉到 0.11，
        # 旧阈值在“只剩最后两三张”时必然漏判 -> 回列表后认不出列表，卡在结算/原地不动。
        cells = self._cells(im)
        bright = sum(1 for b, _ in cells if b)
        dim = sum(1 for _, d in cells if d)
        return bright >= 1 and (bright + dim) >= 6

    def _is_box(self, im):
        # 结算宝箱：检测区红色集中
        px = im.load()
        c = n = 0
        x0, y0, x1, y1 = self.Z_BOX
        for x in range(x0, x1, 4):
            for y in range(y0, y1, 4):
                r, g, b = px[x, y][:3]
                n += 1
                if r > 165 and g < 85 and b < 85 and r - g > 65:
                    c += 1
        return n and c / n >= 0.08

    def _is_reward(self, im):
        # 战后增益/奖励弹窗：中央深色半透明框，暗像素集中（区别于战斗浅色场地/列表米白底）
        px = im.load()
        x0, y0, x1, y1 = self.Z_REWARD
        dark = n = 0
        for x in range(x0, x1, 5):
            for y in range(y0, y1, 5):
                r, g, b = px[x, y][:3]
                n += 1
                if (r + g + b) // 3 < 70:
                    dark += 1
        return n and dark / n >= 0.62

    def _is_ready(self, im):
        # 出战准备页：右下米白大鼓「准备」（准备帧0.472，列表0.035/弹窗0.000）
        if im is None:
            return False
        return self._ratio(im, self.Z_READY, 6,
                           lambda r, g, b: r > 185 and g > 170 and b > 135
                           and r - b > 18 and abs(r - g) < 45) >= 0.25

    def _card_pt(self, idx):
        col = idx % 2
        row = idx // 2
        # 落点收窄到名字中心 ±15，避免随机偏移过大落到卡片边框/空白
        return (random.randint(self.CARD_X[col] - 10, self.CARD_X[col] + 10),
                random.randint(self.CARD_Y[row] - 10, self.CARD_Y[row] + 10))

    def _tagged(self, im, idx):
        # 寮突破：打赢的对手沉到最下方换人，无需标记；仍留在原位、卡片右上方带金橙斜箭头的，
        # 是打过没打过（战败/打不过）的卡，识别跳过。金橙条件排除暗红星星三角与米白底。
        col = idx % 2
        row = idx // 2
        cx = self.CARD_X[col]
        cy = self.CARD_Y[row]
        x0, x1 = cx + 80, cx + 215
        y0, y1 = cy - 72, cy + 15
        px = im.load()
        gold = n = 0
        for x in range(x0, x1, 2):
            for y in range(y0, y1, 2):
                r, g, b = px[x, y][:3]
                n += 1
                if r > 180 and g > 120 and b < 130 and r - b > 70 and r - g < 70:
                    gold += 1
        return n and gold / n >= 0.02

    def _pick(self, im):
        # 从当前序号环形找第一张可打的卡；全不可打返回 -1。
        # 可打 = 亮卡（没被压暗）且没有金橙箭头标注。
        # 压暗卡一律跳过：曾出现全页都攻破后仍反复点压暗卡，点不出弹窗、也不判空，死循环。
        cells = self._cells(im)
        for k in range(self.CARD_N):
            i = (self.cur + k) % self.CARD_N
            if cells[i][0] and not self._tagged(im, i):
                return i
        return -1

    def _attack_settled(self, where, now, quiet=True):
        """进攻确认生效：清掉补点状态；quiet=True 时把短保护期延成战斗静默。"""
        if self.attack_try and not self.attack_ok:
            if self.attack_try > 1:
                self.log(f'{where} -> 进攻已确认（补点 {self.attack_try - 1} 次）')
            self.attack_try = 0
            self.attack_ok = True
            self.attack_pt = None
            if quiet:
                # 静默按"点进攻时刻 + 16s"算，保持与原逻辑同一时间轴；
                # 确认偏晚时至少再保 4s，避免刚判完就解除保护
                self.protect = max(self.attack_at + self.QUIET, now + 4.0)

    def _dump_attack(self, im, x, y):
        """限量保存点进攻前的原始帧，并在图上标出落点，用于复核取点是否压在钮内。"""
        if self.diag_left <= 0 or im is None:
            return
        self.diag_left -= 1
        self.diag_seq += 1
        try:
            d = os.path.join(BASE, '..', '_archive', 'diag')
            os.makedirs(d, exist_ok=True)
            im2 = im.copy()
            dr = ImageDraw.Draw(im2)
            dr.ellipse([x - 8, y - 8, x + 8, y + 8], outline=(255, 0, 0), width=2)
            dr.line([x - 16, y, x + 16, y], fill=(255, 0, 0), width=1)
            dr.line([x, y - 16, x, y + 16], fill=(255, 0, 0), width=1)
            fn = os.path.join(d, f'attack_{self.diag_seq:02d}_{x}_{y}.png')
            im2.save(fn)
            self.log(f'诊断帧已存 attack_{self.diag_seq:02d}_{x}_{y}.png')
        except Exception as e:
            self.log(f'诊断帧保存失败: {e}')

    # ---------------- 主循环 ----------------
    def run(self):
        self.log('结界突破启动：点对手 -> 进攻 -> 等结算 -> 空白回列表')
        while not self.stop.is_set():
            im = self.grab()
            now = time.time()
            if not im:
                self.stop.wait(0.6)
                continue

            # 全页 8 张卡都被压暗（全带破标）= 本寮已无可打对手，直接停。
            # 只在"确实停在列表页、且不在进攻流程中"时才判；识别到之后隔 2 秒再识别一次，
            # 连续 3 次都判空才停（中途任何一次不成立就清零重来）：
            #  - not fighting / 无待确认进攻：战斗转场、加载 CG、结算页一律不参与判定
            #    （22:18 那次误停就是点进攻后第 5 秒被战斗转场帧骗过）
            #  - _list_frame：左侧米色竖条确认还在列表页，弹窗/战斗/结算帧都过不了
            #  - 不再依赖进度条读数：8 格全压暗本身就等价于"全部攻破"，跨账号/UI 也更稳
            if (not self.fighting and not self.attack_try
                    and self._list_frame(im)
                    and self._all_defeated(im)
                    and not (self._is_box(im) or self._is_reward(im) or self._is_ready(im))):
                self.full_frames += 1
                if self.full_frames >= self.STOP_FRAMES:
                    self.log('连续 3 次识别无可击破对手，已停止运行')
                    self.done = True
                    break
                self.stop.wait(self.STOP_GAP)
                continue
            self.full_frames = 0

            if self._is_popup(im):
                # 阵容弹窗 -> 点进攻。点完只锁 ATTACK_GUARD 的短保护期，之后逐帧确认：
                # 仍是同一弹窗 = 点空了，直接补点；认到准备页/战斗/结算才算生效，才锁 16s。
                if (not self.done and now > self.cd
                        and (now > self.protect or self.attack_try)):
                    if now - self.card_at < self.ATTACK_MIN_AGE:
                        # 点卡后弹窗刚弹出，先等入场动画稳定再取点
                        self.stop.wait(0.2)
                        continue
                    x, y = self._attack_pt(im)
                    if (self.attack_pt is not None and now - self.attack_at < 2.0
                            and abs(x - self.attack_pt[0]) + abs(y - self.attack_pt[1]) > self.ATTACK_STABLE):
                        # 连两帧进攻点位跳动过大 = 弹窗还在缩放/滑入，本帧不点，等下一帧
                        self.attack_pt = (x, y)
                        self.stop.wait(0.2)
                        continue
                    self.attack_pt = (x, y)
                    self._dump_attack(im, x, y)
                    if self.attack_try == 0:
                        self.sessions += 1
                        self.log(f'弹窗 -> 点进攻 ({x},{y}) 第 {self.sessions} 场')
                    else:
                        self.attack_fails += 1
                        self.log(f'弹窗仍在 -> 补点进攻 ({x},{y}) 第 {self.sessions} 场（第 {self.attack_try + 1} 次）')
                    self.tap(x, y)
                    self.attack_try += 1
                    self.attack_at = now
                    self.fighting = True
                    self.attack_ok = False
                    self.protect = now + self.ATTACK_GUARD
                    self.cd = now + (self.ATTACK_CONFIRM if self.attack_try <= self.ATTACK_TRIES
                                     else self.ATTACK_SLOW)

            elif self._is_ready(im):
                # 出战准备页：进攻已确认生效，此刻才锁 16s 战斗静默
                self._attack_settled('出战准备页', now)
                if now > self.cd:
                    x, y = self._pt(self.Z_READY_PT)
                    self.tap(x, y)
                    self.cd = now + 1.2
                    self.log('出战准备页 -> 点准备开战')

            elif now > self.protect and (self._is_box(im) or self._is_reward(im)):
                # 结算/奖励页：必须排在列表判据之前。列表判据改成按卡位判后变宽，
                # 结算页有被当成列表的风险（那就会不点空白、反而去点卡，直接卡住）
                self._attack_settled('结算页', now, quiet=False)
                if now > self.cd:
                    x, y = self._pt(self.Z_BLANK)
                    self.tap(x, y)
                    self.cd = now + 0.8
                    self.log('结算/奖励 -> 点空白继续')

            elif self._is_list(im) and now > self.protect:
                if self.done:
                    break
                if self.attack_try and not self.attack_ok:
                    # 弹窗自己关了却没进战斗：本轮作废，回列表重扫（不锁保护期）
                    self.log('进攻未生效，已退回列表，重新扫描对手')
                    self.attack_try = 0
                    self.attack_pt = None
                just_back = False
                if self.fighting:
                    # 打完回列表：复位；不强制后移，下一轮重新扫描未标注卡
                    # （攻破位置补上来的新人无战败标注，会被自然选中）
                    self.fighting = False
                    self.attack_try = 0
                    self.attack_ok = False
                    self.attack_pt = None
                    self.log('已回列表，重新扫描对手')
                    just_back = True
                elif now - self.card_at > 5:
                    # 上一张超时未弹窗 -> 视为不可打，换下一张
                    self.cur = (self.cur + 1) % self.CARD_N
                    self.log('该卡未弹出进攻窗，换下一张')
                # 翻页动画冷却：上滑换页后等新批次加载完再扫描
                if now < self.page_cd:
                    self.stop.wait(0.6)
                    continue
                # 点卡后 2.5s 内不重复点，等待弹窗动画（刚回列表除外）
                if not just_back and now - self.card_at < 2.5:
                    self.stop.wait(0.6)
                    continue
                nxt = self._pick(im)
                if nxt < 0:
                    # 全页都带「破」标注 = 本寮已无可击破对手
                    # 隔 2 秒再识别，连续 3 次判空才停（2 帧时出现过误判提前停）
                    self.no_target += 1
                    if self.no_target >= self.STOP_FRAMES:
                        self.log('连续 3 次识别无可击破对手，已停止运行')
                        self.done = True
                        break
                    self.stop.wait(self.STOP_GAP)
                    continue
                self.cur = nxt
                self.no_target = 0
                self.page_swipes = 0  # 遇到可打对手，复位翻页计数
                x, y = self._card_pt(self.cur)
                self.tap(x, y)
                self.card_at = now
                self.attack_try = 0    # 新一张卡，重置进攻确认状态
                self.attack_ok = False
                self.attack_pt = None
                self.log(f'列表 -> 点对手 ({x},{y})')
                # 点卡后先等 0.5s，让弹窗入场动画走完，下一帧再决定点进攻
                self.stop.wait(self.ATTACK_MIN_AGE)
                continue

            elif now > self.protect:
                # 战斗 / CG / 队伍面板 / 失败页（不细分）：未知帧静默等待，避免反复点空白空转
                if self.attack_try and not self.attack_ok and now - self.attack_at >= self.ATTACK_GUARD:
                    # 弹窗已消失、又不是列表/准备页/结算 -> 已经进战斗了
                    self._attack_settled('战斗画面', now)

            if self.max_rounds > 0 and self.sessions >= self.max_rounds:
                self.done = True

            # 刚点过进攻、还没确认生效：下一帧要晚于补点间隔，避免转场中途再点
            if self.attack_try and not self.attack_ok:
                self.stop.wait(self.ATTACK_CONFIRM)
            else:
                self.stop.wait(0.6)


# ----------------------------------------------------------------------------
# 个人结界突破引擎（复用寮突破弹窗/进攻/结算/奖励识别与点击；3列×3行=9人九宫格）
# 流程：列表点对手卡 -> 阵容弹窗点「进攻」-> 等自动战斗结算 -> 点空白回列表换下一张；
# 已带「破」纸标或金红箭头标注的对手自动跳过；本页无可打对手即停止，不做翻页。
# 1920x1080 个人突破列表实测标定 2026-11-29。
class PersonalJiejieEngine(JiejieEngine):
    CARD_X = [300, 647, 993]   # 三列卡片名字右半部落点
    CARD_Y = [205, 380, 528]    # 三行卡片中心（720p 真机两服帧复核：行2/行3 原偏上约50px）
    CARD_N = 9
    Z_ATTACK = (703, 517)      # 个人弹窗「进攻」钮圆心（真机 5574 标定：按钮主体中心）
    Z_BLANK = (573, 300, 707, 400)  # 结算/奖励弹窗中部安全推进区（避开掉落卡与达摩罐）
    Z_REFRESH = (1031, 593)     # 列表右下角橙色「刷新」钮圆心（真机标定）
    Z_CONFIRM = (756, 423)     # 刷新确认框「确定」钮圆心（真机标定）
    MAX_REFRESH = 5              # 连续刷新上限：超过仍无可打对手则停止，防空刷死循环
    Z_TICKET = (1137, 19, 1220, 43)   # 右上角突破券计数区「n/30」（真机标定）
    SLASH_X = 1180              # 计数区斜杠分界 x：左侧为分子，右侧为分母
    Z_PREVIEW = (467, 187, 813, 533)  # 阶段宝箱「奖励预览」卷轴主体区（真机标定）
    Z_PREVIEW_CLOSE = (640, 147)       # 卷轴外上方遮罩关闭落点（卷轴内点空白无法关闭）
    Z_READY = (1080, 540, 1220, 680)      # 出战准备页右下「准备」鼓面检测区（准备帧0.465，列表/战斗≤0.12）
    Z_READY_PT = (1120, 560, 1210, 650)   # 准备鼓点击区（鼓中心约1165,605）

    # ---- 导航链路（720p 真机帧标定 2026-11-30）：庭院 -> 探索 -> 结界突破列表 -> 个人 ----
    Z_GOTO_EXPLORE   = (752, 267)      # 庭院「探索」灯笼圆心（13真机实测 740,260，落点安全）
    Z_EXPLORE_JJ     = (280, 650)      # 探索地图底部「结界突破」入口圆心（13真机实测；14服横排顺序不同，旧标定 430,640）
    Z_TAB_PERSONAL   = (1215, 326)      # 列表右侧「个人」钮圆心
    Z_TAB_RYOU       = (1215, 482)      # 列表右侧「阴阳寮」钮圆心（备用）
    Z_PERSONAL_TAB_ROI = (1180, 255, 1250, 395)  # 个人钮高亮检测区
    NAV_MAX_LOOP = 14                   # 导航最大轮次（防死循环）

    def __init__(self, adb_path, device, max_rounds, log_cb, stop_event):
        super().__init__(adb_path, device, max_rounds, log_cb, stop_event)
        # 数字「0」模板（refs_结界/tpl_zero.png，真机 5574 裁取）；券耗尽时分子单字符匹配
        self._zero_tpl = None
        if _CV2:
            zp = os.path.join(BASE, 'refs_结界', 'tpl_zero.png')
            if os.path.exists(zp):
                try:
                    self._zero_tpl = np.array(Image.open(zp).convert('L'))
                except Exception:
                    self._zero_tpl = None

    # ---------------- 导航页面识别 ----------------
    def _ticket_white(self, im):
        # 右上角突破券「n/30」白笔画占比：列表页有白字，庭院/探索为 0
        if im is None:
            return 0.0
        px = im.load(); x0, y0, x1, y1 = self.Z_TICKET
        c = n = 0
        for x in range(x0, x1):
            for y in range(y0, y1):
                r, g, b = px[x, y][:3]; n += 1
                if r > 200 and g > 200 and b > 200:
                    c += 1
        return c / n if n else 0.0

    def _personal_orange(self, im):
        # 右侧「个人」钮橙棕高亮占比；个人态 ≥0.06，寮态/庭院接近 0
        if im is None:
            return 0.0
        px = im.load(); x0, y0, x1, y1 = self.Z_PERSONAL_TAB_ROI
        c = n = 0
        for x in range(x0, x1, 2):
            for y in range(y0, y1, 2):
                r, g, b = px[x, y][:3]; n += 1
                if r > 150 and 85 < g < 150 and b < 105 and r - b > 55:
                    c += 1
        return c / n if n else 0.0

    def _list_white_ratio(self, im):
        # 列表卡片米白底占比（数值供导航判暗帧/亮帧；达标阈值见 _is_list）
        if im is None:
            return 0.0
        px = im.load(); c = n = 0
        for x in range(427, 1080, 4):
            for y in range(153, 613, 4):
                r, g, b = px[x, y][:3]; n += 1
                if r > 212 and g > 200 and b > 172 and r - b > 18:
                    c += 1
        return c / n if n else 0.0

    def navigate_to_list(self):
        # 庭院 -> 探索 -> 结界突破列表 -> 个人；到达个人态返回 True
        self.log('导航：庭院 -> 探索 -> 结界突破 -> 个人')
        for _ in range(self.NAV_MAX_LOOP):
            if self.stop.is_set():
                return False
            im = self.grab()
            if im is None:
                self.stop.wait(1.0)
                continue
            ticket = self._ticket_white(im)
            personal = self._personal_orange(im)
            if ticket >= 0.02:
                if personal >= 0.06:
                    self.log('已进入个人突破列表')
                    return True
                self.tap(*self.Z_TAB_PERSONAL)
                self.log('列表寮态 -> 切「个人」')
                self.stop.wait(2.0)
                continue
            if self._list_white_ratio(im) < 0.08:
                # 探索地图（暗帧/浅山景）-> 点结界突破入口（实测探索0.031、庭院0.183、列表0.284）
                self.tap(*self.Z_EXPLORE_JJ)
                self.log('探索地图 -> 点结界突破入口')
                self.stop.wait(2.5)
                continue
            # 其余视为庭院 -> 点探索灯笼
            self.tap(*self.Z_GOTO_EXPLORE)
            self.log('庭院 -> 点探索灯笼')
            self.stop.wait(2.5)
        self.log('导航超时：未能进入个人突破列表')
        return False

    def _ticket_empty(self, im):
        # 右上角突破券「n/30」：分子为 0 即券耗尽。无 OCR，二值化白笔画按连通域切分，
        # 斜杠左侧仅一个字符且与「0」模板匹配达标才算 0；两位数或识别失败一律不误停。
        if im is None or self._zero_tpl is None or not _CV2:
            return False
        arr = np.array(im.convert('L'))
        x0, y0, x1, y1 = self.Z_TICKET
        roi = arr[y0:y1, x0:x1]
        mask = cv2.inRange(roi, np.array([190]), np.array([255]))
        n, lab, stats, cent = cv2.connectedComponentsWithStats(mask)
        chars = []
        for i in range(1, n):
            x, y, w, h, a = stats[i]
            if a >= 8 and h >= 12:      # 滤除斜杠碎点与噪点
                chars.append((x, y, w, h))
        mol = [c for c in chars if c[0] + c[2] / 2 < (self.SLASH_X - x0)]
        if len(mol) != 1:
            return False
        x, y, w, h = mol[0]
        ch = roi[y:y + h, x:x + w]
        th, tw = self._zero_tpl.shape
        ch = cv2.resize(ch, (tw, th))
        r = cv2.matchTemplate(ch, self._zero_tpl, cv2.TM_CCOEFF_NORMED)
        return float(r.max()) >= 0.80

    def _is_preview(self, im):
        # 阶段宝箱「奖励预览」卷轴：中央大块米色（预览帧实测 ROI 占比 0.749）。
        # 列表卡片偏灰、阵容/结算背景压暗，整段占比到不了 0.5，不会误判。
        if im is None:
            return False
        px = im.load()
        x0, y0, x1, y1 = self.Z_PREVIEW
        c = n = 0
        for x in range(x0, x1, 4):
            for y in range(y0, y1, 4):
                r, g, b = px[x, y][:3]
                n += 1
                if r > 190 and g > 168 and b > 140 and r - b > 25:
                    c += 1
        return n and c / n >= 0.65

    def _is_ready(self, im):
        # 出战准备页：右下米白大鼓「准备」（准备帧0.465，列表/战斗/结算帧≤0.12）
        if im is None:
            return False
        return self._ratio(im, self.Z_READY, 6,
                           lambda r, g, b: r > 185 and g > 170 and b > 135
                           and r - b > 18 and abs(r - g) < 45) >= 0.25

    def _is_popup(self, im):
        # 弹窗进攻钮随被点卡片列浮动（中部 x≈957~1055，右列 x≈1563），无法靠 x 区间
        # 排除列表右下「刷新」钮。判据：存在进攻橙块，且列表背景已被遮罩压暗（非列表帧）。
        # 战斗/奖励帧无橙块，落到兜底分支处理。
        if self._fire_blocks(im) and not self._is_list(im):
            return True
        return False

    def _is_confirm(self, im):
        # 刷新确认框：左侧红色「取消」钮 + 右侧橙色「确定」钮并排
        # （实测确认框红 688 / 橙 4215，列表帧 0/0，分界清晰）
        px = im.load()
        red = orange = 0
        for x in range(427, 620, 2):
            for y in range(393, 460, 2):
                r, g, b = px[x, y][:3]
                if r > 165 and g < 95 and b < 95 and r - g > 55:
                    red += 1
        for x in range(667, 853, 2):
            for y in range(393, 460, 2):
                r, g, b = px[x, y][:3]
                if r > 190 and 100 < g < 185 and b < 105 and r - b > 85:
                    orange += 1
        return red >= 100 and orange >= 500

    def _is_list(self, im):
        # 个人列表卡片偏灰，实测米白占比 0.108（父类寮突破 0.264），阈值下调到 0.07；
        # 弹窗≤0.034、奖励≤0.002，余量充足不误判。
        px = im.load()
        c = n = 0
        for x in range(427, 1080, 4):
            for y in range(153, 613, 4):
                r, g, b = px[x, y][:3]
                n += 1
                if r > 212 and g > 200 and b > 172 and r - b > 18:
                    c += 1
        return n and c / n >= 0.07

    def _attack_pt(self, im=None):
        # 个人弹窗进攻钮随卡片行上下浮动（实测主体 y 775~964），实时扫橙块：
        # x 取块中心，y 取块内橙点中位数（避开按钮上描边把峰值行拉偏）。找不到回退标定圆心。
        if im is None:
            im = self.grab()
        if im is None:
            x, y = self.Z_ATTACK
            return x + random.randint(-12, 12), y + random.randint(-8, 8)
        px = im.load()
        bx0, by0, bx1, by1 = self.Z_FIRE_BAND
        cols = [x for x in range(bx0, bx1, 2)
                if sum(1 for y in range(by0, by1, 4) if self._orange(*px[x, y][:3])) >= 3]
        if not cols:
            x, y = self.Z_ATTACK
            return x + random.randint(-12, 12), y + random.randint(-8, 8)
        segs, cur = [], [cols[0]]
        for x in cols[1:]:
            if x - cur[-1] <= 16:
                cur.append(x)
            else:
                segs.append(cur); cur = [x]
        segs.append(cur)
        seg = max(segs, key=lambda s: s[-1] - s[0])
        xc = (seg[0] + seg[-1]) // 2
        ys = [y for x in seg for y in range(by0, by1, 2) if self._orange(*px[x, y][:3])]
        yc = sorted(ys)[len(ys) // 2] if ys else self.Z_ATTACK[1]
        return xc + random.randint(-10, 10), yc + random.randint(-6, 6)

    def _card_pt(self, idx):
        # 三列三行（父类为两列四行）
        col = idx % 3
        row = idx // 3
        return (random.randint(self.CARD_X[col] - 10, self.CARD_X[col] + 10),
                random.randint(self.CARD_Y[row] - 10, self.CARD_Y[row] + 10))

    def _tagged(self, im, idx):
        # 战败/不可打标注检测（三列三行索引）：已破以红"破"纸为准。
        # 导向金箭头+红羽箭是可挑战提示，金色三角会被 gold 通道误判，故只认红纸。
        col = idx % 3
        row = idx // 3
        cx = self.CARD_X[col]
        cy = self.CARD_Y[row]
        x0, x1 = cx + 80, cx + 187
        y0, y1 = cy - 70, cy - 10
        px = im.load()
        red = n = 0
        for x in range(x0, x1, 2):
            for y in range(y0, y1, 2):
                r, g, b = px[x, y][:3]
                n += 1
                if r > 100 and g < 70 and b < 80 and r - g > 50:
                    red += 1
        return n and red / n >= 0.02

    def run(self):
        if not self.navigate_to_list():
            return
        self.log('个人结界突破启动：点对手 -> 进攻 -> 等结算 -> 空白回列表换下一张')
        while not self.stop.is_set():
            im = self.grab()
            now = time.time()
            if not im:
                self.stop.wait(0.6)
                continue

            if self._ticket_empty(im):
                self.log('突破券已耗尽（0/30），停止运行')
                self.done = True
                break

            if self._is_confirm(im):
                # 刷新确认框 -> 点「确定」真正换一批
                if now > self.cd:
                    self.tap(*self.Z_CONFIRM)
                    self.cd = now + 1.0
                    self.log('刷新确认框 -> 点确定')

            elif self._is_popup(im):
                # 阵容弹窗 -> 点进攻（冷却/保护期内不重复点）
                if now > self.cd and now > self.protect and not self.done:
                    x, y = self._attack_pt(im)
                    self.tap(x, y)
                    self.sessions += 1
                    self.fighting = True
                    self.protect = now + 20
                    self.cd = now + 1.5
                    self.log(f'弹窗 -> 点进攻 ({x},{y}) 第 {self.sessions} 场')

            elif self._is_ready(im):
                # 出战准备页 -> 点右下准备鼓开战（不套 protect，进攻后下一阶段）
                if now > self.cd:
                    x, y = self._pt(self.Z_READY_PT)
                    self.tap(x, y)
                    self.cd = now + 1.2
                    self.log('出战准备页 -> 点准备开战')

            elif self._is_preview(im):
                # 阶段宝箱奖励预览卷轴：卷轴内点空白关不掉，点卷轴外遮罩关闭
                if now > self.cd:
                    x, y = self.Z_PREVIEW_CLOSE
                    self.tap(x + random.randint(-20, 20), y + random.randint(-10, 10))
                    self.cd = now + 1.0
                    self.log('宝箱奖励预览 -> 点遮罩关闭')

            elif self._is_list(im) and now > self.protect:
                if self.done:
                    break
                just_back = False
                if self.fighting:
                    self.fighting = False
                    self.log('已回列表，重新扫描对手')
                    just_back = True
                elif now - self.card_at > 5:
                    self.cur = (self.cur + 1) % self.CARD_N
                    self.log('该卡未弹出进攻窗，换下一张')
                if now < self.page_cd:
                    self.stop.wait(0.6)
                    continue
                if not just_back and now - self.card_at < 2.5:
                    self.stop.wait(0.6)
                    continue
                nxt = self._pick(im)
                if nxt < 0:
                    # 本页全部击败 / 无可打对手 -> 点右下角橙色刷新钮换一批；
                    # 连续刷新超上限仍无可打对手才停止，防空刷死循环。
                    if self.page_swipes < self.MAX_REFRESH:
                        self.tap(*self.Z_REFRESH)
                        self.page_swipes += 1
                        self.page_cd = now + 2.5
                        self.log(f'本页无可打对手，点刷新换一批（连续第 {self.page_swipes} 次刷新）')
                    else:
                        self.log('多次刷新后仍无可打对手，停止')
                        self.done = True
                    continue
                self.cur = nxt
                self.page_swipes = 0  # 遇到可打对手，复位刷新计数
                x, y = self._card_pt(self.cur)
                self.tap(x, y)
                self.card_at = now
                self.log(f'列表 -> 点对手 ({x},{y})')

            elif now > self.protect:
                # 战斗 / CG / 结算 / 掉落奖励 / 阶段宝箱：
                # 个人阶段宝箱与掉落物叠在半透明列表上，颜色识别不稳；保护期后
                # 凡既非列表、也非阵容弹窗的帧，一律视为结算/奖励页，点右下空白推进。
                if now > self.cd:
                    x, y = self._pt(self.Z_BLANK)
                    self.tap(x, y)
                    self.cd = now + 0.8
                    self.log('结算/奖励/宝箱 -> 点右下空白继续')

            if self.max_rounds > 0 and self.sessions >= self.max_rounds:
                self.done = True

            self.stop.wait(0.6)


# ----------------------------------------------------------------------------
# 御灵挂机引擎（简化状态机）
# 准备页认"挑战" -> 区内随机点 -> 进入战斗空置10秒 -> 每1.5秒抓帧
# 认到红宝箱(弹出:胜利红鼓 / 打开:红宝箱盆) -> 空白等1秒点一次、再等1秒点一次
# -> 直到认回准备页继续点挑战；按场次停。无需点出战准备鼓，进战斗自动开打。
# 坐标基于本地 emulator-5572 实测标定（2026-11-23）
class YulingEngine(KeilingEngine):
    Z_TAP   = (1060, 577, 1163, 683)   # 挑战按钮菱形面点击区（区内随机落点）
    Z_PREP  = (1067, 587, 1143, 677)   # 准备页米白面检测区（实测480，阈值150）
    Z_WIN   = (373, 120, 560, 280)      # 结算"弹出"：中央上方胜利红鼓（实测898）
    Z_BOX   = (507, 373, 787, 600)     # 结算"打开"：中央下方红宝箱盆（实测1794）
    Z_BLANK = (600, 467, 680, 547)     # 结算页空白点击区（避开宝箱/鼓）

    def __init__(self, adb_path, device, max_rounds, log_cb, stop_event):
        super().__init__(adb_path, device, max_rounds, log_cb, stop_event)
        self.sessions = 0
        self.fight_at = 0      # 上次点挑战时刻，其后空置10秒
        self.settle_cd = 0     # 结算点击冷却，防重复点

    # ---------- 识别 ----------
    def _hit_prep(self, im):
        hit = self._hit(im, *self.Z_PREP, 4,
                        lambda r, g, b: r > 200 and g > 188 and b > 158
                        and abs(r - g) < 30 and r - b > 22)
        return hit >= 150

    def _hit_win(self, im):
        # 弹出形态：胜利红鼓
        hit = self._hit(im, *self.Z_WIN, 3,
                        lambda r, g, b: r > 150 and g < 95 and b < 95 and r - g > 55)
        return hit >= 200

    def _hit_box(self, im):
        # 打开形态：红宝箱盆
        hit = self._hit(im, *self.Z_BOX, 3,
                        lambda r, g, b: r > 150 and g < 95 and b < 95 and r - g > 55)
        return hit >= 400

    def run(self):
        while not self.stop.is_set():
            im = self.grab()
            now = time.time()
            if im:
                if now - self.fight_at < 10:
                    # 点挑战后空置10秒，不识别不点
                    pass
                elif self._hit_prep(im):
                    # 准备页 -> 挑战区内随机点
                    x, y = self._pt(self.Z_TAP)
                    self.tap(x, y)
                    self.sessions += 1
                    self.fight_at = now
                    self.log(f'准备页 -> 点挑战 ({x},{y}) 第 {self.sessions} 场')
                    if self.max_rounds > 0 and self.sessions >= self.max_rounds:
                        self.log(f'已达目标 {self.max_rounds} 场，自动停止')
                        break
                elif now > self.settle_cd and (self._hit_win(im) or self._hit_box(im)):
                    # 结算宝箱 -> 空白等1秒点一次，再等1秒点一次
                    time.sleep(1)
                    x, y = self._pt(self.Z_BLANK)
                    self.tap(x, y)
                    time.sleep(1)
                    x, y = self._pt(self.Z_BLANK)
                    self.tap(x, y)
                    self.settle_cd = now + 3
                    self.log('结算宝箱 -> 空白点两次继续')
            self.stop.wait(1.5)


# ----------------------------------------------------------------------------
# 御魂挂机引擎：单人 / 本机双人 / 本机三人（队长·队员）
# 单人：准备页点挑战 -> 战斗空置10秒 -> 结算(胜利鼓/红宝箱)点空白两次 -> 回准备页循环
# 队长：房间等队友就位(挑战钮转暖金)再点挑战；主动邀请/重邀补缺/战后再邀均已冷藏，脚本不主动拉人
# 队员：待命自动接受邀请，进房等队长开战；房间销毁/队长跑路/超时则退房兜底；结算点空白推进
# 坐标 1920x1080
class YuhunEngine(KeilingEngine):
    # 挑战 / 就位 / 结算（已真机标定）
    Z_TAP       = (1173, 600, 1257, 673)   # 右下「挑战」按钮菱形内缩安全点击区（中心约1822,955）
    Z_TAP_CHK   = (1133, 593, 1253, 693)   # 挑战按钮金色检测区（判定亮起）
    Z_FIGHT     = (967, 600, 1267, 713)   # 战斗中：右下技能栏三头圆+青蓝火焰（战斗0.059/非战斗0）
    Z_SOLO_PREP = (1067, 587, 1143, 677)   # 单人副本准备页米白面（沿用御灵同款 UI）
    Z_YH_PREP    = (1080, 540, 1220, 680)  # 御魂出战准备页米白鼓检测区（就绪0.472/选层0.267/加载中0）
    Z_YH_PREP_PT = (1120, 560, 1210, 650)  # 准备鼓点击区（鼓中心约1175,620）
    Z_SLOT      = (530, 190, 790, 600)     # 中央队友位（立绘米黄面 -> 队友已进队）
    Z_WIN       = (360, 110, 760, 370)     # 结算「弹出」：中央上方胜利红鼓
    Z_BOX       = (507, 400, 800, 633)     # 结算「打开」：中央下方红宝箱盆
    Z_BLANK     = (1252, 100, 1277, 507)    # 结算页最右边缘空白（避开奖励格/详情卡/红宝箱）

    # 组队房间空位+（1080p 实况标定 2026-11-28 联调复核）
    Z_PLUS_MID   = (600, 213, 707, 287)    # 中间空位+ 中心(980,375) 实况圆心(980,370)
    Z_PLUS_RIGHT = (1007, 213, 1113, 287)   # 右侧空位+ 中心(1590,375) 实况圆心(1590,370)
    # 邀请列表弹窗
    Z_POP_PANEL  = (333, 100, 933, 587)    # 弹窗浅色面板
    Z_PICK       = (453, 193, 600, 260)      # 首卡右侧文字区（避开头像/等级牌；后期 OCR 按名选卡）
    Z_PICK_NAME  = (453, 193, 600, 260)      # 卡片名字区（后期 OCR 按名选卡用）
    Z_INVITE     = (720, 540, 833, 600)    # 邀请钮 中心(1160,855) 实况复核
    Z_CANCEL     = (373, 547, 513, 600)      # 取消钮 中心(665,860)
    Z_TAB_RECENT = (440, 80, 520, 133)      # 「最近」tab 落点 中心(720,160) 实况复核
    # 队员邀请横幅（1080p 实况标定；绿勾本体质心 213,367）
    Z_ACCEPT         = (123, 223, 170, 267)  # 绿勾接受本体 中心(213,367)
    Z_AUTO_ACCEPT    = (203, 220, 267, 290)  # 默认自动接受钮(齿轮+绿勾图标) 圆心(353,382) 二邀横幅出现
    Z_REJECT         = (37, 230, 100, 277)   # 红叉拒绝（后期标定，本期不点）
    # 战后「是否邀请队友继续战斗」确认框（1080p 实况标定）
    Z_CONFIRM     = (717, 413, 867, 473)  # 确定钮 中心(1187,665)
    Z_DEFAULT_CHK = (550, 340, 593, 373)    # 默认邀请队友：棕褐圆圈中心(855,535)
    Z_CANCEL_CFM  = (433, 413, 617, 473)    # 取消钮 中心(787,665)（本期不点）
    Z_CFM_PANEL   = (400, 217, 880, 500)   # 确认框米白面板

    WAIT_REINVITE = 30    # 队长等队友超时（秒）-> 重邀
    REINVITE_CD  = 20    # 重邀冷却（秒）
    WAIT_MEMBER  = 180   # 队员等待队长超时（秒）-> 退房兜底

    ROLE_NAMES = {'solo': '单人', 'captain': '队长', 'member': '队员'}

    def tap(self, x, y):
        # 御魂按钮/小热区实测：input swipe 同点按压偶发不被识别，改用纯 input tap（重试3次）
        for _ in range(3):
            if self._adb(['shell', 'input', 'tap', str(x), str(y)]):
                return

    def __init__(self, adb_path, device, max_rounds, log_cb, stop_event,
                 role='solo', tag='', team_size=1, friend_names=None, layer=0):
        super().__init__(adb_path, device, max_rounds, log_cb, stop_event)
        self.role = role            # solo / captain / member
        self.tag = tag             # 实例标签，日志前缀
        self.team_size = team_size  # 队伍人数（1=单人, 2=双人, 3=三人）
        self.friend_names = friend_names or []  # 队友游戏名（后期 OCR 选卡用）
        self.layer = layer          # 层数（仅队长掉线重登选层预留）
        self.sessions = 0
        self.fight_at = 0           # 上次点挑战时刻，其后空置10秒
        self.settle_cd = 0          # 结算点击冷却，防重复点
        self.advanced = False       # 本场结算已推进，等待回到准备页/房间
        # 挑战状态锁：点挑战后等待进入战斗，锁内不重复点挑战、不重复计数
        self.challenging = False
        self.challenge_at = 0.0
        self.prep_done = False      # 本场准备鼓是否已点（锁内也允许点鼓，去重防连点）
        # 队长邀请状态机
        self.wait_since = None      # 进房/上次邀请时刻
        self.invite_step = 0        # 邀请弹窗内步骤 0/1/2
        self.invite_slot = 0        # 三人房空位槽位计数（0=中, 1=右）
        self.invite_sent = False     # 是否已主动打开过邀请列表
        self.reinvite_cd = 0        # 重邀冷却截止时刻
        # 队员等待状态
        self.member_wait_since = None

    # ---------- 日志（带实例前缀） ----------
    def _log(self, msg):
        self.log(f'[{self.tag}] {msg}' if self.tag else msg)

    # ---------- 识别 ----------
    def _h_solo_prep(self, im):
        # 单人御魂选层页：右下「挑战」木牌深棕面
        # 实测选层页 brown=0.113；战斗0.018/奖励0.001/队员0.005/庭院0.057
        # 排除就绪出战准备页：其米白鼓面 ≥0.35（0.472），选层页仅 0.267
        milky = self._ratio(im, self.Z_YH_PREP, 6,
                            lambda r, g, b: r > 185 and g > 170 and b > 135
                            and r - b > 18 and abs(r - g) < 45)
        if milky >= 0.35:
            return False
        return self._ratio(im, self.Z_TAP, 2,
                           lambda r, g, b: 90 < r < 190 and 55 < g < 140
                           and b < 95 and r > b + 40) >= 0.08

    def _h_yh_prep(self, im):
        # 御魂出战准备页：右下米白大鼓「准备」（就绪0.472；选层页0.267/加载中0/战斗0/结算0）
        return self._ratio(im, self.Z_YH_PREP, 6,
                           lambda r, g, b: r > 185 and g > 170 and b > 135
                           and r - b > 18 and abs(r - g) < 45) >= 0.35

    def _h_captain_ready(self, im):
        # 队列已就位：挑战按钮由灰暗转暖金（暖金书法字/金边）
        # 实测队长就位帧 gold暖=0.208；队员待命帧=0.016；阈值 0.06 可区分
        gold = self._ratio(im, self.Z_TAP_CHK, 4,
                           lambda r, g, b: r > 160 and g > 110
                           and b < 140 and r >= g and g >= b and r - b > 40)
        return gold >= 0.06

    def _h_win(self, im):
        # 实测：胜利页 0.094，奖励页 0.007，庭院 0.001
        return self._ratio(im, self.Z_WIN, 4,
                           lambda r, g, b: r > 150 and g < 95
                           and b < 95 and r - g > 55) >= 0.05

    def _h_box(self, im):
        # 实测：奖励页 0.105，胜利页 0.011，庭院 0.011
        return self._ratio(im, self.Z_BOX, 4,
                           lambda r, g, b: r > 150 and g < 95
                           and b < 95 and r - g > 55) >= 0.05

    def _h_settle(self, im):
        return self._h_win(im) or self._h_box(im)

    def _h_in_fight(self, im):
        # 战斗中识别：右下技能栏三头圆顶部青蓝火焰（战斗帧0.059，准备/房间/邀请帧均为0）
        blue = self._ratio(im, self.Z_FIGHT, 3,
                           lambda r, g, b: b > 150 and g > 130 and r < 120 and b >= g)
        return blue >= 0.02

    def _h_invite_pop(self, im):
        # 邀请弹窗：米白大面板浅色占比；实测弹窗 0.60，房间帧 0.008~0.069
        return self._ratio(im, self.Z_POP_PANEL, 4,
                           lambda r, g, b: r > 200 and g > 190 and b > 170
                           and abs(r - g) < 30 and abs(g - b) < 35) >= 0.25

    def _h_in_room(self, im):
        # 组队房间内：中央队友位立绘米黄面（区分房间 / 庭院 / 战斗）
        return self._ratio(im, self.Z_SLOT, 4,
                           lambda r, g, b: r > 195 and g > 175
                           and b > 140 and r - b > 25 and abs(r - g) < 45) >= 0.06

    def _h_accept_pop(self, im):
        # 队员邀请横幅：接受钮绿勾本体绿色像素占比（1080p 实况标定，实心态绿勾）
        return self._ratio(im, self.Z_ACCEPT, 2,
                           lambda r, g, b: g > 130 and r < 120 and b < 120
                           and g - r > 30) >= 0.15

    def _green_centroid(self, im, z, step=2):
        """返回绿勾绿色像素质心 (x,y)，落本体中心避免点外圈灰边；不足返回 None"""
        px = im.load()
        w, h = im.size
        x0 = max(0, min(z[0], w - 1)); x1 = max(x0, min(z[2], w))
        y0 = max(0, min(z[1], h - 1)); y1 = max(y0, min(z[3], h))
        sx = sy = c = 0
        for x in range(x0, x1, step):
            for y in range(y0, y1, step):
                r, g, b = px[x, y][:3]
                if g > 130 and r < 120 and b < 120 and g - r > 30:
                    sx += x; sy += y; c += 1
        if c < 6:
            return None
        return sx // c, sy // c

    def _h_confirm_pop(self, im):
        # 战后「是否邀请队友继续战斗」确认框：取消红钮 / 确定金钮颜色命中（庭院明亮帧浅色占比会误判，故不用面板浅色）
        red = self._ratio(im, self.Z_CANCEL_CFM, 3,
                          lambda r, g, b: r > 170 and g < 110 and b < 110 and r - g > 50)
        gold = self._ratio(im, self.Z_CONFIRM, 3,
                           lambda r, g, b: r > 180 and g > 120 and b < 130 and r - b > 50)
        return red >= 0.3 or gold >= 0.3

    def _h_room_dead(self, im):
        # 房间已销毁 / 自己变队长。TODO 真机帧标定庭院·探索·挑战钮标记（占位 False）
        return False

    # ---------- 结算推进：空白等1秒点一次、再等1秒点一次 ----------
    def _advance(self):
        time.sleep(1)
        x, y = self._pt(self.Z_BLANK)
        self.tap(x, y)
        time.sleep(1)
        x, y = self._pt(self.Z_BLANK)
        self.tap(x, y)

    # ---------- [冷藏] 队长：点空位+ 打开邀请列表（已停用，保留备查，不再被调用） ----------
    def _tap_empty_slot(self):
        if self.team_size >= 3:
            z = self.Z_PLUS_MID if self.invite_slot < 1 else self.Z_PLUS_RIGHT
        else:
            z = self.Z_PLUS_MID
        x, y = self._pt(z)
        self.tap(x, y)
        self.invite_slot += 1

    # ---------- [冷藏] 队长：邀请弹窗内步骤机（已停用，保留备查，不再被调用） ----------
    def _captain_invite(self, im, now):
        if self.invite_step == 0:
            # 切到「最近组队」tab，等列表加载
            x, y = self._pt(self.Z_TAB_RECENT)
            self.tap(x, y)
            time.sleep(1)
            self.invite_step = 1
        elif self.invite_step == 1:
            # 点首卡右侧文字区选中；后期接 OCR 按 friend_names 匹配名字定位卡片
            x, y = self._pt(self.Z_PICK)
            self.tap(x, y)
            self.invite_step = 2
        elif self.invite_step == 2:
            # 点邀请确认
            x, y = self._pt(self.Z_INVITE)
            self.tap(x, y)
            self.invite_step = 0
            self.wait_since = now
            self.reinvite_cd = now + self.REINVITE_CD
            self._log('已发出邀请 -> 等待队友进队')

    # ---------- [冷藏] 队长：战后再邀确认框（已停用，保留备查，不再被调用） ----------
    def _handle_after_invite(self, im):
        # 固定坐标：点棕褐圆圈勾「默认邀请队友」-> 点确定。TODO 勾选态模板识别：已勾则跳过勾选框，避免重复点成取消
        self.tap(570, 357)
        time.sleep(0.8)
        self.tap(791, 443)
        self._log('战后再邀弹窗：已勾默认邀请并确定')

    # ---------- 队长主分支 ----------
    def _captain_loop(self, im, now):
        if self._h_in_fight(im):
            return  # 战斗中：不做任何就位/邀请动作
        # 人齐 -> 开战
        # 注：邀请列表选卡、空位重邀补缺、战后再邀勾选均已冷藏；脚本不再主动拉人，
        # 只等队友就位后点挑战开战，打完结算回房再开下一场。
        if self._h_captain_ready(im):
            if not self.challenging:
                x, y = self._pt(self.Z_TAP)
                self.tap(x, y)
                self.sessions += 1
                self.fight_at = now
                self.challenging = True
                self.challenge_at = now
                self._log(f'队友就位 -> 点挑战 ({x},{y}) 第 {self.sessions} 场')
            return

    # ---------- 队员：接受邀请 ----------
    def _member_accept(self, im):
        # 横幅约 10 秒过期；优先点绿勾绿色质心（本体中心，避开外圈灰边防穿透宅邸菜单），取不到回退固定点
        pt = self._green_centroid(im, self.Z_ACCEPT) or (142, 245)
        self.tap(pt[0], pt[1])
        self._log(f'已接受邀请 -> 点({pt[0]},{pt[1]}) 等待队长开战')

    # ---------- 退房兜底 ----------
    def _leave_room(self):
        self._adb(['shell', 'input', 'keyevent', '4'])
        time.sleep(1)
        self._log('已退出组队房间')

    # ---------- 队员主分支 ----------
    def _member_loop(self, im, now):
        if self._h_in_fight(im):
            return  # 战斗中：不做等待/退房兜底动作
        if self._h_accept_pop(im):
            self._member_accept(im)
            return
        if self._h_in_room(im):
            if self.member_wait_since is None:
                self.member_wait_since = now
            if self._h_room_dead(im) or now - self.member_wait_since > self.WAIT_MEMBER:
                self._leave_room()
                self.member_wait_since = None
        else:
            self.member_wait_since = None

    # ---------- 主循环 ----------
    def run(self):
        role_txt = self.ROLE_NAMES.get(self.role, self.role)
        self._log(f'御魂 {role_txt} 启动，目标 {self.max_rounds or "无限"} 场')
        while not self.stop.is_set():
            im = self.grab()
            now = time.time()
            if im:
                # 挑战锁复位：已出结算=本场打完解锁；战斗中保持锁；仅长时间既无结算也无战斗特征才兜底解锁
                if self.challenging:
                    if self._h_settle(im):
                        self.challenging = False
                        self.prep_done = False
                    elif self._h_in_fight(im):
                        pass  # 已进入战斗，保持锁等待结算，不重复点、不重邀
                    elif now - self.challenge_at > 60:
                        self.challenging = False
                        self.prep_done = False
                        self._log('本次挑战长时间未进战斗，解锁重试')
                if now - self.fight_at < 10:
                    # 点挑战后空置10秒，不识别不点
                    pass
                elif now > self.settle_cd and self._h_settle(im):
                    if not self.advanced:
                        self._advance()
                        self.advanced = True
                        self._log('结算 -> 点空白两次继续')
                    else:
                        x, y = self._pt(self.Z_BLANK)
                        self.tap(x, y)
                        self._log('结算页未退 -> 补点空白')
                    self.settle_cd = now + 3
                elif self.advanced:
                    # 结算已推进，等待回到准备页/房间再复位
                    if self._h_solo_prep(im) or self._h_yh_prep(im) or self._h_captain_ready(im) or self._h_in_room(im):
                        self.advanced = False
                        if self.role != 'member' and self.max_rounds > 0 \
                                and self.sessions >= self.max_rounds:
                            self._log(f'已达目标 {self.max_rounds} 场，自动停止')
                            break
                elif self.role == 'solo':
                    if self._h_yh_prep(im):
                        # 出战准备页 -> 点准备鼓开战（同一场，不重复计场次；锁内允许点，prep_done 去重）
                        if not self.prep_done:
                            x, y = self._pt(self.Z_YH_PREP_PT)
                            self.tap(x, y)
                            self.fight_at = now
                            self.challenging = True
                            self.challenge_at = now
                            self.prep_done = True
                            self._log(f'准备页 -> 点准备鼓开战 ({x},{y})')
                    elif self._h_solo_prep(im):
                        # 选层页 -> 点挑战发起本场
                        if not self.challenging:
                            x, y = self._pt(self.Z_TAP)
                            self.tap(x, y)
                            self.sessions += 1
                            self.fight_at = now
                            self.challenging = True
                            self.challenge_at = now
                            self.prep_done = False
                            self._log(f'选层页 -> 点挑战 ({x},{y}) 第 {self.sessions} 场')
                elif self.role == 'captain':
                    self._captain_loop(im, now)
                elif self.role == 'member':
                    self._member_loop(im, now)
            self.stop.wait(1.5)



# ----------------------------------------------------------------------------
# 契灵组队（协战队伍）双人挂机引擎
# 链路（1280x720 实机标定 2026-12-05）：
#   队长 地图页点镇墓兽 -> 求援 -> 创建队伍 -> 房间点+选好友邀请 -> 挑战
#        -> 准备页点准备 -> 战斗 -> 结算。
#   结算：失败屏「放弃结契」（点空白无效）/ 成功走奖励页点继续；
#        结束后回地图页弹「是否邀请队友继续进行战斗」-> 点确定 -> 队员自动进房，
#        若房间仍空则点+补邀请 -> 回房间循环；结契成功时队伍解散、回到结契页，
#        本引擎自动重走求援->建队->邀请。
#   队员 收到邀请横幅（最多停留 10 秒）-> 点绿勾接受 -> 房间等待 -> 准备页点准备
#        -> 观战 -> 结算退出 -> 回地图页等下一次邀请。
# 识别全部走颜色占比，不引入 OAS 模板图体系。
class _TeamSig:
    """队长 -> 队员 的「结算已收尾」信号（同一进程内两条线程共享）。

    队长一点掉「放弃结契」或走过「成功结契/奖励页」，就把信号置位；
    队员看到信号后把结算页推进提到最高优先级，尽快退出结算、回房等下一次邀请。
    """
    __slots__ = ('evt', 'at', 'rel_at')

    def __init__(self):
        self.evt = threading.Event()
        self.at = 0.0       # 队长结算动作时刻
        self.rel_at = 0.0   # 队员真正退出结算页（回房/横幅）的时刻


class KeilingTeamEngine(YuhunEngine):
    ROLE_NAMES = {'solo': '单人', 'captain': '队长', 'member': '队员'}

    # ---- 识别 ROI（1280x720）----
    K_TANCHA    = (1150, 585, 1245, 680)   # 地图页右下「探查」浅木牌
    K_MAPBAR    = (345, 640, 905, 695)     # 地图页底部「地域/组队/契灵商店」橙字
    K_QIYUAN    = (955, 565, 1078, 692)    # 结契页右下「求援」浅底
    K_ROOMFIGHT = (1135, 575, 1262, 700)   # 房间右下「挑战」金字
    K_ROOMTIMER = (500, 8, 790, 62)        # 房间顶部「x分x秒后自动开始」
    K_PREPEMB   = (608, 5, 674, 68)        # 准备页顶部「组」金圆牌
    K_FAILROI   = (415, 590, 575, 660)     # 失败屏「放弃结契」橙钮
    K_REWBOX    = (500, 400, 800, 640)     # 奖励页中央红宝箱
    K_CREATEBTN = (545, 490, 745, 540)     # 「创建队伍」弹窗金色创建钮
    K_CFMRED    = (443, 408, 613, 468)     # 「是否邀请队友」弹窗取消红钮
    K_CFM_RADIO = (548, 352, 566, 370)     # 「默认邀请队友」圆点（勾选后内部出现白勾）
    K_SUCCTITLE = (130, 120, 210, 330)     # 结契成功页左侧竖排「镇墓兽」金色标题带
    K_SUCCART   = (100, 140, 420, 480)     # 结契成功页左侧金色美术大块
    K_ONLYINV   = (405, 408, 431, 434)     # 「创建队伍」弹窗「不公开（仅邀请）」蓝点

    K_SLOTNAME  = (495, 100, 795, 152)     # 房间第二位队友名牌条

    # ---- 落点（1280x720 实机验证）----
    P_BEAST   = (232, 476)   # 地图页镇墓兽（左侧小动物最左那只）
    P_QIYUAN  = (1025, 628)  # 结契页「求援」
    P_DECKOK  = (747, 435)   # 千咒式盘数量上限提示「确定」
    P_CREATE  = (643, 514)   # 「创建队伍」弹窗「创建」
    P_INVONLY = (417, 420)   # 「创建队伍」弹窗「不公开（仅邀请）」单选
    P_PLUS    = (640, 268)   # 房间中央空位「+」
    P_FRIEND  = (489, 212)   # 好友面板第一格卡片中心（最近组队首位）
    # 邀请面板（1270x720 截图实测，已按 1280 折算）
    Z_SLOT_TOP1 = (358, 185, 620, 245)   # 第一排左格（最近组队首位）
    P_SLOT_TOP1 = (489, 212)
    Z_SLOT_LOW  = (358, 255, 620, 355)   # 第二排（可能残留选中项）
    P_SLOT_LOW  = (489, 305)
    P_CANCEL    = (504, 575)             # 面板「取消」
    K_INVYEL    = (720, 548, 830, 600)   # 面板「邀请」钮（米黄底 0.707；非面板 ≤0.13）
    K_INVRED    = (445, 548, 560, 600)   # 面板「取消」钮（红 0.885；非面板 ≤0.01）
    P_INVITE  = (770, 574)   # 好友面板「邀请」
    P_FIGHT   = (1200, 650)  # 房间右下「挑战」
    P_PREP    = (1172, 610)  # 战斗准备页「准备」鼓（鼓面圆心，实测偏左会点空）
    P_PICK1   = (640, 160)   # 选式神：顶部阵位
    P_PICK2   = (440, 292)   # 选式神：左上阵位（两点即凑满三名，实测点完直接进战斗）
    P_GIVEUP  = (502, 627)   # 结契失败「放弃结契」
    P_BOX     = (640, 660)   # 奖励页「点击屏幕继续」
    P_BLANKBOX = (640, 660)  # 奖励页/结算页空白推进（底部中央沙地，"点击屏幕继续"同一片区域）
    P_CFMOK   = (753, 438)   # 「是否邀请队友」弹窗「确定」
    P_CFM_RADIO = (557, 361) # 「默认邀请队友」圆点（未勾选时点这里）
    P_AUTO_ACC  = (224, 248) # 邀请横幅「齿轮+绿勾」自动接受钮（720p 实测中心）
    P_BLANK   = (150, 500)   # 通用空白推进
    P_SUCCBLANK = (640, 560)  # 结契成功页空白推进（镇墓兽立绘下方纸面，避开右上技能/加印面板）

    INVITE_CD = 10      # 房间空位补邀请冷却（秒）
    ROOM_WAIT = 10      # 进房后静默等待队员自动进房的时长（秒），超时才重发邀请
    STUCK_SEC = 25      # 长时间识别不到任何界面 -> 空白兜底推进

    def __init__(self, adb_path, device, max_rounds, log_cb, stop_event,
                 role='solo', tag=''):
        super().__init__(adb_path, device, max_rounds, log_cb, stop_event,
                         role=role, tag=tag,
                         team_size=1 if role == 'solo' else 2)
        self.invite_at = 0.0     # 上次补邀请时刻
        self.beast_at = 0.0      # 上次点镇墓兽时刻
        self.qy_at = 0.0         # 上次点求援时刻
        self.cfm_at = 0.0        # 上次点确定时刻
        self.prep_at = 0.0       # 上次点准备时刻
        self.prep_tries = 0
        self.room_since = 0.0
        self.room_miss = 0         # 连续几帧判不出房间（防抖：抖动一帧不清计时）
        self.inv_busy = False      # _invite 执行中（此时不要触发残留面板清理）
        self.unseen = 0          # 连续未识别帧数
        self.fail_rounds = 0     # 结契失败次数
        self.qy_sent = False     # 求援已发出、等创建弹窗
        self.qy_seen_at = 0      # 首次识别到创建弹窗的时刻（用于等展开动画）
        self.qy_retry = 0        # 求援重发次数
        self.cfm_in = False      # 当前是否停在「邀请队友」弹窗里
        self.cfm_seen_at = 0     # 首次识别到该弹窗的时刻（冷却 1 秒）
        self.cfm_radio_done = False  # 本弹窗内圆点是否已点过（只点一次）
        self.cfm_ok_at = 0       # 点确定的时刻（之后冷却 5 秒）
        self.box_counted = False  # 本场奖励页是否已计场次（双方共用，每场复位）
        self.done_count = 0       # 已完成场次（奖励页结算计数，停止判据）
        self.combat_at = 0.0      # 点挑战的时刻：到结算前全静默，准备/选式神交给游戏自动完成
        self.empty_frames = 0     # 房间连续空位帧数（防「一边开面板一边等人进队」）
        self.slot_hits = 0        # 队友名牌连续命中帧数（防遮罩压暗造成的假「已就位」）
        self.invpanel_fix = 0     # 邀请面板连点取消无效的累计次数
        self.prep_clicked = False  # 本场准备鼓是否已点过（再点会取消准备）
        self.prep_since = 0.0      # 进入准备页的时刻（鼓有激活延迟）
        self.prep_waited = False   # 准备页是否已等过一帧（鼓激活）
        self.pick_left = 0         # 待点阵位次数（按帧计）
        self.pick_wait = 0
        self.pick_at = 0.0       # 点准备后的选式神窗口起点
        self.pick_tries = 0
        self.sig = None          # 双人模式共享的「结算已收尾」信号（启动处注入）
        self.settle_at = 0.0     # 队长：本场结算动作时刻（之后略等队员推进 1~3 秒）
        self.succ_at = 0.0       # 上次点「结契成功页」空白推进的时刻
        self._thumb_prev = None  # 上一帧缩略指纹（判断画面是否静止）
        self._static_n = 0       # 连续静止帧数
        self.static_tap_at = 0.0  # 上次「静止补点空白」的时刻

    # 契灵界面实测：input swipe 同点按压成功率太低（准备鼓常要点 3~4 次才生效），
    # 改走 input tap（御魂同款，重试 2 次），仍失败再用按压兜底
    def tap(self, x, y):
        for _ in range(2):
            if self._adb(['shell', 'input', 'tap', str(x), str(y)]):
                return
        hold = random.randint(60, 120)
        self._adb(['shell', 'input', 'swipe', str(x), str(y),
                   str(x), str(y), str(hold)])

    def _thumb(self, im):
        # 极小缩略指纹：只用来判断「画面是否静止」，不参与任何识别
        try:
            return tuple(im.convert('L').resize((24, 14)).getdata())
        except Exception:
            return None

    def _p(self, pt, j=5):
        x = max(2, min(1277, pt[0] + random.randint(-j, j)))
        y = max(2, min(717, pt[1] + random.randint(-j, j)))
        self.tap(x, y)
        return x, y

    # ---------- 识别 ----------
    def _h_map(self, im):
        # 地图页：底部「地域/组队/契灵商店」橙字横栏（实测 0.266；结契页 0.001、房间 0.021）
        return self._ratio(im, self.K_MAPBAR, 3,
                           lambda r, g, b: r > 150 and g > 95 and b < 95
                           and r - b > 45) >= 0.15

    def _h_main(self, im):
        # 结契页：右下「求援」浅底（实测 0.301；地图页 0.092、房间 0.012）
        qy = self._ratio(im, self.K_QIYUAN, 3,
                         lambda r, g, b: r > 180 and g > 165 and b > 130
                         and r - b > 18)
        bar = self._ratio(im, self.K_MAPBAR, 3,
                          lambda r, g, b: r > 150 and g > 95 and b < 95
                          and r - b > 45)
        return qy >= 0.18 and bar < 0.08

    def _h_room(self, im):
        # 房间：顶部「x分x秒后自动开始」条（队长 0.041 / 队员 0.042）为基准，
        # 再排除结契页（求援浅底 0.301）、地图页（底部橙字 0.266）、准备页（组牌 0.051）。
        # 队员视角右下没有「挑战」金字（0.003），故不能拿挑战钮当主判据。
        timer = self._ratio(im, self.K_ROOMTIMER, 4,
                            lambda r, g, b: r > 140 and g > 105 and b < 105
                            and r - b > 35)
        if timer < 0.025:
            return False
        qy = self._ratio(im, self.K_QIYUAN, 3,
                         lambda r, g, b: r > 180 and g > 165 and b > 130
                         and r - b > 18)
        if qy >= 0.15:
            return False
        bar = self._ratio(im, self.K_MAPBAR, 3,
                          lambda r, g, b: r > 150 and g > 95 and b < 95
                          and r - b > 45)
        if bar >= 0.12:
            return False
        emb = self._ratio(im, self.K_PREPEMB, 2,
                          lambda r, g, b: r > 165 and g > 125 and b < 125
                          and r - b > 40)
        return emb < 0.035

    def _h_prep(self, im):
        # 地图页/结契页会被金色「组」牌带偏，先排掉，否则队员待命时被当成准备页反复乱点
        if self._h_map(im) or self._h_main(im):
            return False
        # 准备页：顶部「组」金圆牌（0.051），且右下没有挑战金字（房间 0.014/0.124）
        emb = self._ratio(im, self.K_PREPEMB, 2,
                          lambda r, g, b: r > 165 and g > 125 and b < 125
                          and r - b > 40)
        fight = self._ratio(im, self.K_ROOMFIGHT, 4,
                            lambda r, g, b: r > 175 and g > 135 and b < 130
                            and r - b > 45)
        return emb >= 0.022 and fight < 0.05

    def _h_reward(self, im):
        # 奖励页红宝箱（0.118；胜利页 0.011、庭院 0.011、观战页 0.004）
        return self._ratio(im, self.K_REWBOX, 4,
                           lambda r, g, b: r > 140 and g < 100 and b < 100
                           and r - g > 50) >= 0.08

    def _h_fail(self, im):
        # 失败屏「放弃结契」橙钮整片（0.459；战斗帧 0~0.14）
        return self._ratio(im, self.K_FAILROI, 3,
                           lambda r, g, b: r > 190 and 85 < g < 195
                           and b < 175 and r - b > 55) >= 0.30

    def _h_success(self, im):
        # 结契成功页：左侧「镇墓兽」金色美术块（实拍 720p 标定：
        # 竖标题带金色 0.406 / 左美术大块 0.261；房间/结契页同区 0.000~0.037）
        gold = lambda r, g, b: r > 170 and g > 110 and b < 160 and r - b > 40
        return (self._ratio(im, self.K_SUCCTITLE, 2, gold) >= 0.20
                and self._ratio(im, self.K_SUCCART, 3, gold) >= 0.15)

    def _h_create(self, im):
        # 「创建队伍」弹窗：金色创建钮（稳定态 0.92；干净结契页 0.000）
        # 阈值 0.30：弹窗有淡入动画，用 0.50 会在动画期漏判，进而掉进兜底把弹窗点关
        ok = lambda r, g, b: (r > 180 and g > 120 and 90 < b < 150 and r - b > 50)
        if self._ratio(im, self.K_CREATEBTN, 3, ok) < 0.30:
            return False
        # 战斗画面里的金色伤害数字能到 0.25，靠横向连通性排除：
        # 按钮是一整块米黄底（中心行连续 80px），伤害数字最长只有 13px
        px = im.load()
        for y in (505, 515, 525):
            best = cur = 0
            for x in range(540, 756):
                rr, gg, bb = px[x, y]
                if ok(rr, gg, bb):
                    cur += 1
                    if cur > best:
                        best = cur
                else:
                    cur = 0
            if best >= 45:
                return True
        return False

    def _h_cfm(self, im):
        # 「是否邀请队友继续进行战斗」弹窗：取消红钮（0.888；横幅页 0.003）
        return self._ratio(im, self.K_CFMRED, 3,
                           lambda r, g, b: r > 170 and g < 115 and b < 115
                           and r - g > 50) >= 0.40

    def _h_cfm_checked(self, im):
        # 「默认邀请队友」圆点是否已勾选：未勾选内部全暗（0.000），
        # 勾选后出现白色对勾（亮度 200~212，占比 0.272），用 0.10 分隔
        return self._ratio(im, self.K_CFM_RADIO, 2,
                           lambda r, g, b: (r + g + b) / 3 > 150) >= 0.10

    def _h_slot_taken(self, im):
        # 房间第二位队友名牌条底色（有人 0.615；空位 0.238）
        return self._ratio(im, self.K_SLOTNAME, 3,
                           lambda r, g, b: (r + g + b) < 330) >= 0.42

    def _h_banner(self, im):
        # 队员邀请横幅绿勾（0.297；无横幅 0.000）
        return self._ratio(im, self.Z_ACCEPT, 2,
                           lambda r, g, b: g > 130 and r < 120 and b < 120
                           and g - r > 30) >= 0.12

    K_BATTLE = (545, 650, 875, 700)  # 战斗底部式神技能条（蓝青；战斗 0.178~0.204，其余 ≤0.013）


    def _has_gear(self, im):
        # 横幅第三钮「齿轮+绿勾」是否在场：金齿轮占比 0.27~0.28、绿勾 0.087；
        # 没有该钮时两者都接近 0（结契页 0.000 / 选式神 0.003）
        gold = self._ratio(im, self.Z_AUTO_ACCEPT, 2,
                           lambda r, g, b: r > 170 and g > 140 and b < 150)
        green = self._ratio(im, self.Z_AUTO_ACCEPT, 2,
                            lambda r, g, b: g > 120 and r < 130 and b < 130)
        return gold >= 0.10 and green >= 0.03
    def _h_battle(self, im):
        # 战斗中：只等待结算，不能点任何按钮（点准备/挑战会打断或空转）
        return self._ratio(im, self.K_BATTLE, 3,
                           lambda r, g, b: b > 150 and g > 120 and r < 140) >= 0.08

    # ---------- 选式神：已停用 ----------
    # 结契的式神由游戏自动选择，脚本不再滑动/点阵位。
    # 点挑战后到「放弃结契 / 成功结算」之间一律不点击，由主循环的 combat_at 静默窗口统一保证。
    def _try_pick(self, im, now):
        return False

    # ---------- 动作 ----------
    def _signal_settled(self, why=''):
        # 队长结算动作完成 -> 通知队员优先进结算页（队员不看 captain 的 role，只认信号）
        self.settle_at = time.time()
        if self.sig:
            self.sig.at = self.settle_at
            self.sig.evt.set()
            if why:
                self._log(f'结算已收尾（{why}）-> 通知队员优先推进结算页')

    def _click_giveup(self):
        x, y = self._p(self.P_GIVEUP)
        self.fail_rounds += 1
        self.prep_tries = 0
        self.qy_sent = False
        self._log(f'结契失败 -> 点放弃结契 ({x},{y}) 累计失败 {self.fail_rounds} 次')
        if self.role == 'captain':
            self._signal_settled('放弃结契')

    def _click_box(self):
        self.prep_tries = 0
        self.qy_sent = False
        # 统一口径：只有队长计完成数（奖励页结算）。另加两道闸：
        # 1) 只统计「本轮点过挑战（sessions>=1）」之后的结算，否则启动瞬间会把上一轮
        #    残留的奖励页白算一场（进程被杀时屏幕停在结算页就会出现）
        if not self.box_counted and self.role == 'captain' and self.sessions >= 1:
            self.done_count += 1
            self.box_counted = True
            self._log(f'本场完成 -> 已完成 {self.done_count}/{self.max_rounds or "∞"} 次')
        # 宝箱页点空白即可推进（宝箱本体不用点）；下方“继续”在宝箱未开时是无效的。
        # 一次判定连点两下（不再等下一帧截图，省掉 0.7 秒的抓图时间）：
        # 结算页任意位置点一下都能推进，第二下落在下一页的空白处也不会误触
        self.box_tap_n = getattr(self, 'box_tap_n', 0) + 1
        if self.box_tap_n % 2 == 1:
            x, y = self._p(self.P_BLANKBOX, 20)
            self._log(f'奖励页 -> 点空白推进 ({x},{y})')
            self.stop.wait(0.25)
            x2, y2 = self._p(self.P_BOX)
            self._log(f'奖励页 -> 点屏幕继续 ({x2},{y2})')
        else:
            x, y = self._p(self.P_BOX)
            self._log(f'奖励页 -> 点屏幕继续 ({x},{y})')
        # 注意：不在这里发「队员优先」信号。按实测，只有队长点掉「放弃结契」之后
        # 队员端才被解锁可以操作；成功结契不走这个信号，队员按普通节奏推进即可。

    def _ensure_invite_only(self, im):
        # 「创建队伍」弹窗：必须勾「不公开（仅邀请）」，公开权限会被野人挤进队伍。
        # 勾选态＝蓝色圆点（实测蓝像素簇在 (417,420) 附近；未选是深色圆点）
        blue = self._ratio(im, self.K_ONLYINV, 1,
                           lambda r, g, b: b > 90 and b - r > 30) >= 0.25
        if blue:
            return True
        x, y = self._p(self.P_INVONLY, 4)
        self._log(f'创建队伍 -> 勾选「不公开（仅邀请）」 ({x},{y})')
        return False

    def _h_invpanel(self, im):
        # 邀请好友面板是否开着：邀请钮米黄 + 取消钮红，两处同时命中才算
        y = self._ratio(im, self.K_INVYEL, 3,
                        lambda r, g, b: r > 200 and g > 165 and 90 < b < 160)
        rd = self._ratio(im, self.K_INVRED, 3,
                         lambda r, g, b: r > 150 and g < 110 and b < 110)
        return y >= 0.40 and rd >= 0.40

    def _slot_sel(self, im, box):
        # 好友卡片选中态：底色转青蓝（未选 (173,150,120) cyan=0.000 / 选中 (144,180,172) cyan=0.122）
        return self._ratio(im, box, 3,
                           lambda r, g, b: b > 150 and g > 140 and r < 130) >= 0.04

    def _invite(self):
        # 硬闸：进房不足 ROOM_WAIT 秒，任何调用方都不许打开邀请面板
        if self.room_since and time.time() - self.room_since < self.ROOM_WAIT:
            left = self.ROOM_WAIT - (time.time() - self.room_since)
            self._log(f'_invite 被拦截：进房仅 {time.time()-self.room_since:.1f} 秒，还差 {left:.1f} 秒')
            return
        self.inv_busy = True
        try:
            self._invite_body()
        finally:
            self.inv_busy = False

    def _invite_body(self):
        x, y = self._p(self.P_PLUS)
        time.sleep(1.6)
        im2 = self.grab()
        if im2 and self._h_room(im2) and self._h_slot_taken(im2):
            self._log('队员已就位 -> 跳过邀请')
            self.invite_at = time.time()
            return
        if im2 is None:
            self.invite_at = time.time()
            return
        # 面板里可能残留上次选中的陌生人：先点掉，避免把他拉进队
        if self._slot_sel(im2, self.Z_SLOT_LOW):
            self._p(self.P_SLOT_LOW, 4)
            time.sleep(0.6)
            im2 = self.grab()
            self._log('邀请面板：清除残留选中项')
        # 只点第一格（最近组队首位）
        self._p(self.P_SLOT_TOP1, 3)
        time.sleep(0.7)
        im3 = self.grab()
        if im3 is None or not self._slot_sel(im3, self.Z_SLOT_TOP1):
            # 第一格选不中：多半是队友恰在这一刻进队（这个面板是游戏自己弹的，
            # 进队后好友卡不再是可选态）。绝不能发邀请，关掉面板后立刻复查房间并开战，
            # 否则要白等面板收起动画好几秒（实测丢掉 6~7 秒）
            self._p(self.P_CANCEL, 3)
            self.invite_at = time.time()
            self._log('邀请面板：队友疑似已进队 -> 点取消，立刻复查房间')
            time.sleep(0.7)
            im4 = self.grab()
            if im4 is not None and self._h_room(im4) and self._h_slot_taken(im4) \
                    and time.time() - self.fight_at > 6:
                fx, fy = self._p(self.P_FIGHT)
                self.fight_at = time.time()
                self.combat_at = self.fight_at
                self.sessions += 1
                self.box_counted = False
                self.room_since = 0
                self._log(f'队友已就位 -> 点挑战 ({fx},{fy}) 第 {self.sessions} 场（关面板后立即开）')
            return
        ix, iy = self._p(self.P_INVITE, 4)
        self.invite_at = time.time()
        self._log(f'邀请面板：已选中「最近组队首位」-> 点邀请 ({ix},{iy})')

    # ---------- 队长 ----------
    def _captain_tick(self, im, now):
        # 选式神由游戏自动完成（不再点阵位，避免打断自动选择）
        if self.cfm_ok_at and time.time() - self.cfm_ok_at < 5.0:
            return  # 「邀请队友」点过确定，5 秒冷却期内不乱点
        if not self.inv_busy and self._h_invpanel(im):
            # 残留的邀请面板（队员同步进队瞬间游戏自己弹的 / 上一轮 _invite 被中断留下的）：
            # 直接关掉，否则它一直挡着房间，后续会在错误的面板上选人
            if self._h_slot_taken(im):
                # 队友已经在队里，面板纯属多余：只关面板，绝不清选中、绝不点邀请
                self._p(self.P_CANCEL, 3)
                self._log('面板打开但队友已在队 -> 点取消（不邀请）')
            else:
                self._p(self.P_CANCEL, 3)
                self._log('检测到残留邀请面板 -> 点取消关闭')
            self.invpanel_fix += 1
            if self.invpanel_fix >= 3:
                # 长按取消点不动（面板卡住/点到遮罩）：退回键强制关闭
                self._adb(['shell', 'input', 'keyevent', '4'])
                self._log('邀请面板取消 3 次仍在 -> 发返回键强制关闭')
                self.invpanel_fix = 0
            return
        self.invpanel_fix = 0
        # 「创建队伍」弹窗会盖一层半透明遮罩，把右下「求援」浅底压暗（实测 0.000），
        # _h_main 因此判不出来。求援后必须在这里独立接住：
        # 否则既进不去原 _h_main 分支，又会掉进 unseen 兜底去点顶部空白，把弹窗点关（表现为「求援后快速退出」）
        if self.qy_sent:
            if now - self.qy_at < 1.0:
                # 求援点击后强制冷却 1 秒：期间不抓图、不点击，
                # 否则立刻抓到的还是点击前的旧帧，误判「没弹窗」再补点求援，把刚弹出的弹窗点关
                return
            if self._h_create(im):
                # 弹窗刚出现时还在展开动画，按钮位置会位移；先静置到动画结束再点，
                # 否则点到动画中的位置会把弹窗点关（表现为「求援后没点创建」）
                if self.qy_seen_at == 0:
                    self.qy_seen_at = now
                    self._log('创建队伍弹窗出现 -> 等展开动画')
                    return
                if now - self.qy_seen_at < 1.0:
                    return
                # 求援建房必须先确认权限是「不公开（仅邀请）」，否则房间会公开可见
                if not self._ensure_invite_only(im):
                    self.stop.wait(0.5)
                    return
                x, y = self._p(self.P_CREATE, 3)
                self.qy_sent = False
                self.qy_seen_at = 0
                self.qy_at = now
                self._log(f'创建队伍弹窗 -> 点创建 ({x},{y})')
                self.stop.wait(1.0)
                return
            self.qy_seen_at = 0
            if now - self.qy_at > 4.0:
                # 4 秒还没认出弹窗：说明求援点击丢了，重发求援。
                # 绝不再盲点创建位置——弹窗不在时那一下只会点在结契页空白上
                if self._h_main(im) and self.qy_retry < 3:
                    x, y = self._p(self.P_QIYUAN)
                    self.qy_at = time.time()
                    self.qy_retry += 1
                    self._log(f'求援后无弹窗 -> 重发求援 ({x},{y}) 第 {self.qy_retry} 次')
                    return
                self.qy_sent = False
                self.qy_retry = 0
            return
        if self._h_cfm(im):
            if not self.cfm_in:
                # 刚识别到弹窗：先冷却 1 秒等它完全稳定，再动手
                self.cfm_in = True
                self.cfm_seen_at = now
                self.cfm_radio_done = False
                self._log('战后邀请弹窗出现 -> 冷却 1 秒')
                return
            if now - self.cfm_seen_at < 1.0:
                return
            if not self.cfm_radio_done and not self._h_cfm_checked(im):
                # 圆点在本弹窗内只点一次：重复点会把勾选取消掉
                rx, ry = self._p(self.P_CFM_RADIO, 3)
                self.cfm_radio_done = True
                self._log(f'战后邀请弹窗 -> 勾选「默认邀请队友」 ({rx},{ry})')
                self.stop.wait(0.6)
            x, y = self._p(self.P_CFMOK)
            self.cfm_at = now
            self.cfm_ok_at = time.time()
            self._log(f'战后邀请弹窗 -> 点确定 ({x},{y}) -> 冷却 5 秒')
            self.stop.wait(5.0)
            return
        self.cfm_in = False
        if self._h_create(im):
            if not self._ensure_invite_only(im):
                self.stop.wait(0.5)
                return
            x, y = self._p(self.P_CREATE)
            self.qy_sent = False
            self._log(f'创建队伍弹窗 -> 点创建 ({x},{y})')
            time.sleep(0.8)
            return
        if self._h_room(im):
            self.room_miss = 0
            if now - self.fight_at < 8:
                # 刚点完挑战：战斗画面里同样有队伍头像栏，会被 _h_room 误判成「回到房间」。
                # 这里必须把计时压住，否则 room_since 从上一场一路沿用，
                # 打完回房时 waited 直接超限 -> 每次回房间都立刻邀请、每次都弹框
                self.room_since = 0
                return
            if self.room_since == 0:
                self.room_since = time.time()
                self._log('已进入协战队伍房间')
            if self._h_slot_taken(im):
                self.empty_frames = 0
                # 防误判：名牌条底色只要被弹窗/遮罩压暗就会假命中（空位实测 0.238），
                # 偶发「队员没进队队长就开打」就是这一下误判。
                # 要求连续 2 帧命中 + 进房已满 2 秒 + 距上次邀请动作 1.5 秒以上才允许开战
                self.slot_hits += 1
                if self.slot_hits < 2:
                    return
                if time.time() - self.invite_at < 1.5:
                    return
                if self.room_since and time.time() - self.room_since < 2:
                    return
                # 不等待队员：队长一回房游戏就自动发邀请，那个邀请只挂 10 秒，
                # 队长在这里空等只会把邀请窗口耗掉。队友一到位立刻开战。
                if now - self.fight_at > 6:
                    x, y = self._p(self.P_FIGHT)
                    self.fight_at = now
                    self.combat_at = now
                    self.sessions += 1
                    self.box_counted = False
                    self.prep_tries = 0
                    self.prep_clicked = False
                    self.pick_at = 0
                    self.pick_tries = 0
                    self.pick_left = 0
                    self.pick_wait = 0
                    self._log(f'队友已就位 -> 点挑战 ({x},{y}) 第 {self.sessions} 场')
                    self.room_since = 0      # 已开打，回房时重新开始 10 秒冷却
                    self.slot_hits = 0
                return
            # 队员通常 10 秒内会自己接受邀请进房；只有等满 10 秒还没进来才补发邀请
            # 进房后强制冷却：期间不点任何按钮，只检测队友头像是否出现；
            # 队友进来就由上面的 slot_taken 分支直接挑战，超时才重发一次邀请
            waited = time.time() - self.room_since
            self.slot_hits = 0        # 本帧没认出队友 -> 连续命中清零
            # 连空 4 帧（≈1 秒）才认定真的没人：进队瞬间名牌会有几帧没刷新，
            # 否则会一边开面板一边等人进队，面板和挑战抢同一屏
            self.empty_frames += 1
            if waited >= self.ROOM_WAIT and time.time() - self.invite_at > self.INVITE_CD \
                    and self.empty_frames >= 4:
                self.empty_frames = 0
                self._log(f'进房冷却 {waited:.1f} 秒队友仍未到 -> 重新邀请')
                self._invite()
            return
        # 防抖：连续 3 帧认不出房间才认为真的离开了，避免单帧抖动把 10 秒计时清零
        self.room_miss += 1
        if self.room_miss >= 3:
            self.room_since = 0
            self.room_miss = 0
        if self._h_prep(im):
            # 准备页不需要点：游戏自动选式神、自动开战。只做观察，等结算页收尾。
            if not self.combat_at:
                self.combat_at = now
                self._log('准备页 -> 不点击，等游戏自动开战')
            return
        if self._h_main(im):
            if now - self.qy_at > 4:
                x, y = self._p(self.P_QIYUAN)
                self.qy_at = time.time()
                self.qy_sent = True
                self.qy_seen_at = 0
                self.qy_retry = 0
                self._log(f'结契页 -> 点求援 ({x},{y})')
            return
        if self._h_map(im):
            if now - self.beast_at > 5:
                x, y = self._p(self.P_BEAST)
                self.beast_at = now
                self._log(f'地图页 -> 点镇墓兽 ({x},{y})')
            return

    # ---------- 队员 ----------
    def _member_tick(self, im, now):
        # 选式神由游戏自动完成（不再点阵位，避免打断自动选择）
        if self._h_banner(im):
            # 识别到「齿轮+绿勾」就点齿轮（自动接受，后续邀请免确认）；没有齿轮就点普通对勾
            if self._has_gear(im):
                pt = self._green_centroid(im, self.Z_AUTO_ACCEPT) or self.P_AUTO_ACC
                self.tap(pt[0], pt[1])
                self._log(f'横幅识别到齿轮 -> 点齿轮自动接受 ({pt[0]},{pt[1]})')
            else:
                pt = self._green_centroid(im, self.Z_ACCEPT) or (137, 252)
                self.tap(pt[0], pt[1])
                self._log(f'横幅无齿轮 -> 点绿勾接受 ({pt[0]},{pt[1]})')
            time.sleep(0.5)
            return
        if self._h_room(im):
            if self.room_since == 0:
                self.room_since = now
                self.box_counted = False
                self.prep_clicked = False
                self.box_tap_n = 0      # 离开奖励页，宝箱点击计数复位
                self._log('已进入协战队伍房间，等待队长开战')
            if self.sig is not None and self.sig.evt.is_set():
                # 结算页已经推完，信号复位；顺便记一下比队长慢了多少，方便看是否还要调
                dt = (now - self.sig.at) if self.sig.at else 0.0
                self.sig.evt.clear()
                self.sig.rel_at = now
                self._prio_logged = False
                self._log(f'队员已退出结算页 -> 回房待命（落后队长 {dt:.1f} 秒）')
            return
        self.room_since = 0
        if not self._h_prep(im):
            self.prep_clicked = False
        if self._h_prep(im):
            # 准备页不需要点：游戏自动选式神、自动开战。只做观察，等结算页收尾。
            # 到这一步说明队员已经彻底离开结算页，立刻复位信号，避免开战后还在补点空白
            if self.sig is not None and self.sig.evt.is_set():
                dt = (now - self.sig.at) if self.sig.at else 0.0
                self.sig.evt.clear()
                self.sig.rel_at = now
                self._prio_logged = False
                self._log(f'队员已退出结算页 -> 准备页（落后队长 {dt:.1f} 秒）')
            if not self.combat_at:
                self.combat_at = now
                self._log('准备页 -> 不点击，等游戏自动开战')
            return
        # 地图页 / 结契页：待命，等下一次邀请
        if self.sig is not None and self.sig.evt.is_set() \
                and (self._h_map(im) or self._h_main(im) or self._h_prep(im)):
            # 已经离开结算页（回到地图/结契页）就算推进完成，尽早放开队长
            dt = (now - self.sig.at) if self.sig.at else 0.0
            self.sig.evt.clear()
            self.sig.rel_at = now
            self._prio_logged = False
            self._log(f'队员已退出结算页 -> 回到地图/结契页（落后队长 {dt:.1f} 秒）')

    # ---------- 主循环 ----------
    def run(self):
        role_txt = self.ROLE_NAMES.get(self.role, self.role)
        self._log(f'契灵组队 {role_txt} 启动，目标 {self.max_rounds or "无限"} 次')
        while not self.stop.is_set():
            im = self.grab()
            now = time.time()
            # 队员优先推进：队长一点完放弃结契/成功结算，队员就把结算页处置提到最前，
            # 点击间隔压到最短，尽快退出结算回房（否则队长要白等 6~8 秒才能再拉人）
            prio = bool(self.role == 'member' and self.sig is not None
                        and self.sig.evt.is_set())
            if im:
                # 1) 失败屏：双方都点「放弃结契」（点空白无效，必须点按钮）
                #    队长这一下是全队解锁点：他一点，队员端才能操作，
                #    所以只压 3 秒防误判，尽快点下去，别让队员干等
                if self._h_fail(im):
                    if self.combat_at and now - self.combat_at < 3:
                        self.stop.wait(0.4)
                        continue
                    self._click_giveup()
                    self.combat_at = 0.0
                    self.stop.wait(0.25 if prio else 0.8)
                    continue
                # 1.5) 队员优先推进：队长已收尾（放弃结契/结契成功已点），
                #      所有优先级给队员——不做任何识别，直接按 0.35 秒节奏点空白推进，
                #      直到画面离开结算页（房间/结契页/地图/准备页都算已退出）
                if self.role == 'member' and self.sig is not None and self.sig.evt.is_set() \
                        and not (self._h_room(im) or self._h_main(im) or self._h_map(im)
                                 or self._h_prep(im) or self._h_battle(im)):
                    if now - self.static_tap_at > 0.35:
                        self.static_tap_at = now
                        x, y = self._p(self.P_BLANKBOX, 20)
                        self._log(f'队员优先空白推进 ({x},{y})')
                    self.stop.wait(0.2)
                    continue
                # 2) 奖励页：双方都点继续；队员必须先退出结算页，队长才拉得进来
                if self._h_reward(im):
                    # 刚点挑战 10 秒内出现的结算页，是上一场残留 / 点击还没被服务器处理，
                    # 既不能算完成，也不能解除静默（否则会立刻判成"打完一场"再去点准备）
                    if self.combat_at and now - self.combat_at < 10:
                        self.stop.wait(0.5)
                        continue
                    if prio and not getattr(self, '_prio_logged', False):
                        self._prio_logged = True
                        self._log('队长已结算 -> 队员优先推进结算页')
                    self._click_box()
                    self.combat_at = 0.0
                    # 达标就在这里收手：奖励页是「本场已真正结束」的唯一干净时点，
                    # 若等回房间再停，会直接溜进下一场准备页，永远等不到房间 -> 多打一场
                    if self.role != 'member' and self.max_rounds > 0 \
                            and self.done_count >= self.max_rounds:
                        self._log(f'已达目标 {self.max_rounds} 次，自动停止（奖励页结算后收手）')
                        self.stop.set()      # 通知队员端一起退出
                        break
                    self.stop.wait(0.15 if prio else 0.6)
                    continue
                # 2.5) 结契成功页（镇墓兽立绘 + 技能/加成/加印面板）：点左下空白推进
                if self._h_success(im):
                    if self.combat_at and now - self.combat_at < 8:
                        self.stop.wait(0.4)
                        continue
                    self.combat_at = 0.0
                    # 成功结契就是一场打完：这里有结算页也可能没有奖励页，
                    # 不在这里计数就会出现「打满 3 次才凑够 2 场」
                    if not self.box_counted and self.role == 'captain' and self.sessions >= 1:
                        self.done_count += 1
                        self.box_counted = True
                        self._log(f'结契成功 -> 本场完成 {self.done_count}/{self.max_rounds or "∞"} 次')
                        if self.max_rounds > 0 and self.done_count >= self.max_rounds:
                            self._log(f'已达目标 {self.max_rounds} 次，自动停止（结契成功页收手）')
                            self.stop.set()
                            break
                    # 前 3 下密集点，之后放慢（这个页面多数时候是自动推进，点太密反而误触）
                    gap = 1.0 if getattr(self, 'succ_n', 0) < 3 else 3.0
                    if now - self.succ_at >= gap:
                        self.succ_n = getattr(self, 'succ_n', 0) + 1
                        self.succ_at = now
                        x, y = self._p(self.P_SUCCBLANK, 20)
                        self._log(f'结契成功页 -> 点空白推进 ({x},{y})')
                    self.stop.wait(0.3)
                    continue
                self.succ_n = 0
                if not self._h_prep(im):
                    self.prep_since = 0.0
                    self.prep_clicked = False
                    self.prep_waited = False
                if self._h_battle(im):
                    self.stop.wait(0.6)
                    continue
                # 3) 开战后静默窗口：从点挑战到「放弃结契 / 成功结算」之间一律不点击
                #    （准备页、选式神都由游戏自动完成，脚本插手反而会打断自动选择）
                if self.combat_at:
                    if now - self.combat_at < 90:
                        self.stop.wait(0.5)
                        continue
                    self.combat_at = 0.0
                    self._log('开战 90 秒仍未结算 -> 解除静默兜底')
                if self.role == 'captain':
                    self._captain_tick(im, now)
                elif self.role == 'member':
                    self._member_tick(im, now)
                # 3) 兜底：长时间任何界面都认不出（可能是结契成功大字屏 / 加载过场）
                if not (self._h_map(im) or self._h_main(im) or self._h_room(im)
                        or self._h_prep(im) or self._h_create(im) or self.qy_sent):
                    self.unseen += 1
                    if self.unseen == 4:
                        x, y = self._p((640, 60), 30)
                        self._log(f'疑似弹窗遮挡 -> 点顶部空白 ({x},{y})')
                    if self.unseen >= int(self.STUCK_SEC / 0.8):
                        x, y = self._p(self.P_BLANK, 40)
                        self._log(f'界面久未识别 -> 空白推进 ({x},{y})')
                        self.unseen = 0
                else:
                    self.unseen = 0
            # 静止兜底：结算阶段（队长已收尾 / 结契成功页）若画面长时间不动，
            # 说明这一下点击没落到实处，隔 1.5 秒就在空白处补点一次，
            # 避免像宝箱页那样一直等到游戏自动推进
            if im is not None:
                th = self._thumb(im)
                if th is not None and th == self._thumb_prev:
                    self._static_n += 1
                else:
                    self._static_n = 0
                    self._thumb_prev = th
                settle_phase = (self._h_success(im)
                                or (self.role == 'member' and self.sig is not None
                                    and self.sig.evt.is_set()))
                if settle_phase and self._static_n >= 6 \
                        and now - self.static_tap_at > 1.5:
                    self.static_tap_at = now
                    x, y = self._p(self.P_BLANKBOX, 25)
                    self._log(f'画面静止 {self._static_n} 帧 -> 空白补点推进 ({x},{y})')
            # 达标后要等本场真正收尾（回到房间/地图/结契页）再停，
            # 否则最后一场会在点完挑战的瞬间 break，卡在准备页没人点准备
            if self.role != 'member' and self.max_rounds > 0 \
                    and self.done_count >= self.max_rounds \
                    and im is not None \
                    and (self._h_map(im) or self._h_main(im)
                         or (self._h_room(im) and now - self.fight_at > 15)
                         or now - self.fight_at > 45):
                self._log(f'已达目标 {self.max_rounds} 次，自动停止')
                self.stop.set()
                break
            self.stop.wait(0.25)


# ----------------------------------------------------------------------------
# 日常事务引擎（甲路线，基准 1920x1080）
# 落点区/颜色阈值/模板先留待标定：坐标全 0 = 未标定，run() 直接退出不乱点。
# 1080p 真机帧截准后回填 ROI 与判定；流程参考 OAS 已验证链路，识别/点击在自研
# 引擎内重写，未复制其代码与模板图。

class SignEngine(KeilingEngine):
    # ---- 1920x1080 落点区（#0 真机帧标定 2026-11-27）----
    Z_MALL     = (660, 635, 710, 675)  # 庭院底部横排「商店」（720p 真机 now3 标定：中心685,655）
    Z_GIFTROOM = (1130, 625, 1190, 675)  # 商店底部「礼包屋」（720p 真机 shop 标定：中心1160,650）
    Z_DAILY    = (1175, 315, 1230, 365)  # 礼包屋右侧「日常」tab（720p 真机 giftroom 标定：中心1202,340）
    Z_SIGN     = (190, 312, 275, 348)    # 每日礼包「领取」钮（720p 真机 dailytab 标定：中心232,330）
    Z_REWARD   = (500, 420, 780, 500)   # 第一层奖励弹窗中部空白（720p 真机 reward 标定：中心640,460）
    Z_REWARD_OUT = (60, 260, 160, 360)  # 第二层礼包详情面板外侧空白（720p 真机 reward3 标定：中心110,310）
    Z_BACK     = (20, 20, 60, 60)        # 左上返回箭头

    def __init__(self, adb_path, device, max_rounds, log_cb, stop_event, tag='签到'):
        super().__init__(adb_path, device, max_rounds, log_cb, stop_event)
        self.tag = tag
        self.sessions = 0

    def _calibrated(self):
        return all(z[2] > 0 and z[3] > 0 for z in
                   (self.Z_MALL, self.Z_GIFTROOM, self.Z_SIGN))

    def run(self):
        self.log(f'[{self.tag}] 启动，目标 {self.max_rounds or "无限"} 次')
        if not self._calibrated():
            self.log(f'[{self.tag}] 坐标待 1080p 标定，未启动')
            return
        # 导航步骤：0 庭院->商店 / 1 商店->礼包屋 / 2 礼包屋->日常 / 3 领取 / 4 关弹层 / 5 回庭院
        step = 0
        step_at = time.time()
        wait = 3.0
        while not self.stop.is_set():
            now = time.time()
            im = self.grab()
            if im is None:
                self.stop.wait(2)
                continue
            if now - step_at < wait:
                self.stop.wait(1.0)
                continue
            if step == 0:
                x, y = self._pt(self.Z_UNFOLD)
                self.tap(x, y)
                self.log(f'[{self.tag}] 展开底部横排卷轴 ({x},{y})')
                step, step_at = 1, now
            elif step == 1:
                x, y = self._pt(self.Z_MALL)
                self.tap(x, y)
                self.log(f'[{self.tag}] 庭院 -> 商店 ({x},{y})')
                step, step_at = 2, now
            elif step == 2:
                x, y = self._pt(self.Z_GIFTROOM)
                self.tap(x, y)
                self.log(f'[{self.tag}] 商店 -> 礼包屋 ({x},{y})')
                step, step_at = 3, now
            elif step == 3:
                x, y = self._pt(self.Z_DAILY)
                self.tap(x, y)
                self.log(f'[{self.tag}] 礼包屋 -> 日常 tab ({x},{y})')
                step, step_at = 4, now
            elif step == 4:
                x, y = self._pt(self.Z_SIGN)
                self.tap(x, y)
                self.sessions += 1
                self.log(f'[{self.tag}] 点领取 ({x},{y}) 第 {self.sessions} 次')
                step, step_at = 5, now
            elif step == 5:
                # 关闭两层：先点奖励弹窗中部空白，再点详情面板外侧空白
                time.sleep(1)
                x, y = self._pt(self.Z_REWARD)
                self.tap(x, y)
                time.sleep(1)
                x, y = self._pt(self.Z_REWARD_OUT)
                self.tap(x, y)
                self.log(f'[{self.tag}] 领奖完成，关闭弹层')
                step, step_at = 6, now
            elif step == 6:
                # 礼包屋 -> 商店 -> 庭院，逐级返回
                x, y = self._pt(self.Z_BACK)
                self.tap(x, y)
                time.sleep(1.5)
                x, y = self._pt(self.Z_BACK)
                self.tap(x, y)
                self.log(f'[{self.tag}] 已返回庭院')
                break
            self.stop.wait(1.0)


class LuckEngine(KeilingEngine):
    # ---- 1920x1080 落点区（#0 真机帧标定 2026-11-27）----
    Z_FRIENDS    = (890, 635, 940, 675)  # 庭院底部横排「好友」（720p 真机 now3 标定：中心915,655）
    Z_LUCK_TAB   = (20, 42, 68, 72)      # 好友页左上「吉闻」标签（720p 真机 friends 标定：中心43,56；热区 x15-72 y38-75）
    Z_BLESS      = (1045, 545, 1115, 605)  # 一键祝福（右下纸人，720p 真机 luck_page 标定：中心1080,575）
    Z_BLESS_ONE  = (905, 150, 1015, 190)   # 单条「祝福」钮第一行（720p 真机标定：中心960,170；行y=170/290/395/500/615）
    Z_BLESS_SUBMIT = (560, 450, 720, 490)  # 赠言弹窗内「祝福」确认钮（720p 真机 single 标定：中心640,470）
    Z_BLESS_CLOSE  = (825, 205, 875, 245)  # 赠言弹窗粉白关闭 X（720p 真机标定：中心850,225）
    Z_REWARD     = (467, 467, 800, 600)   # 奖励弹窗空白推进区
    Z_BACK_SUB   = (1060, 120, 1110, 160)  # 吉闻子面板粉白关闭 X（720p 真机 back1 标定：中心1085,140）
    Z_BACK       = (1145, 88, 1195, 132)  # 好友面板深红关闭 X（720p 真机 back2 标定：中心1170,110）

    def __init__(self, adb_path, device, max_rounds, log_cb, stop_event, tag='吉闻'):
        super().__init__(adb_path, device, max_rounds, log_cb, stop_event)
        self.tag = tag
        self.sessions = 0

    def _calibrated(self):
        return all(z[2] > 0 and z[3] > 0 for z in
                   (self.Z_FRIENDS, self.Z_LUCK_TAB))

    def _h_bless(self, im):
        # 祝福钮橙黄底颜色判据：五行钮列 x≈905-1015，行中心 y=170/290/395/500/615；
        # 真机 luck_page 标定：钮内橙黄占比 0.82+，旁侧背景 0.000，阈值取 0.30
        cond = lambda r, g, b: r > 190 and 150 < g < 220 and b < 170 and r - b > 50
        for cy in (170, 290, 395, 500, 615):
            if self._ratio(im, (905, cy - 20, 1015, cy + 20), 2, cond) >= 0.30:
                return True
        return False

    def run(self):
        self.log(f'[{self.tag}] 启动，目标 {self.max_rounds or "无限"} 次')
        if not self._calibrated():
            self.log(f'[{self.tag}] 坐标待 1080p 标定，未启动')
            return
        # 步骤：0 庭院->好友 / 1 好友->吉闻 / 2 等待祝福钮 / 3 领奖 / 4 关面板回庭院
        step = 0
        step_at = time.time()
        wait = 3.0
        bless_deadline = 0.0
        while not self.stop.is_set():
            now = time.time()
            im = self.grab()
            if im is None:
                self.stop.wait(2)
                continue
            if step == 0:
                if now - step_at < wait:
                    self.stop.wait(1.0); continue
                x, y = self._pt(self.Z_UNFOLD)
                self.tap(x, y)
                self.log(f'[{self.tag}] 展开底部横排卷轴 ({x},{y})')
                step, step_at = 1, now
            elif step == 1:
                if now - step_at < wait:
                    self.stop.wait(1.0); continue
                x, y = self._pt(self.Z_FRIENDS)
                self.tap(x, y)
                self.log(f'[{self.tag}] 庭院 -> 好友 ({x},{y})')
                step, step_at = 2, now
            elif step == 2:
                if now - step_at < wait:
                    self.stop.wait(1.0); continue
                x, y = self._pt(self.Z_LUCK_TAB)
                self.tap(x, y)
                self.log(f'[{self.tag}] 好友 -> 吉闻 ({x},{y})')
                step, step_at = 3, now
                bless_deadline = now + 8.0
            elif step == 3:
                # 等待可祝福对象；检测不到则超时退出，不乱点
                if self._h_bless(im):
                    x, y = self._pt(self.Z_BLESS)
                    self.tap(x, y)
                    self.sessions += 1
                    self.log(f'[{self.tag}] 一键祝福 ({x},{y}) 第 {self.sessions} 次')
                    step, step_at = 4, now
                elif now >= bless_deadline:
                    self.log(f'[{self.tag}] 无可祝福的新消息，跳过')
                    step, step_at = 5, now
                else:
                    self.stop.wait(1.0)
            elif step == 4:
                # 奖励弹窗 -> 空白两次关闭
                for _ in range(2):
                    time.sleep(1)
                    x, y = self._pt(self.Z_REWARD)
                    self.tap(x, y)
                self.log(f'[{self.tag}] 领奖完成')
                step, step_at = 5, now
            elif step == 5:
                # 先关吉闻子面板（粉白 X），再关好友面板（深红 X）回庭院
                x, y = self._pt(self.Z_BACK_SUB)
                self.tap(x, y)
                time.sleep(1.8)
                x, y = self._pt(self.Z_BACK)
                self.tap(x, y)
                time.sleep(1.2)
                self.log(f'[{self.tag}] 已返回庭院')
                break
            self.stop.wait(1.0)


class ExpEngine(KeilingEngine):
    # ---- 1920x1080 落点区（#0 真机帧标定 2026-11-27；建房/房间界面待开放时段复验）----
    Z_TEAM      = (430, 635, 480, 675)    # 庭院底部横排「组队」（720p 真机 now3 标定：中心455,655）
    Z_EXP_ZONE  = (145, 322, 355, 376)    # 组队列表左侧「经验妖怪」行（720p 真机 team_default 标定：中心250,349）
    Z_CREATE    = (955, 595, 1165, 645)  # 右下「创建队伍」钮（720p 真机 exp_zone3 标定：中心1060,620）
    Z_CREATE_OK = (520, 492, 730, 552)  # 建房弹窗内「创建」确认钮（720p 真机 room2 标定：中心625,522）
    Z_READY     = (1130, 615, 1250, 700)  # 房间右下「挑战」开战钮（720p 真机 exp_room3 标定：中心1190,657）
    Z_WIN       = (373, 120, 560, 280)    # 结算胜利红鼓
    Z_BOX       = (507, 373, 787, 600)   # 结算红宝箱盆
    Z_BLANK     = (600, 467, 680, 547)   # 结算空白推进区

    def __init__(self, adb_path, device, max_rounds, log_cb, stop_event, tag='经验妖怪'):
        super().__init__(adb_path, device, max_rounds, log_cb, stop_event)
        self.tag = tag
        self.sessions = 0
        self.fight_at = 0
        self.settle_cd = 0
        self.step = 0
        self.step_at = 0.0
        self.in_fight = False       # 已点开战、等待结算中
        self.settle_adv = False     # 本场结算已点过第一次空白
        self.settle_at = 0.0

    def _calibrated(self):
        return all(z[2] > 0 and z[3] > 0 for z in
                   (self.Z_TEAM, self.Z_EXP_ZONE, self.Z_CREATE_OK, self.Z_READY))

    def _h_ready(self, im):
        # 房间右下「挑战」亮金大字（720p 真机 room3 标定：亮金 1298；列表创建钮 836、庭院 208，阈值 1000 区分）
        hit = self._hit(im, *self.Z_READY, 4,
                        lambda r, g, b: r > 190 and g > 140 and b < 130 and r - b > 70)
        return hit >= 1000

    def _h_win(self, im):
        return self._ratio(im, self.Z_WIN, 3,
                        lambda r, g, b: r > 150 and g < 95 and b < 95 and r - g > 55) >= 0.05

    def _h_box(self, im):
        return self._ratio(im, self.Z_BOX, 3,
                        lambda r, g, b: r > 150 and g < 95 and b < 95 and r - g > 55) >= 0.05

    def _h_settle(self, im):
        return self._h_win(im) or self._h_box(im)

    def _advance(self):
        time.sleep(1)
        x, y = self._pt(self.Z_BLANK)
        self.tap(x, y)
        time.sleep(1)
        x, y = self._pt(self.Z_BLANK)
        self.tap(x, y)

    def run(self):
        self.log(f'[{self.tag}] 启动，目标 {self.max_rounds or "无限"} 场')
        if not self._calibrated():
            self.log(f'[{self.tag}] 坐标待 1080p 标定，未启动')
            return
        wait = 3.0
        while not self.stop.is_set():
            im = self.grab()
            now = time.time()
            if not im:
                self.stop.wait(0.6)
                continue

            # ---- 导航段：庭院->组队->经验妖怪->建房 ----
            if self.step == 0:
                if now - self.step_at < wait:
                    self.stop.wait(1.0); continue
                x, y = self._pt(self.Z_UNFOLD)
                self.tap(x, y)
                self.log(f'[{self.tag}] 展开底部横排卷轴 ({x},{y})')
                self.step, self.step_at = 1, now
            elif self.step == 1:
                if now - self.step_at < wait:
                    self.stop.wait(1.0); continue
                x, y = self._pt(self.Z_TEAM)
                self.tap(x, y)
                self.log(f'[{self.tag}] 庭院 -> 组队 ({x},{y})')
                self.step, self.step_at = 2, now
            elif self.step == 2:
                if now - self.step_at < wait:
                    self.stop.wait(1.0); continue
                x, y = self._pt(self.Z_EXP_ZONE)
                self.tap(x, y)
                self.log(f'[{self.tag}] 组队 -> 经验妖怪 ({x},{y})')
                self.step, self.step_at = 3, now
            elif self.step == 3:
                if now - self.step_at < wait:
                    self.stop.wait(1.0); continue
                x, y = self._pt(self.Z_CREATE)
                self.tap(x, y)
                self.log(f'[{self.tag}] 创建队伍 ({x},{y})')
                self.step, self.step_at = 4, now
            elif self.step == 4:
                if now - self.step_at < wait:
                    self.stop.wait(1.0); continue
                x, y = self._pt(self.Z_CREATE_OK)
                self.tap(x, y)
                self.log(f'[{self.tag}] 弹窗确认创建 ({x},{y})')
                self.step, self.step_at = 5, now

            # ---- 副本内：房间开战 / 战斗结算 ----
            elif self.step == 5:
                # 已建房进房间：等右下挑战钮亮起再开战；未开战前不检测结算
                if self._h_ready(im):
                    if self.max_rounds > 0 and self.sessions >= self.max_rounds:
                        self.log(f'[{self.tag}] 已达目标 {self.max_rounds} 场，自动停止')
                        break
                    x, y = self._pt(self.Z_READY)
                    self.tap(x, y)
                    self.sessions += 1
                    self.fight_at = now
                    self.in_fight = True
                    self.settle_adv = False
                    self.step, self.step_at = 6, now
                    self.log(f'[{self.tag}] 房间 -> 点开战 ({x},{y}) 第 {self.sessions} 场')
            elif self.step == 6:
                # 战斗中：开战满 10s 后才检测结算，避免建房/加载过渡帧误判
                if now - self.fight_at < 10:
                    self.stop.wait(1.5); continue
                if now > self.settle_cd and self._h_settle(im):
                    if not self.settle_adv:
                        self._advance()
                        self.settle_adv = True
                        self.settle_at = now
                        self.log(f'[{self.tag}] 结算 -> 点空白两次继续')
                    else:
                        x, y = self._pt(self.Z_BLANK)
                        self.tap(x, y)
                        self.step, self.step_at = 7, now
                    self.settle_cd = now + 3
            elif self.step == 7:
                # 结算推进后：回到房间则下一场；超时未见到挑战钮视为回庭院，重置导航
                if now - self.step_at < wait:
                    self.stop.wait(1.0); continue
                if self._h_ready(im):
                    self.step = 5
                elif now - self.settle_at > 20:
                    self.log(f'[{self.tag}] 结算后已离开房间，返回庭院重新导航')
                    self.step, self.step_at = 0, now

            self.stop.wait(1.5)


# ----------------------------------------------------------------------------
# 关机计划：通用的「完成后关机 / 定时关机」，关机前先关模拟器
NO_WINDOW = 0x08000000 if os.name == 'nt' else 0


def _run_hidden(cmd, timeout=25):
    """静默执行外部命令，返回合并输出（失败返回空串）。"""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=timeout, creationflags=NO_WINDOW)
        return (p.stdout or '') + (p.stderr or '')
    except Exception:
        return ''


def _ldconsole_path(adb_path=''):
    """定位 ldconsole.exe：adb 同级 → ld_home → 常见安装目录。"""
    cands = []
    if adb_path:
        base = os.path.dirname(adb_path)
        cands += [os.path.join(base, 'ldconsole.exe'),
                  os.path.join(base, 'dnconsole.exe')]
    lh = ld_home()
    if lh:
        cands.append(os.path.join(lh, 'ldconsole.exe'))
    cands += [r'C:\leidian\LDPlayer9\ldconsole.exe',
              r'D:\leidian\LDPlayer9\ldconsole.exe']
    for c in cands:
        if c and os.path.exists(c):
            return c
    return ''


def _proc_alive(name):
    """按映像名查进程是否还在（大小写不敏感）。"""
    out = _run_hidden(['tasklist', '/FI', 'IMAGENAME eq %s' % name, '/NH'], 15)
    return name.lower() in (out or '').lower()


def close_emulators(adb_path='', serials=(), log=None):
    """关闭模拟器：adb emu kill → MuMu shutdown / 雷电 quitall → 进程兜底强杀。
    返回是否已确认全部退出。"""
    def _say(m):
        if log:
            try:
                log(m)
            except Exception:
                pass

    backend = BACKEND.get('name') or 'ld'
    serials = [s for s in (serials or []) if s]

    # 1) adb emu kill：两后端通用，走模拟器自身的正常退出流程
    if adb_path and os.path.exists(adb_path):
        if not serials:
            txt = _run_hidden([adb_path, 'devices'], 12)
            serials = [ln.split('\t')[0].strip() for ln in (txt or '').splitlines()
                       if '\tdevice' in ln]
        for s in serials:
            _run_hidden([adb_path, '-s', s, 'emu', 'kill'], 12)
        if serials:
            _say('已向 %d 个实例发送 emu kill：%s'
                 % (len(serials), ', '.join(serials)))

    # 2) MuMu 走 MuMuManager
    if backend == 'mumu' and emu:
        try:
            for it in emu.mu_info():
                emu.shutdown('mumu', it.get('index'))
            _say('MuMuManager 已下发 shutdown')
        except Exception:
            pass

    # 3) 雷电 quitall：覆盖没上线、adb 抓不到的实例
    if backend != 'mumu':
        console = _ldconsole_path(adb_path)
        if console:
            _run_hidden([console, 'quitall'], 30)
            _say('ldconsole quitall 已执行')
        else:
            _say('未找到 ldconsole.exe，改用进程兜底')

    # 4) 等进程退出，超时兜底强杀
    names = ['dnplayer.exe']
    if backend == 'mumu':
        names += ['MuMuPlayer.exe', 'MuMuVMMHeadless.exe']
    deadline = time.time() + 20
    while time.time() < deadline:
        if not any(_proc_alive(n) for n in names):
            _say('模拟器进程已全部退出')
            return True
        time.sleep(1)
    for n in names:
        if _proc_alive(n):
            _run_hidden(['taskkill', '/IM', n, '/F'], 15)
            _say('模拟器未按时退出，已强制结束 %s' % n)
    time.sleep(2)
    ok = not any(_proc_alive(n) for n in names)
    _say('模拟器关闭结果：%s' % ('已全部退出' if ok else '仍有残留进程'))
    return ok


def do_shutdown(seconds=180, reason=''):
    """下发系统关机（带倒计时，可用 shutdown /a 撤销）。"""
    msg = '阴阳师助手：%s，%d 秒后关机（shutdown /a 可撤销）' % (
        reason or '任务完成', int(seconds))
    try:
        subprocess.run(['shutdown', '/s', '/t', str(int(seconds)), '/c', msg],
                       capture_output=True, text=True, creationflags=NO_WINDOW)
        return True
    except Exception:
        return False


def abort_shutdown():
    try:
        subprocess.run(['shutdown', '/a'], capture_output=True, text=True,
                       creationflags=NO_WINDOW)
        return True
    except Exception:
        return False


class App:
    def __init__(self, root):
        self.root = root
        self.cfg = load_config()
        self.adb_path = self.cfg.get('adb_path')
        self.current_device = self.cfg.get('current_device', '')
        # 模拟器后端：ld（雷电）/ mumu（MuMu）；auto 时按 adb 设备探测
        self.backend = self._resolve_backend()
        BACKEND['name'] = self.backend
        if emu:
            self.adb_path = emu.adb_for(self.backend, self.adb_path)

        root.title('阴阳师助手')
        # 高 DPI：按物理 DPI 放大窗口与自绘控件，避免系统位图拉伸导致发虚
        self.scale = _screen_scale(root)
        RoundedButton.SCALE = self.scale
        SegmentedControl.SCALE = self.scale
        try:
            root.tk.call('tk', 'scaling', root.winfo_fpixels('1i') / 72.0)
        except Exception:
            pass
        root.geometry('%dx%d' % (int(1040 * self.scale), int(700 * self.scale)))
        root.minsize(int(880 * self.scale), int(580 * self.scale))
        root.configure(bg=C_BG)

        # 自动启动编排状态（须在建页面前初始化，启动页构建时会读取）
        self._jstop = None
        self._jworkers = {}      # serial -> JiyangEngine
        self._jthreads = {}      # serial -> Thread
        self._j_pending = False  # 本轮是否进行中
        self._j_checkvars = {}   # index -> BooleanVar
        self._j_canvas = None
        self._j_list_frame = None

        # 日常事务引擎状态：签到 / 吉闻 / 经验妖怪
        self._sstop = None
        self._sworker = None
        self._sthread = None
        self._lstop = None
        self._lworker = None
        self._lthread = None
        self._estop = None
        self._eworker = None
        self._ethread = None

        # 关机计划状态（须在建页面前初始化，工具页会读取）
        self._sd_mode = 'off'        # off / task（完成后关机）/ timer（定时关机）
        self._sd_deadline = None
        self._sd_grace = 180         # 关机前可撤销倒计时（秒）
        self._sd_close_emu = True    # 关机前关闭模拟器
        self._sd_on_error = True     # 任务异常结束也关机
        self._sd_firing = False      # 正在执行关机流程，防重入
        self._tasks = []             # 任务运行登记簿：[{label, threads, stop, proc}]

        self._load_bottom_bg()
        self._build_style()
        self._build_topbar()
        self._build_notebook()
        self._build_bottom()

        # F6 停止契灵挂机（窗口聚焦时生效；全局热键后续接 pynput）
        root.bind('<F6>', lambda e: self.stop_keiling())
        self.refresh_adb_display()
        self._show_current_device()

        # 定时提醒状态 + 每秒轮询
        self.rem_active = False
        self.rem_mode = 'count'
        self.rem_target = None
        self.root.after(1000, self.check_reminder)
        # 关机计划每秒巡检：登记的任务是否跑完、定时是否到点
        self.root.after(2000, self._sd_tick)

    # ---------- 底部背景图 ----------
    def _load_bottom_bg(self):
        self.bg_tk = None
        path = os.path.join(ASSETS, 'bg.png')
        if os.path.exists(path):
            try:
                im = Image.open(path).convert('RGBA')
                self._bg_src = im
            except Exception:
                self._bg_src = None
        else:
            self._bg_src = None

    def _paint_bottom(self, event=None):
        # 底部背景条仅在窗口宽度真正变化时重绘，避免切换选项卡反复缩放大图
        if not self._bg_src:
            return
        w = self.root.winfo_width()
        if w == getattr(self, '_bg_w', None) or w <= 1:
            return
        self._bg_w = w
        h = int(90 * getattr(self, 'scale', 1.0))
        im = self._bg_src.resize((w, h), Image.LANCZOS)
        self.bg_tk = ImageTk.PhotoImage(im)
        self.bg_label.config(image=self.bg_tk)

    # ---------- 样式 ----------
    def _build_style(self):
        st = ttk.Style()
        try:
            st.theme_use('clam')
        except Exception:
            pass
        st.configure('TNotebook', background=C_BG, borderwidth=0)
        # 未选中：偏小、灰；选中：内边距加大、金色白字突出（字号固定，切换不重排）
        s = getattr(self, 'scale', 1.0)
        st.configure('TNotebook.Tab', background=C_CARD, foreground=C_SUB,
                     borderwidth=0, padding=(int(13 * s), int(6 * s)),
                     font=('Microsoft YaHei UI', 10))
        st.map('TNotebook.Tab',
               background=[('selected', C_BTN)],
               foreground=[('selected', '#ffffff')],
               padding=[('selected', (int(24 * s), int(11 * s)))])

        st.configure('TFrame', background=C_CARD)
        st.configure('TLabel', background=C_CARD, foreground=C_INK,
                     font=('Microsoft YaHei UI', 10))
        # 统一下拉框：米白底 + 浅棕边，去掉系统灰方框
        st.configure('YH.TCombobox', fieldbackground=C_FIELD, background=C_FIELD,
                     foreground=C_INK, bordercolor=C_FIELD_BD, arrowcolor=C_INK,
                     lightcolor=C_FIELD, darkcolor=C_FIELD, padding=4,
                     relief='flat')
        st.map('YH.TCombobox',
               fieldbackground=[('readonly', C_FIELD)],
               background=[('readonly', C_FIELD)],
               bordercolor=[('focus', C_GOLD)],
               arrowcolor=[('active', C_GOLD)])

    # ---------- 顶栏 ----------
    def _build_topbar(self):
        bar = tk.Frame(self.root, bg=C_BG, height=50)
        bar.pack(fill='x', side='top', padx=14, pady=(10, 4))
        tk.Label(bar, text='阴阳师助手', bg=C_BG, fg=C_GOLD,
                 font=('Microsoft YaHei UI', 16, 'bold')).pack(side='left')

        self.var_topmost = tk.BooleanVar(value=self.cfg.get('topmost', False))
        chk = tk.Checkbutton(bar, text='窗口置顶', bg=C_BG, fg=C_INK,
                             selectcolor=C_CARD, activebackground=C_BG,
                             variable=self.var_topmost, command=self.toggle_topmost)
        chk.pack(side='right')

    # ---------- 选项卡 ----------
    def _build_notebook(self):
        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill='both', expand=True, padx=14, pady=4)
        for name, desc in GAMEMODES:
            if name == '御魂':
                self.nb.add(self._build_yuhun_page(name, desc), text=name)
            elif name == '百鬼夜行':
                self.nb.add(self._build_hya_page(name, desc), text=name)
            else:
                self.nb.add(self._build_game_page(name, desc), text=name)
        self.nb.add(self._build_tools_page(), text='通用工具')
        self.nb.add(self._build_shutdown_page(), text='关机计划')

    # ---------- 关机计划页（通用功能） ----------
    def _build_shutdown_page(self):
        f = ttk.Frame(self.nb)
        inner = tk.Frame(f, bg=C_CARD)
        inner.pack(fill='both', expand=True, padx=22, pady=16)

        tk.Label(inner, text='关机计划', bg=C_CARD, fg=C_GOLD,
                 font=('Microsoft YaHei UI', 13, 'bold')).pack(anchor='w')
        tk.Label(inner,
                 text='对所有玩法生效：御魂 / 契灵 / 自动启动 / 道馆 / 结界突破 / 御灵 / 签到·吉闻·经验 / 百鬼夜行。\n'
                      '触发后先停引擎、关模拟器，再由系统倒计时关机；倒计时期间点「取消关机」可撤销。',
                 bg=C_CARD, fg=C_SUB, font=('Microsoft YaHei UI', 9),
                 justify='left').pack(anchor='w', pady=(2, 12))

        row = tk.Frame(inner, bg=C_CARD)
        row.pack(anchor='w', pady=(0, 10))
        tk.Label(row, text='触发方式:', bg=C_CARD, fg=C_INK,
                 font=('Microsoft YaHei UI', 10)).pack(side='left')
        self.sd_mode = tk.StringVar(value='关闭')
        self.sd_seg = SegmentedControl(row, self.sd_mode,
                                       ('关闭', '完成后关机', '定时关机'),
                                       seg_w=88, on_change=self._sd_mode_changed)
        self.sd_seg.pack(side='left', padx=(10, 0))

        row2 = tk.Frame(inner, bg=C_CARD)
        row2.pack(anchor='w', pady=(0, 10))
        tk.Label(row2, text='定时:', bg=C_CARD, fg=C_INK,
                 font=('Microsoft YaHei UI', 10)).pack(side='left')
        self.sd_min = styled_entry(row2, width=8)
        self.sd_min.pack(side='left', padx=(10, 4), ipady=3)
        self.sd_min.insert(0, '120')
        tk.Label(row2, text='分钟后关机（选「定时关机」时生效）', bg=C_CARD, fg=C_SUB,
                 font=('Microsoft YaHei UI', 9)).pack(side='left')

        row3 = tk.Frame(inner, bg=C_CARD)
        row3.pack(anchor='w', pady=(0, 10))
        self.var_sd_emu = tk.BooleanVar(value=self._sd_close_emu)
        tk.Checkbutton(row3, text='关机前关闭模拟器', bg=C_CARD, fg=C_INK,
                       selectcolor=C_CARD, activebackground=C_CARD,
                       variable=self.var_sd_emu).pack(side='left')
        self.var_sd_err = tk.BooleanVar(value=self._sd_on_error)
        tk.Checkbutton(row3, text='任务异常结束也关机', bg=C_CARD, fg=C_INK,
                       selectcolor=C_CARD, activebackground=C_CARD,
                       variable=self.var_sd_err).pack(side='left', padx=(16, 0))
        tk.Label(row3, text='（手动点「停止」不会触发关机）', bg=C_CARD, fg=C_SUB,
                 font=('Microsoft YaHei UI', 9)).pack(side='left', padx=(10, 0))

        row4 = tk.Frame(inner, bg=C_CARD)
        row4.pack(anchor='w', pady=(4, 0))
        RoundedButton(row4, '启用', width=100, height=34,
                      command=self._sd_apply).pack(side='left', padx=(0, 10))
        RoundedButton(row4, '取消计划', width=110, height=34,
                      fill='#9a8f7a', hover='#ab9f8a',
                      command=self._sd_cancel).pack(side='left')

        self.sd_status = tk.Label(inner, text='关机计划未设置', bg=C_CARD, fg=C_INK,
                                  font=('Microsoft YaHei UI', 10),
                                  justify='left', wraplength=780)
        self.sd_status.pack(anchor='w', pady=(14, 0))

        tk.Label(inner,
                 text='关机宽限 180 秒：系统倒计时期间可撤销（下面的按钮 / 命令行 shutdown /a 均可）。',
                 bg=C_CARD, fg=C_SUB, font=('Microsoft YaHei UI', 9)).pack(anchor='w', pady=(8, 0))
        RoundedButton(inner, '取消关机（shutdown /a）', width=210, height=32, radius=12,
                      fill='#9a8f7a', hover='#ab9f8a',
                      command=self._sd_abort).pack(anchor='w', pady=(8, 0))
        return f

    # ---------- 御魂面板：模式 / 命名队伍 / 次数 ----------
    def _build_yuhun_page(self, name, desc):
        f = ttk.Frame(self.nb)
        inner = tk.Frame(f, bg=C_CARD)
        inner.pack(fill='both', expand=True, padx=22, pady=14)

        tk.Label(inner, text=name, bg=C_CARD, fg=C_GOLD,
                 font=('Microsoft YaHei UI', 13, 'bold')).pack(anchor='w')
        tk.Label(inner, text=desc, bg=C_CARD, fg=C_SUB,
                 font=('Microsoft YaHei UI', 9)).pack(anchor='w', pady=(2, 10))

        # 模式
        mrow = tk.Frame(inner, bg=C_CARD)
        mrow.pack(anchor='w', pady=(0, 6))
        tk.Label(mrow, text='模式:', bg=C_CARD, fg=C_INK,
                 font=('Microsoft YaHei UI', 10)).pack(side='left')
        self.yh_mode = tk.StringVar(value=self.cfg.get('yuhun_mode', '单人'))
        self.yh_mode_seg = SegmentedControl(mrow, self.yh_mode, ('单人', '双人', '三人'),
                                            on_change=self._yh_mode_changed)
        self.yh_mode_seg.pack(side='left', padx=(10, 0))

        # 队伍（双人/三人可用）
        self.yh_team_row = tk.Frame(inner, bg=C_CARD)
        self.yh_team_row.pack(anchor='w', pady=(0, 6))
        tk.Label(self.yh_team_row, text='队伍:', bg=C_CARD, fg=C_INK,
                 font=('Microsoft YaHei UI', 10)).pack(side='left')
        self.yh_team = tk.StringVar()
        self.yh_team_box = ttk.Combobox(self.yh_team_row, textvariable=self.yh_team,
                                        width=20, state='readonly',
                                        style='YH.TCombobox')
        self.yh_team_box.pack(side='left', padx=6)
        RoundedButton(self.yh_team_row, '新建队伍', width=96, height=30,
                      command=self._yh_new_team).pack(side='left', padx=(4, 6))
        RoundedButton(self.yh_team_row, '删除队伍', width=96, height=30,
                      fill='#9a8f7a', hover='#ab9f8a',
                      command=self._yh_del_team).pack(side='left')

        # 次数 + 开始/停止
        row = tk.Frame(inner, bg=C_CARD)
        row.pack(anchor='w', pady=(8, 0))
        tk.Label(row, text='挑战次数（0=无限）:', bg=C_CARD, fg=C_INK,
                 font=('Microsoft YaHei UI', 10)).pack(side='left')
        ent = styled_entry(row, width=10)
        ent.pack(side='left', padx=8, ipady=3)
        ent.insert(0, str(self.cfg.get('rounds_御魂', 0)))
        self.yh_ent = ent

        btns = tk.Frame(inner, bg=C_CARD)
        btns.pack(anchor='w', pady=(14, 0))
        RoundedButton(btns, '开始', width=110, height=36,
                      command=lambda: self.start_yuhun(ent)).pack(side='left', padx=(0, 10))
        RoundedButton(btns, '停止', width=110, height=36, fill='#9a8f7a', hover='#ab9f8a',
                      command=self.stop_yuhun).pack(side='left')

        self.yh_tip = tk.Label(inner, text='', bg=C_CARD, fg=C_SUB,
                               font=('Microsoft YaHei UI', 9), justify='left')
        self.yh_tip.pack(anchor='w', pady=(16, 0))

        self._yh_refresh_teams()
        self._yh_mode_changed()
        return f

    # 单个玩法面板：统一次数框 + 开始/停止（占位）
    def _build_game_page(self, name, desc):
        f = ttk.Frame(self.nb)
        f.configure(style='TFrame')
        inner = tk.Frame(f, bg=C_CARD)
        inner.pack(fill='both', expand=True, padx=22, pady=18)

        tk.Label(inner, text=name, bg=C_CARD, fg=C_GOLD,
                 font=('Microsoft YaHei UI', 13, 'bold')).pack(anchor='w')
        tk.Label(inner, text=desc, bg=C_CARD, fg=C_SUB,
                 font=('Microsoft YaHei UI', 9)).pack(anchor='w', pady=(2, 14))

        ent = None
        if name not in ('自动启动', '秘闻/日常'):
            row = tk.Frame(inner, bg=C_CARD)
            row.pack(anchor='w')
            tk.Label(row, text='挑战次数（0=无限）:', bg=C_CARD, fg=C_INK).pack(side='left')
            ent = styled_entry(row, width=10)
            ent.pack(side='left', padx=8, ipady=3)
            if name.startswith('道馆'):
                cfg_key = 'rounds_道馆'
            elif name == '结界突破':
                cfg_key = 'rounds_结界突破'
            else:
                cfg_key = 'rounds_' + name
            ent.insert(0, str(self.cfg.get(cfg_key, 0)))
        if name == '结界突破':
            mrow = tk.Frame(inner, bg=C_CARD)
            mrow.pack(anchor='w', pady=(12, 0))
            tk.Label(mrow, text='突破类型:', bg=C_CARD, fg=C_INK).pack(side='left')
            self.j_mode = tk.StringVar(value=self.cfg.get('jiejie_mode', '寮突破'))
            SegmentedControl(mrow, self.j_mode, ('寮突破', '个人突破'),
                             on_change=self._j_mode_changed).pack(side='left', padx=(10, 0))
        if name == '自动启动':
            lrow = tk.Frame(inner, bg=C_CARD)
            lrow.pack(anchor='w')
            tk.Label(lrow, text='窗口排列:', bg=C_CARD, fg=C_INK,
                     font=('Microsoft YaHei UI', 10)).pack(side='left')
            _lay = self.cfg.get('jiyang_layout', '每排四个')
            if _lay in ('一排四个',):
                _lay = '每排四个'
            elif _lay in ('两排两个',):
                _lay = '每排两个'
            self.j_layout = tk.StringVar(value=_lay)
            self.j_layout_seg = SegmentedControl(lrow, self.j_layout,
                                                 LAYOUT_OPTIONS,
                                                 on_change=self._j_layout_changed)
            self.j_layout_seg.pack(side='left', padx=(10, 0))

        if name == '契灵':
            krow = tk.Frame(inner, bg=C_CARD)
            krow.pack(anchor='w', pady=(12, 0))
            tk.Label(krow, text='模式:', bg=C_CARD, fg=C_INK,
                     font=('Microsoft YaHei UI', 10)).pack(side='left')
            self.kl_mode = tk.StringVar(value=self.cfg.get('keiling_mode', '单人'))
            SegmentedControl(krow, self.kl_mode, ('单人', '双人'),
                             on_change=self._kl_mode_changed).pack(side='left', padx=(10, 0))
            self.kl_team_row = tk.Frame(inner, bg=C_CARD)
            tk.Label(self.kl_team_row, text='双人队伍:', bg=C_CARD, fg=C_INK,
                     font=('Microsoft YaHei UI', 10)).pack(side='left')
            self.kl_team = tk.StringVar()
            self.kl_team_box = ttk.Combobox(self.kl_team_row, textvariable=self.kl_team,
                                            width=18, state='readonly',
                                            style='YH.TCombobox')
            self.kl_team_box.pack(side='left', padx=6)
            RoundedButton(self.kl_team_row, '新建', width=72, height=30,
                          command=lambda: self._yh_new_team('双人')).pack(side='left', padx=(2, 6))
            RoundedButton(self.kl_team_row, '删除', width=72, height=30,
                          fill='#9a8f7a', hover='#ab9f8a',
                          command=self._kl_del_team).pack(side='left')
            # 角色分配：直接选「谁是队长、谁是队员」，写回该队伍的 role 字段，
            # 与御魂页「新建队伍」里的角色下拉口径一致（队长只能 1 个）
            self.kl_role_row = tk.Frame(inner, bg=C_CARD)
            tk.Label(self.kl_role_row, text='队长:', bg=C_CARD, fg=C_INK,
                     font=('Microsoft YaHei UI', 10)).pack(side='left')
            self.kl_cap = tk.StringVar()
            self.kl_cap_box = ttk.Combobox(self.kl_role_row, textvariable=self.kl_cap,
                                           width=22, state='readonly',
                                           style='YH.TCombobox')
            self.kl_cap_box.pack(side='left', padx=(6, 14))
            self.kl_cap_box.bind('<<ComboboxSelected>>', self._kl_role_changed)
            tk.Label(self.kl_role_row, text='队员:', bg=C_CARD, fg=C_INK,
                     font=('Microsoft YaHei UI', 10)).pack(side='left')
            self.kl_mem = tk.StringVar()
            self.kl_mem_box = ttk.Combobox(self.kl_role_row, textvariable=self.kl_mem,
                                           width=22, state='readonly',
                                           style='YH.TCombobox')
            self.kl_mem_box.pack(side='left', padx=6)
            self.kl_mem_box.bind('<<ComboboxSelected>>', self._kl_role_changed)
            self.kl_team_box.bind('<<ComboboxSelected>>',
                                  lambda e=None: self._kl_roles_refresh())
            self.kl_ent = ent
            # 键盘快捷键：F5 开始 / F6 停止（自绘圆角按钮对某些合成点击不响应，留个可靠入口）
            try:
                self.root.bind_all('<F5>', lambda e=None: self.start_keiling(self.kl_ent))
                self.root.bind_all('<F6>', lambda e=None: self.stop_keiling())
            except Exception:
                pass
            self._kl_refresh_teams()
            self._kl_mode_changed()

        if name != '秘闻/日常':
            btns = tk.Frame(inner, bg=C_CARD)
            btns.pack(anchor='w', pady=(16, 0))
            start_cmd = (lambda: self.start_keiling(ent)) if name == '契灵' \
                else (lambda: self.start_jiyang(ent)) if name == '自动启动' \
                else (lambda: self.start_daoguan(ent)) if name.startswith('道馆') \
                else (lambda: self.start_jiejie(ent)) if name == '结界突破' \
                else (lambda: self.start_yuling(ent)) if name == '御灵' \
                else (lambda: self.on_start(name, ent))
            stop_cmd = (lambda: self.stop_keiling()) if name == '契灵' \
                else (lambda: self.stop_jiyang()) if name == '自动启动' \
                else (lambda: self.stop_daoguan()) if name.startswith('道馆') \
                else (lambda: self.stop_jiejie()) if name == '结界突破' \
                else (lambda: self.stop_yuling()) if name == '御灵' \
                else (lambda: self.on_stop('手动停止'))
            RoundedButton(btns, '开始', width=110, height=36,
                          command=start_cmd).pack(side='left', padx=(0, 10))
            RoundedButton(btns, '停止', width=110, height=36, fill='#9a8f7a', hover='#ab9f8a',
                          command=stop_cmd).pack(side='left')

        if name == '自动启动':
            tk.Frame(inner, bg=C_LINE, height=1).pack(fill='x', pady=(20, 0))
            head = tk.Frame(inner, bg=C_CARD)
            head.pack(fill='x', pady=(14, 6))
            tk.Label(head, text='选择启动实例（可多选）：', bg=C_CARD, fg=C_INK,
                     font=('Microsoft YaHei UI', 10, 'bold')).pack(side='left')
            RoundedButton(head, '刷新', width=80, height=30,
                          command=self._refresh_jiyang_instances).pack(side='right')
            list_wrap = tk.Frame(inner, bg=C_CARD)
            list_wrap.pack(fill='x')
            self._j_canvas = tk.Canvas(list_wrap, bg=C_CARD, highlightthickness=0,
                                       height=176)
            sb = ttk.Scrollbar(list_wrap, orient='vertical',
                               command=self._j_canvas.yview)
            self._j_canvas.configure(yscrollcommand=sb.set)
            sb.pack(side='right', fill='y')
            self._j_canvas.pack(side='left', fill='x', expand=True)
            self._j_list_frame = tk.Frame(self._j_canvas, bg=C_CARD)
            self._j_canvas.create_window((0, 0), window=self._j_list_frame,
                                         anchor='nw')
            self._j_list_frame.bind(
                '<Configure>',
                lambda e: self._j_canvas.configure(
                    scrollregion=self._j_canvas.bbox('all')))
            self._rebuild_jiyang_list()
            bar = tk.Frame(inner, bg=C_CARD)
            bar.pack(anchor='w', pady=(8, 0))
            RoundedButton(bar, '全选', width=80, height=30,
                          command=self._j_select_all).pack(side='left', padx=(0, 8))
            RoundedButton(bar, '清空', width=80, height=30, fill='#9a8f7a',
                          hover='#ab9f8a', command=self._j_clear_all).pack(side='left')
            pbar = tk.Frame(inner, bg=C_CARD)
            pbar.pack(anchor='w', pady=(12, 0))
            tk.Label(pbar, text='预设：', bg=C_CARD, fg=C_INK).pack(side='left')
            self._j_preset_var = tk.StringVar()
            self._j_preset_box = ttk.Combobox(pbar, width=15,
                                               textvariable=self._j_preset_var,
                                               state='readonly')
            self._j_preset_box.pack(side='left', padx=6)
            RoundedButton(pbar, '应用预设', width=90, height=30,
                          command=self._j_apply_preset).pack(side='left', padx=(0, 8))
            self._j_preset_name = styled_entry(pbar, width=10)
            self._j_preset_name.pack(side='left', padx=6)
            RoundedButton(pbar, '存为预设', width=90, height=30,
                          command=self._j_save_preset).pack(side='left')
            self._refresh_preset_box()
            tk.Label(inner,
                text='※ 流程：拉起实例→主页开游戏→跳过CG→进入游戏→等待进入庭院后停止。',
                bg=C_CARD, fg=C_SUB, font=('Microsoft YaHei UI', 9)).pack(anchor='w', pady=(18, 0))
        elif name.startswith('道馆'):
            tk.Frame(inner, bg=C_LINE, height=1).pack(fill='x', pady=(20, 0))
            sub = tk.Frame(inner, bg=C_CARD)
            sub.pack(anchor='w', pady=(14, 0))
            RoundedButton(sub, '道馆突破', width=110, height=34,
                          command=self.on_daoguan_tupo).pack(side='left')
            tk.Label(inner, text='※ 道馆连续攻破：右下「准备/挑战」亮起即点，胜利直接进下一场继续点；'
                                 '失败自动点空白2次退回主页面再点挑战。次数框为点击次数（0=无限）。\n'
                                 '※ 道馆突破：脚本内容待接入。',
                     bg=C_CARD, fg=C_SUB, font=('Microsoft YaHei UI', 9), wraplength=620,
                     justify='left').pack(anchor='w', pady=(14, 0))
        elif name == '结界突破':
            tk.Label(inner, text='※ 脚本流程：对手列表自动点选 → 阵容弹窗点「进攻」→ 等待自动战斗结算 → '
                                 '点空白返回列表 → 换下一张；带「破」纸标或金红箭头标注的对手自动跳过，'
                                 '一轮无可打对手自动停止。次数框填目标场数（0=无限）。',
                     bg=C_CARD, fg=C_SUB, font=('Microsoft YaHei UI', 9), wraplength=620,
                     justify='left').pack(anchor='w', pady=(14, 0))
            tk.Label(inner, text='【使用说明】\n'
                                 '1. 先用上方「突破类型」选择：寮突破（寮内对手，2列4行）或个人突破（个人对手，3列3行9人）。\n'
                                 '2. 在模拟器进入对应突破列表页，停在对手卡片页，不要停在战斗画面或阵容弹窗里。\n'
                                 '3. 填好挑战次数（0=无限），点「开始」挂机；中途要停止，点本页「停止」即可。',
                     bg=C_CARD, fg=C_INK, font=('Microsoft YaHei UI', 9), wraplength=620,
                     justify='left').pack(anchor='w', pady=(12, 0))
        elif name == '秘闻/日常':
            self._build_daily_engines(inner)
        elif name == '御灵':
            tk.Label(inner, text='※ 御灵挂机已接入：准备页自动点挑战、自动战斗，次数框填目标场数（0=无限）。',
                     bg=C_CARD, fg=C_SUB, font=('Microsoft YaHei UI', 9)).pack(anchor='w', pady=(26, 0))
        elif name != '契灵':
            tk.Label(inner, text='※ 此功能尚未接入运行脚本，按钮为占位。',
                     bg=C_CARD, fg=C_SUB, font=('Microsoft YaHei UI', 9)).pack(anchor='w', pady=(26, 0))
        return f

    # ---------- 日常事务子引擎控件：签到 / 吉闻 / 经验妖怪 ----------
    def _build_daily_engines(self, inner):
        items = [
            ('商店签到', 'rounds_签到', self.start_sign, self.stop_sign),
            ('好友吉闻', 'rounds_吉闻', self.start_luck, self.stop_luck),
            ('经验妖怪', 'rounds_经验妖怪', self.start_exp, self.stop_exp),
        ]
        for label, cfg_key, start_fn, stop_fn in items:
            row = tk.Frame(inner, bg=C_CARD)
            row.pack(anchor='w', pady=(10, 0))
            tk.Label(row, text=label, bg=C_CARD, fg=C_INK, width=10,
                     font=('Microsoft YaHei UI', 10, 'bold')).pack(side='left')
            ent = styled_entry(row, width=8)
            ent.pack(side='left', padx=(6, 8), ipady=3)
            ent.insert(0, str(self.cfg.get(cfg_key, 0)))
            RoundedButton(row, '开始', width=90, height=32,
                          command=lambda e=ent, s=start_fn: s(e)).pack(side='left', padx=(0, 8))
            RoundedButton(row, '停止', width=90, height=32, fill='#9a8f7a', hover='#ab9f8a',
                          command=stop_fn).pack(side='left')
        tk.Label(inner,
                 text='※ 签到/吉闻为日常领奖，经验妖怪自动建房挂机；落点坐标与识别模板待 1080p 真机帧标定后启用，'
                      '未标定前点开始不会执行点击。',
                 bg=C_CARD, fg=C_SUB, font=('Microsoft YaHei UI', 9), wraplength=620,
                 justify='left').pack(anchor='w', pady=(16, 0))

    # ---------- 百鬼夜行面板（接入 OAS v1.6 正式版，跟随模拟器后端） ----------
    def _build_hya_page(self, name, desc):
        f = ttk.Frame(self.nb)
        f.configure(style='TFrame')
        inner = tk.Frame(f, bg=C_CARD)
        inner.pack(fill='both', expand=True, padx=22, pady=14)

        tk.Label(inner, text=name, bg=C_CARD, fg=C_GOLD,
                 font=('Microsoft YaHei UI', 13, 'bold')).pack(anchor='w')
        tk.Label(inner, text=desc, bg=C_CARD, fg=C_SUB, justify='left',
                 font=('Microsoft YaHei UI', 9)).pack(anchor='w', pady=(2, 8))

        row = tk.Frame(inner, bg=C_CARD)
        row.pack(anchor='w', pady=(0, 4))
        tk.Label(row, text='设备:', bg=C_CARD, fg=C_INK,
                 font=('Microsoft YaHei UI', 10)).pack(side='left')
        self.hya_dev = ttk.Combobox(row, width=24, style='YH.TCombobox')
        self.hya_dev.pack(side='left', padx=(6, 8), ipady=2)
        RoundedButton(row, '刷新设备', width=88, height=28, radius=10,
                      command=self._hya_refresh).pack(side='left')

        row2 = tk.Frame(inner, bg=C_CARD)
        row2.pack(anchor='w', pady=(4, 4))
        tk.Label(row2, text='阴阳师:', bg=C_CARD, fg=C_INK,
                 font=('Microsoft YaHei UI', 10)).pack(side='left')
        self.hya_ony = ttk.Combobox(row2, width=10, state='readonly',
                                    style='YH.TCombobox',
                                    values=['源赖光', '藤原道长', '晴明', '神乐', '源博雅', '八百比丘尼'])
        self.hya_ony.set(self.cfg.get('hya_onmyoji', '神乐'))
        self.hya_ony.pack(side='left', padx=(6, 16))
        tk.Label(row2, text='票数（建议 5）:', bg=C_CARD, fg=C_INK,
                 font=('Microsoft YaHei UI', 10)).pack(side='left')
        ent = styled_entry(row2, width=8)
        ent.pack(side='left', padx=(6, 0), ipady=3)
        ent.insert(0, str(self.cfg.get('rounds_百鬼夜行', 5)))

        btns = tk.Frame(inner, bg=C_CARD)
        btns.pack(anchor='w', pady=(8, 6))
        RoundedButton(btns, '开始', width=110, height=34,
                      command=lambda: self.start_hyakki(ent)).pack(side='left', padx=(0, 10))
        RoundedButton(btns, '停止', width=110, height=34, fill='#9a8f7a', hover='#ab9f8a',
                      command=self.stop_hyakki).pack(side='left')

        logbox = tk.Frame(inner, bg=C_FIELD_BD)
        logbox.pack(fill='both', expand=True, pady=(6, 0))
        self.hya_log = tk.Text(logbox, height=12, bg=C_FIELD, fg=C_INK, relief='flat',
                               font=('Consolas', 9), wrap='none', insertbackground=C_INK)
        ys = ttk.Scrollbar(logbox, orient='vertical', command=self.hya_log.yview)
        self.hya_log.configure(yscrollcommand=ys.set)
        ys.pack(side='right', fill='y')
        self.hya_log.pack(side='left', fill='both', expand=True, padx=2, pady=2)

        self._hya_proc = None
        self._hya_log_path = None
        self._hya_off = 0
        self.root.after(400, self._hya_refresh)
        return f

    def _hya_refresh(self):
        adb = self.adb_path or self.locate_adb()
        if not adb:
            return
        if emu and BACKEND['name'] == 'mumu':
            for i in emu.list_instances('mumu'):
                try:
                    subprocess.run([adb, 'connect', i['serial']], capture_output=True,
                                   timeout=10, creationflags=0x08000000)
                except Exception:
                    pass
        devs = []
        try:
            out = subprocess.run([adb, 'devices'], capture_output=True, text=True, timeout=12,
                                 creationflags=0x08000000 if os.name == 'nt' else 0)
            for line in (out.stdout or '').splitlines()[1:]:
                parts = line.split()
                if len(parts) >= 2 and parts[1] == 'device':
                    devs.append(parts[0])
        except Exception:
            pass
        cur = self.hya_dev.get().strip()
        self.hya_dev['values'] = devs
        if cur:
            self.hya_dev.set(cur)
        elif devs:
            self.hya_dev.set(devs[0])

    def start_hyakki(self, ent):
        if getattr(self, '_hya_proc', None) is not None:
            messagebox.showinfo('提示', '百鬼夜行已经在运行，先停止再启动。')
            return
        serial = self.hya_dev.get().strip()
        if not serial:
            messagebox.showwarning('提示', '请先刷新设备或填写序列号（雷电 emulator-xxxx / MuMu 127.0.0.1:16384）。')
            return
        try:
            count = int(str(ent.get()).strip() or '5')
        except ValueError:
            count = 5
        count = max(1, count)
        onmyoji = (self.hya_ony.get() or '神乐').strip()
        self.cfg['rounds_百鬼夜行'] = count
        self.cfg['hya_onmyoji'] = onmyoji
        save_config(self.cfg)

        root = os.path.join(ROOT_YY, 'refs_oas')
        py = os.path.join(root, '.venv', 'Scripts', 'python.exe')
        runner = os.path.join(ROOT_YY, 'hya_tool', 'run_batch.py')
        if not os.path.exists(py):
            messagebox.showerror('提示', '找不到 refs_oas 的 venv：\n' + py)
            return
        if not os.path.exists(runner):
            messagebox.showerror('提示', '找不到批跑入口：\n' + runner)
            return

        log_dir = os.path.join(ROOT_YY, 'logs')
        try:
            os.makedirs(log_dir, exist_ok=True)
        except Exception:
            pass
        log_path = os.path.join(log_dir, '百鬼_%s.txt' % time.strftime('%Y%m%d_%H%M%S'))
        self._hya_log_path = log_path
        self._hya_off = 0
        try:
            self.hya_log.delete('1.0', 'end')
        except Exception:
            pass

        flags = 0x08000000 if os.name == 'nt' else 0
        self._hya_stop = threading.Event()
        try:
            self._hya_proc = subprocess.Popen(
                [py, '-u', runner, '--serial', serial, '--count', str(count),
                 '--onmyoji', onmyoji, '--log', log_path],
                cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=flags)
        except Exception as e:
            self._hya_proc = None
            messagebox.showerror('提示', '启动失败：%s' % e)
            return
        self.set_status('百鬼夜行运行中（%d 票，%s）…' % (count, serial))
        self._reg_task('百鬼夜行', None, self._hya_stop, self._hya_proc)
        self.root.after(600, self._hya_tail)

    def _hya_tail(self):
        path = getattr(self, '_hya_log_path', None)
        if path and os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8', errors='ignore') as fp:
                    fp.seek(self._hya_off)
                    chunk = fp.read()
                    self._hya_off = fp.tell()
                if chunk:
                    self.hya_log.insert('end', chunk)
                    self.hya_log.see('end')
            except Exception:
                pass
        p = getattr(self, '_hya_proc', None)
        if p is None:
            return
        if p.poll() is None:
            self.root.after(800, self._hya_tail)
        else:
            self._hya_proc = None
            self.set_status('百鬼夜行已结束（退出码 %s）' % p.returncode)

    def stop_hyakki(self):
        if getattr(self, '_hya_stop', None):
            self._hya_stop.set()   # 标记为手动停止，关机计划不会因此触发
        p = getattr(self, '_hya_proc', None)
        if p is None:
            self.set_status('百鬼夜行未在运行')
            return
        try:
            subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'],
                           capture_output=True,
                           creationflags=0x08000000 if os.name == 'nt' else 0)
        except Exception:
            pass
        self._hya_proc = None
        self.set_status('已停止百鬼夜行')

    # ---------- 通用工具页 ----------
    def _build_tools_page(self):
        f = ttk.Frame(self.nb)
        inner = tk.Frame(f, bg=C_CARD)
        inner.pack(fill='both', expand=True, padx=22, pady=18)

        tk.Label(inner, text='ADB 设备管理', bg=C_CARD, fg=C_GOLD,
                 font=('Microsoft YaHei UI', 13, 'bold')).pack(anchor='w')
        adb_row = tk.Frame(inner, bg=C_CARD)
        adb_row.pack(anchor='w', pady=(4, 8))
        self.lbl_adb = tk.Label(adb_row, text='adb 路径: 未定位', bg=C_CARD, fg=C_INK)
        self.lbl_adb.pack(side='left')
        RoundedButton(adb_row, '自动定位', width=96, height=32, radius=12,
                      command=self.locate_adb).pack(side='left', padx=10)

        sim_row = tk.Frame(inner, bg=C_CARD)
        sim_row.pack(anchor='w', pady=(0, 8))
        tk.Label(sim_row, text='模拟器:', bg=C_CARD, fg=C_INK,
                 font=('Microsoft YaHei UI', 10)).pack(side='left')
        self.sim_var = tk.StringVar(
            value={'ld': '雷电', 'mumu': 'MuMu'}.get(self.backend, '自动'))
        self.sim_box = ttk.Combobox(sim_row, textvariable=self.sim_var, width=8,
                                    state='readonly', style='YH.TCombobox',
                                    values=['自动', '雷电', 'MuMu'])
        self.sim_box.pack(side='left', padx=(6, 6))
        self.sim_box.bind('<<ComboboxSelected>>', self._sim_changed)
        tk.Label(sim_row, text='（切换后自动换 adb 路径与实例列表；两后端统一 1280×720）',
                 bg=C_CARD, fg=C_SUB, font=('Microsoft YaHei UI', 9)).pack(side='left')

        self.dev_list = tk.Listbox(inner, height=5, bg=C_CARD, fg=C_INK,
                                    relief='solid', bd=1, selectbackground=C_BTN,
                                    selectforeground='#ffffff', font=('Microsoft YaHei UI', 10))
        self.dev_list.pack(fill='x', pady=6)
        dev_btn = tk.Frame(inner, bg=C_CARD)
        dev_btn.pack(anchor='w')
        RoundedButton(dev_btn, '刷新设备', width=96, height=32, radius=12,
                      command=self.list_devices).pack(side='left', padx=(0, 10))
        RoundedButton(dev_btn, '设为当前设备', width=116, height=32, radius=12,
                      command=self.set_current_device).pack(side='left')

        tk.Label(inner, text='定时提醒', bg=C_CARD, fg=C_GOLD,
                 font=('Microsoft YaHei UI', 13, 'bold')).pack(anchor='w', pady=(20, 0))

        # 倒计时：输入分钟数，到点弹窗
        rem_row = tk.Frame(inner, bg=C_CARD)
        rem_row.pack(anchor='w', pady=2)
        tk.Label(rem_row, text='倒计时(分钟):', bg=C_CARD, fg=C_INK).pack(side='left')
        self.rem_min = styled_entry(rem_row, width=8)
        self.rem_min.pack(side='left', padx=4, ipady=3)
        RoundedButton(rem_row, '开始倒计时', width=104, height=30, radius=10,
                      command=self.start_countdown).pack(side='left', padx=4)

        # 固定时点：年-月-日 + 时:分，本机时间到点弹窗（指定日一次）
        clock_row = tk.Frame(inner, bg=C_CARD)
        clock_row.pack(anchor='w', pady=2)
        tk.Label(clock_row, text='固定时点（年-月-日 时:分）:', bg=C_CARD, fg=C_INK).pack(side='left')
        self.rem_date = styled_entry(clock_row, width=12)
        self.rem_date.pack(side='left', padx=4, ipady=3)
        self.rem_date.insert(0, time.strftime('%Y-%m-%d'))
        self.rem_clock = styled_entry(clock_row, width=7)
        self.rem_clock.pack(side='left', padx=4, ipady=3)
        RoundedButton(clock_row, '启用', width=64, height=30, radius=10,
                      command=self.start_clock).pack(side='left', padx=4)
        RoundedButton(clock_row, '取消', width=64, height=30, radius=10,
                      fill='#9a8f7a', hover='#ab9f8a',
                      command=self.cancel_reminder).pack(side='left', padx=4)

        self.rem_status = tk.Label(inner, text='提醒未设置', bg=C_CARD, fg=C_SUB,
                                   font=('Microsoft YaHei UI', 9))
        self.rem_status.pack(anchor='w', pady=2)

        tk.Label(inner, text='屏幕取色 / 坐标拾取', bg=C_CARD, fg=C_GOLD,
                 font=('Microsoft YaHei UI', 13, 'bold')).pack(anchor='w', pady=(20, 0))
        RoundedButton(inner, '截图点击拾取（占位）', width=160, height=34, radius=12,
                      command=lambda: self.todo('屏幕取色拾取')).pack(anchor='w', pady=6)
        return f

    # ---------- 底部条 + 状态栏 ----------
    def _build_bottom(self):
        self.bg_label = tk.Label(self.root, bg=C_BG, borderwidth=0)
        self.bg_label.place(relx=0, rely=1.0, anchor='sw', relwidth=1, height=90)
        self.root.bind('<Configure>', self._paint_bottom)

        self.lbl_status = tk.Label(self.root, text='就绪', bg=C_BG, fg=C_INK,
                                   anchor='w', font=('Microsoft YaHei UI', 9))
        self.lbl_status.place(x=14, rely=1.0, y=-28, anchor='w')
        self.lbl_dev = tk.Label(self.root, text='当前设备: 无', bg=C_BG, fg=C_GOLD,
                               anchor='e', font=('Microsoft YaHei UI', 9))
        self.lbl_dev.place(relx=1.0, x=-14, rely=1.0, y=-28, anchor='e')

    # ---------- 契灵挂机控制（单人 / 双人组队） ----------
    def start_keiling(self, ent):
        running = [t for t in getattr(self, '_kthreads', []) if t.is_alive()]
        if running or (getattr(self, '_kthread', None) and self._kthread.is_alive()):
            self.set_status('契灵挂机已在运行')
            return
        try:
            n = int(ent.get().strip() or '0')
        except ValueError:
            n = 0
        self.cfg['rounds_契灵'] = n
        save_config(self.cfg)
        adb = self.adb_path or self.locate_adb()
        if not adb:
            messagebox.showwarning('ADB', '未定位到 adb.exe，请先在「通用工具」页自动定位。')
            return

        mode = self.cfg.get('keiling_mode', '单人')
        try:
            mode = self.kl_mode.get()
        except Exception:
            pass

        workers = []
        if mode == '双人':
            try:
                team_name = self.kl_team.get()
            except Exception:
                team_name = self.cfg.get('keiling_team', '')
            self.cfg['keiling_team'] = team_name
            save_config(self.cfg)
            team = self.cfg.get('yuhun_teams', {}).get(team_name)
            if not team:
                messagebox.showwarning('队伍', '请先选择或新建双人队伍。')
                return
            for m in team.get('members', []):
                role = 'captain' if m.get('role') == '队长' else 'member'
                workers.append(KeilingTeamEngine(
                    adb, m['serial'], n,
                    self._klog, None, role, m.get('label', m['serial'])))
            # 队长/队员共享「结算已收尾」信号：队长结算后置位，队员据此优先推进结算页
            _sig = _TeamSig()
            for _w in workers:
                _w.sig = _sig
        else:
            if not self.current_device:
                messagebox.showwarning('设备', '请先在「通用工具」页选择当前设备。')
                return
            workers.append(KeilingEngine(adb, self.current_device, n,
                                         self._klog, None))

        self._kstop = threading.Event()
        for w in workers:
            w.stop = self._kstop

        def _wrap(worker, label):
            # 子线程异常兜底：pythonw 无控制台，不接住就会静默死掉、界面无任何日志
            import traceback as _tb
            try:
                worker.run()
            except Exception as e:
                self._klog(f'[{label}] 契灵引擎异常退出：{e}')
                self._klog(_tb.format_exc())
                try:
                    self.root.after(0, lambda lb=label: self.set_status(f'{lb} 契灵挂机异常退出'))
                except Exception:
                    pass

        self._kthreads = []
        for w in workers:
            label = getattr(w, 'tag', '') or '契灵'
            t = threading.Thread(target=_wrap, args=(w, label), daemon=True)
            t.start()
            self._kthreads.append(t)
        self._worker = workers[-1]
        self._reg_task('契灵', self._kthreads, self._kstop)
        target = n if n > 0 else '无限'
        if mode == '双人':
            self.set_status(f'契灵双人挂机运行中（{len(workers)} 个实例，目标 {target} 次）')
        else:
            self.set_status(f'契灵挂机运行中（目标 {target} 次）')

    def stop_keiling(self):
        if getattr(self, '_kstop', None):
            self._kstop.set()
        self.set_status('已停止契灵挂机')

    # ---------- 自动启动控制（多实例单次启动） ----------
    def _selected_jiyang_indexes(self):
        return [i for i, v in self._j_checkvars.items() if v.get()]

    def start_jiyang(self, ent=None):
        if self._j_pending:
            self.set_status('自动启动已有任务在跑')
            return
        adb = self.adb_path or self.locate_adb()
        if not adb:
            messagebox.showwarning('ADB', '未定位到 adb.exe，请先在「通用工具」页自动定位。')
            return
        idxs = self._selected_jiyang_indexes()
        if not idxs:
            messagebox.showinfo('提示', '请先勾选要启动的实例。')
            return
        # 勾选状态不持久化：仅按本次界面勾选或预设方案启动，不记住上次选择
        self._jstop = threading.Event()
        self._jworkers = {}
        self._jthreads = {}
        self._j_pending = True
        insts = {i['index']: i for i in ld_instances(adb)}
        for idx in idxs:
            info = insts.get(idx)
            if info and info.get('serial'):
                serial = info['serial']
            elif BACKEND['name'] == 'mumu':
                serial = f'127.0.0.1:{16384 + idx * 32}'
            else:
                serial = f'emulator-{5554 + idx * 2}'
            if BACKEND['name'] == 'mumu':
                # MuMu 实例须先 adb connect，否则 devices 列表里看不到
                try:
                    subprocess.run([adb, 'connect', serial], capture_output=True,
                                   timeout=10, creationflags=0x08000000)
                except Exception:
                    pass
            eng = JiyangEngine(adb, serial, idx, self._klog, self._jstop)
            self._jworkers[serial] = eng
            t = threading.Thread(target=self._jiyang_worker, args=(eng, idx * 8), daemon=True)
            self._jthreads[serial] = t
            t.start()
        self.set_status(f'自动启动已启动：{len(idxs)} 个实例')
        self._reg_task('自动启动', list(self._jthreads.values()), self._jstop)

    def _jiyang_worker(self, eng, delay=0):
        if delay > 0:
            self._jstop.wait(delay)
        try:
            eng.run()
        except Exception as e:
            self._klog(f'实例 #{eng.index} 异常：{e}')
        finally:
            self.root.after(0, self._jiyang_round_done)

    def _jiyang_round_done(self):
        if not self._j_pending:
            return
        if any(t.is_alive() for t in self._jthreads.values()):
            return
        self._j_pending = False
        self.set_status('本轮自动启动全部结束')
        self._apply_layout()

    def _j_layout_changed(self):
        self.cfg['jiyang_layout'] = self.j_layout.get()
        save_config(self.cfg)

    def _j_mode_changed(self):
        self.cfg['jiejie_mode'] = self.j_mode.get()
        save_config(self.cfg)

    def _apply_layout(self):
        layout = self.j_layout.get() if getattr(self, 'j_layout', None) else '每排四个'
        if layout in ('一排四个',):
            layout = '每排四个'
        elif layout in ('两排两个',):
            layout = '每排两个'
        if layout == '不排列':
            return
        try:
            arrange_ld_windows(layout)
        except Exception as e:
            self._klog(f'窗口排列异常：{e}')

    def stop_jiyang(self):
        if self._jstop:
            self._jstop.set()
        self._j_pending = False
        self.set_status('已停止自动启动')

    def _rebuild_jiyang_list(self):
        frame = getattr(self, '_j_list_frame', None)
        if frame is None:
            return
        for w in frame.winfo_children():
            w.destroy()
        old = {i: v.get() for i, v in getattr(self, '_j_checkvars', {}).items()}
        self._j_checkvars = {}
        insts = ld_instances(self.adb_path)
        if not insts:
            tk.Label(frame, text='未检测到雷电实例，请先在「通用工具」页定位 adb。',
                     bg=C_CARD, fg=C_SUB).pack(anchor='w')
            return
        for info in insts:
            # 不恢复上次勾选：默认全不勾，仅保留本次会话内已选；可手动勾选或套用预设方案
            checked = old.get(info['index'], False)
            var = tk.BooleanVar(value=checked)
            self._j_checkvars[info['index']] = var
            tk.Checkbutton(frame,
                text=f"#{info['index']}  {info['name']}（{info['serial']}）",
                variable=var, bg=C_CARD, fg=C_INK, selectcolor=C_FIELD,
                activebackground=C_CARD, activeforeground=C_INK
                ).pack(anchor='w', padx=4, pady=2)
        if getattr(self, '_j_canvas', None):
            self._j_canvas.configure(scrollregion=self._j_canvas.bbox('all'))
            self._j_canvas.bind(
                '<MouseWheel>',
                lambda e: self._j_canvas.yview_scroll(int(-1 * (e.delta / 120)), 'units'))

    def _refresh_jiyang_instances(self):
        self._rebuild_jiyang_list()
        self.set_status('实例列表已刷新')

    def _j_select_all(self):
        for v in self._j_checkvars.values():
            v.set(True)

    def _j_clear_all(self):
        for v in self._j_checkvars.values():
            v.set(False)

    def _refresh_preset_box(self):
        presets = self.cfg.get('jiyang_presets', {})
        self._j_preset_box['values'] = list(presets.keys())

    def _j_save_preset(self):
        name = self._j_preset_name.get().strip()
        if not name:
            messagebox.showinfo('提示', '请输入预设名称。')
            return
        presets = self.cfg.setdefault('jiyang_presets', {})
        presets[name] = self._selected_jiyang_indexes()
        save_config(self.cfg)
        self._refresh_preset_box()
        self._j_preset_var.set(name)
        self.set_status(f'预设「{name}」已保存')

    def _j_apply_preset(self):
        name = self._j_preset_var.get()
        presets = self.cfg.get('jiyang_presets', {})
        if name not in presets:
            return
        sel = set(presets[name])
        for i, v in self._j_checkvars.items():
            v.set(i in sel)
        self.set_status(f'已应用预设「{name}」')

    # ---------- 道馆挂机控制（识别准备页自动点准备） ----------
    def start_daoguan(self, ent):
        if getattr(self, '_dthread', None) and self._dthread.is_alive():
            self.set_status('道馆挂机已在运行')
            return
        try:
            n = int(ent.get().strip() or '0')
        except ValueError:
            n = 0
        self.cfg['rounds_道馆'] = n
        save_config(self.cfg)
        adb = self.adb_path or self.locate_adb()
        if not adb:
            messagebox.showwarning('ADB', '未定位到 adb.exe，请先在「通用工具」页自动定位。')
            return
        self._dstop = threading.Event()
        self._dworker = DaoguanEngine(adb, self.current_device, n, self._klog, self._dstop)
        self._dthread = threading.Thread(target=self._dworker.run, daemon=True)
        self._dthread.start()
        self._reg_task('道馆', [self._dthread], self._dstop)
        target = n if n > 0 else '无限'
        self.set_status(f'道馆挂机运行中（目标 {target} 场）')

    def stop_daoguan(self):
        if getattr(self, '_dstop', None):
            self._dstop.set()
        self.set_status('已停止道馆挂机')

    # ---------- 结界突破挂机控制 ----------
    def start_jiejie(self, ent):
        if getattr(self, '_jthread', None) and self._jthread.is_alive():
            self.set_status('结界突破已在运行')
            return
        try:
            n = int(ent.get().strip() or '0')
        except ValueError:
            n = 0
        self.cfg['rounds_结界突破'] = n
        save_config(self.cfg)
        adb = self.adb_path or self.locate_adb()
        if not adb:
            messagebox.showwarning('ADB', '未定位到 adb.exe，请先在「通用工具」页自动定位。')
            return
        self._jstop = threading.Event()
        mode = self.cfg.get('jiejie_mode', '寮突破')
        if mode == '个人突破':
            self._jworker = PersonalJiejieEngine(adb, self.current_device, n, self._klog, self._jstop)
        else:
            self._jworker = JiejieEngine(adb, self.current_device, n, self._klog, self._jstop)
        self._jthread = threading.Thread(target=self._jiejie_runner, daemon=True)
        self._jthread.start()
        self._reg_task('结界突破', [self._jthread], self._jstop)
        target = n if n > 0 else '无限'
        self.set_status(f'{"个人" if mode == "个人突破" else "寮"}突破运行中（目标 {target} 场）')

    def _jiejie_runner(self):
        # 包一层：引擎因"无可击破对手"自行停下时，把底部状态也改掉，避免界面一直显示"运行中"
        try:
            self._jworker.run()
        except Exception as e:
            import traceback as _tb
            self._klog(f'结界引擎异常退出：{e}')
            self._klog(_tb.format_exc())
        finally:
            try:
                if getattr(self._jworker, 'done', False):
                    self.root.after(0, lambda: self.set_status('已停止结界突破（无可击破对手）'))
            except Exception:
                pass

    def stop_jiejie(self):
        if getattr(self, '_jstop', None):
            self._jstop.set()
        self.set_status('已停止结界突破')

    # ---------- 道馆突破（脚本待接入） ----------
    def on_daoguan_tupo(self):
        messagebox.showinfo('道馆突破',
                            '道馆突破的脚本还没接入。\n'
                            '你把这部分脚本内容发过来，我直接钉到这个按钮上。')

    # ---------- 御灵挂机控制（准备页自动点挑战） ----------
    def start_yuling(self, ent):
        if getattr(self, '_ythread', None) and self._ythread.is_alive():
            self.set_status('御灵挂机已在运行')
            return
        try:
            n = int(ent.get().strip() or '0')
        except ValueError:
            n = 0
        self.cfg['rounds_御灵'] = n
        save_config(self.cfg)
        adb = self.adb_path or self.locate_adb()
        if not adb:
            messagebox.showwarning('ADB', '未定位到 adb.exe，请先在「通用工具」页自动定位。')
            return
        self._ystop = threading.Event()
        self._yworker = YulingEngine(adb, self.current_device, n, self._klog, self._ystop)
        self._ythread = threading.Thread(target=self._yworker.run, daemon=True)
        self._ythread.start()
        self._reg_task('御灵', [self._ythread], self._ystop)
        target = n if n > 0 else '无限'
        self.set_status(f'御灵挂机运行中（目标 {target} 场）')

    def stop_yuling(self):
        if getattr(self, '_ystop', None):
            self._ystop.set()
        self.set_status('已停止御灵挂机')

    # ---------- 日常事务：签到 / 吉闻 / 经验妖怪 ----------
    def _start_daily(self, ent, engine_cls, cfg_key, stop_attr, worker_attr,
                     thread_attr, tag, label):
        if getattr(self, thread_attr, None) and getattr(self, thread_attr).is_alive():
            self.set_status(f'{label}已在运行')
            return
        try:
            n = int(ent.get().strip() or '0')
        except ValueError:
            n = 0
        self.cfg[cfg_key] = n
        save_config(self.cfg)
        adb = self.adb_path or self.locate_adb()
        if not adb:
            messagebox.showwarning('ADB', '未定位到 adb.exe，请先在「通用工具」页自动定位。')
            return
        stop = threading.Event()
        worker = engine_cls(adb, self.current_device, n, self._klog, stop, tag=tag)
        setattr(self, stop_attr, stop)
        setattr(self, worker_attr, worker)
        thread = threading.Thread(target=worker.run, daemon=True)
        setattr(self, thread_attr, thread)
        thread.start()
        self._reg_task(label, [thread], getattr(self, stop_attr, None))
        target = n if n > 0 else '无限'
        self.set_status(f'{label}运行中（目标 {target}）')

    def _stop_daily(self, stop_attr, label):
        if getattr(self, stop_attr, None):
            getattr(self, stop_attr).set()
        self.set_status(f'已停止{label}')

    def start_sign(self, ent):
        self._start_daily(ent, SignEngine, 'rounds_签到', '_sstop', '_sworker',
                          '_sthread', '签到', '商店签到')

    def stop_sign(self):
        self._stop_daily('_sstop', '商店签到')

    def start_luck(self, ent):
        self._start_daily(ent, LuckEngine, 'rounds_吉闻', '_lstop', '_lworker',
                          '_lthread', '吉闻', '好友吉闻')

    def stop_luck(self):
        self._stop_daily('_lstop', '好友吉闻')

    def start_exp(self, ent):
        self._start_daily(ent, ExpEngine, 'rounds_经验妖怪', '_estop', '_eworker',
                          '_ethread', '经验妖怪', '经验妖怪')

    def stop_exp(self):
        self._stop_daily('_estop', '经验妖怪')

    # ---------- 契灵组队：模式与队伍 ----------
    def _kl_mode_changed(self):
        duo = self.kl_mode.get() == '双人'
        try:
            if duo:
                self.kl_team_row.pack(anchor='w', pady=(10, 0))
                if hasattr(self, 'kl_role_row'):
                    self.kl_role_row.pack(anchor='w', pady=(8, 0))
                    self._kl_roles_refresh()
            else:
                self.kl_team_row.pack_forget()
                if hasattr(self, 'kl_role_row'):
                    self.kl_role_row.pack_forget()
        except Exception:
            pass
        self.cfg['keiling_mode'] = self.kl_mode.get()
        save_config(self.cfg)

    def _kl_roles_refresh(self):
        """按当前选中的双人队伍填充「队长 / 队员」两个下拉（同一台设备不能两端都占）"""
        if not hasattr(self, 'kl_cap_box'):
            return
        name = self.kl_team.get() or ''
        team = (self.cfg.get('yuhun_teams', {}) or {}).get(name) or {}
        members = team.get('members', []) or []
        labels = [m.get('label') or m.get('serial', '') for m in members]
        try:
            self.kl_cap_box['values'] = labels
            self.kl_mem_box['values'] = labels
        except Exception:
            return
        if not labels:
            self.kl_cap.set('')
            self.kl_mem.set('')
            return
        cap = next((m.get('label') for m in members if m.get('role') == '队长'), '')
        mem = next((m.get('label') for m in members if m.get('role') != '队长'), '')
        if cap not in labels:
            cap = labels[0]
        if not mem or mem == cap:
            mem = next((x for x in labels if x != cap), '')
        self.kl_cap.set(cap)
        self.kl_mem.set(mem)

    def _kl_role_changed(self, _evt=None):
        """界面选完角色后写回队伍配置；两端选成同一台时自动纠正队员位"""
        if not hasattr(self, 'kl_cap'):
            return
        name = self.kl_team.get() or ''
        teams = self.cfg.get('yuhun_teams', {})
        team = teams.get(name)
        if not team:
            return
        cap = self.kl_cap.get()
        mem = self.kl_mem.get()
        labels = [m.get('label') or m.get('serial', '') for m in team.get('members', [])]
        if cap and mem and cap == mem:
            other = next((x for x in labels if x != cap), '')
            if other:
                mem = other
                self.kl_mem.set(mem)
        for m in team.get('members', []):
            lb = m.get('label') or m.get('serial', '')
            m['role'] = '队长' if lb == cap else '队员'
        self.cfg['yuhun_teams'] = teams
        self.cfg['keiling_team'] = name
        save_config(self.cfg)
        self.set_status(f'{name}：队长 {cap}，队员 {mem}')

    def _kl_refresh_teams(self):
        teams = self.cfg.get('yuhun_teams', {})
        valid = [k for k, v in teams.items() if v.get('size') == 2]
        try:
            self.kl_team_box['values'] = valid
        except Exception:
            return
        saved = self.cfg.get('keiling_team', '')
        if saved in valid:
            self.kl_team.set(saved)
        elif self.kl_team.get() in valid:
            pass
        elif valid:
            self.kl_team.set(valid[0])
        else:
            self.kl_team.set('')
        try:
            self._kl_roles_refresh()
        except Exception:
            pass

    def _kl_del_team(self):
        name = self.kl_team.get()
        teams = self.cfg.get('yuhun_teams', {})
        if not name or name not in teams:
            messagebox.showinfo('提示', '请先选择一个双人队伍。')
            return
        if not messagebox.askyesno('删除队伍', f'确定删除队伍「{name}」？'):
            return
        teams.pop(name, None)
        self.cfg['yuhun_teams'] = teams
        save_config(self.cfg)
        self._kl_refresh_teams()
        try:
            self._yh_refresh_teams()
        except Exception:
            pass
        self.set_status(f'已删除队伍 {name}')

    # ---------- 御魂挂机控制（单人 / 双人·三人组队） ----------
    def _yh_mode_changed(self):
        mode = self.yh_mode.get()
        duo = mode in ('双人', '三人')
        # 单人时队伍区整体禁用（置灰显示）
        state = 'normal' if duo else 'disabled'
        try:
            self.yh_team_box.configure(state='readonly' if duo else 'disabled')
        except Exception:
            pass
        tips = {
            '单人': '单人模式：准备页自动点挑战，战斗后自动领结算，回准备页继续。',
            '双人': '双人模式：选「双人队伍」。脚本只负责就位开战与打完重开，不自动拉人/重邀；队员自动接受邀请，队友就位后队长点挑战。',
            '三人': '三人模式：选「三人队伍」。脚本只负责就位开战与打完重开，不自动拉人/重邀；队员自动接受邀请，队友就位后队长点挑战。',
        }
        self.yh_tip.configure(text=tips.get(mode, ''))
        self.cfg['yuhun_mode'] = mode
        save_config(self.cfg)

    def _yh_list_devices(self):
        """返回 [(serial, label)]：在线设备，label 为实例配置名"""
        out = self._adb(['devices'])
        if out is None:
            return []
        names = ld_instance_names(self.adb_path)
        res = []
        for line in out.splitlines():
            line = line.strip()
            if line and not line.startswith('List of') and '\tdevice' in line:
                serial = line.split('\t')[0]
                res.append((serial, device_label(serial, names)))
        return res

    def _yh_refresh_teams(self):
        teams = self.cfg.get('yuhun_teams', {})
        mode = self.yh_mode.get()
        valid = [k for k, v in teams.items() if v.get('size') == (2 if mode == '双人' else 3)]
        self.yh_team_box['values'] = valid
        if valid and self.yh_team.get() not in valid:
            self.yh_team.set(valid[0])
        elif not valid:
            self.yh_team.set('')

    def _yh_del_team(self):
        name = self.yh_team.get()
        teams = self.cfg.get('yuhun_teams', {})
        if not name or name not in teams:
            messagebox.showinfo('提示', '请先选择一个队伍。')
            return
        if not messagebox.askyesno('删除队伍', f'确定删除队伍「{name}」？'):
            return
        teams.pop(name, None)
        self.cfg['yuhun_teams'] = teams
        save_config(self.cfg)
        self._yh_refresh_teams()
        self.set_status(f'已删除队伍 {name}')

    def _yh_new_team(self, mode_override=None):
        mode = mode_override or self.yh_mode.get()
        if mode == '单人':
            messagebox.showinfo('提示', '单人模式无需建队伍，直接开始即可。')
            return
        size = 2 if mode == '双人' else 3
        devices = self._yh_list_devices()
        if len(devices) < size:
            messagebox.showwarning('设备不足',
                                   f'{mode}需要至少 {size} 台在线实例，当前仅 {len(devices)} 台。\n'
                                   '请先启动对应数量的模拟器。')
            return

        win = tk.Toplevel(self.root)
        win.title(f'新建{mode}队伍')
        win.geometry('520x420')
        win.configure(bg=C_CARD)
        win.transient(self.root)
        win.grab_set()

        tk.Label(win, text=f'新建{mode}队伍（需勾选 {size} 台，队长只能 1 个）',
                 bg=C_CARD, fg=C_INK, font=('Microsoft YaHei UI', 10, 'bold')
                 ).pack(anchor='w', padx=16, pady=(14, 8))

        nrow = tk.Frame(win, bg=C_CARD)
        nrow.pack(anchor='w', padx=16, pady=(0, 10))
        tk.Label(nrow, text='队伍名:', bg=C_CARD, fg=C_INK,
                 font=('Microsoft YaHei UI', 10)).pack(side='left')
        name_ent = styled_entry(nrow, width=22)
        name_ent.pack(side='left', padx=8, ipady=3)

        rows = []
        for serial, label in devices:
            fr = tk.Frame(win, bg=C_CARD)
            fr.pack(anchor='w', padx=16, pady=2)
            var = tk.BooleanVar(value=False)
            chk = tk.Checkbutton(fr, text=label, variable=var, bg=C_CARD, fg=C_INK,
                                 selectcolor=C_CARD, activebackground=C_CARD,
                                 highlightthickness=0, bd=0,
                                 font=('Microsoft YaHei UI', 10))
            chk.pack(side='left')
            role = tk.StringVar(value='队员')
            opt = ttk.Combobox(fr, textvariable=role, width=8, state='readonly',
                               values=['队长', '队员'], style='YH.TCombobox')
            opt.pack(side='left', padx=8)
            rows.append((serial, label, var, role))

        msg = tk.Label(win, text='', bg=C_CARD, fg='#b24a3a',
                       font=('Microsoft YaHei UI', 9))
        msg.pack(anchor='w', padx=16, pady=(10, 0))

        def save_team():
            name = name_ent.get().strip()
            picked = [r for r in rows if r[2].get()]
            if not name:
                msg.configure(text='请填写队伍名。')
                return
            if len(picked) != size:
                msg.configure(text=f'需勾选 {size} 台实例，当前 {len(picked)} 台。')
                return
            caps = [r for r in picked if r[3].get() == '队长']
            if len(caps) != 1:
                msg.configure(text='队长只能 1 个。')
                return
            teams = self.cfg.get('yuhun_teams', {})
            teams[name] = {
                'size': size,
                'members': [{'serial': r[0], 'label': r[1],
                             'name': re.sub(r'（.*?）', '', r[1]).strip(),
                             'role': r[3].get()}
                            for r in picked],
            }
            self.cfg['yuhun_teams'] = teams
            save_config(self.cfg)
            self.yh_team.set(name)
            self._yh_refresh_teams()
            self.yh_team.set(name)
            try:
                self._kl_refresh_teams()
                self.kl_team.set(name)
            except Exception:
                pass
            win.destroy()
            self.set_status(f'已保存队伍 {name}（{size}人）')

        brow = tk.Frame(win, bg=C_CARD)
        brow.pack(anchor='w', padx=16, pady=14)
        RoundedButton(brow, '保存', width=100, height=32,
                      command=save_team).pack(side='left', padx=(0, 10))
        RoundedButton(brow, '取消', width=100, height=32, fill='#9a8f7a', hover='#ab9f8a',
                      command=win.destroy).pack(side='left')

    def start_yuhun(self, ent):
        running = [t for t in getattr(self, '_yhtheads', []) if t.is_alive()]
        if running:
            self.set_status('御魂挂机已在运行')
            return
        try:
            n = int(ent.get().strip() or '0')
        except ValueError:
            n = 0
        self.cfg['rounds_御魂'] = n
        save_config(self.cfg)
        adb = self.adb_path or self.locate_adb()
        if not adb:
            messagebox.showwarning('ADB', '未定位到 adb.exe，请先在「通用工具」页自动定位。')
            return

        mode = self.yh_mode.get()
        workers = []
        if mode == '单人':
            if not self.current_device:
                messagebox.showwarning('设备', '请先在「通用工具」页选择当前设备。')
                return
            workers.append(YuhunEngine(adb, self.current_device, n,
                                       self._klog, None, 'solo', '',
                                       team_size=1))
        else:
            team = self.cfg.get('yuhun_teams', {}).get(self.yh_team.get() or '')
            if not team:
                messagebox.showwarning('队伍', f'请先选择或新建{mode}队伍。')
                return
            team_size = team.get('size', 2)
            layer = self.cfg.get('yuhun_layer', 0)
            friend_names = [m.get('name', '') for m in team.get('members', [])
                            if m.get('role') != '队长']
            for m in team.get('members', []):
                role = 'captain' if m.get('role') == '队长' else 'member'
                workers.append(YuhunEngine(adb, m['serial'],
                                           n if role == 'captain' else 0,
                                           self._klog, None, role,
                                           m.get('label', m['serial']),
                                           team_size=team_size,
                                           friend_names=friend_names,
                                           layer=layer))

        self._yhstop = threading.Event()
        for w in workers:
            w.stop = self._yhstop
        self._yhtheads = []
        for w in workers:
            t = threading.Thread(target=w.run, daemon=True)
            t.start()
            self._yhtheads.append(t)
        self._reg_task('御魂', self._yhtheads, self._yhstop)
        target = n if n > 0 else '无限'
        self.set_status(f'御魂{mode}挂机运行中（{len(workers)} 个实例，目标 {target} 场）')

    def stop_yuhun(self):
        if getattr(self, '_yhstop', None):
            self._yhstop.set()
        self.set_status('已停止御魂挂机')

    def _klog(self, msg):
        line = f'{time.strftime("%H:%M:%S")}  {msg}'
        try:
            with open(os.path.join(BASE, '契灵日志.txt'), 'a', encoding='utf-8') as f:
                f.write(line + '\n')
        except Exception:
            pass
        self.root.after(0, lambda: self.set_status(msg))

    # ---------- 行为占位 ----------
    def on_start(self, name, ent):
        try:
            n = int(ent.get().strip() or '0')
        except ValueError:
            n = 0
        self.cfg['rounds_' + name] = n
        save_config(self.cfg)
        self.todo(f'【{name}】开始（次数={n}），运行脚本尚未接入')

    def on_stop(self, src):
        self.set_status(f'已停止（{src}）')

    def todo(self, msg):
        self.set_status(msg)
        messagebox.showinfo('提示', msg + '\n\n此功能为占位，尚未接入运行脚本。')

    def set_status(self, msg):
        self.lbl_status.config(text=msg)

    # ---------- 关机计划：任务登记 / 定时巡检 / 触发收尾 ----------
    def _sd_log(self, msg):
        try:
            self._klog(msg)
        except Exception:
            pass

    def _reg_task(self, label, threads=None, stop=None, proc=None):
        """登记本轮任务；全部结束后由 _sd_tick 决定是否触发关机。"""
        th = [t for t in (threads or []) if t is not None]
        if not th and proc is None:
            return
        self._tasks.append({'label': label, 'threads': th,
                            'stop': stop, 'proc': proc})

    @staticmethod
    def _task_alive(t):
        if t.get('threads'):
            return any(x.is_alive() for x in t['threads'])
        p = t.get('proc')
        if p is None:
            return False
        try:
            return p.poll() is None
        except Exception:
            return False

    def _sd_mode_changed(self):
        m = self.sd_mode.get()
        if m == '定时关机':
            self.sd_status.config(text='填好分钟数后点「启用」，到点自动关模拟器并关机。')
        elif m == '完成后关机':
            self.sd_status.config(text='点「启用」后，等当前任务全部结束再关模拟器并关机。')
        else:
            self.sd_status.config(text='关机计划未设置')

    def _sd_apply(self):
        self._sd_close_emu = bool(self.var_sd_emu.get())
        self._sd_on_error = bool(self.var_sd_err.get())
        mode = self.sd_mode.get()
        if mode == '关闭':
            self._sd_cancel()
            return
        if mode == '完成后关机':
            self._sd_mode = 'task'
            self._sd_deadline = None
            self.sd_status.config(text='已启用：当前任务全部结束后关机（先关模拟器）')
            self.set_status('关机计划：任务完成后关机')
            self._sd_log('[关机计划] 已启用：完成后关机')
            return
        try:
            m = float(self.sd_min.get().strip())
            if m <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning('关机计划', '请输入有效的分钟数（>0）。')
            return
        self._sd_mode = 'timer'
        self._sd_deadline = time.time() + m * 60
        hhmm = time.strftime('%H:%M', time.localtime(self._sd_deadline))
        self.sd_status.config(text='已启用：%s 关机（约 %g 分钟后，先关模拟器）' % (hhmm, m))
        self.set_status('关机计划：%s 关机' % hhmm)
        self._sd_log('[关机计划] 已启用：定时关机 %s（%g 分钟）' % (hhmm, m))

    def _sd_cancel(self):
        was = self._sd_mode
        self._sd_mode = 'off'
        self._sd_deadline = None
        try:
            self.sd_mode.set('关闭')
        except Exception:
            pass
        try:
            self.sd_status.config(text='关机计划未设置')
        except Exception:
            pass
        self.set_status('关机计划已取消')
        if was != 'off':
            self._sd_log('[关机计划] 计划已取消')

    def _sd_abort(self):
        abort_shutdown()
        self._sd_firing = False
        self._sd_mode = 'off'
        self._sd_deadline = None
        try:
            self.sd_mode.set('关闭')
            self.sd_status.config(text='已撤销关机（系统倒计时已取消）')
        except Exception:
            pass
        self.set_status('已撤销关机')
        self._sd_log('[关机计划] 已撤销关机')

    def _sd_tick(self):
        try:
            if not self._sd_firing:
                ended = []
                for t in list(self._tasks):
                    if not self._task_alive(t):
                        self._tasks.remove(t)
                        ended.append(t)
                for t in ended:
                    self._sd_log('[关机计划] 「%s」已结束' % t['label'])
                if self._sd_mode == 'timer' and self._sd_deadline:
                    left = int(self._sd_deadline - time.time())
                    if left <= 0:
                        self._sd_fire('定时关机到点')
                    else:
                        try:
                            self.sd_status.config(
                                text='定时关机：%s（剩余 %d 分 %d 秒），先关模拟器' % (
                                    time.strftime('%H:%M',
                                                  time.localtime(self._sd_deadline)),
                                    left // 60, left % 60))
                        except Exception:
                            pass
                elif self._sd_mode == 'task' and ended and not self._tasks:
                    manual = any(t.get('stop') is not None and t['stop'].is_set()
                                 for t in ended)
                    names = '、'.join(dict.fromkeys(t['label'] for t in ended))
                    if manual:
                        self._sd_mode = 'off'
                        try:
                            self.sd_mode.set('关闭')
                            self.sd_status.config(
                                text='关机计划已取消（「%s」是手动停止的）' % names)
                        except Exception:
                            pass
                        self._sd_log('[关机计划] 「%s」手动停止，取消关机' % names)
                    else:
                        self._sd_fire('任务已结束（%s）' % names)
        except Exception as e:
            self._sd_log('[关机计划] 巡检异常：%s' % e)
        self.root.after(1000, self._sd_tick)

    def _sd_fire(self, reason):
        if self._sd_firing:
            return
        self._sd_firing = True
        self._sd_mode = 'off'
        self._sd_deadline = None
        self._sd_log('[关机计划] 触发：%s' % reason)
        try:
            self.set_status('关机计划触发：%s，正在收尾…' % reason)
            self.sd_status.config(text='即将关机：%s' % reason)
        except Exception:
            pass
        threading.Thread(target=self._sd_worker, args=(reason,), daemon=True).start()

    def _stop_all(self):
        """停掉所有在跑的引擎，避免关机过程中还在点游戏。"""
        for fn in (self.stop_keiling, self.stop_yuhun, self.stop_jiyang,
                   self.stop_daoguan, self.stop_jiejie, self.stop_yuling,
                   self.stop_sign, self.stop_luck, self.stop_exp,
                   self.stop_hyakki):
            try:
                fn()
            except Exception:
                pass

    def _sd_worker(self, reason):
        try:
            self._stop_all()
            self._sd_log('[关机计划] 已停掉全部引擎')
        except Exception:
            pass
        time.sleep(1.5)
        if self._sd_close_emu:
            try:
                ok = close_emulators(self.adb_path or '', (), self._sd_log)
                self._sd_log('[关机计划] 模拟器关闭：%s' % ('成功' if ok else '有残留进程'))
            except Exception as e:
                self._sd_log('[关机计划] 关闭模拟器异常：%s' % e)
            time.sleep(1.0)
        ok = do_shutdown(self._sd_grace, reason)
        if ok:
            self._sd_log('[关机计划] 已下发关机：%d 秒倒计时' % self._sd_grace)
        else:
            self._sd_log('[关机计划] 下发关机失败（shutdown 返回异常）')
        try:
            self.root.after(0, lambda: self._sd_ui_wait(self._sd_grace, reason))
        except Exception:
            pass

    def _sd_ui_wait(self, seconds, reason):
        try:
            win = tk.Toplevel(self.root)
        except Exception:
            return
        win.title('即将关机')
        win.configure(bg=C_CARD)
        win.resizable(False, False)
        try:
            win.attributes('-topmost', True)
            sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
            win.geometry('+%d+%d' % (max(0, (sw - 420) // 2), max(0, (sh - 240) // 2)))
        except Exception:
            pass
        lbl = tk.Label(win, text='', bg=C_CARD, fg=C_INK,
                       font=('Microsoft YaHei UI', 11), justify='left')
        lbl.pack(padx=22, pady=(18, 6))
        tk.Label(win, text='模拟器已关闭，系统正在倒计时；要留下就点下面的按钮。',
                 bg=C_CARD, fg=C_SUB, font=('Microsoft YaHei UI', 9)).pack(padx=22)

        def _cancel():
            self._sd_abort()
            try:
                win.destroy()
            except Exception:
                pass

        RoundedButton(win, '取消关机', width=150, height=36,
                      fill='#9a8f7a', hover='#ab9f8a',
                      command=_cancel).pack(pady=(14, 18))

        def _tick(n):
            try:
                if not win.winfo_exists():
                    return
                lbl.config(text='%s\n%d 秒后关机' % (reason, max(n, 0)))
                if n <= 0:
                    win.destroy()
                    return
                win.after(1000, lambda: _tick(n - 1))
            except Exception:
                pass

        _tick(int(seconds))

    # ---------- 定时提醒 ----------
    def start_countdown(self):
        try:
            m = float(self.rem_min.get().strip())
            if m <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning('定时提醒', '请输入有效的倒计时分钟数（>0）。')
            return
        self.rem_mode = 'count'
        self.rem_target = time.time() + m * 60
        self.rem_active = True
        self.rem_status.config(text=f'倒计时 {m:g} 分钟，到点提醒')
        self.set_status('倒计时已启动')

    def start_clock(self):
        ds = self.rem_date.get().strip()
        ts = self.rem_clock.get().strip()
        # 时间校验（时:分，24小时制）
        h = mi = None
        if len(ts) == 5 and ts[2] == ':':
            try:
                h, mi = int(ts[:2]), int(ts[3:])
                if not (0 <= h < 24 and 0 <= mi < 60):
                    h = mi = None
            except ValueError:
                h = mi = None
        if h is None:
            messagebox.showwarning('定时提醒', '时间请输入 时:分（24小时制，如 07:30）。')
            return
        # 日期校验（年-月-日，兼容 / . 年 月 日 写法）
        dn = None
        for ch in ('/', '.', '年', '月'):
            ds = ds.replace(ch, '-')
        ds = ds.replace('日', '').strip()
        try:
            d = datetime.datetime.strptime(ds, '%Y-%m-%d').date()
            dn = d.strftime('%Y-%m-%d')
        except ValueError:
            messagebox.showwarning('定时提醒', '日期请输入 年-月-日（如 2026-11-23）。')
            return
        self.rem_mode = 'clock'
        self.rem_target = (dn, f'{h:02d}:{mi:02d}')
        self.rem_active = True
        self.rem_status.config(text=f'固定时点 {dn} {self.rem_target[1]}，到点提醒')
        self.set_status('固定时点提醒已启用')

    def cancel_reminder(self):
        self.rem_active = False
        self.rem_target = None
        self.rem_status.config(text='提醒未设置')
        self.set_status('提醒已取消')

    def check_reminder(self):
        if getattr(self, 'rem_active', False):
            if self.rem_mode == 'count':
                if time.time() >= self.rem_target:
                    self.rem_active = False
                    self.rem_status.config(text='倒计时结束')
                    messagebox.showinfo('定时提醒', '倒计时时间到！')
            else:
                lt = time.localtime()
                cur_date = time.strftime('%Y-%m-%d', lt)
                cur = f'{lt.tm_hour:02d}:{lt.tm_min:02d}'
                if (cur_date, cur) == self.rem_target:
                    self.rem_active = False
                    self.rem_status.config(text='固定时点已触发')
                    messagebox.showinfo('定时提醒',
                                        f'固定时点 {self.rem_target[0]} {self.rem_target[1]} 到点！')
        self.root.after(1000, self.check_reminder)

    # ---------- 置顶 ----------
    def toggle_topmost(self):
        v = self.var_topmost.get()
        self.root.attributes('-topmost', v)
        self.cfg['topmost'] = v
        save_config(self.cfg)

    # ---------- 模拟器后端（雷电 / MuMu） ----------
    def _resolve_backend(self):
        """auto：adb 路径含 MuMu → mumu；否则看 devices 输出；兜底 ld。"""
        cfg_b = (self.cfg.get('backend') or 'auto').lower()
        if cfg_b in ('ld', 'mumu'):
            return cfg_b
        adb = (self.adb_path or '').lower()
        if 'mumuplayer' in adb:
            return 'mumu'
        if emu:
            try:
                out = subprocess.run([self.adb_path or '', 'devices'], capture_output=True,
                                     text=True, timeout=8, creationflags=0x08000000).stdout or ''
                lines = [ln.strip() for ln in out.splitlines()]
                has_mumu = any(re.match(r'127\.0\.0\.1:\d+\tdevice', ln) for ln in lines)
                emu_serials = [ln.split('\t')[0] for ln in lines
                               if re.match(r'emulator-\d+\tdevice', ln)]
                for s in emu_serials:
                    # MuMu 会额外暴露一个 emulator-5554 入口（model V2366GA / name Sandy），按机型复核
                    model = rname = ''
                    for prop in ('ro.product.model', 'ro.product.name'):
                        try:
                            val = subprocess.run(
                                [self.adb_path, '-s', s, 'shell', 'getprop', prop],
                                capture_output=True, text=True, timeout=8,
                                creationflags=0x08000000).stdout or ''
                        except Exception:
                            val = ''
                        if prop.endswith('model'):
                            model = val.strip()
                        else:
                            rname = val.strip()
                    low = (model + ' ' + rname).lower()
                    if 'mumu' in low or 'nemu' in low or 'v2366ga' in low or 'sandy' in low:
                        continue
                    return 'ld'
                if has_mumu:
                    return 'mumu'
            except Exception:
                pass
        return 'ld'

    def _sim_changed(self, e=None):
        label = self.sim_var.get()
        mode = {'自动': 'auto', '雷电': 'ld', 'MuMu': 'mumu'}.get(label, 'auto')
        self.cfg['backend'] = mode
        if mode == 'ld' and self.adb_path and 'MuMuPlayer' not in self.adb_path:
            self.cfg['ld_adb_path'] = self.adb_path
        save_config(self.cfg)
        self.backend = self._resolve_backend()
        BACKEND['name'] = self.backend
        if emu:
            self.adb_path = emu.adb_for(
                self.backend, self.cfg.get('ld_adb_path') or self.cfg.get('adb_path'))
        self.cfg['adb_path'] = self.adb_path
        save_config(self.cfg)
        self.refresh_adb_display()
        try:
            self.list_devices()
        except Exception:
            pass
        try:
            self._rebuild_jiyang_list()
        except Exception:
            pass
        self.set_status('模拟器后端：%s（%s）' % (label, self.backend))

    # ---------- ADB 操作（本地可做） ----------
    def locate_adb(self):
        if emu and BACKEND['name'] == 'mumu':
            mp = emu.mumu_adb()
            if mp:
                self.adb_path = mp
                self.cfg['adb_path'] = mp
                save_config(self.cfg)
                self.refresh_adb_display()
                self.set_status('已定位 adb: ' + mp)
                return mp
        path = self.adb_path if self.adb_path and os.path.exists(self.adb_path) else None
        if not path:
            for c in ADB_CANDIDATES:
                if os.path.exists(c):
                    path = c
                    break
        if not path:
            for d in os.environ.get('PATH', '').split(os.pathsep):
                cand = os.path.join(d, 'adb.exe')
                if os.path.exists(cand):
                    path = cand
                    break
        if not path and emu:
            path = emu.mumu_adb()
        if path:
            self.adb_path = path
            self.cfg['adb_path'] = path
            save_config(self.cfg)
            self.refresh_adb_display()
            self.set_status('已定位 adb: ' + path)
            return path
        else:
            self.set_status('未找到 adb.exe')
            messagebox.showwarning('ADB', '未自动定位到 adb.exe，请手动放置或在配置中填写路径。')
            return None

    def refresh_adb_display(self):
        if self.adb_path and os.path.exists(self.adb_path):
            self.lbl_adb.config(text='adb 路径: ' + self.adb_path)
        else:
            self.lbl_adb.config(text='adb 路径: 未定位')

    def _show_current_device(self):
        """启动时回显 config 里的当前设备（按实例名显示，不依赖设备在线）"""
        if not self.current_device:
            return
        try:
            names = ld_instance_names(self.adb_path) if self.adb_path else {}
        except Exception:
            names = {}
        label = device_label(self.current_device, names)
        self.lbl_dev.config(text='当前设备: ' + label)

    def _adb(self, args):
        if not self.adb_path or not os.path.exists(self.adb_path):
            return None
        try:
            out = subprocess.run([self.adb_path] + args, capture_output=True,
                                 text=True, timeout=8, creationflags=0x08000000)
            return out.stdout
        except Exception:
            return None

    def list_devices(self):
        self.dev_list.delete(0, tk.END)
        self._dev_map = {}
        out = self._adb(['devices'])
        if out is None:
            self.set_status('adb 未定位，先自动定位')
            return
        names = ld_instance_names(self.adb_path)
        for line in out.splitlines():
            line = line.strip()
            if line and not line.startswith('List of') and '\tdevice' in line:
                serial = line.split('\t')[0]
                label = device_label(serial, names)
                self.dev_list.insert(tk.END, label)
                self._dev_map[label] = serial
        self.set_status('设备列表已刷新')

    def set_current_device(self):
        sel = self.dev_list.curselection()
        if not sel:
            messagebox.showinfo('提示', '请先在列表中选择一台设备。')
            return
        label = self.dev_list.get(sel[0])
        serial = getattr(self, '_dev_map', {}).get(label, label)
        self.current_device = serial
        self.cfg['current_device'] = serial
        save_config(self.cfg)
        self.lbl_dev.config(text='当前设备: ' + label)
        self.set_status('当前设备: ' + label)


def main():
    _init_dpi()
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == '__main__':
    main()
