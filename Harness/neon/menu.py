"""菜单:标题、开场故事、暂停、被击落、通关结算、本地纪录、音量和灵敏度。"""
import tuning
from hud import CYAN, RED, WHITE, lay, text
from kit import unique_casts, DSL, UMG, asset

MENU = asset("WBP_NeonMenu")
DIM, SOFT, GOLD, C, TOP = (.62, .68, .85, 1), (.85, .9, 1, 1), (1, .62, .15, 1), (.5, .5), (.5, 0)


def panel(shade):
    """整屏面板加一层压暗的底。"""
    return "CanvasPanel", {"Visibility": "Collapsed"}, shade


def button(words, size=20):
    return "Button", {"BackgroundColor": dict(zip("rgba", (.03, .22, .42, .92))), "IsFocusable": False}, (words, size)


STORY = ("2099 年,城市的每一盏灯都由一台 AI 掌管。", "它叫「日蚀」。昨夜,它吞掉了太阳。",
         "无人机封锁了所有街道,黎明再也没有来。", "你是最后一名点灯人。", "突破六道防线,击落日蚀 —— 把黎明带回来。")

LAYOUT = {
    # 标题
    "PTitle": (panel(.25), None, (0, 0), (0, 0), (0, 0)),
    "TName": (text("霓虹无人机", 76, WHITE, "Center"), (.5, .2), (0, 0), (1200, 110), C, "PTitle"),
    "TSub": (text("N E O N   D R O N E S   ·   把 黎 明 带 回 来", 18, CYAN, "Center"), (.5, .2), (0, 78), (1200, 34), C, "PTitle"),
    "BStart": (button("开始游戏", 24), (.5, .46), (0, 0), (340, 62), C, "PTitle"),
    "BLoop": (button("继续挑战 · 更高周目"), (.5, .46), (0, 72), (340, 52), C, "PTitle"),
    "BRec": (button("通关纪录"), (.5, .46), (0, 134), (340, 52), C, "PTitle"),
    "BQuit": (button("退出"), (.5, .46), (0, 196), (340, 52), C, "PTitle"),
    "TBest": (text("", 16, GOLD, "Center"), (.5, .46), (0, -64), (1000, 30), C, "PTitle"),
    "TKeys": (text("WASD 移动   空格 跳跃   鼠标 瞄准   左键 射击   右键 冲击波   Shift 冲刺   P / Esc 暂停", 15, DIM, "Center"),
              (.5, 1), (0, -34), (1300, 28), C, "PTitle"),
    # 开场
    "PIntro": (panel(.55), None, (0, 0), (0, 0), (0, 0)),
    # 铺满全屏的透明按钮:点任意处跳过
    "BSkipAll": (("Button", {"BackgroundColor": dict(zip("rgba", (0, 0, 0, 0))), "IsFocusable": False}, ("", 12)), None, (0, 0), (0, 0), (0, 0), "PIntro"),
    **{f"L{i}": (text(line, 27 if i < 4 else 32, SOFT if i < 4 else GOLD, "Center"), (.5, .3), (0, i * 62), (1300, 54), C, "PIntro")
       for i, line in enumerate(STORY)},
    "BSkip": (button("点击任意处跳过", 16), (1, 1), (-40, -36), (210, 44), (1, 1), "PIntro"),
    # 暂停
    "PPause": (panel(.62), None, (0, 0), (0, 0), (0, 0)),
    "PauseT": (text("已暂停", 50, WHITE, "Center"), (.5, .2), (0, 0), (800, 76), C, "PPause"),
    "BResume": (button("继续  [P]"), (.5, .38), (0, 0), (320, 54), C, "PPause"),
    "BRestart": (button("本周目重新开始"), (.5, .38), (0, 64), (320, 54), C, "PPause"),
    "BTitleA": (button("返回标题"), (.5, .38), (0, 128), (320, 54), C, "PPause"),
    # 设置(标题和暂停共用)
    "PSet": (("CanvasPanel", {"Visibility": "Collapsed"}), (.5, 1), (0, -78), (760, 50), (.5, 1)),
    "SetVol": (text("音量 80%", 16, SOFT, "Center"), (.25, .5), (0, 0), (160, 28), C, "PSet"),
    "BVolDown": (button("−", 16), (.25, .5), (-105, 0), (42, 38), C, "PSet"),
    "BVolUp": (button("+", 16), (.25, .5), (105, 0), (42, 38), C, "PSet"),
    "SetSen": (text("鼠标灵敏度 1.0", 16, SOFT, "Center"), (.75, .5), (0, 0), (180, 28), C, "PSet"),
    "BSenDown": (button("−", 16), (.75, .5), (-120, 0), (42, 38), C, "PSet"),
    "BSenUp": (button("+", 16), (.75, .5), (120, 0), (42, 38), C, "PSet"),
    # 被击落
    "PDead": (panel(.5), None, (0, 0), (0, 0), (0, 0)),
    "DeadT": (text("信号中断", 58, RED, "Center"), (.5, .24), (0, 0), (900, 86), C, "PDead"),
    "DeadS": (text("", 20, SOFT, "Center"), (.5, .24), (0, 86), (1100, 70), C, "PDead"),
    "BContinue": (button("从这道防线继续  [R]"), (.5, .5), (0, 0), (360, 58), C, "PDead"),
    "BTitleB": (button("返回标题"), (.5, .5), (0, 68), (360, 52), C, "PDead"),
    # 通关
    "PWin": (panel(.3), None, (0, 0), (0, 0), (0, 0)),
    "WinT1": (text("CONGRATULATIONS!", 60, GOLD, "Center"), (.5, .1), (0, 0), (1300, 88), C, "PWin"),
    "WinT2": (text("你击落了日蚀。灯一盏一盏亮起来,天亮了。", 22, WHITE, "Center"), (.5, .1), (0, 64), (1200, 36), C, "PWin"),
    "RankL": (text("评级", 18, SOFT, "Center"), (.5, .3), (-330, 0), (240, 30), C, "PWin"),
    "RankT": (text("S", 130, GOLD, "Center"), (.5, .3), (-330, 100), (260, 190), C, "PWin"),
    "WinScore": (text("", 42, WHITE), (.5, .3), (-150, 4), (700, 60), (0, .5), "PWin"),
    "WinStats": (text("", 19, SOFT), (.5, .3), (-150, 46), (760, 190), (0, 0), "PWin"),
    "WinTip": (text("冲击 S 级:用时 ≤ 8:30 · 命中率 ≥ 60% · 受伤 ≤ 100 · 不续关(允许差一档)", 15, DIM, "Center"), (.5, .66), (0, 14), (1200, 28), C, "PWin"),
    "BNext": (button("进入下一周目", 22), (.5, .78), (0, 0), (600, 60), C, "PWin"),
    "BTitleC": (button("返回标题"), (.5, .78), (0, 70), (380, 52), C, "PWin"),
    # 纪录
    "PRec": (panel(.72), None, (0, 0), (0, 0), (0, 0)),
    "RecT": (text("通关纪录", 44, WHITE, "Center"), (.5, .14), (0, 0), (900, 66), C, "PRec"),
    "RecBest": (text("", 22, GOLD, "Center"), (.5, .24), (0, 0), (1200, 140), TOP, "PRec"),
    "RecList": (text("", 19, SOFT, "Center"), (.5, .5), (0, 0), (1200, 210), TOP, "PRec"),
    "BBack": (button("返回"), (.5, .86), (0, 0), (260, 54), C, "PRec"),
    # 开发者面板:从暂停菜单进;正式版不显示按钮,连点五下“已暂停”打开
    "BDev": (button("开发者面板"), (.5, .38), (0, 192), (320, 54), C, "PPause"),
    "BSecret": (("Button", {"BackgroundColor": dict(zip("rgba", (0, 0, 0, 0))), "IsFocusable": False}, ("", 12)), (.5, .2), (0, 0), (300, 80), C, "PPause"),
    "PDev": (panel(.86), None, (0, 0), (0, 0), (0, 0)),
    "DevT": (text("开发者面板", 24, CYAN), (.5, 0), (-470, 24), (400, 38), (0, 0), "PDev"),
    "DevNote": (text("", 17, GOLD, "Right"), (.5, 0), (470, 30), (400, 30), (1, 0), "PDev"),
    **{f"DevR{i}": (button("", 15), (.5, 0), (-470 if i < 16 else 10, 72 + 43 * (i % 16)), (460, 38), (0, 0), "PDev") for i in range(len(tuning.TABLE))},
    **{name: (button(words, 17), (.5, 0), (x, 812), (wide, 50), C, "PDev") for name, words, x, wide in (
        ("DevDown5", "− 5 格", -415, 110), ("DevDown", "−", -300, 100), ("DevUp", "+", -190, 100), ("DevUp5", "+ 5 格", -75, 110),
        ("DevSave", "保存", 100, 120), ("DevReset", "恢复定稿", 240, 140), ("DevClose", "返回", 390, 140))},
    **{f"DevGo{i}": (button(f"跳到第 {i} 道" if i < 7 else "跳到首领", 14), (.5, 0), (-402 + 134 * (i - 1), 876), (126, 42), C, "PDev") for i in range(1, 8)},
    "DevHelp": (text("先点一行选中,再点 − / +      键盘:↑↓ 选择   ←→ 调整   Enter 保存", 14, DIM, "Center"), (.5, 0), (0, 922), (1100, 28), C, "PDev"),
}

