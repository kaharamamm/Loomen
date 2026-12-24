// The Lens's sounds. Each one comes from the thing it belongs to.
const TRACKS: {[k: string]: AudioTrackAsset} = {
  light: requireAsset("../Sounds/light.mp3") as AudioTrackAsset,
  off: requireAsset("../Sounds/off.mp3") as AudioTrackAsset,
  grab: requireAsset("../Sounds/grab.mp3") as AudioTrackAsset,
  plug: requireAsset("../Sounds/plug.mp3") as AudioTrackAsset,
  wrong: requireAsset("../Sounds/wrong.mp3") as AudioTrackAsset,
  ready: requireAsset("../Sounds/ready.mp3") as AudioTrackAsset,
  start: requireAsset("../Sounds/start.mp3") as AudioTrackAsset,
  motor: requireAsset("../Sounds/motor.mp3") as AudioTrackAsset,
  raise: requireAsset("../Sounds/raise.mp3") as AudioTrackAsset,
  load: requireAsset("../Sounds/load.mp3") as AudioTrackAsset,
  break: requireAsset("../Sounds/break.mp3") as AudioTrackAsset,
  fall: requireAsset("../Sounds/fall.mp3") as AudioTrackAsset
}

export class Sounds {
  /** Names of the sounds played so far, oldest first. The tests read it. */
  readonly heard: string[] = []
  private players: {[k: string]: AudioComponent} = {}
  private waiting: {name: string; at: vec3; time: number}[] = []

  constructor(parent: SceneObject) {
    for (const k in TRACKS) {
      const o = global.scene.createSceneObject("Sound " + k)
      o.setParent(parent)
      const a = o.createComponent("Component.AudioComponent") as AudioComponent
      a.audioTrack = TRACKS[k]
      this.players[k] = a
    }
  }
  /** Call once the Lens has started: the ears are the wearer's. */
  begin(ears: SceneObject): void {
    if (!ears.getComponent("Component.AudioListenerComponent")) ears.createComponent("Component.AudioListenerComponent")
    for (const k in this.players) {
      const a = this.players[k]
      a.playbackMode = Audio.PlaybackMode.LowLatency
      // Direction only: leaning in must not change how loud things are against each other.
      a.spatialAudio.enabled = true
      a.spatialAudio.positionEffect.enabled = true
      a.spatialAudio.distanceEffect.enabled = false
      a.spatialAudio.directivityEffect.enabled = false
    }
  }
  play(name: string, at: vec3, wait = 0): void {
    if (wait > 0) {
      this.waiting.push({name: name, at: at, time: wait})
      return
    }
    const a = this.players[name]
    a.getSceneObject().getTransform().setLocalPosition(at)
    a.play(1)
    this.heard.push(name)
  }
  /** Cuts a long sound short, softly. */
  stop(name: string): void {
    const a = this.players[name]
    if (!a.isPlaying()) return
    a.fadeOutTime = 0.12
    a.stop(true)
  }
  playing(name: string): boolean {
    return this.players[name].isPlaying()
  }
  tick(dt: number): void {
    const due = this.waiting.filter((w) => (w.time -= dt) <= 0)
    this.waiting = this.waiting.filter((w) => w.time > 0)
    due.forEach((w) => this.play(w.name, w.at))
  }
}
