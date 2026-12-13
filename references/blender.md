# Blender 建模、渲染与合成

## 哪一环用 Blender

- 对需要反复调整的生物形态，先按结构参考定连接点、分枝角和厚度。用原生曲线控制路径和半径，用网格或雕刻修局部，用几何节点实例化重复结构。保留可改参数和未应用修改器的版本。用不同视角核对接点，防止正面碰巧对齐。
- 已有可靠网格时，直接试灯光和材质。例如 Sculta 做精确器件、Python 提取等值面，Blender 接手布光、体积或合成。物理量映射、顶点色、材质分组和单位要在导入后核对。拿到原生 `.blend` 时在项目副本中保留原相机、节点、外部文件和色彩管理。
- 反射、透明介质或软阴影是关键时可试 Cycles。若实时效果已足够，可用 EEVEE 或其他路线。换引擎时复核实际出图。只有主图够接近且另机位结构合理，才沿用方案。

## 预览和正式渲染

遵循[预览与定稿](rendering.md#预览与定稿)。先在项目副本里复用已经加载的场景。查看布局、粗略遮挡可以用视口或 EEVEE，检查反射、折射和体积要用能表现这些效果的设置。按目标像素密度试一块最难的区域，别裁掉照到主体或出现在反射里的物体。显存足够时可试整帧，显存紧张时保留分块。

下方模板的 `--preview` 只在新目录写 `preview.png`，默认 480 × 640、每像素 8 次采样，跳过第二机位、GLB 与工程导出。`--device auto` 探测到 OptiX 时启用 GPU，未探测到就用 CPU。可显式指定 `cpu` 或 `optix`，查看日志确认实际设备。其他 GPU 后端可按项目配置选择。

完整导出时移除 `--preview`，明确设置目标尺寸和采样。为兼容既有用法，模板完整模式默认 CPU、12 次采样，仅供测试。可显式选 `--device auto`。按高光、透射、纹理和暗部噪声决定定稿参数，检查另机位与可编辑工程，不受十秒限制。

## 运行可编辑样例

[场景模板](../assets/blender_scene.py) 用可编辑三叶结曲线和铜色球测试穿插、轮廓及反光，尺寸为示意。模板仅用于全新的后台进程，会初始化空场景。已有项目应单独编写加载或渲染脚本，切勿在交互会话里清空用户场景。

以下 PowerShell 示例从技能根目录运行。桌面程序与独立 bpy 模块任选其一，先确认版本与 Cycles 支持。

在工作目录中执行，修改前先把模板复制为项目文件。以下命令分别演示独立建模和复用既有 GLB。每次指定新的输出目录，避免覆盖上次结果。

```powershell
$bp = 'python'
$src = './assets/blender_scene.py'
& $bp -B -c "import bpy; print(bpy.app.version_string, bpy.app.build_options.cycles)"
& $bp -B $src --output './out/loop' --width 480 --height 640 --spp 12
& $bp -B $src --model './array.glb' --view top --output './out/array' --width 480 --height 640 --spp 12
```

使用已验证的 Blender 桌面入口时也可以独立启动后台进程，脚本参数放在 `--` 之后。

```powershell
$coverBlender = 'blender'
$src = './assets/blender_scene.py'
& $coverBlender --background --factory-startup --python-exit-code 1 --python $src -- --preview --output './out/loop-proof'
& $coverBlender --background --factory-startup --python-exit-code 1 --python $src -- --device auto --width 960 --height 1280 --spp 96 --output './out/loop-cli'
```

## 从试样到封面

1. 自建时替换 `build_subject()`，保留对象名称和可编辑数据。导入时 `--model` 读取独立 GLB 并另设相机和灯光，`--view top` 沿负 Z 方向看平面阵列。模板按网格或曲线包围盒估算画幅。体积、实例或偏离中心的主体需要另定焦点与范围。
2. 按原刊设宽高、取景和主光。模板的 `studio()` 用正交相机和面积光起步，`Cover` 拍主图，`Detail` 转机位。透视、景深、发光合成和特殊材质按题材另设。调整机位时保持灯光和世界空间不变。
3. 十六进制配色转为线性 RGB 后再写入着色节点。GLB 导入器已处理标准材质的颜色，避免重复转换。模板采用 AgX，按色标还原数据时用已知色块核对显示输出，勿把曝光差异误判为原始数据变化。
4. 核对 `cover.png`、`detail.png` 和重新打开的 `scene.blend`。自建示例另导出 `model.glb`，导入模式保留原 GLB。若在导入后修改了模型，按需另存新 GLB，回读核对数量、尺度、法线、透明度与颜色。相同网格可以有多个实例，按实际出现的对象计数。坐标可能已写进顶点，用 `obj.matrix_world @ vertex.co` 检查世界空间的位置和朝向。复杂节点、毛发、体积和合成应随原生工程交付，保存或注明外部依赖。
5. 复刻按[同框对照](fidelity.md)检查全幅和关键局部。光泽、半透明或投影有差异时先读[光影与材质](lighting.md)。若已有方案更接近刊面，保留更好的版本。

[Blender Python 模块](https://docs.blender.org/api/main/info_advanced_blender_as_bpy.html) · [渲染功能](https://www.blender.org/features/rendering/)
