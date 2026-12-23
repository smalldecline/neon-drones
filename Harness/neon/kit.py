"""搭建用的小工具:创建资产、组件、变量,写蓝图。重复运行是安全的。"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ue_client import ToolError, Unreal, ref  # noqa: E402

ROOT = "/Game/NeonDrones"
APP = "EditorToolset.EditorAppToolset."
LVL = "EditorToolset.LevelToolset."
ACT = "EditorToolset.ActorToolset."
AST = "EditorToolset.AssetToolset."
OBJ = "EditorToolset.ObjectToolset."
MAT = "EditorToolset.MaterialToolset."
MI = "EditorToolset.MaterialInstanceToolset."
BP = "BlueprintToolsets.BlueprintToolset."
DSL = "BlueprintToolsets.BlueprintDslToolset."
UMG = "UMGEditor.WidgetBlueprintEditorSubsystem."


def cls(name):
    return ref(f"/Script/{name}")


def asset(name, folder=ROOT):
    return ref(f"{folder}/{name}.{name}")


def bp_class(name):
    return ref(f"{ROOT}/{name}.{name}_C")


def xform(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return {"translation": dict(zip("xyz", loc)),
            "rotation": dict(zip(("pitch", "yaw", "roll"), rot)),
            "scale3D": dict(zip("xyz", scale))}


def _close(text, start):
    """text[start] 是左括号,返回配对右括号的位置;跳过字符串和注释。"""
    depth, i = 0, start
    while i < len(text):
        c = text[i]
        if c == '"':
            i += 1
            while text[i] != '"':
                i += 2 if text[i] == "\\" else 1
        elif c == ";":
            i = text.index("\n", i)
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise ValueError("括号不配对:" + text[start:start + 120])


def unique_casts(text):
    """给每个 cast 的结果单独起名。同一段逻辑里重名时,引擎会错用第一个的结果。"""
    count, at = 0, len(text)
    while True:  # 从里到外处理,内层的名字先换掉
        at = text.rfind("(cast `", 0, at)
        if at < 0:
            return text
        end = _close(text, at) + 1
        path = text[at + 7:text.index("`", at + 7)]
        short = path.rsplit("/", 1)[-1]
        name = {"BP_NeonGame": "_asbp_neon_game", "BP_NeonPlayer": "_asbp_neon_player", "BP_NeonSave": "_asbp_neon_save", "BP_NeonTune": "_asbp_neon_tune",
                "BP_NeonController": "_asbp_neon_controller", "StaticMeshComponent": "_asstatic_mesh_component",
                "LightComponent": "_aslight_component"}.get(short)
        then = text.find("(:`then`", at, end)
        if then < 0:
            continue
        count += 1
        stop = _close(text, then)
        body, rest = text[then + 8:stop], text[stop + 1:end - 1]
        if "(:`CastFailed`" in rest:
            fail = rest.index("(:`CastFailed`")
            body += f" (else {rest[fail + 14:_close(rest, fail)]})"
        if name:
            body = re.sub(rf"{name}\b", f"_cast{count}", body)
        text = (text[:at] + f"(bind (_cast{count} _ok{count}) {text[at:then].rstrip()} :!pure true))\n(if _ok{count} {body})" + text[end:])


class Kit(Unreal):
    def exists(self, name):
        return self.call(AST + "Exists", path=f"{ROOT}/{name}")

    def props(self, target, **values):
        self.call(OBJ + "SetProperties", instance=target, values=json.dumps(values))

    def get(self, target, *names):
        return json.loads(self.call(OBJ + "GetProperties", instance=target, properties=list(names)))

    def blueprint(self, name, parent):
        if not self.exists(name):
            self.call(BP + "Create", folderPath=ROOT, assetName=name, assetType=parent)
        return asset(name)

    def cdo(self, name):
        return self.call(BP + "GetDefaultObject", blueprint=asset(name))

    def components(self, name):
        found = {}
        for c in self.call(ACT + "GetComponents", actor=self.cdo(name)):
            found[c["refPath"].split(":")[-1].replace("_GEN_VARIABLE", "")] = c
        return found

    def component(self, bp, name, klass, parent=None, **props):
        have = self.components(bp)
        comp = have.get(name) or self.call(
            ACT + "AddComponent", owner=self.cdo(bp), componentType=cls(klass), name=name)
        if parent and name not in have:
            self.call(ACT + "SetParentComponent", component=comp, parent=self.components(bp)[parent])
        if props:
            self.props(comp, **props)
        return comp

    def mesh(self, bp, name, shape, size, material, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, collide=False):
        """基础形状组件;size 的单位是厘米。"""
        t = xform(loc, rot, [s / 100 for s in size])
        extra = {} if collide else {"bUseDefaultCollision": False, "BodyInstance.CollisionProfileName": "NoCollision",
                                    "BodyInstance.CollisionEnabled": "NoCollision"}
        return self.component(
            bp, name, "Engine.StaticMeshComponent", parent,
            StaticMesh=ref(f"/Engine/BasicShapes/{shape}.{shape}"), OverrideMaterials=[asset(material)],
            RelativeLocation=t["translation"], RelativeRotation=t["rotation"], RelativeScale3D=t["scale3D"],
            **extra)

    def variables(self, bp, **types):
        """名字=类型 或 名字=(类型, 默认值)。"""
        have = {v["name"] for v in self.call(BP + "ListVariables", blueprint=asset(bp))}
        for name, spec in types.items():
            if name in have:
                continue
            kind, default = spec if isinstance(spec, tuple) else (spec, None)
            options = {} if default is None else {"defaultValue": str(default)}
            self.call(BP + "AddVariable", blueprint=asset(bp), variableName=name, typeName=kind, options=options)

    def functions(self, bp, **signatures):
        """先建好函数签名,别的蓝图才能调用。"""
        have = {g["refPath"].split(":")[-1] for g in self.call(BP + "ListGraphs", blueprint=asset(bp))}
        for name, params in signatures.items():
            if name in have:  # 已有的函数不能重写签名,否则会清空函数体
                continue
            self.call(BP + "AddFunctionGraph", blueprint=asset(bp), graphName=name)
            if params:
                self.graph(bp, f"(fn `{name}` (params {params}))")

    def graph(self, bp, dsl):
        reply = self.call(DSL + "Write", assetPath=asset(bp)["refPath"], dsl=unique_casts(dsl))
        return [w for w in reply.get("warnings", []) if "was kept" not in w and "it was kept" not in w and "label statement runs" not in w]

    def compile(self, bp):
        problems = self.call(BP + "CompileBlueprint", blueprint=asset(bp))
        if problems:
            raise ToolError(f"{bp} 编译有问题:{problems}")

    def save(self, *names):
        for name in names:
            self.call(AST + "SaveAsset", assetPath=f"{ROOT}/{name}")
