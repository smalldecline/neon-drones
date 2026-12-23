"""第一步:声音、材质,以及所有蓝图的外形、变量和函数签名。"""
from pathlib import Path

import sounds
from kit import ACT, AST, BP, MAT, MI, ROOT, UMG, asset, bp_class, cls, ref

NEON = {  # 名字: (颜色, 亮度)
    "MI_Cyan": ((0.02, 0.75, 1.0), 9), "MI_Red": ((1.0, 0.03, 0.06), 11),
    "MI_Purple": ((0.55, 0.05, 1.0), 12), "MI_Orange": ((1.0, 0.28, 0.01), 10),
    "MI_Green": ((0.05, 1.0, 0.2), 8), "MI_White": ((1.0, 1.0, 1.0), 14),
    "MI_Pink": ((1.0, 0.04, 0.45), 8),
}

GRID = """
float2 p = abs(frac(WP.xy / 400.0 - 0.5) - 0.5) * 400.0;
float d = min(p.x, p.y);
float glow = smoothstep(5.0, 0.0, d) + 0.10 * smoothstep(60.0, 0.0, d);
float pulse = 0.65 + 0.35 * sin(length(WP.xy) / 260.0 - T * 2.0);
return float3(0.05, 0.35, 1.0) * glow * pulse * 1.6;
"""

PANEL = """
float3 q = abs(frac(WP / 200.0 - 0.5) - 0.5) * 200.0;
float3 n = abs(N);
q += step(0.7, n) * 1000.0;
float line_ = smoothstep(2.5, 0.0, min(q.x, min(q.y, q.z)));
return float3(0.10, 0.06, 0.32) * line_ * 1.1 + float3(0.010, 0.008, 0.026);
"""

# MOOD:0 平静,1 首领战(日食、血色天空);DAWN:0 黑夜,1 黎明
SKY = """
float3 d = normalize(WP - CAM);
float h = saturate(d.z);
float3 c = lerp(float3(0.075, 0.006, 0.075), float3(0.004, 0.004, 0.03), saturate(h * 2.6));
c += float3(0.30, 0.02, 0.20) * pow(1.0 - h, 14.0) * 0.6;
c = lerp(c, float3(0.16, 0.004, 0.006) + float3(0.55, 0.03, 0.01) * pow(1.0 - h, 9.0), MOOD);
float3 day = lerp(float3(1.0, 0.42, 0.22), float3(0.10, 0.28, 0.72), saturate(h * 1.9));
c = lerp(c, day, DAWN);
float2 s = float2(d.x, d.z - 0.17 - DAWN * 0.12) / (0.15 + 0.03 * DAWN);
float r = length(s);
if (d.y > 0 && r < 1.0) {
  float cut = step(0.32, frac(s.y * 5.0)) + step(0.15, s.y);
  float3 sun = lerp(float3(1.6, 0.05, 0.5), float3(1.9, 0.9, 0.1), s.y * 0.5 + 0.5);
  sun = lerp(sun, float3(0.0, 0.0, 0.0), MOOD);
  sun = lerp(sun, float3(3.0, 1.45, 0.35), DAWN);
  c = lerp(c, sun, saturate(cut + MOOD + DAWN));
}
if (d.y > 0) {
  float halo = exp(-max(r - 1.0, 0.0) * lerp(6.0, 1.6, DAWN)) * step(1.0, r);
  c += halo * (MOOD * float3(3.0, 0.7, 0.15) + DAWN * float3(0.9, 0.5, 0.2));
}
float2 uv = float2(atan2(d.y, d.x) * 95.0, d.z * 140.0);
float2 cell = floor(uv);
float n = frac(sin(dot(cell, float2(12.9898, 78.233))) * 43758.5453);
c += (1.0 - DAWN) * step(0.985, n) * smoothstep(0.35, 0.0, length(frac(uv) - 0.5)) * saturate(h * 4.0) * step(1.0, r);
return c;
"""


PULSE = """
float side = 1.0 - step(0.5, abs(N.z));
return float3(3.5, 0.55, 0.05) * side * (0.25 + saturate(1.0 - WP.z / 80.0) + step(68.0, WP.z) * 2.0);
"""

CORONA = """
float3 v = normalize(CAM - WP);
float k = dot(N, v);
float wob = 0.85 + 0.15 * sin(T * 5.0 + atan2(N.z, N.x) * 7.0);
return step(0.0, k) * step(k, 0.70) * pow(saturate(k / 0.70), 2.2) * wob * float3(5.0, 1.3, 0.2);
"""


