"""第三步:竞技场。所有物体名字以 ND_ 开头,重建时只清理这些。"""
from kit import ACT, LVL, ROOT, asset, bp_class, cls, ref, xform

LEVEL = f"{ROOT}/L_NeonArena"
HALF, WALL = 2700, 800
JUMP_PAD = "/Game/LevelPrototyping/Interactable/JumpPad/BP_JumpPad"


class Arena:
    def __init__(self, ue):
        self.ue, self.count = ue, 0

    def add(self, what, name, loc, rot=(0, 0, 0), scale=(1, 1, 1), part=None, **props):
        """what 是引擎类名或资产路径;props 设到 part 指定的组件上(没有就设到物体上)。"""
        spot = xform(loc, rot, scale)
        if what.startswith("/"):
            actor = self.ue.call(LVL + "AddToSceneFromAsset", assetPath=what, name=f"ND_{name}", xform=spot)
        else:
            actor = self.ue.call(LVL + "AddToSceneFromClass", actorType=cls(what), name=f"ND_{name}", xform=spot)
        self.count += 1
        if props:
            target = actor
            if part:
                target = self.ue.call(ACT + "GetComponents", actor=actor, componentType=cls(part))[0]
            self.ue.props(target, **props)
        return actor

    def block(self, name, loc, size, mat="M_Panel", rot=(0, 0, 0), shape="Cube", solid=True):
        extra = {} if solid else {"bUseDefaultCollision": False, "BodyInstance.CollisionProfileName": "NoCollision",
                                  "BodyInstance.CollisionEnabled": "NoCollision", "CastShadow": False}
        self.add(f"/Engine/BasicShapes/{shape}", name, loc, rot, [s / 100 for s in size],
                 "Engine.StaticMeshComponent", OverrideMaterials=[asset(mat)], **extra)

    def cover(self, name, x, y, size, trim, yaw=0):
        """掩体:暗色方块,顶上压一片发光板。"""
        w, d, h = size
        self.block(name, (x, y, h / 2), size, rot=(0, yaw, 0))
        self.block(name + "_Trim", (x, y, h + 2), (w + 8, d + 8, 5), trim, rot=(0, yaw, 0), solid=False)
        self.block(name + "_Cap", (x, y, h + 3), (w - 6, d - 6, 6), rot=(0, yaw, 0))


def build(ue):
    if ue.exists("L_NeonArena"):
        if ue.call(LVL + "GetCurrentLevel").split(".")[0] != LEVEL:
            ue.call(LVL + "LoadLevel", levelPath=LEVEL)
        for actor in ue.call(LVL + "FindActors", filter={"name": "ND_"}):
            ue.call(LVL + "RemoveFromScene", actor=ref(actor["actorPath"]))
    else:
        ue.call(LVL + "CreateLevel", levelPath=LEVEL)
    a = Arena(ue)

    a.block("Floor", (0, 0, -50), (2 * HALF, 2 * HALF, 100), "M_Grid")
    a.block("SkyDome", (0, 0, 0), (60000, 60000, 60000), "M_StorySky", shape="Sphere", solid=False)
    sky = ue.call(LVL + "FindActors", filter={"name": "ND_SkyDome"})[0]
    ue.props(ref(sky["actorPath"]), Tags=["Sky"])
    for name, x, y, w, d, mat in (("E", 1, 0, 60, 2 * HALF, "MI_Pink"), ("W", -1, 0, 60, 2 * HALF, "MI_Cyan"),
                                  ("N", 0, 1, 2 * HALF, 60, "MI_Purple"), ("S", 0, -1, 2 * HALF, 60, "MI_Purple")):
        px, py = x * HALF, y * HALF
        a.block(f"Wall{name}", (px, py, 150), (w, d, 300))
        for i, z in enumerate((40, 296)):
            a.block(f"Wall{name}_Line{i}", (px - x * 31, py - y * 31, z), (max(4, w - 56), max(4, d - 56), 8), mat, solid=False)
        # 看不见的高墙,防止冲刺飞出场外
        a.add("/Engine/BasicShapes/Cube", f"Wall{name}_Air", (px, py, 300 + WALL), (0, 0, 0),
              (w / 100, d / 100, 2 * WALL / 100), "Engine.StaticMeshComponent", bVisible=False, bHiddenInGame=True, CastShadow=False)

    # 中央高台:两侧弹跳板可以上去
    a.cover("Core", 0, 0, (620, 620, 240), "MI_Pink")
    a.block("CorePillar", (0, 0, 420), (90, 90, 360))
    a.block("CoreHalo", (0, 0, 560), (300, 300, 10), "MI_Pink", shape="Cylinder", solid=False)
    for i, (x, y) in enumerate(((560, 0), (-560, 0))):
        a.add(JUMP_PAD, f"Pad{i}", (x, y, 0), Velocity={"x": 0, "y": 0, "z": 1050})
    for i, (x, y, yaw) in enumerate(((1250, 500, 0), (1250, -500, 0), (-1250, 500, 0), (-1250, -500, 0),
                                     (500, 1250, 90), (-500, 1250, 90), (650, -1350, 90), (-650, -1350, 90))):
        a.cover(f"Cover{i}", x, y, (90, 340, 150), "MI_Cyan", yaw)
    for i, (x, y) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        a.cover(f"Deck{i}", x * 1950, y * 1950, (640, 640, 210), "MI_Orange")
        a.block(f"Ramp{i}", (x * 1950, y * 1330, 98), (260, 660, 20), rot=(0, 0, -y * 18))

    a.add("Engine.PlayerStart", "Start", (0, -900, 110), (0, 90, 0))
    moon = a.add("Engine.DirectionalLight", "Moon", (0, 0, 900), (-50, 200, 0), (1, 1, 1), "Engine.DirectionalLightComponent",
          Mobility="Movable", Intensity=2.2, LightColor={"r": 120, "g": 130, "b": 255, "a": 255})
    ue.props(moon, Tags=["Moon"])
    a.add("Engine.SkyLight", "Fill", (0, 0, 600), part="Engine.SkyLightComponent", Mobility="Movable",
          bRealTimeCapture=True, Intensity=2.5)
    for i, (x, y, color) in enumerate(((1950, 1950, (255, 90, 20)), (-1950, 1950, (255, 90, 20)), (1950, -1950, (255, 90, 20)),
                                       (-1950, -1950, (255, 90, 20)), (0, 0, (255, 20, 120)))):
        a.add("Engine.PointLight", f"Glow{i}", (x, y, 620), part="Engine.PointLightComponent", Mobility="Movable",
              Intensity=60, IntensityUnits="Candelas", AttenuationRadius=1700, CastShadows=False,
              LightColor=dict(zip("rgba", (*color, 255))))
    a.add("Engine.PostProcessVolume", "Look", (0, 0, 0), bUnbound=True, Settings={
        "bOverride_AutoExposureMinBrightness": True, "AutoExposureMinBrightness": 1.0,
        "bOverride_AutoExposureMaxBrightness": True, "AutoExposureMaxBrightness": 1.0,
        "bOverride_BloomIntensity": True, "BloomIntensity": 0.9,
        "bOverride_VignetteIntensity": True, "VignetteIntensity": 0.55,
        "bOverride_MotionBlurAmount": True, "MotionBlurAmount": 0.15})
    settings = ue.call(LVL + "FindActors", filter={"actorType": cls("Engine.WorldSettings")})[0]
    ue.props(ref(settings["actorPath"]), DefaultGameMode=bp_class("BP_NeonGame"))
    ue.call(LVL + "SaveCurrentLevel")
    print(f"完成 level:{a.count} 个物体", flush=True)
