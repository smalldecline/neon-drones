"""运行中的一局游戏:读状态、按键、截图。"""
import re
import time
from pathlib import Path

from kit import ACT, APP, LVL, ROOT, Kit, ref

OUT = Path(__file__).resolve().parent.parent / "out"
LOG = "Engine.LogSubsystem.GetLogEntries"
CMD = "Engine.ConsoleSubsystem.RunConsoleCommand"
CAP = "SceneCaptureToolset.SceneCaptureToolset."
TROUBLE = r"(Blueprint Runtime Error|Accessed None|LogScript: Error|Infinite loop|蓝图运行时错误)"


class Play:
    def __init__(self, ue: Kit):
        self.ue = ue

    def __enter__(self):
        ue = self.ue
        if ue.call(APP + "IsPIERunning"):
            raise SystemExit("游戏正在运行,请先停止。")
        if ue.call(LVL + "GetCurrentLevel").split(".")[0] != f"{ROOT}/L_NeonArena":
            raise SystemExit(f"请先在编辑器里打开 {ROOT}/L_NeonArena。")
        self.errors_before = len(self.log(TROUBLE))
        ue.call(APP + "StartPIE", options={"bSimulate": False, "playMode": "PlayMode_InViewPort", "warmupSeconds": 1})
        try:
            self.attach()
        except BaseException:
            ue.call(APP + "StopPIE")
            raise
        return self

    def attach(self):
        ue = self.ue
        self.world = next(w["world"] for w in ue.call(CAP + "ListWorlds") if w["worldType"] == "PIE")
        self.player = self.actors("BP_NeonPlayer_C", "Health")[0][0]
        self.game = self.actors("BP_NeonGame_C", "Wave")[0][0]
        self.controller = self.actors("BP_NeonController_C", "Pawn")[0][0]

    def __exit__(self, *_):
        self.ue.call(APP + "StopPIE")

    def log(self, pattern):
        return self.ue.call(LOG, logCategory="", pattern=pattern, maxEntries=0)

    def errors(self):
        return self.log(TROUBLE)[self.errors_before:]

    def actors(self, klass, prop):
        """[(引用, 属性文本)],用引擎的 getall 命令一次取全。"""
        head = f"Cmd: getall {klass} {prop}$"
        pattern = rf"({head}|\d+\) {klass} /Game/\S*UEDPIE)"
        seen = len(self.log(pattern))
        self.ue.call(CMD, command=f"getall {klass} {prop}")
        for _ in range(20):  # 日志可能晚一两帧才写出
            lines = self.log(pattern)[seen:]
            time.sleep(0.05)
            if lines and len(lines) == len(self.log(pattern)) - seen:  # 不再增长才算写完
                break
        found = {}
        for line in lines:
            m = re.search(rf"(/Game/\S*UEDPIE\S+:PersistentLevel\.\w+)\.{prop} = ?(.*)", line)
            if m:
                found[m.group(1)] = m.group(2).strip()
        return [(ref(path), value) for path, value in found.items()]

    def state(self):
        g = self.ue.get(self.game, "State", "Wave", "Score", "Combo", "Alive", "ToSpawn", "Kills")
        p = self.ue.get(self.player, "Health", "Heat", "Charge", "Shots", "Hits", "Dead")
        return {**g, **{k: round(v, 1) if isinstance(v, float) else v for k, v in p.items()}}

    def where(self, actor):
        t = self.ue.call(ACT + "GetActorTransform", actor=actor)
        return tuple(t["translation"][k] for k in "xyz"), t["rotation"]

    def press(self, *keys, seconds=0.0):
        self.ue.call("InputToolset.InputToolset.ApplyInput", request={
            "entries": [{"key": {"keyName": k}, "value": {"x": 1, "y": 0, "z": 0}} for k in keys],
            "durationSeconds": seconds})

    def look(self, yaw, pitch):
        """转动鼠标;角度换算成鼠标位移(1 个单位约 0.175 度)。"""
        entries = [{"key": {"keyName": k}, "value": {"x": deg / 0.175, "y": 0, "z": 0}}
                   for k, deg in (("MouseX", yaw), ("MouseY", pitch)) if abs(deg) > 0.05]
        if entries:
            self.ue.call("InputToolset.InputToolset.ApplyInput", request={"entries": entries, "durationSeconds": 0})

    def aim(self):
        """当前视角 (yaw, pitch)。"""
        cam = ref(self.player["refPath"] + ".FirstPersonCamera")
        turn = self.ue.call(ACT + "GetComponentTransform", component=cam)["rotation"]
        return turn["yaw"], turn["pitch"]

    def shot(self, name, size=1200):
        OUT.mkdir(exist_ok=True)
        self.ue.call(CAP + "CaptureGameViewport", image_to=OUT / f"{name}.png", world=self.world, maxResolution=size)