# 光束和爆闪:边缘柔和,颜色和强度可调
GLOW = """
float k = saturate(abs(dot(N, normalize(CAM - WP))));
float near_ = saturate((length(CAM - WP) - 60.0) / 500.0);
return COLOR.rgb * FADE * pow(k, 1.6) * near_;
"""

# 湮灭的地面:安全圈外全黄,圈内完全透出原来的地板,交界处一圈亮边
SCORCH = """
float d = length(WP.xy - CENTER.xy);
float a = sin(WP.x * 0.006 + T * 3.0) * sin(WP.y * 0.007 - T * 2.3);
float ring = smoothstep(RADIUS - 34.0, RADIUS - 22.0, d) * step(d, RADIUS);
return (COLOR.rgb * FADE * (1.0 + 0.10 * a) * step(RADIUS, d) + float3(0.6, 3.0, 4.5) * ring) * step(0.5, N.z);
"""

# 爆炸火球:翻滚的亮斑 + 亮边,随时间烧穿;贴脸时变淡,不挡视线
FIRE = """
float3 v = CAM - WP;
float k = saturate(abs(dot(N, normalize(v))));
float n = sin(N.x * 9.0 + T * 14.0) * sin(N.y * 11.0 - T * 11.0) + sin(N.z * 13.0 + T * 9.0) * sin(N.x * 17.0 - N.y * 15.0);
n += 0.6 * sin(N.x * 31.0 + N.z * 19.0 + T * 21.0) * sin(N.y * 29.0 - N.z * 23.0);
n = saturate(0.45 + 0.34 * n);
float burn = smoothstep(1.0 - saturate(FADE * 0.16), 1.06 - saturate(FADE * 0.16), n + 0.02);
float body = pow(k, 2.0) * burn + pow(1.0 - k, 5.0) * 0.45;
float near_ = saturate((length(v) - 120.0) / 900.0);
return (COLOR.rgb + 0.35 * pow(k, 6.0)) * FADE * body * near_;
"""

# 地面预警圈:外圈常亮,里面随倒计时填满,准星在转
MARK = """
float2 p = WP.xy - OBJ.xy;
float r = length(p) / RADIUS;
float edge = smoothstep(0.90, 0.95, r) * step(r, 1.0);
float fill = step(r, FADE) * 0.22 + smoothstep(FADE - 0.07, FADE, r) * step(r, FADE) * 0.8;
float a = atan2(p.y, p.x) + T * 2.0;
float tick = step(0.86, abs(cos(a * 2.0))) * step(0.72, r) * step(r, 0.88);
float cross_ = step(min(abs(p.x), abs(p.y)), 5.0) * step(r, 0.3);
float blink = 0.75 + 0.25 * sin(T * (10.0 + 30.0 * FADE));
return COLOR.rgb * (edge * 1.6 + fill + tick + cross_) * blink * step(0.5, N.z);
"""

# 屏幕边缘辉光(界面用)
EDGE = """
float2 q = abs(UV - 0.5) * 2.0;
float e = max(pow(q.x, 5.0), pow(q.y, 6.0));
return float3(saturate(e), 0, 0);
"""


def expression(ue, mat, kind, **props):
    node = ue.call(MAT + "AddExpression", materialOrFunction=mat,
                   expressionClass=cls(f"Engine.MaterialExpression{kind}"), x=-400, y=0)
    if props:
        ue.props(node, **props)
    return node


def link(ue, src, dst, pin="", out=""):
    ue.call(MAT + "ConnectExpressions", **{
        "fromExpression": src, "fromOutputName": out, "toExpression": dst, "toInputName": pin})


def output(ue, node, prop):
    ue.call(MAT + "ConnectToOutput", expression=node, outputName="", materialProperty=prop)


def custom_material(ue, name, code, inputs, **settings):
    if ue.exists(name):
        return
    mat = ue.call(MAT + "CreateMaterial", folderPath=ROOT, assetName=name)
    sky = settings.pop("bIsSky", False)
    lit = not settings
    if settings:
        ue.props(mat, **settings)
    if sky:  # 要先是无光照材质才能设
        ue.props(mat, bIsSky=True)
    node = expression(ue, mat, "Custom", Code=code.strip(), OutputType="CMOT_Float3", Inputs=[])
    ue.props(node, Inputs=[{"InputName": i} for i in inputs])  # 自带一个空输入,要先清空
    for pin, kind in inputs.items():
        kind, props = kind if isinstance(kind, tuple) else (kind, {})
        link(ue, expression(ue, mat, kind, **props), node, pin)
    output(ue, node, "MP_EmissiveColor")
    if lit:
        output(ue, expression(ue, mat, "Constant3Vector", Constant={"r": .008, "g": .010, "b": .022, "a": 1}), "MP_BaseColor")
        output(ue, expression(ue, mat, "Constant", R=0.28), "MP_Roughness")
    ue.call(MAT + "Recompile", materialOrFunction=mat)
    ue.save(name)


