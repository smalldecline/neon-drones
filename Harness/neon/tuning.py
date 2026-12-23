"""数值表:所有关键数值只在这里定义一次。开发者面板、存档和定稿都从这张表生成。

试玩时暂停,点“开发者面板”(正式版不显示,连点五下“已暂停”打开),调好后点保存(存在本机)。
python tuning.py show    看保存下来的数值和定稿差在哪
python tuning.py bake    把保存的数值定稿:写进 tuned.json 和游戏资产,之后打包的正式版就用它
"""
import json
import re
import sys
from pathlib import Path

from kit import Kit, ROOT, asset, bp_class, cls

HERE = Path(__file__).resolve().parent
SAVED = HERE.parent.parent / "Saved/SaveGames/NeonTuning.sav"
FINAL = HERE / "tuned.json"

# 名字: (中文, 设计初值, 每按一下变多少, 最小, 最大)
TABLE = {
    "Gun": ("枪 · 基础伤害", 10, 1, 1, 100),
    "Grow": ("枪 · 每级火力涨幅", .3, .05, 0, 2),
    "Heat": ("枪 · 每发升温", 3.5, .25, 0, 20),
    "Buff": ("双倍伤害 · 倍数", 2, .1, 1, 5),
    "BuffTime": ("稀有增益 · 持续秒数", 8, 1, 1, 60),
    "BuffLife": ("稀有增益 · 多久后消失", 8, 1, 3, 60),
    "Nova": ("大招 · 伤害", 260, 20, 0, 5000),
    "Orb": ("大招 · 每颗能量球", 5, .5, 0, 100),
    "KillCh": ("大招 · 击杀能量倍率", 1, .1, 0, 10),
    "DodgeEn": ("完美闪避 · 能量奖励", 15, 1, 0, 100),
    "OrbRate": ("能量球 · 小怪掉率倍率", 1, .1, 0, 3),
    "HealUp": ("补血包 · 回血量", 20, 5, 0, 100),
    "DashCD": ("冲刺 · 每秒回复格数", .6, .05, .1, 5),
    "FoeDmg": ("敌人 · 伤害倍率", 1, .05, 0, 5),
    "FoeSpeed": ("敌人 · 移动倍率", 1, .05, .2, 3),
    "Pace": ("敌人 · 出场间隔倍率", 1, .1, .1, 5),
    "Swarm": ("敌人 · 小怪数量倍率", 1.2, .05, 1, 3),
    "HpRam": ("血量 · 冲撞机", 34, 5, 1, 2000),
    "HpGun": ("血量 · 炮手", 57, 5, 1, 2000),
    "HpBomb": ("血量 · 自爆机", 34, 4, 1, 2000),
    "HpTank": ("血量 · 坦克机", 430, 20, 1, 9000),
    "HpElite": ("血量 · 精英", 320, 20, 1, 9000),
    "HpTower": ("血量 · 发射塔", 320, 20, 1, 9000),
    "HpLevel": ("血量 · 每道防线涨幅", .06, .01, 0, 1),
    "LaserT": ("激光 · 蓄力秒数", 1.4, .1, .5, 5),
    "FlyT": ("飞弹 · 飞行秒数", 2.7, .1, .8, 8),
    "TowerCD": ("发射塔 · 发射间隔", 6, .5, 2, 30),
    "HpBoss": ("首领 · 血量", 12000, 500, 500, 200000),
    "BossCD": ("首领 · 出招间隔倍率", 1, .05, .3, 3),
    "DoomT": ("湮灭 · 预警秒数", 5, .25, 2, 12),
    "DoomR": ("湮灭 · 安全区半径(厘米)", 620, 20, 200, 1500),
}


def final():
    """定稿值:有 tuned.json 就用它,没有就用上面的设计初值。"""
    tuned = json.loads(FINAL.read_text(encoding="utf-8")) if FINAL.exists() else {}
    return {k: float(tuned.get("values", {}).get(k, row[1])) for k, row in TABLE.items()}, int(tuned.get("rev", 1))


def expand(text):
    """&Gun -> 当前生效的数值。"""
    return re.sub(r"&([A-Z]\w+)", lambda m: f"(`{ROOT}/BP_NeonTune.{m[1]}` (`self.Tu`))", text)


KEYS = [chr(65 + i) if i < 26 else f"A{chr(65 + i - 26)}" for i in range(len(TABLE))]

