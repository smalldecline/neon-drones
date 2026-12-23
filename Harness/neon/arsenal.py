"""v0.3 的武器库:爆闪、伤害数字、弹幕、激光、天降导弹、安全圈、道具,以及六种敌人。

敌人 Kind:0 冲撞机 1 炮手 2 重型机(震波、重弹)3 爆破机(连环爆)4 精英(蓄力激光)5 轰炸机(飞弹,二周目起)6 飞弹发射塔
<<类 | 位置 | 朝向 | 大小>> 是“生成一个物体”的简写,由 graphs.expand 展开。
"""


def pick(*values, on="(`self.Kind`)", kind=None):
    """按编号选值,编号从 0 开始。"""
    cases = " ".join(f":`{i}` {v}" for i, v in enumerate(values))
    return f"(select `int` {on} {cases}{f' :!type {chr(34)}{kind}{chr(34)}' if kind else ''})"


MATERIAL = "MaterialInterface Object Reference"

SHOCK = """
(event `self.ReceiveTick` (params (DeltaSeconds))
  (set `self.Age` (+ (`self.Age`) DeltaSeconds))
  (bind _k (* (`self.Max`) (`KismetMathLibrary.Sqrt` (/ (`self.Age`) (`self.Life`)))))
  (`self.SetActorScale3D` self (`KismetMathLibrary.MakeVector` _k _k _k))
  (if (> (`self.Age`) (`self.Life`)) (`self.K2_DestroyActor` self)))
"""

# 爆闪:亮球 + 扩散环 + 真实灯光,把周围场地照亮
BLAST = """
(event `self.ReceiveBeginPlay`
  (set `self.Mat` (`PrimitiveComponent.CreateDynamicMaterialInstance` :`self` (`self.Ball`) :`ElementIndex` 0))
  (set `self.Mat2` (`PrimitiveComponent.CreateDynamicMaterialInstance` :`self` (`self.Ring`) :`ElementIndex` 0)))
(fn `Setup` (params (NewSize :type Float) (Kind :type Integer))
  (set `self.Size` NewSize)
  (bind _c (`KismetMathLibrary.MakeColor` """ + pick(1.0, .55, 1.0, 1.0, 1.0, .05, .7, on="Kind") + " " + pick(.08, .08, .35, .05, .9, .7, .2, on="Kind") + " " + pick(.05, 1.0, .03, .5, .8, 1.0, 1.0, on="Kind") + """ 1.0))
  (`MaterialInstanceDynamic.SetVectorParameterValue` (`self.Mat`) "Color" _c)
  (`MaterialInstanceDynamic.SetVectorParameterValue` (`self.Mat2`) "Color" _c)
  (`LightComponent.SetLightColor` (`self.Lamp`) _c true)
  (`PointLightComponent.SetAttenuationRadius` (`self.Lamp`) (+ 700.0 (* NewSize 260.0))))
(event `self.ReceiveTick` (params (DeltaSeconds))
  (set `self.Age` (+ (`self.Age`) DeltaSeconds))
  (bind _k (/ (`self.Age`) (+ 0.28 (* (`self.Size`) 0.045))))
  (bind _left (`KismetMathLibrary.FMax` 0.0 (- 1.0 _k)))
  (bind _grow (* (`self.Size`) (+ 0.5 (`KismetMathLibrary.Sqrt` _k))))
  (`SceneComponent.SetRelativeScale3D` (`self.Ball`) (`KismetMathLibrary.MakeVector` _grow _grow _grow))
  (`SceneComponent.SetRelativeScale3D` (`self.Ring`) (`KismetMathLibrary.MakeVector` (* _grow 2.6) (* _grow 2.6) 0.05))
  (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Mat`) "Fade" (* 6.5 _left))
  (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Mat2`) "Fade" (* 7.0 _left))
  (`LightComponent.SetIntensity` (`self.Lamp`) (* 420.0 (`self.Size`) _left _left))
  (if (>= _k 1.0) (`self.K2_DestroyActor` self)))
"""

NUM = """
(fn `Setup` (params (Amount :type Integer) (Crit :type Boolean))
  (set `self.Side` (`KismetMathLibrary.RandomFloatInRange` -70.0 70.0))
  (`TextRenderComponent.K2_SetText` (`self.Label`) (`KismetTextLibrary.Conv_IntToText` Amount))
  (`TextRenderComponent.SetTextRenderColor` (`self.Label`) (`KismetMathLibrary.Conv_LinearColorToColor` (`KismetMathLibrary.SelectColor` (struct :`R` 1.0 :`G` 0.6 :`B` 0.05 :`A` 1.0) (struct :`R` 1.0 :`G` 1.0 :`B` 1.0 :`A` 1.0) Crit)))
  (`TextRenderComponent.SetWorldSize` (`self.Label`) (select `bool` Crit :`true` 64.0 :`false` 38.0)))
(event `self.ReceiveTick` (params (DeltaSeconds))
  (set `self.Age` (+ (`self.Age`) DeltaSeconds))
  (bind _eye (`PlayerCameraManager.GetCameraLocation` (`GameplayStatics.GetPlayerCameraManager` 0)))
  (bind _me (`self.K2_GetActorLocation`))
  (bind _turn (`KismetMathLibrary.FindLookAtRotation` _me _eye))
  (`self.K2_SetActorLocationAndRotation` self (+ _me (* (`KismetMathLibrary.GetRightVector` _turn) (* (`self.Side`) DeltaSeconds)) (`KismetMathLibrary.MakeVector` 0.0 0.0 (* DeltaSeconds (- 190.0 (* 260.0 (`self.Age`)))))) _turn false false)
  (bind _far (/ (`KismetMathLibrary.Vector_Distance` _me _eye) 900.0))
  (bind _k (* (`KismetMathLibrary.FClamp` _far 0.5 3.0) (`KismetMathLibrary.FMax` 0.02 (- 1.25 (* 2.0 (`self.Age`))))))
  (`self.SetActorScale3D` self (`KismetMathLibrary.MakeVector` _k _k _k))
  (if (> (`self.Age`) 0.6) (`self.K2_DestroyActor` self)))
"""


