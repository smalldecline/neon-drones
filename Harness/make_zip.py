"""把正式版压缩成可以发给朋友的 zip:python Harness/make_zip.py。输出 Builds/NeonDrones-Windows.zip。"""
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE, TARGET = ROOT / "Builds/Shipping/Windows", ROOT / "Builds/NeonDrones-Windows.zip"
NOTE = """霓虹无人机 1.0

启动:先把整个 zip 解压,再双击“NeonDrones.exe”。
如果打不开,可以改为双击“启动游戏.bat”。这两个文件都要和 Engine 文件夹放在一起。

WASD 移动   空格 跳跃   鼠标 视角
左键 射击   Shift 冲刺   右键 冲击波
P 或 Esc 暂停   R 被击落后续关

目标:突破六道防线,击落「日蚀」。

· 弹出“Windows 已保护你的电脑”:游戏没有数字签名。确认文件来自你信任的人,再点“更多信息”→“仍要运行”。
· 提示缺少运行库:运行 Engine\\Extras\\Redist\\en-us\\vc_redist.x64.exe。
"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    skip = lambda p: p.name.startswith("Manifest_") or p.suffix == ".pdb" or "arm64" in p.name or "Saved" in p.parts  # noqa: E731
    with zipfile.ZipFile(TARGET, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        z.writestr("NeonDrones/玩法说明.txt", NOTE.replace("\n", "\r\n").encode("utf-8-sig"))
        bat = (ROOT / "Harness/launch.bat").read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        z.writestr("NeonDrones/启动游戏.bat", bat)
        for path in sorted(SOURCE.rglob("*")):
            if path.is_file() and not skip(path.relative_to(SOURCE)):
                z.write(path, Path("NeonDrones") / path.relative_to(SOURCE))
    with zipfile.ZipFile(TARGET) as z:
        assert z.testzip() is None
        print(TARGET, f"{TARGET.stat().st_size / 1e6:.0f} MB,{len(z.namelist())} 个文件,校验通过")


if __name__ == "__main__":
    main()
