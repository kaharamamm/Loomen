// One of the six cables: its path, plugs, light, touch area and loose ends.
import {Interactable} from "InteractionKit.lspkg/Components/Interaction/Interactable/Interactable"
import {TargetingPriority} from "InteractionKit.lspkg/Components/Interaction/Interactable/Interactable"
import {clamp, hex, lit, litMesh, mix, resample, RGB, smooth, Tube, V, visual} from "./Shapes"

export interface CableInfo {
  key: string
  name: string
  use: string
  danger: boolean
  color: string
  /** Where each end belongs. Empty: that end is fixed inside the machine and never moves. */
  ends: [string, string]
  /** Which ends are plugged in when the Lens starts. */
  start: [boolean, boolean]
}
export interface Place {
  at: vec3
  dir: vec3
}
export interface Look {
  baked: Material
  hidden: Material
}

const RINGS = 110
const SIDES = 10
const SLEEVES = [0.12, 0.88] // white marker sleeves: where along the cable
const SLEEVE_HALF = 0.55 // half their length, cm
const SHINE = new vec3(-0.25, 0.55, 0.8).normalize()
const DASHES = 160
const GREY: RGB = [0.5, 0.52, 0.53]
const WHITE: RGB = [0.92, 0.92, 0.89]
const RED = hex("#FF4B55")
const TOUCH = 22

export class Cable {
  readonly color: RGB
  readonly on: [boolean, boolean]
  readonly touch: SceneObject
  readonly interactable: Interactable
  readonly grips: (Interactable | null)[] = [null, null]
  points: vec3[]
  isLit = false
  wrong = false
  hover = false
  /** 0..1: how far a steady look has got. */
  gaze = 0
  held = -1
  /** Which point of the path the hand is guided to: a clear, visible spot. */
  clearSpot: ((c: Cable) => number) | null = null

  private readonly tube = new Tube(RINGS, SIDES)
  private readonly dashes = new Tube(DASHES, 5, 5)
  private readonly dashVisual: RenderMeshVisual
  private readonly body: RenderMeshVisual
  private readonly plugs: (SceneObject | null)[] = [null, null]
  private readonly seat: [number, number]
  private readonly spheres: ColliderComponent[] = []
  private from: vec3[] = []
  private to: vec3[] = []
  private move = 1
  private moveTime = 0.35
  private glow = 0
  private dirty = true

  constructor(readonly info: CableInfo, private readonly data: any, plugMesh: any, private readonly places: {[k: string]: Place}, parent: SceneObject, look: Look) {
    this.color = hex(info.color)
    this.on = [info.start[0], info.start[1]]
    this.seat = [this.on[0] ? 1 : 0, this.on[1] ? 1 : 0]
    this.points = this.rest()
    this.dashVisual = visual(parent, "Hidden " + info.key, look.hidden, this.dashes.mesh, 10)
    this.body = visual(parent, "Cable " + info.key, look.baked, this.tube.mesh, 20)
    this.dashVisual.getSceneObject().enabled = false
    info.ends.forEach((place, e) => {
      if (place === "") return
      const o = visual(parent, "Plug " + place, look.baked, litMesh(plugMesh[place]), 21)
      this.plugs[e] = o.getSceneObject()
    })
    this.touch = global.scene.createSceneObject("Touch " + info.key)
    this.touch.setParent(parent)
    for (let i = 0; i < TOUCH; i++) {
      const o = global.scene.createSceneObject("Part " + i)
      o.setParent(this.touch)
      this.spheres.push(this.ball(o, 1))
    }
    this.interactable = this.touch.createComponent(Interactable.getTypeName()) as Interactable
    this.interactable.targetingMode = 3
    this.interactable.enableInstantDrag = true // a plug can be carried through it, see endAtFingers
    info.ends.forEach((place, e) => {
      if (place === "" || info.start[e]) return
      const o = global.scene.createSceneObject("End " + info.key + " " + e)
      o.setParent(parent)
      this.ball(o, 2.3)
      const it = o.createComponent(Interactable.getTypeName()) as Interactable
      it.targetingMode = 3
      it.enableInstantDrag = true
      it.targetingPriority = TargetingPriority.High // fingers on a plug also touch its cable: the plug wins
      this.grips[e] = it
    })
    this.settle()
  }

