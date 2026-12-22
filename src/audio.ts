import { createAudioPlayer, type AudioPlayer } from 'expo-audio'
import type { Film } from './world/films'

export type Mood = 'theme' | 'search' | 'press' | 'end'
export type Levels = { on: boolean; master: number; music: number; effects: number; ambience: number }

const scores: Record<Film, Record<Mood, number>> = {
  marlow: {
    theme: require('../assets/audio/marlow-theme.mp3'),
    search: require('../assets/audio/marlow-search.mp3'),
    press: require('../assets/audio/marlow-press.mp3'),
    end: require('../assets/audio/marlow-end.mp3'),
  },
  tide: {
    theme: require('../assets/audio/tide-theme.mp3'),
    search: require('../assets/audio/tide-search.mp3'),
    press: require('../assets/audio/tide-press.mp3'),
    end: require('../assets/audio/tide-end.mp3'),
  },
  pineglass: {
    theme: require('../assets/audio/pineglass-theme.mp3'),
    search: require('../assets/audio/pineglass-search.mp3'),
    press: require('../assets/audio/pineglass-press.mp3'),
    end: require('../assets/audio/pineglass-end.mp3'),
  },
}
const beds: Record<Film, number> = {
  marlow: require('../assets/audio/marlow-bed.mp3'),
  tide: require('../assets/audio/tide-bed.mp3'),
  pineglass: require('../assets/audio/pineglass-bed.mp3'),
}
const openings: Record<Film, number> = {
  marlow: require('../assets/audio/marlow-opening.mp3'),
  tide: require('../assets/audio/tide-opening.mp3'),
  pineglass: require('../assets/audio/pineglass-opening.mp3'),
}
const solves: Record<Film, number> = {
  marlow: require('../assets/audio/marlow-solve.mp3'),
  tide: require('../assets/audio/tide-solve.mp3'),
  pineglass: require('../assets/audio/pineglass-solve.mp3'),
}
// More than one take of a sound keeps quick taps from sounding like a machine.
const effects = {
  tap: [
    require('../assets/audio/fx-tap-1.wav'),
    require('../assets/audio/fx-tap-2.wav'),
    require('../assets/audio/fx-tap-3.wav'),
  ],
  switch: [require('../assets/audio/fx-switch.wav')],
  open: [require('../assets/audio/fx-open.wav')],
  close: [require('../assets/audio/fx-close.wav')],
  unlock: [require('../assets/audio/fx-unlock.wav')],
  page: [require('../assets/audio/fx-page-1.wav'), require('../assets/audio/fx-page-2.wav')],
  pin: [require('../assets/audio/fx-pin-1.wav'), require('../assets/audio/fx-pin-2.wav')],
  unpin: [require('../assets/audio/fx-unpin.wav')],
  connect: [require('../assets/audio/fx-connect.wav')],
  message: [require('../assets/audio/fx-message.wav')],
  notify: [require('../assets/audio/fx-notify.wav')],
  miss: [require('../assets/audio/fx-miss.wav')],
  projector: [require('../assets/audio/fx-projector.wav')],
}
export type Effect = keyof typeof effects

const STEP = 50
// The last three seconds of every loop repeat its first three.
const OVERLAP = 3

// One endless sound. A second player starts the loop again underneath the first,
// so there is never a gap where a file ends.
class Loop {
  private players: AudioPlayer[]
  private current = 0
  private level = 0
  goal = 0
  constructor(
    readonly source: number,
    private readonly fade: number,
  ) {
    this.players = [createAudioPlayer(source)]
  }
  get silent() {
    return this.level < 0.001 && this.goal === 0
  }
  step(gain: number, quick: boolean) {
    const rate = STEP / 1000 / (quick ? 0.16 : this.fade)
    this.level += Math.max(-rate, Math.min(rate, this.goal - this.level))
    const now = this.players[this.current]
    if (this.level < 0.001) {
      this.players.forEach((p) => p.playing && p.pause())
      return
    }
    if (!now.playing) now.play()
    const { duration, currentTime } = now
    let blend = 0
    if (duration > OVERLAP * 2 && currentTime > duration - OVERLAP) {
      blend = Math.min(1, (currentTime - duration + OVERLAP) / (OVERLAP - 0.35))
      const other = 1 - this.current
      const next = (this.players[other] ??= createAudioPlayer(this.source))
      if (!next.playing) {
        void next.seekTo(currentTime - duration + OVERLAP)
        next.play()
      }
      next.volume = gain * this.level * blend
      if (blend === 1) {
        now.pause()
        void now.seekTo(0)
        this.current = other
        return
      }
    }
    now.volume = gain * this.level * (1 - blend)
  }
  release() {
    this.players.forEach((p) => p.remove())
  }
}

