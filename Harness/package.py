"""打包 Windows 版:python Harness/package.py [Development|Shipping]。输出在 Builds/<配置>/Windows。"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE = Path(os.environ.get("UE_ROOT", Path.home() / "Epic Games/UE_5.9")) / "Engine"


def main():
    config = sys.argv[1] if len(sys.argv) > 1 else "Development"
    project = next(ROOT.glob("*.uproject"))
    return subprocess.call([
        str(ENGINE / "Build/BatchFiles/RunUAT.bat"), "BuildCookRun", f"-project={project}", "-noP4",
        "-platform=Win64", f"-clientconfig={config}", "-build", "-cook", "-stage", "-pak", "-iostore",
        "-compressed", "-prereqs", "-package", "-archive", f"-archivedirectory={ROOT / 'Builds' / config}",
        "-unattended", "-utf8output", f"-unrealexe={ENGINE / 'Binaries/Win64/UnrealEditor-Cmd.exe'}",
        *(["-nodebuginfo"] if config == "Shipping" else [])])


if __name__ == "__main__":
    sys.exit(main())
