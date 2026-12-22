import type { Item, Question } from '../model'
import { supporting } from './engine'

// These responses belong to their particular proof. No future evidence is named.
type Direction = {
  missing: string
  found: Record<string, string>
  distractions?: Record<string, string>
}
const prompts: Record<string, Direction> = {
  'tide-spare': {
    missing: 'Match the key’s color to a room number, then find out what the hotel set up there.',
    found: {
      'tide-spare': 'You have the room number. Who at the hotel would know what it was booked for?',
      'tide-room': 'Three doors. Find something that tells you which one the coral key opens.',
    },
    distractions: { 'tide-cora': 'Cora mentions a second key. Did Theo keep a picture of it?' },
  },
  'tide-film': {
    missing: 'Find the words that made Cora stop filming and a record of the first time you read them.',
    found: {
      'tide-film': 'You know the line that stopped the shoot. What did Nell post the day she got it?',
      'tide-nineteen': 'You have the original line. Listen to what Theo said just before Cora interrupted.',
    },
  },
  'tide-prints': {
    missing: 'Track the original mail. Who had that box on the ship in 2019?',
    found: {
      'tide-prints': 'The printer gives a ship and box number. Look for the crew assignments.',
      'tide-roster': 'You know who had each box. Who handled the originals before the reprints went out?',
    },
  },
  'signal-monitor': {
    missing: 'The tune stays the same. What else do you hear after the singer changes?',
    found: {
      'signal-monitor': 'Two taps, a scrape, two taps. Who else knows the signal?',
      'signal-lou': 'You have the code. Find the moment someone uses it on air.',
    },
  },
  'signal-cast': {
    missing: 'Compare what the gate attendant saw with a description from the year Cal vanished.',
    found: {
      'signal-cast': 'You know what Cal looked like. Who saw the boy up close tonight?',
      'signal-gate': 'Fran saw the writing on the cast. Look for the old interview about it.',
    },
  },
  'signal-log': {
    missing: 'First trace the button press to a line number. Then check the wiring.',
    found: {
      'signal-log': 'Trust the number. When did someone last check which phone lights up?',
      'signal-test': 'You have the wiring. Which line actually put the booth on hold?',
    },
    distractions: { 'signal-watch': 'The cameras show who sat where. Trace the call to a desk first.' },
  },
  ovation: {
    missing: 'Find two versions of the moment the lights came up. Compare the sounds behind Maya.',
    found: {
      ovation: 'That’s the live feed. Where else can you hear that odd clatter?',
      take: 'You have the rehearsal. What did the audience actually hear?',
    },
    distractions: {
      show: 'A backup was planned. Which two recordings prove someone used it?',
      siblings: 'Jules remembers the snort. Can you find it in two recordings?',
    },
  },
  rain: {
    missing: 'Look for the same noise on both sides of the balcony, upstairs and out in the alley.',
    found: {
      rain: 'The memo starts at 9:04. You need an outside clock for the sound at the end.',
      van: 'The van heard glass and a song. Did anything upstairs catch both sounds?',
    },
    distractions: {
      help: 'Denny found Maya later. Look for a record of the impact itself.',
    },
  },
  door: {
    missing: 'Track one numbered pass. Who had access to it when it was used?',
    found: {
      door: 'The reader only knows the pass number. What did its owner do with it earlier?',
      handover: 'You know where the pass was left. Where did it go after that?',
    },
    distractions: {
      plan: 'The inventory counts the cards. Find the one that changed hands.',
    },
  },
  broadcast: {
    missing: 'Find the child’s actual words, once in public and once at home.',
    found: {
      broadcast: 'That’s the version the town heard. When did you first say those words?',
      five: 'Your birthday is one half of it. Find the other question they made you answer.',
    },
    distractions: {
      edit: 'The order describes an edit. Find both sides of the cut.',
      bird: 'The bird survived. What about the sound of your voice?',
    },
  },
  incident: {
    missing: 'Someone on duty that night left a record. Match their account to the staff assignments.',
    found: {
      incident: 'Inez gives you a job title. Who worked that shift?',
      rota: 'That puts someone on the door. Who saw them put on the chain?',
      ruthTape: 'That’s one side of the story. Who actually saw the chain go on?',
    },
    distractions: {
      wrong: 'Maya already knew. What two documents convinced her?',
    },
  },
  print: {
    missing: 'Find two independent records with the same file number. Which one can put faces to the times?',
    found: {
      print: 'The photos show what Kit left out. Find the time the booth logged for each frame.',
      jam: 'The report gives you four times. Find the actual frames from that job.',
    },
    distractions: {
      strip: 'You have a statement. What did the camera actually capture?',
      samStrip: 'You have a message about the fault. Look for a record from the machine itself.',
      spare: 'Maya had a hunch. What did the lobby camera actually see?',
    },
  },
}

export function correction(q: Question, selected: string[]) {
  const keep = supporting(q, selected)
  const guide = prompts[q.solutions[0][0]]
  const reason =
    guide?.found[keep[0]] ||
    selected.map((id) => guide?.distractions?.[id]).find(Boolean) ||
    guide?.missing ||
    'The evidence leaves a gap. Try a different source or ask for a hint.'
  return { keep, reason }
}

export function partitionPins(items: Item[], proofs: string[][], selected: string[]) {
  const filed = new Set(proofs.flat())
  const active: Item[] = []
  const used: Item[] = []
  for (const item of items) {
    if (filed.has(item.id) && !selected.includes(item.id)) used.push(item)
    else active.push(item)
  }
  return { active, used }
}
