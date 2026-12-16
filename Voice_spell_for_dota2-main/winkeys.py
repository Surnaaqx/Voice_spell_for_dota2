"""Нажатие клавиш в Windows по скан-кодам (физическим клавишам).

Игры читают скан-коды, поэтому раскладка (русская/английская) не мешает.
"""
import ctypes
from ctypes import c_int32, c_size_t, c_uint16, c_uint32

SCAN = {"esc": 0x01, "tab": 0x0F, "enter": 0x1C, "ctrl": 0x1D, "shift": 0x2A,
        "alt": 0x38, "space": 0x39, "f11": 0x57, "f12": 0x58}
for start, row in [(0x02, "1234567890-="), (0x10, "qwertyuiop[]"),
                   (0x1E, "asdfghjkl;'`"), (0x2B, "\\zxcvbnm,./")]:
    SCAN.update({ch: start + i for i, ch in enumerate(row)})
SCAN.update({f"f{i}": 0x3A + i for i in range(1, 11)})

KEYUP, SCANCODE = 0x0002, 0x0008


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", c_uint16), ("wScan", c_uint16), ("dwFlags", c_uint32),
                ("time", c_uint32), ("dwExtraInfo", c_size_t)]


class MOUSEINPUT(ctypes.Structure):  # нужен только ради правильного размера INPUT
    _fields_ = [("dx", c_int32), ("dy", c_int32), ("mouseData", c_uint32),
                ("dwFlags", c_uint32), ("time", c_uint32), ("dwExtraInfo", c_size_t)]


class UNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", c_uint32), ("u", UNION)]


def send(key, up=False):
    flags = SCANCODE | (KEYUP if up else 0)
    event = INPUT(1, UNION(ki=KEYBDINPUT(0, SCAN[key], flags, 0, 0)))  # 1 = клавиатура
    if ctypes.windll.user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(INPUT)) != 1:
        raise OSError("Windows не принял нажатие (запустите программу от администратора)")
