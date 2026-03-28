# -*- coding: utf-8 -*-
"""
功能一：自动连续按键辅助（侠境/试剑）。
部分全屏游戏需「以管理员身份运行」本脚本，全局热键与模拟按键才能生效。
"""

from __future__ import annotations

import ctypes
import random
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

from pynput.keyboard import Controller, Key, KeyCode, Listener

# 面板显示名 -> pynput 按键（用于匹配与模拟）
KEY_CHOICES: list[tuple[str, object]] = [
    ("F", "f"),
    ("E", "e"),
    ("Q", "q"),
    ("R", "r"),
    ("G", "g"),
    ("P", "p"),
    ("L", "l"),
    ("1", "1"),
    ("2", "2"),
    ("3", "3"),
    ("4", "4"),
    ("Space", Key.space),
    ("Enter", Key.enter),
    ("Tab", Key.tab),
]

# 界面（浅色：面板白底）
BG_OUTER = "#f2f3f5"
BG_PANEL = "#ffffff"
FG = "#2c313a"
FG_MUTED = "#5c6370"
ACCENT = "#8b6914"
STATUS_OK = "#2d6a3e"


class SpammerState:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.master_on = False
        self.running = False
        self.cps = 5
        self.spam_target_display = "F"
        self.slots: list[str] = ["F", "", "", "", ""]
        self.stop_display = "L"
        self.master_hotkey_display = "P"

    def set_master(self, v: bool) -> None:
        with self._lock:
            self.master_on = v

    def is_master_on(self) -> bool:
        with self._lock:
            return self.master_on

    def set_running(self, v: bool) -> None:
        with self._lock:
            self.running = v

    def is_running(self) -> bool:
        with self._lock:
            return self.running

    def set_cps(self, cps: int) -> None:
        with self._lock:
            self.cps = cps

    def get_cps(self) -> int:
        with self._lock:
            return self.cps

    def set_spam_target_display(self, name: str) -> None:
        with self._lock:
            self.spam_target_display = name

    def get_spam_target_display(self) -> str:
        with self._lock:
            return self.spam_target_display

    def set_slot(self, index: int, value: str) -> None:
        with self._lock:
            self.slots[index] = value

    def get_slots(self) -> list[str]:
        with self._lock:
            return list(self.slots)

    def get_selected(self) -> frozenset[str]:
        with self._lock:
            return frozenset(s for s in self.slots if s)

    def set_stop_display(self, name: str) -> None:
        with self._lock:
            self.stop_display = name

    def get_stop_display(self) -> str:
        with self._lock:
            return self.stop_display

    def set_master_hotkey_display(self, name: str) -> None:
        with self._lock:
            self.master_hotkey_display = name

    def get_master_hotkey_display(self) -> str:
        with self._lock:
            return self.master_hotkey_display


def display_to_keycode(display: str) -> object:
    for name, code in KEY_CHOICES:
        if name == display:
            return code
    if len(display) == 1:
        if display.isalpha():
            return display.lower()
        return display
    return "f"


def press_key(kb: Controller, code: object) -> None:
    kb.press(code)
    kb.release(code)


def physical_letter(key: object, letter: str) -> bool:
    letter = letter.lower()
    try:
        if key == getattr(Key, letter):
            return True
    except AttributeError:
        pass
    try:
        if isinstance(key, KeyCode) and key.char and key.char.lower() == letter:
            return True
    except (AttributeError, TypeError):
        pass
    return False


def key_matches_code(key: object, code: object) -> bool:
    if code in (Key.space, Key.enter, Key.tab):
        return key == code
    if isinstance(code, str) and len(code) == 1:
        if code.isalpha():
            return physical_letter(key, code)
        try:
            if isinstance(key, KeyCode) and key.char == code:
                return True
        except (AttributeError, TypeError):
            pass
    return False


def key_matches_display(key: object, display: str) -> bool:
    return key_matches_code(key, display_to_keycode(display))


def key_to_display(key: object) -> str | None:
    """将监听到的键转为面板显示名；无法可靠识别时返回 None。"""
    if key == Key.esc:
        return None
    for name, code in KEY_CHOICES:
        if key_matches_code(key, code):
            return name
    try:
        if isinstance(key, KeyCode) and key.char and len(key.char) == 1:
            c = key.char
            if c.isalpha():
                return c.upper()
            return c
    except (AttributeError, TypeError):
        pass
    return None


