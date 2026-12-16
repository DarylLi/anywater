# AnyWater

The 32-second cut in `out/AnyWater-Hero-and-Parity.mp4` opens on Blender, then replays the complete 16-second shot with Unreal Engine, Blender and Three.js stacked from top to bottom. It keeps the 2048 × 1716 Waves canvas at 24 fps. The wider comparison crop follows the pod vertically. `out/Any-Water-Orca-Pod-Stack.mp4` is the separate 1080 × 1920 comparison with more of the surface and depths visible. `out/Any-Water-Orca-Pod-Three.mp4` is the clean WebGL preview.

## What the comparison measures

The first 81 frames use the previously verified crest renders from each engine. The submerged water, geometry and skin are drawn in each renderer. Both native renders are 1152 × 648 previews. Three.js is rendered at 1920 × 1080. The edit resizes them to fit each layout. The camera, swim, pigment and ocean are matched inputs.

* `--pod` preserves `--light` and moves the foreground orca closer and lower. The dorsal crosses at 7.6 seconds. The aperture stays focused past it.
* The shared WebGL bake produces a 65-joint spine for each animal, three depth slices of refracted light and an isolated shaft and aerated water layer. The last pass contains no whale or surface imagery. Native shaders sample energy at the world position of the skin. The native edit composites the shaft and bubble effects through projected masks, adds the near-lens field and softens the passing animal. Cycles also has physical depth of field. Three.js computes volumetric extinction and aperture sampling internally.
* Blender uses absolute shape keys, a relative FFT mesh cache, keyed transforms, RGB energy sequences, area lights and a packed field mix. Keep `out/orca-pod/frames` and `out/submerge/ocean.mdd` beside the project.
* Unreal captures procedural meshes from world-space samples and a native HLSL material. The saved replay uses a geometry cache of those same samples. Open `/Game/AnyWaterPod/L_Pod` then `/Game/AnyWaterPod/LS_Pod` in the NativeQA project. Its underwater range starts at frame 81. The editor view precedes the shared optical finish. For jumping between widely separated positions in this dedicated project the following settings keep the 13-second geometry cache resident in memory.

```ini
[ConsoleVariables]
GeometryCache.PrefetchSeconds=13
GeometryCache.LookaheadSeconds=27
GeometryCache.TrailingSeconds=13
```

## Rebuild

Start with the matched Dive, approved crests, 4K orca pigment bake and hydrophone mix from [Encounter](README.md). Use a fresh output directory for changes to the animation. Both native renderers resume missing frames. Refresh the generated PodFlux and PodSkin Unreal textures if the light field or pigment changes.

```sh
node film/encounter/render.cjs --pod all
node film/encounter/pod_title.cjs
python film/encounter/pod_bake.py
blender -b --factory-startup --python-exit-code 1 -P film/encounter/blender_orca.py -- --pod --movie
blender -b --factory-startup --python-exit-code 1 -P film/encounter/pod_abc.py
```

In separate dedicated UE 5.8 processes, run `unreal/pod_capture.py` then `unreal/pod_sequence.py`. Both exit the editor at the end. The latter is for creating an editable replay in a project without an existing LS_Pod.

```powershell
$editor = 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe'
foreach ($file in @('pod_capture.py','pod_sequence.py')) {
    $script = (Resolve-Path "unreal/$file").Path.Replace('\','/')
    & $editor (Resolve-Path out/NativeQA/NativeQA.uproject).Path /Game/AnyWaterCore/L_Dive -RenderOffscreen -unattended -nosplash -NoSound -NoP4 -NoLiveCoding -d3d11 -ResX=1152 -ResY=648 -windowed "-ExecCmds=py $script" | Out-Null
}
```

```sh
python film/encounter/pod_stack.py --solo
python film/encounter/pod_story.py --proof 37 145 181 255
python film/encounter/pod_story.py
python film/encounter/pod_check.py
```

The edit checks crest fidelity on the portrait comparison, frame count, timing, surviving motion in every panel, and audio duration. The independent check also verifies the dorsal silhouette, contrast around the saddle and the three animated spines.

The [Three.js mark](https://github.com/mrdoob/three.js/blob/dev/files/icon.svg) is from the Three.js repository. See [Three.LICENSE](Three.LICENSE). The Unreal Engine and Blender marks come from the existing film artwork.
