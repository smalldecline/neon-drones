# 霓虹无人机 · Neon Drones

![标题画面](docs/title.jpg)

用虚幻引擎 5.9 做的第一人称射击游戏:突破六道防线,击落吞掉太阳的 AI「日蚀」,把黎明带回来。

*A neon first-person wave shooter made with Unreal Engine 5.9. Built by Claude Code driving the Unreal Editor over MCP, directed and playtested by a human. The game and docs are in Chinese.*

游戏的蓝图、材质、音乐音效、界面和关卡都由 `Harness/` 里的 Python 脚本生成:Claude Code 通过 MCP 操作虚幻编辑器,搭建、试玩、截图检查、调数值、打包;人负责提想法和试玩验收。

## 直接玩

到 [Releases](https://github.com/smalldecline/neon-drones/releases/latest) 下载 Windows 版 zip,**先整个解压**,再双击“启动游戏.bat”。

**双击没反应或被拦截?** 右键“启动游戏.bat”→“以管理员身份运行”。

游戏没有数字签名,Windows 可能弹出安全提示。只从本仓库的 Releases 下载;不放心的话,可以按下面的步骤自己打包。

| 操作 | 按键 |
|---|---|
| 移动 / 跳跃 / 视角 | WASD / 空格 / 鼠标 |
| 射击 | 左键 |
| 冲刺 | Shift,可配合方向键 |
| 冲击波 | 右键 |
| 暂停 | P 或 Esc |
| 被击落后续关 | R |

![首领战](docs/shot1.jpg)
![湮灭:箭头指向安全区](docs/shot3.jpg)
![弹幕](docs/shot2.jpg)

## 在编辑器里打开

需要 Windows、虚幻引擎 5.9(安装时带上模板)和 Python 3.10 以上。

```
git clone https://github.com/smalldecline/neon-drones.git
cd neon-drones
python setup.py
```

游戏用到了引擎自带第一人称模板里的角色、输入和弹跳板。这些素材归 Epic Games 所有,不在本仓库里,`setup.py` 会从你自己安装的引擎中复制。然后打开 `NeonDrones.uproject`,点“播放”。

自己打包:`python Harness/package.py Shipping`,再用 `python Harness/make_zip.py` 压缩。引擎不在默认位置时,先设置环境变量 `UE_ROOT`。

## 改游戏

- 调数值最简单:试玩时暂停,点“开发者面板”,改动立即生效。
- 脚本怎么用、设计原则和测试方法见 [Harness/neon/README.md](Harness/neon/README.md)。脚本需要编辑器开着,并在 `http://127.0.0.1:8000/mcp` 提供 MCP 服务。

## 许可

本仓库中的代码和原创资产使用 [MIT 许可证](LICENSE)。虚幻引擎及其模板素材不在此许可范围内,受 [Epic Games 的许可协议](https://www.unrealengine.com/eula)约束。

Neon Drones uses Unreal® Engine. Unreal® is a trademark or registered trademark of Epic Games, Inc. in the United States of America and elsewhere. Unreal® Engine, Copyright 1998 – 2026, Epic Games, Inc. All rights reserved.
