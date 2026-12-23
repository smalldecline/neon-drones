"""把虚幻引擎自带的第一人称模板素材复制进本项目(仓库里不包含 Epic 的素材)。
用法:python setup.py [引擎目录]    例:python setup.py "C:/Program Files/Epic Games/UE_5.9"
不写目录时,依次找环境变量 UE_ROOT、Epic 启动器登记的安装位置和常见目录。已有的文件不会被覆盖。"""
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VERSION = "UE_5.9"


def candidates():
    if len(sys.argv) > 1:
        yield Path(sys.argv[1])
        return
    if os.environ.get("UE_ROOT"):
        yield Path(os.environ["UE_ROOT"])
    listing = Path(os.environ.get("PROGRAMDATA", "C:/ProgramData")) / "Epic/UnrealEngineLauncher/LauncherInstalled.dat"
    if listing.exists():
        for item in json.loads(listing.read_text(encoding="utf-8-sig")).get("InstallationList", []):
            if item.get("AppName") == VERSION:
                yield Path(item["InstallLocation"])
    yield Path.home() / "Epic Games" / VERSION
    yield Path("C:/Program Files/Epic Games") / VERSION


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    engine = next((p for p in candidates() if (p / "Templates/TP_FirstPersonBP").is_dir()), None)
    if not engine:
        sys.exit(f"没找到带第一人称模板的 {VERSION}。请把引擎目录写在命令后面:python setup.py \"<引擎目录>\"")
    templates = engine / "Templates"
    jobs = [(templates / "TP_FirstPersonBP/Content/FirstPerson", ROOT / "Content/FirstPerson")]
    jobs += [(templates / f"TemplateResources/High/{n}/Content", ROOT / f"Content/{n}") for n in ("Characters", "Input", "LevelPrototyping")]
    pairs = [(f, to / f.relative_to(src)) for src, to in jobs for f in src.rglob("*") if f.is_file()]
    pairs.append((templates / "TP_FirstPersonBP/Config/DefaultInput.ini", ROOT / "Config/DefaultInput.ini"))
    new = [(a, b) for a, b in pairs if not b.exists()]
    for a, b in new:
        b.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(a, b)
    print(f"引擎:{engine}\n复制了 {len(new)} 个模板文件(已有 {len(pairs) - len(new)} 个)。现在可以打开 NeonDrones.uproject 了。")


if __name__ == "__main__":
    main()
