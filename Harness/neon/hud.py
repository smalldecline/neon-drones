"""战斗界面:生命、热量、冲击波、冲刺、计分、连击、准星和提示。"""
from kit import unique_casts, DSL, ROOT, UMG, asset, cls

HUD = asset("WBP_NeonHud")
CYAN, RED, PURPLE, GREEN, WHITE = (.1, .8, 1, 1), (1, .08, .12, 1), (.65, .2, 1, 1), (.15, 1, .35, 1), (1, 1, 1, 1)
P, G = f"{ROOT}/BP_NeonPlayer", f"{ROOT}/BP_NeonGame"


def rgba(c):
    return dict(zip("rgba", c))


def text(words, size, color=WHITE, justify="Left", **more):
    return "TextBlock", {
        "Text": words, "Justification": justify, "ColorAndOpacity": {"specifiedColor": rgba(color)},
        "Font.Size": size, "ShadowOffset": {"x": 2, "y": 2}, "ShadowColorAndOpacity": rgba((0, 0, 0, .8)), **more}


def bar(color):
    return "ProgressBar", {"Percent": 1.0, "FillColorAndOpacity": rgba(color)}


def box(color):
    return "Image", {"ColorAndOpacity": rgba(color)}


# 名字: (控件, 锚点, 位置, 大小, 对齐)
LAYOUT = {
    "Hurt": (box((1, 0, .03, 1)), None, (0, 0), (0, 0), (0, 0)),
    # 屏幕边缘辉光:颜色随状态变(警告红、大招紫、冲刺青、增益橙)
    "Edge": (("Image", {"ColorAndOpacity": rgba((1, 1, 1, 0)), "Brush": {"ResourceObject": asset("M_Edge")}}), None, (0, 0), (0, 0), (0, 0)),
    "FlashImg": (box((.92, .85, 1, 1)), None, (0, 0), (0, 0), (0, 0)),
    "CrossL": (box(WHITE), (.5, .5), (-9, 0), (9, 2), (1, .5)),
    "CrossR": (box(WHITE), (.5, .5), (9, 0), (9, 2), (0, .5)),
    "CrossU": (box(WHITE), (.5, .5), (0, -9), (2, 9), (.5, 1)),
    "CrossD": (box(WHITE), (.5, .5), (0, 9), (2, 9), (.5, 0)),
    "HitX": (text("×", 30, RED, "Center"), (.5, .5), (0, -1), (60, 50), (.5, .5)),
    "HeatBar": (bar(CYAN), (.5, .5), (0, 58), (150, 6), (.5, .5)),
    "HealthLabel": (text("生命", 13, GREEN), (0, 1), (40, -104), (90, 24), (0, 0)),
    "HealthText": (text("100", 34), (0, 1), (92, -124), (130, 50), (0, 0)),
    "HealthBar": (bar(GREEN), (0, 1), (40, -70), (300, 14), (0, 0)),
    "DashLabel": (text("Shift 冲刺", 12, CYAN), (0, 1), (40, -48), (120, 22), (0, 0)),
    "DashBar": (bar(CYAN), (0, 1), (140, -42), (96, 9), (0, 0)),
    "DashBar2": (bar(CYAN), (0, 1), (244, -42), (96, 9), (0, 0)),
    # 大招:屏幕底部正中,充满后整条发亮
    "NovaBack": (box((.02, .01, .05, .8)), (.5, 1), (0, -56), (572, 34), (.5, .5)),
    "NovaBar": (bar(PURPLE), (.5, 1), (0, -56), (560, 22), (.5, .5)),
    "NovaLabel": (text("右键 · 冲击波", 15, (.85, .7, 1, 1), "Center"), (.5, 1), (0, -88), (500, 28), (.5, .5)),
    "NovaReady": (text("▶▶  右 键  ·  冲 击 波 就 绪  ◀◀", 38, (1, .92, .6, 1), "Center"), (.5, 1), (0, -108), (1200, 64), (.5, .5)),
    # 增益倒计时
    "BuffA": (text("双倍伤害", 16, (1, .5, .1, 1)), (0, 1), (40, -160), (110, 26), (0, 0)),
    "BuffABar": (bar((1, .4, .05, 1)), (0, 1), (150, -152), (190, 10), (0, 0)),
    "BuffB": (text("急速射击", 16, CYAN), (0, 1), (40, -190), (110, 26), (0, 0)),
    "BuffBBar": (bar(CYAN), (0, 1), (150, -182), (190, 10), (0, 0)),
    "BuffC": (text("能量涌动", 16, (.75, .4, 1, 1)), (0, 1), (40, -220), (110, 26), (0, 0)),
    "BuffCBar": (bar(PURPLE), (0, 1), (150, -212), (190, 10), (0, 0)),
    "ToastText": (text("", 32, (1, .85, .35, 1), "Center"), (.5, .64), (0, 0), (900, 52), (.5, .5)),
    # 湮灭时指向安全区的箭头:绕着准星转
    "SafeArrow": (text("▲", 120, WHITE, "Center", RenderTransformPivot={"x": .5, "y": 2.0},
                       **{"Font.OutlineSettings": {"OutlineSize": 7, "OutlineColor": rgba((0, .05, .25, 1))}}), (.5, .5), (0, -255), (220, 170), (.5, .5)),
    "SafeText": (text("快进安全区!", 34, WHITE, "Center",
                      **{"Font.OutlineSettings": {"OutlineSize": 4, "OutlineColor": rgba((0, .05, .25, 1))}}), (.5, .5), (0, 0), (600, 60), (.5, .5)),
    # 首领大招警告
    "WarnBar": (box((.5, 0, .01, 1)), (.5, .36), (0, 0), (4000, 116), (.5, .5)),
    "WarnLineA": (box((1, .12, .05, 1)), (.5, .36), (0, -58), (4000, 5), (.5, .5)),
    "WarnLineB": (box((1, .12, .05, 1)), (.5, .36), (0, 58), (4000, 5), (.5, .5)),
    "WarnHead": (text("!!   W A R N I N G   !!", 22, (1, .75, .2, 1), "Center"), (.5, .36), (0, -34), (1200, 36), (.5, .5)),
    "WarnText": (text("", 46, WHITE, "Center"), (.5, .36), (0, 16), (1600, 70), (.5, .5)),
    "WaveText": (text("第 1 波", 20, CYAN), (0, 0), (40, 28), (300, 34), (0, 0)),
    "LeftText": (text("", 13), (0, 0), (40, 62), (300, 26), (0, 0)),
    "ScoreText": (text("0", 34, WHITE, "Right"), (1, 0), (-40, 22), (400, 50), (1, 0)),
    "BestText": (text("", 13, (.7, .7, .8, 1), "Right"), (1, 0), (-40, 72), (400, 26), (1, 0)),
    "ComboText": (text("", 36, (1, .55, .05, 1), "Right", RenderTransformPivot={"x": 1, "y": .5}), (1, 0), (-40, 100), (300, 54), (1, 0)),
    "ComboBar": (bar((1, .55, .05, 1)), (1, 0), (-40, 156), (120, 5), (1, 0)),
    "MsgText": (text("", 46, WHITE, "Center"), (.5, .3), (0, 0), (1400, 70), (.5, .5)),
    "SubText": (text("", 17, (.75, .85, 1, 1), "Center"), (.5, .3), (0, 86), (1000, 64), (.5, .5)),
    "TimeText": (text("", 13), (0, 0), (40, 86), (300, 26), (0, 0)),
    # 进度:六道防线加首领
    **{f"N{i}": (box((.2, .25, .4, 1)), (.5, 0), ((i - 4) * 74, 40), (62, 8) if i < 7 else (62, 14), (.5, .5)) for i in range(1, 8)},
    "GoalText": (text("", 14, (.75, .85, 1, 1), "Center"), (.5, 0), (0, 62), (600, 26), (.5, .5)),
    # 首领血条,两条刻度是形态分界
    "BossName": (text("日 蚀", 22, (1, .5, .2, 1), "Center"), (.5, 0), (0, 96), (600, 34), (.5, .5)),
    "BossBar": (bar((1, .16, .05, 1)), (.5, 0), (0, 124), (720, 16), (.5, .5)),
    "BossCutA": (box((0, 0, 0, 1)), (.5, 0), (144, 124), (3, 16), (.5, .5)),
    "BossCutB": (box((0, 0, 0, 1)), (.5, 0), (-86, 124), (3, 16), (.5, .5)),
}