HANDLERS = {
    "BStart": "(`$G.StartIntro` _asbp_neon_game)",
    "BLoop": "(`$G.StartRun` _asbp_neon_game (+ (`$S.TopLoop` (`$G.Save` _asbp_neon_game)) 1))",
    "BSkip": "(`$G.StartRun` _asbp_neon_game 1)",
    "BRestart": "(`$G.Restart` _asbp_neon_game)",
    "BTitleA": "(`$G.ToTitle` _asbp_neon_game)", "BTitleB": "(`$G.ToTitle` _asbp_neon_game)",
    "BTitleC": "(`$G.ToTitle` _asbp_neon_game)",
    "BContinue": "(`$G.Continue` _asbp_neon_game)",
    "BNext": "(`$G.StartRun` _asbp_neon_game (+ (`$G.Loop` _asbp_neon_game) 1))",
    "BVolDown": "(`self.Tune` -0.1 0.0)", "BVolUp": "(`self.Tune` 0.1 0.0)",
    "BSenDown": "(`self.Tune` 0.0 -0.1)", "BSenUp": "(`self.Tune` 0.0 0.1)",
    **{f"DevR{i}": f"(set `$G.DevSel` _asbp_neon_game {i})" for i in range(len(tuning.TABLE))},
    **{name: f"(`$G.Tweak` _asbp_neon_game {n})" for name, n in (("DevDown5", -5.0), ("DevDown", -1.0), ("DevUp", 1.0), ("DevUp5", 5.0))},
    "DevSave": "(`$G.KeepTune` _asbp_neon_game)", "DevReset": "(`$G.ResetTune` _asbp_neon_game)",
}
# 这些要交给控制器做
PLAYER = {
    "BDev": "(`$C.DevToggle` _asbp_neon_controller)", "DevClose": "(`$C.DevToggle` _asbp_neon_controller)",
    **{f"DevGo{i}": f"(`$C.DevJump` _asbp_neon_controller {i})" for i in range(1, 8)},
}

