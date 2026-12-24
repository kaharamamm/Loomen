// The machine's own screen: a picture of the empty panel, with live numbers and the load-time curve on top.
import {Interactable} from "InteractionKit.lspkg/Components/Interaction/Interactable/Interactable"
import {picture, Flat, hex, newBuilder, RGB, V, visual} from "./Shapes"
import {pressArea, words} from "./Marks"
import {load, PEAK, PEAK_TIME, position, seconds, stress} from "./TestRun"

const PW = 1280
const PH = 800
const WHITE = hex("#EEF2EE")
const GREEN = hex("#5EE6C1")
const YELLOW = hex("#FFD23F")
const POINTS = 120
const G = {x0: 96, y0: 506, x1: 796, y1: 146}
export type PanelState = "off" | "ready" | "run" | "end"

export class Panel {
  readonly start: Interactable
  readonly raise: Interactable
  readonly root: SceneObject
  state: PanelState = "off"
  private readonly picture: Material
  private readonly lamp: SceneObject
  private readonly texts: {[k: string]: Text} = {}
  private readonly curve: MeshBuilder
  private readonly curveObject: SceneObject
  private readonly startGlow: SceneObject
  private readonly raiseGlow: SceneObject
  private readonly cm: number

  constructor(parent: SceneObject, corners: number[][], font: Font, screen: Material, flat: Material, private readonly pictures: {[k: string]: Texture}) {
    const bl = V(corners[0])
    const right = V(corners[1]).sub(bl)
    const up = V(corners[3]).sub(bl)
    this.cm = right.length / PW
    this.root = global.scene.createSceneObject("Panel")
    this.root.setParent(parent)
    const t = this.root.getTransform()
    t.setLocalPosition(bl)
    t.setLocalRotation(quat.lookAt(right.cross(up).normalize(), up.normalize()))
    this.picture = screen.clone()
    visual(this.root, "Picture", this.picture, picture(right.length, up.length), 2)

    this.lamp = global.scene.createSceneObject("Lamp")
    this.lamp.setParent(this.root)
    this.put(this.lamp, 34, 32, 0.03)
    const say = (k: string, x: number, y: number, size: number, c: RGB, a: "l" | "c" | "r"): void => {
      const o = words(this.root, font, "", size * this.cm, c, a, 5)
      o.depthTest = true
      this.put(o.getSceneObject(), x, y, 0.06)
      this.texts[k] = o
    }
    say("status", 60, 32, 38, WHITE, "l")
    say("left", 446, 318, 40, WHITE, "c")
    say("peak", 0, 0, 30, WHITE, "c")
    ;["load", "pos", "stress", "max"].forEach((k, i) => say(k, 836 + (i % 2) * 218 + 150, 80 + Math.floor(i / 2) * 150 + 104, 64, k === "load" ? YELLOW : WHITE, "r"))

    this.curve = newBuilder()
    const v: number[] = []
    const idx: number[] = []
    for (let i = 0; i < POINTS; i++) {
      v.push(0, 0, 0, YELLOW[0], YELLOW[1], YELLOW[2], 1, 0, 0, 0, YELLOW[0], YELLOW[1], YELLOW[2], 1)
      if (i > 0) idx.push(2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i - 2, 2 * i + 1, 2 * i)
    }
    this.curve.appendVerticesInterleaved(v)
    this.curve.appendIndices(idx)
    this.curveObject = visual(this.root, "Curve", flat, this.curve.getMesh(), 4).getSceneObject()

    const key = (name: string, x0: number, x1: number): Interactable =>
      pressArea(this.root, name, this.at((x0 + x1) / 2, 654, 0.4), new vec3((x1 - x0) * this.cm, 92 * this.cm * 1.5, 1.6))
    this.start = key("Start button", 836, 1264)
    this.raise = key("Raise button", 572, 820)
    const glow = (x0: number, x1: number): SceneObject => {
      const f = new Flat()
      const p = this.at(x0, 700, 0)
      const q = this.at(x1, 608, 0)
      const e = 0.09
      f.rect(p.x - e, p.y - e, q.x + e, p.y, WHITE).rect(p.x - e, q.y, q.x + e, q.y + e, WHITE).rect(p.x - e, p.y, p.x, q.y, WHITE).rect(q.x, p.y, q.x + e, q.y, WHITE)
      const o = visual(this.root, "Key frame", flat, f.done(), 4).getSceneObject()
      o.getTransform().setLocalPosition(new vec3(0, 0, 0.05))
      o.enabled = false
      return o
    }
    this.startGlow = glow(836, 1264)
    this.raiseGlow = glow(572, 820)
    this.start.onHoverEnter.add(() => (this.startGlow.enabled = true))
    this.start.onHoverExit.add(() => (this.startGlow.enabled = false))
    this.raise.onHoverEnter.add(() => (this.raiseGlow.enabled = this.state === "end"))
    this.raise.onHoverExit.add(() => (this.raiseGlow.enabled = false))
    const lampOf = (c: RGB): SceneObject => visual(this.lamp, "Light", flat, new Flat().disc(0, 0, 10 * this.cm, c).done(), 4).getSceneObject()
    this.lights = {off: lampOf(YELLOW), on: lampOf(GREEN), idle: lampOf(WHITE)}
    this.show("off", 4)
  }
  private readonly lights: {[k: string]: SceneObject}

