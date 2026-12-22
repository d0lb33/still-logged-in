import type { Question, Story } from '../model'

export type CaseCheckpoint = {
  scene: 'accuse' | 'confession' | 'ring' | 'call'
  suspect: string
  adjustment: number
  frame: number
}

export type GameState = {
  checkpoint: CaseCheckpoint | null
  started: boolean
  /** A private first impression. 'open' explicitly leaves it undecided. */
  theory: string | null
  projected: boolean
  reconstructing: boolean
  solved: number
  /** Keep the player's actual evidence, including alternate valid proofs. */
  proofs: string[][]
  readIds: string[]
  pins: string[]
  selected: string[]
  hints: number
  failed: boolean
  /** The deduction has been made but hasn't yet been acknowledged. */
  revealing: string[] | null
  ending: number | null
}

export type Action =
  | {
      type:
        'start' | 'reset' | 'hint' | 'check' | 'continue' | 'clear' | 'project' | 'retry' | 'reconstructed'
    }
  | { type: 'pin' | 'read' | 'select'; id: string }
  | { type: 'finish'; index: number }
  | { type: 'theory'; id: string }
  | { type: 'checkpoint'; value: CaseCheckpoint }

export function newGame(): GameState {
  return {
    started: false,
    checkpoint: null,
    theory: null,
    projected: false,
    reconstructing: false,
    solved: 0,
    proofs: [],
    readIds: [],
    pins: [],
    selected: [],
    hints: 0,
    failed: false,
    revealing: null,
    ending: null,
  }
}

function available(story: Story, solved: number, id: string) {
  return story.items.some((item) => item.id === id && (item.unlock ?? 0) <= solved)
}

const toggle = (ids: string[], id: string) =>
  ids.includes(id) ? ids.filter((value) => value !== id) : [...ids, id]

export function required(q: Question) {
  return q.solutions[0].length
}

export function proves(q: Question, ids: string[]) {
  return q.solutions.some((set) => set.length === ids.length && set.every((id) => ids.includes(id)))
}

/** Keep only links that fit one proof, even if the player mixed two alternate routes. */
export function supporting(q: Question, selected: string[]) {
  const candidates = q.solutions.map((set) => selected.filter((id) => set.includes(id)))
  return candidates.reduce((best, ids) => (ids.length > best.length ? ids : best), [])
}

/** All input paths (including the phone and the board) obey the same unlock rules. */
export function step(story: Story, state: GameState, action: Action): GameState {
  const q = story.questions[state.solved]
  const active = !state.revealing && q
  switch (action.type) {
    case 'reset':
      return newGame()
    case 'start':
      return state.started ? state : { ...state, started: true }
    case 'theory':
      if (
        !active ||
        state.solved !== 3 ||
        state.theory !== null ||
        (action.id !== 'open' && !story.suspects.includes(action.id))
      )
        return state
      return { ...state, theory: action.id }
    case 'project':
      return state.projected ? state : { ...state, projected: true }
    case 'read':
    case 'pin': {
      if (!available(story, state.solved, action.id)) return state
      const seen = state.readIds.includes(action.id)
        ? state
        : { ...state, readIds: [...state.readIds, action.id] }
      if (action.type === 'read') return seen
      return {
        ...seen,
        pins: toggle(state.pins, action.id),
        selected: state.selected.filter((id) => id !== action.id),
        failed: state.failed && !state.selected.includes(action.id),
      }
    }
    case 'select':
      if (!active || !state.pins.includes(action.id)) return state
      if (state.failed && !state.selected.includes(action.id)) {
        return { ...state, selected: [...supporting(q, state.selected), action.id], failed: false }
      }
      if (state.selected.length >= required(q) && !state.selected.includes(action.id)) return state
      return { ...state, selected: toggle(state.selected, action.id), failed: false }
    case 'retry':
      if (!active || !state.failed) return state
      return { ...state, selected: supporting(q, state.selected), failed: false }
    case 'clear':
      return state.selected.length ? { ...state, selected: [], failed: false } : state
    case 'hint':
      if (!active || state.hints >= q.hints.length) return state
      return { ...state, hints: state.hints + 1 }
    case 'check':
      if (!active || state.selected.length !== required(q)) return state
      if (!proves(q, state.selected)) return { ...state, failed: true }
      return {
        ...state,
        revealing: state.selected,
        reconstructing: !!q.reconstruction,
        selected: [],
        hints: 0,
        failed: false,
      }
    case 'reconstructed':
      return state.reconstructing && state.revealing ? { ...state, reconstructing: false } : state
    case 'continue':
      if (!state.revealing || state.reconstructing) return state
      return {
        ...state,
        solved: state.solved + 1,
        proofs: [...state.proofs, state.revealing],
        revealing: null,
      }
    case 'checkpoint': {
      const v = action.value
      if (
        q ||
        state.revealing ||
        state.ending !== null ||
        !v ||
        !['accuse', 'confession', 'ring', 'call'].includes(v.scene) ||
        !story.suspects.includes(v.suspect) ||
        !Number.isInteger(v.adjustment) ||
        Math.abs(v.adjustment) > 15 ||
        !Number.isInteger(v.frame) ||
        v.frame < 0 ||
        (v.scene !== 'accuse' && v.suspect !== story.culprit)
      )
        return state
      return {
        ...state,
        checkpoint: { scene: v.scene, suspect: v.suspect, adjustment: v.adjustment, frame: v.frame },
      }
    }
    case 'finish':
      if (
        q ||
        state.revealing ||
        state.ending !== null ||
        !Number.isInteger(action.index) ||
        !story.endings[action.index]
      )
        return state
      return { ...state, checkpoint: null, ending: action.index }
  }
}

