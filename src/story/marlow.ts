import type { Item } from '../model'

// Optional records and the second source for the door assignment.
export const marlow: Item[] = [
  {
    id: 'leaves', app: 'feed', title: 'Please hold for leaves', from: 'maya', time: 'Nov 2, 2025', image: 'park',
    body: 'Asked Jules to walk through those leaves for my sound library. Turns out the sound of fall is forty seconds of my sibling doing an impression of our mom trying to back the car out.',
    lines: [
      { from: 'jules', text: 'you said do it naturally. that’s how i walk' },
      { from: 'kit', text: 'Send it in for that harbor job. You can borrow my good headphones.' },
      { from: 'ruth', text: 'There is a blind spot in that car the size of a horse.' },
    ],
  },
  {
    id: 'regulars', app: 'notes', title: 'If you’re covering the counter', time: 'Jan 6',
    body: 'The man who asks if there’s a dog in the picture needs to know if the dog makes it. Give him the ending.\n\nMrs. Wu brings her own bowl. It holds a small popcorn exactly, we measured. Her husband painted those fish.\n\nIf a kid turns out their pockets to pay, take one coin and say they’ve got the right night for the special. Mom keeps the difference in the ginger jar.',
  },
  {
    id: 'atlas', app: 'mail', title: 'The field recording job is yours', from: 'Oona Price • Sound Atlas', time: 'Wed, 10:13 AM', unlock: 1,
    body: 'Maya,\n\nA unanimous yes. We all want to meet the woman from the parking lot recording.\n\nYou get the ferry routes, the old cannery and six weeks on the water. I know you wanted the Marlow in the collection too. Leave your phone recording up there for a reel on Friday. Give us the whole thing, even the dull bits. We’ve got room.\n\nSee you at the pier on Monday. Bring a change of socks.\nOona',
  },
  {
    id: 'silence', app: 'feed', title: 'Did the last reel break?', from: 'Eve Cho', time: 'Fri, 9:22 PM', unlock: 1,
    body: 'That was a funny end to things. The lights went down again for the memorial and the screen stayed white. Ruth called upstairs twice. Then she said Maya needed a minute and asked us to talk to the person beside us about Inez.',
    lines: [
      { from: 'Danika Moss', text: 'Kit was halfway down the aisle with a pink piece of paper. She went straight back out.' },
      { from: 'Eve Cho', text: 'I had a whole speech in my head about the apples and I couldn’t get a word out.' },
    ],
  },
  {
    id: 'correction', app: 'mail', title: 'Tomorrow at eight', from: 'Harbor TV • News desk', time: 'Fri, 8:46 PM', unlock: 1,
    body: 'Maya,\n\nYour mother sent us the duty sheet herself. She wants the correction to go out live. We’ve booked her for the first ten minutes tomorrow. She asked if Daniel could hear her from upstate. He can. I checked.\n\nYour sound man says you’ve withdrawn the release. We’ll pull the rerun. Please hang on to the original with the signature. Our lawyer wants to see it Monday.',
  },
  {
    id: 'collection', app: 'mail', title: 'Collection times • lobby equipment', from: 'Four for a Dollar', time: 'Thu, 1:40 PM', unlock: 2,
    body: 'Hello Marlow team,\n\nOur operator has to make the last ferry. We’ll close out at 9:15 sharp, before the feature lets out. Leave the old strips on the wall. We’ll take them down for you and return them in a box.\n\nThe last one’s on us. Staff can press the green button twice for a free sitting. There should still be a few paper props left under the bench.',
  },
  {
    id: 'ruthTape', app: 'feed', title: 'Ten years on', from: 'Coast Radio', time: 'Oct 2, 2018', unlock: 4,
    body: 'At the Marlow, Ruth Vale still buys ticket B14 for every premiere.\n\nHOST   “Was that Inez’s favorite seat?”\n\nRUTH   “It’s where she left her scarf. She was saving it for her little sister. First employee perk, a free movie for Kit.”\n\nHOST   “You were the one who showed her around?”\n\nRUTH   “Daniel did the afternoon. We traded at seven. I was the evening door lead. I gave her my good flashlight. I tied her tie for her.”\n\n[An empty seat springs up.]\n\nRUTH   “I can’t get that one to stay down.”',
  },
  {
    id: 'samStrip', app: 'audio', title: 'Sam • voicemail', from: 'sam', time: 'Fri, 9:15 PM', unlock: 5,
    body: '00:00   “May? The machine ate it. I think the lady sends you copies of anything that doesn’t print.”\n\n00:07   “I thought you knew. I was counting on you knowing so I wouldn’t have to say it.”\n\n00:16   [A public hand dryer starts up.]\n\n00:19   “You can yell at me after. I’ll wait for you by the stairs.”',
  },
]
