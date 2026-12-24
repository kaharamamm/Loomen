// Wiring helper: look at a cable to learn what it is, plug in the loose ends, then start the press.
// Lengths are centimetres in machine space: x right, y up from the bench, z towards the viewer.
import {Interactable} from "InteractionKit.lspkg/Components/Interaction/Interactable/Interactable"
import {DragInteractorEvent, InteractorEvent} from "InteractionKit.lspkg/Core/Interactor/InteractorEvent"
import WorldCameraFinderProvider from "InteractionKit.lspkg/Providers/CameraProvider/WorldCameraFinderProvider"
import {Cable, CableInfo, Place} from "./Cable"
import {corners, face, Label, PLATE, pressArea, WHITE, words, WrongSign} from "./Marks"
import {Panel} from "./Panel"
import {PRESS} from "./PressData"
import {Press} from "./Press"
import {Sounds} from "./Sounds"
import {clamp, Flat, picture, smooth, V, visual} from "./Shapes"
import {END_U, PEAK_U, CONTACT} from "./TestRun"

const LOOK_SECONDS = 1
const LOOK_DEGREES = 1.1
const LOOK_RANGE = 115 // looking lights cables only from close by
const WRONG_SECONDS = 0.25 // a plug that only passes a wrong place stays quiet:
const WRONG_SPEED = 12 // it must be there this long and move slower than this, cm a second
const CATCH = 2.7 // how near a plug must be to a place, seen from the eye

// Every line here comes from devpost/wiring-facts.md
const CABLES: CableInfo[] = [
  {key: "mains", name: "Mains", use: "Supply to drive, dangerous voltage", danger: true, color: "#FFD23F", ends: ["", "mains"], start: [true, false]},
  {key: "power", name: "Motor power", use: "Drive to motor, dangerous voltage", danger: true, color: "#FF9F1C", ends: ["power", "mpower"], start: [false, true]},
  {key: "enc", name: "Encoder", use: "Tells how the motor turns", danger: false, color: "#5EE6C1", ends: ["enc", "menc"], start: [false, false]},
  {key: "brake", name: "Brake", use: "24 V releases the shaft", danger: false, color: "#8DB9FF", ends: ["", "mbrake"], start: [true, true]},
  {key: "sto", name: "Safety stop", use: "Safety relay to drive", danger: false, color: "#BDEB4B", ends: ["", "sto"], start: [true, true]},
  {key: "comms", name: "Communication", use: "Panel to drive", danger: false, color: "#DDA8FF", ends: ["", "comms"], start: [true, true]}
]
const PLACES: {[k: string]: [string, string]} = {
  comms: ["Network port", "Not here. Commands come in here"],
  sto: ["Safety stop input", "Not here. The safety relay goes here"],
  mains: ["Mains input", "Not here. The drive gets its power here"],
  power: ["Motor output", "Not here. This feeds the motor"],
  enc: ["Encoder input", "Not here. The motor sensor goes here"],
  mpower: ["Motor power socket", "Not here. U V W comes in here"],
  mbrake: ["Brake socket", "Not here. The 24 V brake cable goes here"],
  menc: ["Encoder socket", "Not here. The motor sensor plugs in here"]
}
// Label places: x, row, and whether it sits above the cabinet's front edge or below it.
const SLOTS: {[k: string]: [number, number, boolean]} = {
  mains: [-13, 0, true],
  comms: [11, 0, true],
  sto: [-17, 0, false],
  enc: [-1, 0, false],
  brake: [15, 0, false],
  power: [-1, 1, false]
}
// The same cards up close: one row along the lower lip, one on the edge of the top plate.
const CLOSE_X: {[k: string]: number} = {mains: -10, comms: 0, sto: -12.6, power: -4.8, enc: 3.6, brake: 11.4}
const CLOSE_SIZE = 0.45
// Where the panel, the motor and the cylinder are heard from.
const CONSOLE = new vec3(34, 16, 9)
const MOTOR = new vec3(8, 12, -2)
const SAMPLE = new vec3(0, 38, 6)
// The run in order: when each sound starts, on the press's own clock (12 steps a second).
const CUES: [number, string, vec3][] = [
  [5, "motor", MOTOR],
  [CONTACT, "load", SAMPLE],
  [PEAK_U, "break", SAMPLE],
  [PEAK_U + 2.6, "fall", new vec3(0, 29, 6)]
]
const CLEAR_FAR = new vec3(22.5, 1.8, 19)
const CLEAR_CLOSE = new vec3(10, 26, 17)
const MIDDLE = new vec3(0, 10, 15)
// Big parts that hide a cable from the eye: lowest and highest corner.
const BLOCKS: number[][] = [
  [-16.3, 4.6, -13.5, -10.7, 21.4, 1.8],
  [5.1, 5.2, -4.9, 10.9, 19, 0.9],
  [-8.7, 8.6, -13, -5.1, 17, -6.2],
  [-4.6, 8, -13, -0.4, 17.6, -3.8],
  [0.6, 7.8, -13, 3, 17.8, -2.8],
  [-21, 25, -15.5, 21, 27, 15.5]
]

