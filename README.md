# Any Water

A live Three.js ocean and a 20-second wave study in Unreal Engine, Blender and Three.js. The comparison uses one moving camera, so you can follow the same crest as the renderer changes.

[![Unreal Engine and Blender at the same instant](media/wipe.jpg)](https://github.com/apekshik/anywater/releases/download/v0.1.0/Any-Water-X.mp4)

[Download the widescreen film](https://github.com/apekshik/anywater/releases/download/v0.1.0/Any-Water-X.mp4) · [Vertical film](https://github.com/apekshik/anywater/releases/download/v0.1.0/Any-Water-Matched.mp4) · [All downloads](https://github.com/apekshik/anywater/releases/tag/v0.1.0)

The films, still and Compare viewer show the original v0.1.0 Unreal render, which used four EasyWaterscape assets. The current Unreal scripts generate their own water grid, ripples, foam pattern and cloud noise. See [the dependency history](NOTICES.md).

## Try it locally

Clone the repository or download its source ZIP and extract it. The two main demos open directly from disk in Chrome. Neither requires a build or a server.

| Open locally | What you can do |
| --- | --- |
| [index.html](index.html) | Choose **Harbor**, **Windsea** or **Squall**. Click the water to splash, pause the simulation or turn camera buoyancy off. |
| [Compare.html](Compare.html) | Choose two renderers and drag the divider. Space toggles playback. Arrow keys step through the 480 frames. This viewer uses the included compact movie. |
| [Matched.html](Matched.html) | Render the shared shot in WebGL 2. First extract [Matched-Three.zip](https://github.com/apekshik/anywater/releases/download/v0.1.0/Matched-Three.zip) into the repository root. Check that `out/sync/drops.js` exists. |

The live ocean runs a four-cascade GPU simulation with a simpler analytic fallback. The matched replay needs floating-point render targets. It reads about 1 GB of recorded wave and spray data locally.

## Use the water in a scene

**Blender 5.2** · Open [Drift-Matched.blend](https://github.com/apekshik/anywater/releases/download/v0.1.0/Drift-Matched.blend) for the cinematic shot. For a reusable surface, download [Harbor](https://github.com/apekshik/anywater/releases/download/v0.1.0/Harbor.blend), [Windsea](https://github.com/apekshik/anywater/releases/download/v0.1.0/Windsea.blend) or [Squall](https://github.com/apekshik/anywater/releases/download/v0.1.0/Squall.blend) and use **File → Append → Collection**. Keep the water and spray together.

**Unreal Engine 5.8** · The [Unreal scripts](unreal/) build the live ocean in a blank project using built-in editor plugins. The optional matched shot also reads the Blender simulation bake. See the [build guide](BUILD.md#unreal-engine).

**Three.js** · Edit [profiles.json](profiles.json), [the live shader](web/fft.js) or [the replay](web/sync.js). The build regenerates the standalone HTML files.

## How closely do the waves match?

The camera follows a virtual hull. In the filmed shot, 91 probes drive its heave, pitch and roll. A separate nine-probe camera follows the live browser ocean. There is no visible boat.

The three filmed views share the near-field displacement, whitecap history and spray timing. The packed field covers about 30 metres on each side. Blender evaluates its own ocean at long range, while Unreal and Three.js transition to the same 35 analytical waves. Lighting, capillary ripples and shading remain renderer-specific.

The [transfer check](verification/surface.json) measured a maximum height error of 1.38 cm at sampled vertices. The [camera check](verification/camera.json) measures projected coordinates, not visual similarity. The [build guide](BUILD.md) explains how to repeat them.

## Credits

The browser ocean comes from the author's FPS project, [glory-or-death](https://github.com/apekshik/glory-or-death/blob/2d8aae2e7b09f4c605b950ff10f2d75d5a7905d3/web/src/sea.js). It includes work from Ultra Water by Humpalumps and Hash without Sine by Dave Hoskins. See [third-party notices](NOTICES.md).