  get key(): string {
    return this.info.key
  }
  get radius(): number {
    return this.data.r
  }
  get connected(): boolean {
    return this.on[0] && this.on[1]
  }
  /** The places that are still free for the end that is picked up. */
  open(): string[] {
    return this.info.ends.filter((p, e) => p !== "" && !this.on[e])
  }

  /** The path for what is plugged in right now. */
  private rest(): vec3[] {
    const p = this.data.paths
    const k = this.connected ? "full" : this.key !== "enc" || (!this.on[0] && !this.on[1]) ? "loose" : this.on[0] ? "d" : "m"
    return p[k].map(V)
  }

  light(on: boolean): void {
    this.isLit = on
    this.gaze = 0
    this.dirty = true
  }

  grab(end: number): void {
    this.held = end
    this.wrong = false
    this.from = this.rest()
    this.move = 1
  }
  endPoint(e: number): vec3 {
    return this.points[e === 0 ? 0 : this.points.length - 1]
  }
  /** Moves the held end; the rest of the cable follows it. */
  drag(to: vec3): void {
    const n = this.from.length
    const e = this.held
    const at = (i: number): number => (e === 0 ? i : n - 1 - i)
    const delta = to.sub(this.from[at(0)])
    const out: vec3[] = new Array(n)
    let run = 0
    for (let i = 0; i < n; i++) {
      const k = at(i)
      if (i > 0) run += this.from[k].distance(this.from[at(i - 1)])
      const w = smooth(1 - i / (n * 0.62))
      let p = this.from[k].add(delta.uniformScale(w))
      if (i < 9) p = vec3.lerp(to.add(new vec3(0, -0.012 * run * run, run)), p, smooth(i / 9))
      const inside = Math.abs(p.x) < 19 && p.z < 15
      p.y = Math.max(p.y, (inside ? 3.2 : 0) + this.data.r)
      out[k] = p
    }
    this.points = out
    this.dirty = true
  }
  /** Puts the held end in a place, or lets it fall back when place is empty. */
  release(place: string): void {
    const e = this.held
    this.held = -1
    this.wrong = false
    if (place !== "") {
      const right = this.info.ends[0] === place ? 0 : 1
      if (right !== e) {
        // both ends of this cable fit the same way round, so it just turns
        this.points.reverse()
      }
      this.on[right] = true
      this.seat[right] = 0
    }
    this.from = this.points
    this.to = this.rest()
    this.move = 0
    this.moveTime = place !== "" ? 0.45 : 0.55
  }

  tick(dt: number): boolean {
    let done = false
    if (this.move < 1 && this.held < 0) {
      this.move = Math.min(1, this.move + dt / this.moveTime)
      const t = smooth(this.move)
      this.points = this.to.map((p, i) => vec3.lerp(this.from[i], p, t))
      for (let e = 0; e < 2; e++) if (this.on[e]) this.seat[e] = Math.max(this.seat[e], t)
      this.dirty = true
      if (this.move >= 1) {
        done = true
        this.settle()
      }
    }
    const goal = this.wrong || this.isLit ? 1 : this.held >= 0 ? 1 : this.hover ? 0.28 : this.gaze * 0.6
    if (Math.abs(goal - this.glow) > 0.004) {
      this.glow += clamp(goal - this.glow, -dt * 5, dt * 5)
      this.dirty = true
    }
    if (this.dirty) this.draw()
    return done
  }