@component
export class WiringHelper extends BaseScriptComponent {
  @input model!: ObjectPrefab
  private baked: Material = requireAsset("../Materials/Baked.mat") as Material
  // Drawn only where something is in front of it, so the hidden part of a cable shows as dashes.
  private hidden: Material = requireAsset("../Materials/Hidden.mat") as Material
  private screen: Material = requireAsset("../Materials/Screen.mat") as Material
  private brand: Texture = requireAsset("../Textures/brand.png") as Texture
  private font: Font = requireAsset("../Fonts/BarlowSemiCondensed.ttf") as Font
  private pictures: {[k: string]: Texture} = {
    off: requireAsset("../Textures/screen-off.png") as Texture,
    ready: requireAsset("../Textures/screen-ready.png") as Texture,
    run: requireAsset("../Textures/screen-run.png") as Texture,
    end: requireAsset("../Textures/screen-end.png") as Texture
  }

  cables: Cable[] = []
  panel!: Panel
  press!: Press
  clearAll!: Interactable
  sounds!: Sounds
  /** Where the held end is over a place, or empty. */
  over = ""
  mode: "wire" | "run" | "done" | "raise" = "wire"

  private machine!: SceneObject
  private places: {[k: string]: Place} = {}
  private labels: {[k: string]: Label} = {}
  private marks: {[k: string]: {[c: string]: SceneObject}} = {}
  private sign!: WrongSign
  private clearButton!: SceneObject
  private clearFrame!: SceneObject
  private reminder!: SceneObject
  private camera!: Transform
  private held: Cable | null = null
  /** The cable whose touch area the hand is using to carry the held end, when it is not the plug's own. */
  private through: Cable | null = null
  private target = vec3.zero()
  private shown = vec3.zero()
  private lookAway: Cable | null = null
  private pointed: Cable | null = null
  private picked: Cable | null = null
  private pointedTime = -1
  private signTime = 0
  private wrongTime = 0
  private speed = 0
  private wasAt = vec3.zero()
  private u = 0
  private stopped = false
  private placed = false
  private clock = 0

  onAwake(): void {
    this.build()
    this.createEvent("OnStartEvent").bind(() => this.wire())
    this.createEvent("UpdateEvent").bind(() => this.tick(Math.min(0.1, getDeltaTime())))
  }

