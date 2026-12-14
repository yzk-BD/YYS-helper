# -*- coding: utf-8 -*-
"""契灵双人无界面 runner：直接实例化 KeilingTeamEngine，纯 ADB 驱动，不依赖 tkinter。
用法: python run_keiling3.py [次数]   次数省略时读 config.json 的 rounds_契灵
"""
import os
import sys
import time
import threading

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import main as m

cfg = m.load_config()
ADB = cfg.get('adb_path') or ''
if not (ADB and os.path.exists(ADB)):
    # 配置里的路径无效（换机器）-> 走 main.py 的便携探测：本机雷电 → 包内自带 adb
    ADB = next((c for c in getattr(m, 'ADB_CANDIDATES', []) if os.path.exists(c)),
               ADB or 'adb')
TEAM_NAME = cfg.get('keiling_team', '契灵组队')
team = (cfg.get('yuhun_teams') or {}).get(TEAM_NAME)
if not team:
    raise SystemExit(f'config.json 里找不到队伍：{TEAM_NAME}')

N = int(sys.argv[1]) if len(sys.argv) > 1 else int(cfg.get('rounds_契灵', 3))
LOG_PATH = os.path.join(BASE, '契灵日志.txt')
_lock = threading.Lock()


def log_cb(msg):
    line = time.strftime('%H:%M:%S ') + str(msg)
    with _lock:
        try:
            print(line, flush=True)
        except Exception:
            pass
        try:
            with open(LOG_PATH, 'a', encoding='utf-8') as f:
                f.write(line + '\n')
        except Exception:
            pass


def main_run():
    if not os.path.exists(ADB):
        raise SystemExit(f'找不到 adb：{ADB}')

    stop = threading.Event()
    sig = m._TeamSig()
    workers = []
    for mem in team.get('members', []):
        role = 'captain' if mem.get('role') == '队长' else 'member'
        w = m.KeilingTeamEngine(ADB, mem['serial'], N, log_cb, stop,
                                role, mem.get('label', mem['serial']))
        w.sig = sig
        workers.append(w)

    log_cb(f'=== 启动 | 目标 {N} 次 | 队伍 {TEAM_NAME} | 进程 {os.getpid()} ===')
    for w in workers:
        log_cb(f'{getattr(w, "tag", "")} 绑定 {w.device} 次数={N}')

    threads = []
    for w in workers:
        t = threading.Thread(target=w.run, daemon=True)
        t.start()
        threads.append(t)

    try:
        while any(t.is_alive() for t in threads):
            time.sleep(1)
    except KeyboardInterrupt:
        log_cb('收到 Ctrl+C，停止')
        stop.set()
        for t in threads:
            t.join(timeout=5)

    for w in workers:
        log_cb(f'{getattr(w, "tag", "")} 退出 | 已完成 {getattr(w, "done_count", 0)}/{N} 次（挑战 {w.sessions} 次）')
    log_cb('=== 本轮结束 ===')


if __name__ == '__main__':
    main_run()
