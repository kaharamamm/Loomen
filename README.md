# Loomen

**A wiring helper for SPECS glasses: look at a cable to see what it does, and where it goes.**

[![The press and its console, with the title Loomen](docs/media/loomen-title-v1.jpg)](https://youtu.be/f7F67HR7Pm8)

**[Watch the video](https://youtu.be/f7F67HR7Pm8)** (1 min 10 s, with sound) · [Contest entry on Devpost](https://devpost.com/software/loomen-cm5vpd)

Open up a machine and every cable looks the same. Which ones carry dangerous voltage? Where does the loose one go? Loomen puts the answer on the cable itself, while both hands stay on the work.

It is for apprentices, and for anyone new to a machine cabinet. This version is a trainer on a virtual machine at real size: a small bench press that breaks concrete samples. Wire it up correctly and it really runs.

> **On a real machine: power off first, and have it checked by a qualified person.** Loomen cannot sense electricity. A cable without a warning mark is not a safe cable.

![A loose cable is picked up, tried in the wrong place, then plugged in](docs/media/loomen-plug-in-v1.gif)

## What it does

| | |
|---|---|
| ![Four cables lit, each with its label](docs/media/loomen-cables-lit-v1.jpg) | **Look, and it lights up.** Look at a cable for a second, or point and pinch. It lights up from end to end, also behind other parts, with a label that says what it does and warns about dangerous voltage. Each cable you light stays lit until you pinch it again or press *Clear all*. |
| ![A loose cable with two places marked](docs/media/loomen-both-places-v1.jpg) | **Pick up a loose end.** The places it can go light up. When both ends are loose, both places do. |
| ![A plug at the wrong place, in red](docs/media/loomen-wrong-place-v1.jpg) | **Wrong place? It says why.** The cable turns red, will not go in, and one line gives the reason. |
| ![The press during a test](docs/media/loomen-press-v1.jpg) | **See it run.** When all four ends are in, Start unlocks. The press comes down, the load climbs on the machine's own screen, and the cylinder breaks. |

All pictures were recorded live in the Lens Studio preview.

## Try it

You need [Lens Studio](https://lensstudio.com/download) 5.26 (the version it was made with). No glasses needed.

1. Clone this repository and open `Loomen.esproj`.
2. In the Preview panel choose the interactive preview and a SPECS device.
3. Move with W, A, S, D, look around with the right mouse button. A click is a pinch.
4. Light a few cables, connect the four loose ends, then press Start on the console.

## How it is made

- Lens Studio 5.26, TypeScript, Snap's InteractionKit 4.0.0 for hands. Nothing else is installed.
- `Assets/Scripts/WiringHelper.ts` runs the Lens. `Cable`, `Marks`, `Panel`, `Press` and `Sounds` each own one part of what you see and hear. `TestRun.ts` holds the timing and the load curve, so the movement and the chart always agree.
- The machine is our own model, built by script in Blender ([model/](model/README.md)). Its light is baked into five textures, and the break is a physics simulation that is played back.
- Every label and warning comes from manufacturers' manuals: [wiring facts and sources](devpost/wiring-facts.md).
- The plan: [design brief](devpost/design-brief.md) and [design page](devpost/design-page.html) (download it and open it in a browser).

## What it cannot do

- It does not recognise a real machine. The Lens knows its virtual one.
- It has been tested in the preview only, not on glasses.
- The six cables are correct according to the manuals. The other wires in the cabinet are scenery, and an electrician has not checked the machine.

## Contest entry

Made for *Learn AR with SPECS*, round 3, after it opened on 22-12-2026. One thing is older: the MCVC Games logo on the top beam.

## Continue the project

[AGENTS.md](AGENTS.md) has the current state, the rules, and how to check a change.

## Licence

[MCVC Games License 1.1](LICENSE). Parts made by others keep their own licences: [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt). Made by [MCVC Games](https://mcvcgames.com).