// Everything the game plays except the evidence recordings, which have their own controls.
export class Mixer {
  private music = new Map<string, Loop>()
  private bed = new Map<Film, Loop>()
  private pools = new Map<number, AudioPlayer>()
  private turns = new Map<string, number>()
  private film?: { player: AudioPlayer; held: boolean; moved: number }
  private timer?: ReturnType<typeof setInterval>
  private levels: Levels = { on: false, master: 1, music: 1, effects: 1, ambience: 1 }
  private want: { film: Film; mood: Mood | null; ambience: number } = { film: 'marlow', mood: null, ambience: 0 }
  private quiet = false
  private paused = false
  private ready = true

  // Browsers refuse sound until the first touch.
  waitForTouch() {
    if (typeof window === 'undefined' || !window.addEventListener) return
    this.ready = false
    const wake = () => {
      this.ready = true
      window.removeEventListener('pointerdown', wake, true)
      window.removeEventListener('keydown', wake, true)
      this.wake()
    }
    window.addEventListener('pointerdown', wake, true)
    window.addEventListener('keydown', wake, true)
  }
  set(levels: Levels) {
    this.levels = levels
    if (this.film) this.film.player.volume = levels.on ? levels.master * Math.max(levels.music, levels.effects) : 0
    this.wake()
  }
  scene(film: Film, mood: Mood | null, ambience: number) {
    this.want = { film, mood, ambience }
    this.wake()
  }
  // Evidence is played in silence, so nothing hides a detail in it.
  duck(quiet: boolean) {
    this.quiet = quiet
    this.wake()
  }
  pause(paused: boolean) {
    this.paused = paused
    this.wake()
  }
  private wake() {
    this.timer ??= setInterval(this.step, STEP)
  }
  private step = () => {
    const { on, master, music, ambience } = this.levels
    const { film, mood } = this.want
    const live = on && this.ready && !this.quiet && !this.paused && !this.film
    const key = mood && film + mood
    if (live && key && !this.music.has(key)) this.music.set(key, new Loop(scores[film][mood], 2.4))
    if (live && this.want.ambience && !this.bed.has(film)) this.bed.set(film, new Loop(beds[film], 3.2))
    const quick = !on || this.quiet || this.paused
    this.music.forEach((loop, k) => (loop.goal = live && k === key ? 1 : 0))
    this.bed.forEach((loop, k) => (loop.goal = live && k === film ? this.want.ambience : 0))
    this.music.forEach((loop) => loop.step(master * music * 0.8, quick))
    this.bed.forEach((loop) => loop.step(master * ambience, quick))
    // Let go of whatever has faded out and belongs to somewhere else.
    this.music.forEach((loop, k) => {
      if (loop.silent && k !== key) {
        loop.release()
        this.music.delete(k)
      }
    })
    this.bed.forEach((loop, k) => {
      if (loop.silent && k !== film) {
        loop.release()
        this.bed.delete(k)
      }
    })
    if (!live && [...this.music.values(), ...this.bed.values()].every((loop) => loop.silent)) {
      clearInterval(this.timer)
      this.timer = undefined
    }
  }
  private once(source: number, gain: number) {
    let player = this.pools.get(source)
    if (!player) this.pools.set(source, (player = createAudioPlayer(source)))
    player.volume = Math.min(1, gain)
    if (player.currentTime > 0) void player.seekTo(0)
    player.play()
  }
  effect(kind: Effect | 'solve') {
    const { on, master, effects: level } = this.levels
    if (!on || !this.ready || this.paused || !level || !master) return
    if (kind === 'solve') return this.once(solves[this.want.film], master * level)
    const takes = effects[kind]
    const turn = (this.turns.get(kind) ?? -1) + 1
    this.turns.set(kind, turn)
    this.once(takes[turn % takes.length], master * level)
  }
  preload() {
    for (const takes of Object.values(effects))
      for (const source of takes) if (!this.pools.has(source)) this.pools.set(source, createAudioPlayer(source))
  }
  openingStart(film: Film) {
    this.openingStop()
    const player = createAudioPlayer(openings[film])
    const { on, master, music, effects: level } = this.levels
    player.volume = on ? master * Math.max(music, level) : 0
    this.film = { player, held: false, moved: 0 }
    if (this.ready) player.play()
    this.wake()
  }
  openingHold(held: boolean) {
    if (!this.film || this.film.held === held) return
    this.film.held = held
    if (held) this.film.player.pause()
    else this.film.player.play()
  }
  // The picture leads. If a slow frame lets the sound run ahead, bring it back.
  openingSync(seconds: number) {
    const film = this.film
    if (!film || film.held || !film.player.playing) return
    const off = film.player.currentTime - seconds
    if (Math.abs(off) < 0.18 || Date.now() - film.moved < 1200) return
    film.moved = Date.now()
    void film.player.seekTo(seconds)
  }
  openingStop() {
    this.film?.player.pause()
    this.film?.player.remove()
    this.film = undefined
    this.wake()
  }
  dispose() {
    clearInterval(this.timer)
    this.timer = undefined
    this.film?.player.remove()
    this.music.forEach((loop) => loop.release())
    this.bed.forEach((loop) => loop.release())
    this.pools.forEach((p) => p.remove())
    this.music.clear()
    this.bed.clear()
    this.pools.clear()
  }
}
