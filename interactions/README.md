# Breakwater

From the Any Water root, run `node interactions/run.cjs` and visit http://127.0.0.1:8137 in Chrome. Space pauses the six-second study. The first load transfers a 135 MB slice over localhost. The viewer needs the existing Three.js installation and out/fields/Field1.tga from the recorded ocean.

## Reproduce

- Run **node interactions/test.mjs** for the physics tests, independent of the ocean bake.
- Run **node interactions/run.cjs still** for five JPEGs, or **node interactions/run.cjs movie** for a 24 fps H.264 clip, individual frames and motion.json. Capture uses the repository's Playwright installation, Chrome and FFmpeg on PATH.
- Run **node interactions/test.mjs --movie** after capture to check the motion log. Outputs stay under out/interactions.

## Mechanics

Coordinates are metres, Y up, with atlas rows increasing along Z. Frame 18 in the output folder is recorded frame 318 (zero based). The boat crests around 2.83 s. Look for the main wall strike around 4.2 s and falling spray around 5 s.

Ocean.update reconstructs the displaced vertices. Ocean.sample returns height h and velocity u toward the wall. Spatial weighting favors higher points in folds. Velocity uses a centered 6-frame difference at the same material vertex. The shader uses the recorded foam channel and a separate texture for returning water.

Hull.advance takes a callback (x,z) returning {h}. Supply samples at 24 Hz. Each of 175 columns contributes displaced volume and pressure damping relative to the changing surface. Five semi-implicit steps integrate lift and moments around the flotation equilibrium. The 5.2 m workboat holds position and heading. The small-angle approximation loses accuracy on steep crests. The rendered hull approximates the hydrostatic sections.

Break.advance takes a callback (x,z) returning {h,u}. The current layout samples a straight wall at Z = -1.5 starting at X = 3.8. Only incoming elevated water launches a sheet. Neighboring launches form triangles until separation or age breaks them up. Droplets have gravity, drag and random spread. Returning droplets seed decaying foam. Launch speed and mist size are artistic parameters. The surface drives both systems one way. There is no reflected wave, volume conservation, deck flooding or free horizontal motion.