/** Replay only the still-valid chain. A removed clue must never strand the next case. */
export function restore(story: Story, data: string | null): GameState {
  if (!data) return newGame()
  let save: Partial<GameState> | null
  try {
    save = JSON.parse(data)
  } catch {
    return newGame()
  }
  if (save?.started !== true) return newGame()

  const state = { ...newGame(), started: true, projected: save.projected === true }
  const visibleIds = (value: unknown): string[] =>
    Array.isArray(value)
      ? [...new Set(value.filter((id) => typeof id === 'string' && available(story, state.solved, id)))]
      : []
  if (Array.isArray(save.proofs)) {
    for (const proof of save.proofs) {
      const q = story.questions[state.solved]
      let valid = visibleIds(proof)
      // The first release accepted either witness instead of the actual
      // strip. Preserve a completed deduction on those saves only.
      if (
        story.id === 'the-last-showing' &&
        !('theory' in save) &&
        state.solved === 5 &&
        valid.length === 2 &&
        valid.includes('jam') &&
        (valid.includes('strip') || valid.includes('samStrip'))
      ) {
        valid = visibleIds(['print', 'jam'])
      }
      if (!q || !proves(q, valid)) break
      state.proofs.push(valid)
      state.solved++
    }
  }
  if (
    state.solved >= 3 &&
    typeof save.theory === 'string' &&
    (save.theory === 'open' || story.suspects.includes(save.theory))
  )
    state.theory = save.theory
  state.pins = visibleIds(save.pins)
  state.readIds = [...new Set([...visibleIds(save.readIds), ...state.pins, ...state.proofs.flat()])]
  if (save.solved !== state.solved) return state

  const q = story.questions[state.solved]
  const pending = visibleIds(save.revealing)
  if (q && proves(q, pending)) {
    state.revealing = pending
    state.reconstructing = !!q.reconstruction && save.reconstructing === true
  }
  if (q && !state.revealing) {
    state.selected = visibleIds(save.selected)
      .filter((id) => state.pins.includes(id))
      .slice(0, required(q))
    if (typeof save.hints === 'number' && Number.isInteger(save.hints)) {
      state.hints = Math.max(0, Math.min(save.hints, q.hints.length))
    }
    state.failed = save.failed === true && state.selected.length === required(q) && !proves(q, state.selected)
  }
  if (typeof save.ending === 'number') return step(story, state, { type: 'finish', index: save.ending })
  return save.checkpoint ? step(story, state, { type: 'checkpoint', value: save.checkpoint }) : state
}
