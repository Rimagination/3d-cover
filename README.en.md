<div align="center">

<a href="https://coverlab.scansci.com/"><img src="assets/readme/cover.svg" width="68" height="68" alt="Open the CoverLab science gallery"></a>

# 3D Cover

[简体中文](./README.md) · **English**

**Design a scientific journal cover from a paper or rebuild a reference as an editable 3D scene.** Start with the finding you want readers to see and the relationships the scene must preserve.

[89 works](https://coverlab.scansci.com/) · [Install](#start) · [Reconstruction studies](#studies) · [Offline demo](#demo)

</div>

<p align="center">
  <a href="https://coverlab.scansci.com/#3d/lab-iron"><img src="assets/readme/lab-iron.webp" width="32%" alt="Iron drops reflecting light from the day side of an orange planet"></a>
  <a href="https://coverlab.scansci.com/#3d/lab-flight"><img src="assets/readme/lab-flight.webp" width="32%" alt="A detached vortex ring above a dandelion seed"></a>
  <a href="https://coverlab.scansci.com/#3d/lab-knot"><img src="assets/readme/lab-knot.webp" width="32%" alt="Rotate the colorful figure-eight knot to examine its crossings"></a>
</p>

<p align="center">Three papers, three original proposals. Click to rotate, zoom or inspect the components in CoverLab.</p>

```text
Use $3d-cover to design a cover around the key finding of this paper. Choose the composition and tools, then show me the finished cover and one close-up.
```

The middle cover draws on a [study of dandelion flight](https://www.nature.com/articles/s41586-018-0604-2). Notice the **gap between the pappus and the glowing vortex ring**. It shows that the ring is detached. Remove the masthead and title, then ask whether someone can still identify the discovery.

<a id="start"></a>

## Start with your material

Download and extract the repository. Keep [SKILL.md](SKILL.md), scripts, templates and references together. Use your agent's skill installation mechanism. In Codex, open the folder containing `SKILL.md` and ask the following.

```text
Install this directory as a personal Codex skill named 3d-cover.
Keep the scripts, templates and references. Compare any existing installation
and preserve my local changes.
```

Check whether unpublished research can be shared with the selected model provider. For a small first task, attach a public abstract and one key figure in a new chat. Ask for a composition sketch. Verify layers, counts and flow directions before rendering.

| Input | Example prompt |
| --- | --- |
| Paper, DOI or finding | Use `$3d-cover` to propose several compositions. Finish the one that makes the finding clearest. |
| Journal cover | Reconstruct the supplied cover with `$3d-cover` and show a comparison and the hardest detail. |
| Photo | Use `$3d-cover` to model the subject. Preserve the camera and materials. Flag inferred surfaces on the back. |
| Model or previous render | Adjust only the reflection on the worm's skin. Keep the internal strands and camera fixed and show me the same close-up. |

Request a text-free master, editable project, GLB or offline viewer if needed. [Choose tools](#tools) according to the scene and output format.

<a id="studies"></a>

## Compare a revision

The worm's outline looked close to the reference, yet its surface resembled frosted plastic. Watch the bright line along the back. It follows the body, with a darker area beside it that separates the transparent skin from the inner strands.

<p align="center">
  <a href="assets/readme/worm-before.jpg"><img src="assets/readme/worm-before.jpg" width="48%" alt="Before, uniform blue shading obscures the inner strands"></a>
  <a href="https://coverlab.scansci.com/#3d/natcomputsci-4-12"><img src="assets/readme/worm-after.jpg" width="48%" alt="After, cyan and pink highlights trace the surface. Click to rotate."></a>
</p>

<p align="center">Two real-time renders of the same model, before and after. <a href="https://coverlab.scansci.com/#natcomputsci-4-12">Compare it with the published cover.</a></p>

Test the most uncertain detail first. Reuse parts that already match.

| Problem | Check | Reuse |
| --- | --- | --- |
| [Structure](references/fidelity.md) | Count joints and layers against the abstract and figure captions. Build adjacent units and rotate to check intersections. | Validated units, camera and dimensions |
| [Reflection and opacity](references/lighting.md) | Compare highlights with adjacent shadows to distinguish reflection, transmission and emission. | Geometry, framing and test crop |
| [Masthead and small type](references/journals.md) | Overlay text separately. Check letter height, width, baselines, line spacing and occlusion. | Text-free master, outlines and masks |

The target is ten seconds per preview. Use small previews for composition and final-density crops for materials. Restore full resolution and sampling for delivery. Startup, hardware and complexity affect timing.

<details>
<summary>Compare two revisions with a reference</summary>

Run these commands from the skill root with Python, NumPy, OpenCV and Pillow. Replace the sample paths with yours. Read the brief first, then generate the visual comparison if needed.

```sh
python scripts/inspect_match.py ref.jpg new.png --previous old.png --brief
python scripts/inspect_match.py ref.jpg new.png --previous old.png --output check.png
```

The script highlights changes. Verify structural accuracy against the paper and the reference. See [fidelity checks](references/fidelity.md) and [case studies](references/cases.md).

</details>

## Reconstruct a cover or design an original

<p align="center">
  <a href="https://coverlab.scansci.com/#science"><img src="assets/readme/science-new.webp" width="31%" alt="Science, single-atom magnetism and a stepped surface"></a>
  <a href="https://coverlab.scansci.com/#natastron-2-7"><img src="assets/readme/natastron-2-7-new.webp" width="31%" alt="Nature Astronomy, dark core and bright arc of a black hole shadow"></a>
  <a href="https://coverlab.scansci.com/#plumes"><img src="assets/readme/plumes-new.webp" width="31%" alt="Nature Geoscience, seafloor topography and connections to deep plumes"></a>
</p>

Compare the protrusion on the step, the thickness of the arc around the dark core and the plume connections below the seafloor. Click each work to compare it with the journal cover.

In [mantle plumes beneath the Pacific](https://coverlab.scansci.com/#3d/plumes), shallow outlines follow the [authors’ published 2D data](https://doi.org/10.6084/m9.figshare.32141227.v1). The deeper sections were inferred from figures and the cover. Visual similarity cannot establish recovery of the original 3D data.

For an original proposal about a sea urchin spine, the whole animal stays outside the frame. Water enters the open channels from the left. A voltage trace appears on the right. The waveform is illustrative and cannot be read as an experimental measurement.

<p align="center">
  <a href="assets/readme/urchin-a.webp"><img src="assets/readme/urchin-a.webp" width="38%" alt="Text-free illustration of water flowing through a sea urchin spine"></a>
  <a href="https://coverlab.scansci.com/#3d/urchin"><img src="assets/readme/urchin.webp" width="38%" alt="Original cover proposal with a layered model"></a>
</p>

<p align="center"><a href="assets/readme/urchin-d.webp">Inspect the pores</a> · <a href="https://www.nature.com/articles/s41586-026-10164-9">Read the paper</a> · <a href="references/original.md">Composition guide</a></p>

<a id="demo"></a>

## Try an editable model

Download [plume.html](assets/readme/plume.html) and open it in a WebGL browser. Choose an oblique view and adjust the plume head width and curvature. Inspect a close-up, export the current view as PNG or save the model as GLB.

This standalone parametric model illustrates changes in shape. Slider values have no observational meaning.

<details>
<summary>Build the offline demo from source</summary>

Run from the skill root. Skip installation when dependencies are present or use `--modules` to point to an existing `node_modules` directory.

```sh
npm install --no-save --package-lock=false three@0.180.0 esbuild@0.25.11
node scripts/build_three.mjs --scene assets/three/plume.js --title "Mantle plume geometry" --output out/plume.html
```

Edit the [scene and materials](assets/three/plume.js) or follow the [Three.js guide](references/three.md) to substitute a GLB or numerical mesh.

</details>

<a id="tools"></a>

## Choose a tool

If two tools look suitable, render the hardest detail with the same camera in both.

| Task | Tool | Starter |
| --- | --- | --- |
| Rotate, adjust parameters or separate parts in a browser | [Three.js](references/three.md) | [Parametric scene](assets/three/plume.js) |
| Aperture arrays, bevels and precise assemblies | [Sculta](references/sculta.md) | [Aperture array](assets/aperture_array.sculta) |
| Surfaces, point clouds and scientific data mapping | [Python](references/rendering.md) | [Geometry tools](scripts/cover_geometry.py) |
| Branches, hair, complex materials and compositing | [Blender / bpy](references/blender.md) | [Editable scene](assets/blender_scene.py) |
| Refraction, metals and shadows | [Mitsuba](references/rendering.md) or [Cycles](references/blender.md) | [Render template](assets/scene_template.py) |

Retain the source project to revise parameters and materials. GLB supports model exchange, but some nodes, lights and post-processing effects need adjustment in the target environment.

## About the work

<a href="https://coverlab.scansci.com/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/readme/coverlab-white.svg"><img src="assets/readme/coverlab.svg" width="152" alt="CoverLab"></picture></a>

[CoverLab](https://coverlab.scansci.com/) was created by Chuanbai Tongxue and produced by [ScanSCI](https://www.scansci.com/). The collection includes 82 reconstruction studies and seven original proposals. Of these, 42 support component inspection and 47 show textured relief surfaces with height estimated from the image.

These are independent research and design exercises. Original mockups do not imply journal acceptance. Check journal requirements and rights to all assets before submission or republication.

<details>
<summary>Project history and production notes</summary>

3D Cover is an AI agent skill built from our experience designing and reconstructing 89 scientific covers. For an original design, the agent reads the paper and tries several compositions to find one that makes the key discovery clear. For a reconstruction, it checks the geometry, materials, lighting and typography against the reference and corrects discrepancies before you review the draft. For best results, we recommend starting with **GPT-6.3 Astra**. You can also try other models.

> Creating the covers, refining the skill and building CoverLab took about **857 million tokens** across the project, including cache reads. In a batch of five original covers made with GPT-6.3 Astra, we averaged about **3.5 minutes** and **20,000 tokens** per cover from topic selection to delivery, counting uncached input and all output.

These are historical observations from a specific batch. Model choice, caching, hardware and scene complexity affect costs and timing.

</details>

## About the author

<p align="center">
  <a href="https://raw.githubusercontent.com/Rimagination/easygee/main/assets/readme/author-card.webp"><img src="https://raw.githubusercontent.com/Rimagination/easygee/main/assets/readme/author-card.webp" width="800" alt="Contact card for 川柏同学 with GitHub handle Rimagination and a WeChat QR code. Open the full-size image."></a>
</p>

## Star History

<p align="center">
  <a href="https://www.star-history.com/?repos=Rimagination%2F3d-cover&amp;type=date&amp;legend=top-left">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=Rimagination%2F3d-cover&amp;type=date&amp;legend=top-left&amp;theme=dark">
      <img src="https://api.star-history.com/svg?repos=Rimagination%2F3d-cover&amp;type=date&amp;legend=top-left&amp;theme=light" width="720" alt="GitHub star history for Rimagination/3d-cover">
    </picture>
  </a>
</p>

[Open the interactive Star History chart](https://www.star-history.com/?repos=Rimagination%2F3d-cover&type=date&legend=top-left)
