# Below the surface · three renderers

The 12-second camera move starts above a wind sea, crosses the surface between frames 80 and 81 and looks forward through two trails of air before tilting toward the sky. Frames are zero based at 24 fps. The deepest sample is 4.89 metres below the local waterline.

## What the comparison measures

All three renderers follow the Drift camera as it widens and lowers into a rising wave. Blender evaluates its three ocean bands and nonlinear crest lift. Three.js and Unreal use Blender's recorded displacement, normals, foam history and spray launches on the near patch. Both transition to the same 35 analytical waves at range. Three.js translates the procedural ripple, foam, light and sky functions from the Unreal materials into GLSL and adds fine foam breakup in the moving surface coordinates. It shades the geometry in WebGL without using rendered imagery from either native engine. The lighting response, filtering and distant geometry still differ.

At frame 81 the edit switches to the underwater dive renders behind the lens blur. All three panels then use the same four Three.js FFT cascades, camera poses and sky. This is a cut between two simulations. The camera angles and field of view approach the dive lens at entry. The world positions and wave phases differ at the cut.

Cycles uses an animated point cache below the surface. Unreal uses a displaced grid, texture atlases and a two-sided HLSL material. The compositor projects the original distant bubble paths into the native panels. It adds a foreground pass to all three panels using independent rising bubbles in world space, each panel's own refracted background, motion blur and defocus. The foreground pass is a compositing effect and is absent from the individual scenes and live browser demo.

See [the optical references](../REFERENCES.md). The gap to real footage is clearest during entry, where real aerated water briefly obscures the entire view. The forward view also lacks the suspended sediment and irregular turbulence of coastal footage.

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

For the native opening, use Drift-Matched.blend or rebuild out/Drift.blend as described in the build guide. The Drift level requires the matching baked fields and recorded spray. In a dedicated offscreen UE editor with **L_Drift** open, run **unreal/crests_capture.py**. It captures the first 81 frames to out/submerge/crest/ue16, skips existing images, then quits that editor. Run the following from the repository root. The Blender script saves the camera move in out/submerge/crest/Dive-Crests.blend and captures the same 81 frames to the blender subfolder. Its output PNG numbers start at zero. Use a fresh output directory when changing scenes or cameras.

For the Three.js opening, use out/sync from the [matched replay](../BUILD.md) or generate it with web/pack_match.py after a full bake. The viewer uses drops.js and frames 0–80. Build it after dive/export.cjs supplies the lens trajectory. Open out/Dive-Matched.html locally with the sync folder beside it. The optional --zip flag packages only the data for this shot. The smaller Dive.html continues to run without the recorded data.

```sh
python web/make_crests.py --zip
node web/crests.cjs all
blender -b dist/Drift-Matched.blend --python-exit-code 1 -P dive/crests_blender.py -- --optix
npm run film:titles
python dive/stack.py --proof
python dive/stack.py
python dive/stack.py --three
python dive/verify.py
```

The vertical movie is out/Any-Water-Dive-Matched-Field.mp4. The Three.js film is out/Any-Water-Dive-Three-Field.mp4 in 1920 × 1080. Each 1080 × 640 panel uses the same centred crop. The older Dive-Stack file is left alone.

## Recorded sound

Both movies use [three CC0 field recordings](../film/recordings/README.md) timed to the crossing in out/dive/depths.json. To rebuild just the stereo mix, run `python film/field_audio.py`. The result is out/dive/ocean-field.wav. To replace the soundtrack in an earlier pair of Matched and Three exports, run `python film/field_audio.py --remux`. It copies the video packets and checks their hashes against the source. The new files carry the -Field suffix. The verification compares both audio channels against the mix in three separate windows covering the surface, plunge and underwater tail.

## Preventing surface regressions

The encoder checks fixed [reference crops](../verification/crests) before encoding and again on decoded video. It verifies all 81 web camera transforms and lens angles, compares the three panels until the entry blur and tests the Three.js ridges against the original Unreal crops. It checks all 288 frames for motion and verifies the crossing, format and audio. A failed check leaves any previous finished film in place. To inspect another candidate and test the checker itself, run the following.

```sh
python dive/surface_check.py path/to/candidate.mp4
python tests/test_crests.py
```

The reference images are specific to this shot. Keep them independent of the candidate. A change of camera or sea state needs a separate visual review alongside the original. For another sequence, render the fixed Drift camera as a control alongside the new camera before judging differences in the ocean. Review the entry at playback speed for timing and continuity.

## Deferred shoreline study

Wait for the terrain meshes before starting. Use the supplied black-sand cove reference to compare a single swell at two boundaries. At the columnar cliffs, check spray, trapped foam, reflected water and drainage between the rocks. On sand, check a shallow advancing sheet, a scalloped foam edge, dark wet sand and backwash. The terrain needs to continue below sea level for the shallow-water transition.