def materials(ue):
    if not ue.exists("M_Neon"):
        mat = ue.call(MAT + "CreateMaterial", folderPath=ROOT, assetName="M_Neon")
        color = expression(ue, mat, "VectorParameter", ParameterName="Color", DefaultValue={"r": 0, "g": 1, "b": 1, "a": 1})
        power = expression(ue, mat, "ScalarParameter", ParameterName="Power", DefaultValue=8)
        times = expression(ue, mat, "Multiply")
        link(ue, color, times, "A")
        link(ue, power, times, "B")
        output(ue, times, "MP_EmissiveColor")
        output(ue, color, "MP_BaseColor")
        ue.call(MAT + "Recompile", materialOrFunction=mat)
        ue.save("M_Neon")
    for name, (rgb, power) in NEON.items():
        if not ue.exists(name):
            ue.call(MI + "Create", folderPath=ROOT, assetName=name, parent=asset("M_Neon"))
        ue.call(MI + "SetVectorParameter", instance=asset(name), name="Color", value=dict(zip("rgba", (*rgb, 1))))
        ue.call(MI + "SetScalarParameter", instance=asset(name), name="Power", value=power)
        ue.save(name)
    if not ue.exists("M_Dark"):
        mat = ue.call(MAT + "CreateMaterial", folderPath=ROOT, assetName="M_Dark")
        output(ue, expression(ue, mat, "Constant3Vector", Constant={"r": .03, "g": .035, "b": .06, "a": 1}), "MP_BaseColor")
        output(ue, expression(ue, mat, "Constant", R=0.7), "MP_Metallic")
        output(ue, expression(ue, mat, "Constant", R=0.35), "MP_Roughness")
        ue.call(MAT + "Recompile", materialOrFunction=mat)
        ue.save("M_Dark")
    if not ue.exists("M_Shock"):  # 冲击波:半透明,边缘亮
        mat = ue.call(MAT + "CreateMaterial", folderPath=ROOT, assetName="M_Shock")
        ue.props(mat, BlendMode="BLEND_Additive", ShadingModel="MSM_Unlit", TwoSided=True)
        color = expression(ue, mat, "Constant3Vector", Constant={"r": .1, "g": 1.2, "b": 2.5, "a": 1})
        edge = expression(ue, mat, "Fresnel")
        times = expression(ue, mat, "Multiply")
        link(ue, color, times, "A")
        link(ue, edge, times, "B")
        output(ue, times, "MP_EmissiveColor")
        ue.call(MAT + "Recompile", materialOrFunction=mat)
        ue.save("M_Shock")
    custom_material(ue, "M_Grid", GRID, {"WP": "WorldPosition", "T": "Time"})
    custom_material(ue, "M_Panel", PANEL, {"WP": "WorldPosition", "N": "VertexNormalWS"})
    custom_material(ue, "M_StorySky", SKY, {
        "WP": "WorldPosition", "CAM": "CameraPositionWS",
        "MOOD": ("ScalarParameter", {"ParameterName": "Mood", "DefaultValue": 0}),
        "DAWN": ("ScalarParameter", {"ParameterName": "Dawn", "DefaultValue": 0})},
        ShadingModel="MSM_Unlit", TwoSided=True, bIsSky=True)
    glow = {"ShadingModel": "MSM_Unlit", "BlendMode": "BLEND_Additive", "TwoSided": True}
    custom_material(ue, "M_Pulse", PULSE, {"WP": "WorldPosition", "N": "VertexNormalWS"}, **glow)
    custom_material(ue, "M_Corona", CORONA, {"WP": "WorldPosition", "CAM": "CameraPositionWS", "N": "VertexNormalWS", "T": "Time"}, **glow)

    tint = lambda *c: ("VectorParameter", {"ParameterName": "Color", "DefaultValue": dict(zip("rgba", (*c, 1)))})  # noqa: E731
    fade = lambda v: ("ScalarParameter", {"ParameterName": "Fade", "DefaultValue": v})  # noqa: E731
    custom_material(ue, "M_Glow", GLOW, {"WP": "WorldPosition", "CAM": "CameraPositionWS", "N": "VertexNormalWS",
                                         "COLOR": tint(1, .2, .1), "FADE": fade(3)}, **glow)
    custom_material(ue, "M_Fire", FIRE, {"WP": "WorldPosition", "CAM": "CameraPositionWS", "N": "VertexNormalWS", "T": "Time",
                                         "COLOR": tint(1, .3, .05), "FADE": fade(6)}, **{**glow, "TwoSided": False})
    custom_material(ue, "M_Scorch", SCORCH, {"WP": "WorldPosition", "N": "VertexNormalWS", "T": "Time",
                                             "COLOR": tint(2.4, 1.7, .02), "FADE": fade(0),
                                             "CENTER": ("VectorParameter", {"ParameterName": "Center"}),
                                             "RADIUS": ("ScalarParameter", {"ParameterName": "Radius", "DefaultValue": 620})}, **glow)
    custom_material(ue, "M_Mark", MARK, {"WP": "WorldPosition", "OBJ": "ObjectPositionWS", "N": "VertexNormalWS", "T": "Time",
                                         "COLOR": tint(6, .25, .05), "FADE": fade(0),
                                         "RADIUS": ("ScalarParameter", {"ParameterName": "Radius", "DefaultValue": 380})}, **glow)
    if not ue.exists("M_Edge"):
        mat = ue.call(MAT + "CreateMaterial", folderPath=ROOT, assetName="M_Edge")
        ue.props(mat, MaterialDomain="MD_UI")
        ue.props(mat, BlendMode="BLEND_Translucent")
        node = expression(ue, mat, "Custom", Code=EDGE.strip(), OutputType="CMOT_Float3", Inputs=[])
        ue.props(node, Inputs=[{"InputName": "UV"}])
        link(ue, expression(ue, mat, "TextureCoordinate"), node, "UV")
        color = expression(ue, mat, "VertexColor")
        alpha, one = expression(ue, mat, "Multiply"), expression(ue, mat, "ComponentMask", R=True, G=False, B=False, A=False)
        link(ue, node, one)
        link(ue, one, alpha, "A")
        link(ue, color, alpha, "B", "A")
        output(ue, color, "MP_EmissiveColor")
        output(ue, alpha, "MP_Opacity")
        ue.call(MAT + "Recompile", materialOrFunction=mat)
        ue.save("M_Edge")