def spam_worker(state: SpammerState, kb: Controller, on_status: Callable[[str], None]) -> None:
    while state.is_running():
        cps = max(1, min(8, state.get_cps()))
        code = display_to_keycode(state.get_spam_target_display())
        try:
            press_key(kb, code)
        except Exception:
            pass
        base = 1.0 / cps
        delay = base * (1.0 + random.uniform(0.0, 0.2))
        time.sleep(delay)
    if state.is_master_on():
        on_status("连点已停止；可按候选键重新开始")
    else:
        on_status("总开关已关闭，连点已禁用")


def apply_theme(root: tk.Tk) -> None:
    root.configure(bg=BG_OUTER)
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("App.TFrame", background=BG_OUTER)
    style.configure("Panel.TFrame", background=BG_PANEL)
    style.configure("TLabel", background=BG_PANEL, foreground=FG, font=("Microsoft YaHei UI", 10))
    style.configure("Title.TLabel", background=BG_OUTER, foreground=FG, font=("Microsoft YaHei UI", 13, "bold"))
    style.configure("Sub.TLabel", background=BG_OUTER, foreground=ACCENT, font=("Microsoft YaHei UI", 11, "bold"))
    style.configure("Outer.TLabel", background=BG_OUTER, foreground=FG, font=("Microsoft YaHei UI", 10))
    style.configure("Hint.TLabel", background=BG_PANEL, foreground=FG_MUTED, font=("Microsoft YaHei UI", 9))
    style.configure("HintOuter.TLabel", background=BG_OUTER, foreground=FG_MUTED, font=("Microsoft YaHei UI", 9))
    style.configure("Status.TLabel", background=BG_PANEL, foreground=STATUS_OK, font=("Microsoft YaHei UI", 10))
    style.configure("TRadiobutton", background=BG_OUTER, foreground=FG, font=("Microsoft YaHei UI", 10))
    style.map("TRadiobutton", background=[("active", BG_OUTER)])
    style.configure("TLabelframe", background=BG_PANEL, foreground=ACCENT, font=("Microsoft YaHei UI", 10, "bold"))
    style.configure("TLabelframe.Label", background=BG_PANEL, foreground=ACCENT)
    style.configure("TSpinbox", fieldbackground=BG_PANEL, foreground=FG)
    style.configure("Key.TButton", font=("Microsoft YaHei UI", 10))


def _ensure_windows_admin() -> None:
    """在 Windows 上若非管理员则提示，并可经 UAC 以管理员重新启动。"""
    if sys.platform != "win32":
        return
    try:
        if ctypes.windll.shell32.IsUserAnAdmin():
            return
    except Exception:
        return

    MB_OKCANCEL = 0x00000001
    MB_ICONWARNING = 0x00000030
    IDOK = 1
    msg = (
        "本程序需要管理员权限，全局热键与按键模拟才能在游戏全屏下正常工作。\n\n"
        "点击「确定」将弹出 UAC，并以管理员身份重新启动本程序。"
    )
    ret = ctypes.windll.user32.MessageBoxW(0, msg, "需要管理员权限", MB_OKCANCEL | MB_ICONWARNING)
    if ret != IDOK:
        sys.exit(0)

    exe = sys.executable
    if getattr(sys, "frozen", False):
        params = subprocess.list2cmdline(sys.argv[1:])
    else:
        params = subprocess.list2cmdline(sys.argv)
    rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, None, 1)
    if rc <= 32:
        ctypes.windll.user32.MessageBoxW(
            0,
            "无法以管理员身份启动（可能已取消 UAC）。请右键程序图标选择「以管理员身份运行」。",
            "启动失败",
            0x10,
        )
    sys.exit(0)


