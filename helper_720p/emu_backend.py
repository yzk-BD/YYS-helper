# -*- coding: utf-8 -*-
"""
模拟器后端适配层：雷电 LDPlayer9 / MuMu Player 15

只负责“换壳”部分：adb 路径、实例枚举、实例启停、窗口排列、游戏包名。
截图/点击/识别仍在 main.py 里走通用 ADB，两后端共用。
"""
import json
import os
import subprocess

NO_WINDOW = 0x08000000 if os.name == 'nt' else 0

# 雷电 adb 候选（与原 main.py ADB_CANDIDATES 一致，这里只做兜底）
LD_ADB_CANDIDATES = [
    r'C:\leidian\LDPlayer9\adb.exe',
    r'C:\leidian\wujie\bin\adb.exe',
    r'C:\Program Files\Nox\bin\nox_adb.exe',
]

# 不同渠道包名（pidof 逐个试，命中即算游戏在跑）
GAME_PKGS = {
    'ld': ['com.netease.onmyoji.bili', 'com.netease.onmyoji',
           'com.netease.onmyoji.mumumnqmacos_cps'],
    'mumu': ['com.netease.onmyoji.mumumnqmacos_cps', 'com.netease.onmyoji',
             'com.netease.onmyoji.bili'],
}


def _run(cmd, timeout=15):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           creationflags=NO_WINDOW)
        return (p.stdout or '') + (p.stderr or '')
    except Exception:
        return ''


def mumu_root():
    cands = [
        os.path.join(os.path.expanduser('~'), 'Saved Games', 'MuMuPlayer'),
        r'C:\Program Files\Netease\MuMuPlayer-12.0',
        r'C:\Program Files (x86)\Netease\MuMuPlayer-12.0',
    ]
    for c in cands:
        if os.path.isdir(c):
            return c
    return ''


def mumu_manager():
    root = mumu_root()
    if not root:
        return ''
    for name in ('nx_main\\MuMuManager.exe', 'shell\\MuMuManager.exe', 'MuMuManager.exe'):
        p = os.path.join(root, name)
        if os.path.exists(p):
            return p
    return ''


def mumu_adb():
    root = mumu_root()
    if not root:
        return ''
    for name in ('nx_main\\adb.exe', 'shell\\adb.exe', 'adb.exe'):
        p = os.path.join(root, name)
        if os.path.exists(p):
            return p
    return ''


def adb_for(backend, ld_adb=''):
    """返回该后端应当使用的 adb.exe 路径。"""
    if backend == 'mumu':
        return mumu_adb() or ld_adb
    return ld_adb


def mu_info():
    """解析 MuMuManager info -v all，返回 [{index, port, serial, name, running}]。"""
    mm = mumu_manager()
    if not mm:
        return []
    out = _run([mm, 'info', '-v', 'all'], timeout=25)
    try:
        data = json.loads(out)
    except Exception:
        return []
    rows = []
    for k, v in data.items():
        if not isinstance(v, dict):
            continue
        try:
            idx = int(v.get('index', k))
        except Exception:
            continue
        port = v.get('adb_port')
        host = v.get('adb_host_ip') or '127.0.0.1'
        serial = '%s:%s' % (host, port) if port else ''
        rows.append({
            'index': idx,
            'port': port,
            'serial': serial,
            'name': (v.get('name') or '').strip() or ('MuMu实例%d' % idx),
            'running': bool(v.get('is_android_started')),
        })
    rows.sort(key=lambda x: x['index'])
    return rows


def list_instances(backend):
    if backend == 'mumu':
        return mu_info()
    return []


def launch(backend, index):
    """启动指定实例；返回使用的命令行工具路径（找不到返回 ''）。"""
    if backend == 'mumu':
        mm = mumu_manager()
        if mm:
            _run([mm, 'control', '-v', str(index), 'launch'], timeout=25)
            return mm
        return ''
    return ''


def shutdown(backend, index):
    if backend == 'mumu':
        mm = mumu_manager()
        if mm:
            _run([mm, 'control', '-v', str(index), 'shutdown'], timeout=25)
            return mm
    return ''


def sort_windows(backend, layout='每排四个'):
    """窗口排列：MuMu 用官方 sort；雷电保留 main.py 的 arrange_ld_windows。"""
    if backend != 'mumu':
        return 0
    mm = mumu_manager()
    if not mm:
        return 0
    _run([mm, 'sort'], timeout=20)
    return 1


def game_packages(backend):
    return GAME_PKGS.get(backend, GAME_PKGS['ld'])


def detect_backend(adb_output):
    """按 adb devices 的输出猜当前后端：有 127.0.0.1: 判 MuMu，有 emulator- 判雷电。"""
    txt = adb_output or ''
    if '127.0.0.1:' in txt:
        return 'mumu'
    if 'emulator-' in txt:
        return 'ld'
    return ''