V3_SOUNDS = ("S_Ready", "S_Ultra", "S_Charge", "S_Laser", "S_Missile", "S_Blast", "S_Beep", "S_Power", "S_Dodge", "S_Alarm", "S_Kill")
LOOPS = ("S_Music", "S_Title", "S_High", "S_Boss", "S_Rage", "S_Dawn")


def import_sounds(ue):
    folder = Path(__file__).resolve().parent.parent / "out" / "wav"
    if all(ue.exists(n) for n in ("S_Music", "S_Shoot", "S_Bolt", "S_Title", "S_Click", *V3_SOUNDS)):
        return
    for name, path in sounds.make_all(folder).items():
        if ue.exists(name):
            continue
        ue.call("EditorToolset.SoundWaveToolset.ImportFile", folderPath=ROOT, assetName=name,
                sourceFile=str(path), bReplaceExisting=True, bSave=False)
        if name in LOOPS:
            ue.props(asset(name), bLooping=True)
        ue.save(name)


def shells(ue):
    """外形和变量。逻辑在 graphs.py。"""
    actor = cls("Engine.Actor")
    for name, parent in {
        "BP_Shard": actor, "BP_Tracer": actor, "BP_Shock": actor, "BP_Bolt": actor,
        "BP_Pickup": actor, "BP_Drone": actor,
        "BP_NeonPlayer": ref("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter.BP_FirstPersonCharacter_C"),
        "BP_NeonController": cls("Engine.PlayerController"),
        "BP_NeonGame": cls("Engine.GameModeBase"),
    }.items():
        ue.blueprint(name, parent)

    ue.mesh("BP_Shard", "Cube", "Cube", (13, 13, 13), "MI_White")
    ue.variables("BP_Shard", Vel="Vector", Age="Float", Size=("Float", 1.0))
    ue.functions("BP_Shard", Launch="(Mat :type \"MaterialInterface Object Reference\") (Speed :type Float)")
    ue.mesh("BP_Tracer", "Beam", "Cube", (100, 100, 100), "MI_Cyan")
    ue.mesh("BP_Shock", "Wave", "Sphere", (100, 100, 100), "M_Shock")
    ue.variables("BP_Shock", Age="Float")

    overlap = {"BodyInstance.CollisionProfileName": "OverlapAllDynamic"}
    ue.component("BP_Bolt", "Body", "Engine.SphereComponent", SphereRadius=26, **overlap)
    ue.mesh("BP_Bolt", "Orb", "Sphere", (34, 34, 34), "MI_Purple")
    ue.component("BP_Bolt", "Move", "Engine.ProjectileMovementComponent",
                 InitialSpeed=1250, MaxSpeed=1250, ProjectileGravityScale=0)
    ue.mesh("BP_Pickup", "Cross1", "Cube", (46, 14, 14), "MI_Green")
    ue.mesh("BP_Pickup", "Cross2", "Cube", (14, 14, 46), "MI_Green")
    ue.variables("BP_Pickup", Age="Float")

    ue.component("BP_Drone", "Body", "Engine.SphereComponent", SphereRadius=58, **overlap)
    ue.mesh("BP_Drone", "Shell", "Sphere", (86, 86, 70), "M_Dark")
    ue.mesh("BP_Drone", "Eye", "Sphere", (34, 44, 26), "MI_Red", loc=(32, 0, 4))
    ue.mesh("BP_Drone", "Ring", "Cylinder", (124, 124, 5), "MI_Red")
    ue.mesh("BP_Drone", "FinL", "Cube", (50, 6, 34), "M_Dark", loc=(-22, -52, 12))
    ue.mesh("BP_Drone", "FinR", "Cube", (50, 6, 34), "M_Dark", loc=(-22, 52, 12))
    ue.variables("BP_Drone", Kind="Integer", HP="Float", Speed="Float", Points="Integer", Vel="Vector",
                 Seed="Float", Cool="Float", Flash="Float", Gone="Boolean")
    ue.functions("BP_Drone", Setup="(NewKind :type Integer) (Wave :type Integer)")

    ue.component("BP_NeonPlayer", "Gun", "Engine.SceneComponent")
    for name, size, loc, mat in (
            ("GunBody", (34, 6, 9), (0, 0, 0), "M_Dark"), ("GunGrip", (7, 5, 14), (-11, 0, -9), "M_Dark"),
            ("GunBarrel", (26, 3, 3), (28, 0, 1.5), "M_Dark"), ("GunGlow", (30, 1.5, 1.6), (4, 0, 5.4), "MI_Cyan"),
            ("GunMuzzle", (3, 4.4, 4.4), (41, 0, 1.5), "MI_Cyan")):
        ue.mesh("BP_NeonPlayer", name, "Cube", size, mat, loc=loc, parent="Gun")
    ue.variables("BP_NeonPlayer", Health=("Float", 100), Heat="Float", Overheated="Boolean", FireCD="Float",
                 Firing="Boolean", Charge="Float", DashCD="Float", Invuln="Float", HurtFlash="Float",
                 HitMark="Float", Recoil="Float", Dead="Boolean", Shots="Integer", Hits="Integer",
                 Cam="CameraComponent Object Reference")
    ue.functions("BP_NeonPlayer", Fire="", Dash="", Nova="", Revive="",
                 Reward="(Kind :type Integer)", Heal="(Amount :type Float)")

    ue.variables("BP_NeonGame", State="Integer", Wave="Integer", Score="Integer", Best="Integer",
                 Combo=("Integer", 1), ComboT="Float", ToSpawn="Integer", Alive="Integer", SpawnT="Float",
                 Timer=("Float", 3), Kills="Integer", Message="String", MsgT="Float", SlowT="Float")
    ue.functions("BP_NeonGame", Announce="(Words :type String) (Seconds :type Float)",
                 Burst="(Where :type \"Vector Structure\") (Mat :type \"MaterialInterface Object Reference\") (Count :type Integer) (Speed :type Float)",
                 DroneKilled="(Where :type \"Vector Structure\") (Points :type Integer) (Kind :type Integer)",
                 PlayerDied="", Restart="", SpawnDrone="", SlowMo="(Seconds :type Float)")
    story_shells(ue)
    arsenal_shells(ue)
    for name in ("WBP_NeonHud", "WBP_NeonMenu"):
        if not ue.exists(name):
            ue.call(UMG + "CreateWidgetBlueprint", folderPath=ROOT, assetName=name, parentClass=cls("UMG.UserWidget"))


