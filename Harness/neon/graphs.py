"""第二步:全部玩法逻辑,用蓝图的文本语法(Graph DSL)写入。数值都集中在这里,方便调手感。"""
import re

from kit import ROOT, bp_class
from arsenal import BLAST, DOOM, LASER, NUM, PICKUP, PULSE, SHOCK, STRIKE, bolt, drone
from story import BOSS, CONTROLLER, GAME
import tuning

SOUND = f"{ROOT}/S_"


def expand(text):
    """$Name -> 蓝图路径;~Shoot -> 声音资产;%Red -> 霓虹材质。"""
    def spawn(m):
        kind, where, *rest = [x.strip() for x in m[1].split(" | ")]
        turn, size = (rest + ["(struct)", "(1 1 1)"][len(rest):])[:2]
        return (f"(`|SpawnActorFromClass` :`Class` {kind} :`SpawnTransform` (`KismetMathLibrary.MakeTransform` {where} {turn} {size})"
                " :`CollisionHandlingOverride` \"AlwaysSpawn\")")
    text = tuning.expand(text)
    text = re.sub(r"<<(.*?)>>", spawn, text, flags=re.S)
    for name in ("Game", "Player", "Controller", "Save", "Tune"):
        text = text.replace(f"${name}", f"{ROOT}/BP_Neon{name}")
    for name in ("Shard", "Tracer", "Shock", "Bolt", "Pickup", "Drone", "Boss", "Pulse", "Blast", "Num", "Laser", "Strike", "Doom"):
        text = text.replace(f"@{name}", f'"{ROOT}/BP_{name}.BP_{name}_C"').replace(f"${name}", f"{ROOT}/BP_{name}")
    for name in ("Shoot", "Hit", "Boom", "Hurt", "Heal", "Dash", "Nova", "Overheat", "Wave", "GameOver", "Bolt", "Music",
                 "Title", "High", "Boss", "Rage", "Dawn", "Warn", "Pulse", "Roar", "Final", "Win", "Click", "Ready", "Ultra", "Charge", "Laser", "Missile", "Blast", "Beep", "Power", "Dodge", "Alarm", "Kill"):
        text = re.sub(rf"~{name}\b", f'"{SOUND}{name}.S_{name}"', text)
    for name in ("Cyan", "Red", "Purple", "Orange", "Green", "White", "Pink"):
        text = text.replace(f"%{name}", f'"{ROOT}/MI_{name}.MI_{name}"')
    return text


SHARD = """
(fn `Launch` (params (Mat :type "MaterialInterface Object Reference") (Speed :type Float))
  (`PrimitiveComponent.SetMaterial` (`self.Cube`) 0 Mat)
  (set `self.Vel` (+ (* (`KismetMathLibrary.RandomUnitVector`) (`KismetMathLibrary.RandomFloatInRange` (* Speed 0.4) Speed)) (0 0 180)))
  (set `self.Size` (select `bool` (>= Speed 900.0) :`true` 2.3 :`false` 1.0)) ; 首领爆炸和烟花用大碎片
  (`self.SetLifeSpan` self 0.9))

(event `self.ReceiveTick` (params (DeltaSeconds))
  (set `self.Age` (+ (`self.Age`) DeltaSeconds))
  (set `self.Vel` (- (`self.Vel`) (`KismetMathLibrary.MakeVector` 0.0 0.0 (* DeltaSeconds 900.0))))
  (`self.K2_AddActorWorldOffset` self (* (`self.Vel`) DeltaSeconds) false false)
  (`self.K2_AddActorLocalRotation` self (`KismetMathLibrary.MakeRotator` 0.0 (* DeltaSeconds 500.0) (* DeltaSeconds 700.0)) false false)
  (bind _k (* (`self.Size`) (`KismetMathLibrary.FMax` 0.02 (- 1.0 (/ (`self.Age`) 0.9)))))
  (`self.SetActorScale3D` self (`KismetMathLibrary.MakeVector` _k _k _k)))
"""

TRACER = """
(event `self.ReceiveBeginPlay` (`self.SetLifeSpan` self 0.05))
"""

BLOCKS = """
  (`PrimitiveComponent.SetCollisionResponseToChannel` (`self.Body`) "ECC_Visibility" "ECR_Block")
  (`PrimitiveComponent.SetCollisionResponseToChannel` (`self.Body`) "ECC_WorldStatic" "ECR_Block")
"""

BOLT, DRONE = bolt(BLOCKS), drone(BLOCKS)

