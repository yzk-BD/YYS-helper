# -*- coding: utf-8 -*-
"""便携包自愈引导：每次启动前跑一遍，把跟绝对路径有关的配置修到当前位置。

只做三件事，失败也只写日志、不阻塞启动：
  1) refs_oas\\.venv\\pyvenv.cfg 的 home 指向包内 runtime\\python310
  2) helper_720p\\config.json 里失效的 adb_path 换成当前机器上真实存在的 adb
  3) 补齐 logs 目录、按体积轮转自身日志
"""
import json
import os
import subprocess
import sys
import time

PKG = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(PKG, 'logs')
LOG = os.path.join(LOG_DIR, 'bootstrap.log')
NO_WINDOW = 0x08000000
results = []


def log(msg):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + str(msg)
    results.append(line)
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        try:
            if os.path.getsize(LOG) > 512 * 1024:
                os.replace(LOG, LOG + '.1')
        except OSError:
            pass
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except Exception:
        pass


def _exists(p):
    return bool(p) and os.path.exists(p)


def fix_venv():
    """venv 不可搬迁的根因就在 pyvenv.cfg 的 home 写了绝对路径，这里改到包内。"""
    vdir = os.path.join(PKG, 'refs_oas', '.venv')
    cfg = os.path.join(vdir, 'pyvenv.cfg')
    if not os.path.isdir(vdir):
        log('venv 不存在，跳过')
        return
    py310 = os.path.join(PKG, 'runtime', 'python310')
    if not _exists(os.path.join(py310, 'python.exe')):
        log('内置 runtime\\python310 缺失，跳过 venv 修复')
        return
    kv = {}
    try:
        with open(cfg, 'r', encoding='utf-8', errors='ignore') as f:
            for ln in f.read().splitlines():
                if '=' in ln:
                    k, _, val = ln.partition('=')
                    kv[k.strip()] = val.strip()
    except OSError:
        kv = {}
    if os.path.normcase(kv.get('home', '')) == os.path.normcase(py310):
        log('venv home 正常：%s' % py310)
        return
    old = kv.get('home', '(空)')
    kv['home'] = py310
    kv.setdefault('include-system-site-packages', 'false')
    kv.setdefault('version', '3.10.11')
    order = ['home', 'include-system-site-packages', 'version']
    lines = ['home = ' + kv.pop('home')]
    for k in order[1:]:
        lines.append('%s = %s' % (k, kv.pop(k)))
    for k, val in kv.items():
        lines.append('%s = %s' % (k, val))
    try:
        with open(cfg, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines) + '\n')
        log('venv home 已修正：%s -> %s' % (old, py310))
    except OSError as e:
        log('venv 修正失败：%s' % e)
        return
    # 改完验一次，确认解释器真的能起来
    try:
        p = subprocess.run([os.path.join(vdir, 'Scripts', 'python.exe'), '-c',
                            'import sys;print(sys.version.split()[0])'],
                           capture_output=True, text=True, timeout=25,
                           creationflags=NO_WINDOW)
        out = (p.stdout or p.stderr or '').strip().splitlines()
        log('venv 自检：%s' % (out[-1] if out else '无输出'))
    except Exception as e:
        log('venv 自检异常：%s' % e)


def _ld_home():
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
                    cands.append(winreg.QueryValueEx(kk, 'InstallDir')[0])
            except OSError:
                pass
    except Exception:
        pass
    cands += [r'C:\leidian\LDPlayer9', r'D:\leidian\LDPlayer9',
              r'C:\Program Files\LDPlayer\LDPlayer9',
              r'D:\Program Files\LDPlayer\LDPlayer9']
    for c in cands:
        if c and os.path.isdir(c):
            return c.rstrip('\\/')
    return ''


def fix_config():
    """换机器后 config 里记的 adb 路径多半已不存在，按当前机器重选一个。"""
    path = os.path.join(PKG, 'helper_720p', 'config.json')
    try:
        with open(path, 'r', encoding='utf-8') as f:
            cfg = json.load(f)
    except Exception as e:
        log('config.json 读取失败：%s' % e)
        return
    cands = []
    h = _ld_home()
    if h:
        cands.append(os.path.join(h, 'adb.exe'))
    cands += [r'C:\leidian\LDPlayer9\adb.exe', r'D:\leidian\LDPlayer9\adb.exe',
              os.path.join(PKG, 'tools', 'adb', 'adb.exe')]
    cur = cfg.get('adb_path') or ''
    if _exists(cur):
        log('adb 路径可用：%s' % cur)
        return
    new = next((c for c in cands if _exists(c)), '')
    if not new:
        log('没有可用的 adb（config 保留原值 %s）' % (cur or '(空)'))
        return
    cfg['adb_path'] = new
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        log('adb 路径已更新：%s -> %s' % (cur or '(空)', new))
    except OSError as e:
        log('config.json 写入失败：%s' % e)


def main():
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
    except Exception:
        pass
    log('启动自检 | 包路径 %s | 解释器 %s' % (PKG, sys.version.split()[0]))
    for fn in (fix_venv, fix_config):
        try:
            fn()
        except Exception as e:
            log('%s 异常：%s' % (fn.__name__, e))


if __name__ == '__main__':
    main()