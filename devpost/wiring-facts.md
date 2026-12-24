# Wiring facts used in the Lens

Written in our own words, checked on 22-12-2026. Every label and warning in the Lens must trace to a line here.

**Sources**
- **S** = SureServo2 SV2A servo drives, instruction sheet and quick start, AutomationDirect: https://cdn.automationdirect.com/static/manuals/sureservo2/inserts/ss2driveqsg.pdf
- **M** = MELSERVO MR-J4-B servo amplifier instruction manual, SH(NA)030106-U, Mitsubishi Electric: https://dl.mitsubishielectric.com/dl/fa/document/manual/servo/sh030106/sh030106u.pdf

- **T** = MTS Criterion Series 40 product manual, MTS Systems (screw-driven test press): https://www.nmt.edu/academics/mtls/faculty/mccoy/docs/mts/MTS-Criterion-40-Product-User-Manual.pdf

## The press
- T: an AC servo motor sits in the base and turns the lower ends of two ball screws through belts and pulleys; the screws move the crosshead up or down. A load cell sits at the crosshead, and there are limit switches, limit stops and an emergency stop.
- M: a motor that moves a vertical load should have a brake for holding it. That gives our brake cable its job.
- Public pages of test machine makers were looked at for what such machines do (servo motor, load cell, moving table, two columns). Nothing of their shapes, colours, logos, photos or text is used.
- Our own simplifications: one safety relay, one breaker, no contactor, no guard door. The extra wires in the ducts are scenery and follow no circuit diagram. The numbers in the test (39.3 kN peak on a 50 x 100 mm cylinder, 20 MPa) are made up but fit each other. The sizes are typical, not taken from one product.

## The six cables

| Cable | From | To | What it is for | Mark | Source |
|---|---|---|---|---|---|
| Mains | supply | drive, mains input | Powers the drive | dangerous voltage | S (R, S, T input), M (main circuit connector) |
| Motor power | drive, motor output U V W | motor | Turns the motor | dangerous voltage | S, M (output goes directly to the motor) |
| Encoder | motor | drive, encoder input | Tells the drive how the motor is turning | none | S (encoder cable from motor to the drive), M |
| Brake | 24 V supply | motor | 24 V releases the brake that holds the shaft | none | S (24 V releases it), M (made for holding, not for stopping) |
| Safety stop (STO) | safety relay | drive, STO input | Lets a safety circuit stop the drive | none | S (safety relay recommended; must be possible to trigger before power is on) |
| Communication | controller | drive, network port | Carries commands to the drive | none | M (commands come from a controller over the network) |

Only three of the six reach the motor: motor power, encoder and brake.

## Changed from the brief
The brief had "24 V with safety stop" as one cable and the brake as another. In the manuals the brake is fed by 24 V and the safety stop is its own input, so the six above are the clearer set.

## Warnings the Lens may show
- Mains brought to the motor output: "Mains here can damage the drive." S says it can damage the drive and cause injury or fire.
- Motor power brought to the mains input: "This is the way in for mains. The motor cable goes to U V W."
- Any other wrong place: "Not here." plus what that place is for. No danger claim, because no source was read for each pair.
- Before touching anything real: power off, wait the time in your drive's manual, have it checked by a qualified person. The waiting time differs (S: 10 minutes, M: 15 minutes), so the Lens gives no number. Both say to check that the charge lamp is off; M also asks for a voltage test.

## Not covered
- The lack of a "dangerous voltage" mark never means a cable is safe to touch.
- Shields, earth wires, cable distances and wire sizes are left out. S asks for power and signal cables at least 30 cm apart, so the tight bundle in the Lens shows a messy real machine, not good practice.
- Connector shapes and positions differ by maker. The Lens uses a made-up drive.
- Nobody who wires machines has checked this yet.
