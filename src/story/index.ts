import type { Story } from '../model'
import { archive } from './archive'

export const story: Story = {
  id: 'the-last-showing',
  title: 'The Last Showing',
  teaser: 'Your sister died on closing night. Her old phone won’t stop lighting up.',
  intro: [
    'You’re Jules Vale. Tonight your family’s cinema closed for good. Your sister Maya got to run the very last reel. You got the cat.',
    'At 9:17 you watched the closing ovation online. Six minutes later, an usher found Maya dead below the projection booth balcony. Police think she slipped in the rain.',
    'You’re still sitting in her kitchen. Something rattles against the cat food tin. Maya’s old phone. It’s still signed in.',
  ],
  clock: '11:08',
  date: 'Friday, October 2',
  owner: 'maya',
  people: [
    { id: 'maya', name: 'Maya Vale', role: 'Your sister · Projectionist', avatar: 'maya' },
    { id: 'jules', name: 'Jules Vale', role: 'You · Maya’s younger sibling' },
    { id: 'ruth', name: 'Ruth Vale', role: 'Your mother · Cinema owner', avatar: 'ruth' },
    { id: 'sam', name: 'Sam Bell', role: 'Maya’s ex · Sound engineer', avatar: 'sam' },
    { id: 'kit', name: 'Kit Reyes', role: 'Maya’s best friend · House manager', avatar: 'kit' },
    { id: 'dan', name: 'Daniel Vale', role: 'Your father · Former projectionist' },
  ],
  items: archive,
  questions: [
    {
      title: 'Last call',
      prompt: 'What happened just before the applause?',
      solutions: [['ovation', 'take']],
      hints: [
        'Hundreds of people heard her. Somebody kept the stream.',
        'Compare the noises between the words. Maya has a terrible recording studio.',
        'Pin “One last bow” in Loop and “Kitchen floor, take 7” in Memos.',
      ],
      excerpts: { ovation: 'A metallic clatter. Two high little mews. A snort.', take: 'A spoon skitters across tile. A cat meows twice. Maya snorts.' },
      reveal: 'The same spoon. The same two mews. The whole town heard Maya in her kitchen on Thursday. At 9:17 tonight she could already have been dead.',
    },
    {
      title: 'Impact', reconstruction: 'sync',
      prompt: 'What time did Maya fall?',
      solutions: [['rain', 'van']],
      hints: [
        'Find the same sound above and below the balcony. You need a second clock.',
        'Something in the alley was damaged. The owner wrote to the theater.',
        'Pin “Room tone • booth” in Memos and “Who covers this?” in Mail.',
      ],
      excerpts: { rain: 'In the alley, a horn plays the first five notes of Happy Birthday.', van: 'Glass goes. Five notes of Happy Birthday.' },
      reveal: '9:12:16. The awning gives way. The van window breaks. Back up a few seconds and there’s your sister, asking somebody to stop pushing.',
    },
    {
      title: 'Upstairs', reconstruction: 'access',
      prompt: 'Who could have reached Maya at 9:12?',
      solutions: [['door', 'handover']],
      hints: [
        'A name on a badge can outlast a job.',
        'Whoever went up had to come back down. Check the staff conversation about the only spare.',
        'Pin “Booth • final access report” in Mail and “Skeleton crew” in Messages.',
      ],
      excerpts: { door: '9:09:41   IN   24   Bell, Samuel', handover: 'My blue booth pass is back on the nail in the cash office. Number 24.' },
      reveal: 'Three keys open the cash office. Sam’s pass went up at 9:09 and came down at 9:14. Two minutes later, Kit handed it in.',
    },
    {
      title: 'The Marlow', reconstruction: 'splice',
      prompt: 'What did Maya find that changed her mind about the tribute?',
      solutions: [['broadcast', 'five']],
      hints: [
        'Go back eighteen years. Compare the news after the fire with something the family kept.',
        'Find the same hiccup in two different recordings. What kind of chain were you talking about?',
        'Pin “The empty seat” in Loop and “Five candles” in Memos.',
      ],
      excerpts: { broadcast: 'Who put the chain on the exit?', five: 'Who put that pretty chain on you?' },
      reveal: 'Dad did put the chain on. Around your neck. Someone changed the question and let you grow up thinking you’d seen him lock a girl inside a burning building.',
    },
    {
      title: 'Six minutes',
      prompt: 'Who really chained the exit?',
      solutions: [['incident', 'rota'], ['incident', 'ruthTape']],
      hints: [
        'Kit saved the words her sister left behind. Inez was training and barely knew anyone’s name.',
        'Who changed shifts before the show? Check the payroll book or an interview recorded ten years later.',
        'Pin “Inez’s locker” in Messages with either “Oct 2, 2008 • duty sheet” in Notes or “Ten years on” in Loop.',
      ],
      excerpts: { incident: 'The lead took it off me and did it anyway.', rota: 'Correction   Ruth Vale, 7 to close', ruthTape: 'We traded at seven. I was the evening door lead.' },
      reveal: 'Mom took Dad’s shift. She chained the exit herself. Kit swore just last week that she saw Dad do it. Maya was minutes away from reading out the truth.',
    },
    {
      title: 'After hours', reconstruction: 'photo',
      prompt: 'What did Kit leave out of her statement, and when did the camera record it?',
      solutions: [['print', 'jam']],
      hints: [
        'Read Kit’s last messages. Something in the lobby broke, but part of it kept working.',
        'Match a contact sheet to a repair email. Look for the same four digits on both.',
        'Pin “The last strip” in Photos and “Repair report · 4419” in Mail.',
      ],
      excerpts: { print: 'Lobby portrait booth • File 4419', jam: '2    9:05:14 PM\n3    9:05:18 PM' },
      reveal: 'Four flashes. Kit accounted for two. The booth puts her and Sam together at 9:05. In the last two pictures they’re kissing.',
    },
  ],
  suspects: ['sam', 'ruth', 'kit'],
  culprit: 'ruth',
  rebuttals: {
    sam: 'The booth ran seven minutes slow. Sam was downstairs at 9:12:14 and 9:12:18. He couldn’t climb three floors, push Maya and come back in four seconds. Somebody else took his pass.',
    kit: 'Seven minutes slow. Kit was still downstairs at 9:12:14 and 9:12:18. She handed in the pass because she collected the keys. She told the detective about two flashes because of what happened in the other two.',
  },
  solution: [
    'You send the files to the detective. Then you call your mother.',
    '“You took Sam’s pass. You went upstairs.” You hear her breathe. “Mom, what did you tell the police this morning?”',
    'There’s a little scrape at the other end. She’s taking her rings off, one at a time. She does it before she washes up.',
    '“I signed a statement saying Inez put the chain on. Tomorrow I’d go on television and give your father his name back. I thought, what could it cost a girl who’d been dead eighteen years?”',
    '“Then Maya showed me the copy Inez kept. She said she’d walk me into the station. Stand right beside me.” Mom starts to cry. “All I could think was, she gets to walk back out.”',
    '“Mom. I heard her ask you to stop.”',
    'For a while you hear only the rings. Then she says, “I had time to stop. I remember thinking, if I push her again she’ll go over. And I did it anyway.”',
    'She came downstairs, left the wet pass in Kit’s tray and pressed the red button under the lectern. Your voice bought her eighteen years. Maya’s bought her six minutes.',
  ],
  incoming: [
    'A call comes in on the kitchen counter. Daniel Vale. The father you asked to stop calling when you were thirteen.',
    'Behind the phone, on the cat food tin, a strip of masking tape in Maya’s handwriting. “If you want to talk to him, I’ll be right beside you. Promise.”',
  ],
  dilemma: 'You answer. Dad says, “Maya?” What do you say to him?',
  endings: [
    {
      choice: '“Hi, Dad. It’s Jules.”',
      title: 'The whole story',
      paragraphs: [
        'He says your name once. You tell him Maya died. He makes a sound like somebody dragging a table across an empty room.',
        'You stay. At three in the morning he asks if you still have the little bird. You find the tin in Maya’s cupboard. The chain fits on the very last link.',
        'In March, Kit reads Inez’s complaint outside the boarded-up Marlow. You’ve cut a little film for her to show on the brick wall. The first eleven seconds of the birthday tape belong to you and Dad. You start it on the twelfth.',
        'The picture jumps. A nine-year-old girl lunges for the camera. “My turn, my turn. Ask me something.”',
        'The whole street laughs at something your sister did when she was nine. You look over at Dad. He’s looking at you.',
      ],
    },
    {
      choice: '“Dad, it’s Jules. Do you want to hear what really happened?”',
      title: 'Leave it running',
      paragraphs: [
        '“Yes, sweetheart.” For eleven seconds your father listens to himself fasten a chain around the neck of a five-year-old. “I was beginning to think I’d made that day up,” he says.',
        'You tell him about Maya. You sit with him until the kettle at his end boils dry.',
        'At the hearing, you give the court the original tapes. When the news asks for a clip of you at five, you say no. Kit reads her sister’s words on the courthouse steps. The papers print Inez’s name in bigger type than your mother’s.',
        'Months later Dad brings a projector to your apartment. On the kitchen wall, Maya is nine years old and fighting to get into the shot. The camera tips. The picture goes black.',
        'You reach for the switch. Dad stops you. In the dark, the four of you are still laughing.',
      ],
    },
  ],
}

export { nightShift } from './nightShift'
