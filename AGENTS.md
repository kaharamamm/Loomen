# Loomen: start here

Loomen is a Lens for SPECS glasses that shows what each cable in a machine does and where a loose one goes. This version is a trainer on a virtual press. [README.md](README.md) describes it for people.

## State (24-12-2026)

- Version 1. The Lens, its sounds and the contest video are finished and approved by the owner.
- Entry for *Learn AR with SPECS*, round 3. Open until 26-01-2027 01:00 Istanbul time. [Submitted](https://devpost.com/software/loomen-cm5vpd) on 24-12-2026; the entry can be edited until then.
- The [video](https://youtu.be/f7F67HR7Pm8) is on YouTube. Next: wait for the results, about 04-02-2027.
- Not done: tested on real glasses; wiring checked by an electrician; an About part inside the Lens (version, licences).

## Where things are

| Place | What |
|---|---|
| `Loomen.esproj`, `Assets/Scene.scene` | The project and its scene. One object, "Wiring helper", builds everything at start |
| `Assets/Scripts/` | `WiringHelper` runs the Lens; `Cable`, `Marks`, `Panel`, `Press`, `Sounds`; `TestRun` (timing and load curve of one test, part of the Lens); `Shapes` (small meshes); `PressData` (made by `model/lens.py`) |
| `Assets/Models`, `Assets/Textures`, `Assets/Sounds` | The machine, its baked light and panel pictures, the sounds |
| `model/` | Blender scripts that make the machine |
| `devpost/` | Design brief, design page, wiring facts. The contest needs this folder in the root |
| `docs/media/` | Pictures for the README |

## Rules

- Never say or suggest that a cable is safe to touch. Glasses cannot sense electricity. Keep the reminder "power off first, and have it checked by a qualified person".
- Every label, place and reason must trace to a line in `devpost/wiring-facts.md`, which cites a maker's manual.
- The machine stays generic: no other company's name, logo, drawings, photos or screens.
- Colour is never the only sign: danger has a bolt, a wrong place a cross, an open place corner brackets.
- Change `Loomen.esproj` and `Scene.scene` through Lens Studio, not by hand. Lens Studio adds its own block to `.gitattributes` and `.gitignore`; leave it there. Never commit `.mcp.json` or `spk_debug_key.pem`.
- The owner decides on the look, on releases, on making this repository public and on submitting.
- Commits carry no credit lines for assistants or tools.

## Check a change

1. Open `Loomen.esproj` in Lens Studio 5.26 and recompile the TypeScript. No errors.
2. Refresh the preview. The log ends with `[Wiring] ready, 4 ends to connect`. Two or three "deprecated" warnings are known.
3. By hand: light two cables, clear one, clear all; bring the mains plug to the motor output (red, with a reason); connect all four ends; press Start and watch the cylinder break; press Raise.
4. The automatic tests (LEAF) are kept outside this repository, with the contest notes. All 9 passed on 24-12-2026 on the same scripts.

Units are centimetres. x is right, y up, z towards the viewer.
