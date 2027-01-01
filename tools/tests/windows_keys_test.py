#!/usr/bin/env python3
"""Billentyű-felvétel valódi Windowson, valódi leütésekkel.

A gui_test.py csak utánozza a Windows billentyűzet-függvényeit, és az eseményeket
is maga állítja össze. Ez a teszt tényleg lenyomja a billentyűket, amerikai és
magyar kiosztással is, és azt nézi, mit vesz fel belőlük a szerkesztő ablak.

Csak Windowson fut, bejelentkezett asztalon. Futás közben ne nyúlj a géphez: a
leütéseket az az ablak kapja, amelyik épp elöl van.
"""

import ctypes
import sys
import time
import tkinter as tk
from pathlib import Path

if sys.platform != "win32":
    sys.exit("Ez a teszt csak Windowson futtatható.")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hid_tables as ht          # noqa: E402
import zwift_config_gui as g     # noqa: E402

user32 = ctypes.WinDLL("user32")
user32.LoadKeyboardLayoutW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint]
user32.LoadKeyboardLayoutW.restype = ctypes.c_void_p
user32.GetKeyboardLayout.restype = ctypes.c_void_p
user32.ActivateKeyboardLayout.argtypes = [ctypes.c_void_p, ctypes.c_uint]
user32.UnloadKeyboardLayout.argtypes = [ctypes.c_void_p]
user32.MapVirtualKeyExW.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p]

KLF_ACTIVATE = 1
SCANCODE_TO_VK = 3
EXTENDED, KEY_UP = 1, 2        # a keybd_event kapcsolói

LAYOUTS = {
    "amerikai": ("00000409", {0x29: "`", 0x02: "1234567890-=", 0x10: "QWERTYUIOP[]",
                              0x1E: "ASDFGHJKL;'", 0x2B: "\\ZXCVBNM,./"}),
    "magyar": ("0000040E", {0x29: "0", 0x02: "123456789ÖÜÓ", 0x10: "QWERTZUIOPŐÚ",
                            0x1E: "ASDFGHJKLÉÁ", 0x2B: "ŰYXCVBNM,.-", 0x56: "Í"}),
}

# Egy billentyű: (virtuális kód, scan-kód, kapcsoló). Az AltGr mellé a magyar
# kiosztásnál a Windows magától lenyom egy bal Ctrl-t is: épp ezt kell a
# felvételnek kiszűrnie.
LSHIFT, RSHIFT = (0xA0, 0x2A, 0), (0xA1, 0x36, EXTENDED)
LCTRL, RCTRL = (0xA2, 0x1D, 0), (0xA3, 0x1D, EXTENDED)
LALT, ALTGR = (0xA4, 0x38, 0), (0xA5, 0x38, EXTENDED)
R, V = (0x52, 0x13, 0), (0x56, 0x2F, 0)
ENTER, NUMPAD_ENTER = (0x0D, 0x1C, 0), (0x0D, 0x1C, EXTENDED)
NUM_LOCK = (0x90, 0x45, EXTENDED)

COMBINATIONS = [
    ((LSHIFT, R), "Shift+R"),
    ((RSHIFT, R), "R-Shift+R"),
    ((R,), "R"),                       # a jobb Shift nem ragadhat be
    ((RCTRL, R), "R-Ctrl+R"),
    ((LALT, R), "Alt+R"),
    ((ALTGR, V), "AltGr+V"),
    ((LCTRL, ALTGR, V), "Ctrl+AltGr+V"),
    ((LCTRL, LSHIFT, R), "Ctrl+Shift+R"),
    ((R,), "R"),
]

failures = 0


def check(ok, text):
    global failures
    failures += not ok
    print(("  OK   " if ok else "  HIBA ") + text)