def bolt(blocks):
    return """
(event `self.ReceiveBeginPlay`""" + blocks + """
  (`self.SetLifeSpan` self 6.0))
; 大弹:更大、更慢、更疼,也能打掉
(fn `Launch` (params (Size :type Float) (Dmg :type Float) (Speed :type Float))
  (set `self.Damage` Dmg)
  (`self.SetActorScale3D` self (`KismetMathLibrary.MakeVector` Size Size Size))
  (if (> Size 2.0) (`PrimitiveComponent.SetMaterial` (`self.Orb`) 0 %Orange))
  (set `MovementComponent.Velocity` (`self.Move`) (* (`self.GetActorForwardVector`) Speed)))
(event `self.ReceiveActorBeginOverlap` (params (OtherActor))
  (cast `Character` OtherActor
    (:`then`
      (`GameplayStatics.ApplyDamage` OtherActor (`self.Damage`) null self null)
      (`self.K2_DestroyActor` self))))
(event `self.ReceiveHit`
  (`self.K2_DestroyActor` self))
(event `self.ReceiveAnyDamage`
  (cast `$Game` (`GameplayStatics.GetGameMode`)
    (:`then` (`$Game.Burst` _asbp_neon_game (`self.K2_GetActorLocation`) %Purple 4 350.0)))
  (`self.K2_DestroyActor` self))
"""


# 道具:0 补血 1 双倍伤害 2 急速射击(稀有,8 秒后消失)3 能量球 4 核心(永久升级)
PICKUP = """
(fn `Setup` (params (NewKind :type Integer))
  (set `self.Kind` NewKind)
  (`self.SetLifeSpan` self """ + pick(14.0, "&BuffLife", "&BuffLife", 12.0, 40.0, on="NewKind") + """)
  (bind _sz """ + pick(1.0, 1.5, 1.5, .8, 2.0, on="NewKind") + """)
  (`self.SetActorScale3D` self (`KismetMathLibrary.MakeVector` _sz _sz _sz))
  (`SceneComponent.SetVisibility` (`self.Beam`) (not (== NewKind 3)) false)
  (bind _heal (== NewKind 0))
  (`SceneComponent.SetVisibility` (`self.Cross1`) _heal false)
  (`SceneComponent.SetVisibility` (`self.Cross2`) _heal false)
  (`SceneComponent.SetVisibility` (`self.Gem`) (not _heal) false)
  (bind _m """ + pick("%Green", "%Orange", "%Cyan", "%Purple", "%White", on="NewKind", kind=MATERIAL) + """)
  (`PrimitiveComponent.SetMaterial` (`self.Gem`) 0 _m)
  (`PrimitiveComponent.SetMaterial` (`self.Halo`) 0 _m)
  (bind _glow (`PrimitiveComponent.CreateDynamicMaterialInstance` :`self` (`self.Beam`) :`ElementIndex` 0))
  (`MaterialInstanceDynamic.SetVectorParameterValue` _glow "Color" (`KismetMathLibrary.MakeColor` """ + pick(.05, 1.0, .02, .55, .8, on="NewKind") + " " + pick(1.0, .3, .75, .08, .9, on="NewKind") + " " + pick(.2, .01, 1.0, 1.0, 1.0, on="NewKind") + """ 1.0))
  (`MaterialInstanceDynamic.SetScalarParameterValue` _glow "Fade" (select `bool` _heal :`true` 1.2 :`false` 5.0)))
(event `self.ReceiveTick` (params (DeltaSeconds))
  (set `self.Age` (+ (`self.Age`) DeltaSeconds))
  (`SceneComponent.K2_AddLocalRotation` (`self.Halo`) (`KismetMathLibrary.MakeRotator` (* DeltaSeconds 170.0) (* DeltaSeconds 90.0) 0.0) false false)
  (`self.K2_AddActorLocalRotation` self (`KismetMathLibrary.MakeRotator` 0.0 0.0 (* DeltaSeconds 160.0)) false false)
  ; 稀有增益快消失时闪烁
  (bind _rare (or (== (`self.Kind`) 1) (== (`self.Kind`) 2)))
  (if (and _rare (> (`self.Age`) (- &BuffLife 3.0)))
    (`self.SetActorHiddenInGame` (> (`KismetMathLibrary.Sin` (* (`self.Age`) (`self.Age`) 2.2)) 0.35)))
  (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
    (:`then`
      (bind _me (`self.K2_GetActorLocation`))
      (bind (_mx _my _mz) (`KismetMathLibrary.BreakVector` _me))
      (bind _goal (`Actor.K2_GetActorLocation` _asbp_neon_player))
      (bind _dist (`KismetMathLibrary.Vector_Distance` _me _goal))
      (if (< _dist 140.0)
        (if (== (`self.Kind`) 0) (`$Player.Heal` _asbp_neon_player &HealUp)
         (elif (== (`self.Kind`) 4)
          (cast `$Game` (`GameplayStatics.GetGameMode`)
            (:`then` (`$Game.Upgrade` _asbp_neon_game)))
          (else (`$Player.Power` _asbp_neon_player (`self.Kind`)))))
        (`self.K2_DestroyActor` self)
       (elif (and (< _dist (select `bool` (and (== (`self.Kind`) 4) (> (`self.Age`) 5.0)) :`true` 99999.0 :`false` """ + pick(450.0, 260.0, 260.0, 600.0, 450.0) + """)) (> (`self.Age`) 0.5))
        (`self.K2_SetActorLocation` self (`KismetMathLibrary.VInterpTo_Constant` _me _goal DeltaSeconds 1300.0) false false)
        (else
        (`self.K2_SetActorLocation` self (`KismetMathLibrary.MakeVector` _mx _my (`KismetMathLibrary.FInterpTo` _mz 80.0 DeltaSeconds 2.0)) false false)))))))
"""

