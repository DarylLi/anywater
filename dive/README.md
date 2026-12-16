# Below the surface · three renderers

The 12-second camera move starts above a wind sea, crosses the surface between frames 80 and 81 and looks forward through two trails of air before tilting toward the sky. Frames are zero based at 24 fps. The deepest sample is 4.89 metres below the local waterline.

## What the comparison measures

Each panel uses the same four Three.js FFT cascades, camera poses and sky. No frames of the finished Three.js film are used as a backdrop in either native scene. Blender Cycles uses an animated point cache and a node material that computes the refracted and reflected directions. Unreal Engine uses a displaced grid, texture atlases and a two-sided HLSL material. Unreal uses the measured lens depth to select the medium. Three.js and Cycles use surface orientation. These approaches can differ where the lens cuts a crest.

The Three.js capture renders the water at twice the output width and height before filtering. The new camera delays the upward tilt by 1.5 seconds, with a blue-green tint, two persistent bubble trails and smaller wind ripples. For the native renders, stack.py projects the same 3D bubble paths and adds lens distortion, entry blur, vignette and directional glow in post. The world-space light projection runs in Three.js and Unreal. Cycles uses a directional approximation. The resulting comparison tests the appearance of a shared simulation in each renderer.

See [the optical references](../REFERENCES.md). The gap to real footage is clearest during entry, where real aerated water briefly obscures the entire view. The procedural bubbles separate quickly and follow more regular paths. The forward view also lacks the suspended sediment and irregular turbulence of coastal footage.

## Reproduce

Follow the [build guide](../BUILD.md) for the browser dependencies, Blender 5.2 and UE 5.8 plugins. Start with a fresh out/submerge directory for a new take. From the repository root run the following.

```sh
python web/make_web.py
node web/dive.cjs all
python film/dive.py
node web/dive.cjs all stack
node dive/export.cjs
python dive/pack.py
blender -b --factory-startup --python-exit-code 1 -P dive/blender.py -- --all
```

The first capture and encoder create the standalone film and audio. The stack capture keeps a separate sequence. The exporter reads floating point wave textures, a light map and camera transforms. The packer produces an MDD point cache, a sky panorama and seven Unreal textures. Keep ocean.mdd beside Any-Water-Dive.blend. Blender frames 1 through 288 map to images 0000 through 0287. Without --all the script writes six proof frames.

Run unreal/dive.py via Execute Python Script in a fresh editor project. It builds /Game/AnyWaterCore/L_Dive. Open that level in a **dedicated offscreen editor** and run unreal/dive_capture.py. This pilots the camera and sets the material frame and depth for each frame, skips existing PNGs, then quits that editor. Use DirectX 11 for the tested capture path. The map alone does not advance the camera or the material clocks. Existing imported textures are reused, so use a fresh project when replacing the simulation.

```sh
npm run film:titles
python dive/stack.py --proof
python dive/stack.py
python dive/verify.py
```

The vertical movie is out/Any-Water-Dive-Stack.mp4. Each 1080 × 640 panel uses the same centred crop. The verification checks all 288 frames in each panel, the depth crossing, dimensions, frame rate and stereo audio.

## Deferred shoreline study

Wait for the terrain meshes before starting. Use the supplied black-sand cove reference to compare a single swell at two boundaries. At the columnar cliffs, check spray, trapped foam, reflected water and drainage between the rocks. On sand, check a shallow advancing sheet, a scalloped foam edge, dark wet sand and backwash. The terrain needs to continue below sea level for the shallow-water transition.
