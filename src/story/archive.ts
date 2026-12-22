import type { Item } from '../model'
import { nightShiftItems } from './nightShift'
import { marlow } from './marlow'

// Entries are recovered in batches. Their original times stay intact on the spare phone.
export const archive: Item[] = [
  {
    id: 'mom', app: 'messages', title: 'Mom', from: 'ruth', time: '11:07 PM',
    lines: [
      { from: 'ruth', text: 'Green shirt is on the back of the door. I took the shine out of the collar with vinegar.', time: '3:11 PM' },
      { from: 'maya', text: 'thank you. sorry about last night' },
      { from: 'ruth', text: 'I went in and signed it this morning. The young officer was one of our Saturday boys.' },
      { from: 'ruth', text: 'I rang Harbor TV myself. Eight tomorrow morning, live. I’ll put it right.' },
      { from: 'maya', text: 'you’re really going to say dad was innocent? on live television?' },
      { from: 'ruth', text: 'In the chair they sat him in. I asked for that.' },
      { from: 'maya', text: 'i’ll read your bit at the start of the tribute tonight. send it over' },
      { from: 'ruth', text: 'Have you eaten?' },
      { from: 'maya', text: 'you know he’s calling tonight right' },
      { from: 'ruth', text: 'Have you eaten, Maya?' },
      { from: 'maya', text: 'yes' },
      { from: 'ruth', text: 'Good. I’ll see you there.' },
      { from: 'ruth', text: 'Jules? You told the officer you had the old phone. Can you see this?', time: '11:06 PM' },
      { from: 'ruth', text: 'Olive will scratch at the door. Let her in, sweetheart. She’ll sit with you.', time: '11:07 PM' },
    ],
  },
  {
    id: 'siblings', app: 'messages', title: 'Jules 🐦', from: 'jules', time: '9:20 PM',
    lines: [
      { from: 'maya', text: 'urgent', time: '4:19 PM' },
      { from: 'jules', text: 'oh god' },
      { from: 'maya', text: 'what does a projectionist get for their birthday' },
      { from: 'jules', text: 'can we please retire this' },
      { from: 'maya', text: 'reel old' },
      { from: 'jules', text: 'leave the key under the pot. i’ll go straight there after work' },
      { from: 'maya', text: 'old phone by her food. note on there for her drops. she will tell you i already fed her' },
      { from: 'maya', text: 'she is lying' },
      { from: 'jules', text: 'does the old one still ring when someone calls you?' },
      { from: 'maya', text: 'yeah. leave it on. i’m expecting a call for both of us later' },
      { from: 'jules', text: 'i’m sorry i can’t go in that building. i tried. got to the glass and saw the pictures from the fire', time: '5:28 PM' },
      { from: 'maya', text: 'i saw you. go put the soup on. i’ll come home to you' },
      { from: 'jules', text: 'i watched the end. did the whole town just hear your stupid little snort', time: '9:19 PM' },
      { from: 'jules', text: 'maya?', time: '9:20 PM' },
    ],
  },
  {
    id: 'kit', app: 'messages', title: 'Kit Reyes', from: 'kit', time: '8:54 PM',
    lines: [
      { from: 'kit', text: 'Eighteen years since my sister died in that fire. They still spelled Inez with an S on the wreath.', time: '6:32 PM' },
      { from: 'maya', text: 'i have a sharpie and a surprising amount of rage' },
      { from: 'kit', text: 'Did you get the photo I sent? Me and Pops at the bus stop. Zoom in on the bank clock.' },
      { from: 'maya', text: '8:20. kit you swore you saw dad at the exit. you weren’t even inside' },
      { from: 'kit', text: 'I was ten. After a while I could see him every time I closed my eyes.' },
      { from: 'maya', text: 'you signed that statement again last week. you have to tell them before i go on' },
      { from: 'kit', text: 'They asked me point blank. Could I still swear to it? And I sat there with my hand on a little Bible and said yes.' },
      { from: 'kit', text: 'What if they take the settlement back? That money bought my mother’s house.' },
      { from: 'maya', text: 'you’re my best friend. i’ll pull the photo. still want to read what she wrote?' },
      { from: 'kit', text: 'In front of your mother?' },
      { from: 'maya', text: 'yes' },
      { from: 'kit', text: 'Can you take me out of the whole thing? Even that bit of me on the bus.' },
      { from: 'kit', text: 'Leave the balcony door on the latch, will you? I could use five minutes with you without anybody listening.', time: '8:54 PM' },
    ],
  },
  {
    id: 'sam', app: 'messages', title: 'Sam Bell', from: 'sam', time: '8:47 PM',
    lines: [
      { from: 'sam', text: 'Want me to check your balcony door? It still sticks.', time: '5:41 PM' },
      { from: 'maya', text: 'it’s fine. i’ve developed one hell of a left shoulder' },
      { from: 'maya', text: 'harbor sent me the release. you sold them the memorial audio?' },
      { from: 'sam', text: 'I mixed it. Half that money was coming to you.' },
      { from: 'maya', text: 'you signed my name. you even put the little star on the y' },
      { from: 'sam', text: 'Six weeks behind on rent, May. I’ll send it back.' },
      { from: 'sam', text: 'Bank receipt • $4,800 returned to Harbor TV', time: '8:31 PM' },
      { from: 'maya', text: 'i’m still telling them who signed. i’m not losing the new job over this' },
      { from: 'sam', text: 'The station called the union. They pulled me off Monday’s job already.' },
      { from: 'maya', text: 'then tell them the truth. i’m taking the release out of the show. i can’t keep lying for you' },
      { from: 'sam', text: 'Can we take this upstairs before the lights? There’s something else I should’ve told you in August.' },
      { from: 'maya', text: 'after the show. i’m a little busy up here' },
      { from: 'sam', text: 'That photo of us kissing is still on the lobby wall. We split up in June. Can I take it down?', time: '8:47 PM' },
    ],
  },
  {
    id: 'ovation', app: 'feed', title: 'One last bow', from: 'The Marlow', time: '9:17 PM', image: 'house',
    body: 'Closing night • Live replay\n\n9:17:03   The screen goes white. The little square of light at the back stays on.\n\n9:17:05   A woman over the speakers. “All right, Kit.” A metallic clatter. Two high little mews. A snort. “Let’s see who stayed.”\n\n9:17:10   The house lights come up. Three hundred and eleven people rise. The empty seat in the second row disappears. Over the clapping, a man at the sound desk says, “Cut her off.”',
    lines: [
      { from: 'Danika Moss', text: 'Who else waved at Maya in that little square of light at the back?' },
      { from: 'Theo L.', text: 'I did. Then Kit ran up the aisle. Is that in the replay?' },
    ],
  },
  {
    id: 'tradition', app: 'feed', title: 'The last ticket', from: 'ruth', time: 'Fri, 5:00 PM', image: 'marquee',
    body: 'One final house, friends. Wear anything you like. If we ever turned you away for the price of a ticket, come and find me at the door tonight. I have a pocketful of change and a lot of time to make up for.\n\nFor Inez. As always.\nRuth',
    lines: [
      { from: 'Eve Cho', text: 'My boy got his first kiss in that awful little booth in the lobby.' },
      { from: 'Evan Cho', text: 'mom you can actually just keep some of this stuff inside your head' },
    ],
  },
  {
    id: 'take', app: 'audio', title: 'Kitchen floor, take 7', time: 'Thu, 10:06 PM',
    body: '00:00   Maya   “For the spare button. Sam, cut everything before the click.”\n\n00:04   [Click.]\n\n00:05   “All right, Kit.”\n\n00:06   [A spoon skitters across tile. A cat meows twice. Maya snorts.]\n\n00:08   “Let’s see who stayed.”\n\n00:10   [Click.]\n\n00:11   “Fine. You’re in the movie, you dreadful little animal.”',
  },
  {
    id: 'diet', app: 'notes', title: 'Olive • revised again', time: 'Fri, 2:23 PM',
    body: '1 drop each eye, morning and evening. Wrap her in the old towel. She’ll sound like the hinges on a submarine. Normal.\n\nWet food only. She hides the dry stuff in your shoes for later.\n\nJules, there’s soup for you behind the milk. Mom made the kind you can drink from a mug.',
  },
  {
    id: 'show', app: 'mail', title: 'Run of show • tonight', from: 'Sam Bell • Marlow Sound', time: 'Fri, 4:22 PM',
    body: '7:00   Doors\n7:45   Feature\n9:17   White leader. Ruth takes the stage. Maya calls lights from upstairs. Kit brings them up.\n9:19   Inez tribute, introduced by Maya\n9:25   Last dance\n\nBlack for the upstairs mic. Red for Maya’s backup if the line dies. Same two buttons on Kit’s light board, at my sound desk and under Ruth’s lectern. First press locks the other two out. Cut the spare as soon as you hear the clapping.\n\nPick up your pay envelopes from the office before you leave. Take the stapler too if you want it.',
  },
  {
    id: 'film', app: 'photos', title: 'Union rules', time: 'Fri, 6:48 PM', image: 'curtain',
    body: 'You have to be this distinguished to run a changeover.\n\nPhoto by Kit. She made me wash the film first.',
  },
  {
    id: 'room', app: 'photos', title: 'My office, for six more hours', time: 'Fri, 3:30 PM', image: 'booth',
    body: 'The little loading balcony is behind me. If you lean over the rail you can see three roofs, the ferry lights and a slice of the Atlantic. Dad used to call it our box at the opera.',
  },
  {
    id: 'cat', app: 'photos', title: 'She knows when', time: 'Thu, 11:26 PM', image: 'home',
    body: 'She gets right up under my ribs and purrs so hard I can feel it in my teeth.',
  },
  {
    id: 'party', app: 'photos', title: 'Twenty-seven', time: 'Aug 16', image: 'birthday',
    body: 'I asked for fewer candles this year. Sam cut my piece before anyone sang. The worst part of breaking up is how much they know about cake.',
  },

  // The order within a sync batch sets which notification surfaces first.
  {
    id: 'help', unlock: 1, app: 'messages', title: 'House lights', from: 'Denny • usher', time: '9:23 PM',
    lines: [
      { from: 'Denny • usher', text: 'you have a cake coming? guy in the lobby says he needs to see somebody about the awning', time: '9:21 PM' },
      { from: 'Denny • usher', text: 'i’ll go look' },
      { from: 'Denny • usher', text: 'all i can see is tarp. i’m gonna get under there and check', time: '9:22 PM' },
      { from: 'Denny • usher', text: 'Emergency SOS • Call placed from the Marlow, service alley', time: '9:23 PM' },
    ],
    body: 'Maya is listed as Denny’s emergency contact.',
  },
  {
    id: 'walk', app: 'notes', title: 'Things to record before we close', time: 'Thu, 12:31 PM',
    body: '• Popcorn going off like tiny knees\n• Seat B14 springing up on its own\n• Kit counting the till in Spanish when she gets tired\n• One full reel upstairs. Leave the phone on the desk near the balcony. Get the rain too if we’re lucky\n• 311 people going quiet at once',
  },
  {
    id: 'van', unlock: 1, app: 'mail', title: 'Who covers this?', from: 'Mick • Cake Run', time: 'Fri, 9:16 PM',
    body: 'One of the poles off your alley awning went straight through our van window. Canvas over the camera. My driver’s finishing a drop next door. I’m sending him round. Whose insurance do I call?\n\nMick\n\nDashcam • buffered clip\n[Rain. A tearing sound. Glass goes. Five notes of Happy Birthday. The van alarm starts the tune again.]\nTimecode locked • sync to read impact time',
  },
  {
    id: 'empty', unlock: 1, app: 'feed', title: 'A small correction', from: 'kit', time: 'Thu, 11:02 PM',
    body: 'The paper keeps calling Inez the girl in the red sweater. My sister was seventeen. She skipped a grade. She used to practice her signature on the steamed-up bathroom mirror. She could peel an apple in one piece. She was afraid of dogs, even the stupid little ones.\n\nShe wore the sweater twice.',
  },
  {
    id: 'rain', unlock: 1, app: 'audio', title: 'Room tone • booth', time: 'Fri, 9:04 PM',
    body: 'Maya   “For the sound archive. One whole reel of the old girl running.”\n\n[Projector chatter. Long stretch of film noise.]\n\n[A latch. Two people speaking under the projector. A door sticks, then gives way. Rain gets loud.]\n\nMaya, further off   “I took it out. I’ll tell them myself.”\n\n[Metal rattles.]\n\n“Get your hands off me. Stop pushing. Stop —”\n\n[A deep canvas rip. Shattering glass. In the alley, a horn plays the first five notes of Happy Birthday. Over and over.]',
  },
  {
    id: 'ledger', unlock: 2, app: 'mail', title: 'One last box of tapes', from: 'Nora • Tidewater Transfer', time: 'Thu, 2:48 PM',
    body: 'Maya,\n\nWe found a second recording under the end credits of that cartoon. Somebody taped over the start. I nearly stopped it when the tracking went. I’m glad I let it run.\n\nI went back through the station files. We kept a carbon of every job when we took over their tape room. I’ll send you the one you asked for separately.\n\nWatch it once before you show Jules. And maybe have somebody there when you do.\n\nNora',
  },
  {
    id: 'handover', unlock: 1, app: 'messages', title: 'Skeleton crew', from: 'Marlow staff', time: 'Fri, 7:03 PM',
    lines: [
      { from: 'sam', text: 'My blue booth pass is back on the nail in the cash office. Number 24. Someone find me a tiny gold watch for my retirement.', time: '6:58 PM' },
      { from: 'kit', text: 'You still have to run sound from the lobby for another two hours.' },
      { from: 'sam', text: 'Then I can wait two hours for my watch.' },
      { from: 'maya', text: 'lock up after you. that’s our only spare' },
      { from: 'maya', text: 'denny left the moon at sound. the float’s behind the amp, go easy on your back' },
      { from: 'maya', text: 'i hung the sun on the hook in the house manager’s office. mine till the seven o’clock handover, yours till close' },
      { from: 'kit', text: 'Got it. Everybody put your keys in the tray under my light board before you leave. I have to sign for the lot.' },
      { from: 'maya', text: 'if you go up bring the blue pass back down. both ways need a tap' },
      { from: 'sam', text: 'Office locked. I’ll take the returns for you, Kit.', time: '7:03 PM' },
      { from: 'kit', text: 'No. My name’s on the sheet this time.' },
    ],
  },
  {
    id: 'plan', unlock: 1, app: 'notes', title: 'The keys we owe them', time: 'Wed, 9:00 AM',
    body: 'For the new owners\n\nCash office. Three brass keys.\nProjection. Two cards. One staircase from the lobby, a minute each way if you take the steps two at a time.\nBalcony. Dead end three floors up. The hoist went in 1982. Please leave the little chalk marks on the jamb. That’s how tall we were.',
  },
  {
    id: 'door', unlock: 2, app: 'mail', title: 'Booth • final access report', from: 'Marlow Facilities', time: 'Fri, 10:00 PM',
    body: 'Projection suite • stairwell lobby door\nAll movements, 6:30 PM to close\n\n6:37:16   IN   08   Vale, Maya\n6:40:09   OUT   08   Vale, Maya\n6:42:17   IN   24   Bell, Samuel\n6:57:35   OUT   24   Bell, Samuel\n7:00:00   Suite cleared. Occupancy 0.\n7:16:52   IN   08   Vale, Maya\n9:09:41   IN   24   Bell, Samuel\n9:14:02   OUT   24   Bell, Samuel\n9:26:33   Fire service override\n\nDesk receipt\n9:16:03   Pass 24 returned by Kit Reyes\n\nCash keys · 6 PM issue\nStar   Ruth Vale\nMoon   Denny\nSun   Maya Vale\n\nTraffic sensor agrees with pass count. No forced openings. No lift. Allow one minute each way on the stairs.\n\nOne unmatched arrival. Report forwarded to duty manager.',
  },
  {
    id: 'dad', unlock: 3, app: 'messages', title: 'Daniel Vale', from: 'dan', time: 'Fri, 8:36 PM',
    lines: [
      { from: 'dan', text: 'How long have you known where I live?', time: 'Thu, 7:11 PM' },
      { from: 'maya', text: 'since yesterday. you put a picture of your tomatoes in the county paper' },
      { from: 'dan', text: 'You found me through the tomatoes?' },
      { from: 'maya', text: 'you used to wrap them in my socks when it froze' },
      { from: 'dan', text: 'I still do. I buy the socks now.' },
      { from: 'maya', text: 'i found the tape. i wish i’d listened to you' },
      { from: 'dan', text: 'I wish I’d stayed.' },
      { from: 'maya', text: 'they put bricks through our windows' },
      { from: 'dan', text: 'I remember. I should’ve been there the morning you had to shake the glass out of your school shoes.' },
      { from: 'dan', text: 'Can I call tomorrow after the show? Are you going to tell Jules?', time: 'Thu, 7:28 PM' },
      { from: 'maya', text: 'yes. call this number around 11. i’ll be home with them. me first. then i’ll pass the phone over if they want' },
      { from: 'dan', text: 'The last thing they ever said to me was please stop calling.', time: 'Fri, 8:32 PM' },
      { from: 'maya', text: 'they were thirteen, dad' },
      { from: 'dan', text: 'I know. I’m just letting you know why I did.', time: 'Fri, 8:36 PM' },
    ],
  },
  {
    id: 'bird', unlock: 3, app: 'photos', title: 'Lost property • B14', time: 'Thu, 4:36 PM', image: 'locket',
    body: 'Found it under the seat right where Jules threw it on their thirteenth birthday. Ten years in the dark, then I go to oil the hinge and this drops into my palm.\n\nUpdate. Clasp fixed. Home in the blue tin above the stove.',
  },
  {
    id: 'five', unlock: 3, app: 'audio', title: 'Five candles', time: 'Sep 28, 2008',
    body: 'Home video • recovered sound\n\nMAYA, 9   “Turn round. You’re sitting on the bow.”\n\nDAD   “See my hands in the mirror? You squeeze this little bit here. Hold still, Jules.”\n\n[A clasp snaps. A child laughs.]\n\nMAYA   “Mom! Look at the bird Dad got Jules!”\n\nRUTH   “Oh, look at you. Who put that pretty chain on you?”\n\nJULES, 5   “Daddy did. [Hiccup.] I watched him in the little mirror.”\n\nRUTH   “There’s my brave bird.”\n\n[Someone starts singing off key. The camera knocks against the table.]',
  },
  {
    id: 'broadcast', unlock: 2, app: 'feed', title: 'The empty seat', from: 'Harbor Television', time: 'Fri, 6:00 PM', image: 'marquee',
    body: 'Eighteen years ago tonight a fire tore through the Marlow concession stand. Usher Inez Reyes died at a chained side exit, just out of sight of the box office except for a little convex mirror.\n\nNo charges were filed. Projectionist Daniel Vale left town after this family recording aired. Today his wife Ruth still leaves seat B14 empty on opening nights.\n\nFrom our 2008 tribute  •  Courtesy of Ruth Vale\n\nRUTH   “Jules, tell me again. Who put the chain on the exit?”\n\nCHILD   “Daddy did. [Hiccup.] I watched him in the little mirror.”\n\nRUTH   “There’s my brave bird.”',
    lines: [
      { from: 'kit', text: 'Take this down. I was ten when you played that on my front step to see if I’d cry.' },
    ],
  },
  {
    id: 'private', unlock: 4, app: 'audio', title: 'Practice • do it without crying', time: 'Fri, 5:51 PM',
    body: '“My mother once bought every ticket in the front row so I could do a dance recital just for her.”\n\n[Breath.]\n\n“Sorry. Again.”\n\n“My mother is going to come up here in a minute and tell you this building was her third child.”\n\n[Long pause.]\n\n“I think it was her first.”',
  },
  {
    id: 'incident', unlock: 4, app: 'messages', title: 'Inez’s locker', from: 'kit', time: 'Wed, 11:41 PM',
    lines: [
      { from: 'kit', text: 'Mom finally let me open the box of stuff from her locker. Her cardigan still has our bus fare in it.', time: 'Wed, 11:28 PM' },
      { from: 'maya', text: 'i’ll come get you' },
      { from: 'kit', text: 'Wait. There’s a pink slip down inside the lining. Carbon. She actually reported it.' },
      { from: 'kit', text: '“2 Oct 08, 8:20 pm. The evening door lead told me to put the chain through the side exit handles so the boys can’t sneak in. I said that’s where we’re meant to go in a fire. The lead took it off me and did it anyway. Can you come unlock it please. Inez Reyes, trainee.”' },
      { from: 'maya', text: 'did she write a name' },
      { from: 'kit', text: 'No. First shift. It’s addressed to the projectionist. She never got it upstairs. The white copy’s still stuck to the pink one.' },
      { from: 'kit', text: 'I signed my statement again last week. I swore I saw your dad put the chain on. They’ll open the whole settlement back up.' },
      { from: 'kit', text: 'How long was there between 8:20 and the fire?' },
      { from: 'maya', text: 'six minutes' },
      { from: 'kit', text: 'I’ve been sitting here for longer than that trying to get one of her quarters out of the lining.', time: 'Wed, 11:41 PM' },
    ],
  },
  {
    id: 'wrong', unlock: 4, app: 'messages', title: 'Family • muted', from: 'ruth', time: 'Thu, 9:14 PM',
    lines: [
      { from: 'maya', text: 'i found your order at the tv station. please tell me you didn’t do this to us' },
      { from: 'ruth', text: 'Maya delete this. Jules is in this group.' },
      { from: 'maya', text: 'jules left this chat in april. answer me' },
      { from: 'ruth', text: 'You were both so little. I couldn’t lose the place. Who was going to look after you?' },
      { from: 'maya', text: 'dad' },
      { from: 'ruth', text: 'I’ll go to the police in the morning. They’re still in the old courthouse, aren’t they?', time: 'Thu, 9:14 PM' },
    ],
  },
  {
    id: 'rota', unlock: 3, app: 'notes', title: 'Oct 2, 2008 • duty sheet', time: 'Thu, 11:33 AM',
    body: 'Scan • Marlow payroll book • p. 92\n\nDOOR LEAD\nMatinee   Daniel Vale\nEvening   Daniel Vale  [crossed out]\nCorrection   Ruth Vale, 7 to close\n\nPROJECTION\nEvening   Daniel Vale, covering for Len\n\nTRAINEE\nEvening   I. Reyes • shadow door lead\n\nChange signed by R. Vale and D. Vale at 6:50. No overtime.',
  },
  {
    id: 'edit', unlock: 4, app: 'mail', title: 'Archive copy • order 88', from: 'Nora • Tidewater Transfer', time: 'Thu, 5:49 PM',
    body: 'Harbor TV  •  Oct 11, 2008\nClient   Ruth Vale\nService   Audio dub, rush\n\nClient brought a birthday cassette and a separate recording of her question. Keep the child’s answer through “brave bird.” Deliver one continuous track. Client will take the master to News herself.\n\nSigned out by Ruth Vale, 4:10 PM.\n\nMaya, my initials are at the bottom of that page. I was nineteen. It didn’t occur to me to ask what it was for. I’m sorry.',
  },
  {
    id: 'speech', unlock: 4, app: 'notes', title: 'If I lose my nerve', time: 'Fri, 8:58 PM',
    body: 'Leave the screen blank. Let them hear Inez without us telling them what she looked like.\n\nCut Mom’s paragraph. Show her the slip first. Kit has the original. Speak outside where she won’t have to shout.\n\nI can still tell them about Dad. No bus stop. No names on the release. If Kit can’t read her sister’s words I’ll read them for her.\n\nDO NOT play Jules’s voice in this room. They’ve heard it enough. Save the film for home.\n\nBefore bed, tell Jules what Dad said. Sit beside them when he calls. Get the bird down from the cupboard.',
  },
  {
    id: 'strip', unlock: 5, app: 'messages', title: 'Kit • after the show', from: 'kit', time: 'Fri, 10:54 PM',
    lines: [
      { from: 'kit', text: 'Jules? They said you had the old phone. I need to change what I told them.', time: '10:51 PM' },
      { from: 'kit', text: 'They kept asking why the blue pass was wet when I handed it in. It was sitting right on top of the keys. I had to dry my hand on my skirt.' },
      { from: 'kit', text: 'The lady from the lobby machine said it saved the pictures even when the paper stuck.' },
      { from: 'kit', text: 'I told the detective there were two flashes. They’ll be on the contact sheet. I need to know if she can see the rest.' },
      { from: 'kit', text: 'I don’t think Maya ever knew. I should have told her myself.', time: '10:54 PM' },
    ],
  },
  {
    id: 'print', unlock: 5, app: 'photos', title: 'The last strip', time: 'Fri, 10:46 PM', image: 'strip',
    body: 'Marlow Cinema • Recovered contact sheet\nLobby portrait booth • File 4419\nFour exposures in camera order. Original print held for collection.',
  },
  {
    id: 'spare', unlock: 5, app: 'notes', title: 'The seating plan', time: 'Sep 14',
    body: 'Put Sam next to Kit at supper. Stop pretending you haven’t seen the way he picks the fennel out of her salad. Nobody does that for a friend.\n\nBuy a bottle for them when they finally tell you.\n\nMaybe get yourself one too.',
  },
  {
    id: 'jam', unlock: 4, app: 'mail', title: 'Repair report · 4419', from: 'Four for a Dollar', time: 'Fri, 9:48 PM',
    body: 'Four for a Dollar • Booth 03 / session 62\nMarlow Cinema • Lobby portrait booth\nPaper feed blocked. File 4419 recovered.\nExposure times • camera clock\n\n1    9:05:10 PM\n2    9:05:14 PM\n3    9:05:18 PM\n4    9:05:22 PM',
  },
  ...nightShiftItems,
  ...marlow,
]
