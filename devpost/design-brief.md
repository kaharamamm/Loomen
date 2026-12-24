---
status: approved
---

# Design brief: Loomen

<!-- Filled in by plan-lens from the owner's interview on 22-12-2026. Values the owner did not choose are marked (default). -->

## The one spatial moment
I'm standing at a machine with a lot of cables very close to each other, trying to guess which ones are electrical, so I don't touch those, and which ones I need to connect to the motor. I look at a cable and it lights up along its whole route with a label saying what it is for. I pick up a loose cable and the places it can go light up. When the last one is in, I press start and the motor turns.

## Change asked for by the owner on 22-12-2026
More detailed and more real: real parts, real cable management, and something that moves, such as a press. The owner called version 2 "awesome" and asked for more; version 3 "overall looks good", with six fixes; version 4 "everything is good" except the chart; version 5 (load-time chart) "its good"; version 6 (no console logo, the broken cylinder really falls) "looks good very good"; version 7, with details seen on real machines, was approved on 23-12-2026 and built. Where it differs from the text below, this part counts:
- The machine is a small unbranded screw press with its cover off. The servo motor turns two screws, the crosshead comes down and breaks a concrete cylinder (5 x 10 cm). The six cables and all the steps stay the same.
- It stands on its own bench, about 1.5 m away, so all of it fits in the narrow view of the glasses. The user steps in to about 70 cm for the wiring.
- Start is on the machine's own panel. While it runs, the panel shows a load-time chart (load in kN up, time in seconds across), live values and the peak. The chart starts when the plates touch the sample: a short soft start, a straight climb at 0.25 MPa per second, a slight bend near the peak, then a sharp drop when the sample breaks. The broken pieces fall and land on the lower plate and the base, played back from a baked physics simulation. A real test takes about 90 seconds; the Lens plays it sped up. It is laid out like a real test machine panel; only Start, Stop and Raise work.
- The case is full: open cable ducts, terminal blocks, load cell board, earth bar and about 33 extra wires. They are scenery: only the six cables light up and get labels.
- The screen and the emergency stop sit on a separate desk console beside the press, joined to it by three cables.
- MCVC Games (the owner's own studio) is the brand on the top beam. No logo on the console (the owner took it off on 23-12-2026).

## Why it belongs on glasses
- Uses: shares your view, draws in the world, leaves your body free.
- Why it's better than the phone or laptop version: the label and the route sit on the cable itself, among many that look the same, while both hands stay on the wiring.

## Product or overlay
- Type: overlay in real life; in this version a trainer on a virtual machine.
- What the real version would sense: which cable is which, and which one is in your hand.
- Stand-in for the preview: a virtual motor, drive and cables at real size. The Lens already knows every cable. Picking up a virtual cable stands in for having a real one in your hand.
- The machine is generic: no company name, brand, drawings or photos.

## Where things live
- Where the user is looking during the main task: slightly down, at the cables between the drive and the motor.
- Machine: drive and motor 20-30 cm apart, on a virtual bench (default), about 70 cm in front of the user (default) and a little below eye level (default), so all of it fits in the narrow view.
- Cables: six (default), very close together, some going under the motor or behind it to the drive. Each about 1 cm thick (default).
- The six (default, checked in makers' manuals): mains input, motor power, motor sensor (encoder), motor brake, safety stop, communication. Checked on 22-12-2026, see wiring-facts.md: the 24 V feeds the brake, and the safety stop is a cable of its own.
- Label: beside its own cable, facing the user.
- Control panel: a plain virtual panel beside the machine, with one big start button.
- "Clear all" button: beside the machine (default).

## Hands and input
- Light a cable: keep looking straight at it for about 1 second (default), or point at it and pinch. "Looking" means where the head points, the middle of the view.
- Stack: each cable you light stays lit, so you can collect the ones you want to know.
- Clear one: pinch a lit cable again (default).
- Clear all: pinch the big "clear all" button (default).
- Connect: grab a loose cable end, drag it to a lit place, let go. One end at a time.
- Start: pinch the start button on the panel.
- Targets are big and highlight when aimed at. The touch area is wider than the cable, but neighbours must not overlap.
- Voice (if any) and the button that does the same job: none.

## When things show
- Cable highlight and label: show when you light the cable, hide when you clear it. The whole route lights up, also where it runs under or behind the motor.
- The label says what the cable is for. Cables that normally carry dangerous voltage are marked as such.
- Loose cable with both ends free: when picked up, its label and both places it can go show.
- Cable with one end in: when picked up, its label and only the place(s) left for the other end show.
- Wrong place: red highlight and an error icon. The cable does not plug in (default) and one short line says why (default).
- Start works only when every cable is in the right place (default). Then the motor turns, the lights turn on and the panel comes on. The panel shows that the motor is on and the sensor is reading.
- If something needs attention out of view: none needed, everything fits in one view.

## Done criteria
Each one can be checked in Lens Studio's preview.
1. Looking at a cable for a moment, or pointing at it and pinching, lights its whole route and shows its label. Lighting a second cable keeps the first one lit.
2. Pinching a lit cable clears only that one. "Clear all" clears every cable.
3. Picking up a fully loose cable lights two places. Picking up a cable with one end in lights only what is left. A right place takes the cable.
4. A wrong place turns red with an error icon and a short reason, and does not take the cable.
5. With every cable in place, pressing start on the panel brings the press down until the cylinder breaks, with the lights on and the position and load changing on the panel.

## Out of scope
- Recognising a real machine or a real cable.
- Reading a real sensor, starting a real motor, or connecting to the real panel or web app.
- Head shake to clear: turning from cable to cable could set it off by mistake.
- Testing the machine's switches one by one. Named by the owner as a real-life check; left out to keep the ending short (default).
- Teaching how to ground cable shields: makers disagree.

## Risks and open questions
- Safety: glasses cannot sense electricity. The Lens never says a cable is safe to touch. It says to switch the power off and have it checked by a qualified person.
- Every label, place and reason must come from a manufacturer's manual before it is built. The passages that matter were read in three manuals (wiring-facts.md). Ideally someone who wires machines checks it too.
- Lighting by looking may add cables the user did not mean to add, because they are so close. Try different times in the preview.
- Cables close together may be hard to pinch one by one. Tested with the mouse and with simulated hands in the preview on 24-12-2026; not yet on glasses.
- Feel unproven without glasses: real hand tracking on thin cables, comfort, readability.
- Contest rules read on 22-12-2026: the video must be under 2 minutes, whatever the note at the end of this file says.
- The look: approved by the owner on design-page.html version 7, 23-12-2026.
- Name: Loomen (loo-men), chosen by the owner on 23-12-2026. A wiring loom is a bundle of cables; lumen is light. Only a quick web search was done, no legal check.

## Build notes for CLAD
- Build for SPECS so it runs and can be demonstrated in Lens Studio's preview. No SPECS device is available.
- Use Spectacles Interaction Kit (SIK) and UI Kit for all interactions, so they work with the mouse in Interactive Preview and with LEAF.
- Build any stand-in exactly as described above, and keep it obvious in the scene.
- Use real-world scale in centimeters. Keep content inside the user's view during the main task.
- The display is additive: black renders as transparent. Don't rely on black or very dark content to be seen; keep text light and readable from where the user stands.
- Get the basic flow working first, then add detail.
- Write LEAF scenarios for each done criterion, run them in preview, and report which pass. Say which criteria have no test.
- Don't record, identify, or follow people.

## After the build: judge it
This part is for you, after CLAD finishes.

1. **Does it work?** Ask your agent which LEAF tests passed and which done criteria have no test.
2. **Walk around it.** Open the preview in Interactive Preview. Use WASD to move, Q and E to go down and up, and right-drag (or hold Shift) to look around. Clicking acts as a pinch. Stand where a user would and look at the task.
3. **Ask the three questions.**
   - Does it use what I'm looking at?
   - Does it put something in my space, where it belongs?
   - Does it free my hands or let me keep my eyes up?
   - Would it be just as good on a phone? If so, what would make it need the glasses?
4. **Check comfort.**
   - Everything I need is in view while I do the task. Nothing sits at the edges, behind me, or stuck to my face.
   - Every control is within reach of someone standing there.
   - Text reads easily from where I stand. No dark UI disappearing.
   - Things show when needed and get out of the way.
5. **Label what you know.** Write "logic proven" next to anything the tests and preview show working, and "feel unproven" next to anything only real glasses could tell you (comfort over time, real hand tracking, real recognition).
6. **Fix with design notes, not code.** Tell your agent what to change in design terms, for example: "Move the step card 15 cm lower and next to the pan. Make the Next button twice as big. Re-run the tests." If a fix takes under a minute, like nudging a panel, do it yourself in the scene.
7. **Submit.** Record a video under 3 minutes of your Lens in the preview, public on YouTube. Make your repo public with your Lens Studio project and this `devpost/` folder. Details are on the hackathon site: https://learn-specs.devpost.com/resources
