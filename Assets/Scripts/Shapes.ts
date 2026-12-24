// Small meshes built in code: cables, dashes, plates, brackets. Units are centimetres.
export type RGB = [number, number, number]

export const V = (a: number[]): vec3 => new vec3(a[0], a[1], a[2])
export const clamp = (x: number, a: number, b: number): number => Math.min(b, Math.max(a, x))
export const smooth = (x: number): number => {
  const t = clamp(x, 0, 1)
  return t * t * (3 - 2 * t)
}
export const hex = (h: string): RGB => {
  // Mesh colours are shown as they are, so the page's colour codes need no conversion.
  const c = (i: number): number => parseInt(h.substr(i, 2), 16) / 255
  return [c(1), c(3), c(5)]
}
export const mix = (a: RGB, b: RGB, t: number): RGB => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]

const KEY = new vec3(-0.46, 0.62, 0.63).normalize()
/** Simple studio light for the parts that move and so cannot have baked light. */
export function lit(n: vec3): number {
  return 0.34 + 0.62 * Math.max(0, n.dot(KEY)) + 0.16 * (n.y * 0.5 + 0.5)
}

const LAYOUT = [
  {name: "position", components: 3},
  {name: "color", components: 4}
]
export function newBuilder(): MeshBuilder {
  const b = new MeshBuilder(LAYOUT)
  b.topology = MeshTopology.Triangles
  b.indexType = MeshIndexType.UInt16
  return b
}
export function visual(parent: SceneObject, name: string, material: Material, mesh: RenderMesh | null, order = 0): RenderMeshVisual {
  const o = global.scene.createSceneObject(name)
  o.setParent(parent)
  o.layer = parent.layer
  const v = o.createComponent("Component.RenderMeshVisual") as RenderMeshVisual
  if (mesh) v.mesh = mesh
  v.mainMaterial = material
  v.renderOrder = order
  return v
}

/** Side vectors that turn as little as possible along a path. */
function frames(p: vec3[]): vec3[][] {
  const out: vec3[][] = []
  let u = vec3.up()
  for (let i = 0; i < p.length; i++) {
    const t = p[Math.min(p.length - 1, i + 1)].sub(p[Math.max(0, i - 1)]).normalize()
    let s = u.sub(t.uniformScale(u.dot(t)))
    if (s.length < 0.05) s = new vec3(1, 0, 0).sub(t.uniformScale(t.x))
    u = s.normalize()
    out.push([u, t.cross(u)])
  }
  return out
}

/** A round tube along a path. Colours and thickness can change along the way; it can be moved every frame. */
export class Tube {
  readonly builder = newBuilder()
  constructor(private readonly rings: number, private readonly sides: number, dash = 0) {
    const v: number[] = []
    for (let i = 0; i < rings * sides; i++) v.push(0, 0, 0, 1, 1, 1, 1)
    this.builder.appendVerticesInterleaved(v)
    const idx: number[] = []
    for (let r = 0; r < rings - 1; r++) {
      if (dash > 0 && Math.floor(r / dash) % 2 === 1) continue
      for (let s = 0; s < sides; s++) {
        const a = r * sides + s
        const b = r * sides + ((s + 1) % sides)
        idx.push(a, b, b + sides, a, b + sides, a + sides)
      }
    }
    this.builder.appendIndices(idx)
  }
  get mesh(): RenderMesh {
    return this.builder.getMesh()
  }
  update(path: vec3[], radius: (i: number) => number, color: (i: number, n: vec3) => RGB): void {
    const f = frames(path)
    let k = 0
    for (let r = 0; r < this.rings; r++) {
      const rad = radius(r)
      for (let s = 0; s < this.sides; s++) {
        const a = (s / this.sides) * Math.PI * 2
        const n = f[r][0].uniformScale(Math.cos(a)).add(f[r][1].uniformScale(Math.sin(a)))
        const p = path[r].add(n.uniformScale(rad))
        const c = color(r, n)
        this.builder.setVertexInterleaved(k++, [p.x, p.y, p.z, c[0], c[1], c[2], 1])
      }
    }
    this.builder.updateMesh()
  }
}