CLICK = '(`GameplayStatics.PlaySound2D` "/Game/NeonDrones/S_Click.S_Click" 0.6)'

GRAPH = """
(event `self.BQuit.OnClicked` (`KismetSystemLibrary.QuitGame` (`self.GetOwningPlayer`) "Quit" false))
(event `self.BRec.OnClicked` """ + CLICK + """ (set `self.ShowRec` true))
(event `self.BSecret.OnClicked`
  (set `self.Taps` (+ (`self.Taps`) 1))
  (if (>= (`self.Taps`) 5)
    (set `self.Taps` 0)
    (cast `$C` (`self.GetOwningPlayer`) (:`then` (`$C.DevToggle` _asbp_neon_controller)))))
; 开头半秒不响应,免得双击“开始游戏”把故事也跳了
(event `self.BSkipAll.OnClicked`
  (cast `$G` (`GameplayStatics.GetGameMode`)
    (:`then`
      (if (and (== (`$G.State` _asbp_neon_game) 4) (< (`$G.Timer` _asbp_neon_game) 13.0))
        (`$G.StartRun` _asbp_neon_game 1)))))
(event `self.BBack.OnClicked` """ + CLICK + """ (set `self.ShowRec` false))
(event `self.BResume.OnClicked` """ + CLICK + """
  (cast `/Game/NeonDrones/BP_NeonController` (`self.GetOwningPlayer`) (:`then` (`/Game/NeonDrones/BP_NeonController.TogglePause` _asbp_neon_controller))))

(fn `Tune` (params (Vol :type Float) (Sen :type Float))
  (cast `$G` (`GameplayStatics.GetGameMode`)
    (:`then`
      (bind _s (`$G.Save` _asbp_neon_game))
      (set `$S.Volume` _s (`KismetMathLibrary.FClamp` (+ (`$S.Volume` _s) Vol) 0.0 1.0))
      (set `$S.Sens` _s (`KismetMathLibrary.FClamp` (+ (`$S.Sens` _s) Sen) 0.2 3.0))
      (`$G.ApplyPrefs` _asbp_neon_game))))

(fn `Show` (params (W :type "Widget Object Reference") (On :type Boolean))
  (if On (`Widget.SetVisibility` W "SelfHitTestInvisible")
    (else (`Widget.SetVisibility` W "Collapsed"))))

(event `self.Tick` (params (MyGeometry) (InDeltaTime))
  (cast `$G` (`GameplayStatics.GetGameMode`)
    (:`then`
      (bind _g _asbp_neon_game)
      (bind _st (`$G.State` _g))
      (bind _s (`$G.Save` _g))
      (bind _pause (`GameplayStatics.IsGamePaused`))
      (if (`KismetSystemLibrary.IsValid` _s)
      (`self.Show` (`self.PTitle`) (and (== _st 3) (not (`self.ShowRec`))))
      (`self.Show` (`self.PRec`) (and (== _st 3) (`self.ShowRec`)))
      (`self.Show` (`self.PIntro`) (== _st 4))
      (`self.Show` (`self.PPause`) (and _pause (not (`$G.DevOn` _g))))
"""+ tuning.MENU + """      (`self.Show` (`self.PSet`) (or (and _pause (not (`$G.DevOn` _g))) (and (== _st 3) (not (`self.ShowRec`)))))
      (`self.Show` (`self.PDead`) (== _st 2))
      (`self.Show` (`self.PWin`) (== _st 7))
      (`TextBlock.SetText` (`self.SetVol`) (`|FormatText` "音量 {N}%" :`N` (`KismetMathLibrary.Round` (* 100.0 (`$S.Volume` _s)))))
      (`TextBlock.SetText` (`self.SetSen`) (`|FormatText` "鼠标灵敏度 {N}" :`N` (`$S.Sens` _s)))
      (switch `int` _st
        (:`3`
          (if (> (`$S.TopLoop` _s) 0)
            (`Widget.SetVisibility` (`self.BLoop`) "Visible")
            (`TextBlock.SetText` (`self.BLoopT`) (`|FormatText` "挑战第 {N} 周目" :`N` (+ (`$S.TopLoop` _s) 1)))
            (`TextBlock.SetText` (`self.TBest`) (`|FormatText` "已通关 {C} 次   ·   最快 {T}   ·   最高 {S} 分" :`C` (`$S.Clears` _s) :`T` (`KismetStringLibrary.TimeSecondsToString` (`$S.BestTime` _s)) :`S` (`$S.BestScore` _s)))
           (else
            (`Widget.SetVisibility` (`self.BLoop`) "Hidden")
            (`TextBlock.SetText` (`self.TBest`) "")))
          (if (`self.ShowRec`)
            (if (> (`$S.Clears` _s) 0)
              (`TextBlock.SetText` (`self.RecBest`) (`|FormatText` "最快通关 {T}      最快击落日蚀 {B}\n最高分 {S}      最高评级 {R}\n最高周目 {L}      通关 {C} 次"
                :`T` (`KismetStringLibrary.TimeSecondsToString` (`$S.BestTime` _s)) :`B` (`KismetStringLibrary.TimeSecondsToString` (`$S.BestBoss` _s)) :`S` (`$S.BestScore` _s)
                :`R` (select `int` (`KismetMathLibrary.Max` 0 (`$S.BestRank` _s)) :`0` "D" :`1` "C" :`2` "B" :`3` "A" :`4` "S") :`L` (`$S.TopLoop` _s) :`C` (`$S.Clears` _s)))
              (`TextBlock.SetText` (`self.RecList`) (`|FormatText` "— 最近五次 —\n{A}\n{B}\n{C}\n{D}\n{E}" :`A` (`$S.H1` _s) :`B` (`$S.H2` _s) :`C` (`$S.H3` _s) :`D` (`$S.H4` _s) :`E` (`$S.H5` _s)))
             (else
              (`TextBlock.SetText` (`self.RecBest`) "还没有通关纪录\n天还黑着,去把黎明带回来吧。")
              (`TextBlock.SetText` (`self.RecList`) "")))))
        (:`4`
          (bind _t (- 13.5 (`$G.Timer` _g)))
          (`Widget.SetRenderOpacity` (`self.L0`) (`KismetMathLibrary.FClamp` (* 1.3 (- _t 0.3)) 0.0 1.0))
          (`Widget.SetRenderOpacity` (`self.L1`) (`KismetMathLibrary.FClamp` (* 1.3 (- _t 2.6)) 0.0 1.0))
          (`Widget.SetRenderOpacity` (`self.L2`) (`KismetMathLibrary.FClamp` (* 1.3 (- _t 4.9)) 0.0 1.0))
          (`Widget.SetRenderOpacity` (`self.L3`) (`KismetMathLibrary.FClamp` (* 1.3 (- _t 7.2)) 0.0 1.0))
          (`Widget.SetRenderOpacity` (`self.L4`) (`KismetMathLibrary.FClamp` (* 1.3 (- _t 9.2)) 0.0 1.0)))
        (:`2`
          (`TextBlock.SetText` (`self.DeadS`) (`|FormatText` "倒在{W}   ·   得分 {S}   ·   击落 {K}\n续关会影响最终评级" :`W` (select `bool` (>= (`$G.Wave` _g) 7) :`true` "日蚀面前" :`false` "防线途中") :`S` (`$G.Score` _g) :`K` (`$G.Kills` _g))))
        (:`5`)
        (:`6`)
        (:`7`
          (bind _w (`$G.WinT` _g))
          (`Widget.SetRenderOpacity` (`self.WinT1`) (`KismetMathLibrary.FClamp` _w 0.0 1.0))
          (`Widget.SetRenderOpacity` (`self.WinT2`) (`KismetMathLibrary.FClamp` (- _w 0.6) 0.0 1.0))
          (`Widget.SetRenderOpacity` (`self.WinStats`) (`KismetMathLibrary.FClamp` (- _w 1.2) 0.0 1.0))
          ; 分数滚动上升,评级最后砸下来
          (bind _roll (`KismetMathLibrary.FClamp` (/ (- _w 0.8) 1.8) 0.0 1.0))
          (`TextBlock.SetText` (`self.WinScore`) (`|FormatText` "{N} 分{X}" :`N` (`KismetMathLibrary.FTrunc` (* _roll (`KismetMathLibrary.Conv_IntToDouble` (`$G.Score` _g)))) :`X` (select `bool` (and (`$G.NewScore` _g) (>= _roll 1.0)) :`true` "   新纪录!" :`false` "")))
          (bind _pop (`KismetMathLibrary.FClamp` (* 4.0 (- _w 2.8)) 0.0 1.0))
          (`Widget.SetRenderOpacity` (`self.RankT`) _pop)
          (`Widget.SetRenderScale` (`self.RankT`) (`KismetMathLibrary.MakeVector2D` (- 2.6 (* 1.6 _pop)) (- 2.6 (* 1.6 _pop))))
          (`TextBlock.SetText` (`self.RankT`) (`KismetTextLibrary.Conv_StringToText` (select `int` (`$G.Rank` _g) :`0` "D" :`1` "C" :`2` "B" :`3` "A" :`4` "S")))
          (cast `$P` (`GameplayStatics.GetPlayerPawn` 0)
            (:`then`
              (`TextBlock.SetText` (`self.WinStats`) (`|FormatText` "第 {L} 周目\n通关用时   {T}{X}\n击落日蚀   {B}{Y}\n命中率   {A}%      受伤   {H}\n击落   {K} 架      最高连击   ×{M}      续关   {C} 次"
                :`L` (`$G.Loop` _g) :`T` (`KismetStringLibrary.TimeSecondsToString` (`$G.RunTime` _g)) :`X` (select `bool` (`$G.NewTime` _g) :`true` "   新纪录!" :`false` "")
                :`B` (`KismetStringLibrary.TimeSecondsToString` (`$G.BossTime` _g)) :`Y` (select `bool` (`$G.NewBoss` _g) :`true` "   新纪录!" :`false` "")
                :`A` (`KismetMathLibrary.Round` (`$G.Accuracy` _g)) :`H` (`KismetMathLibrary.Round` (`$G.Hurt` _g)) :`K` (`$G.Kills` _g) :`M` (`$G.MaxCombo` _g) :`C` (`$G.Continues` _g)))))
          (`TextBlock.SetText` (`self.BNextT`) (`|FormatText` "进入第 {N} 周目 · 更强的敌人,更高的分数" :`N` (+ (`$G.Loop` _g) 1)))))))))
"""