  private at(x: number, y: number, z: number): vec3 {
    return new vec3(x * this.cm, (PH - y) * this.cm, z)
  }
  private put(o: SceneObject, x: number, y: number, z: number): void {
    o.getTransform().setLocalPosition(this.at(x, y, z))
  }

  show(s: PanelState, left = 0): void {
    this.state = s
    this.picture.mainPass.baseTex = this.pictures[s]
    this.texts.left.text = s === "off" ? left + (left === 1 ? " cable end to connect" : " cable ends to connect") : ""
    this.lights.off.enabled = s === "off"
    this.lights.on.enabled = s === "run"
    this.lights.idle.enabled = s === "ready" || s === "end"
    if (s === "off" || s === "ready") this.values(0, false)
    this.texts.status.text = {off: "Not ready", ready: "Ready", run: "Lowering", end: "Sample broken"}[s]
    this.texts.status.textFill.color = s === "run" ? new vec4(0.37, 0.9, 0.76, 1) : new vec4(0.93, 0.95, 0.93, 1)
  }
  /** Draws the test as it stands at moment u. */
  values(u: number, stopped: boolean): void {
    const now = seconds(u)
    const kn = stopped ? 0 : load(now)
    const max = load(Math.min(now, PEAK_TIME))
    this.texts.load.text = kn.toFixed(1)
    this.texts.pos.text = (u > 0 ? position(u) : 0).toFixed(1)
    this.texts.stress.text = stress(kn).toFixed(1)
    this.texts.max.text = max.toFixed(1)
    if (this.state === "run") this.texts.status.text = now > 0 ? "Loading" : "Lowering"
    if (stopped) this.texts.status.text = "Stopped"
    this.curveObject.enabled = now > 0
    if (now > 0) {
      const p: vec3[] = []
      const split = Math.round(POINTS * 0.8)
      for (let i = 0; i < POINTS; i++) {
        const t = now <= PEAK_TIME ? (now * i) / (POINTS - 1) : i < split ? (PEAK_TIME * i) / (split - 1) : PEAK_TIME + ((now - PEAK_TIME) * (i - split + 1)) / (POINTS - split)
        p.push(this.at(G.x0 + ((G.x1 - G.x0) * t) / 100, G.y0 - ((G.y0 - G.y1) * load(t)) / 50, 0.04))
      }
      const hw = 3 * this.cm
      for (let i = 0; i < POINTS; i++) {
        const d = p[Math.min(POINTS - 1, i + 1)].sub(p[Math.max(0, i - 1)]).normalize()
        const n = new vec3(-d.y * hw, d.x * hw, 0)
        const a = p[i].sub(n)
        const b = p[i].add(n)
        this.curve.setVertexInterleaved(2 * i, [a.x, a.y, a.z, YELLOW[0], YELLOW[1], YELLOW[2], 1])
        this.curve.setVertexInterleaved(2 * i + 1, [b.x, b.y, b.z, YELLOW[0], YELLOW[1], YELLOW[2], 1])
      }
      this.curve.updateMesh()
    }
    const showPeak = now > PEAK_TIME
    this.texts.peak.text = showPeak ? "Peak " + PEAK + " kN" : ""
    if (showPeak) this.put(this.texts.peak.getSceneObject(), G.x0 + ((G.x1 - G.x0) * PEAK_TIME) / 100, G.y0 - ((G.y0 - G.y1) * PEAK) / 50 - 30, 0.06)
  }
}