  // ---------- what the tests read
  cable(key: string): Cable {
    return this.cables.filter((c) => c.key === key)[0]
  }
  litKeys(): string[] {
    return this.cables.filter((c) => c.isLit).map((c) => c.key)
  }
  endsLeft(): number {
    return this.cables.reduce((n, c) => n + c.open().length, 0)
  }
  labelShown(key: string): boolean {
    return this.labels[key].root.enabled
  }
  markedPlaces(): string[] {
    const out: string[] = []
    for (const p in this.marks) for (const c in this.marks[p]) if (this.marks[p][c].enabled) out.push(p)
    return out
  }
  signShown(): boolean {
    return this.sign.root.enabled
  }
  /** World position of a place, a little in front of it. */
  placeWorld(key: string): vec3 {
    return this.machine.getTransform().getWorldTransform().multiplyPoint(V(PRESS.ports[key]).sub(this.places[key].dir.uniformScale(1)))
  }

  /** Where the picked-up end is being moved to, in the world. */
  heldWorld(): vec3 {
    return this.machine.getTransform().getWorldTransform().multiplyPoint(this.target)
  }
  cableWorld(key: string, part: number): vec3 {
    const p = this.cable(key).points
    return this.machine.getTransform().getWorldTransform().multiplyPoint(p[Math.round((p.length - 1) * part)])
  }
  get machineObject(): SceneObject {
    return this.machine
  }

  // ---------- building
  private build(): void {
    this.machine = global.scene.createSceneObject("Machine")
    this.machine.setParent(this.sceneObject)
    const flat = this.baked.clone()
    flat.mainPass.twoSided = true
    const over = flat.clone()
    over.mainPass.depthTest = false
    over.mainPass.depthWrite = false

    this.sounds = new Sounds(this.machine)
    this.press = new Press(this.model, this.machine, this.baked, this.screen)
    const brand = this.screen.clone()
    brand.mainPass.baseTex = this.brand
    brand.mainPass.blendMode = BlendMode.Normal
    visual(this.machine, "Brand plate", brand, picture(8, 3.075), 3).getSceneObject().getTransform().setLocalPosition(new vec3(-4, 58.01, 4.25))
    for (const k in PRESS.plugs) this.places[k] = {at: V(PRESS.plugs[k].at), dir: V(PRESS.plugs[k].dir)}
    CABLES.forEach((c) => {
      this.cables.push(new Cable(c, PRESS.cables[c.key], PRESS.plugMesh, this.places, this.machine, {baked: this.baked, hidden: this.hidden}))
      this.labels[c.key] = new Label(this.machine, this.font, over, c.name, c.use, c.danger, this.cable(c.key).color)
    })
    for (const c of this.cables)
      for (const p of c.open()) {
        const m = corners(this.machine, over, c.color)
        m.getTransform().setLocalPosition(V(PRESS.ports[p]).sub(this.places[p].dir.uniformScale(0.6)))
        m.enabled = false
        ;(this.marks[p] = this.marks[p] || {})[c.key] = m
      }
    this.cables.forEach((c) => {
      c.clearSpot = (k) => this.clearSpot(k)
      c.settle()
    })
    this.sign = new WrongSign(this.machine, this.font, over)
    this.panel = new Panel(this.machine, PRESS.screen, this.font, this.screen, flat, this.pictures)

    this.clearAll = pressArea(this.machine, "Clear all button", CLEAR_FAR, new vec3(8.4, 4.4, 2.5))
    this.clearButton = this.clearAll.sceneObject
    visual(this.clearButton, "Plate", over, new Flat().round(-3.9, -1.45, 3.9, 1.45, 0.36, WHITE).round(-3.74, -1.29, 3.74, 1.29, 0.28, PLATE, 1, 0.01).done(), 34)
    words(this.clearButton, this.font, "Clear all", 1.35, WHITE, "c", 35).getSceneObject().getTransform().setLocalPosition(new vec3(0, 0, 0.05))
    this.clearFrame = visual(this.clearButton, "Frame", over, new Flat().round(-4.15, -1.7, 4.15, 1.7, 0.5, WHITE).done(), 33).getSceneObject()
    this.clearFrame.enabled = false

    this.reminder = global.scene.createSceneObject("Reminder")
    this.reminder.setParent(this.machine)
    this.reminder.getTransform().setLocalPosition(new vec3(4, 68.5, 6))
    ;["On a real machine: power off first,", "and have it checked by a qualified person."].forEach((t, i) =>
      words(this.reminder, this.font, t, 2.0, WHITE, "c", 33).getSceneObject().getTransform().setLocalPosition(new vec3(0, 2.6 - i * 2.6, 0))
    )
  }