  private draw(): void {
    this.dirty = false
    // Each sleeve gets four rings of its own, two at each edge, so its edges stay sharp.
    const path = resample(this.points, RINGS - 4 * SLEEVES.length)
    const c = this.wrong ? RED : this.color
    const r = this.data.r
    const full = this.connected && this.move >= 1
    const white: boolean[] = path.map(() => false)
    let len = 0
    for (let i = 1; i < path.length; i++) len += path[i].distance(path[i - 1])
    const step = len / (path.length - 1)
    for (let k = SLEEVES.length - 1; k >= 0; k--) {
      const lo = Math.max(0.01, (SLEEVES[k] * len - SLEEVE_HALF) / step)
      const hi = (SLEEVES[k] * len + SLEEVE_HALF) / step
      const a = Math.floor(lo)
      const b = Math.floor(hi)
      const p = vec3.lerp(path[a], path[a + 1], lo - a)
      const q = vec3.lerp(path[b], path[b + 1], hi - b)
      for (let i = a + 1; i <= b; i++) white[i] = full
      path.splice(b + 1, 0, q, q)
      white.splice(b + 1, 0, full, false)
      path.splice(a + 1, 0, p, p)
      white.splice(a + 1, 0, false, full)
    }
    const band = (i: number): boolean => white[i]
    const g = this.glow
    this.tube.update(
      path,
      (i) => r * (band(i) ? 1.16 : 1),
      (i, n) => {
        const s = lit(n) + 0.3 * Math.pow(Math.max(0, n.dot(SHINE)), 14)
        const deep = path[i].y < 7 && path[i].z < 14 ? 0.72 : 1
        const base = band(i) ? WHITE : GREY
        const dull: RGB = [0.05 + base[0] * s * deep, 0.05 + base[1] * s * deep, 0.05 + base[2] * s * deep]
        if (g <= 0 || band(i)) return dull
        const b = 0.72 + 0.3 * s
        return mix(dull, [c[0] * b, c[1] * b, c[2] * b], g)
      }
    )
    this.dashVisual.getSceneObject().enabled = this.isLit || this.held >= 0
    if (this.isLit || this.held >= 0)
      this.dashes.update(resample(this.points, DASHES), () => Math.min(0.2, r * 0.45), () => c)
    for (let e = 0; e < 2; e++) this.placePlug(e)
  }

  private placePlug(e: number): void {
    const o = this.plugs[e]
    if (!o) return
    const n = this.points.length
    const p = this.points[e === 0 ? 0 : n - 1]
    const q = this.points[e === 0 ? 3 : n - 4]
    let at = p
    let dir = p.sub(q).normalize()
    if (this.on[e]) {
      const s = this.places[this.info.ends[e]]
      const w = this.seat[e]
      at = vec3.lerp(p, s.at, w)
      dir = vec3.lerp(dir, s.dir, w).normalize()
    }
    const t = o.getTransform()
    t.setLocalPosition(at)
    t.setLocalRotation(quat.lookAt(dir.uniformScale(-1), Math.abs(dir.y) > 0.95 ? new vec3(0, 0, 1) : vec3.up()))
    const g = this.grips[e]
    if (g && this.held < 0) g.sceneObject.getTransform().setLocalPosition(at)
  }

  /** Lines the touch balls up with the path. */
  settle(): void {
    // A seated plug cannot be picked up again. Done here, once the hand has let go.
    this.grips.forEach((g, i) => {
      if (g) g.sceneObject.enabled = !this.on[i]
    })
    const n = this.points.length
    const mid = this.points[this.clearSpot ? this.clearSpot(this) : Math.round(n * 0.4)]
    this.touch.getTransform().setLocalPosition(mid)
    this.spheres.forEach((s, i) => {
      const k = Math.round((i / (TOUCH - 1)) * (n - 1))
      const nearFree = (!this.on[0] && this.info.ends[0] !== "" && k < 7) || (!this.on[1] && this.info.ends[1] !== "" && k > n - 8)
      const shape = Shape.createSphereShape()
      shape.radius = nearFree ? 0.05 : this.points[k].z > 14 ? 1.2 : this.data.reach[k]
      s.shape = shape
      s.getSceneObject().getTransform().setLocalPosition(this.points[k].sub(mid))
    })
  }
  private ball(o: SceneObject, r: number): ColliderComponent {
    const c = o.createComponent("Physics.ColliderComponent") as ColliderComponent
    const s = Shape.createSphereShape()
    s.radius = r
    c.shape = s
    return c
  }
}
