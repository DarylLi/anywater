# Any Water · Encounter

[Open the editable scenes](SCENES.md) or [download the v0.2.0 packages](https://github.com/apekshik/anywater/releases/tag/v0.2.0).

## AnyWater release cuts

Each 32-second movie opens on the full Blender dive. At 16 seconds the same camera move plays in Unreal Engine, Blender and Three.js simultaneously. The square crop follows the lead orca. In widescreen the engine credits sit beside the three bands to leave room for the dorsal fin and wake.

Build the [HD source plates](Underside.md) first, including the pod artwork, crest sequence and `out/orca/Encounter.wav`. Run from the project root with Chrome, Playwright, Python, NumPy, OpenCV, FFmpeg and ffprobe available.

```sh
node film/encounter/ceiling_export.cjs --release
python film/encounter/release_cut.py --proof 37 145 184 255
python film/encounter/release_cut.py
```

The first command regenerates the 18 mm masks and bubbles in `out/release-work/optics`. The optional proofs show the hero and comparison side by side in `out/release-work`. The final command encodes both formats from the original plates, checks every decoded frame against a reduced reference and checks motion in each panel. The two H.264 MP4s and matching JPEG covers go into `out/AnyWater-Final`. Use `--mux` to rebuild from the four encoded segments or `--deliver` to repeat verification and copy the finished files.

## [Underwater surface shaders and matched HD renders](Underside.md)

The latest comparison uses the same FFT phase, moving reflections, breaking foam and depth-dependent light in all three engines.

## [AnyWater hero and synchronized replay](Pod.md)

The closer foreground pass is available in Three.js, Blender and Unreal Engine. The 32-second cut plays the uninterrupted Blender dive first, followed by all three views together.

## Shallow-water lighting study · Three.js

[William Faucher’s X clip](https://x.com/WillFaucherVFX/status/2127460074213822474) was reviewed locally at 3840 × 2160, 24 fps. At 3.5–5 seconds a white jet trails below the surface with a smaller animal below it. At 5–8 seconds the brighter filaments sit on the near shoulder and fall away down the flank while soft shafts remain visible behind the pod. No footage, textures, audio or plug-in assets from the reference are part of the render.

Use the same matched dive, sea state plates, crest renders and low call mixes as the orca cut below. The new variant keeps the earlier frames, audio and Blender scene separate.

```sh
node film/encounter/render.cjs --light --hd
node film/encounter/render.cjs --light all
python film/encounter/edit.py --light
python film/encounter/check.py --light
```

The films are `out/Any-Water-Orca-Light-Encounter.mp4` and `out/Any-Water-Orca-Light-Release.mp4`. The silent interactive study is `out/Orca-Light.html` beside the existing sync folder. Frame numbers here start at zero in the 16-second cut.

* `photons.js` refracts a mesh of rays from the displaced waves and a short-wave spectrum. Six receivers sample the changing density of those rays between 0.62 m and 4.07 m below mean water level. `irradiance.glsl` interpolates in light space at the animated skin position, modulated by surface orientation and roughness. The caustics are independent of the pigment coordinates.
* `shafts.glsl` integrates transmitted light at 32 positions between the lens and the visible surface. `ceiling.glsl` shades the underside of the waves and links white patches to five timed events in `whitewater.js`. Each injects packets of bubbles with a lateral impulse, turbulence and size-dependent rise. The jets are art-directed particle effects.
* `shallows.js` moves the camera and two animals into the upper water column. `flyby.js` renders a third animal on a separate near pass. A 23 ms shutter, 8.5 m focus distance and 24 paired lens/time samples soften the passing animal while keeping the other two readable. Interactive playback uses eight samples. Check frames 145, 173 and 255 for light shafts, the close crossing and the shoulder highlight.
* `light.cjs` applies these changes only to this generated viewer. The native Blender, Unreal and earlier Three.js cuts retain their own shading and camera paths.

## Orca cut

The orca edit uses the same camera entry and surface comparisons as the earlier editions. Underwater the lens tilts down to a larger animal, banks gently as the whale passes, then looks back toward the surface. The animal is animated in Three.js. Its six mesh parts share the same bending spine. The model has a slower tail stroke, flexible flukes and flippers, adjusted flank and eye markings, and moving light from the ocean surface.

The procedural material in `orca_skin.glsl` uses the original mesh coordinates in metres so the pigment, relief and scars bend with the animal. The moving light pattern uses world coordinates. The shader filters fine detail with the projected pixel footprint. The original GLB stays intact.

The eye, mouth, patch edges and subtle surface wear were informed by underwater photographs from [SDM Adventures](https://sdmdiving.com/wildlife-blog/tag/orca%2Beye%2Bcontact) and [Dmitry Kokh](https://www.dmitrykokh.com/orcas). The saddle and rake marks draw on the [Center for Whale Research identification guide](https://www.whaleresearch.com/orca-id). The photographs are visual references only. The markings are original to this animal.

Run `node film/encounter/render.cjs --orca --hd` for selected full-resolution frames in `out/orca-skin/proof`. Frame 255 shows the eye and flank broadside. The full render writes to `out/orca-skin/frames` and keeps the sound cache in `out/orca`.

After building the matched dive and titles, run the following from the repository root. The sea state plates are shared and can be reused when already rendered.

```sh
node film/encounter/states.cjs
node film/encounter/render.cjs --orca all
python film/encounter/sound.py --orca
python film/encounter/edit.py --orca
python film/encounter/check.py --orca
```

The clean shot is out/Any-Water-Orca-Skin-Encounter.mp4. The wipe reel is out/Any-Water-Orca-Skin-Release.mp4. Both use 24 fps at 1920 × 1080. The silent WebGL preview is out/Orca-Skin.html and uses the adjacent sync folder. The sound, foreground air, end fades and comparison graphics are added to the movies in post.

The [Innerscene killer whale](https://www.innerscene.com/tools/library/3d-parts/killer-whale-orca-d98788fe) is a [CC0](https://creativecommons.org/publicdomain/zero/1.0/) model. The original file is orca.glb. The animation and shading are in orca.js. The three calls come from [Transient Killer Whale Vocalizations](https://www.nps.gov/glba/learn/nature/soundclips.htm), recorded in Glacier Bay by NPS / C. Gabriele. The edit slows three short hydrophone passages to 26%, 42% and 29% of their original speed, filters the upper harmonics, then pans them over the [recorded ocean](../recordings/README.md). The calls are deliberately lower than the original recordings. The isolated track is `out/orca/Orca-Calls.wav`.

To refresh the packed soundtrack of an existing scene after changing the mix, run `blender -b --factory-startup --python-exit-code 1 -P film/encounter/blender_orca.py -- --load --pack`.

## Cycles orca cut

Open `out/orca-skin/Orca-Underwater.blend` in Blender 5.2. It opens on frame 256, the broadside view. The 4K pigment, roughness and height channels are packed into the file along with the HDR sky and stereo soundtrack. The surface reads `../submerge/ocean.mdd` relative to the blend file. Keep that file alongside the project if moving it.

`bake_orca.cjs` evaluates the same skin shader in UV space, including gutters along the UV seams. It also exports the 65 spine samples and world transform for every movie frame. Blender welds the mesh across UV seams, interpolates the spine deformation with absolute shape keys every six frames, and keys the camera, animal and lens. The underwater lens is slightly longer to approximate the Three.js viewing angle after its lens distortion. The ocean cache slows after entry so the 288 frames of surface motion last through the extended shot.

Start with the Three.js orca frames, the matched Blender dive and the native crest plates. Run these commands from the repository root with Blender 5.2 on the path.

```sh
node film/encounter/bake_orca.cjs
blender -b --factory-startup --python-exit-code 1 -P film/encounter/blender_orca.py -- --frames 255 225 294 181
blender -b --factory-startup --python-exit-code 1 -P film/encounter/blender_orca.py -- --load --movie
python film/encounter/cycles_edit.py
```

The first Blender command builds the project and renders 16-sample stills. The second reopens the saved scene and writes 5-sample 1080p animation plates. It resumes from existing JPEGs in `out/orca-skin/blender-frames`. Use a new or empty plate folder after making changes. Blender and file numbering differ by one. Blender frame 256 is `0255.png`.

The final edit `out/Any-Water-Orca-Blender.mp4` uses the approved Blender crest plates for frames 0–80. The scene contains the underwater ocean, lights, drifting particles and animated animal. The edit adds the entry cloud, nearby bubbles, glow and field recordings. It checks the encoded opening against the saved Blender wave references, compares underwater frames to the Cycles plates and checks the audio stream against the Three.js orca film.

## Earlier beluga cut

Two independent editions leave the vertical comparison intact. Encounter runs 16 seconds. The three-second opening uses the matched Three.js surface. The lens crosses at 3.35 s, a beluga whistle sounds near 5 s, then the camera tilts downward and follows the animal back toward the light.

Release runs 23 seconds. The first wipes move between the Three.js Harbor, Windsea and Squall profiles in profiles.json. The next section wipes from that live ocean to the recorded Drift shot and then between Unreal Engine, Blender and Three.js at the same frame. Only the Three.js camera continues underwater with the animal. This edit compares the three sea states and the three renderers in separate sections.

## Build

Follow the [matched dive guide](../../dive/README.md) first, including the native and browser surface captures and titles. Use the same Python environment, local Chrome, Node and FFmpeg. From the repository root run the following.

```sh
node film/encounter/render.cjs all
node film/encounter/states.cjs
python film/encounter/sound.py
python film/encounter/edit.py
python film/encounter/check.py
```

The MP4 files are out/Any-Water-Encounter.mp4 and out/Any-Water-Release.mp4. The check decodes both films, compares the sound against the WAVs, checks five moving split positions, tests the clean surface against the fixed reference crops and saves a review sheet. The intermediate out/Encounter.html is a silent WebGL preview. It requires out/sync next to it. The close bubble pass, final sound, fades and wipe graphics are added in the edit.

## Credits

The [Innerscene 4.5 m beluga](https://www.innerscene.com/tools/library/3d-parts/beluga-4-5-m-281e30a0) is supplied under [CC0](https://creativecommons.org/publicdomain/zero/1.0/). The included GLB is the original mesh and texture. The swimming motion, lighting and camera path are implemented in swim.js.

The voice uses excerpts from [Beluga Vocalizations, NOAA Fisheries](https://www.fisheries.noaa.gov/resource/outreach-materials/beluga-vocalizations), recorded in passive towed hydrophone pilot studies with Dr. T. Akamatsu of the Japan National Research Institute of Fisheries Engineering. The script retrieves the source into the render cache and verifies its digest. It reduces tow noise, selects three phrases and places them in stereo at their original pitch. The [sea recordings](../recordings/README.md) were mixed separately. The sounds come from different sessions and locations.
