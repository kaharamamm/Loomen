# The press model

Our own model, built by script in Blender 5.2. No outside models or textures.

- `press.py` builds the machine: `blender -b -P press.py -- out glb` for the 3D file, `-- out check` to list any cable that touches metal or another cable, `-- out fall` to run the physics of the break once and save it in `fall.json`.
- `press.py -- out/<folder> lens` (with `lens.py`) bakes the light and prepares the parts for the Lens. `light.py` and `tone.py` then write the pictures and the model into the Lens project (`<folder> <Assets folder>`).
- `run.py` holds the timing of one test and the load curve. The movement and the chart both read it.
- `compose.py` draws the panel pictures and the labels of the design page.

`Assets/Models/PressModel.glb`, `Assets/Scripts/PressData.ts` and the `light-*.png` textures come from here. Change the model here, not there.
