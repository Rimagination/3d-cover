<div align="center">

<a id="cn"></a>
<a href="https://coverlab.scansci.com/"><img src="assets/readme/cover.svg" width="68" height="68" alt="CoverLab 官网标志，点击进入科学封面画廊"></a>

# 3D Cover

**给 AI Agent 一篇论文，设计一张科学封面。给它一张参考图，重建可编辑的三维场景。**

**Design a scientific journal cover from a paper or build an editable 3D scene from a reference.** Start with the abstract and a key figure. Identify what the scene must preserve, such as the number of layers or the direction of a flow, before choosing materials and lighting.

[89 件作品](https://coverlab.scansci.com/) · [安装](#start) · [复刻](#studies) · [离线示例](#demo) · [English](#english)

</div>

我们把设计和复刻 89 张科学封面的经验，整理成了 3D Cover 这套 AI Agent 技能。做原创时，Agent 会围绕论文的核心发现尝试不同构图。做复刻时，它会在交稿前对照原图，修正结构、材质、光影和排版上的偏差，减少反复改稿。想获得最佳效果，我们推荐优先使用 **GPT-6.3 Astra**，也欢迎尝试其他模型。

> **我们已经走过的弯路，你不必再走一遍。**
>
> 从制作封面、打磨技能到搭建 CoverLab，整个项目累计处理约 **8.57 亿 tokens**（含缓存读取）。用 GPT-6.3 Astra 批量制作 5 张原创封面，从选题到交付，平均每张用时约 **3 分半钟**，非缓存输入与输出合计约 **2 万 tokens**。

<p align="center">
  <a href="https://coverlab.scansci.com/#3d/lab-iron"><img src="assets/readme/lab-iron.webp" width="32%" alt="入夜凝铁。橙红色行星背光处的铁滴映出昼侧的光，点开可旋转模型"></a>
  <a href="https://coverlab.scansci.com/#3d/lab-flight"><img src="assets/readme/lab-flight.webp" width="32%" alt="空气里的降落伞。发光的涡环悬在蒲公英冠毛上方，点开可分层查看"></a>
  <a href="https://coverlab.scansci.com/#3d/lab-knot"><img src="assets/readme/lab-knot.webp" width="32%" alt="光的八字结。彩色光带在空间中交叠，点开可转到侧面看交叉处"></a>
</p>

<p align="center">三篇论文，三张原创提案。点击封面，在 CoverLab 里旋转、放大或拆开模型。</p>

```text
用 $3d-cover 读这篇论文，找出最值得画出来的发现，做成一张封面。构图和工具你来选。
```

中间这张封面来自一篇[研究蒲公英飞行的论文](https://www.nature.com/articles/s41586-018-0604-2)。画一粒随风飘走的种子，谁都能认出蒲公英。可这篇论文最值得画的，恰恰是种子上方的空气。**冠毛和发光的涡环之间留着一道缝，让人看出两者是分离的。**

这也是 3D Cover 选稿时的第一个问题。拿掉刊头和标题，读者还能看出这项研究发现了什么吗？

<a id="start"></a>

## 从你的材料开始

下载并解压仓库，保留 [SKILL.md](SKILL.md) 和同目录下的脚本、模板与参考文档。支持 `SKILL.md` 的 AI Agent 可以按各自的方式加载这套技能。

**以 Codex 为例**，在包含 `SKILL.md` 的目录里打开 Codex，发送下面这句话。

```text
请把当前目录安装为我的个人 Codex 技能 3d-cover，保留配套脚本、模板和参考文档。已有同名技能时，先比较并保留我的修改。
```

在新会话中输入 `$3d-cover`，附上材料。按任务选一句就能开始。

| 你手里有 | 可以直接这样说 |
| --- | --- |
| 论文、DOI 或尚未发表的研究发现 | 用 `$3d-cover` 为这项研究设计封面，先试几种不同的构图，选最能说明发现的一张做完。 |
| 一张期刊封面 | 用 `$3d-cover` 严格复刻这张封面，给我看原刊对照和最难还原的局部。 |
| 一张照片 | 用 `$3d-cover` 照这张照片建模，保留机位和材质，标出背面哪些地方是推测的。 |
| 已有模型或上一版渲染 | 用 `$3d-cover` 只修线虫表皮的反光，保留内部丝束和取景，再给我看同一位置的特写。 |

只要无字稿、可编辑源文件、GLB 或离线交互页，可以在请求里直接写明。所需软件取决于题材和交付格式，[按需准备工具](#tools)即可。

<a id="studies"></a>

## 哪些返工可以省下来？

线虫的轮廓已经接近封面，为什么看起来还像磨砂塑料？看背部那条亮线。它要沿着身体弯曲，旁边还得留出暗面，才能看出透明表皮包着里面的丝束。

<p align="center">
  <a href="assets/readme/worm-before.jpg"><img src="assets/readme/worm-before.jpg" width="48%" alt="调整前，线虫全身均匀泛蓝，表皮和内部丝束难以区分"></a>
  <a href="https://coverlab.scansci.com/#3d/natcomputsci-4-12"><img src="assets/readme/worm-after.jpg" width="48%" alt="调整后，青色和粉色反光沿透明表皮延伸。点击打开可旋转模型"></a>
</p>

<p align="center">同一份线虫模型的两次实时渲染。左为调整前，右为调整后。<a href="https://coverlab.scansci.com/#natcomputsci-4-12">打开作品，选择「原刊对照」</a></p>

3D Cover 把这些检查放到第一次交稿之前。先找出最可能画错的地方，用小样验证。下一轮尽量复用已经对准的部分。

| 如果问题出在 | 先检查什么 | 可以复用什么 |
| --- | --- | --- |
| [结构](references/fidelity.md) | 读摘要和关键图注，数清接点和层次。重复结构先搭一个单元和相邻单元，换机位查穿插。 | 验证过的单元、相机和尺寸 |
| [反光与透明度](references/lighting.md) | 对照同一处亮带和相邻暗面，区分表面反射、透光和自身发光。 | 几何、取景和局部测试区域 |
| [刊头和小字](references/journals.md) | 把文字单独叠回去，比字高、宽窄、基线、行距和前后遮挡。 | 无字母版、字形轮廓和遮挡层 |

**每轮预览以 10 秒为目标。** 看构图时先用小图，看材质时按最终像素密度只渲染关键局部。定稿恢复完整画幅和采样。启动耗时、硬件和场景复杂度都会影响速度。

<details>
<summary><strong>已有两版图，怎样让 Agent 自己找差异？</strong></summary>

这个例子用到 Python、NumPy、OpenCV 和 Pillow。请从技能根目录运行，把示例文件名换成你的图片路径。先看简短摘要，需要目检时再生成对照图。

```sh
python scripts/inspect_match.py ref.jpg new.png --previous old.png --brief
python scripts/inspect_match.py ref.jpg new.png --previous old.png --output check.png
```

脚本帮助定位变化较大的区域。结构是否正确，还要回到参考图和论文判断。详见[自动查漏](references/fidelity.md#自动查漏)和[六次误判与纠正](references/cases.md#六次误判与纠正)。

</details>

## 从原刊复刻到论文原创

<p align="center">
  <a href="https://coverlab.scansci.com/#science"><img src="assets/readme/science-new.webp" width="31%" alt="Science 单个原子的磁性复刻，观察台阶和原子突起"></a>
  <a href="https://coverlab.scansci.com/#natastron-2-7"><img src="assets/readme/natastron-2-7-new.webp" width="31%" alt="Nature Astronomy 黑洞阴影复刻，观察暗核与亮弧"></a>
  <a href="https://coverlab.scansci.com/#plumes"><img src="assets/readme/plumes-new.webp" width="31%" alt="Nature Geoscience 太平洋下的地幔柱复刻，观察海底地形和深部连接"></a>
</p>

**复刻先找能核对的细节。** 左图看台阶上的原子突起，中图看暗核边缘亮弧的厚度，右图看地形下方的柱体如何连接。点击图片可与原刊对照。

以[太平洋下的地幔柱](https://coverlab.scansci.com/#3d/plumes)为例，浅部轮廓参考[作者公开的二维数据](https://doi.org/10.6084/m9.figshare.32141227.v1)，深部按论文图和封面补建。视觉复刻不能证明还原了原始三维数据。

**原创从科学关系选构图。** 画海胆棘刺时，我们把整只海胆留在画外。沿着剖开的孔道看，水流从左边进入，右侧出现电压示意。波形用于解释关系，不能当作实验读数。

<p align="center">
  <a href="assets/readme/urchin-a.webp"><img src="assets/readme/urchin-a.webp" width="38%" alt="无字稿，水流经过海胆棘刺的孔道"></a>
  <a href="https://coverlab.scansci.com/#3d/urchin"><img src="assets/readme/urchin.webp" width="38%" alt="海胆棘刺的原创封面试排，点击可分层查看模型"></a>
</p>

<p align="center"><a href="assets/readme/urchin-d.webp">放大孔隙</a> · <a href="https://www.nature.com/articles/s41586-026-10164-9">阅读论文</a> · <a href="references/original.md">看原创构图方法</a></p>

<a id="demo"></a>

## 先试一个能改的模型

下载 [plume.html](assets/readme/plume.html)，在支持 WebGL 的浏览器中打开。切到「斜侧」，拖动「柱头宽度」和「弯曲幅度」，再点「局部特写」。可以导出当前视角的 PNG，也可以保存 GLB 模型。

这是独立的参数化地幔柱示例。滑块用于观察形态变化，没有观测含义。

<details>
<summary><strong>从源码生成离线示例</strong></summary>

在技能根目录运行。已有依赖时跳过安装，或用 `--modules` 指定已有的 `node_modules` 目录。

```sh
npm install --no-save --package-lock=false three@0.180.0 esbuild@0.25.11
node scripts/build_three.mjs --scene assets/three/plume.js --title "地幔柱形态" --output out/plume.html
```

修改[场景参数与材质](assets/three/plume.js)，也可以按 [Three.js 指南](references/three.md)换成自己的 GLB 或数值网格。

</details>

<a id="tools"></a>

## 按题材选工具

工具由 Agent 根据场景选择。两条路线难分高下时，先用同一机位试渲染最难的局部。

| 画面任务 | 可选工具 | 起步文件 |
| --- | --- | --- |
| 在浏览器中旋转、调参数、拆分部件 | [Three.js](references/three.md) | [参数化场景](assets/three/plume.js) |
| 孔阵列、倒角和精确装配 | [Sculta](references/sculta.md) | [微孔阵列](assets/aperture_array.sculta) |
| 曲面、点云和科研数据映射 | [Python](references/rendering.md) | [几何工具](scripts/cover_geometry.py) |
| 分枝、毛发、复杂材质和合成 | [Blender / bpy](references/blender.md) | [可编辑场景](assets/blender_scene.py) |
| 玻璃折射、金属光泽与阴影 | [Mitsuba](references/rendering.md) 或 [Cycles](references/blender.md) | [渲染模板](assets/scene_template.py) |

保留源工程，方便以后修改参数和材质。GLB 适合交换模型，部分节点、灯光和后期效果需要在目标环境中重新设置。

## 关于作品

<a href="https://coverlab.scansci.com/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/readme/coverlab-white.svg"><img src="assets/readme/coverlab.svg" width="152" alt="CoverLab"></picture></a>

[CoverLab](https://coverlab.scansci.com/) 由川柏同学制作，[ScanSCI](https://www.scansci.com/) 出品。当前收录 **82 张精选复刻、7 张原创提案**。42 件支持分组拆解，47 件展示带纹理的起伏曲面，曲面高度由画面估算。

作品均为独立研究与设计练习。原创试排不代表获期刊采用。投稿或再发布前，请核对期刊要求和素材授权。

<a id="english"></a>

## 3D Cover for AI Agents

3D Cover is an AI agent skill built from our experience designing and reconstructing 89 scientific covers. For an original design, the agent reads the paper and tries several compositions to find one that makes the key discovery clear. For a reconstruction, it checks the geometry, materials, lighting and typography against the reference and corrects discrepancies before you review the draft. For best results, we recommend starting with **GPT-6.3 Astra**. You can also try other models.

> **We learned the hard way so you don’t have to.**
>
> Creating the covers, refining the skill and building CoverLab took about **857 million tokens** across the project, including cache reads. In a batch of five original covers made with GPT-6.3 Astra, we averaged about **3.5 minutes** and **20,000 tokens** per cover from topic selection to delivery, counting uncached input and all output.

If your agent supports [SKILL.md](SKILL.md), follow its instructions for loading a skill directory. In Codex, for example, open the folder containing `SKILL.md` and ask Codex to install it as a personal skill named `3d-cover`. Start a new conversation, attach a paper and try this prompt.

```text
Use $3d-cover to design a cover around the key finding of this paper. Choose the composition and tools, then show me the finished cover and one close-up.
```

[Explore CoverLab](https://coverlab.scansci.com/) · [Rotate the light knot](https://coverlab.scansci.com/#3d/lab-knot) · [Offline WebGL example](assets/readme/plume.html) · [中文](#cn)
