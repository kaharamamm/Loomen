// What the Lens adds around the machine: labels, corner marks, the wrong-place sign and buttons.
import {Interactable} from "InteractionKit.lspkg/Components/Interaction/Interactable/Interactable"
import {clamp, Flat, hex, RGB, Tube, visual} from "./Shapes"

export const PLATE = hex("#1b2322")
export const WHITE: RGB = [1, 1, 1]
export const RED = hex("#FF4B55")
const PX = 0.073 // one pixel of the design page, seen from about 80 cm

/** Text in the design's own type. h is the letter size in cm. */
export function words(parent: SceneObject, font: Font, text: string, h: number, color: RGB, align: "l" | "c" | "r", order: number): Text {
  const o = global.scene.createSceneObject("Text")
  o.setParent(parent)
  const t = o.createComponent("Component.Text") as Text
  t.font = font
  t.size = Math.round(h * TEXT_SIZE)
  t.text = text
  t.horizontalAlignment = align === "l" ? HorizontalAlignment.Left : align === "r" ? HorizontalAlignment.Right : HorizontalAlignment.Center
  t.verticalAlignment = VerticalAlignment.Center
  t.horizontalOverflow = HorizontalOverflow.Overflow
  t.verticalOverflow = VerticalOverflow.Overflow
  t.worldSpaceRect = align === "l" ? Rect.create(0, 40, -2, 2) : align === "r" ? Rect.create(-40, 0, -2, 2) : Rect.create(-40, 40, -2, 2)
  t.textFill.color = new vec4(color[0], color[1], color[2], 1)
  t.renderOrder = order
  t.depthTest = false
  return t
}
/** Text component size for letters 1 cm high (measured in the preview). */
export const TEXT_SIZE = 50

export function face(o: SceneObject, eye: vec3): void {
  const t = o.getTransform()
  t.setLocalRotation(quat.lookAt(eye.sub(t.getLocalPosition()).normalize(), vec3.up()))
}

/** A label with a line to its cable. */
export class Label {
  readonly root: SceneObject
  private readonly line = new Tube(2, 5)
  private readonly lineObject: SceneObject
  private readonly dot: SceneObject
  readonly half: vec2
  slot = vec3.zero()
  private size = 1
  private fresh = true
  constructor(parent: SceneObject, font: Font, material: Material, name: string, use: string, danger: boolean, private readonly color: RGB) {
    const w = (Math.max(name.length * 11.2 + (danger ? 24 : 0), use.length * 7.35) + 24) * PX
    const h = 48 * PX
    this.half = new vec2(w / 2, h / 2)
    this.lineObject = visual(parent, "Line", material, this.line.mesh, 30).getSceneObject()
    this.dot = visual(parent, "Dot", material, new Flat().disc(0, 0, 0.42, PLATE).disc(0, 0, 0.32, color, 1, 0.01).done(), 31).getSceneObject()
    this.root = global.scene.createSceneObject("Label " + name)
    this.root.setParent(parent)
    const f = new Flat().round(-w / 2, -h / 2, w / 2, h / 2, 0.36, PLATE).rect(-w / 2 + 0.36, -h / 2, w / 2 - 0.36, -h / 2 + 0.12, color, 1, 0.01)
    if (danger) {
      const x = -w / 2 + (12 + name.length * 10.6 + 4) * PX
      const p = (a: number, b: number): number[] => [x + a * PX, h / 2 - (4 + b) * PX]
      f.poly([p(7, 0), p(-1, 11), p(5, 11), p(6, 8)], color, 1, 0.01).poly([p(5, 11), p(3, 20), p(12, 8), p(6, 8)], color, 1, 0.01)
    }
    visual(this.root, "Plate", material, f.done(), 32)
    const a = words(this.root, font, name, 20 * PX, color, "l", 33)
    a.getSceneObject().getTransform().setLocalPosition(new vec3(-w / 2 + 12 * PX, h / 2 - 15 * PX, 0.05))
    const b = words(this.root, font, use, 14.5 * PX, WHITE, "l", 33)
    b.getSceneObject().getTransform().setLocalPosition(new vec3(-w / 2 + 12 * PX, h / 2 - 35 * PX, 0.05))
    this.show(false)
  }
  moveTo(p: vec3, size: number, dt: number): void {
    this.size = size
    this.slot = this.fresh ? p : vec3.lerp(this.slot, p, 1 - Math.exp(-dt * 8))
    this.fresh = false
    this.root.getTransform().setLocalPosition(this.slot)
    this.root.getTransform().setLocalScale(new vec3(size, size, size))
    this.dot.getTransform().setLocalScale(new vec3(size, size, size))
  }
  show(on: boolean): void {
    this.fresh = true
    this.root.enabled = on
    this.lineObject.enabled = on
    this.dot.enabled = on
  }
  /** Points the line at a spot on the cable and turns the plate to the viewer. */
  aim(at: vec3, eye: vec3, turn: quat): void {
    const s = this.slot
    const up = at.y > s.y ? 1 : -1
    const reach = (this.half.x - 0.8) * this.size
    const from = new vec3(s.x + clamp(at.x - s.x, -reach, reach), s.y + up * this.half.y * this.size, s.z)
    this.line.update([from, at], () => 0.07 * this.size, () => this.color)
    this.dot.getTransform().setLocalPosition(at)
    face(this.dot, eye)
    this.root.getTransform().setLocalRotation(turn)
  }
}

