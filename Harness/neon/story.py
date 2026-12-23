"""剧情流程:标题 → 开场 → 六道防线 → 首领「日蚀」 → 黎明结算 → 下一周目。

State:8 启动 3 标题 4 开场 0 间歇 1 战斗 5 首领战 6 首领坠落 7 结算 2 被击落
"""

import tuning

CONTROLLER = """
(event `self.ReceiveBeginPlay`
  (`EnhancedInputSubsystemInterface.AddMappingContext` (subsystem `EnhancedInputLocalPlayerSubsystem`) "/Game/Input/IMC_Default.IMC_Default" 0 (struct))
  (`EnhancedInputSubsystemInterface.AddMappingContext` (subsystem `EnhancedInputLocalPlayerSubsystem`) "/Game/Input/IMC_MouseLook.IMC_MouseLook" 0 (struct))
  (bind _hud (`|CreateWidget` "/Game/NeonDrones/WBP_NeonHud.WBP_NeonHud_C" self))
  (`UserWidget.AddToViewport` _hud 0)
  (bind _menu (`|CreateWidget` "/Game/NeonDrones/WBP_NeonMenu.WBP_NeonMenu_C" self))
  (`UserWidget.AddToViewport` _menu 10))

(fn `MenuMode` (params (On :type Boolean))
  (set `PlayerController.bShowMouseCursor` self On)
  (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
    (:`then`
      (set `$Player.Firing` _asbp_neon_player false)
      (if On (`Actor.DisableInput` _asbp_neon_player self)
        (else (`Actor.EnableInput` _asbp_neon_player self)))))
  (if On
    (`WidgetBlueprintLibrary.SetInputMode_GameAndUIEx` self null "DoNotLock" false)
    (else (`WidgetBlueprintLibrary.SetInputMode_GameOnly` self))))

(fn `TogglePause`
  (cast `$Game` (`GameplayStatics.GetGameMode`)
    (:`then`
      (bind _s (`$Game.State` _asbp_neon_game))
      (if (or (== _s 0) (== _s 1) (== _s 5))
        (if (`GameplayStatics.IsGamePaused`)
          (`GameplayStatics.SetGamePaused` false)
          (`self.MenuMode` false)
         (else
          (`GameplayStatics.SetGamePaused` true)
          (`self.MenuMode` true)))))))

(fn `Confirm`
  (cast `$Game` (`GameplayStatics.GetGameMode`)
    (:`then`
      (switch `int` (`$Game.State` _asbp_neon_game)
        (:`3` (`$Game.StartIntro` _asbp_neon_game))
        (:`4` (`$Game.StartRun` _asbp_neon_game 1))
        (:`2` (`$Game.Continue` _asbp_neon_game))))))

(event `Key|Escape` :consume false :paused true (:`Pressed` (`self.TogglePause`)))
(event `Key|P` :consume false :paused true (:`Pressed` (`self.TogglePause`)))
(event `Key|Enter` :consume false :paused true
  (:`Pressed`
    (cast `$Game` (`GameplayStatics.GetGameMode`)
      (:`then`
        (if (`$Game.DevOn` _asbp_neon_game) (`$Game.KeepTune` _asbp_neon_game)
          (else (if (not (`GameplayStatics.IsGamePaused`)) (`self.Confirm`))))))))
(event `Key|R` :consume false
  (:`Pressed`
    (cast `$Game` (`GameplayStatics.GetGameMode`)
      (:`then` (if (== (`$Game.State` _asbp_neon_game) 2) (`$Game.Continue` _asbp_neon_game))))))
""" + tuning.CONTROLLER