# 地面震荡波:先在原地亮起蓄力,再炸开。首领和重型机共用
PULSE = """
(event `self.ReceiveBeginPlay` (`self.SetLifeSpan` self 5.0))
(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (> (`self.Wait`) 0.0)
    (set `self.Wait` (- (`self.Wait`) DeltaSeconds))
    (bind _w (+ 3.0 (* 1.6 (`KismetMathLibrary.Abs` (`KismetMathLibrary.Sin` (* 22.0 (`self.Wait`)))))))
    (`self.SetActorScale3D` self (`KismetMathLibrary.MakeVector` _w _w 1.0))
   (else
    (cast `$Game` (`GameplayStatics.GetGameMode`)
      (:`then`
        (if (not (`self.Live`))
          (set `self.Live` true)
          (`GameplayStatics.PlaySound2D` ~Pulse (select `bool` (> (`self.Max`) 2000.0) :`true` 1.0 :`false` 0.6))
          (`$Game.Boom` _asbp_neon_game (+ (`self.K2_GetActorLocation`) (0 0 40)) (/ (`self.Max`) 500.0) 2))))
    (set `self.Radius` (+ (`self.Radius`) (* DeltaSeconds 950.0)))
    (bind _k (/ (`self.Radius`) 50.0))
    (`self.SetActorScale3D` self (`KismetMathLibrary.MakeVector` _k _k 1.0))
    (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
      (:`then`
        (bind _v (- (`Actor.K2_GetActorLocation` _asbp_neon_player) (`self.K2_GetActorLocation`)))
        (bind (_x _y _z) (`KismetMathLibrary.BreakVector` _v))
        (bind _gap (- (`self.Radius`) (`KismetMathLibrary.VSizeXY` _v)))
        ; 跳起来、站高处或冲刺都能躲开
        (if (and (not (`self.Done`)) (> _gap 0.0))
          (set `self.Done` true)
          (if (and (< _gap 260.0) (< _z 150.0))
            (`GameplayStatics.ApplyDamage` _asbp_neon_player (`self.Damage`) null self null)))))
    (if (> (`self.Radius`) (`self.Max`)) (`self.K2_DestroyActor` self)))))
"""

# 蓄力激光:细线跟踪 → 最后 0.4 秒锁死变亮 → 开火。看到变亮就横向冲刺;掩体能挡
LASER = """
(event `self.ReceiveBeginPlay`
  (set `self.Mat` (`PrimitiveComponent.CreateDynamicMaterialInstance` :`self` (`self.Beam`) :`ElementIndex` 0))
  (`GameplayStatics.PlaySound2D` ~Charge 0.55 (/ 1.35 (`self.Hold`)))
  (set `self.Dir` (`self.GetActorForwardVector`)))
(event `self.ReceiveTick` (params (DeltaSeconds))
  (set `self.Age` (+ (`self.Age`) DeltaSeconds))
  (bind _pawn (`GameplayStatics.GetPlayerPawn` 0))
  (bind _aim (`Actor.K2_GetActorLocation` _pawn))
  (bind _lock (- (`self.Hold`) 0.4))
  (if (and (not (`self.Fired`)) (not (`KismetSystemLibrary.IsValid` (`self.Host`))))
    (`self.K2_DestroyActor` self)
   (else
    (if (`KismetSystemLibrary.IsValid` (`self.Host`))
      (`self.K2_SetActorLocation` self (`Actor.K2_GetActorLocation` (`self.Host`)) false false))
    (bind _from (`self.K2_GetActorLocation`))
    (if (< (`self.Age`) _lock)
      (set `self.Dir` (`KismetMathLibrary.RotateAngleAxis` (`KismetMathLibrary.Normal` (- _aim _from)) (`self.Off`) (0 0 1)))
      (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Mat`) "Fade" (+ 2.0 (* 4.0 (/ (`self.Age`) _lock))))
     (elif (< (`self.Age`) (`self.Hold`))
      (`MaterialInstanceDynamic.SetVectorParameterValue` (`self.Mat`) "Color" (struct :`R` 1.0 :`G` 0.75 :`B` 0.6 :`A` 1.0))
      (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Mat`) "Fade" (+ 14.0 (* 12.0 (`KismetMathLibrary.Sin` (* 60.0 (`self.Age`))))))))
    (bind _tip (+ _from (* (`self.Dir`) 7000.0)))
    (bind (_hit _ok) (`KismetSystemLibrary.LineTraceSingle` (+ _from (* (`self.Dir`) 330.0)) _tip "TraceTypeQuery1" false :`DrawDebugType` "None" :`bIgnoreSelf` true))
    (bind (_b _i _tm _ds _loc _imp) (`GameplayStatics.BreakHitResult` _hit))
    (bind _end (`KismetMathLibrary.SelectVector` _imp _tip _ok))
    (bind _long (`KismetMathLibrary.Vector_Distance` _from _end))
    (if (and (>= (`self.Age`) (`self.Hold`)) (not (`self.Fired`)))
      (set `self.Fired` true)
      (`GameplayStatics.PlaySound2D` ~Laser 0.8)
      (`MaterialInstanceDynamic.SetVectorParameterValue` (`self.Mat`) "Color" (struct :`R` 1.0 :`G` 0.12 :`B` 0.1 :`A` 1.0))
      (cast `$Game` (`GameplayStatics.GetGameMode`)
        (:`then` (`$Game.Boom` _asbp_neon_game _end 4.0 0))))
    (bind _after (- (`self.Age`) (`self.Hold`)))
    (bind _left (`KismetMathLibrary.FClamp` (- 1.0 (/ _after 0.4)) 0.0 1.0))
    (bind _wide (select `bool` (`self.Fired`) :`true` (* 1.5 _left) :`false` (select `bool` (< (`self.Age`) _lock) :`true` 0.035 :`false` 0.09)))
    (if (`self.Fired`)
      (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Mat`) "Fade" (* 34.0 _left))
      (if (and (not (`self.Done`)) (< _after 0.16) (< (`KismetMathLibrary.GetPointDistanceToSegment` _aim _from _end) 105.0))
        (set `self.Done` true)
        (`GameplayStatics.ApplyDamage` _pawn (`self.Damage`) null self null)))
    (`self.K2_SetActorRotation` self (`KismetMathLibrary.MakeRotFromX` (`self.Dir`)) false)
    (`SceneComponent.K2_SetRelativeLocation` (`self.Beam`) (`KismetMathLibrary.MakeVector` (/ _long 2.0) 0.0 0.0) false false)
    (`SceneComponent.SetRelativeScale3D` (`self.Beam`) (`KismetMathLibrary.MakeVector` _wide _wide (/ _long 100.0)))
    (if (> _after 0.4) (`self.K2_DestroyActor` self)))))
"""