/** Four corners around a place a cable can go. */
export function corners(parent: SceneObject, material: Material, color: RGB): SceneObject {
  const f = new Flat()
  const s = 1.55
  const l = 0.85
  const draw = (w: number, c: RGB, z: number): void => {
    for (const x of [-1, 1])
      for (const y of [-1, 1]) {
        f.line(x * s + (x * w) / 2, y * s, x * (s - l), y * s, w, c, 1, z)
        f.line(x * s, y * s + (y * w) / 2, x * s, y * (s - l), w, c, 1, z)
      }
  }
  draw(0.44, PLATE, 0)
  draw(0.24, color, 0.01)
  return visual(parent, "Corners", material, f.done(), 28).getSceneObject()
}

/** Red sign for a place the cable must not go. */
export class WrongSign {
  readonly root: SceneObject
  private readonly title: Text
  private readonly why: Text
  constructor(parent: SceneObject, font: Font, material: Material) {
    this.root = global.scene.createSceneObject("Wrong place")
    this.root.setParent(parent)
    const icon = new Flat().disc(0, 0, 1.24, PLATE).disc(0, 0, 1.1, RED, 1, 0.01).line(-0.44, -0.44, 0.44, 0.44, 0.27, WHITE, 1, 0.02).line(-0.44, 0.44, 0.44, -0.44, 0.27, WHITE, 1, 0.02)
    // The card stands beside the icon, so the other sockets above and below stay in view.
    icon.round(2.4, -1.75, 26, 1.75, 0.36, PLATE).rect(2.76, -1.75, 25.64, -1.63, RED, 1, 0.01)
    visual(this.root, "Sign", material, icon.done(), 40)
    this.title = words(this.root, font, "", 20 * PX, hex("#FF6B73"), "l", 41)
    this.title.getSceneObject().getTransform().setLocalPosition(new vec3(3.2, 0.65, 0.05))
    this.why = words(this.root, font, "", 14.5 * PX, WHITE, "l", 41)
    this.why.getSceneObject().getTransform().setLocalPosition(new vec3(3.2, -0.85, 0.05))
    this.root.enabled = false
  }
  show(at: vec3, title: string, why: string): void {
    this.root.enabled = true
    this.root.getTransform().setLocalPosition(at)
    this.title.text = title
    this.why.text = why
  }
  hide(): void {
    this.root.enabled = false
  }
}

/** An invisible box that can be pinched or poked. */
export function pressArea(parent: SceneObject, name: string, at: vec3, size: vec3): Interactable {
  const o = global.scene.createSceneObject(name)
  o.setParent(parent)
  o.getTransform().setLocalPosition(at)
  const c = o.createComponent("Physics.ColliderComponent") as ColliderComponent
  const s = Shape.createBoxShape()
  s.size = size
  c.shape = s
  const it = o.createComponent(Interactable.getTypeName()) as Interactable
  it.targetingMode = 7
  return it
}