  private wire(): void {
    this.camera = WorldCameraFinderProvider.getInstance().getTransform()
    this.sounds.begin(WorldCameraFinderProvider.getInstance().getComponent().getSceneObject())
    this.cables.forEach((c) => {
      c.interactable.onHoverUpdate.add((e: InteractorEvent) => {
        this.pointed = this.pointedAt(e, c)
        this.pointedTime = this.clock
      })
      // Chosen when the pinch closes: by the time it opens, the hand is already moving away.
      c.interactable.onTriggerStart.add((e: InteractorEvent) => {
        // The hand keeps what it touched first. Sliding along a cable to its plug and closing there still means the plug.
        const end = this.endAtFingers(e)
        this.picked = end ? null : this.pointedAt(e, c)
        if (end) {
          this.grab(end[0], end[1])
          this.through = c
        }
      })
      c.interactable.onDragUpdate.add((d: DragInteractorEvent) => {
        if (this.held && this.through === c) this.dragged(this.held, d)
      })
      const letGo = (cancel: boolean): void => {
        if (this.held && this.through === c) this.drop(this.held, cancel)
      }
      c.interactable.onTriggerEnd.add(() => {
        letGo(false)
        if (this.picked) this.toggle(this.picked)
        this.picked = null
      })
      c.interactable.onTriggerEndOutside.add(() => letGo(false))
      c.interactable.onTriggerCanceled.add(() => {
        letGo(true)
        this.picked = null
      })
      c.grips.forEach((g, e) => {
        if (!g) return
        g.onHoverUpdate.add(() => {
          this.pointed = c
          this.pointedTime = this.clock
        })
        g.onTriggerStart.add(() => this.grab(c, e))
        g.onDragUpdate.add((d: DragInteractorEvent) => this.dragged(c, d))
        g.onTriggerEnd.add(() => this.drop(c))
        g.onTriggerEndOutside.add(() => this.drop(c))
        g.onTriggerCanceled.add(() => this.drop(c, true))
      })
    })
    this.clearAll.onHoverEnter.add(() => (this.clearFrame.enabled = true))
    this.clearAll.onHoverExit.add(() => (this.clearFrame.enabled = false))
    this.clearAll.onTriggerEnd.add((_: InteractorEvent) => {
      if (this.litKeys().length > 0) this.sounds.play("off", MIDDLE)
      this.clear()
    })
    this.panel.start.onTriggerEnd.add(() => this.startOrStop())
    this.panel.raise.onTriggerEnd.add(() => this.raise())
    this.panel.show("off", this.endsLeft())
    print("[Wiring] ready, " + this.endsLeft() + " ends to connect")
  }

  /** Stands the bench in front of the viewer: the machine about 1.5 m away, its middle where the eyes already point. */
  private place(): void {
    const eye = this.camera.getWorldPosition()
    const ahead = this.camera.back // a camera looks along its own back
    const yaw = Math.atan2(ahead.x, ahead.z)
    const f = new vec3(Math.sin(yaw), 0, Math.cos(yaw))
    const turn = quat.lookAt(f.uniformScale(-1), vec3.up())
    const t = this.machine.getTransform()
    t.setWorldRotation(turn)
    const down = -ahead.y / Math.max(0.3, Math.sqrt(ahead.x * ahead.x + ahead.z * ahead.z))
    const height = clamp(28 + 150 * down, 27, 58)
    t.setWorldPosition(eye.sub(turn.multiplyVec3(new vec3(9, height, 150))))
    this.placed = true
  }

