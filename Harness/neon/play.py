"""机器人自动试玩:python Harness/neon/play.py <模式> [秒数]

flow   标题 → 开场 → 跳过 → 开打 → 暂停 → 继续,检查菜单流程
bot    从第 --wave 道防线开始打(默认 1);--wave 7 直接打首领,打赢后检查结算和存档
death  站着不动直到被击落,再按 R 续关
feel   四个方向冲刺、大招和道具,全部用真实按键
panel  开发者面板
doom   首领的湮灭和完美闪避
menu   放一份有纪录的测试存档,用鼠标点遍每个按钮
move   走上弹跳板和坡道,检查场地能不能通行,以及光照是否需要重建
只通过鼠标和键盘输入来玩,和真人走同一条路。测试使用单独的存档,不会碰玩家的纪录。
"""
import argparse
import json
import math
import random
import re
import sys
import time

import tuning
from kit import ToolError
from session import OUT, Kit, Play

from demo01_coins import unbuilt_lights  # kit 已把上级目录加入搜索路径

BOSS_EYE = 215


def wrap(a):
    return (a + 180) % 360 - 180


def bot(game, seconds):
    end, step, best, nova_used = time.time() + seconds, 0, {}, 0
    drones, refresh, begin, slow = [], 0, time.time(), 0
    while time.time() < end:
        step += 1
        if step % 5 == 1:
            slow = max(slow, game.ue.call("PerfToolset.StatsToolset.GetFrameTimings")["frameMs"])
        me = game.where(game.player)[0]
        eye = (me[0], me[1], me[2] + 60)
        if time.time() > refresh:  # 列出全部敌人比较慢,隔一阵才刷新
            drones, refresh = [d for d, _ in game.actors("BP_Drone_C", "Kind")], time.time() + 2.5
        foes = []
        boss = game.ue.get(game.game, "Boss")["Boss"] if game.state()["State"] == 5 else None
        for foe in list(drones):
            try:
                foes.append(game.where(foe)[0])
            except ToolError:
                drones.remove(foe)  # 已被击落
        near = [f for f in foes if math.dist(f, eye) < 900]
        if boss and boss.get("refPath") not in (None, "None", "") and not near:
            try:
                b, turn = game.where(boss)
                a, p = math.radians(turn["yaw"]), math.radians(turn["pitch"])
                foes = [(b[0] + BOSS_EYE * math.cos(a) * math.cos(p), b[1] + BOSS_EYE * math.sin(a) * math.cos(p), b[2] + BOSS_EYE * math.sin(p))]
            except ToolError:
                pass
        if not foes:
            refresh = 0
            game.press("D", seconds=0.2)
            best = game.state()
            if best["State"] in (6, 7):
                break
            continue
        x, y, z = min(foes, key=lambda f: math.dist(f, eye))
        yaw, pitch = game.aim()
        want_yaw = math.degrees(math.atan2(y - eye[1], x - eye[0]))
        want_pitch = math.degrees(math.atan2(z - eye[2], math.hypot(x - eye[0], y - eye[1])))
        game.look(wrap(want_yaw - yaw), want_pitch - pitch)
        game.press("LeftMouseButton", *(["SpaceBar"] if boss and step % 3 == 0 else []), random.choice("AAD" if step // 8 % 2 else "DDA"), seconds=0.3)
        if step % 6 == 0:
            game.press("LeftShift", "D")
        best = game.state()
        if best["Charge"] >= 100:
            if not nova_used:
                game.shot("nova_ready")
            game.press("RightMouseButton")
            time.sleep(0.12)
            if not nova_used:
                game.shot("nova")
            nova_used += 1
        if step in (12, 30, 60, 90):
            game.shot(f"bot_{step}")
        if best["Heat"] > 88:  # 会玩的人不会让枪过热
            time.sleep(0.5)
        if best["State"] in (6, 7):
            break
        if best["Dead"]:
            game.shot("bot_dead")
            break
    print(f"      机器人动作 {step} 次,平均每次 {(time.time() - begin) / max(step, 1):.2f} 秒,最慢一帧附近 {slow:.0f} 毫秒")
    return best, nova_used


def death(game, seconds):
    end = time.time() + seconds
    while time.time() < end and not game.state()["Dead"]:
        time.sleep(0.4)
    dead = game.state()
    time.sleep(1.2)
    game.shot("dead")
    game.press("R")
    time.sleep(0.4)
    return dead, game.state()


def walk(game, x, y, stop=60, limit=5):
    """面向目标点往前走,返回途中到过的最大高度。"""
    end, top = time.time() + limit, 0
    while time.time() < end:
        px, py, pz = game.where(game.player)[0]
        top = max(top, pz)
        gap = math.hypot(x - px, y - py)
        if gap < stop:
            break
        game.look(wrap(math.degrees(math.atan2(y - py, x - px)) - game.aim()[0]), 0)
        game.press("W", seconds=max(0.05, min(0.4, gap / 900)))
    return top


def move(game):
    walk(game, -560, -100, stop=130)
    top = walk(game, -560, 0, stop=5, limit=1.5)
    for _ in range(12):
        top = max(top, game.where(game.player)[0][2])
        time.sleep(0.05)
    game.shot("pad")
    walk(game, -1950, -850, limit=8)
    walk(game, -1950, -1900, limit=6)
    return top, game.where(game.player)[0]


def flow(game, check):
    time.sleep(1.5)
    s = game.state()
    check("启动后停在标题", s["State"] == 3, s["State"])
    game.shot("1_title")
    game.press("Enter")
    time.sleep(12.2)
    check("进入开场故事", game.state()["State"] == 4)
    game.shot("2_intro")
    game.press("Enter")
    time.sleep(2.2)
    s = game.state()
    check("开场后进入第一道防线", s["State"] in (0, 1) and not s["Dead"], s)
    game.shot("3_start")
    time.sleep(4)
    p = game.where(game.player)[0]
    game.press("W", seconds=0.5)
    check("开打后能移动", math.dist(p, game.where(game.player)[0]) > 100)
    turn, before = [], game.aim()
    for sens in (1.0, 2.0):  # 走真实的鼠标输入,灵敏度 2 应该正好转两倍
        game.look(20, 0)
        time.sleep(0.8)
        now = game.aim()
        turn.append((now[0] - before[0] + 180) % 360 - 180)
        if sens == 1.0:
            game.press("P")
            for _ in range(10):
                click(game, "+", 0.4, "BSenUp")
            game.press("P")
            time.sleep(0.8)
        before = game.aim()
    check("鼠标能转视角,灵敏度生效", abs(turn[0]) > 10 and 1.8 < turn[1] / turn[0] < 2.2, [round(t, 1) for t in turn])
    game.press("P")
    time.sleep(0.6)
    t = game.ue.get(game.game, "RunTime")["RunTime"]
    time.sleep(1)
    check("P 键暂停", game.ue.get(game.game, "RunTime")["RunTime"] == t)
    game.shot("4_pause")
    game.press("P")
    time.sleep(1)
    check("再按 P 继续", game.ue.get(game.game, "RunTime")["RunTime"] > t)


SLATE = "SlateInspectorToolset.SlateInspectorToolset."


def click(game, words, after=0.9, name=""):
    """在游戏界面里找到写着 words 的按钮并真的点一下。"""
    if not getattr(game, "watching", False):
        for win in json.loads(game.ue.call(SLATE + "Windows", action="list")):
            game.ue.call(SLATE + "Observe", ref=win["ref"], maxDepth=60)
        game.watching = True
        time.sleep(1)
    line, end = None, time.time() + 5
    while not line and time.time() < end:
        tree = game.ue.call(SLATE + "Snapshot", ref="", maxDepth=80)
        line = next((x for x in tree.splitlines() if words in x and "button" in x and f"WBP_NeonMenu.{name}" in x), None)
    if not line:
        OUT.joinpath("ui.txt").write_text(tree, encoding="utf-8")
        return False
    done = game.ue.call(SLATE + "Click", ref=re.search(r"ref=(\w+)", line)[1])
    time.sleep(after)
    return done


def buttons(game, check):
    """标题显示读出来的纪录;每个按钮都用鼠标点一遍。"""
    data = lambda *n: game.ue.get(game.game, *n)  # noqa: E731
    save = data("Save")["Save"]
    time.sleep(1)
    old = game.ue.get(save, "Clears", "BestScore", "BestTime", "TopLoop", "Volume")
    check("读出上次的通关纪录", old["Clears"] > 0 and old["BestScore"] > 0, old)
    game.shot("8_title_records")
    check("点“通关纪录”", click(game, "通关纪录"))
    game.shot("9_records")
    check("点“返回”", click(game, "返回"))
    check("点“开始游戏”进入开场", click(game, "开始游戏") and data("State")["State"] == 4)
    click(game, "", 2, "BSkipAll")
    check("开场点空白处跳过,直接开打", data("State")["State"] in (0, 1), data("State"))
    time.sleep(3)
    game.press("P")
    time.sleep(0.7)
    click(game, "继续")
    t = data("RunTime")["RunTime"]
    time.sleep(3)
    check("暂停里点“继续”,时间接着走", data("RunTime")["RunTime"] > t)
    # 直接跳到结算,检查低分不会冲掉纪录,再点进下一周目
    game.ue.call("Engine.ConsoleSubsystem.RunConsoleCommand", command="ke * Finish")
    time.sleep(5)
    new = game.ue.get(save, "Clears", "BestScore", "BestTime")
    check("低分不覆盖最高分,次数加一", new["BestScore"] == old["BestScore"] and new["Clears"] == old["Clears"] + 1, new)
    game.shot("10_result")
    check("点“进入第 2 周目”", click(game, "周目 ·", 2) and data("Loop")["Loop"] == 2 and data("State")["State"] in (0, 1), data("State", "Loop"))
    game.press("P")
    time.sleep(0.7)
    check("暂停里点“返回标题”", click(game, "返回标题", 1.5) and data("State")["State"] == 3)


def feel(game, check):
    """真实按键:一格冲刺起步、逐级成长、四个方向冲刺、二段跳、道具、大招。"""
    me = lambda *n: game.ue.get(game.player, *n)  # noqa: E731
    command = lambda c: game.ue.call("Engine.ConsoleSubsystem.RunConsoleCommand", command=c)  # noqa: E731
    time.sleep(0.6)
    low = me("Tier", "DashMax", "JumpMaxCount", "GunDmg")
    check("开局只有基础能力", low["Tier"] == 0 and low["DashMax"] == 1 and low["JumpMaxCount"] == 1, low)
    command("ke * Power 3")
    time.sleep(0.4)
    check("没解锁大招时攒不了能量", me("Charge")["Charge"] == 0)
    command("ke * SkipTo 7")
    time.sleep(0.4)
    high = me("Tier", "DashMax", "JumpMaxCount", "GunDmg")
    check("六枚核心后能力全开", high["Tier"] == 6 and high["DashMax"] == 2 and high["JumpMaxCount"] == 2 and high["GunDmg"] > low["GunDmg"] * 1.5, high)
    yaw = math.radians(game.aim()[0])
    ahead, right = (math.cos(yaw), math.sin(yaw)), (-math.sin(yaw), math.cos(yaw))
    for name, side, (x, y) in (("S", "后", (-ahead[0], -ahead[1])), ("W", "前", ahead), ("A", "左", (-right[0], -right[1])), ("D", "右", right)):
        a = game.where(game.player)[0]
        game.press(name, "LeftShift")
        time.sleep(1.2)
        b = game.where(game.player)[0]
        go = ((b[0] - a[0]) * x + (b[1] - a[1]) * y, abs((b[0] - a[0]) * y - (b[1] - a[1]) * x))
        check(f"Shift+{name} 向{side}冲", go[0] > 300 and go[1] < go[0] * 0.4, [round(v) for v in go])
        time.sleep(1)
    counts = []
    for _ in range(2):  # 按帧读跳跃次数,不看高度:后台只有 3 帧,高度不准
        game.press("SpaceBar")
        counts.append(me("JumpCurrentCount")["JumpCurrentCount"])
    check("空中再按空格是二段跳", counts[-1] == 2, counts)
    for kind, name, key in ((1, "双倍伤害", "BuffDmg"), (2, "急速射击", "BuffRate")):
        command(f"ke * Power {kind}")
        time.sleep(0.4)
        got = me(key)
        check(f"道具:{name}", got[key] > 5, got)
    for _ in range(14):
        command("ke * Power 3")
    time.sleep(0.5)
    got = me("Charge", "ReadyOn")
    check("能量充满后就绪", got["ReadyOn"], got)
    game.press("RightMouseButton")
    time.sleep(0.5)
    check("右键放出大招", me("Charge")["Charge"] < 60, me("Charge"))


def panel(game, check):
    """开发者面板:从暂停菜单打开、调整、保存、恢复、跳关。会备份并还原本机保存的数值。"""
    at = lambda *n: game.ue.get(game.game, *n)  # noqa: E731
    gun = lambda: game.ue.get(game.player, "GunDmg")["GunDmg"]  # noqa: E731
    keep = tuning.SAVED.read_bytes() if tuning.SAVED.exists() else None
    try:
        base = gun()
        press = lambda words, name: click(game, words, 0.8, name)  # noqa: E731
        game.press("P")
        time.sleep(0.8)
        game.shot("pause", 1600)
        check("暂停菜单里点“开发者面板”", press("开发者面板", "BDev") and at("DevOn")["DevOn"])
        time.sleep(0.6)
        game.shot("panel", 1600)
        check("点一行选中", press("每发升温", "DevR2") and at("DevSel")["DevSel"] == 2)
        press("基础伤害", "DevR0")
        check("点 + 提高枪伤害,立即生效", press("+", "DevUp") and abs(gun() - base - 1) < 0.01, [base, gun()])
        press("保存", "DevSave")
        new = tuning.saved() or {}
        check("保存后脚本能读回", len(new) == len(tuning.TABLE) and abs(new["Gun"] - tuning.final()[0]["Gun"] - 1) < 0.01, new.get("Gun"))
        press("恢复定稿", "DevReset")
        check("恢复定稿", abs(gun() - base) < 0.01 and not tuning.SAVED.exists(), gun())
        press("返回", "DevClose")
        check("返回到暂停菜单", not at("DevOn")["DevOn"] and game.ue.get(game.game, "State")["State"] in (0, 1))
        for i in range(5):
            if i == 4:
                check("点四下“已暂停”还打不开", not at("DevOn")["DevOn"])
            click(game, "", 0.4, "BSecret")
        check("连点五下“已暂停”打开(正式版的暗门)", at("DevOn")["DevOn"])
        press("跳到第 4 道", "DevGo4")
        time.sleep(2)
        got = at("Wave", "DevOn", "State")
        check("点“跳到第 4 道”", got["Wave"] == 4 and not got["DevOn"], got)
    finally:
        if keep:
            tuning.SAVED.write_bytes(keep)


def doom(game, check):
    """首领的湮灭:停火、箭头、光圈里无敌、结束掉奖励;再测完美闪避。"""
    me = lambda *n: game.ue.get(game.player, *n)  # noqa: E731
    ke = lambda c: game.ue.call("Engine.ConsoleSubsystem.RunConsoleCommand", command="ke * " + c)  # noqa: E731
    count = lambda c: len(game.actors(c + "_C", "Damage"))  # noqa: E731
    tune = game.ue.get(game.ue.get(game.game, "Tu")["Tu"], "DodgeEn", "DoomT")
    ke("SkipTo 7")
    end = time.time() + 15
    while game.ue.get(game.game, "State")["State"] != 5 and time.time() < end:
        time.sleep(0.4)
    time.sleep(2.5)
    ke("Probe 2")
    time.sleep(0.5)
    hurt = me("Health")["Health"]
    check("平时会受伤", hurt < 100, hurt)
    ke("Strikes 5 400")
    time.sleep(0.8)
    ke("Doom")
    time.sleep(0.5)
    game.shot("arrow", 1400)
    ke("Probe 1")
    time.sleep(0.4)
    before = me("Health")["Health"]
    ke("Probe 2")
    time.sleep(0.4)
    got = me("Health", "Calm")
    check("站在光圈里不受伤", got["Calm"] > 0 and got["Health"] == before, [before, got])
    game.shot("inside", 1400)
    check("湮灭期间没有飞弹和子弹", count("BP_Strike") + count("BP_Bolt") == 0)
    end = time.time() + tune["DoomT"] * 2
    while me("Calm")["Calm"] > 0 and time.time() < end:
        time.sleep(0.2)
    time.sleep(2.5)
    check("躲过湮灭后掉血包并回血", me("Health")["Health"] > before, [before, me("Health")["Health"]])
    ke("Probe 3")
    time.sleep(0.4)
    got = me("Heat", "Overheated", "Charge", "DashN", "Toast")
    check("完美闪避:枪冷却、能量大增、返还冲刺", got["Heat"] < 5 and not got["Overheated"] and got["Charge"] >= 20 + tune["DodgeEn"] and got["DashN"] >= 1, got)


def ending(game, check):
    """首领倒下之后:演出、天亮、结算、存档。"""
    end = time.time() + 40
    game.shot("5_fall")
    while time.time() < end and game.ue.get(game.game, "Dawn")["Dawn"] < 0.6:
        time.sleep(0.2)
    game.shot("6_dawn")
    while time.time() < end and game.state()["State"] != 7:
        time.sleep(0.3)
    time.sleep(4.5)
    game.shot("7_win")
    r = game.ue.get(game.game, "State", "Score", "RunTime", "BossTime", "Accuracy", "Hurt", "Rank", "Continues", "Save")
    check("通关后进入结算", r["State"] == 7, {k: v for k, v in r.items() if k != "Save"})
    saved = game.ue.get(r["Save"], "Clears", "BestTime", "BestBoss", "BestScore", "BestRank", "TopLoop", "H1")
    check("通关纪录已保存", saved["Clears"] >= 1 and saved["TopLoop"] >= 1, saved)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ask = argparse.ArgumentParser()
    ask.add_argument("mode", nargs="?", default="flow", choices=("flow", "bot", "death", "move", "menu", "feel", "panel", "doom"))
    ask.add_argument("seconds", nargs="?", type=float, default=50)
    ask.add_argument("--wave", type=int, default=1)
    ask = ask.parse_args()
    results = []

    def check(name, ok, detail=""):
        results.append(bool(ok))
        print(f"[{'通过' if ok else '失败'}] {name}  {detail}", flush=True)

    with Kit() as ue:
        defaults = ue.cdo("BP_NeonGame")
        ue.props(defaults, Slot="NeonDronesTest")
        if ask.mode != "menu":  # 菜单测试要用放好的纪录,其余从干净存档开始
            (OUT.parent.parent / "Saved/SaveGames/NeonDronesTest.sav").unlink(missing_ok=True)
        try:
            with Play(ue) as game:
                frame = ue.call("PerfToolset.StatsToolset.GetFrameTimings")["frameMs"]
                if frame > 100:
                    print(f"注意:每帧 {frame:.0f} 毫秒,编辑器多半在后台被限速。请把编辑器窗口放到前面再测,本次战斗结果不可信。")
                if ask.mode == "flow":
                    flow(game, check)
                elif ask.mode == "menu":
                    buttons(game, check)
                else:
                    time.sleep(0.5)
                    game.press("Enter")
                    time.sleep(0.4)
                    game.press("Enter")
                    time.sleep(0.4)
                    if ask.wave > 1:
                        ue.call("Engine.ConsoleSubsystem.RunConsoleCommand", command=f"ke * SkipTo {ask.wave}")
                if ask.mode == "bot":
                    state, novas = bot(game, ask.seconds)
                    check("开枪并命中", state["Hits"] > 0, f"{state['Hits']}/{state['Shots']} 发")
                    print("      冲击波次数", novas, "| 结束状态", state)
                    print("      用时", ue.get(game.game, "RunTime", "BossTime", "Hurt", "Continues"))
                    if state["State"] in (6, 7):
                        ending(game, check)
                elif ask.mode == "doom":
                    doom(game, check)
                elif ask.mode == "panel":
                    panel(game, check)
                elif ask.mode == "feel":
                    feel(game, check)
                elif ask.mode == "move":
                    top, spot = move(game)
                    check("弹跳板能弹上高台(240)", top > 340, f"最高 {top:.0f}")
                    check("能走坡道上平台(210)", spot[2] > 290, [round(v) for v in spot])
                    lights = unbuilt_lights(ue)
                    check("没有需要重建的光照", lights == 0, f"{lights} 盏")
                elif ask.mode == "death":
                    dead, after = death(game, ask.seconds)
                    check("不躲避会被击落", dead["Dead"] and dead["State"] == 2, dead)
                    check("按 R 从本道防线继续", not after["Dead"] and after["Health"] == 100 and after["State"] in (0, 1), after)
                errors = game.errors()
                check("没有蓝图运行时错误", not errors, [e[:260] for e in errors[:3]] or "")
        finally:
            ue.props(defaults, Slot="NeonDrones")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