GRAPH = """
(event `self.Tick` (params (MyGeometry) (InDeltaTime))
  (cast `$G` (`GameplayStatics.GetGameMode`)
    (:`then`
      (bind _g _asbp_neon_game)
      (cast `$P` (`GameplayStatics.GetPlayerPawn` 0)
        (:`then`
          (bind _p _asbp_neon_player)
          (`TextBlock.SetText` (`self.HealthText`) (`KismetTextLibrary.Conv_IntToText` (`KismetMathLibrary.FCeil` (`$P.Health` _p))))
          (`ProgressBar.SetPercent` (`self.HealthBar`) (/ (`$P.Health` _p) 100.0))
          (`ProgressBar.SetPercent` (`self.HeatBar`) (/ (`$P.Heat` _p) 100.0))
          (`ProgressBar.SetFillColorAndOpacity` (`self.HeatBar`) (`KismetMathLibrary.SelectColor` (struct :`R` 1.0 :`G` 0.05 :`B` 0.08 :`A` 1.0) (struct :`R` 0.1 :`G` 0.8 :`B` 1.0 :`A` 1.0) (or (`$P.Overheated` _p) (> (`$P.Heat` _p) 78.0))))
          (bind _tm (`GameplayStatics.GetTimeSeconds`))
          (bind _dn (`$P.DashN` _p))
          (`ProgressBar.SetPercent` (`self.DashBar`) (`KismetMathLibrary.FClamp` _dn 0.0 1.0))
          (`ProgressBar.SetPercent` (`self.DashBar2`) (`KismetMathLibrary.FClamp` (- _dn 1.0) 0.0 1.0))
          ; 还没解锁的能力不显示:界面跟着玩家一起长大
          (bind _lv (`$P.Tier` _p))
          (`Widget.SetRenderOpacity` (`self.DashBar2`) (select `bool` (>= _lv 4) :`true` 1.0 :`false` 0.0))
          (bind _has (select `bool` (>= _lv 1) :`true` 1.0 :`false` 0.0))
          (`Widget.SetRenderOpacity` (`self.NovaBack`) _has)
          (`Widget.SetRenderOpacity` (`self.NovaBar`) _has)
          (`ProgressBar.SetPercent` (`self.NovaBar`) (/ (`$P.Charge` _p) 100.0))
          ; 大招就绪:文字弹出再呼吸,能量条发白光
          (bind _ready (`$P.ReadyOn` _p))
          (bind _pop (`$P.ReadyT` _p))
          (bind _breath (+ 0.72 (* 0.28 (`KismetMathLibrary.Sin` (* 9.0 _tm)))))
          (`Widget.SetRenderOpacity` (`self.NovaLabel`) (* _has (select `bool` _ready :`false` 0.75 :`true` 0.0)))
          (`Widget.SetRenderOpacity` (`self.NovaReady`) (select `bool` _ready :`false` 0.0 :`true` _breath))
          (bind _big (+ 1.0 (* 1.1 (`KismetMathLibrary.FMax` 0.0 (- _pop 0.95)) 2.8)))
          (`Widget.SetRenderScale` (`self.NovaReady`) (`KismetMathLibrary.MakeVector2D` _big _big))
          (`ProgressBar.SetFillColorAndOpacity` (`self.NovaBar`) (`KismetMathLibrary.SelectColor` (`KismetMathLibrary.MakeColor` (+ 0.6 (* 1.4 _breath)) (* 0.9 _breath) 2.2 1.0) (struct :`R` 0.5 :`G` 0.12 :`B` 1.0 :`A` 1.0) _ready))
          (`Widget.SetRenderOpacity` (`self.FlashImg`) (`KismetMathLibrary.FClamp` (* 0.8 (`$P.FlashT` _p)) 0.0 0.72))
          ; 增益
BUFFS
          (`TextBlock.SetText` (`self.ToastText`) (`KismetTextLibrary.Conv_StringToText` (`$P.Toast` _p)))
          (`Widget.SetRenderOpacity` (`self.ToastText`) (`KismetMathLibrary.FClamp` (* (`$P.ToastT` _p) 2.5) 0.0 1.0))
          (bind _ts (+ 1.0 (* 2.0 (`KismetMathLibrary.FMax` 0.0 (- (`$P.ToastT` _p) 1.3)))))
          (`Widget.SetRenderScale` (`self.ToastText`) (`KismetMathLibrary.MakeVector2D` _ts _ts))
          ; 警告条:闪烁
          (bind _wt (`$G.WarnT` _g))
          (bind _won (select `bool` (> _wt 0.0) :`true` 1.0 :`false` 0.0))
          (bind _wf (* _won (+ 0.6 (* 0.4 (`KismetMathLibrary.Sin` (* 16.0 _tm))))))
          (`Widget.SetRenderOpacity` (`self.WarnBar`) (* _wf 0.5))
          (`Widget.SetRenderOpacity` (`self.WarnLineA`) _won)
          (`Widget.SetRenderOpacity` (`self.WarnLineB`) _won)
          (`Widget.SetRenderOpacity` (`self.WarnHead`) _wf)
          (`Widget.SetRenderOpacity` (`self.WarnText`) _won)
          (`TextBlock.SetText` (`self.WarnText`) (`KismetTextLibrary.Conv_StringToText` (`$G.WarnText` _g)))
          ; 湮灭:圈外箭头指路、边缘泛红;进圈后箭头消失,边缘变成平静的蓝
          (bind _calm (and (> (`$P.Calm` _p) 0.0) (not (`$P.Dead` _p))))
          (bind _to (- (`$P.SafeAt` _p) (`Actor.K2_GetActorLocation` _p)))
          (bind _in (< (`KismetMathLibrary.VSizeXY` _to) (`$P.SafeR` _p)))
          (`Widget.SetRenderOpacity` (`self.SafeArrow`) (select `bool` (and _calm (not _in)) :`true` (+ 0.75 (* 0.25 (`KismetMathLibrary.Sin` (* 12.0 _tm)))) :`false` 0.0))
          (bind _turn (`KismetMathLibrary.DegAtan2` (`KismetMathLibrary.Dot_VectorVector` _to (`Actor.GetActorRightVector` _p)) (`KismetMathLibrary.Dot_VectorVector` _to (`Actor.GetActorForwardVector` _p))))
          (`Widget.SetRenderTransformAngle` (`self.SafeArrow`) _turn)
          ; 文字始终端正,跟在箭头上方
          (`Widget.SetRenderOpacity` (`self.SafeText`) (select `bool` (and _calm (not _in)) :`true` 1.0 :`false` 0.0))
          (`Widget.SetRenderTranslation` (`self.SafeText`) (`KismetMathLibrary.MakeVector2D` (* 255.0 (`KismetMathLibrary.DegSin` _turn)) (- (* -255.0 (`KismetMathLibrary.DegCos` _turn)) 92.0)))
          (`TextBlock.SetText` (`self.SafeText`) (`|FormatText` "快进安全区!  {N} 米" :`N` (`KismetMathLibrary.FCeil` (/ (`KismetMathLibrary.FMax` 0.0 (- (`KismetMathLibrary.VSizeXY` _to) (`$P.SafeR` _p))) 100.0))))
          ; 边缘辉光,优先级:警告 > 受伤 > 冲刺 > 大招 > 增益
          (if _calm (`Image.SetColorAndOpacity` (`self.Edge`) (`KismetMathLibrary.SelectColor` (struct :`R` 0.05 :`G` 0.6 :`B` 1.0 :`A` 0.45) (`KismetMathLibrary.MakeColor` 1.0 0.03 0.02 (+ 0.6 (* 0.3 (`KismetMathLibrary.Sin` (* 12.0 _tm))))) _in))
           (elif (> _wt 0.0) (`Image.SetColorAndOpacity` (`self.Edge`) (`KismetMathLibrary.MakeColor` 1.0 0.03 0.02 (* 0.95 _wf)))
           (elif (> (`$P.HurtFlash` _p) 0.05) (`Image.SetColorAndOpacity` (`self.Edge`) (`KismetMathLibrary.MakeColor` 1.0 0.0 0.05 (`$P.HurtFlash` _p)))
           (elif (> (`$P.DashT` _p) -0.15) (`Image.SetColorAndOpacity` (`self.Edge`) (struct :`R` 0.1 :`G` 0.8 :`B` 1.0 :`A` 0.6))
           (elif _ready (`Image.SetColorAndOpacity` (`self.Edge`) (`KismetMathLibrary.MakeColor` 0.85 0.25 1.0 (+ (* 0.75 _breath) (* 0.5 _pop))))
           (elif (> (`$P.BuffDmg` _p) 0.0) (`Image.SetColorAndOpacity` (`self.Edge`) (struct :`R` 1.0 :`G` 0.35 :`B` 0.02 :`A` 0.32))
           (elif (> (`$P.BuffRate` _p) 0.0) (`Image.SetColorAndOpacity` (`self.Edge`) (struct :`R` 0.05 :`G` 0.7 :`B` 1.0 :`A` 0.28))
           (else (`Image.SetColorAndOpacity` (`self.Edge`) (struct :`R` 0.0 :`G` 0.0 :`B` 0.0 :`A` 0.0))))))))))
          (`Widget.SetRenderOpacity` (`self.Hurt`) (* (`$P.HurtFlash` _p) 0.14))
          ; 命中标记;击落时变大变金
          (bind _km (`$P.KillMark` _p))
          (`Widget.SetRenderOpacity` (`self.HitX`) (`KismetMathLibrary.FClamp` (+ (`$P.HitMark` _p) (* 1.5 _km)) 0.0 1.0))
          (bind _hs (+ 1.0 (* 1.6 _km)))
          (`Widget.SetRenderScale` (`self.HitX`) (`KismetMathLibrary.MakeVector2D` _hs _hs))
          (`TextBlock.SetText` (`self.ScoreText`) (`KismetTextLibrary.Conv_IntToText` (`$G.Score` _g)))
          (`TextBlock.SetText` (`self.BestText`) (`|FormatText` "最高 {N}" :`N` (`$G.Best` _g)))
          (if (>= (`$G.Wave` _g) 7) (`TextBlock.SetText` (`self.WaveText`) "首领战")
           (elif (== (`$G.Wave` _g) 0) (`TextBlock.SetText` (`self.WaveText`) "准备接战")
           (else (`TextBlock.SetText` (`self.WaveText`) (`|FormatText` "第 {N} 道防线" :`N` (`$G.Wave` _g))))))
          (`TextBlock.SetText` (`self.LeftText`) (`|FormatText` "剩余敌人 {N}" :`N` (+ (`$G.Alive` _g) (`$G.Foes` _g))))
          (`TextBlock.SetText` (`self.ComboText`) (`|FormatText` "×{N}" :`N` (`$G.Combo` _g)))
          (bind _show (select `bool` (> (`$G.Combo` _g) 1) :`false` 0.0 :`true` 1.0))
          (`Widget.SetRenderOpacity` (`self.ComboText`) _show)
          (bind _cs (+ 1.0 (* 0.5 _km)))
          (`Widget.SetRenderScale` (`self.ComboText`) (`KismetMathLibrary.MakeVector2D` _cs _cs))
          (`Widget.SetRenderOpacity` (`self.ComboBar`) _show)
          (`ProgressBar.SetPercent` (`self.ComboBar`) (/ (`$G.ComboT` _g) 3.0))
          (`TextBlock.SetText` (`self.MsgText`) (`KismetTextLibrary.Conv_StringToText` (`$G.Message` _g)))
          (`Widget.SetRenderOpacity` (`self.MsgText`) (`KismetMathLibrary.FClamp` (* (`$G.MsgT` _g) 2.0) 0.0 1.0))
          (bind _st (`$G.State` _g))
          (bind _w (`$G.Wave` _g))
          (`Widget.SetRenderOpacity` self (select `bool` (or (== _st 3) (== _st 4) (== _st 7) (== _st 8)) :`true` 0.0 :`false` 1.0))
          ; 战斗中不出现任何打法提示
          (`TextBlock.SetText` (`self.SubText`) "")
          (`TextBlock.SetText` (`self.TimeText`) (`|FormatText` "第 {L} 周目   {T}" :`L` (`$G.Loop` _g) :`T` (`KismetStringLibrary.TimeSecondsToString` (`$G.RunTime` _g))))
          (bind _beat (+ 0.75 (* 0.25 (`KismetMathLibrary.Sin` (* 6.0 (`GameplayStatics.GetTimeSeconds`))))))
NODES
          (`TextBlock.SetText` (`self.GoalText`) (`KismetTextLibrary.Conv_StringToText` (select `int` (`KismetMathLibrary.Min` _w 7) :`0` "目标:突破六道防线,击落日蚀" :`1` "防线 1 / 6" :`2` "防线 2 / 6" :`3` "防线 3 / 6" :`4` "防线 4 / 6" :`5` "防线 5 / 6" :`6` "防线 6 / 6 · 首领就在前方" :`7` "最终决战")))
          (bind _boss (`$G.Boss` _g))
          (bind _fight (and (== _st 5) (`KismetSystemLibrary.IsValid` _boss)))
          (bind _see (select `bool` _fight :`true` 1.0 :`false` 0.0))
          (`Widget.SetRenderOpacity` (`self.BossName`) _see)
          (`Widget.SetRenderOpacity` (`self.BossBar`) _see)
          (`Widget.SetRenderOpacity` (`self.BossCutA`) _see)
          (`Widget.SetRenderOpacity` (`self.BossCutB`) _see)
          (if _fight
            (`ProgressBar.SetPercent` (`self.BossBar`) (/ (`/Game/NeonDrones/BP_Boss.HP` _boss) (`/Game/NeonDrones/BP_Boss.MaxHP` _boss)))))))))
"""


