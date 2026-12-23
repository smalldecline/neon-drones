"""不显示窗口、不出声的独立游戏进程,由自动驾驶全速游玩,不影响你用电脑。
用法:python Harness/neon/auto.py [起始防线] [反应速度 3~10] [周目] [最长秒数] [首领形态]"""
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
EXE = Path(os.environ.get("UE_ROOT", Path.home() / "Epic Games/UE_5.9")) / "Engine/Binaries/Win64/UnrealEditor.exe"


def run(wave=1, skill=5.0, loop=1, limit=90, quiet=False, phase=0):
    log = ROOT / f"Harness/out/auto_{wave}_{skill}_{loop}.log"
    log.unlink(missing_ok=True)
    shutil.rmtree(ROOT / "Harness/out" / f"auto_{wave}", ignore_errors=True)
    game = subprocess.Popen([str(EXE), str(next(ROOT.glob("*.uproject"))), "/Game/NeonDrones/L_NeonArena", "-game", "-RenderOffscreen",
                             "-ResX=1280", "-ResY=720", "-nosound", "-unattended", "-nosplash", f"-abslog={log}", f"-UserDir={ROOT / 'Harness/out' / f'auto_{wave}'}",
                             f"-AutoPlay={skill}", f"-AutoWave={wave}", f"-AutoLoop={loop}", *([f"-AutoPhase={phase}"] if phase else [])])
    seen, start, text = 0, time.time(), ""
    try:
        while time.time() - start < limit and game.poll() is None:
            time.sleep(1)
            text = log.read_text(encoding="utf-8-sig", errors="replace") if log.exists() else ""
            lines = re.findall(r"AUTO (state=.*)", text)
            if not quiet:
                print(*lines[seen:], sep="\n", end="\n" if lines[seen:] else "", flush=True)
            seen = len(lines)
            if len(lines) > 4 and "state=7" in lines[-4]:  # 结算界面播完
                break
    finally:
        if game.poll() is None:
            game.kill()
            game.wait()
    bad = sorted(set(re.findall(r"(?:运行时错误|Runtime Error|Accessed None|尝试读取|LogBlueprint: Error).*", text)))
    return re.findall(r"AUTO (state=.*)", text), bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    lines, bad = run(int(a[0]) if a else 1, float(a[1]) if len(a) > 1 else 5.0, int(a[2]) if len(a) > 2 else 1, float(a[3]) if len(a) > 3 else 90, phase=int(a[4]) if len(a) > 4 else 0)
    print("运行时错误:", len(bad), *bad[:6], sep="\n  ")
