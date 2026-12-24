// The moving machine: crosshead, screws, belt, lights and the cylinder that breaks.
import {clamp, lit, RGB, smooth, spline, Tube, V, visual} from "./Shapes"
import {PRESS} from "./PressData"
import {broken, height, PEAK_U} from "./TestRun"

// The light of the approved render, saved as pictures (model/lens.py, model/light.py).
const LIGHT: {[k: string]: Texture} = {
  a: requireAsset("../Textures/light-a.png") as Texture,
  b: requireAsset("../Textures/light-b.png") as Texture,
  c: requireAsset("../Textures/light-c.png") as Texture,
  d: requireAsset("../Textures/light-d.png") as Texture,
  e: requireAsset("../Textures/light-e.png") as Texture
}
const PARTS: {[k: string]: string} = {frame: "a", screw0: "a", screw1: "a", case: "b", body: "c", bench: "d", xh: "e", sample: "e", console: "e"}
const THREAD = 1.15 // cm between two turns of the screw thread
const LEAD: RGB = [0.5, 0.52, 0.53]
const FALL_STEP = 0.8 // one stored picture of the fall, in twelfths of a second

export class Press {
  private readonly part: {[k: string]: Transform} = {}
  private readonly pieces: SceneObject[] = []
  private readonly marks: Transform[] = []
  private readonly sample: SceneObject
  private readonly led: Material
  private readonly fall: Int16Array
  private readonly lead = new Tube(49, 6)
  private z: number = PRESS.z0
  private wasBroken = false
  private raiseFrom = 0
  private raiseTime = 0

  constructor(model: ObjectPrefab, parent: SceneObject, baked: Material, pictured: Material) {
    const light: {[k: string]: Material} = {}
    for (const k in LIGHT) {
      light[k] = pictured.clone()
      light[k].mainPass.baseTex = LIGHT[k]
    }
    const root = model.instantiate(parent)
    const found: {[k: string]: SceneObject} = {}
    const walk = (o: SceneObject): void => {
      if (o.name.indexOf("L_") === 0) found[o.name.substr(2).split(".")[0]] = o
      for (let i = 0; i < o.getChildrenCount(); i++) walk(o.getChild(i))
    }
    walk(root)
    this.led = baked.clone()
    for (const k in found) {
      const o = found[k]
      o.setParent(parent)
      const t = o.getTransform()
      const isPiece = /^[pc]\d+$/.test(k)
      t.setLocalPosition(PRESS.at[k] ? V(PRESS.at[k]) : vec3.zero())
      t.setLocalRotation(quat.quatIdentity())
      t.setLocalScale(vec3.one())
      const v = this.look(o)
      if (v) v.mainMaterial = k === "leds" ? this.led : PARTS[k] ? light[PARTS[k]] : baked
      this.part[k] = t
      if (isPiece) o.enabled = false
    }
    root.destroy()
    for (let i = 0; i < PRESS.fall.pieces; i++) this.pieces.push(this.part["p" + ("00" + i).slice(-3)].getSceneObject())
    for (let i = 0; i < PRESS.fall.count - PRESS.fall.pieces; i++) this.pieces.push(this.part["c" + ("00" + i).slice(-3)].getSceneObject())
    this.sample = this.part.sample.getSceneObject()
    const bytes = Base64.decode(PRESS.fall.data)
    this.fall = new Int16Array(bytes.length / 2)
    for (let i = 0; i < this.fall.length; i++) {
      const n = bytes[2 * i] | (bytes[2 * i + 1] << 8)
      this.fall[i] = n > 32767 ? n - 65536 : n
    }
    const m = this.part.mark.getSceneObject()
    this.marks.push(this.part.mark)
    for (let i = 1; i < 6; i++) this.marks.push(parent.copyWholeHierarchy(m).getTransform())
    visual(parent, "Load cell lead", baked, this.lead.mesh)
    this.lights(false)
    this.move(PRESS.z0)
  }
  private look(o: SceneObject): RenderMeshVisual | null {
    const v = o.getComponent("Component.RenderMeshVisual") as RenderMeshVisual
    if (v) return v
    for (let i = 0; i < o.getChildrenCount(); i++) {
      const c = this.look(o.getChild(i))
      if (c) return c
    }
    return null
  }

  get heightNow(): number {
    return this.z
  }
  get isBroken(): boolean {
    return this.wasBroken
  }
  lights(on: boolean): void {
    this.led.mainPass.baseColor = on ? new vec4(0.12, 1, 0.5, 1) : new vec4(0.1, 0.16, 0.13, 1)
  }