# 每格:过了的亮青色,正在打的闪白光,没到的暗;首领格是红的
NODES = "\n".join(f"""          (`Image.SetColorAndOpacity` (`self.N{i}`) (`KismetMathLibrary.SelectColor`
            (`KismetMathLibrary.MakeColor` 1.0 {'0.2' if i == 7 else '1.0'} {'0.1' if i == 7 else '1.0'} _beat)
            (`KismetMathLibrary.SelectColor` (struct :`R` 0.1 :`G` 0.8 :`B` 1.0 :`A` 1.0) (struct :`R` {'0.5' if i == 7 else '0.2'} :`G` {'0.05' if i == 7 else '0.25'} :`B` {'0.05' if i == 7 else '0.4'} :`A` 0.55) (> _w {i}))
            (== _w {i})))""" for i in range(1, 8))


BUFFS = "\n".join(f"""          (bind _b{k} (`$P.{var}` _p))
          (bind _v{k} (select `bool` (> _b{k} 0.0) :`true` 1.0 :`false` 0.0))
          (`Widget.SetRenderOpacity` (`self.Buff{k}`) _v{k})
          (`Widget.SetRenderOpacity` (`self.Buff{k}Bar`) _v{k})
          (`ProgressBar.SetPercent` (`self.Buff{k}Bar`) (/ _b{k} {full}))""" for k, var, full in (("A", "BuffDmg", "(`/Game/NeonDrones/BP_NeonTune.BuffTime` (`$P.Tu` _p))"), ("B", "BuffRate", "(`/Game/NeonDrones/BP_NeonTune.BuffTime` (`$P.Tu` _p))"), ("C", "BuffEn", "8.0")))