def story_shells(ue):
    """首领、地面震荡波、存档,以及剧情流程需要的变量。"""
    ue.blueprint("BP_NeonSave", cls("Engine.SaveGame"))
    ue.variables("BP_NeonSave", Clears="Integer", BestTime="Float", BestBoss="Float", BestScore="Integer",
                 BestRank=("Integer", -1), TopLoop="Integer", H1="String", H2="String", H3="String", H4="String", H5="String",
                 Volume=("Float", 0.8), Sens=("Float", 1.0))
    ue.blueprint("BP_Pulse", cls("Engine.Actor"))
    ue.mesh("BP_Pulse", "Ring", "Cylinder", (100, 100, 80), "M_Pulse", loc=(0, 0, 40))
    ue.variables("BP_Pulse", Radius=("Float", 200), Done="Boolean")

    ue.blueprint("BP_Boss", cls("Engine.Actor"))
    overlap = {"BodyInstance.CollisionProfileName": "OverlapAllDynamic"}
    ue.component("BP_Boss", "Body", "Engine.SphereComponent", SphereRadius=250, **overlap)
    ue.component("BP_Boss", "Weak", "Engine.SphereComponent", parent="Body", SphereRadius=95,
                 RelativeLocation={"x": 215, "y": 0, "z": 0}, ComponentTags=["Weak"], **overlap)
    ue.mesh("BP_Boss", "Shell", "Sphere", (500, 500, 500), "M_Dark")
    ue.mesh("BP_Boss", "Corona", "Sphere", (720, 720, 720), "M_Corona")
    ue.mesh("BP_Boss", "Eye", "Sphere", (150, 170, 170), "MI_Orange", loc=(205, 0, 0))
    ue.mesh("BP_Boss", "Lid", "Cylinder", (230, 230, 40), "M_Dark", loc=(205, 0, 0), rot=(90, 0, 0))
    ue.component("BP_Boss", "SpinA", "Engine.SceneComponent", parent="Body")
    ue.component("BP_Boss", "SpinB", "Engine.SceneComponent", parent="Body")
    import math
    for i in range(6):
        a = math.radians(60 * i)
        ue.mesh("BP_Boss", f"ArmA{i}", "Cube", (150, 26, 60), "M_Dark", loc=(430 * math.cos(a), 430 * math.sin(a), 0),
                rot=(0, 60 * i + 90, 0), parent="SpinA")
        ue.mesh("BP_Boss", f"LampA{i}", "Cube", (110, 30, 10), "MI_Orange", loc=(430 * math.cos(a), 430 * math.sin(a), 0),
                rot=(0, 60 * i + 90, 0), parent="SpinA")
    for i in range(4):
        a = math.radians(90 * i)
        ue.mesh("BP_Boss", f"SpikeB{i}", "Cone", (60, 60, 200), "MI_Red", loc=(0, 380 * math.cos(a), 380 * math.sin(a)),
                rot=(0, 0, 90 * i - 90), parent="SpinB")
    ue.variables("BP_Boss", HP=("Float", 6000), MaxHP=("Float", 6000), Phase=("Integer", 1), Mode="Integer", T=("Float", 4.0),
                 Cool="Float", Step="Integer", Age="Float", Flash="Float", Angle="Float", Tick2="Float")
    ue.functions("BP_Boss", Shoot="(Direction :type \"Vector Structure\")", Fan="(Count :type Integer) (Gap :type Float)",
                 RingShot="(Count :type Integer)", Stomp="", Summon="", Attack="", NextPhase="", Die="")

    ue.variables("BP_NeonPlayer", Sens=("Float", 1.0), Bot="Float", BotStuck="Float", BotGoal="Vector", BotDist="Float")
    ue.functions("BP_NeonPlayer", Autopilot="(Dt :type Float)")
    ue.variables("BP_NeonGame", Loop=("Integer", 1), RunTime="Float", BossTime="Float", Continues="Integer", Hurt="Float",
                 MaxCombo=("Integer", 1), WaveScore="Integer", Mood="Float", MoodGoal="Float", Dawn="Float", DawnGoal="Float",
                 MusicId=("Integer", -1), Music="AudioComponent Object Reference", Sky="MaterialInstanceDynamic Object Reference",
                 Moon="LightComponent Object Reference", MenuCam="CameraActor Object Reference",
                 Boss="/Game/NeonDrones/BP_Boss Object Reference", Save="/Game/NeonDrones/BP_NeonSave Object Reference",
                 Slot=("String", "NeonDrones"), DebugWave="Integer", Rank="Integer", Accuracy="Float", TimeBonus="Integer",
                 LogT="Float", NewTime="Boolean", NewBoss="Boolean", NewScore="Boolean", FireT="Float", WinT="Float")
    vec = "(Where :type \"Vector Structure\")"
    ue.functions("BP_NeonGame", SetMusic="(Id :type Integer)", AddScore="(Points :type Integer)", ClearField="",
                 SpawnKind=f"(Kind :type Integer) {vec}", Menu="(On :type Boolean)", ToTitle="", StartIntro="",
                 StartRun="(NewLoop :type Integer)", Continue="", NextWave="", BossDied="", Dawnbreak="", Finish="", ApplyPrefs="")
    ue.functions("BP_NeonController", MenuMode="(On :type Boolean)", TogglePause="", Confirm="")


