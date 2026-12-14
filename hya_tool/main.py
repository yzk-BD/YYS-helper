# -*- coding: utf-8 -*-
"""
百鬼夜行 · MuMu 挂机可视化工具
封装 OAS Hyakkiyakou ScriptTask：可选设备 / 阴阳师 / 运行次数，后台线程运行，日志实时回显。
启动依赖 refs_oas 下的 venv（cv2 / oashya / onnxruntime 等）。
"""
import os
import sys
import queue
import threading
import traceback
import logging

import tkinter as tk
from tkinter import ttk, messagebox

# ----------------------------------------------------------------------------
# 路径定位
# ----------------------------------------------------------------------------
TOOL_DIR = os.path.dirname(os.path.abspath(__file__))
OAS_ROOT = os.path.normpath(os.path.join(TOOL_DIR, '..', 'refs_oas'))

# 阴阳师枚举（与 tasks/Component/SwitchOnmyoji/config.py 对齐，值即中文）
ONMYOJI = ['源赖光', '藤原道长', '晴明', '神乐', '源博雅', '八百比丘尼']


class GuiLogHandler(logging.Handler):
    """把 OAS 日志通过队列投递到 GUI。"""

    def __init__(self, q: queue.Queue):
        super().__init__()
        self.q = q

    def emit(self, record: logging.LogRecord):
        try:
            self.q.put(('log', self.format(record)))
        except Exception:
            pass


class HyaApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.q: queue.Queue = queue.Queue()
        self.worker: threading.Thread = None
        self.device_ref = None
        self.running = False
        self.closed = False

        self.dev_var = tk.StringVar()
        self.ony_var = tk.StringVar(value='神乐')
        self.count_var = tk.StringVar(value='5')
        self.state_var = tk.StringVar(value='空闲')

        self._build_ui()
        self.root.protocol('WM_DELETE_WINDOW', self._on_close)
        self.root.after(120, self._poll)
        self.refresh_devices()

    def _on_close(self):
        self.closed = True
        self.root.destroy()

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        self.root.title('百鬼夜行 · MuMu 挂机工具')
        self.root.geometry('760x560')
        self.root.minsize(680, 480)

        params = ttk.LabelFrame(self.root, text='运行参数')
        params.pack(fill='x', padx=10, pady=(10, 6))

        # 设备行
        ttk.Label(params, text='设备:').grid(row=0, column=0, padx=(10, 4), pady=10, sticky='w')
        self.dev_combo = ttk.Combobox(params, textvariable=self.dev_var, width=26, state='readonly')
        self.dev_combo.grid(row=0, column=1, padx=4, pady=10, sticky='w')
        ttk.Button(params, text='刷新设备', command=self.refresh_devices).grid(row=0, column=2, padx=6, pady=10)

        # 阴阳师行
        ttk.Label(params, text='阴阳师:').grid(row=0, column=3, padx=(16, 4), pady=10, sticky='w')
        self.ony_combo = ttk.Combobox(params, textvariable=self.ony_var, values=ONMYOJI,
                                      width=12, state='readonly')
        self.ony_combo.grid(row=0, column=4, padx=4, pady=10, sticky='w')

        # 次数行
        ttk.Label(params, text='运行次数:').grid(row=1, column=0, padx=(10, 4), pady=(0, 10), sticky='w')
        self.count_spin = ttk.Spinbox(params, textvariable=self.count_var, from_=1, to=99, width=8)
        self.count_spin.grid(row=1, column=1, padx=4, pady=(0, 10), sticky='w')

        # 按钮行
        self.start_btn = ttk.Button(params, text='开始', command=self.start)
        self.start_btn.grid(row=1, column=3, padx=(16, 6), pady=(0, 10), sticky='w')
        self.stop_btn = ttk.Button(params, text='停止', command=self.stop, state='disabled')
        self.stop_btn.grid(row=1, column=4, padx=6, pady=(0, 10), sticky='w')
        ttk.Label(params, text='状态:').grid(row=1, column=5, padx=(16, 4), pady=(0, 10), sticky='w')
        ttk.Label(params, textvariable=self.state_var, foreground='#1a7f37').grid(
            row=1, column=6, padx=4, pady=(0, 10), sticky='w')

        # 日志区
        log_frame = ttk.LabelFrame(self.root, text='运行日志')
        log_frame.pack(fill='both', expand=True, padx=10, pady=(6, 10))
        self.log_text = tk.Text(log_frame, wrap='word', state='disabled',
                                background='#1e1e1e', foreground='#d4d4d4',
                                insertbackground='#d4d4d4', font=('Consolas', 10))
        scroll = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        self.log_text.pack(side='left', fill='both', expand=True)

    # ------------------------------------------------------------ 设备扫描
    def refresh_devices(self):
        self._set_state('扫描设备…')
        threading.Thread(target=self._probe_devices, daemon=True).start()

    def _probe_devices(self):
        try:
            if OAS_ROOT not in sys.path:
                sys.path.insert(0, OAS_ROOT)
            from adbutils import AdbClient
            devs = [x.serial for x in AdbClient().iter_device()]
            self.q.put(('devices', devs))
        except Exception as e:
            self.q.put(('devices', []))
            self.q.put(('log', '设备扫描失败: %s' % e))

    # ------------------------------------------------------------ 启停
    def start(self):
        if self.running:
            return
        serial = self.dev_var.get().strip()
        onmyoji = self.ony_var.get().strip()
        if not serial:
            messagebox.showwarning('提示', '请先选择（或刷新）设备')
            return
        try:
            count = int(self.count_var.get())
            if count < 1:
                raise ValueError
        except ValueError:
            messagebox.showwarning('提示', '运行次数必须是 1-99 的整数')
            return

        self.running = True
        self._set_state('运行中…')
        self.start_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        self._append_log('==== 开始任务：设备 %s，阴阳师 %s，次数 %d ====' % (serial, onmyoji, count))

        self.worker = threading.Thread(
            target=self._run_task, args=(serial, count, onmyoji), daemon=True)
        self.worker.start()

    def stop(self):
        if not self.running:
            return
        self._set_state('正在停止…')
        try:
            if self.device_ref is not None:
                self.device_ref.adb_disconnect(self.device_ref.serial)
        except Exception as e:
            self.q.put(('log', '停止中断: %s' % e))
        self.q.put(('done', False, '已请求停止'))

    # ------------------------------------------------------------ 任务线程
    def _run_task(self, serial: str, count: int, onmyoji: str):
        q = self.q
        handler = None
        logger = None
        try:
            if OAS_ROOT not in sys.path:
                sys.path.insert(0, OAS_ROOT)
            os.chdir(OAS_ROOT)

            from module.config.config import Config
            from module.device.device import Device
            from tasks.Hyakkiyakou.script_task import ScriptTask
            from module.logger import logger as oas_logger
            from tasks.Component.SwitchOnmyoji.config import Onmyoji

            logger = oas_logger
            handler = GuiLogHandler(q)
            handler.setFormatter(logging.Formatter(
                '%(asctime)s │ %(message)s', datefmt='%H:%M:%S'))
            logger.addHandler(handler)

            c = Config('oas1')
            # 运行期内存赋值，不回写磁盘配置
            c.script.device.serial = serial
            c.hyakkiyakou.hyakkiyakou_config.hya_limit_count = count
            c.hyakkiyakou.hyakkiyakou_config.hya_onmyoji = Onmyoji(onmyoji)
            c.hyakkiyakou.debug_config.hya_screenshot_method = 'adb'
            c.hyakkiyakou.debug_config.hya_control_method = 'adb'
            # 关闭挂机外带 / 定时重置，纯跑百鬼
            c.restart.harvest_config.enable = False
            c.restart.tasks_config_reset.reset_task_datetime_enable = False

            q.put(('log', '初始化设备 %s …' % serial))
            d = Device(c)
            self.device_ref = d
            task = ScriptTask(c, d)
            q.put(('log', '进入百鬼夜行，计划 %d 局' % count))
            task.run()
            q.put(('done', True, '任务正常结束'))
        except Exception as e:
            q.put(('log', traceback.format_exc()))
            q.put(('done', False, '异常退出: %s' % e))
        finally:
            if handler is not None and logger is not None:
                try:
                    logger.removeHandler(handler)
                except Exception:
                    pass
            self.device_ref = None

    # ------------------------------------------------------------ 队列轮询
    def _poll(self):
        if self.closed:
            return
        try:
            while True:
                msg = self.q.get_nowait()
                self._handle(msg)
        except queue.Empty:
            pass
        except tk.TclError:
            return
        self.root.after(120, self._poll)

    def _handle(self, msg):
        kind = msg[0]
        if kind == 'log':
            self._append_log(msg[1])
        elif kind == 'devices':
            devs = msg[1]
            self.dev_combo['values'] = devs
            current = self.dev_var.get().strip()
            if current in devs:
                self.dev_var.set(current)
            elif devs:
                self.dev_var.set(devs[0])
            self._set_state('空闲' if not self.running else '运行中…')
        elif kind == 'status':
            self._set_state(msg[1])
        elif kind == 'done':
            ok, text = msg[1], msg[2]
            self.running = False
            self.start_btn.config(state='normal')
            self.stop_btn.config(state='disabled')
            self._set_state('已结束' if ok else '已停止')
            self._append_log('==== %s ====' % text)
            if not ok:
                self.root.after(150, lambda: messagebox.showwarning('提示', text))

    # ------------------------------------------------------------ 工具
    def _set_state(self, text: str):
        self.state_var.set(text)

    def _append_log(self, text: str):
        self.log_text.configure(state='normal')
        self.log_text.insert('end', text + '\n')
        self.log_text.see('end')
        self.log_text.configure(state='disabled')


def main():
    root = tk.Tk()
    HyaApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()
