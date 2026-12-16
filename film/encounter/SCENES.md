# AnyWater · Working with the orca scene

[Download the scene packages](https://github.com/apekshik/anywater/releases/tag/v0.2.0) or use the files in this folder to change the underlying animation and materials. Extract each ZIP separately. The source checkout contains the model, the swimmer and the build scripts. The large simulation caches travel with the scene ZIPs.

## Choose a starting point

* **Just the animal** — [Orca.blend](Orca.blend) is the animated lead with its packed 4K skin and a small lighting setup. [orca.glb](orca.glb) is the original static mesh by [Innerscene](https://www.innerscene.com/tools/library/3d-parts/killer-whale-orca-d98788fe), supplied under [CC0](https://creativecommons.org/publicdomain/zero/1.0/).
* **See the whole dive** — Open `AnyWater-ThreeJS/index.html` directly in Chrome with WebGL 2 and floating-point render targets. Leave `sync/` in place. The first 81 frames read recorded wave data. The underwater animation and lighting run in the browser. This viewer is silent.
* **Work on the underwater shot** — The Blender and Unreal packages start just after the waterline. Their native scenes contain the pod, ocean, moving caustics and camera. The final edit adds the entry cloud, bubble layers, lens finish, sound mix and comparison graphics. See [the editing script](release_cut.py) and [optical passes](ceiling_edit.py).

## Change the swim

![Standalone lead orca rendered in Blender with the packed skin](../../media/orca-asset.jpg)

In Blender 5.2 choose **File → Append → Orca.blend → Object → Orca**. Set playback to **24 fps**, frames **82–384**. The animal swims in place facing +X. Move or parent it to define a new route. The swim uses 77 absolute shape keys. Retime **Object Data Properties → Shape Keys → Evaluation Time** in the Graph Editor. The motion was sampled from the shot and has no seamless loop at the ends.

The standalone material keeps the pigment, bump, roughness and eye shading. It leaves the incoming light and fog to your scene. The preview camera and three lights stay behind when you append only the object.

To change the timing at the source, start with `swim` in [orca.js](orca.js). It samples a 65-point spine and offsets each section by a different phase. [shallows.js](shallows.js) sets the pod paths and camera. [flyby.js](flyby.js) controls the near animal and depth of field. The [skin shader](orca_skin.glsl) samples pigment in undeformed coordinates, while [photons.js](photons.js) computes moving light from the waves. Rebuild the [pod](Pod.md) and [underwater fields](Underside.md) to propagate source changes to the native scenes.

## Match a frame

| What to look for | Three.js time | Blender | Unreal |
| --- | ---: | ---: | ---: |
| Light shafts above the pair | 6.04 s | 146 | 145 |
| Foreground dorsal fin | 7.67 s | 185 | 184 |
| Moving light on the lead | 10.63 s | 256 | 255 |
| Pod swimming away | 13.50 s | 325 | 324 |

**Blender 5.2** — Open `AnyWater.blend` and keep `fields/` beside it. Press **F12** to render a frame. Select **Lead**, **Companion** or **Near pass** to inspect an animal. The FFT surface reads `Ocean.mdd`. Its **AnyWater • refracted sea • 32 samples** material traces light through the water column. Each of the four wave bands, the underwater light and the orca illumination has 303 images. If GPU rendering is unavailable, select CPU in Cycles.

**Unreal Engine 5.8** — Open `AnyWater.uproject`. The startup map is `/Game/AnyWaterUnder/L_Under`. Open `LS_Under` in that folder and lock the viewport to Camera Cuts. Use `ShowFlag.Tonemapper 0` for the capture's display transform. **M_Window** shades the ocean and **M_WaterColumn** shades the depth. The **Orca Pod** actor uses the animated **Pod** geometry cache and **M_Pod** material. The cache is baked. For new swim motion rebuild it from [pod_abc.py](pod_abc.py) and [pod_sequence.py](../../unreal/pod_sequence.py). For another project, migrate the map and sequence together with their dependencies.

## How close are the renders?

[![Unreal Engine, Blender and Three.js at the same instant in the final film](../../media/encounter-comparison.jpg)](https://youtube.com/shorts/p63khmeav7g)

The [underwater check](ceiling_check.py) compares detail in the upper water column against Three.js over 234 frames of the **portrait comparison** before and after the shader port. It excludes the labels, crossing, near fin and fade. A contrast ratio of 1 means equal variation in brightness. The correlation measures how well the bright and dark patterns align.

| Renderer | Median detail correlation, before → after | Median contrast ratio, before → after |
| --- | ---: | ---: |
| Unreal Engine | 0.034 → 0.781 | 0.797 → 1.062 |
| Blender | 0.056 → 0.811 | 0.523 → 0.996 |

These values describe this shot and crop only. The native shaders still differ in texture filtering, sampling and reflections. [Inspect the paired frames](../../verification/underwater.jpg) or [download the measurements](../../verification/underwater.csv). The full film uses a separate framing pass for each format.

## Rebuild the downloads

After the [source renders](Underside.md), run these commands from the repository root with Python 3.11+ and Blender 5.2 on PATH. The packager writes to `out/kit/` and extracts a test copy under `verify/`. Use a fresh staging directory for each rebuild.

```sh
python film/encounter/package_scenes.py ThreeJS
python film/encounter/package_scenes.py Unreal
python film/encounter/package_scenes.py Blender
blender -b --factory-startup --disable-autoexec out/underface/AnyWater-Underside.blend --python-exit-code 1 -P film/encounter/orca_asset.py -- out/kit/Orca.blend
```

The [portable save script](portable_blender.py) rewrites external paths in a copy. The original working scene stays intact. The Unreal package contains the level, sequence, mesh, cache and material dependencies with a minimal project configuration. The Three.js package includes the recorded surface frames and the prefetch margin.

[Audio and model credits](README.md#orca-cut) · [Ocean recordings](../recordings/README.md) · [Third-party notices](../../NOTICES.md)