# 写进 BP_NeonGame 的部分
GAME = """
; ---- 开发者面板 ----
; 本机保存过、且和当前定稿同一版本的数值优先;否则用定稿
(fn `LoadTune`
  (set `self.Tu` (cast `$Tune` (`GameplayStatics.CreateSaveGameObject` "/Game/NeonDrones/BP_NeonTune.BP_NeonTune_C") :!pure true))
  (cast `$Tune` (`GameplayStatics.LoadGameFromSlot` "NeonTuning" 0)
    (:`then` (if (== (`$Tune.Rev` _asbp_neon_tune) (`self.TuneRev`)) (set `self.Tu` _asbp_neon_tune))))
  (`self.PushTune`))

(fn `PushTune`
  (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
    (:`then`
      (set `$Player.Tu` _asbp_neon_player (`self.Tu`))
      (`$Player.ApplyTier` _asbp_neon_player))))

(fn `Tweak` (params (Steps :type Float))
  (bind _t (`self.Tu`))
  (switch `int` (`self.DevSel`)
""" + "\n".join(f"    (:`{i}` (set `$Tune.{k}` _t (`KismetMathLibrary.FClamp` (+ (`$Tune.{k}` _t) (* Steps {float(row[2])})) {float(row[3])} {float(row[4])})))"
                for i, (k, row) in enumerate(TABLE.items())) + """)
  (set `self.DevNote` "已生效,还没保存")
  (`self.PushTune`))

(fn `KeepTune`
  (bind _t (`self.Tu`))
  (set `$Tune.Rev` _t (`self.TuneRev`))
  (set `$Tune.Text` _t (`KismetTextLibrary.Conv_TextToString` (`|FormatText` "@@""" + ";".join(f"{k}={{{a}}}" for a, k in zip(KEYS, TABLE)) + """@@"
    """ + " ".join(f":`{a}` (`$Tune.{k}` _t)" for a, k in zip(KEYS, TABLE)) + """)))
  (`GameplayStatics.SaveGameToSlot` _t "NeonTuning" 0)
  (set `self.DevNote` "已保存"))

(fn `ResetTune`
  (`GameplayStatics.DeleteGameInSlot` "NeonTuning" 0)
  (`self.LoadTune`)
  (set `self.DevNote` "已恢复成定稿数值"))
"""

# 写进 BP_NeonController 的部分。不用组合键:Ctrl+Shift 会被 Windows 拿去切换输入法
CONTROLLER = """
(event `Key|Home` :!delete)
(event `Key|T` :!delete)
(fn `DevToggle`
  (cast `$Game` (`GameplayStatics.GetGameMode`)
    (:`then`
      (bind _g _asbp_neon_game)
      (bind _on (not (`$Game.DevOn` _g)))
      (if _on
        (set `$Game.DevOn` _g true)
        (set `$Game.DevNote` _g "")
        (set `self.DevPaused` false)
        (if (not (`GameplayStatics.IsGamePaused`))
          (`self.TogglePause`)
          (set `self.DevPaused` (`GameplayStatics.IsGamePaused`)))
       (else
        (set `$Game.DevOn` _g false)
        (if (and (`self.DevPaused`) (`GameplayStatics.IsGamePaused`)) (`self.TogglePause`)))))))
(fn `DevKey` (params (Move :type Integer) (Steps :type Float))
  (cast `$Game` (`GameplayStatics.GetGameMode`)
    (:`then`
      (bind _g _asbp_neon_game)
      (if (`$Game.DevOn` _g)
        (`GameplayStatics.PlaySound2D` ~Click 0.35)
        (if (not (== Move 0)) (set `$Game.DevSel` _g (`KismetMathLibrary.Percent_IntInt` (+ (`$Game.DevSel` _g) Move """ + str(len(TABLE)) + """) """ + str(len(TABLE)) + """)))
        (if (not (== Steps 0.0)) (`$Game.Tweak` _g (* Steps (select `bool` (or (`self.IsInputKeyDown` "LeftShift") (`self.IsInputKeyDown` "RightShift")) :`true` 5.0 :`false` 1.0))))))))
(event `Key|Up` :consume false :paused true (:`Pressed` (`self.DevKey` -1 0.0)))
(event `Key|Down` :consume false :paused true (:`Pressed` (`self.DevKey` 1 0.0)))
(event `Key|Left` :consume false :paused true (:`Pressed` (`self.DevKey` 0 -1.0)))
(event `Key|Right` :consume false :paused true (:`Pressed` (`self.DevKey` 0 1.0)))
(event `Key|Delete` :consume false :paused true
  (:`Pressed` (cast `$Game` (`GameplayStatics.GetGameMode`) (:`then` (if (`$Game.DevOn` _asbp_neon_game) (`$Game.ResetTune` _asbp_neon_game))))))
; 有些小键盘没有 Delete
(event `Key|BackSpace` :consume false :paused true
  (:`Pressed` (cast `$Game` (`GameplayStatics.GetGameMode`) (:`then` (if (`$Game.DevOn` _asbp_neon_game) (`$Game.ResetTune` _asbp_neon_game))))))
; 数字键 1~7:直接跳到那道防线(7 是首领)
(fn `DevJump` (params (Target :type Integer))
  (cast `$Game` (`GameplayStatics.GetGameMode`)
    (:`then`
      (bind _g _asbp_neon_game)
      (if (`$Game.DevOn` _g)
        (set `$Game.DevOn` _g false)
        (`$Game.StartRun` _g (`$Game.Loop` _g))
        (`$Game.SkipTo` _g Target)))))
""" + "\n".join(f"(event `Key|{key}` :consume false :paused true (:`Pressed` (`self.DevJump` {i})))"
              for i, key in enumerate(("One", "Two", "Three", "Four", "Five", "Six", "Seven"), 1))

