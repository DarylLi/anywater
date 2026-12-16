# Any Water · Encounter

## Orca cut

The orca edit uses the same camera entry and surface comparisons as the earlier editions. Underwater the lens tilts down to a larger animal, banks gently as the whale passes, then looks back toward the surface. The animal is animated in Three.js. Its six mesh parts share the same bending spine. The model has a slower tail stroke, flexible flukes and flippers, adjusted flank and eye markings, and moving light from the ocean surface.

After building the matched dive and titles, run the following from the repository root. The sea state plates are shared and can be reused when already rendered.

```sh
node film/encounter/states.cjs
node film/encounter/render.cjs --orca all
python film/encounter/sound.py --orca
python film/encounter/edit.py --orca
python film/encounter/check.py --orca
```

The clean shot is out/Any-Water-Orca-Encounter.mp4. The wipe reel is out/Any-Water-Orca-Release.mp4. Both use 24 fps at 1920 × 1080. The silent WebGL preview is out/Orca.html and uses the adjacent sync folder. The sound, foreground air, end fades and comparison graphics are added to the movies in post.

The [Innerscene killer whale](https://www.innerscene.com/tools/library/3d-parts/killer-whale-orca-d98788fe) is a [CC0](https://creativecommons.org/publicdomain/zero/1.0/) model. The original file is orca.glb. The animation and shading are in orca.js. The lead call is from the [NPS Killer Whale Sound Gallery](https://www.nps.gov/subjects/sound/sounds-orca.htm), recorded in Glacier Bay National Park and Preserve, Alaska. The two later calls come from the [Glacier Bay offshore killer whale recording](https://www.nps.gov/glba/learn/nature/soundclips.htm), credited to NPS / C. Gabriele. The recordings are cached under out/orca. The edit uses the original call pitches with noise attenuation, filtering and stereo placement over the [recorded ocean](../recordings/README.md).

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