/** Points at equal steps along a path. */
export function resample(p: vec3[], n: number): vec3[] {
  const len = [0]
  for (let i = 1; i < p.length; i++) len.push(len[i - 1] + p[i].distance(p[i - 1]))
  const total = len[len.length - 1]
  const out: vec3[] = []
  let j = 0
  for (let i = 0; i < n; i++) {
    const t = (total * i) / (n - 1)
    while (j < p.length - 2 && len[j + 1] < t) j++
    out.push(vec3.lerp(p[j], p[j + 1], clamp((t - len[j]) / Math.max(1e-6, len[j + 1] - len[j]), 0, 1)))
  }
  return out
}
/** Smooth curve through a few points. */
export function spline(c: vec3[], per: number): vec3[] {
  const out: vec3[] = []
  for (let i = 0; i < c.length - 1; i++) {
    const a = c[Math.max(0, i - 1)]
    const b = c[i]
    const d = c[i + 1]
    const e = c[Math.min(c.length - 1, i + 2)]
    for (let k = 0; k < per; k++) {
      const t = k / per
      const q = (x: number, y: number, z: number, w: number): number =>
        0.5 * (2 * y + (z - x) * t + (2 * x - 5 * y + 4 * z - w) * t * t + (3 * y - x - 3 * z + w) * t * t * t)
      out.push(new vec3(q(a.x, b.x, d.x, e.x), q(a.y, b.y, d.y, e.y), q(a.z, b.z, d.z, e.z)))
    }
  }
  out.push(c[c.length - 1])
  return out
}

/** Flat shapes facing +Z. */
export class Flat {
  readonly builder = newBuilder()
  private n = 0
  poly(points: number[][], c: RGB, a = 1, z = 0): Flat {
    const v: number[] = []
    const idx: number[] = []
    points.forEach((p) => v.push(p[0], p[1], z, c[0], c[1], c[2], a))
    for (let i = 1; i < points.length - 1; i++) idx.push(this.n, this.n + i, this.n + i + 1)
    this.builder.appendVerticesInterleaved(v)
    this.builder.appendIndices(idx)
    this.n += points.length
    return this
  }
  rect(x0: number, y0: number, x1: number, y1: number, c: RGB, a = 1, z = 0): Flat {
    return this.poly([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], c, a, z)
  }
  round(x0: number, y0: number, x1: number, y1: number, r: number, c: RGB, a = 1, z = 0): Flat {
    const p: number[][] = []
    const corner = (x: number, y: number, from: number): void => {
      for (let i = 0; i <= 5; i++) {
        const t = from + (i / 5) * (Math.PI / 2)
        p.push([x + r * Math.cos(t), y + r * Math.sin(t)])
      }
    }
    corner(x1 - r, y1 - r, 0)
    corner(x0 + r, y1 - r, Math.PI / 2)
    corner(x0 + r, y0 + r, Math.PI)
    corner(x1 - r, y0 + r, Math.PI * 1.5)
    return this.poly(p, c, a, z)
  }
  disc(x: number, y: number, r: number, c: RGB, a = 1, z = 0): Flat {
    const p: number[][] = []
    for (let i = 0; i < 28; i++) p.push([x + r * Math.cos((i / 28) * Math.PI * 2), y + r * Math.sin((i / 28) * Math.PI * 2)])
    return this.poly(p, c, a, z)
  }
  line(x0: number, y0: number, x1: number, y1: number, w: number, c: RGB, a = 1, z = 0): Flat {
    const l = Math.max(1e-6, Math.hypot(x1 - x0, y1 - y0))
    const nx = (-(y1 - y0) / l) * (w / 2)
    const ny = ((x1 - x0) / l) * (w / 2)
    return this.poly([[x0 - nx, y0 - ny], [x1 - nx, y1 - ny], [x1 + nx, y1 + ny], [x0 + nx, y0 + ny]], c, a, z)
  }
  done(): RenderMesh {
    const m = this.builder.getMesh()
    this.builder.updateMesh()
    return m
  }
}

/** A finished triangle list: position, normal, colour for every corner. */
export function litMesh(data: number[]): RenderMesh {
  const b = newBuilder()
  const v: number[] = []
  const idx: number[] = []
  for (let i = 0; i < data.length / 9; i++) {
    const o = i * 9
    const s = lit(new vec3(data[o + 3], data[o + 4], data[o + 5]))
    v.push(data[o], data[o + 1], data[o + 2], 0.022 + data[o + 6] * s, 0.022 + data[o + 7] * s, 0.022 + data[o + 8] * s, 1)
    idx.push(i)
  }
  b.appendVerticesInterleaved(v)
  b.appendIndices(idx)
  const m = b.getMesh()
  b.updateMesh()
  return m
}

/** A flat picture, its lower left corner at the origin. */
export function picture(w: number, h: number): RenderMesh {
  const quad = new MeshBuilder([
    {name: "position", components: 3},
    {name: "texture0", components: 2}
  ])
  quad.topology = MeshTopology.Triangles
  quad.indexType = MeshIndexType.UInt16
  quad.appendVerticesInterleaved([0, 0, 0, 0, 0, w, 0, 0, 1, 0, w, h, 0, 1, 1, 0, h, 0, 0, 1])
  quad.appendIndices([0, 1, 2, 0, 2, 3])
  quad.updateMesh()
  return quad.getMesh()
}