  // ---------- lighting cables
  /** Cables lie so close together that their touch areas overlap: the one nearest to the hand's aim counts. */
  private pointedAt(e: InteractorEvent, touched: Cable): Cable {
    const hand = e.interactor
    if (!hand || !hand.startPoint) return touched
    const near = hand.activeTargetingMode === 1 // the hand is at the cable: its fingertips count
    const from = this.local(near && hand.endPoint ? hand.endPoint : hand.startPoint)
    const dir = near || !hand.direction ? null : this.local(hand.startPoint.add(hand.direction)).sub(from).normalize()
    return this.nearestTo(from, dir) || touched
  }
  /** The loose end between the fingers of a hand that is at the cables, if there is one. */
  private endAtFingers(e: InteractorEvent): [Cable, number] | null {
    const hand = e.interactor
    if (this.mode !== "wire" || this.held || !hand || hand.activeTargetingMode !== 1 || !hand.endPoint) return null
    const tip = this.local(hand.endPoint)
    let best: [Cable, number] | null = null
    let near = 3
    for (const c of this.cables)
      for (const end of [0, 1]) {
        if (!c.grips[end] || c.on[end]) continue
        const d = c.endPoint(end).distance(tip)
        if (d < near) {
          near = d
          best = [c, end]
        }
      }
    return best
  }
  /** The visible point of a cable that is farthest from all the others, as seen from the front. */
  private clearSpot(c: Cable): number {
    const eyes = [new vec3(13, 60, 150), new vec3(4, 27, 81)]
    let best = Math.round(c.points.length * 0.4)
    let room = -1
    for (let i = 8; i < c.points.length - 8; i++) {
      const p = c.points[i]
      if (eyes.some((e) => this.blocked(e, p))) continue
      const dir = p.sub(eyes[0]).normalize()
      let free = 1e9
      for (const k of this.cables)
        if (k !== c)
          for (const q of k.points) {
            const to = q.sub(eyes[0])
            free = Math.min(free, to.sub(dir.uniformScale(to.dot(dir))).length)
          }
      if (free > room) {
        room = free
        best = i
      }
    }
    return best
  }
  nearestTo(from: vec3, dir: vec3 | null): Cable | null {
    let best: Cable | null = null
    let least = 3
    this.cables.forEach((c) => {
      const n = c.points.length - 1
      for (let i = 0; i < n; i++)
        for (let k = 0; k < 3; k++) {
          const to = vec3.lerp(c.points[i], c.points[i + 1], k / 3).sub(from)
          const along = dir ? to.dot(dir) : 0
          if (along < 0) continue
          const d = (dir ? to.sub(dir.uniformScale(along)).length : to.length) - c.radius
          if (d < least && !(dir && this.blocked(from, from.add(to)))) {
            least = d
            best = c
          }
        }
    })
    return best
  }
  private toggle(c: Cable): void {
    if (this.mode === "run" || this.held) return
    c.light(!c.isLit)
    this.sounds.play(c.isLit ? "light" : "off", this.middle(c))
    this.lookAway = c
    print("[Wiring] " + c.key + (c.isLit ? " on" : " off"))
  }
  private middle(c: Cable): vec3 {
    return c.points[Math.round(c.points.length / 2)]
  }
  private clear(): void {
    this.cables.forEach((c) => c.light(false))
    this.lookAway = this.lookedAt()
    print("[Wiring] all off")
  }
  private eye(): vec3 {
    return this.local(this.camera.getWorldPosition())
  }
  private local(p: vec3): vec3 {
    return this.machine.getTransform().getInvertedWorldTransform().multiplyPoint(p)
  }
  /** The cable in the middle of the view, if nothing big is in front of it. */
  lookedAt(): Cable | null {
    const eye = this.eye()
    const dir = this.local(this.camera.getWorldPosition().add(this.camera.back)).sub(eye).normalize()
    let best: Cable | null = null
    let angle = LOOK_DEGREES
    this.cables.forEach((c) =>
      c.points.forEach((p) => {
        const to = p.sub(eye)
        const d = to.length
        if (d > LOOK_RANGE) return
        const a = (Math.acos(clamp(to.dot(dir) / d, -1, 1)) * 180) / Math.PI
        if (a < angle && !this.blocked(eye, p)) {
          angle = a
          best = c
        }
      })
    )
    return best
  }
  private blocked(a: vec3, b: vec3): boolean {
    const d = b.sub(a)
    return BLOCKS.some((k) => {
      let t0 = 0
      let t1 = 0.985
      const o = [a.x, a.y, a.z]
      const v = [d.x, d.y, d.z]
      for (let i = 0; i < 3; i++) {
        if (Math.abs(v[i]) < 1e-6) {
          if (o[i] < k[i] || o[i] > k[i + 3]) return false
          continue
        }
        const p = (k[i] - o[i]) / v[i]
        const q = (k[i + 3] - o[i]) / v[i]
        t0 = Math.max(t0, Math.min(p, q))
        t1 = Math.min(t1, Math.max(p, q))
      }
      return t0 < t1
    })
  }
  private look(dt: number): void {
    const c = this.mode === "run" || this.held ? null : this.lookedAt()
    if (c !== this.lookAway) this.lookAway = null
    this.cables.forEach((k) => {
      if (k === c && !k.isLit && this.lookAway !== k) {
        k.gaze += dt / LOOK_SECONDS
        if (k.gaze >= 1) {
          k.light(true)
          this.sounds.play("light", this.middle(k))
          this.lookAway = k
          print("[Wiring] " + k.key + " on, by looking")
        }
      } else k.gaze = Math.max(0, k.gaze - dt * 3)
    })
  }