def settle(seconds=0.03):
    """A Tk feldolgozza, amit a Windows addig átadott."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        root.update()
        time.sleep(0.002)


def send(key, up=False):
    vk, scancode, flags = key
    user32.keybd_event(vk, scancode, flags | (KEY_UP if up else 0), 0)
    settle()


def tap(key):
    send(key)
    send(key, up=True)


def key_at(scancode):
    """A scan-kód helyén lévő billentyű, az éppen beállított kiosztás szerint."""
    vk = user32.MapVirtualKeyExW(scancode, SCANCODE_TO_VK, user32.GetKeyboardLayout(0))
    return vk, scancode, 0


def captured():
    return ht.key_label(dialog._current_modifier(), dialog.key_var.get())


def keyboard_layouts():
    count = user32.GetKeyboardLayoutList(0, None)
    handles = (ctypes.c_void_p * count)()
    user32.GetKeyboardLayoutList(count, handles)
    return set(handles)


root = tk.Tk()
original = user32.GetKeyboardLayout(0)
installed = keyboard_layouts()
# A numerikus számokat a Windows csak bekapcsolt Num Lock mellett jelenti számként.
num_lock_off = not user32.GetKeyState(NUM_LOCK[0]) & 1
try:
    for name, (layout_id, rows) in LAYOUTS.items():
        print(f"\n[{name} kiosztás]")
        user32.LoadKeyboardLayoutW(layout_id, KLF_ACTIVATE)
        settle(0.2)
        check((user32.GetKeyboardLayout(0) or 0) & 0xFFFF == int(layout_id, 16),
              "a kiosztás betöltve")
        g.refresh_key_names()

        wanted = {first + i: ch for first, row in rows.items() for i, ch in enumerate(row)}
        wrong = {ht.KEY_NAMES[ht.SCANCODE_TO_HID[scan]]: ch for scan, ch in wanted.items()
                 if ht.KEY_NAMES[ht.SCANCODE_TO_HID[scan]] != ht.SIGN_NAMES.get(ch, ch)}
        check(not wrong, f"{len(wanted)} billentyű neve az, ami rajta áll (eltér: {wrong})")

        dialog = g.ActionDialog(root, "Teszt", g.Action(), event=ht.EV_CLICK)
        dialog.wait_visibility()
        dialog.capture.focus_force()
        settle(0.3)
        check(dialog.focus_get() is dialog.capture, "a felvevő mező kapja a leütéseket")
        if num_lock_off:
            tap(NUM_LOCK)
            num_lock_off = None        # visszaállítjuk a végén

        wrong = {}
        for scan, code in ht.SCANCODE_TO_HID.items():
            dialog._clear_key()
            tap(key_at(scan))
            if dialog.key_var.get() != code:
                wrong[hex(scan)] = captured()
        check(not wrong, f"{len(ht.SCANCODE_TO_HID)} billentyű a helye szerint (rossz: {wrong})")

        wrong = {}
        for vk, code in ht.WIN_NUMPAD_VK_TO_HID.items():
            dialog._clear_key()
            tap((vk, 0, 0))
            if dialog.key_var.get() != code:
                wrong[hex(vk)] = captured()
        check(not wrong, f"{len(ht.WIN_NUMPAD_VK_TO_HID)} numerikus billentyű (rossz: {wrong})")
        for key, label in ((NUMPAD_ENTER, "Numpad Enter"), (ENTER, "Enter")):
            dialog._clear_key()
            tap(key)
            check(captured() == label, f"{label} (kapott: {captured()})")

        for keys, label in COMBINATIONS:
            dialog._clear_key()
            for key in keys:
                send(key)
                settle(0.1)            # a kézzel lenyomott Ctrl nem az AltGr része
            for key in reversed(keys):
                send(key, up=True)
            check(captured() == label, f"{label} (kapott: {captured()})")
        dialog._on_cancel()
finally:
    if num_lock_off is None:
        tap(NUM_LOCK)
    user32.ActivateKeyboardLayout(original, 0)
    for handle in keyboard_layouts() - installed:
        user32.UnloadKeyboardLayout(handle)
    root.destroy()

print("\nVOLT HIBA" if failures else "\nMINDEN BILLENTYŰ-TESZT SIKERES")
sys.exit(1 if failures else 0)
