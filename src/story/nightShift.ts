import type { Item } from '../model'

const hints = [
  'In Photos, look for a strip of film Maya worked on by hand.',
  'In Messages, Jules remembers the rules of the night shift.',
  'In Notes, find the list of things Maya kept in the biscuit tin.',
]

export const nightShift = {
  title: 'The night shift',
  ids: ['stars', 'nightshift', 'tincan'],
  prompt: 'Maya was making a film for an audience of one. ' + hints[0],
  hints,
  reveal: 'Behind the spare towels you find the biscuit tin. The little projector is inside, already threaded. In Maya’s handwriting on the lid, “For Jules. Watch all the way to the end this time.”',
  codas: [
    [
      'After the screening you take Dad back to your place above the bakery. You balance the projector on the dresser. Dad lies back, still in his good coat.',
      'This is as far as you ever got. Olive lifts a paw at a new light over the bakery.',
      '“Can I see them both again?” Dad asks. You wind back two turns. His thumb covers the switch. You leave it there.',
    ],
    [
      'The home movie ends. Dad packs up his projector. “Hang on,” you say. “She made one more.”',
      'The picture jumps at a splice. A new light comes on above the bakery.',
      'Dad’s asleep beside you. You put your hand over his eyes and wind the film back a few turns. Just for a minute, you want to see both lights on.',
    ],
  ],
}

export const nightShiftItems: Item[] = [
  {
    id: 'stars', app: 'photos', title: 'Needlework', time: 'Tue, 1:12 AM', image: 'stars',
    body: 'Black leader and a sewing needle. Every dot of light is a hole I made by hand. I did a whole row before I realized I was working upside down.\n\nJules remembered the rules of the night shift better than I did.',
  },
  {
    id: 'nightshift', unlock: 1, app: 'messages', title: 'Jules • night shift', from: 'jules', time: 'Mon, 11:43 PM',
    lines: [
      { from: 'maya', text: 'happy last seventeen minutes of your birthday' },
      { from: 'jules', text: 'my towels smell like cinnamon rolls. my socks smell like cinnamon rolls. my toothbrush smells like cinnamon rolls' },
      { from: 'maya', text: 'you moved in over a bakery. walk me through what you thought was going to happen' },
      { from: 'maya', text: 'hey. do you remember the night shift? with the little projector' },
      { from: 'jules', text: 'when i used to sleep in my shoes after the fire?' },
      { from: 'maya', text: 'yeah. the stars on the ceiling' },
      { from: 'jules', text: 'the last eight were windows. you did our whole street' },
      { from: 'jules', text: 'one light for every kid. when they fell asleep you turned their light out' },
      { from: 'maya', text: 'who was last?' },
      { from: 'jules', text: 'you. yours stayed on so if i woke up scared i knew someone was still awake' },
      { from: 'jules', text: 'i always fell asleep before the end. where did it go?' },
      { from: 'maya', text: 'biscuit tin. found it yesterday when i was making a list of what to keep' },
    ],
  },
  {
    id: 'tincan', unlock: 3, app: 'notes', title: 'Biscuit tin', time: 'Fri, 1:33 PM',
    body: 'Keep\n• The little crank projector. New bulb fits.\n• Needle in cork. One spare belt.\n• Eight windows, original. Cracked along the edge.\n• Eight windows, new print. Extra few feet at the end.\n\nTake it off the kitchen table before Jules gets here. Hide it where we used to hide the Christmas presents. Back of the linen closet, behind the towels.',
  },
]
