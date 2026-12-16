# AnyWater · underwater surface

The portrait comparison is `out/AnyWater-Underside-Stack.mp4`. Unreal, Blender and Three.js play the same camera move from top to bottom. The longer `out/AnyWater-Underside-Hero.mp4` plays the Blender shot before the comparison. The original pod cuts are preserved.

## Authoring files

* In Blender open `out/underface/AnyWater-Underside.blend`. The ocean uses the **AnyWater • refracted sea • 32 samples** material. The **Water • scatter along the visible ray** group defines each integration sample. The underwater animation spans Blender frames 82–384. Keep the relative paths to `underface/fields` and `orca-pod/frames` intact.
* In the UE 5.8 NativeQA project open `/Game/AnyWaterUnder/L_Under` and the `LS_Under` sequence there. Set `ShowFlag.Tonemapper 0` in the viewport to preview the capture's display transform. Scrub frames 81–383. The surface and background materials are `M_Window` and `M_WaterColumn`. The level uses the existing pod geometry cache and skin. The offscreen renderer uses the same deformation samples through procedural meshes. See [Pod](Pod.md) for the geometry streaming settings.
* The Three.js reference remains `out/Orca-Pod.html` and its original HD plates. The stack preserves the established crest renders for frames 0–80, the low call mix, and the animal paths.

## What crosses engine boundaries

The simulator exports four periodic FFT bands, compression history, a sky panorama and the density of refracted rays on a receiver plane. The 303 records are independent of the rendered view. The original shot drives the simulation at 0.78 times real time. A 303-frame Blender MDD and UE's displacement atlases now follow that clock directly. In each shader the undeformed position indexes the waves. The displaced hit sets the optical distance.

Both implementations compute slope variation, fine capillary noise, grazing reflections, Snell transmission and Fresnel, directional highlights, compression foam and five drifting breaker events. They integrate 32 samples of focused light up to the first visible surface or 29 m. The camera and ocean coordinates in the optics use metres and Y up. Blender converts Z up and UE converts centimetres and Z up.

The native materials use prefiltered density textures and midpoint quadrature. WebGL uses continuous mip levels and jittered positions. UE uses pixel derivatives at the critical angle. Blender uses a distance-dependent transition and a periodic hash lattice for its node noise. The native background and ocean are shaded directly in both engines. The final edit adds the isolated breaker particles and bubbles, applies lens distortion, adjusts glow and foreground defocus, and adds the labels and field mix. There is no WebGL surface or shaft image composited onto the native ocean.

## Rebuild

Start from the [pod build](Pod.md). The capture and sequence scripts run in dedicated editor processes and exit after completing their work. The output folders retain completed frames for resuming a job. Use a fresh output folder or archive the previous frames before changing the inputs.

```sh
node film/encounter/ceiling_export.cjs
python film/encounter/ceiling_pack.py
blender -b --factory-startup --python-exit-code 1 -P film/encounter/ceiling_blender.py -- --all
```

For UE run the following from the project root. The sequence creation step preserves an existing sequence. Use `-RebuildUnderface` on capture when recompiling changed HLSL. Reimport changed texture assets if the simulation itself changes.

```powershell
$editor = 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe'
$project = (Resolve-Path 'out/NativeQA/NativeQA.uproject').Path
foreach ($file in @('pod_capture.py','pod_sequence.py')) {
    $script = (Resolve-Path "unreal/$file").Path.Replace('\','/')
    & $editor $project /Game/AnyWaterCore/L_Dive -Underface -RenderOffscreen -unattended -nosplash -NoSound -NoP4 -NoLiveCoding -d3d11 -ResX=1920 -ResY=1080 -windowed "-ExecCmds=py $script" | Out-Null
}
```

For draft frames use Blender `--preview`, UE capture `-ProofPod` and `python film/encounter/ceiling_edit.py --preview --proof 145 181 255 324`. For final output run the two commands below. The first encodes the complete, labeled 24 fps cuts and checks the approved surface images, motion, frame counts and audio duration. The second compares the upper part of the water in both encoded stacks at matching times and writes a CSV plus a before-and-after crop.

```sh
python film/encounter/ceiling_edit.py
python film/encounter/ceiling_check.py
```

The comparison tracks correlation of spatial detail and contrast relative to the Three.js panel. It omits the labels, the water-entry blur, the passing fin and the final fade. It is a check for regressions in this particular shot. It does not score photorealism.