  // ---------- plugging in
  private grab(c: Cable, end: number): void {
    if (this.held || this.mode !== "wire" || c.on[end]) return
    this.held = c
    this.through = null
    this.target = c.endPoint(end)
    this.shown = this.target
    this.wasAt = this.target
    this.speed = 0
    c.grab(end)
    this.sounds.play("grab", this.target)
    this.sign.hide()
    this.mark(c)
    print("[Wiring] picked up " + c.key + ", places: " + this.markedPlaces().join(" "))
  }
  private dragged(c: Cable, e: DragInteractorEvent): void {
    if (this.held !== c) return
    // Each event holds the step since the last one. A hand on the plug moves it in depth too; a ray moves it across the view.
    const v = e.interactor.activeTargetingMode === 1 ? e.dragVector : e.planecastDragVector || e.dragVector
    if (v) this.target = this.target.add(this.machine.getTransform().getWorldRotation().invert().multiplyVec3(v))
  }
  /** Finds the place the plug is in front of, judged from the eye so depth does not get in the way. */
  private placeUnder(p: vec3): string {
    const eye = this.eye()
    const ray = p.sub(eye).normalize()
    let best = ""
    let near = CATCH
    for (const k in PRESS.ports) {
      const q = V(PRESS.ports[k])
      const to = q.sub(eye)
      const off = to.sub(ray.uniformScale(to.dot(ray))).length
      if (off < near && p.distance(q) < 28) {
        near = off
        best = k
      }
    }
    return best
  }
  private drop(c: Cable, cancel = false): void {
    if (this.held !== c) return
    const place = cancel ? "" : this.over
    const right = place !== "" && c.open().indexOf(place) >= 0
    const told = c.wrong
    this.held = null
    this.over = ""
    c.wrong = false
    c.release(right ? place : "")
    this.mark(null)
    if (right) {
      this.sign.hide()
      this.panel.show(this.endsLeft() === 0 ? "ready" : "off", this.endsLeft())
      this.sounds.play("plug", this.places[place].at)
      if (this.endsLeft() === 0) this.sounds.play("ready", CONSOLE, 0.6)
      print("[Wiring] " + c.key + " in " + place + ", " + this.endsLeft() + " ends left")
    } else if (place !== "") {
      if (!told) this.refuse(c, place)
      this.signTime = 2.2
      print("[Wiring] " + c.key + " refused at " + place)
    }
  }
  /** The red sign and its sound always come together. */
  private refuse(c: Cable, place: string): void {
    const own = c.key === "mains" && place === "power" ? "Mains here can damage the drive" : c.key === "power" && place === "mains" ? "The motor cable goes to U V W" : PLACES[place][1]
    this.sign.show(V(PRESS.ports[place]).sub(this.places[place].dir.uniformScale(4.5)), PLACES[place][0], own)
    this.sounds.play("wrong", this.places[place].at)
    print("[Wiring] wrong place: " + c.key + " at " + place)
  }
  private mark(c: Cable | null): void {
    const open = c ? c.open() : []
    for (const p in this.marks) for (const k in this.marks[p]) this.marks[p][k].enabled = !!c && k === c.key && open.indexOf(p) >= 0
  }
  private carry(dt: number): void {
    const c = this.held
    if (!c) return
    if (dt > 0) this.speed += (this.target.distance(this.wasAt) / dt - this.speed) * (1 - Math.exp(-dt * 15))
    this.wasAt = this.target
    const over = this.placeUnder(this.target)
    const right = c.open().indexOf(over) >= 0
    let goal = this.target
    if (over !== "") goal = this.places[over].at.sub(this.places[over].dir.uniformScale(right ? 1.6 : 2.6))
    this.shown = vec3.lerp(this.shown, goal, 1 - Math.exp(-dt * 16))
    c.drag(this.shown)
    if (over !== this.over) {
      this.over = over
      this.wrongTime = 0
      c.wrong = false
      this.sign.hide()
    }
    if (over !== "" && !right && !c.wrong) {
      this.wrongTime = this.speed < WRONG_SPEED ? this.wrongTime + dt : 0
      if (this.wrongTime >= WRONG_SECONDS) {
        c.wrong = true
        this.refuse(c, over)
      }
    }
  }