PLAYER = """
(event `self.ReceiveBeginPlay`
  (`parent.ReceiveBeginPlay`)
  (set `self.Cam` (`self.GetComponentByClass` self "/Script/Engine.CameraComponent"))
  (`SceneComponent.K2_AttachToComponent` (`self.Gun`) (`self.Cam`) "None" "KeepRelative" "KeepRelative" "KeepRelative" false)
  (`SceneComponent.SetRelativeScale3D` (`self.Gun`) (0.62 0.62 0.62))
  (`SceneComponent.SetHiddenInGame` (`self.FirstPersonMesh`) true false)
  (`SceneComponent.SetHiddenInGame` (`self.Mesh`) true false)
  ; 起步快、停得住、空中也听话;二段跳
  (set `CharacterMovementComponent.MaxWalkSpeed` (`self.CharacterMovement`) 840.0)
  (set `CharacterMovementComponent.MaxAcceleration` (`self.CharacterMovement`) 9000.0)
  (set `CharacterMovementComponent.BrakingDecelerationWalking` (`self.CharacterMovement`) 5000.0)
  (set `CharacterMovementComponent.GroundFriction` (`self.CharacterMovement`) 10.0)
  (set `CharacterMovementComponent.AirControl` (`self.CharacterMovement`) 0.9)
  (set `CharacterMovementComponent.JumpZVelocity` (`self.CharacterMovement`) 640.0)
  (set `CharacterMovementComponent.GravityScale` (`self.CharacterMovement`) 1.7)
  (set `self.CamHome` (`SceneComponent.RelativeLocation` (`self.Cam`))))

(event `self.ReceiveTick` (params (DeltaSeconds))
  (set `self.FireCD` (- (`self.FireCD`) DeltaSeconds))
  (set `self.DashN` (`KismetMathLibrary.FMin` (`self.DashMax`) (+ (`self.DashN`) (* DeltaSeconds &DashCD))))
  (set `self.BuffDmg` (`KismetMathLibrary.FMax` 0.0 (- (`self.BuffDmg`) DeltaSeconds)))
  (set `self.Calm` (`KismetMathLibrary.FMax` 0.0 (- (`self.Calm`) DeltaSeconds)))
  (set `self.BuffRate` (`KismetMathLibrary.FMax` 0.0 (- (`self.BuffRate`) DeltaSeconds)))
  (set `self.BuffEn` (`KismetMathLibrary.FMax` 0.0 (- (`self.BuffEn`) DeltaSeconds)))
  (set `self.ReadyT` (`KismetMathLibrary.FMax` 0.0 (- (`self.ReadyT`) DeltaSeconds)))
  (set `self.FlashT` (`KismetMathLibrary.FMax` 0.0 (- (`self.FlashT`) (* DeltaSeconds 2.0))))
  ; 测试时抓拍大招
  (if (and (> (`self.Bot`) 0.0) (> (`self.FlashT`) 0.25) (< (`self.FlashT`) 0.5)) (`KismetSystemLibrary.ExecuteConsoleCommand` "Shot showui"))
  (set `self.ToastT` (- (`self.ToastT`) DeltaSeconds))
  (set `self.KillMark` (`KismetMathLibrary.FMax` 0.0 (- (`self.KillMark`) (* DeltaSeconds 4.0))))
  (set `self.Trauma` (`KismetMathLibrary.FMax` 0.0 (- (`self.Trauma`) (* DeltaSeconds 1.7))))
  (set `self.Punch` (`KismetMathLibrary.FInterpTo` (`self.Punch`) 0.0 DeltaSeconds 7.0))
  ; 冲刺:固定速度、固定距离,方向在起步时就定死;收尾保留一点惯性
  (if (> (`self.DashT`) 0.0)
    (set `MovementComponent.Velocity` (`self.CharacterMovement`) (* (`self.DashDir`) (* 3400.0 (`KismetMathLibrary.FMin` 1.0 (/ (`self.DashT`) DeltaSeconds)))))
    (set `self.DashEnd` true)
    (set `self.DashT` (- (`self.DashT`) DeltaSeconds))
   (else
    (if (`self.DashEnd`)
      (set `self.DashEnd` false)
      (set `self.DashLen` (`KismetMathLibrary.VSizeXY` (- (`self.K2_GetActorLocation`) (`self.DashFrom`)))) ; 测试用
      (set `CharacterMovementComponent.MaxWalkSpeed` (`self.CharacterMovement`) 840.0)
      (set `CharacterMovementComponent.GroundFriction` (`self.CharacterMovement`) 10.0)
      (set `CharacterMovementComponent.BrakingDecelerationWalking` (`self.CharacterMovement`) 5000.0)
      (set `MovementComponent.Velocity` (`self.CharacterMovement`) (* (`self.DashDir`) 950.0)))
    (set `self.DashT` (`KismetMathLibrary.FMax` -1.0 (- (`self.DashT`) DeltaSeconds)))))
  ; 大招充满的瞬间:一声提示、枪身变紫、界面亮起
  (if (and (>= (`self.Charge`) 100.0) (not (`self.ReadyOn`)))
    (set `self.ReadyOn` true)
    (set `self.ReadyT` 1.3)
    (`self.Shake` 0.35)
    (`GameplayStatics.PlaySound2D` ~Ready 0.9)
    (`PrimitiveComponent.SetMaterial` (`self.GunMuzzle`) 0 %Purple)
    (`PrimitiveComponent.SetMaterial` (`self.GunBarrel`) 0 %Purple)
   (elif (and (< (`self.Charge`) 100.0) (`self.ReadyOn`))
    (set `self.ReadyOn` false)
    (`PrimitiveComponent.SetMaterial` (`self.GunMuzzle`) 0 %Cyan)
    (`PrimitiveComponent.SetMaterial` (`self.GunBarrel`) 0 "/Game/NeonDrones/M_Dark.M_Dark")))
  (set `self.Invuln` (- (`self.Invuln`) DeltaSeconds))
  (set `self.HurtFlash` (`KismetMathLibrary.FMax` 0.0 (- (`self.HurtFlash`) (* DeltaSeconds 2.2))))
  (set `self.HitMark` (`KismetMathLibrary.FMax` 0.0 (- (`self.HitMark`) (* DeltaSeconds 7.0))))
  (set `self.Recoil` (`KismetMathLibrary.FInterpTo` (`self.Recoil`) 0.0 DeltaSeconds 13.0))
  (if (or (`self.Overheated`) (not (`self.Firing`)))
    (set `self.Heat` (`KismetMathLibrary.FMax` 0.0 (- (`self.Heat`) (* DeltaSeconds 55.0)))))
  (if (and (`self.Overheated`) (<= (`self.Heat`) 0.0))
    (set `self.Overheated` false)
    (`PrimitiveComponent.SetMaterial` (`self.GunGlow`) 0 %Cyan))
  (if (and (`self.Firing`) (not (`self.Dead`)) (not (`self.Overheated`)) (<= (`self.FireCD`) 0.0))
    (`self.Fire`))
  (if (and (> (`self.Bot`) 0.0) (not (`self.Dead`))) (`self.Autopilot` DeltaSeconds))
  (bind _sp (/ (`KismetMathLibrary.VSize` (`self.GetVelocity`)) 780.0))
  (bind _t (`GameplayStatics.GetTimeSeconds`))
  (`SceneComponent.K2_SetRelativeLocation` (`self.Gun`)
    (`KismetMathLibrary.MakeVector`
      (- 50.0 (* (`self.Recoil`) 8.0))
      (+ 20.0 (* (`KismetMathLibrary.Sin` (* _t 9.0)) _sp 0.8))
      (+ -17.0 (* (`KismetMathLibrary.Sin` (* _t 18.0)) _sp 0.6))) false false)
  (`SceneComponent.K2_SetRelativeRotation` (`self.Gun`) (`KismetMathLibrary.MakeRotator` 0.0 (* (`self.Recoil`) 5.0) 0.0) false false)
  (`CameraComponent.SetFieldOfView` (`self.Cam`) (+ 100.0 (`self.Punch`)))
  ; 镜头:横移和冲刺时侧倾,爆炸时抖动
  (bind _lean (`KismetMathLibrary.Dot_VectorVector` (`self.GetVelocity`) (`self.GetActorRightVector`)))
  (set `self.Roll` (`KismetMathLibrary.FInterpTo` (`self.Roll`) (`KismetMathLibrary.FClamp` (/ _lean 500.0) -4.5 4.5) DeltaSeconds 11.0))
  (bind _shk (* (`self.Trauma`) (`self.Trauma`)))
  (bind (_cr _cp _cy) (`KismetMathLibrary.BreakRotator` (`self.GetControlRotation`)))
  (`Controller.SetControlRotation` (`self.GetController`) (`KismetMathLibrary.MakeRotator` (+ (`self.Roll`) (* _shk 3.0 (`KismetMathLibrary.Sin` (* _t 47.0)))) _cp _cy))
  (`SceneComponent.K2_SetRelativeLocation` (`self.Cam`) (+ (`self.CamHome`) (`KismetMathLibrary.MakeVector` 0.0 (* _shk 9.0 (`KismetMathLibrary.Sin` (* _t 61.0))) (* _shk 9.0 (`KismetMathLibrary.Sin` (* _t 53.0))))) false false)
  (bind _here (`self.K2_GetActorLocation`))
  (bind (_hx _hy _hz) (`KismetMathLibrary.BreakVector` _here))
  (if (< _hz -600.0)
    (`self.K2_SetActorLocation` self (0 -900 200) false true)))

(fn `Fire`
  (bind _quick (> (`self.BuffRate`) 0.0))
  (bind _strong (> (`self.BuffDmg`) 0.0))
  (set `self.FireCD` (select `bool` _quick :`true` 0.055 :`false` 0.105))
  (set `self.Shots` (+ (`self.Shots`) 1))
  (set `self.Heat` (+ (`self.Heat`) (select `bool` _quick :`true` (* 0.35 &Heat) :`false` &Heat)))
  (set `self.Recoil` 1.0)
  (`GameplayStatics.PlaySound2D` ~Shoot 0.42 (* (- 1.12 (* 0.03 (`KismetMathLibrary.Conv_IntToDouble` (`self.Tier`)))) (select `bool` _strong :`true` 0.72 :`false` 1.0) (`KismetMathLibrary.RandomFloatInRange` 0.94 1.06)))
  (bind _eye (`SceneComponent.K2_GetComponentLocation` (`self.Cam`)))
  (bind _fwd (`SceneComponent.GetForwardVector` (`self.Cam`)))
  (bind _far (+ _eye (* _fwd 12000.0)))
  (bind (_hit _ok) (`KismetSystemLibrary.SphereTraceSingle` _eye _far 26.0 "TraceTypeQuery1" false :`DrawDebugType` "None" :`bIgnoreSelf` true))
  (bind (_b _i _tm _ds _loc _imp _n _in _pm _actor _part) (`GameplayStatics.BreakHitResult` _hit))
  (bind _end (`KismetMathLibrary.SelectVector` _imp _far _ok))
  (bind _muzzle (`SceneComponent.K2_GetComponentLocation` (`self.GunMuzzle`)))
  ; 弹道随火力变粗,成长看得见
  (bind _thin (* (/ (`self.GunDmg`) 10.0) (select `bool` _strong :`true` 0.034 :`false` 0.016)))
  (bind _line <<@Tracer | (* (+ _muzzle _end) 0.5) | (`KismetMathLibrary.MakeRotFromX` (- _end _muzzle)) | (`KismetMathLibrary.MakeVector` (/ (`KismetMathLibrary.Vector_Distance` _muzzle _end) 100.0) _thin _thin)>>)
  (if _strong (`PrimitiveComponent.SetMaterial` (`$Tracer.Beam` _line) 0 %Orange))
  (if _ok
    (cast `$Game` (`GameplayStatics.GetGameMode`)
      (:`then` (`$Game.Burst` _asbp_neon_game _imp (select `bool` _strong :`true` %Orange :`false` %Cyan :!type "MaterialInterface Object Reference") 3 420.0)))
    (if (`KismetSystemLibrary.IsValid` _actor)
      (if (`Actor.ActorHasTag` _actor "Enemy")
        (set `self.Hits` (+ (`self.Hits`) 1))
        (set `self.HitMark` 1.0)
        ; 打中首领的眼睛:双倍伤害,攒一点点冲击波
        (bind _crit (`ActorComponent.ComponentHasTag` _part "Weak"))
        (if _crit (`self.Gain` 0.1))
        (`GameplayStatics.PlaySound2D` ~Hit (select `bool` _crit :`true` 0.75 :`false` 0.45) (select `bool` _crit :`true` 1.5 :`false` 1.0))
        (bind _dmg (* (`self.GunDmg`) (select `bool` _crit :`true` 2.0 :`false` 1.0) (select `bool` _strong :`true` &Buff :`false` 1.0)))
        (if (not (`Actor.ActorHasTag` _actor "Bolt"))
          (bind _pop <<@Num | (+ _imp (0 0 30))>>)
          (`$Num.Setup` _pop (`KismetMathLibrary.FTrunc` _dmg) (or _crit _strong)))
        (`GameplayStatics.ApplyDamage` _actor _dmg null self null))))
  (if (>= (`self.Heat`) 100.0)
    (set `self.Overheated` true)
    (`PrimitiveComponent.SetMaterial` (`self.GunGlow`) 0 %Red)
    (`GameplayStatics.PlaySound2D` ~Overheat 0.8)))

; 按住哪个方向键就往哪冲,八个方向都行;不按就向前。两格,自动回复
(fn `Dash`
  (if (and (>= (`self.DashN`) 1.0) (<= (`self.DashT`) 0.0) (not (`self.Dead`)))
    (set `self.DashN` (- (`self.DashN`) 1.0))
    (set `self.DashT` 0.17)
    (set `self.DashFrom` (`self.K2_GetActorLocation`))
    ; 冲刺期间不受摩擦和限速影响,距离固定约 5.8 米
    (set `CharacterMovementComponent.MaxWalkSpeed` (`self.CharacterMovement`) 3400.0)
    (set `CharacterMovementComponent.GroundFriction` (`self.CharacterMovement`) 0.0)
    (set `CharacterMovementComponent.BrakingDecelerationWalking` (`self.CharacterMovement`) 0.0)
    (set `self.Dodged` false)
    (set `self.Invuln` (`KismetMathLibrary.FMax` (`self.Invuln`) 0.4))
    (set `self.Punch` 16.0)
    (bind _pc (`GameplayStatics.GetPlayerController` 0))
    (bind _x (- (select `bool` (`PlayerController.IsInputKeyDown` _pc "W") :`true` 1.0 :`false` 0.0) (select `bool` (`PlayerController.IsInputKeyDown` _pc "S") :`true` 1.0 :`false` 0.0)))
    (bind _y (- (select `bool` (`PlayerController.IsInputKeyDown` _pc "D") :`true` 1.0 :`false` 0.0) (select `bool` (`PlayerController.IsInputKeyDown` _pc "A") :`true` 1.0 :`false` 0.0)))
    (bind _want (+ (* (`self.GetActorForwardVector`) _x) (* (`self.GetActorRightVector`) _y) (`self.BotWish`)))
    (bind _go (`KismetMathLibrary.SelectVector` _want (`self.GetActorForwardVector`) (> (`KismetMathLibrary.VSize` _want) 0.1)))
    (bind (_gx _gy _gz) (`KismetMathLibrary.BreakVector` _go))
    (set `self.DashDir` (`KismetMathLibrary.Normal` (`KismetMathLibrary.MakeVector` _gx _gy 0.0)))
    (`GameplayStatics.PlaySound2D` ~Dash 0.9 (`KismetMathLibrary.RandomFloatInRange` 0.92 1.08))))

(fn `Shake` (params (Amount :type Float))
  (set `self.Trauma` (`KismetMathLibrary.FMin` 1.0 (+ (`self.Trauma`) Amount))))

(fn `Say` (params (Words :type String))
  (set `self.Toast` Words)
  (set `self.ToastT` 1.5))

(fn `Power` (params (Kind :type Integer))
  (switch `int` Kind
    (:`0`)
    (:`1` (set `self.BuffDmg` &BuffTime) (`self.Say` "双 倍 伤 害") (set `self.Punch` 7.0) (`GameplayStatics.PlaySound2D` ~Power 0.9))
    (:`2` (set `self.BuffRate` &BuffTime) (set `self.Heat` 0.0) (`self.Say` "急 速 射 击") (set `self.Punch` 7.0) (`GameplayStatics.PlaySound2D` ~Power 0.9))
    (:`3` (`self.Gain` &Orb) (`GameplayStatics.PlaySound2D` ~Beep 0.35 (+ 1.0 (/ (`self.Charge`) 130.0))))))

; 冲击波能量的唯一入口;拿到第一枚核心之前攒不了
(fn `Gain` (params (Amount :type Float))
  (if (>= (`self.Tier`) 1)
    (set `self.Charge` (`KismetMathLibrary.FMin` 100.0 (+ (`self.Charge`) Amount)))))

; 成长表。每样能力都赶在需要它的那道防线之前到手:
; 1 冲击波 2 火力 3 二段跳(下一道有震波) 4 第二格冲刺(下一道有激光) 5 火力 6 火力
(fn `ApplyTier`
  (bind _lv (`KismetMathLibrary.Clamp` (`self.Tier`) 0 6))
  (set `self.GunDmg` (* &Gun (+ 1.0 (* &Grow (select `int` _lv :`0` 0.0 :`1` 0.0 :`2` 1.0 :`3` 1.0 :`4` 1.0 :`5` 2.0 :`6` 3.3)))))
  (set `self.JumpMaxCount` (select `bool` (>= _lv 3) :`true` 2 :`false` 1))
  (set `self.DashMax` (select `bool` (>= _lv 4) :`true` 2.0 :`false` 1.0)))

; 大招:三层冲击球、地面光环、连到每个目标的电弧、全屏闪光和慢动作,顺便清光弹幕
(fn `Nova`
  (if (and (>= (`self.Charge`) 100.0) (not (`self.Dead`)))
    (set `self.Charge` 0.0)
    (set `self.Novas` (+ (`self.Novas`) 1))
    (set `self.Invuln` 1.0)
    (set `self.FlashT` 0.8)
    (set `self.Punch` 32.0)
    (set `self.Overheated` false)
    (set `self.Heat` 0.0)
    (`PrimitiveComponent.SetMaterial` (`self.GunGlow`) 0 %Cyan)
    (`self.Shake` 1.0)
    (`GameplayStatics.PlaySound2D` ~Ultra 1.0)
    (bind _here (`self.K2_GetActorLocation`))
    (for _i (range 3)
      (bind _s <<@Shock | _here>>)
      (set `$Shock.Max` _s (+ 26.0 (* 15.0 (`KismetMathLibrary.Conv_IntToDouble` _i))))
      (set `$Shock.Life` _s (+ 0.4 (* 0.22 (`KismetMathLibrary.Conv_IntToDouble` _i)))))
    (cast `$Game` (`GameplayStatics.GetGameMode`)
      (:`then`
        (bind _g _asbp_neon_game)
        (`$Game.TimeWarp` _g 0.22 0.55)
        (`$Game.Boom` _g _here 9.0 6)
        (`$Game.Burst` _g _here %Purple 26 2300.0)
        (`$Game.Burst` _g _here %Cyan 18 1700.0)
        (for _j (range 10)
          (`$Game.Boom` _g (+ _here (`KismetMathLibrary.RotateAngleAxis` (900 0 -40) (* 36.0 (`KismetMathLibrary.Conv_IntToDouble` _j)) (0 0 1))) 3.4 (select `bool` (== (`KismetMathLibrary.Percent_IntInt` _j 2) 0) :`true` 1 :`false` 5)))))
    (bind _all (`GameplayStatics.GetAllActorsWithTag` "Enemy"))
    (for _foe _all
      (bind _there (`Actor.K2_GetActorLocation` _foe))
      (bind _far (`KismetMathLibrary.Vector_Distance` _here _there))
      (if (< _far 2600.0)
        (if (not (`Actor.ActorHasTag` _foe "Bolt"))
          (bind _arc <<@Tracer | (* (+ _here _there) 0.5) | (`KismetMathLibrary.MakeRotFromX` (- _there _here)) | (`KismetMathLibrary.MakeVector` (/ _far 100.0) 0.16 0.16)>>)
          (`PrimitiveComponent.SetMaterial` (`$Tracer.Beam` _arc) 0 %Purple)
          (`Actor.SetLifeSpan` _arc 0.16))
        (`GameplayStatics.ApplyDamage` _foe &Nova null self null)))))

(fn `Reward` (params (Kind :type Integer))
  ; 击杀会给枪降温并积攒冲击波:鼓励进攻
  (set `self.Heat` (`KismetMathLibrary.FMax` 0.0 (- (`self.Heat`) 16.0)))
  (`self.Gain` (* &KillCh (select `int` Kind :`0` 1.0 :`1` 1.5 :`2` 3.0 :`3` 1.0 :`4` 3.0 :`5` 3.0 :`6` 3.0)))
  (set `self.KillMark` 1.0)
  (`GameplayStatics.PlaySound2D` ~Kill 0.6 (`KismetMathLibrary.RandomFloatInRange` 0.95 1.1)))

(fn `Heal` (params (Amount :type Float))
  (set `self.Health` (`KismetMathLibrary.FMin` 100.0 (+ (`self.Health`) Amount)))
  (`GameplayStatics.PlaySound2D` ~Heal 0.7))

(fn `Revive`
  (set `self.Dead` false)
  (set `self.Health` 100.0)
  (set `self.Heat` 0.0)
  (set `self.Overheated` false)
  (set `self.Charge` 0.0)
  (set `self.BuffDmg` 0.0)
  (set `self.BuffRate` 0.0)
  (set `self.BuffEn` 0.0)
  (`self.ApplyTier`)
  (set `self.DashN` (`self.DashMax`))
  (set `self.DashT` -1.0)
  (set `self.Trauma` 0.0)
  (set `self.FlashT` 0.0)
  (set `self.Invuln` 1.5)
  (set `self.HurtFlash` 0.0)
  (`PrimitiveComponent.SetMaterial` (`self.GunGlow`) 0 %Cyan)
  (`self.K2_SetActorLocation` self (0 -900 200) false true))

(event `self.ReceiveAnyDamage` (params (Damage))
  ; 完美闪避:冲刺穿过攻击,枪立刻冷却、奖励大量能量、一格冲刺和短暂慢动作
  ; 站在湮灭的光圈里,什么都伤不到
  (bind _open (not (and (> (`self.Calm`) 0.0) (< (`KismetMathLibrary.VSizeXY` (- (`self.K2_GetActorLocation`) (`self.SafeAt`))) (`self.SafeR`)))))
  (if (and _open (not (`self.Dead`)) (> (`self.Invuln`) 0.0) (> (`self.DashT`) -0.23) (not (`self.Dodged`)))
    (set `self.Dodged` true)
    (`self.Gain` &DodgeEn)
    (set `self.Heat` 0.0)
    (set `self.Overheated` false)
    (set `self.DashN` (`KismetMathLibrary.FMin` (`self.DashMax`) (+ (`self.DashN`) 1.0)))
    (`GameplayStatics.PlaySound2D` ~Dodge 0.9)
    (`self.Say` "完 美 闪 避")
    (cast `$Game` (`GameplayStatics.GetGameMode`)
      (:`then` (`$Game.TimeWarp` _asbp_neon_game 0.35 0.3))))
  (if (and _open (not (`self.Dead`)) (<= (`self.Invuln`) 0.0))
    (cast `$Game` (`GameplayStatics.GetGameMode`)
      (:`then`
        ; 周目越高越疼
        (bind _hit (* Damage &FoeDmg (+ 0.85 (* 0.15 (`KismetMathLibrary.Conv_IntToDouble` (`$Game.Loop` _asbp_neon_game))))))
        (set `$Game.Hurt` _asbp_neon_game (+ (`$Game.Hurt` _asbp_neon_game) _hit))
        (set `self.Health` (- (`self.Health`) _hit))))
    (set `self.HurtFlash` 1.0)
    (`self.Shake` 0.55)
    (set `self.Invuln` 0.3) ; 防止一瞬间被连续击中
    (`GameplayStatics.PlaySound2D` ~Hurt 0.9)
    (if (<= (`self.Health`) 0.0)
      (set `self.Health` 0.0)
      (set `self.Dead` true)
      (cast `$Game` (`GameplayStatics.GetGameMode`)
        (:`then` (`$Game.PlayerDied` _asbp_neon_game))))))

; 测试专用:1 瞬移进安全区 2 挨一下 3 过热状态下完美闪避一次
(fn `Probe` (params (Step :type Integer))
  (switch `int` Step
    (:`1` (`self.K2_SetActorLocation` self (+ (`self.SafeAt`) (0 0 120)) false true))
    (:`2` (set `self.Invuln` 0.0) (`GameplayStatics.ApplyDamage` self 30.0 null self null))
    (:`3`
      (set `self.Heat` 95.0)
      (set `self.Overheated` true)
      (set `self.Charge` 20.0)
      (set `self.DashN` 0.0)
      (set `self.Dodged` false)
      (set `self.Invuln` 0.3)
      (set `self.DashT` 0.1)
      (`GameplayStatics.ApplyDamage` self 30.0 null self null))))

; 测试用自动驾驶:启动参数 -AutoPlay=<反应速度>
(fn `Autopilot` (params (Dt :type Float))
  (bind _me (+ (`self.K2_GetActorLocation`) (0 0 60)))
  (set `self.BotGoal` (0 0 0))
  (set `self.BotDist` 99999.0)
  (bind _foes (`GameplayStatics.GetAllActorsOfClass` @Drone))
  (for _f _foes
    (bind _d (`KismetMathLibrary.Vector_Distance` _me (`Actor.K2_GetActorLocation` _f)))
    (if (< _d (`self.BotDist`))
      (set `self.BotDist` _d)
      (set `self.BotGoal` (`Actor.K2_GetActorLocation` _f))))
  (bind _bosses (`GameplayStatics.GetAllActorsOfClass` @Boss))
  (if (> (`self.BotDist`) 1000.0)
    (for _b _bosses
      (set `self.BotDist` 1.0)
      (set `self.BotGoal` (`SceneComponent.K2_GetComponentLocation` (`$Boss.Weak` _b)))))
  ; 像真人一样:会补偿自己的移动,但手会抖,离得越远偏得越多
  (bind _shaky (* 0.075 (`KismetMathLibrary.Vector_Distance` _me (`self.BotGoal`))))
  (bind _clock (`GameplayStatics.GetTimeSeconds`))
  (set `self.BotGoal` (+ (- (`self.BotGoal`) (* (`self.GetVelocity`) (/ 0.8 (`self.Bot`))))
    (* (`self.GetActorRightVector`) (* _shaky (`KismetMathLibrary.Sin` (* _clock 3.7))))
    (`KismetMathLibrary.MakeVector` 0.0 0.0 (* 0.7 _shaky (`KismetMathLibrary.Sin` (* _clock 5.3))))))
  (if (< (`self.BotDist`) 90000.0)
    (`Controller.SetControlRotation` (`self.GetController`) (`KismetMathLibrary.RInterpTo` (`self.GetControlRotation`) (`KismetMathLibrary.FindLookAtRotation` _me (`self.BotGoal`)) Dt (`self.Bot`)))
    (set `self.Firing` (< (`self.Heat`) (select `bool` (`self.Firing`) :`true` 92.0 :`false` 45.0)))
   (else (set `self.Firing` false)))
  (bind _t (`GameplayStatics.GetTimeSeconds`))
  (set `self.BotWish` (+ (* (`self.GetActorRightVector`) (`KismetMathLibrary.SignOfFloat` (`KismetMathLibrary.Sin` (* _t 2.0)))) (* (`self.GetActorForwardVector`) (select `bool` (and (> (`self.BotDist`) 1100.0) (< (`self.BotDist`) 90000.0)) :`true` 0.9 :`false` (* 0.6 (`KismetMathLibrary.Sin` (* _t 0.47)))))))
  (bind _marks (`GameplayStatics.GetAllActorsOfClass` @Strike))
  (for _k _marks
    (bind _off (- _me (`Actor.K2_GetActorLocation` _k)))
    (if (and (< (`KismetMathLibrary.VSizeXY` _off) 430.0) (> (`$Strike.Age` _k) (- (`$Strike.Delay` _k) 1.2)))
      (set `self.BotWish` (`KismetMathLibrary.Normal` _off))
      (if (> (`$Strike.Age` _k) (- (`$Strike.Delay` _k) 0.25)) (`self.Dash`))))
  (bind _rays (`GameplayStatics.GetAllActorsOfClass` @Laser))
  (for _l _rays
    (if (and (> (`$Laser.Age` _l) (- (`$Laser.Hold` _l) 0.12)) (not (`$Laser.Fired` _l))) (`self.Dash`)))
  (bind _zones (`GameplayStatics.GetAllActorsOfClass` @Doom))
  (for _z _zones
    (bind _to (- (`Actor.K2_GetActorLocation` _z) _me))
    (set `self.BotWish` (`KismetMathLibrary.SelectVector` (`KismetMathLibrary.Normal` _to) (0 0 0) (> (`KismetMathLibrary.VSizeXY` _to) 150.0)))
    (if (> (`KismetMathLibrary.VSizeXY` _to) 900.0) (`self.Dash`)))
  ; 没有危险时去捡东西
  (if (and (<= (`KismetArrayLibrary.Array_Length` _marks) 0) (<= (`KismetArrayLibrary.Array_Length` _zones) 0))
    (bind _loot (`GameplayStatics.GetAllActorsOfClass` @Pickup))
    (for _q _loot
      (bind _way (- (`Actor.K2_GetActorLocation` _q) _me))
      (if (< (`KismetMathLibrary.VSizeXY` _way) (select `bool` (== (`$Pickup.Kind` _q) 3) :`true` 1100.0 :`false` 2000.0))
        (set `self.BotWish` (`KismetMathLibrary.Normal` _way)))))
  ; 顶在墙上走不动,或者一直看不到目标:退出来绕两秒
  (bind _aim (`KismetMathLibrary.Normal` (- (`self.BotGoal`) _me)))
  (bind (_wall _lost) (`KismetSystemLibrary.LineTraceSingle` _me (- (`self.BotGoal`) (* _aim 260.0)) "TraceTypeQuery1" false :`DrawDebugType` "None" :`bIgnoreSelf` true))
  (if (< (`self.BotStuck`) 0.0)
    (set `self.BotStuck` (`KismetMathLibrary.FMin` 0.0 (+ (`self.BotStuck`) Dt)))
    (set `self.BotWish` (- (* (`self.GetActorRightVector`) (`KismetMathLibrary.SignOfFloat` (`KismetMathLibrary.Sin` (* _t 0.7)))) (* (`self.GetActorForwardVector`) 0.7)))
   (else
    (set `self.BotStuck` (select `bool` (or (< (`KismetMathLibrary.VSizeXY` (`self.GetVelocity`)) 160.0) (and _lost (> (`self.BotDist`) 400.0) (< (`self.BotDist`) 90000.0))) :`true` (+ (`self.BotStuck`) Dt) :`false` 0.0))
    (if (> (`self.BotStuck`) 0.6) (set `self.BotStuck` -2.2) (`self.Jump`))))
  (`self.AddMovementInput` (`self.BotWish`) 1.0)
  (bind _rings (`GameplayStatics.GetAllActorsOfClass` @Pulse))
  (for _r _rings
    (bind _gap (- (`KismetMathLibrary.VSizeXY` (- _me (`Actor.K2_GetActorLocation` _r))) (`$Pulse.Radius` _r)))
    (if (and (> _gap 0.0) (< _gap 260.0)) (`self.Jump`)))
  (if (< (`KismetMathLibrary.RandomFloat`) (* Dt 0.25)) (`self.Dash`))
  (if (and (>= (`self.Charge`) 100.0) (< (`self.BotDist`) 1300.0)) (`self.Nova`)))

(event `Key|LeftMouseButton`
  (:`Pressed` (set `self.Firing` true))
  (:`Released` (set `self.Firing` false)))
(event `Key|RightMouseButton` (:`Pressed` (`self.Nova`)))
(event `Key|LeftShift` (:`Pressed` (`self.Dash`)))
; 灵敏度:覆盖父类的 Aim。不要在这里再写一个 IA_MouseLook 事件,它会把父类的同名事件顶掉,视角就转不动了
(event `EnhancedInput|/Game/Input/Actions/IA_MouseLook` :!delete)
(fn `Aim` (params (Yaw :type "Float (single-precision)") (Pitch :type "Float (double-precision)"))
  (`self.AddControllerYawInput` (* Yaw (`self.Sens`)))
  (`self.AddControllerPitchInput` (* Pitch (`self.Sens`))))
"""