# 写进 WBP_NeonMenu 的 Tick。每行是一个按钮,点一下就选中
MENU = """
      (`self.Show` (`self.PDev`) (`$G.DevOn` _g))
      ; 正式版不显示入口;连点五下“已暂停”仍能打开
      (if (`KismetSystemLibrary.IsPackagedForDistribution`) (`Widget.SetVisibility` (`self.BDev`) "Collapsed")
        (else (`Widget.SetVisibility` (`self.BDev`) "Visible")))
      (if (not _pause) (set `self.Taps` 0))
      (if (`$G.DevOn` _g)
        (bind _sel (`$G.DevSel` _g))
        (bind _tu (`$G.Tu` _g))
""" + "\n".join(f'''        (`TextBlock.SetText` (`self.DevR{i}T`) (`|FormatText` "{{M}}{row[0]}      {{V}}" :`M` (select `bool` (== _sel {i}) :`true` "▶  " :`false` "") :`V` (`$T.{k}` _tu)))
        (`Button.SetBackgroundColor` (`self.DevR{i}`) (`KismetMathLibrary.SelectColor` (struct :`R` 0.75 :`G` 0.3 :`B` 0.02 :`A` 1.0) (struct :`R` 0.03 :`G` 0.22 :`B` 0.42 :`A` 0.92) (== _sel {i})))'''
                for i, (k, row) in enumerate(TABLE.items())) + """
        (`TextBlock.SetText` (`self.DevNote`) (`KismetTextLibrary.Conv_StringToText` (`$G.DevNote` _g))))
"""


def shells(ue):
    """BP_NeonTune:默认值就是定稿。"""
    values, rev = final()
    ue.blueprint("BP_NeonTune", cls("Engine.SaveGame"))
    ue.variables("BP_NeonTune", Rev="Integer", Text="String", **{k: ("Float", v) for k, v in values.items()})
    ue.compile("BP_NeonTune")
    ue.props(ue.cdo("BP_NeonTune"), **values)
    ue.compile("BP_NeonTune")
    ue.save("BP_NeonTune")
    kind = f"{ROOT}/BP_NeonTune Object Reference"
    for bp in ("BP_NeonGame", "BP_NeonPlayer", "BP_Drone", "BP_Pickup", "BP_Boss"):
        ue.variables(bp, Tu=kind)
    ue.variables("BP_NeonGame", TuneRev="Integer", Echo="Float", Again="Boolean", DevOn="Boolean", DevSel="Integer", DevNote="String")
    ue.functions("BP_NeonGame", LoadTune="", PushTune="", Tweak="(Steps :type Float)", KeepTune="", ResetTune="")
    ue.variables("BP_NeonController", DevPaused="Boolean")
    ue.functions("BP_NeonController", DevToggle="", DevKey="(Move :type Integer) (Steps :type Float)", DevJump="(Target :type Integer)")
    ue.compile("BP_NeonGame")
    ue.props(ue.cdo("BP_NeonGame"), TuneRev=rev)


def saved():
    """从本机存档里取出面板保存的数值。"""
    if not SAVED.exists():
        return None
    raw = SAVED.read_bytes()
    text = re.search(r"@@(.*?)@@", raw.decode("latin-1")) or re.search(r"@@(.*?)@@", raw.decode("utf-16-le", "ignore")) or re.search(
        r"@@(.*?)@@", raw[1:].decode("utf-16-le", "ignore"))
    if not text:
        sys.exit("存档里没有找到数值,请在面板里按 Enter 重新保存一次。")
    return {k: float(v.replace(",", "")) for k, v in (p.split("=") for p in text[1].split(";"))}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    mode = sys.argv[1] if len(sys.argv) > 1 else "show"
    now, rev = final()
    new = saved()
    if new is None:
        sys.exit("本机还没有保存过数值。")
    changed = {k: v for k, v in new.items() if k in now and abs(v - now[k]) > 1e-6}
    for k, v in changed.items():
        print(f"{TABLE[k][0]}:{now[k]:g} → {v:g}")
    if not changed:
        print("和定稿完全一样。")
    if mode == "bake" and changed:
        FINAL.write_text(json.dumps({"rev": rev + 1, "values": {**now, **changed}}, ensure_ascii=False, indent=1), encoding="utf-8")
        with Kit() as ue:
            shells(ue)
            ue.save("BP_NeonGame")
        print(f"已定稿,第 {rev + 1} 版。之后打包的正式版会用这组数值。")


if __name__ == "__main__":
    main()