def main() -> None:
    _ensure_windows_admin()

    state = SpammerState()
    kb = Controller()

    capture_state: dict[str, Any] = {"kind": None, "index": None}

    root = tk.Tk()
    root.title("燕云十六声侠境/试剑操作助手")
    root.resizable(False, False)
    root.attributes("-topmost", True)

    apply_theme(root)

    outer = ttk.Frame(root, style="App.TFrame", padding=(10, 8))
    outer.grid(row=0, column=0, sticky="nsew")

    status_var = tk.StringVar(value="总开关关闭中；开启后可使用候选键与停止键")

    def set_status(text: str) -> None:
        def _() -> None:
            status_var.set(text)

        root.after(0, _)

    master_var = tk.StringVar(value="off")

    def sync_master(*_a: object) -> None:
        on = master_var.get() == "on"
        state.set_master(on)
        if not on:
            state.set_running(False)
            set_status("总开关已关闭，连点已禁用")
        else:
            set_status("总开关已开启；可绑定按键或使用候选键")

    def apply_master_hotkey_toggle() -> None:
        def _() -> None:
            master_var.set("off" if master_var.get() == "on" else "on")
            sync_master()

        root.after(0, _)

    title_row = ttk.Frame(outer, style="App.TFrame")
    title_row.grid(row=0, column=0, sticky="ew")
    ttk.Label(
        title_row,
        text="功能一：笃墨蝎角力辅助",
        style="Sub.TLabel",
    ).pack(side=tk.LEFT)
    ttk.Label(title_row, text="快捷开关：", style="Outer.TLabel").pack(side=tk.LEFT, padx=(10, 0))
    btn_master_hotkey = ttk.Button(
        title_row,
        text=state.get_master_hotkey_display(),
        width=6,
        style="Key.TButton",
    )
    btn_master_hotkey.pack(side=tk.LEFT, padx=(4, 0))
    master_switch = ttk.Frame(title_row, style="App.TFrame")
    master_switch.pack(side=tk.RIGHT)
    ttk.Radiobutton(
        master_switch,
        text="关",
        variable=master_var,
        value="off",
        command=sync_master,
    ).pack(side=tk.LEFT)
    ttk.Radiobutton(
        master_switch,
        text="开",
        variable=master_var,
        value="on",
        command=sync_master,
    ).pack(side=tk.LEFT, padx=(6, 0))

    ttk.Label(
        outer,
        text="点击下方设定的按键之一时，自动按设定的次数连点，直到按下停止键",
        style="HintOuter.TLabel",
    ).grid(row=1, column=0, sticky="w", pady=(0, 4))

    ttk.Label(
        outer,
        text="为维护游戏公平，不允许超过人类平均连点速度极限。制作本程序仅为了爱护各位少东家的指关节和键盘，请勿用作不正当用途！",
        style="Hint.TLabel",
        wraplength=400,
    ).grid(row=4, column=0, sticky="w", pady=(2, 0))

    panel = ttk.LabelFrame(
        outer,
        text=" 连点设置 ",
        padding=(8, 6),
    )
    panel.grid(row=2, column=0, sticky="ew", pady=(0, 4))

    row0 = ttk.Frame(panel, style="Panel.TFrame")
    row0.grid(row=0, column=0, sticky="ew")

    ttk.Label(row0, text="每秒次数（1–8）").grid(row=0, column=0, sticky="w")
    cps_var = tk.IntVar(value=5)
    sp_cps = ttk.Spinbox(
        row0,
        from_=1,
        to=8,
        textvariable=cps_var,
        width=6,
    )
    sp_cps.grid(row=0, column=1, sticky="w", padx=(6, 0))

    ttk.Label(row0, text="停止键：").grid(row=0, column=2, sticky="w", padx=(10, 0))

    btn_stop: ttk.Button | None = None
    slot_btns: list[ttk.Button] = []

    def stop_btn_text(disp: str) -> str:
        return disp

    def slot_btn_text(disp: str) -> str:
        return disp if disp else "—"

    def set_spinbox_capture(active: bool) -> None:
        if active:
            sp_cps.state(["disabled"])
            root.focus_set()
        else:
            sp_cps.state(["!disabled"])

    def end_capture() -> None:
        capture_state["kind"] = None
        capture_state["index"] = None
        set_spinbox_capture(False)
        btn_master_hotkey.configure(text=state.get_master_hotkey_display())
        if btn_stop is not None:
            btn_stop.configure(text=stop_btn_text(state.get_stop_display()))
        for i, b in enumerate(slot_btns):
            b.configure(text=slot_btn_text(state.get_slots()[i]))

    def begin_capture_stop() -> None:
        capture_state["kind"] = "stop"
        capture_state["index"] = None
        set_spinbox_capture(True)
        if btn_stop is not None:
            btn_stop.configure(text="…")
        set_status("请按下要作为停止键的按键（Esc 取消）")

    def begin_capture_slot(idx: int) -> None:
        capture_state["kind"] = "slot"
        capture_state["index"] = idx
        set_spinbox_capture(True)
        if idx < len(slot_btns):
            slot_btns[idx].configure(text="…")
        set_status("请按下该位置的连点键（Esc 取消）")

    def begin_capture_master_hotkey() -> None:
        capture_state["kind"] = "master_hotkey"
        capture_state["index"] = None
        set_spinbox_capture(True)
        btn_master_hotkey.configure(text="…")
        set_status("请按下作为快捷总开关的按键（Esc 取消）")

    btn_master_hotkey.configure(command=begin_capture_master_hotkey)

    btn_stop = ttk.Button(
        row0,
        text=stop_btn_text(state.get_stop_display()),
        width=6,
        command=begin_capture_stop,
        style="Key.TButton",
    )
    btn_stop.grid(row=0, column=3, sticky="w", padx=(4, 0))

    _cps_syncing = False

    def sync_cps(*_args: object) -> None:
        nonlocal _cps_syncing
        if _cps_syncing:
            return
        try:
            v = int(cps_var.get())
            v = max(1, min(8, v))
            _cps_syncing = True
            try:
                if int(cps_var.get()) != v:
                    cps_var.set(v)
            finally:
                _cps_syncing = False
            state.set_cps(v)
        except (tk.TclError, ValueError):
            pass

    sp_cps.configure(command=sync_cps)
    cps_var.trace_add("write", lambda *_: sync_cps())

    key_row = ttk.Frame(panel, style="Panel.TFrame")
    key_row.grid(row=1, column=0, sticky="w", pady=(4, 0))

    for i in range(5):
        b = ttk.Button(
            key_row,
            text=slot_btn_text(state.get_slots()[i]),
            width=6,
            command=lambda idx=i: begin_capture_slot(idx),
            style="Key.TButton",
        )
        b.grid(row=0, column=i, padx=(0, 4 if i < 4 else 0), sticky="w")
        slot_btns.append(b)

    ttk.Label(panel, text="点击上列按钮后按键绑定；Esc 取消", style="Hint.TLabel").grid(
        row=2, column=0, sticky="w", pady=(4, 2)
    )

    lbl = ttk.Label(panel, textvariable=status_var, style="Status.TLabel")
    lbl.grid(row=3, column=0, sticky="w", pady=(2, 0))

    # ttk.Label(
    #     panel,
    #     text="说明：1、停止键优先；勿与连点目标重复。",
    #     style="Hint.TLabel",
    #     wraplength=400,
    # ).grid(row=4, column=0, sticky="w", pady=(2, 0))

    def start_spam(target_display: str) -> None:
        if state.is_running():
            return
        state.set_spam_target_display(target_display)
        state.set_running(True)
        set_status(f"连点中：{target_display}（按其他候选键可切换，按停止键结束）")

        def run() -> None:
            spam_worker(state, kb, set_status)

        threading.Thread(target=run, daemon=True).start()

    def switch_spam(target_display: str) -> None:
        state.set_spam_target_display(target_display)
        set_status(f"连点中：{target_display}（按其他候选键可切换，按停止键结束）")

    def stop_spam() -> None:
        if not state.is_running():
            return
        state.set_running(False)

    def on_press(key: object) -> None:
        try:
            if key == Key.esc and capture_state["kind"] is not None:
                capture_state["kind"] = None
                capture_state["index"] = None
                root.after(0, end_capture)
                root.after(0, lambda: set_status("已取消按键绑定"))
                return

            if capture_state["kind"] is not None:
                disp = key_to_display(key)
                if disp is None:
                    root.after(0, lambda: set_status("无法识别该键，请换一键或按 Esc 取消"))
                    return
                kind = capture_state["kind"]
                idx = capture_state["index"]
                capture_state["kind"] = None
                capture_state["index"] = None
                if kind == "stop":
                    state.set_stop_display(disp)
                elif kind == "slot" and isinstance(idx, int):
                    state.set_slot(idx, disp)
                elif kind == "master_hotkey":
                    state.set_master_hotkey_display(disp)
                root.after(0, end_capture)
                root.after(0, lambda d=disp: set_status(f"已设为：{d}"))
                return

            if key_matches_display(key, state.get_master_hotkey_display()):
                apply_master_hotkey_toggle()
                return

            if not state.is_master_on():
                return

            stop_disp = state.get_stop_display()
            if key_matches_display(key, stop_disp):
                if state.is_running():
                    stop_spam()
                return

            selected = state.get_selected()
            if not selected:
                return

            for disp in selected:
                if key_matches_display(key, disp):
                    if not state.is_running():
                        start_spam(disp)
                    else:
                        switch_spam(disp)
                    return
        except Exception:
            pass

    listener = Listener(on_press=on_press)
    listener.start()

    def on_close() -> None:
        state.set_running(False)
        listener.stop()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