GRAPHS = {
    "BP_Shard": SHARD, "BP_Tracer": TRACER, "BP_Shock": SHOCK, "BP_Bolt": BOLT, "BP_Pickup": PICKUP,
    "BP_Blast": BLAST, "BP_Num": NUM, "BP_Laser": LASER, "BP_Strike": STRIKE, "BP_Doom": DOOM,
    "BP_Drone": DRONE, "BP_Pulse": PULSE, "BP_Boss": BOSS, "BP_NeonPlayer": PLAYER, "BP_NeonGame": GAME, "BP_NeonController": CONTROLLER,
}


def build(ue, only=None):
    ue.functions("BP_Drone", Die="(Reward :type Integer)")
    ue.functions("BP_NeonPlayer", Aim=None)  # 覆盖父类的转视角函数
    ue.compile("BP_NeonSave")  # 没有逻辑,但也要存盘
    ue.save("BP_NeonSave")
    failed = []
    for name, dsl in GRAPHS.items():
        if only and name not in only:
            continue
        try:
            for warning in ue.graph(name, expand(dsl)):
                print("  提示", name, warning)
        except Exception as error:
            failed.append(name)
            print("失败", name, error)
    if failed:
        raise SystemExit(f"这些蓝图没有写成功:{failed}")
    for name, tag in (("BP_Drone", "Enemy"), ("BP_Bolt", "Enemy"), ("BP_Boss", "Enemy"), ("BP_Pulse", "Item"), ("BP_Pickup", "Item"),
                      ("BP_Laser", "Item"), ("BP_Strike", "Enemy"), ("BP_Doom", "Item")):
        ue.props(ue.cdo(name), Tags=[])  # 数组要先清空才能整体替换
        ue.props(ue.cdo(name), Tags=[tag, "Bolt"] if name in ("BP_Bolt", "BP_Strike") else [tag])
    ue.props(ue.cdo("BP_NeonGame"), DefaultPawnClass=bp_class("BP_NeonPlayer"),
             PlayerControllerClass=bp_class("BP_NeonController"))
    for name in GRAPHS:
        ue.compile(name)
        ue.save(name)
    print("完成 graphs", flush=True)
