# -*- coding: utf-8 -*-
r"""
百鬼夜行 · 无界面批跑入口（供 yy_helper 主面板调用）

用法：
    refs_oas\.venv\Scripts\python.exe -u run_batch.py --serial 127.0.0.1:16384 --count 5 --onmyoji 神乐 --log out.txt

封装 OAS tasks/Hyakkiyakou 正式版（v1.6）：Focus 锁定 1.2s、分块补检、虚影续接、灯笼节流。
"""
import argparse
import logging
import os
import subprocess
import sys
import traceback

def _ld_root():
    """雷电安装目录：环境变量 → 注册表 InstallDir → 常见路径；找不到返回 ''。
    不再硬编码 C:\\leidian，换机器后自动适配。"""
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
    cands += [r'C:\leidian\LDPlayer9', r'D:\leidian\LDPlayer9']
    for c in cands:
        if c and os.path.isdir(c):
            return c.rstrip('\\/')
    return ''


TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
OAS_ROOT = os.path.normpath(os.path.join(TOOL_DIR, '..', 'refs_oas'))
BUNDLED_ADB = os.path.normpath(os.path.join(TOOL_DIR, '..', 'tools', 'adb', 'adb.exe'))
LD_ROOT = _ld_root()
MUMU_ROOT = os.path.join(os.path.expanduser('~'), 'Saved Games', 'MuMuPlayer', 'nx_main')
MUMU_EXE = os.path.join(MUMU_ROOT, 'MuMuNxMain.exe')

# 雷电常装的两个阴阳师渠道包：bili（B站）与 wyzymnqsd_cps（网易官服）
LD_PKGS = ['com.netease.onmyoji.bili', 'com.netease.onmyoji.wyzymnqsd_cps',
           'com.netease.onmyoji', 'com.netease.onmyoji.mi', 'com.netease.onmyoji.huawei']


def _adb_bin(backend):
    root = LD_ROOT if backend == 'ld' else MUMU_ROOT
    cand = os.path.join(root, 'adb.exe') if root else ''
    if cand and os.path.exists(cand):
        return cand
    if os.path.exists(BUNDLED_ADB):
        return BUNDLED_ADB
    return 'adb'


def _detect_package(backend, serial, prefer):
    """雷电上常同时装 bili 与官服两个包，OAS 的 package_name=auto 会因二选一而报错。
    这里按「正在运行的进程 → 前台焦点窗口 → 首选包」决定实际包名。"""
    adb = _adb_bin(backend)

    def run(args, timeout=8):
        try:
            return subprocess.run([adb, '-s', serial] + args, capture_output=True,
                                  text=True, timeout=timeout,
                                  creationflags=0x08000000).stdout or ''
        except Exception:
            return ''

    for pkg in prefer:
        if run(['shell', 'pidof', pkg]).strip():
            return pkg
    for line in run(['shell', 'dumpsys', 'window'], timeout=12).splitlines():
        if 'mCurrentFocus' in line or 'mFocusedApp' in line:
            for pkg in prefer:
                if pkg in line:
                    return pkg
    return prefer[0]


def apply_backend(config, serial):
    """按 serial 把 oas1 的模拟器信息切到对应后端（仅内存赋值，不落盘）。

    雷电 emulator-5554... → LDPlayer9，并按实机决定 package_name（bili / 官服）；
    MuMu 127.0.0.1:16384... → MuMuPlayer12，package_name 保持 auto。
    """
    dev = config.script.device
    if serial.startswith('emulator-'):
        info = ('LDPlayer9', '', LD_ROOT)
        pkg = _detect_package('ld', serial, LD_PKGS)
    elif serial.startswith('127.0.0.1:'):
        info = ('MuMuPlayer12', 'MuMuPlayer-15.0-0', MUMU_EXE.replace('\\', '/'))
        pkg = None
    else:
        return None
    try:
        dev.emulatorinfo_type, dev.emulatorinfo_name, dev.emulatorinfo_path = info
        print('==== 模拟器口径：%s | %s ====' % (info[0], info[2]))
    except Exception as e:
        print('==== 模拟器口径切换失败（继续用 oas1 原值）：%s ====' % e)
    if pkg:
        try:
            from tasks.Script.config_device import PackageName
            dev.package_name = PackageName(pkg)
            print('==== 渠道包：%s ====' % pkg)
        except Exception as e:
            print('==== 渠道包设置失败（保持 %s）：%s ====' % (dev.package_name, e))
    return info[0]


def build_logger(log_path):
    """把 OAS logger 额外镜像一份到面板日志文件（utf-8）。"""
    fmt = logging.Formatter('%(asctime)s │ %(message)s', datefmt='%H:%M:%S')
    fh = logging.FileHandler(log_path, encoding='utf-8', delay=True)
    fh.setFormatter(fmt)
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    return fh, sh


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--serial', required=True, help='设备序列号，如 127.0.0.1:16384')
    ap.add_argument('--count', type=int, default=5, help='票数（每票一次百鬼）')
    ap.add_argument('--onmyoji', default='神乐', help='阴阳师')
    ap.add_argument('--log', default='', help='日志文件绝对路径')
    args = ap.parse_args()

    log_path = args.log or os.path.join(TOOL_DIR, 'log_百鬼_last.txt')

    os.chdir(OAS_ROOT)
    if OAS_ROOT not in sys.path:
        sys.path.insert(0, OAS_ROOT)

    try:
        from module.config.config import Config
        from module.device.device import Device
        from tasks.Hyakkiyakou.script_task import ScriptTask
        from tasks.Component.SwitchOnmyoji.config import Onmyoji
        from module.logger import logger as oas_logger
    except Exception:
        print(traceback.format_exc())
        return 2

    fh, sh = build_logger(log_path)
    oas_logger.addHandler(fh)
    oas_logger.addHandler(sh)
    try:
        c = Config('oas1')
        # 运行期内存赋值，不回写磁盘
        c.script.device.serial = args.serial
        apply_backend(c, args.serial)
        c.hyakkiyakou.hyakkiyakou_config.hya_limit_count = max(1, int(args.count))
        c.hyakkiyakou.hyakkiyakou_config.hya_onmyoji = Onmyoji(args.onmyoji)
        c.hyakkiyakou.debug_config.hya_screenshot_method = 'adb'
        c.hyakkiyakou.debug_config.hya_control_method = 'adb'
        c.restart.harvest_config.enable = False
        c.restart.tasks_config_reset.reset_task_datetime_enable = False

        print('==== 百鬼夜行 v1.6 正式版 | 设备 %s | 阴阳师 %s | %d 票 ====' %
              (args.serial, args.onmyoji, args.count))
        d = Device(c)
        task = ScriptTask(c, d)
        task.run()
        print('==== 结束 ====')
        return 0
    except Exception:
        print(traceback.format_exc())
        return 1
    finally:
        try:
            oas_logger.removeHandler(fh)
            oas_logger.removeHandler(sh)
            fh.close()
        except Exception:
            pass


if __name__ == '__main__':
    sys.exit(main())