# 飞弹:从发射点划弧线飞向地面红圈。可以躲,可以打爆,也可以去拆发射塔
STRIKE = """
(event `self.ReceiveBeginPlay`
  (`PrimitiveComponent.SetCollisionEnabled` (`self.Hull`) "QueryOnly")
  (`PrimitiveComponent.SetCollisionResponseToAllChannels` (`self.Hull`) "ECR_Ignore")
  (`PrimitiveComponent.SetCollisionResponseToChannel` (`self.Hull`) "ECC_Visibility" "ECR_Block")
  (bind (_x _y _z) (`KismetMathLibrary.BreakVector` (`self.K2_GetActorLocation`)))
  (bind (_hit _ok) (`KismetSystemLibrary.LineTraceSingle` (`KismetMathLibrary.MakeVector` _x _y 330.0) (`KismetMathLibrary.MakeVector` _x _y -60.0) "TraceTypeQuery1" false :`DrawDebugType` "None" :`bIgnoreSelf` true))
  (bind (_b _i _tm _ds _loc _imp) (`GameplayStatics.BreakHitResult` _hit))
  (bind (_ix _iy _iz) (`KismetMathLibrary.BreakVector` _imp))
  (`self.K2_SetActorLocation` self (`KismetMathLibrary.MakeVector` _x _y (+ 6.0 (select `bool` _ok :`true` _iz :`false` 0.0))) false false)
  (set `self.Mat` (`PrimitiveComponent.CreateDynamicMaterialInstance` :`self` (`self.Mark`) :`ElementIndex` 0)))
(event `self.ReceiveTick` (params (DeltaSeconds))
  (set `self.Age` (+ (`self.Age`) DeltaSeconds))
  (bind _k (/ (`self.Age`) (`self.Delay`)))
  (bind _r (/ (`self.Radius`) 50.0))
  (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Mat`) "Fade" _k)
  (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Mat`) "Radius" (`self.Radius`))
  (`SceneComponent.SetRelativeScale3D` (`self.Mark`) (`KismetMathLibrary.MakeVector` _r _r 0.06))
  (bind _here (`self.K2_GetActorLocation`))
  (bind _flat (+ (`self.Origin`) (* (- _here (`self.Origin`)) _k)))
  (bind _pos (+ _flat (`KismetMathLibrary.MakeVector` 0.0 0.0 (* 6400.0 _k (- 1.0 _k)))))
  (bind _vel (+ (- _here (`self.Origin`)) (`KismetMathLibrary.MakeVector` 0.0 0.0 (* 6400.0 (- 1.0 (* 2.0 _k))))))
  (bind _nose (`KismetMathLibrary.MakeRotFromZ` _vel))
  (set `self.Spot` _pos)
  (`SceneComponent.K2_SetWorldLocationAndRotation` (`self.Rocket`) _pos _nose false false)
  (`SceneComponent.K2_SetWorldLocationAndRotation` (`self.Flame`) (- _pos (* (`KismetMathLibrary.Normal` _vel) 250.0)) _nose false false)
  (`SceneComponent.K2_SetWorldLocation` (`self.Hull`) _pos false false)
  (if (and (not (`self.Whistle`)) (> (`self.Age`) (- (`self.Delay`) 0.8)))
    (set `self.Whistle` true)
    (`GameplayStatics.PlaySoundAtLocation` ~Missile _here :`VolumeMultiplier` 0.6))
  (if (>= _k 1.0)
    (`GameplayStatics.PlaySoundAtLocation` ~Blast _here :`VolumeMultiplier` 0.9)
    (bind _pawn (`GameplayStatics.GetPlayerPawn` 0))
    (bind (_dx _dy _dz) (`KismetMathLibrary.BreakVector` (- (`Actor.K2_GetActorLocation` _pawn) _here)))
    (if (and (< (`KismetMathLibrary.VSizeXY` (`KismetMathLibrary.MakeVector` _dx _dy 0.0)) (`self.Radius`)) (< _dz 420.0))
      (`GameplayStatics.ApplyDamage` _pawn (`self.Damage`) null self null))
    (cast `$Game` (`GameplayStatics.GetGameMode`)
      (:`then`
        (`$Game.Boom` _asbp_neon_game (+ _here (0 0 90)) 6.0 2)
        (`$Game.Burst` _asbp_neon_game (+ _here (0 0 60)) %Orange 14 1000.0)))
    (`self.K2_DestroyActor` self)))
(event `self.ReceiveAnyDamage` (params (Damage))
  (set `self.HP` (- (`self.HP`) Damage))
  (if (<= (`self.HP`) 0.0)
    (cast `$Game` (`GameplayStatics.GetGameMode`)
      (:`then`
        (`$Game.Boom` _asbp_neon_game (`self.Spot`) 4.0 2)
        (`$Game.Burst` _asbp_neon_game (`self.Spot`) %Orange 10 800.0)
        (`$Game.AddScore` _asbp_neon_game 50)))
    (`GameplayStatics.PlaySoundAtLocation` ~Blast (`self.Spot`) :`VolumeMultiplier` 0.7 :`PitchMultiplier` 1.3)
    (`self.K2_DestroyActor` self)))
"""

