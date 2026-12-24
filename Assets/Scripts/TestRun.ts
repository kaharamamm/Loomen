// One strength test: how the press moves and how the load climbs. Same numbers as model/run.py.
// u counts twelfths of a second: 5-40 down to the sample, 40-70 load, 70-73 it breaks, then the pieces fall.
import {clamp, smooth} from "./Shapes"

export const CONTACT = 40
export const PEAK_U = 70
export const BROKEN_U = 73
export const END_U = 96
const AREA = 1963.5
const RATE = (0.25 * AREA) / 1000
const TOE = 4
const KNEE = 36.5
export const PEAK = 39.3
const END_SLOPE = 0.35
const DROP = 1.6
const TK = KNEE / RATE + TOE
const TD = (PEAK - KNEE) / ((RATE * (1 + END_SLOPE)) / 2)
export const PEAK_TIME = TK + TD

/** kN after t seconds: short soft start, straight climb, slight bend, then a sharp drop. */
export function load(t: number): number {
  if (t <= 0) return 0
  if (t < TK) return Math.min(KNEE, RATE * (t - TOE * (1 - Math.exp(-t / TOE))))
  if (t <= PEAK_TIME) {
    const s = t - TK
    return KNEE + RATE * (s - ((1 - END_SLOPE) * s * s) / (2 * TD))
  }
  const s = Math.min(1, (t - PEAK_TIME) / DROP)
  return PEAK * (0.06 + 0.94 * Math.exp(-6 * s) * (1 - s))
}
export function seconds(u: number): number {
  if (u < CONTACT) return 0
  if (u < PEAK_U) return (PEAK_TIME * (u - CONTACT)) / (PEAK_U - CONTACT)
  return PEAK_TIME + DROP * Math.min(1, (u - PEAK_U) / (BROKEN_U - PEAK_U))
}
export function broken(u: number): number {
  const b = clamp((u - PEAK_U) / (BROKEN_U - PEAK_U), 0, 1)
  return b * (2 - b)
}
const approach = (u: number): number => smooth((u - 5) / 35) * 0.5 + clamp((u - 5) / 35, 0, 1) * 0.5
function squash(u: number): number {
  const t = Math.min(PEAK_TIME, seconds(u))
  return 0.5 * (0.25 * (1 - Math.exp(-t / TOE)) + (0.75 * load(t)) / PEAK)
}
export const position = (u: number): number => 56 * approach(u) + squash(u) + 6 * broken(u)
export const stress = (kn: number): number => (kn * 1000) / AREA
/** Height of the crosshead in cm. */
export const height = (u: number, z0: number, zc: number): number => z0 - (z0 - zc) * approach(u) - 0.1 * squash(u) - 0.6 * broken(u)
