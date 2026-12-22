// All times are display-ready. Image keys are mapped to bundled sources by src/art.ts.
export type AppId = 'messages' | 'photos' | 'mail' | 'notes' | 'feed' | 'audio'
export type Person = { id: string; name: string; role: string; avatar?: string }
export type Line = { from: string; text: string; time?: string; image?: string }
export type Item = {
  id: string
  app: AppId
  title: string
  time: string
  from?: string // person id, or plain sender name
  body?: string // prose, caption or transcript
  lines?: Line[] // for messages, from = person id
  image?: string
  unlock?: number // visible at or after N solved deductions. Default 0.
  label?: string // shorter evidence title, safe when unsolved
}
export type Question = {
  title: string // short board title
  prompt: string
  hints: string[]
  solutions: string[][] // any ONE set is sufficient, order irrelevant, sets must have same length
  excerpts?: Record<string, string> // Verbatim matches, only shown after a deduction
  reconstruction?: 'sync' | 'access' | 'splice' | 'photo'
  reveal: string // deduction when solved
}
export type Ending = { choice: string; title: string; paragraphs: string[] }
export type Story = {
  id: string
  title: string
  teaser: string
  intro: string[] // brief paragraphs for opening
  owner: string // id
  people: Person[]
  items: Item[]
  questions: Question[]
  suspects: string[] // person ids
  culprit: string
  rebuttals: Record<string, string> // wrong person id -> why not
  solution: string[] // full final reveal
  incoming: string[]
  dilemma: string
  endings: Ending[]
  clock: string // phone time
  date: string // phone date
}