GAME = """
(event `self.ReceiveBeginPlay`
  (`parent.ReceiveBeginPlay`)
  (set `self.State` 8)
  (cast `$Save` (`GameplayStatics.LoadGameFromSlot` (`self.Slot`) 0)
    (:`then` (set `self.Save` _asbp_neon_save))
    (:`CastFailed`
      (cast `$Save` (`GameplayStatics.CreateSaveGameObject` "/Game/NeonDrones/BP_NeonSave.BP_NeonSave_C")
        (:`then` (set `self.Save` _asbp_neon_save)))))
  (set `self.Best` (`$Save.BestScore` (`self.Save`)))
  (bind _skies (`GameplayStatics.GetAllActorsWithTag` "Sky"))
  (for _dome _skies
    (cast `StaticMeshComponent` (`Actor.GetComponentByClass` _dome "/Script/Engine.StaticMeshComponent")
      (:`then` (set `self.Sky` (`PrimitiveComponent.CreateDynamicMaterialInstance` :`self` _asstatic_mesh_component :`ElementIndex` 0)))))
  (bind _moons (`GameplayStatics.GetAllActorsWithTag` "Moon"))
  (for _m _moons
    (cast `LightComponent` (`Actor.GetComponentByClass` _m "/Script/Engine.LightComponent")
      (:`then` (set `self.Moon` _aslight_component))))
  (set `self.MenuCam` (`|SpawnActorFromClass` :`Class` "/Script/Engine.CameraActor" :`SpawnTransform` (`KismetMathLibrary.MakeTransform` (0 -2300 700) (struct) (1 1 1)) :`CollisionHandlingOverride` "AlwaysSpawn"))
  (set `CameraComponent.bConstrainAspectRatio` (`CameraActor.CameraComponent` (`self.MenuCam`)) false)
  (`self.LoadTune`)
  (`self.ApplyPrefs`))

(fn `ApplyPrefs`
  (`SoundSubmix.SetSubmixOutputVolume` "/Engine/EngineSounds/Submixes/MasterSubmixDefault.MasterSubmixDefault" (`$Save.Volume` (`self.Save`)))
  (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
    (:`then` (set `$Player.Sens` _asbp_neon_player (`$Save.Sens` (`self.Save`)))))
  (`GameplayStatics.SaveGameToSlot` (`self.Save`) (`self.Slot`) 0))

(fn `Announce` (params (Words :type String) (Seconds :type Float))
  (set `self.Message` Words)
  (set `self.MsgT` Seconds))

; 慢动作:Real 是现实里的秒数,结束后平滑回到正常速度
(fn `TimeWarp` (params (Scale :type Float) (Real :type Float))
  (set `self.SlowT` (`KismetMathLibrary.FMax` Real (`self.SlowT`)))
  (set `self.TimeScale` Scale)
  (`GameplayStatics.SetGlobalTimeDilation` Scale))
(fn `SlowMo` (params (Seconds :type Float))
  (`self.TimeWarp` 0.3 (* 3.3 Seconds)))

; 大招警告:警报、红屏、震动
(fn `Warn` (params (Words :type String) (Seconds :type Float))
  (set `self.WarnText` Words)
  (set `self.WarnT` Seconds)
  (`GameplayStatics.PlaySound2D` ~Alarm 0.9)
  (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
    (:`then` (`$Player.Shake` _asbp_neon_player 0.6))))

; 爆炸:闪光照亮场地,离玩家越近镜头抖得越厉害
(fn `Boom` (params (Where :type "Vector Structure") (Size :type Float) (Kind :type Integer))
  (bind _b <<@Blast | Where>>)
  (`$Blast.Setup` _b Size Kind)
  (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
    (:`then`
      (bind _d (`KismetMathLibrary.Vector_Distance` Where (`Actor.K2_GetActorLocation` _asbp_neon_player)))
      (`$Player.Shake` _asbp_neon_player (* 0.075 Size (`KismetMathLibrary.FClamp` (- 1.0 (/ _d 2600.0)) 0.0 1.0))))))

; 飞弹:从 From 发射。第一发落在玩家前进方向,其余散开,依次落下
(fn `Strikes` (params (Count :type Integer) (Spread :type Float))
  (bind _pawn (`GameplayStatics.GetPlayerPawn` 0))
  (bind _base (+ (`Actor.K2_GetActorLocation` _pawn) (* (`Actor.GetVelocity` _pawn) 0.5)))
  (for _i (range Count)
    (bind _n (`KismetMathLibrary.Conv_IntToDouble` _i))
    (bind _turn (`KismetMathLibrary.RandomFloatInRange` -35.0 35.0 :!pure false))
    (bind _off (`KismetMathLibrary.RotateAngleAxis` (`KismetMathLibrary.MakeVector` (`KismetMathLibrary.FMin` (* _n Spread) (+ Spread (* _n 90.0))) 0.0 0.0) (+ _turn (* _n 137.0)) (0 0 1)))
    (bind (_x _y _z) (`KismetMathLibrary.BreakVector` (+ _base _off)))
    (bind _m <<@Strike | (`KismetMathLibrary.MakeVector` (`KismetMathLibrary.FClamp` _x -2550.0 2550.0) (`KismetMathLibrary.FClamp` _y -2550.0 2550.0) 0.0)>>)
    (set `$Strike.Origin` _m (`self.From`))
    (set `$Strike.Delay` _m (+ &FlyT (* 0.25 _n)))))

(fn `DropItem` (params (Where :type "Vector Structure") (Kind :type Integer))
  (bind _item <<@Pickup | Where>>)
  (set `$Pickup.Tu` _item (`self.Tu`))
  (`$Pickup.Setup` _item Kind))

(fn `SetMusic` (params (Id :type Integer))
  (if (not (== Id (`self.MusicId`)))
    (set `self.MusicId` Id)
    (if (`KismetSystemLibrary.IsValid` (`self.Music`))
      (`AudioComponent.FadeOut` :`self` (`self.Music`) :`FadeOutDuration` 1.2 :`FadeVolumeLevel` 0.0))
    (if (>= Id 0)
      (set `self.Music` (`GameplayStatics.SpawnSound2D`
        (select `int` Id :`0` ~Title :`1` ~Music :`2` ~High :`3` ~Boss :`4` ~Rage :`5` ~Dawn :!type "SoundBase Object Reference") 0.5))
      (if (`KismetSystemLibrary.IsValid` (`self.Music`)) (`AudioComponent.FadeIn` :`self` (`self.Music`) :`FadeInDuration` 0.7 :`FadeVolumeLevel` 1.0)))))

; 周目越高,每分越值钱
(fn `AddScore` (params (Points :type Integer))
  (set `self.Score` (+ (`self.Score`) (`KismetMathLibrary.Divide_IntInt` (* Points (+ (`self.Loop`) 1)) 2)))
  (set `self.Best` (`KismetMathLibrary.Max` (`self.Best`) (`self.Score`))))

(fn `Burst` (params (Where :type "Vector Structure") (Mat :type "MaterialInterface Object Reference") (Count :type Integer) (Speed :type Float))
  ; 贴着镜头的碎片会糊住整个画面,不放
  (bind _near (< (`KismetMathLibrary.Vector_Distance` Where (`Actor.K2_GetActorLocation` (`GameplayStatics.GetPlayerPawn` 0))) 320.0))
  (for _i (range (select `bool` _near :`true` 0 :`false` Count))
    (bind _s (`|SpawnActorFromClass` :`Class` @Shard :`SpawnTransform` (`KismetMathLibrary.MakeTransform` Where (`KismetMathLibrary.RandomRotator` true) (1 1 1)) :`CollisionHandlingOverride` "AlwaysSpawn"))
    (`$Shard.Launch` _s Mat Speed)))

; 首领大招的考验:到点结算,没被打中就有奖励
(fn `Trial` (params (Time :type Float) (Big :type Boolean))
  (if (or Big (<= (`self.TrialT`) 0.0))
    (set `self.TrialT` Time)
    (set `self.TrialBig` Big)
    (set `self.TrialHurt` (`self.Hurt`))))

(fn `Judge`
  (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
    (:`then`
      (bind _p _asbp_neon_player)
      (bind _clean (<= (`self.Hurt`) (+ (`self.TrialHurt`) 0.5)))
      (bind _hp (`$Player.Health` _p))
      (bind _at (+ (`Actor.K2_GetActorLocation` _p) (* (`Actor.GetActorForwardVector` _p) 260.0) (0 0 200)))
      (bind _side (* (`Actor.GetActorRightVector` _p) 170.0))
      (if (not (`$Player.Dead` _p))
        ; 躲过去必有奖励;没躲过但血很少时也给一个血包,不至于被连招淹死
        (if (or _clean (< _hp 45.0))
          (`self.DropItem` _at (select `bool` (< _hp (select `bool` (`self.TrialBig`) :`true` 95.0 :`false` 70.0)) :`true` 0 :`false` 3)))
        (if (and _clean (`self.TrialBig`))
          (`self.DropItem` (+ _at _side) 3)
          (`self.DropItem` (- _at _side) 3))))))

(fn `CalmOver`
  (set `self.TrialT` 0.0)
  (bind _zones (`GameplayStatics.GetAllActorsOfClass` @Doom))
  (for _z _zones (`Actor.K2_DestroyActor` _z))
  (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
    (:`then` (set `$Player.Calm` _asbp_neon_player 0.0))))

(fn `ClearField`
  (`self.CalmOver`)
  (bind _foes (`GameplayStatics.GetAllActorsWithTag` "Enemy"))
  (for _foe _foes (`Actor.K2_DestroyActor` _foe))
  (bind _items (`GameplayStatics.GetAllActorsWithTag` "Item"))
  (for _item _items (`Actor.K2_DestroyActor` _item))
  (set `self.Alive` 0)
  (set `self.ToSpawn` 0))

; 菜单模式:显示鼠标,停止操控,切到环绕镜头
(fn `Menu` (params (On :type Boolean))
  (cast `$Controller` (`GameplayStatics.GetPlayerController` 0)
    (:`then`
      (bind _pc _asbp_neon_controller)
      (`$Controller.MenuMode` _pc On)
      (bind _pawn (`GameplayStatics.GetPlayerPawn` 0))
      (`Actor.SetActorHiddenInGame` _pawn On)
      (if On (`PlayerController.SetViewTargetWithBlend` :`self` _pc :`NewViewTarget` (`self.MenuCam`) :`BlendTime` 0.0)
        (else (`PlayerController.SetViewTargetWithBlend` :`self` _pc :`NewViewTarget` _pawn :`BlendTime` 1.6 :`BlendFunc` "VTBlend_Cubic"))))))

(fn `ToTitle`
  (`GameplayStatics.SetGamePaused` false)
  (`GameplayStatics.SetGlobalTimeDilation` 1.0)
  (set `self.TimeScale` 1.0)
  (set `self.WarnT` 0.0)
  (set `self.SlowT` 0.0)
  (`self.ClearField`)
  (set `self.State` 3)
  (set `self.Wave` 0)
  (set `self.MsgT` 0.0)
  (set `self.MoodGoal` 0.0)
  (set `self.DawnGoal` 0.0)
  (`self.SetMusic` 0)
  (`self.Menu` true))

(fn `StartIntro`
  (`GameplayStatics.PlaySound2D` ~Click 0.6)
  (set `self.State` 4)
  (set `self.Timer` 13.5)
  (set `self.MoodGoal` 0.75))

(fn `StartRun` (params (NewLoop :type Integer))
  (`GameplayStatics.PlaySound2D` ~Click 0.6)
  (`GameplayStatics.SetGamePaused` false)
  (`self.ClearField`)
  (set `self.Loop` (`KismetMathLibrary.Max` 1 NewLoop))
  (set `self.State` 0)
  (set `self.Wave` 0)
  (set `self.Score` 0)
  (set `self.WaveScore` 0)
  (set `self.Kills` 0)
  (set `self.Combo` 1)
  (set `self.MaxCombo` 1)
  (set `self.RunTime` 0.0)
  (set `self.BossTime` 0.0)
  (set `self.Continues` 0)
  (set `self.Hurt` 0.0)
  (set `self.Timer` 4.0)
  (set `self.CoreOn` false)
  (set `self.MoodGoal` 0.0)
  (set `self.DawnGoal` 0.0)
  (`self.SetMusic` 1)
  (`self.Menu` false)
  (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
    (:`then`
      ; 一周目从零成长;二周目起保留全部能力,换敌人变强
      (set `$Player.Tier` _asbp_neon_player (select `bool` (> (`self.Loop`) 1) :`true` 6 :`false` 0))
      (set `$Player.Novas` _asbp_neon_player 0)
      (`$Player.Revive` _asbp_neon_player)
      (set `$Player.Shots` _asbp_neon_player 0)
      (set `$Player.Hits` _asbp_neon_player 0)))
  (`self.Announce` (`KismetStringLibrary.Concat_StrStr` "第 " (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Conv_IntToString` (`self.Loop`)) " 周目")) 3.0))

; 测试用:控制台输入 ke * SkipTo 7 直接到首领战
(event `SkipTo` (params (Target :type Integer))
  (`self.ClearField`)
  (set `self.State` 0)
  (set `self.Wave` (- Target 1))
  (set `self.CoreOn` false)
  (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
    (:`then`
      (set `$Player.Tier` _asbp_neon_player (select `bool` (> (`self.Loop`) 1) :`true` 6 :`false` (- Target 1)))
      (`$Player.ApplyTier` _asbp_neon_player)
      (`$Player.Gain` _asbp_neon_player 50.0)))
  (set `self.Timer` 0.5))

(fn `Restart` (`self.StartRun` (`self.Loop`)))

; 从倒下的那道防线继续;会记录续关次数,影响评级
(fn `Continue`
  (`self.ClearField`)
  (set `self.Continues` (+ (`self.Continues`) 1))
  (set `self.Score` (`self.WaveScore`))
  (set `self.Wave` (`KismetMathLibrary.Max` 0 (- (`self.Wave`) 1)))
  (set `self.Combo` 1)
  (set `self.State` 0)
  (set `self.Timer` 2.5)
  (set `self.CoreOn` false)
  (set `self.MoodGoal` 0.0)
  (`self.SetMusic` (select `bool` (>= (`self.Wave`) 2) :`true` 2 :`false` 1))
  (`self.Announce` "重新连接" 2.0)
  (`self.Menu` false)
  (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
    (:`then` (`$Player.Revive` _asbp_neon_player) (`$Player.Gain` _asbp_neon_player 40.0))))

(fn `SpawnKind` (params (Kind :type Integer) (Where :type "Vector Structure"))
  (bind _d (`|SpawnActorFromClass` :`Class` @Drone :`SpawnTransform` (`KismetMathLibrary.MakeTransform` Where (struct) (1 1 1)) :`CollisionHandlingOverride` "AlwaysSpawn"))
  (set `self.Alive` (+ (`self.Alive`) 1))
  (set `$Drone.Tu` _d (`self.Tu`))
  (`$Drone.Setup` _d Kind (+ (`self.Wave`) (* (- (`self.Loop`) 1) 2))))

; 发射塔的六个落点,都在空地上,轮流用
(fn `Towers` (params (Count :type Integer))
  (for _i (range Count)
    (bind _at (`KismetMathLibrary.Percent_IntInt` (`self.TowerN`) 6))
    (`self.SpawnKind` 6 (`KismetMathLibrary.MakeVector`
      (select `int` _at :`0` 0.0 :`1` 1900.0 :`2` -1900.0 :`3` 1050.0 :`4` 0.0 :`5` -1050.0)
      (select `int` _at :`0` 1950.0 :`1` 0.0 :`2` 0.0 :`3` 950.0 :`4` -2050.0 :`5` 950.0) 2600.0))
    (set `self.TowerN` (+ (`self.TowerN`) 1))))

; 捡到核心:永久升一级、回血、短暂定格
(fn `Upgrade`
  (if (`self.CoreOn`)
    (set `self.CoreOn` false)
    (set `self.Timer` (select `bool` (== (`self.Wave`) 6) :`true` 4.5 :`false` 3.0))
    (`self.TimeWarp` 0.3 0.45)
    (`GameplayStatics.PlaySound2D` ~Power 1.0 0.8)
    (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
      (:`then`
        (bind _p _asbp_neon_player)
        (bind _was (`$Player.Tier` _p))
        (`self.Burst` (`Actor.K2_GetActorLocation` _p) %Cyan 22 1300.0)
        (set `$Player.FlashT` _p 0.45)
        (set `$Player.Punch` _p 14.0)
        (`$Player.Heal` _p 30.0)
        (if (< _was 6)
          (`$Player.Say` _p (select `int` _was :`0` "冲 击 波" :`1` "火 力  2" :`2` "二 段 跳" :`3` "双 重 冲 刺" :`4` "火 力  3" :`5` "火 力  4"))
          (if (== _was 0) (set `$Player.Charge` _p 60.0))
          (set `$Player.Tier` _p (+ (`$Player.Tier` _p) 1))
          (`$Player.ApplyTier` _p)
         (else (`$Player.Gain` _p 25.0)))))))

; 按 Plan 出场。0~6 是敌人,9 = 清场后再继续(喘息),7 = 稀有增益
; 每道的第一架在玩家眼前单独登场,让人先看清它怎么出手
(fn `SpawnDrone`
  (bind _kind (`KismetStringLibrary.Conv_StringToInt` (`KismetStringLibrary.GetSubstring` (`self.Plan`) (- (`self.PlanLen`) (`self.ToSpawn`)) 1)))
  (if (== _kind 9)
    (if (<= (`self.Alive`) 0)
      (set `self.SpawnT` 1.3)
      (set `self.ToSpawn` (- (`self.ToSpawn`) 1)))
   (elif (== _kind 7)
    (`self.DropItem` (`KismetMathLibrary.RotateAngleAxis` (900 0 700) (* 90.0 (`KismetMathLibrary.Conv_IntToDouble` (`KismetMathLibrary.RandomInteger` 4))) (0 0 1)) (`KismetMathLibrary.RandomIntegerInRange` 1 2))
    (set `self.ToSpawn` (- (`self.ToSpawn`) 1))
   (elif (< (`self.Alive`) (+ (select `int` (`KismetMathLibrary.Min` (`self.Wave`) 6) :`0` 0 :`1` 4 :`2` 6 :`3` 7 :`4` 7 :`5` 8 :`6` 9) (- (`self.Loop`) 1)))
    (if (== _kind 6) (`self.Towers` 1)
     (else
      (bind _angle (`KismetMathLibrary.RandomFloatInRange` 0.0 360.0 :!pure false))
      (bind _pawn (`GameplayStatics.GetPlayerPawn` 0))
      (bind (_fx _fy _fz) (`KismetMathLibrary.BreakVector` (+ (`Actor.K2_GetActorLocation` _pawn) (* (`Actor.GetActorForwardVector` _pawn) 1700.0))))
      (bind _first (== (`self.ToSpawn`) (`self.PlanLen`)))
      (bind _where (`KismetMathLibrary.SelectVector`
        (`KismetMathLibrary.MakeVector` (`KismetMathLibrary.FClamp` _fx -2350.0 2350.0) (`KismetMathLibrary.FClamp` _fy -2350.0 2350.0) 480.0)
        (`KismetMathLibrary.MakeVector` (* (`KismetMathLibrary.DegCos` _angle) 2300.0) (* (`KismetMathLibrary.DegSin` _angle) 2300.0) 520.0) _first))
      (`self.Boom` _where 2.2 _kind)
      (`self.SpawnKind` _kind _where)))
    (set `self.SpawnT` (* &Pace (`KismetMathLibrary.FMax` 0.35 (- 1.15 (* (`KismetMathLibrary.Conv_IntToDouble` (+ (`self.Wave`) (`self.Loop`))) 0.1)))))
    (set `self.Foes` (`KismetMathLibrary.Max` 0 (- (`self.Foes`) 1)))
    ; 数量倍率:小型敌人攒够一架的份额,就原地再来一架
    (if (and (not (`self.Again`)) (or (== _kind 0) (== _kind 1) (== _kind 3)))
      (set `self.Echo` (+ (`self.Echo`) (- &Swarm 1.0))))
    (if (>= (`self.Echo`) 0.999)
      (set `self.Echo` (- (`self.Echo`) 1.0))
      (set `self.Again` true)
     (else
      (set `self.Again` false)
      (set `self.ToSpawn` (- (`self.ToSpawn`) 1))))))))

(fn `DroneKilled` (params (Where :type "Vector Structure") (Points :type Integer) (Kind :type Integer))
  (set `self.Alive` (`KismetMathLibrary.Max` 0 (- (`self.Alive`) 1)))
  (`self.Burst` Where (select `int` Kind :`0` %Red :`1` %Purple :`2` %Orange :`3` %Pink :`4` %White :`5` %Cyan :`6` %Red :!type "MaterialInterface Object Reference") (select `int` Kind :`0` 12 :`1` 13 :`2` 28 :`3` 18 :`4` 22 :`5` 22 :`6` 26) 850.0)
  (`self.Boom` Where (select `int` Kind :`0` 2.6 :`1` 2.8 :`2` 6.5 :`3` 6.0 :`4` 5.0 :`5` 5.0 :`6` 7.0) (select `bool` (== Kind 6) :`true` 2 :`false` Kind))
  (`GameplayStatics.PlaySound2D` ~Boom (select `int` Kind :`0` 0.55 :`1` 0.6 :`2` 1.0 :`3` 0.8 :`4` 0.9 :`5` 0.9 :`6` 1.0) (+ 0.85 (* (`KismetMathLibrary.Conv_IntToDouble` (`self.Combo`)) 0.06)))
  (if (> Points 0)
    (set `self.Kills` (+ (`self.Kills`) 1))
    (`self.AddScore` (* Points (`self.Combo`)))
    (set `self.Combo` (`KismetMathLibrary.Min` 8 (+ (`self.Combo`) 1)))
    (set `self.MaxCombo` (`KismetMathLibrary.Max` (`self.MaxCombo`) (`self.Combo`)))
    (set `self.ComboT` 3.0)
    (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
      (:`then` (`$Player.Reward` _asbp_neon_player Kind)))
    (if (or (== Kind 2) (>= Kind 4)) (`self.TimeWarp` 0.3 0.16))
    ; 大家伙必掉能量球,小怪看运气;补血在血少时更容易出。双倍、急速不从敌人身上掉
    (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
      (:`then`
        (bind _large (or (== Kind 2) (>= Kind 4)))
        (if (>= (`$Player.Tier` _asbp_neon_player) 1)
          (if _large
            (`self.DropItem` (+ Where (90 0 0)) 3)
            (`self.DropItem` (+ Where (-90 0 0)) 3)
           (elif (< (`KismetMathLibrary.RandomFloat`) (* &OrbRate (select `bool` (== Kind 1) :`true` 0.55 :`false` 0.35)))
            (`self.DropItem` Where 3))))
        (if (< (`KismetMathLibrary.RandomFloat`) (+ (select `bool` _large :`true` 0.4 :`false` 0.06) (select `bool` (< (`$Player.Health` _asbp_neon_player) 40.0) :`true` 0.14 :`false` 0.0)))
          (`self.DropItem` (+ Where (0 70 0)) 0))))))

(fn `PlayerDied`
  (if (not (or (== (`self.State`) 6) (== (`self.State`) 7)))
    (set `self.State` 2)
    (set `self.Combo` 1)
    (set `self.MsgT` 0.0)
    (`self.SlowMo` 0.35)
    (`self.SetMusic` -1)
    (`GameplayStatics.PlaySound2D` ~GameOver 0.9)
    (if (> (`self.Score`) (`$Save.BestScore` (`self.Save`)))
      (set `$Save.BestScore` (`self.Save`) (`self.Score`))
      (`GameplayStatics.SaveGameToSlot` (`self.Save`) (`self.Slot`) 0))
    (cast `$Controller` (`GameplayStatics.GetPlayerController` 0)
      (:`then` (`$Controller.MenuMode` _asbp_neon_controller true)))))

(fn `NextWave`
  (set `self.Wave` (+ (`self.Wave`) 1))
  (set `self.WaveScore` (`self.Score`))
  (if (<= (`self.Wave`) 6)
    ; 每道三到四拍:单独登场 → 小混编 → 高潮。二周目起多一拍,轰炸机加入
    (set `self.Plan` (`KismetStringLibrary.Concat_StrStr` (select `int` (`self.Wave`) :`0` "" :`1` "0900900090000" :`2` "19100911000901101001" :`3` "3930009113039030031103" :`4` "29100309721130092001321030"
        :`5` "490014193003421940013100340" :`6` "690016139746003129660034110324001")
      (select `bool` (> (`self.Loop`) 1) :`true` (`KismetStringLibrary.GetSubstring` "95314035142" 0 (+ 1 (* 3 (`KismetMathLibrary.Min` 3 (- (`self.Loop`) 1))))) :`false` "")))
    (set `self.PlanLen` (`KismetStringLibrary.Len` (`self.Plan`)))
    (set `self.ToSpawn` (`self.PlanLen`))
    (set `self.Foes` (`KismetStringLibrary.Len` (`KismetStringLibrary.Replace` (`KismetStringLibrary.Replace` (`self.Plan`) "9" "") "7" "")))
    (set `self.Echo` 0.0)
    (set `self.Again` false)
    (bind _small (`KismetStringLibrary.Len` (`KismetStringLibrary.Replace` (`KismetStringLibrary.Replace` (`KismetStringLibrary.Replace` (`KismetStringLibrary.Replace` (`KismetStringLibrary.Replace` (`KismetStringLibrary.Replace` (`self.Plan`) "9" "") "7" "") "2" "") "4" "") "5" "") "6" "")))
    (set `self.Foes` (+ (`self.Foes`) (`KismetMathLibrary.FFloor` (+ 0.001 (* (- &Swarm 1.0) (`KismetMathLibrary.Conv_IntToDouble` _small))))))
    (set `self.SpawnT` 0.0)
    (set `self.State` 1)
    (`self.SetMusic` (select `bool` (>= (`self.Wave`) 3) :`true` 2 :`false` 1))
    (`GameplayStatics.PlaySound2D` ~Wave 0.7)
    ; 只报名字,不教打法:怎么应付由玩家自己发现
    (`self.Announce` (select `int` (`self.Wave`) :`0` "" :`1` "第一道防线" :`2` "第二道防线 · 紫火" :`3` "第三道防线 · 引信" :`4` "第四道防线 · 重锤" :`5` "第五道防线 · 凝视" :`6` "第六道防线 · 天火") 2.6)
   (else
    (set `self.State` 5)
    (set `self.BossTime` 0.0)
    (set `self.MoodGoal` 1.0)
    (`self.SetMusic` 3)
    (`self.Announce` "" 0.0)
    (`self.Warn` "日 蚀 降 临" 3.6)
    (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
      (:`then` (`$Player.Heal` _asbp_neon_player 100.0)))
    (set `self.Boss` (`|SpawnActorFromClass` :`Class` @Boss :`SpawnTransform` (`KismetMathLibrary.MakeTransform` (0 700 3200) (struct) (1 1 1)) :`CollisionHandlingOverride` "AlwaysSpawn")))))

; 首领血量归零:清掉小怪,进入坠落演出
(fn `BossDied`
  (set `self.State` 6)
  (`self.CalmOver`)
  (set `self.Timer` 99.0)
  (`self.SetMusic` -1)
  ; 子弹时间:世界几乎停住,只剩首领一处处炸开
  (`self.TimeWarp` 0.12 3.2)
  (set `self.WarnT` 0.0)
  (`self.Announce` "日 蚀 · 击 落" 1.2)
  (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
    (:`then`
      (set `$Player.Invuln` _asbp_neon_player 99.0)
      (set `$Player.FlashT` _asbp_neon_player 0.9)
      (set `$Player.Punch` _asbp_neon_player -38.0)
      (`$Player.Shake` _asbp_neon_player 1.0)))
  (bind _foes (`GameplayStatics.GetAllActorsWithTag` "Enemy"))
  (for _foe _foes
    (if (not (== _foe (`self.Boss`)))
      (`self.Burst` (`Actor.K2_GetActorLocation` _foe) %White 3 500.0)
      (`Actor.K2_DestroyActor` _foe)))
  (set `self.Alive` 0))

; 首领炸开,天亮了
(fn `Dawnbreak`
  (`GameplayStatics.PlaySound2D` ~Final 1.0)
  (`GameplayStatics.PlaySound2D` ~Ultra 1.0 0.7)
  (`self.TimeWarp` 0.3 1.2)
  (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
    (:`then` (set `$Player.FlashT` _asbp_neon_player 1.3) (`$Player.Shake` _asbp_neon_player 1.0)))
  (`GameplayStatics.PlaySound2D` ~Win 0.8)
  (`self.SetMusic` 5)
  (set `self.MoodGoal` 0.0)
  (set `self.DawnGoal` 1.0)
  (set `self.Timer` 5.0)
  (`self.Announce` "黎 明 归 来" 4.6))

(fn `Finish`
  (bind _s (`self.Save`))
  (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
    (:`then`
      (bind _p _asbp_neon_player)
      (set `self.Accuracy` (/ (* 100.0 (`KismetMathLibrary.Conv_IntToDouble` (`$Player.Hits` _p))) (`KismetMathLibrary.FMax` 1.0 (`KismetMathLibrary.Conv_IntToDouble` (`$Player.Shots` _p)))))
      (set `self.TimeBonus` (`KismetMathLibrary.FTrunc` (* 100.0 (`KismetMathLibrary.FMax` 0.0 (- 900.0 (`self.RunTime`))))))
      (`self.AddScore` (+ (`self.TimeBonus`) (* 50 (`KismetMathLibrary.FTrunc` (`$Player.Health` _p)))))))
  ; 评级:时间、命中、受伤各 0~3 分,每次续关扣 2 分
  (bind _t (`self.RunTime`))
  (bind _a (`self.Accuracy`))
  (bind _h (`self.Hurt`))
  (bind _pt (+ (select `bool` (<= _t 510.0) :`true` 1 :`false` 0) (select `bool` (<= _t 640.0) :`true` 1 :`false` 0) (select `bool` (<= _t 800.0) :`true` 1 :`false` 0)))
  (bind _pa (+ (select `bool` (>= _a 60.0) :`true` 1 :`false` 0) (select `bool` (>= _a 45.0) :`true` 1 :`false` 0) (select `bool` (>= _a 30.0) :`true` 1 :`false` 0)))
  (bind _ph (+ (select `bool` (<= _h 100.0) :`true` 1 :`false` 0) (select `bool` (<= _h 240.0) :`true` 1 :`false` 0) (select `bool` (<= _h 420.0) :`true` 1 :`false` 0)))
  (bind _sum (- (+ _pt _pa _ph) (* 2 (`self.Continues`))))
  (set `self.Rank` (+ (select `bool` (>= _sum 8) :`true` 1 :`false` 0) (select `bool` (>= _sum 6) :`true` 1 :`false` 0) (select `bool` (>= _sum 4) :`true` 1 :`false` 0) (select `bool` (>= _sum 2) :`true` 1 :`false` 0)))
  (set `self.NewTime` (or (<= (`$Save.BestTime` _s) 0.0) (< _t (`$Save.BestTime` _s))))
  (set `self.NewBoss` (or (<= (`$Save.BestBoss` _s) 0.0) (< (`self.BossTime`) (`$Save.BestBoss` _s))))
  (set `self.NewScore` (> (`self.Score`) (`$Save.BestScore` _s)))
  (if (`self.NewTime`) (set `$Save.BestTime` _s _t))
  (if (`self.NewBoss`) (set `$Save.BestBoss` _s (`self.BossTime`)))
  (if (`self.NewScore`) (set `$Save.BestScore` _s (`self.Score`)))
  (set `$Save.BestRank` _s (`KismetMathLibrary.Max` (`$Save.BestRank` _s) (`self.Rank`)))
  (set `$Save.TopLoop` _s (`KismetMathLibrary.Max` (`$Save.TopLoop` _s) (`self.Loop`)))
  (set `$Save.Clears` _s (+ (`$Save.Clears` _s) 1))
  (set `$Save.H5` _s (`$Save.H4` _s))
  (set `$Save.H4` _s (`$Save.H3` _s))
  (set `$Save.H3` _s (`$Save.H2` _s))
  (set `$Save.H2` _s (`$Save.H1` _s))
  (set `$Save.H1` _s (`KismetTextLibrary.Conv_TextToString` (`|FormatText` "第 {L} 周目     {R}     {T}     首领 {B}     {S} 分"
    :`L` (`self.Loop`) :`R` (select `int` (`self.Rank`) :`0` "D" :`1` "C" :`2` "B" :`3` "A" :`4` "S")
    :`T` (`KismetStringLibrary.TimeSecondsToString` _t) :`B` (`KismetStringLibrary.TimeSecondsToString` (`self.BossTime`)) :`S` (`self.Score`))))
  (`GameplayStatics.SaveGameToSlot` _s (`self.Slot`) 0)
  (set `self.WinT` 0.0)
  (set `self.State` 7)
  (`self.Menu` true))

(event `self.ReceiveTick` (params (DeltaSeconds))
  (set `self.MsgT` (- (`self.MsgT`) DeltaSeconds))
  (if (> (`self.SlowT`) 0.0)
    (set `self.SlowT` (- (`self.SlowT`) (/ DeltaSeconds (`self.TimeScale`))))
   (elif (< (`self.TimeScale`) 1.0)
    (set `self.TimeScale` (`KismetMathLibrary.FMin` 1.0 (+ (`self.TimeScale`) (* 3.0 (/ DeltaSeconds (`self.TimeScale`))))))
    (`GameplayStatics.SetGlobalTimeDilation` (`self.TimeScale`))))
  (set `self.WarnT` (`KismetMathLibrary.FMax` 0.0 (- (`self.WarnT`) DeltaSeconds)))
  (if (> (`self.TrialT`) 0.0)
    (set `self.TrialT` (- (`self.TrialT`) DeltaSeconds))
    (if (<= (`self.TrialT`) 0.0) (`self.Judge`)))
  (set `self.ComboT` (- (`self.ComboT`) DeltaSeconds))
  (if (<= (`self.ComboT`) 0.0) (set `self.Combo` 1))
  (set `self.LogT` (- (`self.LogT`) DeltaSeconds))
  (if (<= (`self.LogT`) 0.0)
    (set `self.LogT` 2.0)
    (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
      (:`then`
        (if (> (`$Player.Bot` _asbp_neon_player) 0.0)
          (`KismetSystemLibrary.PrintString` (`KismetTextLibrary.Conv_TextToString` (`|FormatText` "AUTO state={A} wave={B} time={C} hp={D} hurt={E} kills={F} hits={G} shots={H} score={I} boss={J} rank={K} continues={L} alive={M} dash={N} tier={O} charge={P} novas={Q}"
            :`A` (`self.State`) :`B` (`self.Wave`) :`C` (`KismetMathLibrary.Round` (`self.RunTime`)) :`D` (`KismetMathLibrary.Round` (`$Player.Health` _asbp_neon_player)) :`E` (`KismetMathLibrary.Round` (`self.Hurt`))
            :`F` (`self.Kills`) :`G` (`$Player.Hits` _asbp_neon_player) :`H` (`$Player.Shots` _asbp_neon_player) :`I` (`self.Score`) :`J` (`KismetMathLibrary.Round` (`self.BossTime`)) :`K` (`self.Rank`) :`L` (`self.Continues`) :`M` (`self.Alive`) :`N` (`KismetMathLibrary.Round` (`$Player.DashLen` _asbp_neon_player)) :`O` (`$Player.Tier` _asbp_neon_player) :`P` (`KismetMathLibrary.Round` (`$Player.Charge` _asbp_neon_player)) :`Q` (`$Player.Novas` _asbp_neon_player))) false true)
          (`KismetSystemLibrary.ExecuteConsoleCommand` "Shot showui")
          (if (== (`self.State`) 2) (`self.Continue`))))))
  ; 天空和灯光慢慢跟上气氛
  (set `self.Mood` (`KismetMathLibrary.FInterpTo` (`self.Mood`) (`self.MoodGoal`) DeltaSeconds 0.9))
  (set `self.Dawn` (`KismetMathLibrary.FInterpTo` (`self.Dawn`) (`self.DawnGoal`) DeltaSeconds 0.8))
  (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Sky`) "Mood" (`self.Mood`))
  (`MaterialInstanceDynamic.SetScalarParameterValue` (`self.Sky`) "Dawn" (`self.Dawn`))
  (`LightComponent.SetIntensity` (`self.Moon`) (+ 2.2 (* (`self.Dawn`) 3.0)))
  (`LightComponent.SetLightColor` (`self.Moon`) (`KismetMathLibrary.LinearColorLerp`
    (`KismetMathLibrary.LinearColorLerp` (struct :`R` 0.19 :`G` 0.22 :`B` 1.0 :`A` 1.0) (struct :`R` 1.0 :`G` 0.12 :`B` 0.05 :`A` 1.0) (`self.Mood`))
    (struct :`R` 1.0 :`G` 0.62 :`B` 0.35 :`A` 1.0) (`self.Dawn`)) true)
  ; 环绕镜头
  (bind _yaw (+ -90.0 (* 38.0 (`KismetMathLibrary.Sin` (* (`GameplayStatics.GetTimeSeconds`) 0.13)))))
  (bind _eye (`KismetMathLibrary.MakeVector` (* (`KismetMathLibrary.DegCos` _yaw) 2350.0) (* (`KismetMathLibrary.DegSin` _yaw) 2350.0) 520.0))
  (`Actor.K2_SetActorLocationAndRotation` (`self.MenuCam`) _eye (`KismetMathLibrary.FindLookAtRotation` _eye (0 0 520)) false false)
  (if (or (== (`self.State`) 1) (== (`self.State`) 5))
    (set `self.RunTime` (+ (`self.RunTime`) DeltaSeconds)))
  (switch `int` (`self.State`)
    (:`8`
      (`self.ToTitle`)
      ; 测试用:-AutoPlay=6 -AutoWave=7 -AutoLoop=1 让游戏自己打,并把进度写进日志
      (bind _line (`KismetSystemLibrary.GetCommandLine`))
      (bind _bot (`KismetStringLibrary.Conv_StringToDouble` (`KismetSystemLibrary.ParseParamValue` _line "AutoPlay=")))
      (if (> _bot 0.0)
        (set `self.Slot` "NeonDronesTest")
        ; 自动测试一律用定稿数值
        (set `self.Tu` (cast `$Tune` (`GameplayStatics.CreateSaveGameObject` "/Game/NeonDrones/BP_NeonTune.BP_NeonTune_C") :!pure true))
        (`self.PushTune`)
        (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0) (:`then` (set `$Player.Bot` _asbp_neon_player _bot)))
        (`self.StartRun` (`KismetStringLibrary.Conv_StringToInt` (`KismetSystemLibrary.ParseParamValue` _line "AutoLoop=")))
        (`self.SkipTo` (`KismetMathLibrary.Max` 1 (`KismetStringLibrary.Conv_StringToInt` (`KismetSystemLibrary.ParseParamValue` _line "AutoWave="))))))
    (:`4`
      (set `self.Timer` (- (`self.Timer`) DeltaSeconds))
      (if (<= (`self.Timer`) 0.0) (`self.StartRun` 1)))
    (:`0`
      (set `self.Timer` (- (`self.Timer`) DeltaSeconds))
      (if (<= (`self.Timer`) 0.0)
        (if (`self.CoreOn`) (`self.Upgrade`)
          (else (`self.NextWave`)))))
    (:`1`
      (set `self.SpawnT` (- (`self.SpawnT`) DeltaSeconds))
      (if (and (> (`self.ToSpawn`) 0) (<= (`self.SpawnT`) 0.0)) (`self.SpawnDrone`))
      (if (and (<= (`self.ToSpawn`) 0) (<= (`self.Alive`) 0))
        (set `self.State` 0)
        ; 掉一枚核心:捡到它才会升级并进入下一道。喘口气的时间由玩家自己掌握
        (set `self.Timer` 25.0)
        (set `self.CoreOn` true)
        (if (== (`self.Wave`) 6)
          (`self.SetMusic` -1)
          (`self.Announce` "六道防线全部击破……天空暗下来了" 4.6)
          (set `self.MoodGoal` 0.7)
         (else (`self.Announce` "防线突破" 2.0)))
        (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
          (:`then`
            (bind (_cx _cy _cz) (`KismetMathLibrary.BreakVector` (+ (`Actor.K2_GetActorLocation` _asbp_neon_player) (* (`Actor.GetActorForwardVector` _asbp_neon_player) 800.0))))
            (`self.DropItem` (`KismetMathLibrary.MakeVector` (`KismetMathLibrary.FClamp` _cx -2300.0 2300.0) (`KismetMathLibrary.FClamp` _cy -2300.0 2300.0) 900.0) 4)))))
    (:`2`)
    (:`3`)
    (:`5`
      (set `self.BossTime` (+ (`self.BossTime`) DeltaSeconds)))
    (:`6`
      (set `self.Timer` (- (`self.Timer`) DeltaSeconds))
      (if (<= (`self.Timer`) 0.0) (`self.Finish`)))
    (:`7`
      (set `self.WinT` (+ (`self.WinT`) DeltaSeconds))))
  ; 黎明的烟花
  (if (> (`self.Dawn`) 0.3)
    (set `self.FireT` (- (`self.FireT`) DeltaSeconds))
    (if (and (<= (`self.FireT`) 0.0) (> (`self.DawnGoal`) 0.5))
      (set `self.FireT` 0.28)
      (`self.Burst` (`KismetMathLibrary.RandomPointInBoundingBox` (0 300 1000) (1500 900 350))
        (select `int` (`KismetMathLibrary.RandomInteger` 4) :`0` %Pink :`1` %Cyan :`2` %Orange :`3` %Green :!type "MaterialInterface Object Reference") 16 900.0))))
""" + tuning.GAME