def lay(ue, target, layout):
    """按表摆放控件。每行:(控件, 锚点, 位置, 大小, 对齐[, 父面板])。"""
    have = {x["widgetName"]: x for x in ue.call(UMG + "GetWidgets", widgetBlueprint=target)["widgets"]}

    def make(name, kind, parent):
        if name not in have:
            extra = {"parentWidget": have[parent]["widget"]} if parent else {}
            have[name] = ue.call(UMG + "CreateAndAddWidget", widgetBlueprint=target, widgetClass=cls(f"UMG.{kind}"),
                                 widgetDisplayName=name, **extra)
        return have[name]

    def expose(item):
        if not item["bIsVariable"]:
            ue.call(UMG + "ToggleWidgetAsVariable", widgetBlueprint=target, widget=item["widget"], bIsVariable=True)

    def place(item, order, anchor, pos, size, align):
        low, high = (anchor, anchor) if anchor else ((0, 0), (1, 1))
        ue.props(item["slot"], ZOrder=order, LayoutData={
            "offsets": {"left": pos[0], "top": pos[1], "right": size[0], "bottom": size[1]},
            "anchors": {"minimum": dict(zip("xy", low)), "maximum": dict(zip("xy", high))},
            "alignment": dict(zip("xy", align))})

    make("Root", "CanvasPanel", None)
    for order, (name, row) in enumerate(layout.items()):
        (kind, props, *more), anchor, pos, size, align = row[:5]
        item = make(name, kind, row[5] if len(row) > 5 else "Root")
        ue.props(item["widget"], **{"Visibility": "Visible" if kind == "Button" else "HitTestInvisible", **props})
        place(item, order, anchor, pos, size, align)
        expose(item)
        if kind == "Button":
            label = make(name + "T", "TextBlock", name)
            ue.props(label["widget"], Visibility="HitTestInvisible", **text(more[0][0], more[0][1], WHITE, "Center")[1])
            expose(label)
        elif kind == "CanvasPanel" and more:
            shade = make(name + "Dim", "Image", name)
            ue.props(shade["widget"], Visibility="HitTestInvisible", **box((0, 0, .02, more[0]))[1])
            place(shade, 0, None, (0, 0), (0, 0), (0, 0))
    ue.call(UMG + "CompileWidgetBlueprint", widgetBlueprint=target)


def build(ue):
    lay(ue, HUD, LAYOUT)
    ue.call(DSL + "Write", assetPath=HUD["refPath"], dsl=unique_casts(GRAPH.replace("NODES", NODES).replace("BUFFS", BUFFS).replace("$G", G).replace("$P", P)))
    ue.call(UMG + "CompileWidgetBlueprint", widgetBlueprint=HUD)
    ue.save("WBP_NeonHud")
    print("完成 hud", flush=True)
