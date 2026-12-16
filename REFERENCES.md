# Reading the water

## Dive

The study runs for 12 seconds at 24 fps. Frame numbers below start at zero. The footage and photographs are references only. The images and stereo mix come from the simulation and synthesizer.

| Where to look | What to check | Source |
| --- | --- | --- |
| Frames 70–96 | A swell fills the lens, air interrupts the view, then the bubbles separate as the camera sinks. | [Frank Litschel’s above and below water footage](https://www.pexels.com/video/dynamic-ocean-waves-and-underwater-motion-40565060/) and [breaking water viewed from below](https://www.pexels.com/video/underwater-ocean-waves-captured-in-motion-31317526/) |
| Frames 108–168 | Light shafts emerge in the water before the camera points directly at the sky. | [Jun Ho Lee’s underwater light footage](https://www.pexels.com/video/underwater-ocean-view-with-sunlight-rays-32790667/) |
| Frames 200–287 | The bright sky breaks into islands at the edges. The surrounding underside reflects darker water. | [David K. Lynch and Simon Higton’s photograph of Snell’s window](https://epod.usra.edu/blog/2020/03/encore-snells-window.html) |

### How the shot works

The camera samples the displaced surface, including sideways motion, to measure its depth. The front and back of one mesh share the same waves. For a flat surface with a refractive index of 1.333, the sky spans about 97 degrees underwater. [Snell’s law and total internal reflection](https://cs184.eecs.berkeley.edu/su25/assets/lectures/17-advanced-material-modeling.pdf#page=19) give the boundary. Each wave changes the local normal and therefore changes where sky is visible.

[GPU Gems on water caustics](https://developer.nvidia.com/gpugems/gpugems/part-i-natural-effects/chapter-2-rendering-water-caustics) describes how refraction concentrates sunlight. Here the shader projects rays through the simulated slopes onto a virtual plane at 2.8 metres below mean level. Overlapping triangles add light. The shader samples the resulting field along the viewing ray and applies separate attenuation to red, green and blue. The depth response follows the qualitative account of absorption and scattering in [NOAA’s ocean optics material](https://spo.nmfs.noaa.gov/sites/default/files/pdf-content/mfr2732.pdf#page=2).

A single projection plane approximates focusing at multiple depths. The lens pass adds radial glow and a short loss of contrast at entry. Bubble trajectories, attenuation and exposure are art-directed. This is a real-time approximation with no spectral calibration or coupled air simulation.

## Breakwater

Compare the wall strike at about 4.2 seconds with [a filmed seawall impact](https://www.pexels.com/video/dramatic-ocean-waves-crashing-on-seawall-36182503/). Track how long the sheet stays connected before breakup, where the spray reaches its apex and when the last droplets return. [The vertical seawall experiments](https://www.mdpi.com/2077-1312/12/12/2149) provide a sequence for separating those stages.

For the boat, compare how the hull heels and recovers in [footage of fishing boats riding waves](https://www.pexels.com/video/fishing-boats-swaying-on-waves-9246618/). [MIT’s hydrostatics reading](https://ocw.mit.edu/courses/2-996-sailing-yacht-design-13-734-fall-2003/6d52581f5ae04fc1b0df4910226a742e_hydrostat_reading.pdf) gives the basis for restoring moments. The [prototype notes](interactions/README.md) describe its constrained motion and one-way coupling.