  pose(u: number): void {
    this.move(height(u, PRESS.z0, PRESS.zc))
    const b = broken(u) > 0
    if (b !== this.wasBroken) this.swap(b)
    if (b) this.drop(Math.max(0, (u - PEAK_U) / FALL_STEP))
  }
  beginRaise(): void {
    this.raiseFrom = this.z
    this.raiseTime = 0
  }
  /** True when the crosshead is back at the top and a new cylinder stands ready. */
  raising(dt: number): boolean {
    this.raiseTime = Math.min(1, this.raiseTime + dt / 2.5)
    this.move(this.raiseFrom + (PRESS.z0 - this.raiseFrom) * smooth(this.raiseTime))
    if (this.raiseTime < 1) return false
    this.swap(false)
    return true
  }
  private swap(b: boolean): void {
    this.wasBroken = b
    this.sample.enabled = !b
    this.pieces.forEach((p) => (p.enabled = b))
  }
  private drop(f: number): void {
    const n = PRESS.fall.count
    const last = PRESS.fall.frames - 1
    const a = Math.min(last, Math.floor(f))
    const b = Math.min(last, a + 1)
    const t = clamp(f - a, 0, 1)
    const d = this.fall
    const q = (o: number): quat => new quat(d[o + 3] / 32767, d[o + 4] / 32767, d[o + 5] / 32767, d[o + 6] / 32767)
    for (let i = 0; i < n; i++) {
      const o = (a * n + i) * 7
      const p = (b * n + i) * 7
      const s = this.pieces[i].getTransform()
      s.setLocalPosition(new vec3((d[o] + (d[p] - d[o]) * t) / 200, (d[o + 1] + (d[p + 1] - d[o + 1]) * t) / 200, (d[o + 2] + (d[p + 2] - d[o + 2]) * t) / 200))
      s.setLocalRotation(quat.slerp(q(o), q(p), t))
    }
  }

  private readonly screwY = PRESS.at.screw0[1]

  private move(z: number): void {
    this.z = z
    const p = this.part.xh.getLocalPosition()
    this.part.xh.setLocalPosition(new vec3(p.x, z, p.z))
    const down = PRESS.z0 - z
    const turn = (down / THREAD) * Math.PI * 2
    const run = turn * 2.68
    const spin = (t: Transform, a: number): void => t.setLocalRotation(quat.angleAxis(a, vec3.up()))
    // A turning thread looks the same as one that slides within one thread step.
    // Sliding keeps the light in the pictures on the side it was made for.
    const slide = -(((down % THREAD) + THREAD) % THREAD)
    for (const k of ["screw0", "screw1"]) {
      const q = this.part[k].getLocalPosition()
      this.part[k].setLocalPosition(new vec3(q.x, this.screwY + slide, q.z))
    }
    for (let i = 0; i < 3; i++) spin(this.part["pulley" + i], run / (PRESS.pulleys[i].r + 0.08))
    const belt = PRESS.belt
    const n = belt.length
    this.marks.forEach((m, i) => {
      const w = (((run / PRESS.beltLen + i / 6) % 1) + 1) % 1
      const k = Math.floor(w * n)
      const a = V(belt[k])
      const b = V(belt[(k + 1) % n])
      const d = b.sub(a).normalize()
      m.setLocalPosition(vec3.lerp(a, b, w * n - k).add(new vec3(-d.z, 0, d.x).uniformScale(0.22)))
      m.setLocalRotation(quat.angleAxis(Math.atan2(-d.z, d.x), vec3.up()))
    })
    const dy = PRESS.dy
    const c: vec3[] = PRESS.clx.map((q: number[]) => new vec3(q[0], q[2] + z, -q[1]))
    c.push(new vec3(-19.4, z - 5.5, -(5.6 + dy)), new vec3(-20, (z - 5.5 + 30) / 2, -(7.8 + dy)), new vec3(-19.2, 30.2, -(9.2 + dy)), new vec3(-18.6, 27.4, -(9.4 + dy)))
    const path = spline(c, Math.max(2, Math.floor(48 / (c.length - 1))))
    while (path.length < 49) path.push(path[path.length - 1].add(new vec3(0, -0.01, 0)))
    this.lead.update(path.slice(0, 49), () => 0.2, (_, nn) => {
      const s = lit(nn)
      return [0.05 + LEAD[0] * s, 0.05 + LEAD[1] * s, 0.05 + LEAD[2] * s]
    })
  }
}