# 首领的全场打击:只有青色光柱里安全(冲刺的无敌也能硬穿)
DOOM = """
(event `self.ReceiveBeginPlay`
  (set `self.Mat` (`PrimitiveComponent.CreateDynamicMaterialInstance` :`self` (`self.Mark`) :`ElementIndex` 0))
  (set `self.Mat2` (`PrimitiveComponent.CreateDynamicMaterialInstance` :`self` (`self.Column`) :`ElementIndex` 0))
  (`MaterialInstanceDynamic.SetVectorParameterValue` (`self.Mat`) "Color" (struct :`R` 0.1 :`G` 3.0 :`B` 5.0 :`A` 1.0))
  (`SceneComponent.K2_SetWorldLocation` (`self.Field`) (0 0 2) false false)
  ; 圈外的地面全黄,圈内保持原样;地面圆盘不再画东西
  (`SceneComponent.SetVisibility` (`self.Mark`) false false)
  (`PrimitiveComponent.SetMaterial` (`self.Field`) 0 "/Game/NeonDrones/M_Scorch.M_Scorch")
  (set `self.Mat3` (`PrimitiveComponent.CreateDynamicMaterialInstance` :`self` (`self.Field`) :`ElementIndex` 0))
  (`MaterialInstanceDynamic.SetVectorParameterValue` (`self.Mat3`) "Color" (struct :`R` 2.4 :`G` 1.7 :`B` 0.02 :`A` 1.0))
  (`MaterialInstanceDynamic.SetVectorParameterValue` (`self.Mat2`) "Color" (struct :`R` 0.05 :`G` 1.6 :`B` 3.2 :`A` 1.0)))
; 预警多久、安全区多大,由首领按数值表告诉它
(fn `Setup` (params (Time :type Float) (Reach :type Float))
  (set `self.Hold` Time)
  (set `self.Reach` Reach)
  (bind _wide (/ Reach 50.0))
  (`SceneComponent.SetRelativeScale3D` (`self.Mark`) (`KismetMathLibrary.MakeVector` _wide _wide 0.06))
  (`SceneComponent.SetRelativeScale3D` (`self.Column`) (`KismetMathLibrary.MakeVector` _wide _wide 30.0))
  (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Mat3`) "Radius" Reach)
  (`MaterialInstanceDynamic.SetVectorParameterValue` (`self.Mat3`) "Center" (`KismetMathLibrary.Conv_VectorToLinearColor` (`self.K2_GetActorLocation`))))
(event `self.ReceiveTick` (params (DeltaSeconds))
  (set `self.Age` (+ (`self.Age`) DeltaSeconds))
  (bind _k (/ (`self.Age`) (`self.Hold`)))
  (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Mat`) "Fade" _k)
  (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Mat3`) "Fade"
    (* (+ 0.45 (* 0.55 _k _k)) (+ 0.88 (* 0.12 (`KismetMathLibrary.Sin` (* (+ 6.0 (* 14.0 _k)) (`self.Age`)))))))
  ; 人在光柱里时光柱变淡,不挡视线
  (bind _far (`KismetMathLibrary.VSizeXY` (- (`Actor.K2_GetActorLocation` (`GameplayStatics.GetPlayerPawn` 0)) (`self.K2_GetActorLocation`))))
  (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Mat2`) "Fade"
    (* (`KismetMathLibrary.FClamp` (/ (- _far (- (`self.Reach`) 40.0)) 500.0) 0.02 1.0) (+ 0.7 (* 0.15 (`KismetMathLibrary.Sin` (* 5.0 (`self.Age`)))))))
  (if (>= _k 1.0)
    (bind _pawn (`GameplayStatics.GetPlayerPawn` 0))
    (if (> (`KismetMathLibrary.VSizeXY` (- (`Actor.K2_GetActorLocation` _pawn) (`self.K2_GetActorLocation`))) (+ (`self.Reach`) 30.0))
      (`GameplayStatics.ApplyDamage` _pawn 48.0 null self null))
    (`GameplayStatics.PlaySound2D` ~Final 0.8 1.3)
    (cast `$Player` _pawn
      (:`then`
        (`$Player.Shake` _asbp_neon_player 1.0)
        (set `$Player.FlashT` _asbp_neon_player 0.7)))
    (cast `$Game` (`GameplayStatics.GetGameMode`)
      (:`then`
        (for _i (range 8)
          (`$Game.Boom` _asbp_neon_game (`KismetMathLibrary.RotateAngleAxis` (1500 0 80) (* 45.0 (`KismetMathLibrary.Conv_IntToDouble` _i)) (0 0 1)) 8.0 0))))
    (`self.K2_DestroyActor` self)))
"""