def arsenal_shells(ue):
    """v0.3:爆闪、伤害数字、激光、天降导弹、安全圈,以及新怪、道具和手感用到的变量。"""
    vec, actor = "(Where :type \"Vector Structure\")", cls("Engine.Actor")
    for name in ("BP_Blast", "BP_Num", "BP_Laser", "BP_Strike", "BP_Doom"):
        ue.blueprint(name, actor)
    dmi = "MaterialInstanceDynamic Object Reference"
    ue.component("BP_Blast", "Base", "Engine.SceneComponent")
    ue.mesh("BP_Blast", "Ball", "Sphere", (100, 100, 100), "M_Fire")
    ue.mesh("BP_Blast", "Ring", "Sphere", (100, 100, 6), "M_Fire")
    ue.component("BP_Blast", "Lamp", "Engine.PointLightComponent", Mobility="Movable", Intensity=0, IntensityUnits="Candelas",
                 AttenuationRadius=1500, CastShadows=False)
    ue.variables("BP_Blast", Age="Float", Size=("Float", 1), Power="Float", Mat=dmi, Mat2=dmi)
    ue.functions("BP_Blast", Setup="(NewSize :type Float) (Kind :type Integer)")

    ue.component("BP_Num", "Label", "Engine.TextRenderComponent", HorizontalAlignment="EHTA_Center", WorldSize=30,
                 TextMaterial=ref("/Engine/EngineMaterials/UnlitText.UnlitText"))
    ue.variables("BP_Num", Age="Float", Side="Float")
    ue.functions("BP_Num", Setup="(Amount :type Integer) (Crit :type Boolean)")

    ue.component("BP_Laser", "Base", "Engine.SceneComponent")
    ue.mesh("BP_Laser", "Beam", "Cylinder", (100, 100, 100), "M_Glow", rot=(90, 0, 0), parent="Base")
    ue.variables("BP_Laser", Host="Actor Object Reference", Age="Float", Hold=("Float", 1.35), Off="Float", Damage=("Float", 38),
                 Dir="Vector", Fired="Boolean", Done="Boolean", Long=("Float", 100), Mat=dmi)

    ue.component("BP_Strike", "Base", "Engine.SceneComponent")
    ue.mesh("BP_Strike", "Mark", "Cylinder", (760, 760, 6), "M_Mark")
    ue.mesh("BP_Strike", "Column", "Cylinder", (26, 26, 4000), "M_Glow", loc=(0, 0, 2000))
    ue.mesh("BP_Strike", "Rocket", "Cone", (70, 70, 220), "M_Dark", loc=(0, 0, 6000), rot=(180, 0, 0))
    ue.mesh("BP_Strike", "Flame", "Sphere", (80, 80, 420), "M_Glow", loc=(0, 0, 6200))
    # 弹体外面一圈看不见的壳:让飞弹好打一点
    ue.mesh("BP_Strike", "Hull", "Sphere", (190, 190, 190), "M_Dark")
    ue.props(ue.components("BP_Strike")["Hull"], bVisible=False)
    ue.variables("BP_Strike", Origin="Vector", HP=("Float", 25), Spot="Vector")
    ue.variables("BP_Strike", Age="Float", Delay=("Float", 1.4), Radius=("Float", 380), Damage=("Float", 30), Whistle="Boolean", Mat=dmi)

    ue.component("BP_Doom", "Base", "Engine.SceneComponent")
    ue.mesh("BP_Doom", "Mark", "Cylinder", (840, 840, 6), "M_Mark", loc=(0, 0, 4))
    ue.mesh("BP_Doom", "Column", "Cylinder", (840, 840, 3000), "M_Glow", loc=(0, 0, 1500))
    ue.mesh("BP_Doom", "Field", "Cylinder", (7600, 7600, 4), "M_Scorch", loc=(0, 0, 2))
    ue.variables("BP_Doom", Mat3=dmi)
    ue.variables("BP_Doom", Age="Float", Hold=("Float", 5), Reach=("Float", 620), Mat=dmi, Mat2=dmi)
    ue.functions("BP_Doom", Setup="(Time :type Float) (Reach :type Float)")

    ue.variables("BP_Shock", Max=("Float", 34), Life=("Float", 0.45))
    ue.variables("BP_Pulse", Wait=("Float", 0.55), Max=("Float", 3000), Damage=("Float", 16), Live="Boolean")
    ue.variables("BP_Bolt", Damage=("Float", 10))
    ue.functions("BP_Bolt", Launch="(Size :type Float) (Dmg :type Float) (Speed :type Float)")
    ue.component("BP_Pickup", "Base", "Engine.SceneComponent")
    ue.mesh("BP_Pickup", "Gem", "Sphere", (44, 44, 44), "MI_Orange")
    ue.mesh("BP_Pickup", "Halo", "Cylinder", (96, 96, 5), "MI_Orange")
    ue.mesh("BP_Pickup", "Beam", "Cylinder", (16, 16, 900), "M_Glow", loc=(0, 0, 450))
    ue.variables("BP_Pickup", Kind="Integer")
    ue.functions("BP_Pickup", Setup="(NewKind :type Integer)")

    # 飞弹发射塔:底座加三根发射管
    for name, shape, size, mat, loc in (("Pylon", "Cylinder", (54, 54, 170), "M_Panel", (0, 0, -82)), ("TubeA", "Cylinder", (30, 30, 120), "MI_Red", (0, 0, 62)),
                                        ("TubeB", "Cylinder", (30, 30, 100), "MI_Red", (0, -52, 48)), ("TubeC", "Cylinder", (30, 30, 100), "MI_Red", (0, 52, 48))):
        ue.props(ue.mesh("BP_Drone", name, shape, size, mat, loc=loc), bVisible=False)
    ue.variables("BP_Drone", Fuse="Float", Busy="Float", Level="Integer")
    for name, shape, size, mat, loc, rot in (
            ("Horn", "Cylinder", (16, 16, 130), "MI_White", (90, 0, -8), (90, 0, 0)),
            ("RackL", "Cylinder", (34, 34, 90), "MI_Cyan", (0, -78, -18), (90, 0, 0)), ("RackR", "Cylinder", (34, 34, 90), "MI_Cyan", (0, 78, -18), (90, 0, 0)),
            ("SpikeU", "Cone", (30, 30, 60), "MI_Pink", (0, 0, 58), (0, 0, 0)), ("SpikeD", "Cone", (30, 30, 60), "MI_Pink", (0, 0, -58), (180, 0, 0))):
        ue.props(ue.mesh("BP_Drone", name, shape, size, mat, loc=loc, rot=rot), bVisible=False)

    # 成长:每突破一道防线升一级,见 graphs.py 的 ApplyTier
    ue.variables("BP_NeonPlayer", Tier="Integer", GunDmg=("Float", 10), DashMax=("Float", 1), Novas="Integer")
    ue.functions("BP_NeonPlayer", ApplyTier="", Gain="(Amount :type Float)")
    ue.variables("BP_NeonGame", Foes="Integer", CoreOn="Boolean", TowerN="Integer")
    ue.variables("BP_NeonGame", **{"From": "Vector"})
    ue.functions("BP_NeonGame", Upgrade="", Towers="(Count :type Integer)")
    ue.variables("BP_Boss", OrbAt=("Float", 0.96))
    ue.variables("BP_NeonPlayer", DashN=("Float", 2), DashT=("Float", -1), DashDir="Vector", Dodged="Boolean", DashEnd="Boolean", DashFrom="Vector", DashLen="Float", Trauma="Float", CamHome="Vector",
                 Roll="Float", BuffDmg="Float", BuffRate="Float", BuffEn="Float", ReadyOn="Boolean", ReadyT="Float", FlashT="Float",
                 KillMark="Float", Toast="String", ToastT="Float", Punch="Float", BotWish="Vector")
    ue.functions("BP_NeonPlayer", Shake="(Amount :type Float)", Power="(Kind :type Integer)", Say="(Words :type String)")
    ue.variables("BP_NeonGame", TimeScale=("Float", 1), Plan="String", PlanLen="Integer", Pity="Float", WarnText="String", WarnT="Float")
    ue.functions("BP_NeonGame", TimeWarp="(Scale :type Float) (Real :type Float)", Warn="(Words :type String) (Seconds :type Float)",
                 Boom=f"{vec} (Size :type Float) (Kind :type Integer)", Strikes="(Count :type Integer) (Spread :type Float)",
                 DropItem=f"{vec} (Kind :type Integer)")
    import tuning
    tuning.shells(ue)
    ue.variables("BP_Drone", Hide="Float")
    ue.functions("BP_NeonPlayer", Probe="(Step :type Integer)")
    ue.variables("BP_NeonPlayer", Calm="Float", SafeAt="Vector", SafeR="Float")
    ue.variables("BP_NeonGame", TrialT="Float", TrialBig="Boolean", TrialHurt="Float")
    ue.functions("BP_NeonGame", Trial="(Time :type Float) (Big :type Boolean)", Judge="", CalmOver="")
    ue.variables("BP_Boss", Safe="Vector", SafeD="Float")
    ue.functions("BP_Boss", Lasers="(Count :type Integer) (Gap :type Float)", BigShot="(Count :type Integer)", Doom="")


def build(ue):
    if not ue.call(AST + "Exists", path=ROOT):
        ue.call(AST + "CreateFolder", path=ROOT)
    for step in (import_sounds, materials, shells):
        step(ue)
        print("完成", step.__name__, flush=True)
