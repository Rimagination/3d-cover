# Sculta 实体建模

当参考资料能约束孔距、壁厚、截面、倒角或装配关系时，优先试 Sculta。仅需参数化模型、结构图和预览时，单用 Sculta 即可。需要还原地幔柱等值面等数值场时，先从原数据提取几何，避免以外观相近的实体代替测量或模拟结果。

## 从参考到可编辑模型

1. 按[复刻与数据核验](fidelity.md)找尺寸图、剖面和材质近照。逐项标明实测、图上估算或示意。先定单位、原点、向上轴和基准面，再写尺寸变量。改变孔距或层厚后，阵列中心和相邻层的高度应随之更新。
2. 将底座、功能层、连接件按后续修改和展示需要命名。按实体轮廓建基体，用贯穿目标厚度的刀具体做布尔差，检查孔底和薄壁。隐藏的中间构件用下划线开头。开孔、倒角和重复特征先试一组，再扩成阵列。
3. 同时保留可重建的 `.sculta` 源码和分件 GLB。回到源码修改实体参数。GLB 供查看、网格编辑与后续渲染使用。需要交互修改已有 Sculta 会话时，先检查场景和构件名，只改目标构件。独立试样可用下列命令行流程。

## 只用 Sculta

本机用 Sculta 0.4.6 验证。先用 `sculta --version` 核实环境，按需用 `sculta spec` 查语法。在技能根目录复制[微孔阵列模板](../assets/aperture_array.sculta)，在副本上改参数。示例的尺寸、配色与材质均为示意。

    $skill = (Get-Location).Path
    $coverPython = 'python'
    Copy-Item -LiteralPath "$skill/assets/aperture_array.sculta" -Destination ./aperture_array.sculta
    sculta eval --scene --strict --out ./array.glb --render ./check.png --view iso --size 960 --json ./aperture_array.sculta
    sculta render --scene --view top --size 720 --out ./array-top.png ./aperture_array.sculta
    sculta draw --scene --out ./array.svg ./aperture_array.sculta
    sculta lint --strict --profile mechanical --json ./aperture_array.sculta
    sculta inspect --json ./array.glb

- 多构件用 `--scene`，避免仅导出最后操作的构件。检查 `eval` 返回的各构件名称、尺寸、闭合性、边界边和非流形边。再回读 GLB 检查整件，并用能查看分组的工具核对材质、轴向和层次。Sculta 源码以毫米建模、Z 向上，本例 GLB 以米存储、Y 向上。
- 默认 `n = 5`，底框宽 8.67 mm，孔板为 6.37 × 6.37 × 0.45 mm，孔径 0.68 mm，孔距 1.15 mm。应有底框、孔板和孔口环三组。俯视核对 25 孔，斜视或分层剖切核对贯通性。将 `n` 改为 3 后应有 9 孔且阵列仍居中。
- 读取 `lint` 的 `findings`。本例 `rims` 将互不相连的 25 个环放在同一组，会报告 `FLOATING_SHELL`。已核对每个环的底面与孔板顶面同高。新场景逐项检查悬空、穿插或意外重合，需单独移动时分别命名。几何检查无法证明尺寸来源、物性或可制造性。

## 需要交互或精渲染时再接下游

**Blender 接手布光或合成。** 用 [Blender 模板](blender.md) 的 `--model` 读取原生 GLB。核对阵列数量、比例、孔位和材质，再搭灯光。保留源尺寸脚本，避免导入后重复转换长度和坐标轴。
**离线交互。** 按 [Three.js 打包说明](three.md#离线打包)设置 `$build`、`$modules` 和 `$assets`。直接加载原生 GLB，用[阵列视角](../assets/three/aperture-style.js)展示三个图层。换尺寸或题材时调整视野和特写中心。该页面支持查看和拆分显示，孔数和尺寸仍由 Sculta 源码控制。

    node $build --modules $modules --model ./array.glb --style "$assets/aperture-style.js" --title 'Sculta 微孔阵列' --width 1200 --height 1000 --output ./array.html

**主图与特写。** 按 [Mitsuba 环境说明](rendering.md)设置 `$coverPython`。复制[灯光和机位示例](../assets/sculta_scene.py)到源码旁。`sculta_parts()` 重新执行同一份源码，将各构件转回 Z 向上，保留米制尺度。模板以底框宽度布置相机和灯光，按材质名重新指定表面参数。若更换模型，更新构件名、材质表和取景。输出使用独立前缀，保留原生 GLB。

    Copy-Item -LiteralPath "$skill/assets/sculta_scene.py" -Destination ./sculta_scene.py
    & $coverPython -B "$skill/scripts/render_cover.py" ./sculta_scene.py --output ./studio --width 960 --height 720 --spp 256 --denoise

特写可在同目录的 `detail.py` 写入以下内容，用同一渲染命令将场景文件和输出前缀分别换成 `./detail.py` 与 `./detail`。检查孔口、孔壁与层间接缝。

    from sculta_scene import build_scene as array_scene

    def build_scene():
        return array_scene(detail=True)