  // ---------- the test
  private startOrStop(): void {
    if (this.mode === "run") {
      this.stopped = true
      this.mode = "done"
      this.panel.show("end")
      this.panel.values(this.u, true)
      this.press.lights(false)
      this.sounds.play("start", CONSOLE)
      this.sounds.stop("motor")
      this.sounds.stop("load")
      print("[Wiring] stopped")
      return
    }
    if (this.mode !== "wire" || this.endsLeft() > 0) {
      if (this.mode === "wire") this.sounds.play("wrong", CONSOLE)
      print("[Wiring] start is locked")
      return
    }
    this.clear()
    this.mode = "run"
    this.u = 0
    this.stopped = false
    this.panel.show("run")
    this.press.lights(true)
    this.sounds.play("start", CONSOLE)
    print("[Wiring] start")
  }
  private raise(): void {
    if (this.mode !== "done") return
    this.mode = "raise"
    this.press.beginRaise()
    this.sounds.play("raise", MOTOR)
    print("[Wiring] raise")
  }

  // ---------- every frame
  private tick(dt: number): void {
    if (!this.camera) return
    if (!this.placed) this.place()
    this.clock += dt
    this.sounds.tick(dt)
    const eye = this.eye()
    this.look(dt)
    this.carry(dt)
    const close = this.closeness(eye)
    const size = 1 - (1 - CLOSE_SIZE) * close
    const turn = quat.lookAt(eye.sub(MIDDLE).normalize(), vec3.up())
    this.cables.forEach((c) => {
      c.hover = c === this.pointed && this.clock - this.pointedTime < 0.15 && this.mode === "wire"
      c.tick(dt)
      const l = this.labels[c.key]
      const show = (c.isLit || c === this.held) && !c.wrong && this.mode !== "run"
      if (l.root.enabled !== show) l.show(show)
      if (show) {
        l.moveTo(this.slot(c.key, eye, close), size, dt)
        l.aim(this.anchor(c, l.slot, eye), eye, turn)
      }
    })
    const pulse = 1 + 0.07 * Math.sin(this.clock * 5)
    for (const p in this.marks)
      for (const k in this.marks[p]) {
        const m = this.marks[p][k]
        if (!m.enabled) continue
        face(m, eye)
        m.getTransform().setLocalScale(new vec3(pulse, pulse, 1))
      }
    if (this.signTime > 0) {
      this.signTime -= dt
      if (this.signTime <= 0 && !this.held) this.sign.hide()
    }
    if (this.sign.root.enabled) {
      this.sign.root.getTransform().setLocalRotation(turn)
      this.sign.root.getTransform().setLocalScale(vec3.one().uniformScale(size))
    }
    const any = this.litKeys().length > 0 && this.mode !== "run"
    if (this.clearButton.enabled !== any) {
      this.clearButton.enabled = any
      this.clearFrame.enabled = false
    }
    if (any) {
      const t = this.clearButton.getTransform()
      t.setLocalPosition(vec3.lerp(CLEAR_FAR, CLEAR_CLOSE, close))
      t.setLocalScale(vec3.one().uniformScale(size))
      t.setLocalRotation(turn)
    }
    const calm = !any && !this.held && ((this.mode === "wire" && this.endsLeft() === 4) || this.mode === "done")
    this.reminder.enabled = calm
    if (calm) face(this.reminder, eye)

    if (this.mode === "run") {
      const before = this.u
      this.u = Math.min(END_U, this.u + dt * 12)
      for (const [u, name, at] of CUES) if (before < u && this.u >= u) this.sounds.play(name, at)
      this.press.pose(this.u)
      this.panel.values(this.u, false)
      if (this.u >= END_U) {
        this.mode = "done"
        this.panel.show("end")
        this.panel.values(END_U, false)
        this.press.lights(false)
        print("[Wiring] sample broken, peak shown")
      }
    } else if (this.mode === "raise" && this.press.raising(dt)) {
      this.mode = "wire"
      this.panel.show("ready")
      print("[Wiring] back at the top")
    }
  }
  /** 0 when standing back, 1 when leaning in to the wiring. */
  private closeness(eye: vec3): number {
    return smooth((130 - eye.distance(MIDDLE)) / 40)
  }
  /** Keeps the cards just above the cabinet or just below the loose cables. Up close they shrink and move in, so they stay in view. */
  private slot(key: string, eye: vec3, close: number): vec3 {
    const [x, row, top] = SLOTS[key]
    const loose = this.cable("enc").open().length > 0
    const edge = top ? new vec3(x, 21.6, 15.5) : loose ? new vec3(x, 0, 26) : new vec3(x, 1, 15.5)
    const to = eye.sub(edge).normalize()
    const side = vec3.up().cross(to).normalize()
    const up = to.cross(side)
    const far = edge.add(to.uniformScale(5)).add(up.uniformScale(top ? 2.6 : -2.4 - row * 4))
    return vec3.lerp(far, new vec3(CLOSE_X[key], top ? 26 : 1.6, 17), close)
  }
  /** The visible spot of the cable that is nearest to its label. */
  private anchor(c: Cable, slot: vec3, eye: vec3): vec3 {
    let best = c.points[Math.round(c.points.length / 2)]
    let near = 1e9
    for (let i = 5; i < c.points.length - 5; i += 2) {
      const p = c.points[i]
      const d = p.distance(slot) + (this.blocked(eye, p) ? 200 : 0)
      if (d < near) {
        near = d
        best = p
      }
    }
    return best
  }
}
