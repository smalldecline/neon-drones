"""搭建整个游戏:python Harness/neon/build.py [assets] [graphs] [hud] [menu] [level]

重复运行会把蓝图逻辑和关卡布置重写成脚本里的样子;在编辑器里手改过的内容请先提交。
"""
import sys

import assets
from kit import APP, Kit

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with Kit() as ue:
        if ue.call(APP + "IsPIERunning"):
            sys.exit("游戏正在运行,请先停止。")
        steps = sys.argv[1:] or ["assets", "graphs", "hud", "menu", "level"]
        if "assets" in steps:
            assets.build(ue)
        if "graphs" in steps:
            import graphs
            graphs.build(ue)
        if "hud" in steps:
            import hud
            hud.build(ue)
        if "menu" in steps:
            import menu
            menu.build(ue)
        if "level" in steps:
            import level
            level.build(ue)