def build(ue):
    lay(ue, MENU, LAYOUT)
    ue.variables("WBP_NeonMenu", ShowRec="Boolean", Taps="Integer")
    ue.functions("WBP_NeonMenu", Tune="(Vol :type Float) (Sen :type Float)",
                 Show="(W :type \"Widget Object Reference\") (On :type Boolean)")
    handlers = "".join(f"\n(event `self.{name}.OnClicked` {CLICK}\n  (cast `$G` (`GameplayStatics.GetGameMode`) (:`then` {body})))"
                       for name, body in HANDLERS.items())
    handlers += "".join(f"\n(event `self.{name}.OnClicked` {CLICK}\n  (cast `$C` (`self.GetOwningPlayer`) (:`then` {body})))" for name, body in PLAYER.items())
    dsl = (GRAPH + handlers).replace("$C", "/Game/NeonDrones/BP_NeonController").replace("$G", "/Game/NeonDrones/BP_NeonGame").replace("$S", "/Game/NeonDrones/BP_NeonSave").replace("$T.", "/Game/NeonDrones/BP_NeonTune.").replace(
        "$P", "/Game/NeonDrones/BP_NeonPlayer")
    ue.call(DSL + "Write", assetPath=MENU["refPath"], dsl=unique_casts(dsl))
    ue.call(UMG + "CompileWidgetBlueprint", widgetBlueprint=MENU)
    ue.save("WBP_NeonMenu")
    print("完成 menu", flush=True)