def drone(blocks):
    return """
(event `self.ReceiveBeginPlay`""" + blocks + """
  (set `self.Seed` (`KismetMathLibrary.RandomFloatInRange` 0.0 6.28)))

(fn `Setup` (params (NewKind :type Integer) (Wave :type Integer))
  (set `self.Kind` NewKind)
  (set `self.Level` Wave)
  (set `self.Cool` (`KismetMathLibrary.RandomFloatInRange` 1.0 2.4))
  (bind _more (`KismetMathLibrary.Conv_IntToDouble` Wave))
  (set `self.HP` """ + "(* (+ 1.0 (* &HpLevel (- _more 1.0))) " + pick("&HpRam", "&HpGun", "&HpTank", "&HpBomb", "&HpElite", "300.0", "&HpTower", on="NewKind") + """))
  (set `self.Speed` (* &FoeSpeed """ + pick("(`KismetMathLibrary.FMin` 920.0 (+ 360.0 (* _more 55.0)))", "(`KismetMathLibrary.FMin` 620.0 (+ 300.0 (* _more 28.0)))", "300.0",
                            "(`KismetMathLibrary.FMin` 1050.0 (+ 520.0 (* _more 40.0)))", "430.0", "400.0", "0.0", on="NewKind") + """))
  (set `self.Points` """ + pick(100, 150, 500, 200, 600, 500, 600, on="NewKind") + """)
  (bind _m """ + pick("%Red", "%Purple", "%Orange", "%Pink", "%White", "%Cyan", "%Red", on="NewKind", kind=MATERIAL) + """)
  (`PrimitiveComponent.SetMaterial` (`self.Eye`) 0 """ + pick("%Red", "%Purple", "%Orange", "%Pink", "%Red", "%Cyan", "%White", on="NewKind", kind=MATERIAL) + """)
  (`PrimitiveComponent.SetMaterial` (`self.Ring`) 0 _m)
  (`SceneComponent.SetVisibility` (`self.Horn`) (== NewKind 4) false)
  (`SceneComponent.SetVisibility` (`self.RackL`) (== NewKind 5) false)
  (`SceneComponent.SetVisibility` (`self.RackR`) (== NewKind 5) false)
  (`SceneComponent.SetVisibility` (`self.SpikeU`) (== NewKind 3) false)
  (`SceneComponent.SetVisibility` (`self.SpikeD`) (== NewKind 3) false)
  (bind _tower (== NewKind 6))
  (if _tower
    (`PrimitiveComponent.SetCollisionEnabled` (`self.Pylon`) "QueryOnly")
    (`PrimitiveComponent.SetCollisionResponseToAllChannels` (`self.Pylon`) "ECR_Ignore")
    (`PrimitiveComponent.SetCollisionResponseToChannel` (`self.Pylon`) "ECC_Visibility" "ECR_Block")
    (set `self.Cool` 2.2))
  (`SceneComponent.SetVisibility` (`self.Pylon`) _tower false)
  (`SceneComponent.SetVisibility` (`self.TubeA`) _tower false)
  (`SceneComponent.SetVisibility` (`self.TubeB`) _tower false)
  (`SceneComponent.SetVisibility` (`self.TubeC`) _tower false)
  (bind _k """ + pick(1.0, .9, 2.2, .95, 1.5, 1.7, 1.6, on="NewKind") + """)
  (`self.SetActorScale3D` self (`KismetMathLibrary.MakeVector` _k _k _k)))

(event `self.ReceiveTick` (params (DeltaSeconds))
  (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
    (:`then`
      (bind _p _asbp_neon_player)
      (bind _me (`self.K2_GetActorLocation`))
      (bind (_mx _my _mz) (`KismetMathLibrary.BreakVector` _me))
      (bind _goal (+ (`Actor.K2_GetActorLocation` _p) (0 0 35)))
      (bind _dist (`KismetMathLibrary.Vector_Distance` _me _goal))
      (bind _dir (`KismetMathLibrary.Normal` (- _goal _me)))
      (set `self.Busy` (- (`self.Busy`) DeltaSeconds))
      ; 近战一路逼近,远程各自保持距离
      (bind _push """ + pick("1.0", "(`KismetMathLibrary.FClamp` (/ (- _dist 1200.0) 300.0) -1.0 1.0)", "(`KismetMathLibrary.FClamp` (/ (- _dist 420.0) 200.0) -0.3 1.0)",
                             "(select `bool` (> (`self.Fuse`) 0.0) :`true` 0.25 :`false` 1.0)", "(`KismetMathLibrary.FClamp` (/ (- _dist 1900.0) 300.0) -1.0 1.0)",
                             "(`KismetMathLibrary.FClamp` (/ (- _dist 1500.0) 300.0) -1.0 1.0)", "0.0") + """)
      (bind _sway (* (`KismetMathLibrary.Sin` (+ (* (`GameplayStatics.GetTimeSeconds`) 1.7) (`self.Seed`))) """ + pick(.55, .95, .2, .3, .9, .8, 0.0) + """ (select `bool` (> (`self.Busy`) 0.0) :`true` 0.15 :`false` 1.0)))
      (bind _side (* (`KismetMathLibrary.Cross_VectorVector` _dir (0 0 1)) _sway))
      (bind _lift (`KismetMathLibrary.MakeVector` 0.0 0.0 """ + pick("0.0", "(`KismetMathLibrary.FClamp` (/ (- 330.0 _mz) 200.0) -1.0 1.0)", "0.0", "0.0",
                                                                      "(`KismetMathLibrary.FClamp` (/ (- 480.0 _mz) 200.0) -1.0 1.0)", "(`KismetMathLibrary.FClamp` (/ (- 850.0 _mz) 200.0) -1.0 1.0)", "0.0") + """))
      ; 炮手和精英被掩体挡住超过一秒,就升高并绕过来找人:不让玩家满场找最后一架
      (bind (_wall _seen) (`KismetSystemLibrary.LineTraceSingle` (+ _me (* _dir 130.0)) (- _goal (* _dir 120.0)) "TraceTypeQuery1" false :`DrawDebugType` "None" :`bIgnoreSelf` true))
      (set `self.Hide` (select `bool` (and _seen (or (== (`self.Kind`) 1) (== (`self.Kind`) 4))) :`true` (`KismetMathLibrary.FMin` 1.6 (+ (`self.Hide`) DeltaSeconds)) :`false` (`KismetMathLibrary.FMax` 0.0 (- (`self.Hide`) DeltaSeconds))))
      (bind _hunt (+ (* _dir 0.8) (`KismetMathLibrary.MakeVector` 0.0 0.0 (`KismetMathLibrary.FClamp` (/ (- 900.0 _mz) 200.0) -1.0 1.0))))
      (set `self.Vel` (`KismetMathLibrary.VInterpTo` (`self.Vel`) (* (`KismetMathLibrary.SelectVector` (* _dir -0.8) (`KismetMathLibrary.SelectVector` _hunt (+ (* _dir _push) _side _lift) (> (`self.Hide`) 1.0)) (> (`$Player.Calm` _p) 0.0)) (`self.Speed`)) DeltaSeconds 2.8))
      (if (== (`self.Kind`) 6)
        ; 发射塔从天上砸下来,落地后不动
        (if (> _mz 260.0)
          (`self.K2_SetActorLocation` self (`KismetMathLibrary.MakeVector` _mx _my (`KismetMathLibrary.FMax` 260.0 (- _mz (* DeltaSeconds 2600.0)))) false false)
          (if (<= (- _mz (* DeltaSeconds 2600.0)) 260.0)
            (cast `$Game` (`GameplayStatics.GetGameMode`)
              (:`then`
                (`GameplayStatics.PlaySoundAtLocation` ~Blast _me :`VolumeMultiplier` 0.7)
                (`$Game.Burst` _asbp_neon_game (`KismetMathLibrary.MakeVector` _mx _my 40.0) %White 10 700.0)
                (`$Game.Boom` _asbp_neon_game (`KismetMathLibrary.MakeVector` _mx _my 40.0) 3.5 0)))))
       (else
      (bind _hit (`self.K2_AddActorWorldOffset` self (* (`self.Vel`) DeltaSeconds) true false))
      ; 撞到掩体就向上翻过去
      (bind (_blocked) (`GameplayStatics.BreakHitResult` _hit))
      (if _blocked
        (set `self.Vel` (+ (* (`self.Vel`) 0.5) (0 0 260)))
        (`self.K2_AddActorWorldOffset` self (`KismetMathLibrary.MakeVector` 0.0 0.0 (* DeltaSeconds 420.0)) true false))
      (`self.K2_SetActorRotation` self (`KismetMathLibrary.FindLookAtRotation` _me _goal) false)))
      (`SceneComponent.K2_AddLocalRotation` (`self.Ring`) (`KismetMathLibrary.MakeRotator` 0.0 0.0 (* DeltaSeconds 300.0)) false false)
      (if (> (`self.Flash`) 0.0)
        (set `self.Flash` (- (`self.Flash`) DeltaSeconds))
        (if (<= (`self.Flash`) 0.0)
          (`PrimitiveComponent.SetMaterial` (`self.Shell`) 0 "/Game/NeonDrones/M_Dark.M_Dark")))
      (set `self.Cool` (- (`self.Cool`) DeltaSeconds))
      ; 湮灭期间不攻击
      (if (and (not (`$Player.Dead` _p)) (<= (`$Player.Calm` _p) 0.0))
        (switch `int` (`self.Kind`)
          (:`0`
            (if (< _dist 135.0)
              (`GameplayStatics.ApplyDamage` _p 14.0 null self null)
              (`self.Die` 0)))
          (:`1`
            (if (and (< (`self.Cool`) 0.0) (< _dist 3600.0))
              (set `self.Cool` (* (`KismetMathLibrary.FMax` 0.75 (- 1.55 (* 0.1 (`KismetMathLibrary.Conv_IntToDouble` (`self.Level`))))) (`KismetMathLibrary.RandomFloatInRange` 1.8 2.9)))
              (`GameplayStatics.PlaySoundAtLocation` ~Bolt _me :`VolumeMultiplier` 0.5)
              ; 第 4 道防线起改成三连扇形,子弹也越来越快
              (bind _n (select `bool` (>= (`self.Level`) 4) :`true` 3 :`false` 1))
              (for _i (range _n)
                (bind _out (`KismetMathLibrary.RotateAngleAxis` _dir (* 7.0 (`KismetMathLibrary.Conv_IntToDouble` (- _i (`KismetMathLibrary.Divide_IntInt` _n 2)))) (0 0 1)))
                (bind _shot <<@Bolt | (+ _me (* _out 95.0)) | (`KismetMathLibrary.MakeRotFromX` _out)>>)
                (`$Bolt.Launch` _shot 1.0 10.0 (`KismetMathLibrary.FMin` 1400.0 (+ 720.0 (* 85.0 (`KismetMathLibrary.Conv_IntToDouble` (`self.Level`)))))))))
          (:`2`
            (set `self.Fuse` (- (`self.Fuse`) DeltaSeconds))
            (if (and (< (`self.Fuse`) 0.0) (< _dist 230.0))
              (set `self.Fuse` 1.3)
              (`GameplayStatics.ApplyDamage` _p 20.0 null self null)
              (`Character.LaunchCharacter` _p (+ (* _dir 900.0) (0 0 350)) true true))
            (if (< (`self.Cool`) 0.0)
              (if (< _dist 1000.0)
                (set `self.Cool` 3.4)
                (bind _ring <<@Pulse | (`KismetMathLibrary.MakeVector` _mx _my 0.0) | (struct) | (4 4 1)>>)
                (set `$Pulse.Max` _ring 1200.0)
                (set `$Pulse.Damage` _ring 14.0)
               (else
                (set `self.Cool` 2.6)
                (`GameplayStatics.PlaySoundAtLocation` ~Bolt _me :`VolumeMultiplier` 0.9 :`PitchMultiplier` 0.5)
                (bind _big <<@Bolt | (+ _me (* _dir 210.0)) | (`KismetMathLibrary.MakeRotFromX` _dir)>>)
                (`$Bolt.Launch` _big 2.7 20.0 900.0)))))
          (:`3`
            (if (> (`self.Fuse`) 0.0)
              (set `self.Fuse` (- (`self.Fuse`) DeltaSeconds))
              (`PrimitiveComponent.SetMaterial` (`self.Shell`) 0 (select `bool` (> (`KismetMathLibrary.Sin` (* 50.0 (`self.Fuse`))) 0.0) :`true` %White :`false` %Pink :!type "MaterialInterface Object Reference"))
              (if (<= (`self.Fuse`) 0.0)
                (if (< _dist 430.0) (`GameplayStatics.ApplyDamage` _p 30.0 null self null))
                (`self.Die` 0))
             (elif (< _dist 420.0)
              (set `self.Fuse` 0.7)
              (`GameplayStatics.PlaySoundAtLocation` ~Beep _me :`VolumeMultiplier` 0.9))))
          (:`4`
            (if (and (< (`self.Cool`) 0.0) (< _dist 4200.0))
              (set `self.Cool` 4.4)
              (set `self.Busy` 1.8)
              (bind _ray <<@Laser | _me | (`KismetMathLibrary.MakeRotFromX` _dir)>>)
              (set `$Laser.Host` _ray self)
              ; 第一次见到它的那道防线:蓄得更久、伤害更低,留出学的余地
              (bind _new (<= (`self.Level`) 5))
              (set `$Laser.Hold` _ray (select `bool` _new :`true` (+ &LaserT 0.5) :`false` &LaserT))
              (set `$Laser.Damage` _ray (select `bool` _new :`true` 20.0 :`false` 36.0))))
          (:`5`
            (if (< (`self.Cool`) 0.0)
              (set `self.Cool` 5.2)
              (cast `$Game` (`GameplayStatics.GetGameMode`)
                (:`then`
                  (set `$Game.From` _asbp_neon_game _me)
                  (`$Game.Strikes` _asbp_neon_game 2 520.0)))))
          ; 发射塔:发射管闪烁一秒,再齐射
          (:`6`
            (if (> (`self.Fuse`) 0.0)
              (set `self.Fuse` (- (`self.Fuse`) DeltaSeconds))
              (bind _lit (select `bool` (> (`KismetMathLibrary.Sin` (* 34.0 (`self.Fuse`))) 0.0) :`true` %White :`false` %Red :!type "MaterialInterface Object Reference"))
              (`PrimitiveComponent.SetMaterial` (`self.TubeA`) 0 _lit)
              (`PrimitiveComponent.SetMaterial` (`self.TubeB`) 0 _lit)
              (`PrimitiveComponent.SetMaterial` (`self.TubeC`) 0 _lit)
              (if (<= (`self.Fuse`) 0.0)
                (`GameplayStatics.PlaySoundAtLocation` ~Missile _me :`VolumeMultiplier` 0.7)
                (cast `$Game` (`GameplayStatics.GetGameMode`)
                  (:`then`
                    (set `$Game.From` _asbp_neon_game (+ _me (0 0 160)))
                    (`$Game.Burst` _asbp_neon_game (+ _me (0 0 160)) %Orange 6 600.0)
                    (`$Game.Strikes` _asbp_neon_game 2 480.0))))
             (elif (< (`self.Cool`) 0.0)
              (set `self.Cool` &TowerCD)
              (set `self.Fuse` 1.0)
              (`GameplayStatics.PlaySoundAtLocation` ~Beep _me :`VolumeMultiplier` 0.9 :`PitchMultiplier` 0.7)))))))))

; 爆破机死亡时炸伤附近敌人:引爆一架可以带走一群
(fn `Die` (params (Reward :type Integer))
  (if (not (`self.Gone`))
    (set `self.Gone` true)
    (bind _here (`self.K2_GetActorLocation`))
    (cast `$Game` (`GameplayStatics.GetGameMode`)
      (:`then` (`$Game.DroneKilled` _asbp_neon_game _here Reward (`self.Kind`))))
    (if (== (`self.Kind`) 3)
      (`GameplayStatics.PlaySoundAtLocation` ~Blast _here :`VolumeMultiplier` 0.8)
      (bind _all (`GameplayStatics.GetAllActorsOfClass` @Drone))
      (for _foe _all
        (if (and (not (== _foe self)) (< (`KismetMathLibrary.Vector_Distance` _here (`Actor.K2_GetActorLocation` _foe)) 560.0))
          (`GameplayStatics.ApplyDamage` _foe 180.0 null self null))))
    (`self.K2_DestroyActor` self)))

(event `self.ReceiveAnyDamage` (params (Damage))
  (set `self.HP` (- (`self.HP`) Damage))
  (set `self.Flash` 0.07)
  (`PrimitiveComponent.SetMaterial` (`self.Shell`) 0 %White)
  ; 中弹被推开,个头越大越推不动
  (set `self.Vel` (- (`self.Vel`) (* (`self.GetActorForwardVector`) """ + pick(130.0, 120.0, 14.0, 150.0, 34.0, 34.0, 0.0) + """)))
  (if (<= (`self.HP`) 0.0)
    (`self.Die` (`self.Points`))))
"""
