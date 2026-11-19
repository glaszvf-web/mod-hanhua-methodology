# -*- coding: utf-8 -*-
"""游戏实机自动验证闭环（通用版, 双地铁实战验证）
用法示例:
  python selftest_game.py --game-dir "E:\\...\\Metro 2033 Redux" --appid 286690 \
      --deploy E:\\...\\winmm_cn_v5.dll --log Metro2033AdvancedConfigurator.log \
      --font C:\\Windows\\Fonts\\simhei.ttf --shot out.png

流程: 部署dll/字体 -> steam://rungameid 拉起(直启exe无效) -> 轮询mod日志
(注意: mod启动会截断日志, 基线自动归零) -> 菜单就绪后置窗口焦点 ->
SendInput注入菜单键 -> 截图 -> 关菜单 -> 结束进程。
退出码: 0=菜单打开且截图成功, 1=崩溃/超时/退出。"""
import argparse, subprocess, time, sys, ctypes, shutil, os
from ctypes import wintypes
from pathlib import Path
from PIL import ImageGrab
sys.stdout.reconfigure(encoding="utf-8")

ap = argparse.ArgumentParser()
ap.add_argument("--game-dir", required=True)
ap.add_argument("--appid", required=True)
ap.add_argument("--exe", default="metro.exe")
ap.add_argument("--log", required=True, help="mod日志文件名(相对游戏目录)")
ap.add_argument("--deploy", help="待部署的mod dll(拷为游戏目录winmm.dll)")
ap.add_argument("--font", help="附带拷贝的字体ttf(根目录+Fonts\\)")
ap.add_argument("--menu-key", type=lambda x: int(x, 0), default=0x70, help="菜单键VK码, 默认F1=0x70")
ap.add_argument("--menu-ready", default="menu observed|menu ready")
ap.add_argument("--crash-mark", default="Exception observed")
ap.add_argument("--open-mark", default="菜单打开|Menu opened")
ap.add_argument("--shot", default="verify_shot.png")
ap.add_argument("--boot-wait", type=int, default=150)
ap.add_argument("--post-menu-wait", type=int, default=15)
A = ap.parse_args()

user32 = ctypes.windll.user32
LOG = Path(A.game_dir) / A.log

if A.deploy:
    shutil.copyfile(A.deploy, str(Path(A.game_dir) / "winmm.dll"))
    print("[*] 已部署", A.deploy)
if A.font:
    shutil.copyfile(A.font, str(Path(A.game_dir) / os.path.basename(A.font)))
    fdir = Path(A.game_dir) / "Fonts"
    fdir.mkdir(exist_ok=True)
    shutil.copyfile(A.font, str(fdir / os.path.basename(A.font)))
    print("[*] 字体已拷贝", os.path.basename(A.font))

class KEYBDIN(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]
class INP(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("ki", KEYBDIN)]
def send_vk(vk):
    a = (INP * 1)(INP(type=1, ki=KEYBDIN(vk, 0, 0, 0, None)))
    user32.SendInput(1, a, ctypes.sizeof(INP)); time.sleep(0.05)
    a = (INP * 1)(INP(type=1, ki=KEYBDIN(vk, 0, 2, 0, None)))
    user32.SendInput(1, a, ctypes.sizeof(INP))

WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
def find_hwnd(pid):
    found = []
    def cb(h, l):
        p = wintypes.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(h):
            n = ctypes.create_unicode_buffer(64)
            user32.GetWindowTextW(h, n, 64)
            if n.value: found.append((h, n.value))
        return True
    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return found

def game_pid():
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq " + A.exe, "/FO", "CSV"], capture_output=True)
    for line in r.stdout.decode("gbk", "replace").splitlines():
        if line.startswith('"%s"' % A.exe):
            return int(line.split('","')[1])
    return 0

before = LOG.stat().st_size if LOG.exists() else 0
subprocess.Popen(["cmd", "/c", "start", "", "steam://rungameid/" + A.appid])
print("[*] steam 启动, 日志基线 %d" % before)

def fresh():
    global before
    if LOG.stat().st_size < before: before = 0
    return LOG.read_text(encoding="utf-8", errors="replace")[before:]

def kill():
    subprocess.run(["taskkill", "/F", "/IM", A.exe], capture_output=True)

t0 = time.time(); ok = False
while time.time() - t0 < A.boot_wait:
    time.sleep(8)
    txt = fresh()
    if A.crash_mark in txt:
        print("[!] 崩溃:"); print(txt[-500:]); kill(); sys.exit(1)
    if any(m in txt for m in A.menu_ready.split("|")):
        print("[%ds] 菜单就绪" % (time.time() - t0)); ok = True; break
    if not game_pid() and time.time() - t0 > 30:
        print("[!] 游戏退出"); print(txt[-300:]); kill(); sys.exit(1)
if not ok:
    print("[!] 超时"); kill(); sys.exit(1)
time.sleep(A.post_menu_wait)

pid = game_pid(); wins = find_hwnd(pid)
print("[*] pid=%d 窗口=%s" % (pid, wins))
hwnd = wins[0][0] if wins else 0
if hwnd:
    send_vk(0x12)                                   # ALT 解前台锁
    user32.ShowWindow(hwnd, 9); time.sleep(0.3)
    user32.SetForegroundWindow(hwnd); time.sleep(1.2)
    print("[*] 前台:", user32.GetForegroundWindow() == hwnd)

send_vk(A.menu_key)
time.sleep(4)
txt = fresh()
opened = any(m in txt for m in A.open_mark.split("|"))
print("[*] 菜单打开日志:", opened)
ImageGrab.grab().save(A.shot)
print("[*] 截图:", A.shot)
send_vk(A.menu_key); time.sleep(1)
kill()
print("[*] RESULT:", "MENU_OPENED" if opened else "NO_MENU_LOG")
sys.exit(0 if opened else 1)
