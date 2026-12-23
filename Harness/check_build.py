"""启动打包好的游戏,只向它自己的窗口发按键,截图并检查日志和退出。
用法:python Harness/check_build.py [Development|Shipping|解压后的绝对路径]"""
import ctypes
import re
import struct
import subprocess
import sys
import time
import zlib
from ctypes import wintypes as w
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "Harness/out"
user, gdi = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
user.GetDC.restype = gdi.CreateCompatibleDC.restype = gdi.CreateCompatibleBitmap.restype = gdi.SelectObject.restype = ctypes.c_void_p
for f, args in ((user.PrintWindow, [w.HWND, ctypes.c_void_p, w.UINT]), (user.GetDC, [w.HWND]),
                (gdi.CreateCompatibleDC, [ctypes.c_void_p]), (gdi.CreateCompatibleBitmap, [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]),
                (gdi.SelectObject, [ctypes.c_void_p] * 2), (user.PostMessageW, [w.HWND, w.UINT, w.WPARAM, w.LPARAM]),
                (gdi.GetDIBits, [ctypes.c_void_p, ctypes.c_void_p, w.UINT, w.UINT, ctypes.c_void_p, ctypes.c_void_p, w.UINT])):
    f.argtypes = args


def window(exe_dir):
    """找到由这个安装包启动的游戏窗口。"""
    k = ctypes.WinDLL("kernel32")
    found = []

    @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def visit(h, _):
        pid, name, size = w.DWORD(), ctypes.create_unicode_buffer(600), w.DWORD(600)
        user.GetWindowThreadProcessId(h, ctypes.byref(pid))
        p = k.OpenProcess(0x1000, False, pid.value)
        if p:
            k.QueryFullProcessImageNameW(p, 0, name, ctypes.byref(size))
            k.CloseHandle(p)
            cls = ctypes.create_unicode_buffer(100)
            user.GetClassNameW(h, cls, 100)
            if name.value.lower().startswith(str(exe_dir).lower()) and cls.value == "UnrealWindow" and user.IsWindowVisible(h):
                found.append(h)
        return True
    user.EnumWindows(visit, 0)
    return found[0] if found else None


def shot(h, name):
    r = w.RECT()
    user.GetWindowRect(h, ctypes.byref(r))
    W, H = r.right - r.left, r.bottom - r.top
    dc = user.GetDC(None)
    mem, bmp = gdi.CreateCompatibleDC(dc), gdi.CreateCompatibleBitmap(dc, W, H)
    gdi.SelectObject(mem, bmp)
    user.PrintWindow(h, mem, 2)
    head = struct.pack("<IiiHHIIiiII", 40, W, -H, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(W * H * 4)
    gdi.GetDIBits(mem, bmp, 0, H, buf, ctypes.create_string_buffer(head), 0)
    px = bytearray(buf.raw)
    px[0::4], px[2::4] = px[2::4], px[0::4]
    px[3::4] = b"\xff" * (W * H)
    rows = b"".join(b"\0" + px[y * W * 4:(y + 1) * W * 4] for y in range(H))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))  # noqa: E731
    (OUT / f"{name}.png").write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 6, 0, 0, 0))
                                      + chunk(b"IDAT", zlib.compress(rows, 3)) + chunk(b"IEND", b""))


def key(h, vk, hold=0.1):
    user.PostMessageW(h, 0x100, vk, 1)
    time.sleep(hold)
    user.PostMessageW(h, 0x101, vk, 0xC0000001)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    where = sys.argv[1] if len(sys.argv) > 1 else "Development"
    base = Path(where).resolve() if Path(where).is_absolute() else ROOT / "Builds" / where / "Windows"
    # 直接启动带 Epic 签名的游戏程序,参数与启动器相同
    exe = next((base / "Engine/Binaries/Win64").glob("UnrealGame*.exe"))
    project = next(p for p in base.iterdir() if p.is_dir() and p.name != "Engine")
    t0 = time.time()
    subprocess.Popen([str(exe), str(project / f"{project.name}.uproject"), "-windowed", "-ResX=1280", "-ResY=720"])
    h = None
    while not h and time.time() - t0 < 60:
        time.sleep(0.5)
        h = window(base)
    if not h:
        sys.exit("60 秒内没有出现游戏窗口")
    print(f"窗口出现:{time.time() - t0:.1f} 秒")
    time.sleep(4)
    shot(h, "build_1_title")
    key(h, 0x0D)
    time.sleep(3)
    shot(h, "build_2_intro")
    key(h, 0x0D)  # 菜单按钮不响应模拟点击,只能用键盘;鼠标点击在 play.py menu 里测
    time.sleep(7)
    middle = (360 << 16) | 640
    user.PostMessageW(h, 0x201, 1, middle)
    time.sleep(0.5)
    shot(h, "build_3_fight")
    user.PostMessageW(h, 0x202, 0, middle)
    key(h, 0x1B)
    time.sleep(1)
    shot(h, "build_4_pause")  # 正式版这里不该有“开发者面板”按钮
    user.PostMessageW(h, 0x10, 0, 0)  # 关闭窗口
    end = time.time() + 15
    while time.time() < end and window(base):
        time.sleep(0.5)
    print("关闭窗口:", "正常退出" if not window(base) else "失败,窗口还在")
    for log in base.glob("*/Saved/Logs/*.log"):
        text = log.read_text(encoding="utf-8-sig", errors="replace")
        bad = [x for x in text.splitlines() if re.search(r"Error:|Fatal|Accessed None|Runtime Error", x)]
        print(log.name, "| 错误", len(bad), *bad[:5], sep="\n  ")
        print(*[x[:200] for x in text.splitlines() if re.search(r"Game class is|Bringing World|RHI.*Adapter|LogExit: Exiting", x)][:6], sep="\n")


if __name__ == "__main__":
    main()