BOSS = """
(event `self.ReceiveBeginPlay`
  (`PrimitiveComponent.SetCollisionResponseToChannel` (`self.Body`) "ECC_Visibility" "ECR_Block")
  (`PrimitiveComponent.SetCollisionResponseToChannel` (`self.Weak`) "ECC_Visibility" "ECR_Block")
  (cast `$Game` (`GameplayStatics.GetGameMode`)
    (:`then`
      (set `self.Tu` (`$Game.Tu` _asbp_neon_game))
      (set `self.MaxHP` (* &HpBoss (+ 0.7 (* 0.3 (`KismetMathLibrary.Conv_IntToDouble` (`$Game.Loop` _asbp_neon_game))))))
      (set `self.HP` (`self.MaxHP`))))
  ; 测试用:启动参数 -AutoPhase=3 直接从第三形态开始
  (bind _skip (`KismetStringLibrary.Conv_StringToInt` (`KismetSystemLibrary.ParseParamValue` (`KismetSystemLibrary.GetCommandLine`) "AutoPhase=")))
  (if (> _skip 1) (set `self.Phase` (`KismetMathLibrary.Min` _skip 3))))

(fn `Shoot` (params (Direction :type "Vector Structure"))
  (`|SpawnActorFromClass` :`Class` @Bolt :`SpawnTransform` (`KismetMathLibrary.MakeTransform` (+ (`self.K2_GetActorLocation`) (* Direction 330.0)) (`KismetMathLibrary.MakeRotFromX` Direction) (1.5 1.5 1.5)) :`CollisionHandlingOverride` "AlwaysSpawn"))

(fn `Fan` (params (Count :type Integer) (Gap :type Float))
  (`GameplayStatics.PlaySound2D` ~Bolt 0.8 0.7)
  ; 预判走位:一直朝同一个方向跑会被打中
  (bind _prey (`GameplayStatics.GetPlayerPawn` 0))
  (bind _gap (`KismetMathLibrary.Vector_Distance` (`Actor.K2_GetActorLocation` _prey) (`self.K2_GetActorLocation`)))
  (bind _guess (`KismetMathLibrary.RandomFloatInRange` 0.35 1.0 :!pure false))
  (bind _aim (`KismetMathLibrary.Normal` (- (+ (`Actor.K2_GetActorLocation` _prey) (* (`Actor.GetVelocity` _prey) (/ (* _gap _guess) 1250.0))) (`self.K2_GetActorLocation`))))
  (for _i (range Count)
    (bind _off (* Gap (- (`KismetMathLibrary.Conv_IntToDouble` _i) (/ (`KismetMathLibrary.Conv_IntToDouble` (- Count 1)) 2.0))))
    (`self.Shoot` (`KismetMathLibrary.RotateAngleAxis` _aim _off (0 0 1)))))

; 三颗慢速重弹,逼你走位;也可以打掉
(fn `BigShot` (params (Count :type Integer))
  (`GameplayStatics.PlaySound2D` ~Bolt 1.0 0.4)
  (bind _aim (`KismetMathLibrary.Normal` (- (`Actor.K2_GetActorLocation` (`GameplayStatics.GetPlayerPawn` 0)) (`self.K2_GetActorLocation`))))
  (for _i (range Count)
    (bind _out (`KismetMathLibrary.RotateAngleAxis` _aim (* 17.0 (`KismetMathLibrary.Conv_IntToDouble` (- _i (`KismetMathLibrary.Divide_IntInt` Count 2)))) (0 0 1)))
    (bind _b <<@Bolt | (+ (`self.K2_GetActorLocation`) (* _out 360.0)) | (`KismetMathLibrary.MakeRotFromX` _out)>>)
    (`$Bolt.Launch` _b 3.4 24.0 850.0)))

(fn `Lasers` (params (Count :type Integer) (Gap :type Float))
  (cast `$Game` (`GameplayStatics.GetGameMode`) (:`then` (`$Game.Trial` _asbp_neon_game 2.1 false)))
  (for _i (range Count)
    (bind _ray <<@Laser | (`self.K2_GetActorLocation`)>>)
    (set `$Laser.Host` _ray self)
    (set `$Laser.Hold` _ray 1.5)
    (set `$Laser.Off` _ray (* Gap (- (`KismetMathLibrary.Conv_IntToDouble` _i) (/ (`KismetMathLibrary.Conv_IntToDouble` (- Count 1)) 2.0))))))

; 全场打击:在离玩家最近、但又不在脚下的位置亮起唯一的安全圈
(fn `Doom`
  ; 倒计时结束后再出下一招
  (set `self.Cool` (+ &DoomT 0.8))
  (bind _at (`Actor.K2_GetActorLocation` (`GameplayStatics.GetPlayerPawn` 0)))
  (set `self.SafeD` 99999.0)
  (for _i (range 4)
    (bind _spot (`KismetMathLibrary.RotateAngleAxis` (1800 0 0) (* 90.0 (`KismetMathLibrary.Conv_IntToDouble` _i)) (0 0 1)))
    (bind _d (`KismetMathLibrary.VSizeXY` (- _spot _at)))
    ; 优先选玩家正看着的方向:光柱要自己出现在眼前
    (bind _rank (- _d (* 1500.0 (`KismetMathLibrary.Dot_VectorVector` (`Actor.GetActorForwardVector` (`GameplayStatics.GetPlayerPawn` 0)) (`KismetMathLibrary.Normal` (- _spot _at))))))
    (if (and (> _d 750.0) (< _d 3000.0) (< _rank (`self.SafeD`)))
      (set `self.SafeD` _rank)
      (set `self.Safe` _spot)))
  (bind _zone <<@Doom | (`self.Safe`)>>)
  (`$Doom.Setup` _zone &DoomT &DoomR)
  ; 湮灭期间全场停火:已经在飞的清掉,其他敌人退开
  (bind _shots (`GameplayStatics.GetAllActorsOfClass` @Bolt))
  (for _b _shots (`Actor.K2_DestroyActor` _b))
  (bind _rays (`GameplayStatics.GetAllActorsOfClass` @Laser))
  (for _r _rays (`Actor.K2_DestroyActor` _r))
  (bind _rings (`GameplayStatics.GetAllActorsOfClass` @Pulse))
  (for _u _rings (`Actor.K2_DestroyActor` _u))
  (cast `$Player` (`GameplayStatics.GetPlayerPawn` 0)
    (:`then`
      (set `$Player.SafeAt` _asbp_neon_player (`self.Safe`))
      (set `$Player.SafeR` _asbp_neon_player &DoomR)
      (set `$Player.Calm` _asbp_neon_player (+ &DoomT 0.3))))
  (cast `$Game` (`GameplayStatics.GetGameMode`)
    (:`then`
      (bind _rockets (`GameplayStatics.GetAllActorsOfClass` @Strike))
      (for _k _rockets
        (`$Game.Boom` _asbp_neon_game (`$Strike.Spot` _k) 3.0 2)
        (`Actor.K2_DestroyActor` _k))
      (`$Game.Trial` _asbp_neon_game (+ &DoomT 0.2) true)
      (`$Game.Warn` _asbp_neon_game "湮 灭" 2.0))))

; 整圈弹幕,留出缝隙,朝玩家所在的高度压下来
(fn `RingShot` (params (Count :type Integer))
  (`GameplayStatics.PlaySound2D` ~Bolt 1.0 0.45)
  (bind _aim (`KismetMathLibrary.Normal` (- (`Actor.K2_GetActorLocation` (`GameplayStatics.GetPlayerPawn` 0)) (`self.K2_GetActorLocation`))))
  (for _i (range Count)
    (`self.Shoot` (`KismetMathLibrary.RotateAngleAxis` _aim (* (/ 360.0 (`KismetMathLibrary.Conv_IntToDouble` Count)) (+ 0.5 (`KismetMathLibrary.Conv_IntToDouble` _i))) (0 0 1)))))

(fn `Stomp`
  (bind (_x _y _z) (`KismetMathLibrary.BreakVector` (`self.K2_GetActorLocation`)))
  (`|SpawnActorFromClass` :`Class` @Pulse :`SpawnTransform` (`KismetMathLibrary.MakeTransform` (`KismetMathLibrary.MakeVector` _x _y 0.0) (struct) (4 4 1)) :`CollisionHandlingOverride` "AlwaysSpawn"))

(fn `Summon`
  (cast `$Game` (`GameplayStatics.GetGameMode`)
    (:`then`
      (if (< (`$Game.Alive` _asbp_neon_game) 5)
        (`GameplayStatics.PlaySound2D` ~Wave 0.5 0.6)
        (for _i (range 3)
          (`$Game.SpawnKind` _asbp_neon_game 0 (+ (`self.K2_GetActorLocation`) (`KismetMathLibrary.RotateAngleAxis` (520 0 0) (* 120.0 (`KismetMathLibrary.Conv_IntToDouble` _i)) (0 0 1)))))))))

(fn `Attack`
  (set `self.Step` (+ (`self.Step`) 1))
  (bind _n (`self.Step`))
  (cast `$Game` (`GameplayStatics.GetGameMode`)
    (:`then`
      (bind _g _asbp_neon_game)
      (switch `int` (`self.Phase`)
        (:`1`
          (set `self.Cool` 2.5)
          (switch `int` (`KismetMathLibrary.Percent_IntInt` _n 5)
            (:`0` (`self.BigShot` 3))
            (:`1` (`self.Fan` 5 9.0))
            (:`2` (`self.Stomp`))
            (:`3` (`self.Fan` 7 8.0))
            (:`4` (`self.RingShot` 14))))
        (:`2`
          (set `self.Cool` 2.2)
          (switch `int` (`KismetMathLibrary.Percent_IntInt` _n 7)
            (:`0` (`self.Summon`))
            (:`1` (if (< (`$Game.Alive` _g) 6) (`$Game.Towers` _g 1)))
            (:`2` (`self.RingShot` 18))
            (:`3` (`self.Lasers` 1 0.0) (set `self.Cool` 2.6))
            (:`4` (`self.Fan` 9 7.0))
            (:`5` (`self.Stomp`) (`self.Fan` 5 8.0))
            (:`6` (`self.BigShot` 5))))
        (:`3`
          (set `self.Cool` 1.8)
          (switch `int` (`KismetMathLibrary.Percent_IntInt` _n 9)
            (:`0` (`self.RingShot` 22))
            (:`1` (`self.Doom`))
            (:`2` (`self.Summon`))
            (:`3` (`self.Lasers` 3 14.0) (set `self.Cool` 2.6))
            (:`4` (`self.Stomp`) (`self.Fan` 9 6.0))
            (:`5` (if (< (`$Game.Alive` _g) 6) (`$Game.Towers` _g 2)))
            (:`6` (`$Game.Warn` _g "天 罚" 2.2) (set `$Game.From` _g (`self.K2_GetActorLocation`)) (`$Game.Strikes` _g 7 430.0) (`$Game.Trial` _g (+ &FlyT 1.8) true) (set `self.Cool` 4.2))
            (:`7` (`self.RingShot` 22) (`self.Stomp`))
            (:`8` (`self.Lasers` 5 11.0) (set `self.Cool` 2.6)))))))
  (set `self.Cool` (* (`self.Cool`) &BossCD)))

(fn `NextPhase`
  (set `self.Phase` (+ (`self.Phase`) 1))
  (set `self.Mode` 2)
  (set `self.T` 2.4)
  (set `self.Step` 0)
  (`GameplayStatics.PlaySound2D` ~Roar 1.0)
  (bind _bolts (`GameplayStatics.GetAllActorsOfClass` @Bolt))
  (for _b _bolts (`Actor.K2_DestroyActor` _b))
  (`|SpawnActorFromClass` :`Class` @Shock :`SpawnTransform` (`KismetMathLibrary.MakeTransform` (`self.K2_GetActorLocation`) (struct) (1 1 1)) :`CollisionHandlingOverride` "AlwaysSpawn")
  (`PrimitiveComponent.SetMaterial` (`self.Eye`) 0 (select `int` (`self.Phase`) :`0` %Orange :`1` %Orange :`2` %Red :`3` %White :!type "MaterialInterface Object Reference"))
  (cast `$Game` (`GameplayStatics.GetGameMode`)
    (:`then`
      (bind _g _asbp_neon_game)
      (`$Game.TimeWarp` _g 0.25 0.6)
      (`$Game.Boom` _g (`self.K2_GetActorLocation`) 14.0 2)
      (`$Game.Burst` _g (`self.K2_GetActorLocation`) %Orange 30 1500.0)
      (`$Game.Announce` _g (select `int` (`self.Phase`) :`0` "" :`1` "" :`2` "日蚀 · 第二形态" :`3` "日蚀 · 燃尽一切") 2.4)
      (if (== (`self.Phase`) 3) (`$Game.SetMusic` _g 4))))
  (bind _near (`Actor.K2_GetActorLocation` (`GameplayStatics.GetPlayerPawn` 0)))
  (cast `$Game` (`GameplayStatics.GetGameMode`)
    (:`then`
      (`$Game.DropItem` _asbp_neon_game (+ (* _near 0.6) (0 0 300)) 0)
      ; 最后一段给一次稀有增益
      (if (== (`self.Phase`) 3) (`$Game.DropItem` _asbp_neon_game (+ (* _near 0.6) (300 0 300)) (`KismetMathLibrary.RandomIntegerInRange` 1 2))))))

(fn `Die`
  (set `self.Mode` 3)
  (set `self.T` 3.0)
  (set `self.Tick2` 0.0)
  (`GameplayStatics.PlaySound2D` ~Roar 1.0 0.7)
  (cast `$Game` (`GameplayStatics.GetGameMode`)
    (:`then`
      (`$Game.AddScore` _asbp_neon_game 10000)
      (`$Game.BossDied` _asbp_neon_game))))

(event `self.ReceiveTick` (params (DeltaSeconds))
  (set `self.Age` (+ (`self.Age`) DeltaSeconds))
  (bind _fast (`KismetMathLibrary.Conv_IntToDouble` (`self.Phase`)))
  (`SceneComponent.K2_AddLocalRotation` (`self.SpinA`) (`KismetMathLibrary.MakeRotator` 0.0 0.0 (* DeltaSeconds 40.0 _fast)) false false)
  (`SceneComponent.K2_AddLocalRotation` (`self.SpinB`) (`KismetMathLibrary.MakeRotator` (* DeltaSeconds -55.0 _fast) 0.0 0.0) false false)
  (bind _pawn (`GameplayStatics.GetPlayerPawn` 0))
  (bind _here (`self.K2_GetActorLocation`))
  (`self.K2_SetActorRotation` self (`KismetMathLibrary.RInterpTo` (`self.K2_GetActorRotation`) (`KismetMathLibrary.FindLookAtRotation` _here (`Actor.K2_GetActorLocation` _pawn)) DeltaSeconds 2.6) false)
  (if (> (`self.Flash`) 0.0)
    (set `self.Flash` (- (`self.Flash`) DeltaSeconds))
    (if (<= (`self.Flash`) 0.0) (`PrimitiveComponent.SetMaterial` (`self.Shell`) 0 "/Game/NeonDrones/M_Dark.M_Dark")))
  ; 眼睛在开火前会胀大,给玩家反应时间
  (bind _wind (`KismetMathLibrary.FClamp` (- 1.0 (* 2.0 (`self.Cool`))) 0.0 1.0))
  (bind _eye (+ 1.55 (* 0.9 (select `bool` (== (`self.Mode`) 1) :`true` _wind :`false` 0.0))))
  (`SceneComponent.SetRelativeScale3D` (`self.Eye`) (`KismetMathLibrary.MakeVector` 1.5 _eye _eye))
  (switch `int` (`self.Mode`)
    (:`0`
      (set `self.T` (- (`self.T`) DeltaSeconds))
      (`self.K2_SetActorLocation` self (`KismetMathLibrary.VInterpTo` _here (0 700 850) DeltaSeconds 1.3) false false)
      (if (<= (`self.T`) 0.0) (set `self.Mode` 1) (set `self.Angle` 90.0) (set `self.Cool` 1.0)))
    (:`1`
      (set `self.Angle` (+ (`self.Angle`) (* DeltaSeconds (+ 8.0 (* 7.0 _fast)))))
      (bind _to (`KismetMathLibrary.MakeVector` (* 750.0 (`KismetMathLibrary.DegCos` (`self.Angle`))) (* 750.0 (`KismetMathLibrary.DegSin` (`self.Angle`))) (+ 830.0 (* 110.0 (`KismetMathLibrary.Sin` (* 1.3 (`self.Age`)))))))
      (`self.K2_SetActorLocation` self (`KismetMathLibrary.VInterpTo` _here _to DeltaSeconds 2.0) false false)
      (set `self.Cool` (- (`self.Cool`) DeltaSeconds))
      (cast `$Player` _pawn
        (:`then`
          (if (and (<= (`self.Cool`) 0.0) (not (`$Player.Dead` _asbp_neon_player)) (<= (`$Player.Calm` _asbp_neon_player) 0.0)) (`self.Attack`)))))
    (:`2`
      (set `self.T` (- (`self.T`) DeltaSeconds))
      (if (<= (`self.T`) 0.0) (set `self.Mode` 1) (set `self.Cool` 0.8)))
    (:`3`
      (set `self.T` (- (`self.T`) DeltaSeconds))
      (set `self.Tick2` (- (`self.Tick2`) DeltaSeconds))
      (`self.K2_SetActorLocation` self (+ _here (* (`KismetMathLibrary.RandomUnitVector`) 9.0) (`KismetMathLibrary.MakeVector` 0.0 0.0 (* DeltaSeconds -70.0))) false false)
      (cast `$Game` (`GameplayStatics.GetGameMode`)
        (:`then`
          (if (<= (`self.Tick2`) 0.0)
            (set `self.Tick2` 0.1)
            (`GameplayStatics.PlaySound2D` ~Boom 0.8 (`KismetMathLibrary.RandomFloatInRange` 0.6 0.9))
            (`$Game.Burst` _asbp_neon_game (+ _here (* (`KismetMathLibrary.RandomUnitVector`) 260.0)) %Orange 9 900.0)
            (`$Game.Boom` _asbp_neon_game (+ _here (* (`KismetMathLibrary.RandomUnitVector`) 280.0)) (`KismetMathLibrary.RandomFloatInRange` 3.0 7.0) 2))
          (if (<= (`self.T`) 0.0)
            (`$Game.Burst` _asbp_neon_game _here %White 60 2600.0)
            (`$Game.Burst` _asbp_neon_game _here %Orange 40 1700.0)
            (`$Game.Boom` _asbp_neon_game _here 26.0 2)
            (`$Game.Boom` _asbp_neon_game _here 15.0 4)
            (`|SpawnActorFromClass` :`Class` @Shock :`SpawnTransform` (`KismetMathLibrary.MakeTransform` _here (struct) (1 1 1)) :`CollisionHandlingOverride` "AlwaysSpawn")
            (`$Game.Dawnbreak` _asbp_neon_game)
            (`self.K2_DestroyActor` self)))))))

(event `self.ReceiveAnyDamage` (params (Damage))
  (if (== (`self.Mode`) 1)
    (set `self.HP` (`KismetMathLibrary.FMax` 0.0 (- (`self.HP`) Damage)))
    (set `self.Flash` 0.05)
    (`PrimitiveComponent.SetMaterial` (`self.Shell`) 0 %White)
    (cast `$Game` (`GameplayStatics.GetGameMode`)
      (:`then` (`$Game.AddScore` _asbp_neon_game (`KismetMathLibrary.FTrunc` Damage))))
    (bind _left (/ (`self.HP`) (`self.MaxHP`)))
    ; 每打掉 4% 血掉一颗能量球,落在它脚下:想攒大招就得靠近
    (if (< _left (`self.OrbAt`))
      (set `self.OrbAt` (- (`self.OrbAt`) 0.04))
      (cast `$Game` (`GameplayStatics.GetGameMode`)
        (:`then` (`$Game.DropItem` _asbp_neon_game (+ (`self.K2_GetActorLocation`) (`KismetMathLibrary.MakeVector` (`KismetMathLibrary.RandomFloatInRange` -350.0 350.0) (`KismetMathLibrary.RandomFloatInRange` -350.0 350.0) -300.0)) 3))))
    (if (<= (`self.HP`) 0.0) (`self.Die`)
     (elif (or (and (== (`self.Phase`) 1) (< _left 0.70)) (and (== (`self.Phase`) 2) (< _left 0.38)))
      (`self.NextPhase`)))))
"""
