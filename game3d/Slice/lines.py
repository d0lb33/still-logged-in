"""Every spoken line of the first fifteen minutes, as it is performed: whole runs, cut into the game's lines afterwards.   tools/audio/voices.py records and cuts them.
RUNS: name, whose voice, where it is heard, then one line each:
  id | [what the actor means] The words.        a line of the game (id@place when it is heard somewhere else than the rest of the run)
  = | ...                                       said by the same voice to lead in, not kept: that line comes from another run
  > | ...                                       somebody made up answers, so that there is someone to react to; never kept
[square brackets] direct the actor and are never shown. L, made from it below, is what the subtitles and the faces read."""
import re
RUNS = {}
def run(name, who, where, text): RUNS[name] = (who, where, [tuple(p.strip() for p in l.split("|", 1)) for l in text.strip().splitlines() if l.strip()])

# ---- Maya
run("vm", "Maya", "phone", """
vm | [relaxed, distracted, smiling, recording her voicemail greeting] It's Maya. [offhand] I'm probably recording something, so... [playful, close to the phone] shh.""")
run("reel", "Maya", "tape", """
m.archive | [quietly pleased, to the microphone, a little ceremony] For the sound archive. [fond] One whole reel of the old girl running.""")
run("out", "Maya", "tape_far", """
m.pages | [tense, keeping her voice down] I took it out. [firm, shaking] I'll tell them myself.""")
run("push", "Maya", "tape_far", """
m.push | [frightened, struggling] Get your hands off me. [shouting, out of breath] Stop pushing. Stop!""")
run("kitchen", "Maya", "kitchen", """
m.spare | [brisk, amused] For the spare button. [quick, dry] Sam, cut everything before the click.
m.kit@dry | [quick, warm, to a full house] All right, Kit.""")
run("kitchen cat", "Maya", "kitchen", """
m.stayed@dry | [quick, delighted] Let's see who stayed.
m.animal | [laughing] <fast>Fine. You're in the movie, you awful little animal.""")
# ---- Jules, alone
run("outside", "Jules", "close", """
j.inside | [whispering, listening] That's inside. [it sinks in] That's her phone.
j.who | [puzzled, looking at the phone] Somebody hung up on me. [uneasy] Who is that?""")
run("key", "Jules", "close", """
j.key | [thinking about her] She gave me a key in the spring. [ashamed, trailing off] I said I'd come by.
j.lift | [trying to remember how it went] Lift and push. She said lift and push.""")
run("dark", "Jules", "room", """
> | [worried, calling from far away] Jules? The lights just went. You okay?
j.hello | [unsure, into a dark room] Hello?
> | [calling, not hearing them] Jules? Say something!
j.where | [scared, asking nobody] Where are you?
> | [urgent] Stay there. Keep your phone on!
j.battery@close | [under the breath, worried] No, no, no. [begging the phone] Come on.""")
run("fire", "Jules", "close", """
j.fire | [tired of telling this] I was five. People still ask me if I remember it. [short, done with it] I say no.
j.seats | [shaking their head] I can't go in there. [tired] Not tonight.""")
run("passcode", "Jules", "close", """
j.name | [surprised, reading it] That's me. [softly, hardly believing it] That's my name.
j.pass | [tired, a small smile about her] She was terrible at these.
j.hers | [thinking aloud] Not hers. She'd forget her own.
j.mine | [it hits them, sad] Oh, Maya. [hardly any voice] It's mine.""")
run("marks", "Jules", "close", """
j.marks | [remembering, a small smile] She measured me here every year. On my birthday. I stopped growing at sixteen. [sad] She didn't stop.
j.left | [noticing, thinking aloud] She left it running.
j.right | [touched, a little embarrassed] Of course it is. It's me.""")
run("slip", "Jules", "close", """
j.slip | [shaken, sure of it] She didn't slip.
j.stood | [can't believe it] They just stood there.
j.notnow | [tired, holding back tears] Not now. Not here.""")
run("rain", "Jules", "close", """
j.rain | [listening, thinking aloud] That's the same rain. [it clicks] He's outside.
j.alone | [breathing out, making up their mind] All right. The rest of it.""")
run("find", "Jules", "close", """
j.find7 | [slowly, working it out] Thursday. She made it on Thursday.
j.three | [thinking aloud] The spare button. There's three of them, downstairs. [it sinks in] So somebody pressed one.""")
# ---- Jules, when something in the Marlow is touched. x.thing the first time, x.thing2 the second, x.thing3 once they have heard the balcony.
run("lobby 1", "Jules", "lobby", """
> | [curious, kind] So you two grew up in here? What did you get out of it?
x.counter2 | [tired, a small smile, talking to themself] Free popcorn for life. That was the whole family fortune.
> | [gently] And that old mirror?
x.mirror2 | [remembering, a small smile] She waved at that every time she went past. [softer, missing her] Every single time.
> | [smiling, wanting more] And at closing time?
x.bell2 | [remembering, a small smile] She'd shout down the stairs. [calling out the way her sister did, not very loud] We're closed, go home!""")
run("lobby 2", "Jules", "lobby", """
x.counter | [breathing in, a small smile] Still smells like butter.
x.tv | [relieved] Dead. Good. I know what's on.
x.tv2 | [a little amused, explaining] Kit keeps the remote in the popcorn scoop.
x.chute | [tired, used to it] It always jams.
x.chute2 | [amused, talking to themself] There's a place you kick it. Kit knows the place.""")
run("lobby 3", "Jules", "lobby", """
x.sbuttons | [amused, talking to a friend] Sam puts labels on things for people he doesn't trust. [small shrug] So, everybody.
x.sbuttons2 | [still a little amused by it] He labeled my coat once.
x.desk | [saying it the way everybody here says it] Nobody touches Sam's desk.
x.desk2 | [a little guilty, whispering] I touched Sam's desk.""")
run("lobby 4", "Jules", "lobby", """
x.bbutton | [startled] Okay. [relieved, a small laugh] It's alive.
x.bbutton2 | [looking at old pictures, fond of her] Four pictures. She'd ruin the last one on purpose.
x.booth | [looking in, missing it] We used to both fit in there.
x.booth2 | [amused] One of us is blinking in every picture. [admitting it] It's me.""")
run("lobby 5", "Jules", "lobby", """
x.reader | [surprised] It's green. [relieved] I'll take it.
x.reader2 | [matter of fact] I never had a card. [it gets to them] I had her.
x.manager | [trying the door] Mom's office. Locked.
x.manager2 | [remembering, a small smile] I did all my homework under that desk.
x.cash | [trying another door, tired joke] The cash office. Locked, on principle.""")
run("lobby 6", "Jules", "lobby", """
x.front | [noticing, a little touched] Somebody dusts this.
x.paper | [reading, half aloud] An usher. Seventeen. [sorry for her] It was her first night.
x.paper2 | [not wanting to read on] I know how it ends.
x.patch | [puzzled] There was a picture here.
x.patch2 | [looking closer] The nail's still in.""")
run("lobby 7", "Jules", "lobby", """
x.bell | [embarrassed by the noise] Sorry.
x.mirror | [small smile, talking to a tiny reflection] Hello, tiny.
x.bolted | [trying the door] Bolted. [remembering] It's only ever the middle pair.""")
run("lobby 8", "Jules", "lobby", """
x.seats2 | [turning away] No.
x.seats3 | [hurt, thinking about it] They were all in there. Clapping.
x.tv3 | [tired and hurt] They'll be saying she fell.
x.bell3 | [tired, giving up] Nobody's coming.""")
run("stairs 1", "Jules", "stairs", """
x.latch | [noticing, thinking aloud] They've taped it, so it can't lock.
x.latch2 | [shaking their head at her, a small smile] All those years she locked herself out. Tape.
x.hoist | [reading, amused] There hasn't been a hoist since nineteen eighty-two. [small smile] The sign's doing well.
x.hoist2 | [remembering her, a small smile] She wouldn't let them take it down. She said it was optimistic.""")
run("stairs 2", "Jules", "stairs", """
x.well | [telling themself] Do not look down. [annoyed at themself] I looked down.
x.well2 | [amused, remembering] She dropped an egg down there once. [a small smile] For science.
x.sink | [tired, used to it] It's dripped my whole life.
x.sink2 | [amused, remembering her] She recorded it once. She said it was in B flat.""")
run("stairs 3", "Jules", "stairs", """
x.posters | [looking around, impressed] Forty years of posters.
x.posters2 | [sad, just saying it] She was saving me the one with the shark.
x.well3 | [looking away] No.""")
run("booth 1", "Jules", "booth", """
x.projector | [surprised, quietly] It's still warm.
x.projector2 | [small smile] She called it the old girl. [pulling the hand back] It bites.
x.gate | [the way she always said it] Fingers out of the gate. [missing her] First thing she ever taught me.
x.gate2 | [looking in] Nothing in it. [sad] That was the last one.""")
run("booth 2", "Jules", "booth", """
x.window2 | [looking down, thinking of her] She used to watch the audience from here. [small smile] She said they were the better movie.
x.splicer | [proud of her] She could do this in the dark.
x.splicer2 | [remembering] It got my sleeve once. [amused] She said I'd been edited.
x.trims | [going through them, touched] Every bit she ever cut out. She kept it.
x.trims2 | [remembering how she said it] You never know, she said. [tired, sad] You do, mostly.""")
run("booth 3", "Jules", "booth", """
x.loupe | [looking closely] There's a thumbprint on it. [softly] Hers.
x.loupe2 | [remembering, a small smile] She'd hold it up to my face. Nope. [the way she said it] Still Jules.
x.radio | [listening] Halfway between two stations. [small smile] She liked it there.
x.radio2 | [amused, thinking of her] She said it was the only honest channel.""")
run("booth 4", "Jules", "booth", """
x.mug | [looking in] Half full. [a small laugh, missing her] She never finished one in her life.
x.mug2 | [grossed out, amused] That's not a drink. That's an experiment.
x.cork | [reading a note] No soup near the gate. [admitting it] That was me.
x.cork2 | [reading a note, half aloud] Pier. Seven A M. Socks. [it hits them] That's Monday.""")
run("booth 5", "Jules", "booth", """
x.buttons | [thinking of her, a small smile] She said goodnight to them from here. Every show.
x.buttons2 | [softly, to an empty room] Goodnight.
x.phone | [hopeful, into a telephone] Hello? [of course] Dead.
x.phone2 | [remembering, amused] She used to call down and ask for room service. I was nine. [softly] I'd bring it.""")
run("booth 6", "Jules", "booth", """
x.shirt | [breathing in, close to tears] It still smells like her.
x.shirt2 | [half laughing, close to tears] It's my shirt. She stole it in March.
x.cans | [reading a label] Snow, forty seconds. [reading her note, touched] Nobody ever asks.
x.cans2 | [reading, amused] Bad splices. [touched] She's written sorry on it.""")
run("booth 7", "Jules", "booth", """
x.board | [startled] Okay. Okay. [relieved] Not that one.
x.board2 | [amused at themself] I was never allowed near this. I'm starting to see why.
x.cam | [looking into it, unsure] Is this on?
x.cam2 | [explaining, tired] Sam put it up, so people could watch from home.""")
run("booth 8", "Jules", "booth", """
x.row | [recognizing it] Row M. [a small smile] We stole these.
x.row2 | [a little jealous, still] She always got the one that doesn't squeak.
x.sash | [looking out, tired] It's not letting up.
x.sash2 | [thinking of her] She'd have this open. For the sound.
x.jamb2 | [reading it off the wood] Nine, twenty-eight. Nine, twenty-eight. [a small smile, touched] In case I forgot.""")
run("booth 9", "Jules", "booth", """
x.sheet | [careful, thinking about him] That was Dad's. Nobody's had the sheet off since.
x.sheet2 | [deciding, gently] Leave it.
x.recorder | [reading a label] Home. Two thousand and eight. [putting it back] No.
x.recorder2 | [uneasy, a tired joke] Somebody should tape over that.""")
run("booth 10", "Jules", "booth", """
x.lamp | [trying a switch] Nothing.
x.lamp2 | [tired] I keep thinking one of them's going to work.
x.window | [uneasy, looking the other way] I'm not looking at the seats.
x.window3 | [hurt, thinking about it] They were all looking the other way.""")
run("booth 11", "Jules", "booth", """
x.bag | [reading] Balcony rail. [hurt] That's all they wrote.
x.bag3 | [sure of it, upset] They got it wrong.
x.ribbon | [can't believe it] They put a ribbon on it.
x.ribbon3 | [sad, looking at it] That's where she was standing.""")
run("booth 12", "Jules", "booth", """
x.balcony | [stopping] No. [uneasy] Not that door.
x.balcony2 | [listening, uneasy] I can hear the street from here.
x.balcony3 | [scared, shaking their head] I'm not going out there.
x.horn@close | [embarrassed, whispering] Sorry. Sorry.""")
# ---- The street. Each of them says their side to somebody who answers.
run("call", "Jules", "line_near", """
j.sam | [answering the phone, unsure] Sam? Sam, it's me. [softly, to a friend in tears] It's Jules.""")
run("breath", "Sam", "line", """
s.breath | [shaky breath]""")
run("street", "Sam", "street", """
s.maya | [stunned, hope and horror together] Maya?
> | [quiet] No. It's me.
s.jules | [crushed, breathing out] Jules. [ashamed] God. Sorry.
s.rang | [dazed, trying to explain] I saw it light up. [voice cracking] I thought...
> | [quiet] It was upstairs. On the desk.
s.message | [embarrassed] I just wanted to hear the message.
> | [gentle] You're soaked.
s.walked | [vague, shivering] I walked. I don't know how long.""")
run("street jules", "Jules", "street_near", """
> | [dazed] I saw it light up. I thought...
j.upstairs | [gently telling him] It was upstairs. On the desk.
> | [embarrassed] I just wanted to hear the message.
j.soaked | [noticing, worried about him] You're soaked.
> | [shivering] I walked. I don't know how long.
j.getin | [tired, kind, making up their mind] Get in.""")
# ---- The drive
run("lookout", "Sam", "car", """
s.lookout | [careful, looking out of the window] Can we go up by the lookout? [soft] She used to record there.
> | [quiet] Okay.
s.anyway | [quiet, tired] Whatever way you want. I'm in no hurry.""")
run("message go", "Sam", "car", """
s.a | [caught out, trying to make it sound small] I just wanted to hear the message... [breath, weak laugh] That's all it was.
> | [quiet, kind] Me too.
s.a.go1 | [surprised into remembering, tender and funny, forgetting for a moment that she is gone] She was <emphasis>horrible</emphasis> in the mornings. [chuckles] She'd stand there, with her headphones on, recording the <emphasis>kettle</emphasis>. You'd say good morning, and she'd hold up one finger.
> | [amused] And you'd wait?
s.a.go2 | [it catches up with him] Every day. [pause] [voice breaking, almost to himself] I'd have waited all day.""")
run("message go jules", "Jules", "car_near", """
> | [a little defensive, a tired man] I just wanted to hear the message. [weak laugh] That's all it was.
j.a.go | [tired, talking to a friend in a parked car at night, just agreeing] Me too.
> | [warm, amused, remembering] She was horrible in the mornings. She'd stand there with her headphones on, recording the kettle. You'd say good morning, and she'd hold up one finger.
j.a.wait | [tired, a small smile, talking softly like him] And you'd wait?
> | [tender] Every day. I'd have waited all day.
= | [the grin goes, swallowing it] Yeah.""")
run("message press", "Sam", "car", """
= | [caught out, trying to make it sound small] I just wanted to hear the message. That's all it was.
> | [quiet] How many times?
s.a.press | [counting, embarrassed] Four. Five. [raw, it comes out by itself] I kept hanging up before the beep. [helpless] What would I say?""")
run("message press jules", "Jules", "car_near", """
> | [a little defensive] I just wanted to hear the message. That's all it was.
j.a.press | [asking carefully] How many times?
> | [embarrassed] Four. Five.""")
run("message play", "Sam", "car", """
= | [caught out] I just wanted to hear the message.
> | [quiet] Listen.
s.a.play | [flinching] Don't. [pleading] Not out loud.""")
run("right go", "Sam", "car", """
s.b | [too casual, wanting it to be true] We were okay, me and her.
> | [letting it pass] Okay.
s.b.go | [hesitant, less sure each word] We were. [trailing off] Mostly.""")
run("right jules", "Jules", "car_near", """
> | [too casual] We were okay, me and her.
j.b.go | [tired, leaving it there] Okay.
> | [hesitant] We were. Mostly.
j.b.press | [not wanting to say it, saying it anyway] You split up in June, Sam.
> | [stung] That's not the same as not okay.""")
run("right press", "Sam", "car", """
= | [too casual] We were okay, me and her.
> | [plain] You split up in June, Sam.
s.b.press | [stung] That's not the same as not okay.""")
run("right play", "Sam", "car", """
= | [too casual] We were okay, me and her.
> | [reading, level] You signed my name. You even put the little star on the y.
s.b.play1 | [long exhale, caught] It was a release. [ashamed, hurrying through it] Harbor wanted the memorial audio, and I was six weeks behind. She was at work, so I signed it.
s.b.play2 | [low, setting it down] I sent it back. All of it, tonight. [bitter] She was going to tell them anyway.
> | [not unkind] Was she wrong?
s.b.play3 | [thinking, then honest] No.""")
run("right play jules", "Jules", "car_near", """
j.b.play | [reading a message on a phone] You signed my name. [hurt, a little amazed] You even put the little star on the y.
> | [ashamed] I was six weeks behind. She was at work, so I signed it. She was going to tell them anyway.
j.b.fair | [really asking] Was she wrong?
> | [honest] No.""")
run("happy go", "Sam", "car", """
s.c | [careful, not looking] She sounded happy. [quieter] At the end.
> | [small] Yeah.
s.c.go | [clinging to it, moved] The whole place stood up. For her.""")
run("happy press", "Sam", "car", """
= | [careful] She sounded happy. At the end.
> | [watching him] When?
s.c.press | [thrown] Over the speakers. [quick, almost pleading] Everybody heard it, Jules.""")
run("happy jules", "Jules", "car_near", """
> | [careful] She sounded happy. At the end.
j.c.go | [wanting it to be true] Yeah.
> | [moved] The whole place stood up. For her.
j.c.press | [noticing something, asking] When?
> | [thrown] Over the speakers.""")
run("seven", "Sam", "car", """
s.c.seven | [hollow, barely voiced] That's take seven.
s.c.spoon | [hollow] Thursday. In her kitchen. [fond, breaking] There's a spoon in it. I told her to do it again and she wouldn't.
> | [very quiet] You knew.
s.c.mic | [slow, explaining it to himself] I thought the mic had died. That's what the spare is for. [small, awful laugh] I thought, she'll hate that. She'll laugh.
s.c.time | [plain, the laugh gone] Then they told us what time they found her.
> | [level] And you told the police.
s.c.no | [small] No. [breath] [ashamed] I cut it, Jules. It's my edit.
> | [focused] Who can play it?
s.c.three | [thinking, steadier] There's three buttons. Kit's light board. My desk. [reluctant] And one under the lectern.
> | [realising] Mom's lectern.
s.c.first | [technical, holding on to the facts] First press locks out the other two.""")
run("seven jules", "Jules", "car_near", """
> | [hollow] That's take seven. Thursday. In her kitchen.
j.c.knew | [hurt, it sinks in] You knew.
> | [slow] I thought the mic had died. Then they told us what time they found her.
j.c.police | [hoping he did] And you told the police.
> | [ashamed] No. It's my edit.
j.c.who | [thinking, asking] Who can play it?
> | [thinking] There's three buttons. Kit's light board. My desk. And one under the lectern.
j.c.mom | [it sinks in, thinking aloud] Mom's lectern.""")
run("fall", "Sam", "car", """
s.p912 | [horrified, sharp] Turn it off. [begging] Turn it off, please.
s.p912b | [breathing hard] What time is that?
> | [plain] Nine twelve.
s.p912c | [confused, resisting] No. She was on the speakers after that. [trailing off, realising what he said] She was...""")
run("time jules", "Jules", "car_near", """
> | [breathing hard] What time is that?
j.p912 | [reading it off the phone] Nine twelve.
> | [confused] No. She was on the speakers after that.
j.d | [careful, just asking] Where were you? At nine twelve.
> | [quick] At my desk.
j.d.press | [wanting to believe him] The whole time?
> | [closing up] I just said.""")
run("back", "Sam", "car", """
s.p913 | [listening hard, puzzled] Who is that? [uneasy] Play it again.
> | [quiet] Do you know?
s.p913b | [still listening] I can't tell. [bleak] That's just somebody in wet shoes.""")
run("desk go", "Sam", "car", """
> | [careful] Where were you? At nine twelve.
s.d | [too quick] At nine twelve? At my desk.
> | [quiet] Okay.
s.d.go | [to the window] It's really coming down.""")
run("desk press", "Sam", "car", """
> | [careful] Where were you? At nine twelve.
= | [too quick] At nine twelve? At my desk.
> | [steady] The whole time?
s.d.press | [closing up] I just said.
> | [quiet] It's all on here.
s.d.play | [tired, firm] I'm not on there, Jules. [softer] You can play it all night.
s.wrong | [gently puzzled] What am I listening for?""")
run("road 1", "Sam", "car", """
s.clock | [relaxed, looking out of the car window, fond] That clock's four minutes slow. [soft laugh] She liked that. She said somebody should be.
> | [quiet] Yeah, she did.
s.garden | [wry, warm, enjoying the story] I held an umbrella over a microphone there. Two hours. [amused] For one blackbird.
> | [laughs softly] One?
s.quiet | [kind, quiet] You don't have to talk.""")
run("road 2", "Sam", "car", """
s.gentle | [relaxing, dry] You drive better than she did. [small laugh] Everybody does.
> | [amused] Thanks.
s.fair | [fond, amused] She got sick on that wheel. She recorded it.
> | [laughs softly] Of course she did.
s.quay | [tender, then it hurts] She was starting on the boats. Monday.""")
run("road 3", "Sam", "car", """
s.tv | [bitter] They've been running it since ten. [hollow] They spelled her name wrong.
> | [quiet] I saw.
s.market | [tired] That diner's still open. [low, lost] How is anything still open?
> | [quiet] I don't know.
s.hospital | [tight] Not past the hospital. [quieter] If you can.""")
run("road 4", "Sam", "car", """
s.hard1 | [tense] Slow down.
> | [tight] I'm fine.
s.hard2 | [frightened] Jules. Please.
> | [tight] I said I'm fine.
s.hard3 | [cold, hurt] I'm not talking to you like this.""")
run("road 5", "Sam", "car", """
s.hit | [startled gasp] Jesus.
> | [shaken] Sorry.
s.horn | [startled, then dry] Who was that for?
> | [embarrassed] Nobody.
s.stop | [wary] Why are we stopping?
> | [quiet] I need a minute.
s.light | [exposed, quiet] Can you turn that light off?""")
run("road 6", "Sam", "car", """
s.away | [lost, not minding] I think it's the other way. It's okay.
> | [quiet] Sorry.
s.parked | [quiet, looking at the city] Leave it running a minute. It's warm.""")
run("early", "Sam", "car", """
s.early | [closing up, polite] Right here's fine.
> | [surprised] Sam, it's pouring.
s.early2 | [gentle, final] I know. Thanks for the ride.""")
run("walk", "Sam", "car", """
s.walk | [steadying himself] I'm going to walk from here.
> | [worried] It's miles.
s.walk2 | [soft] I know how far it is. [breath] [barely holding on] Don't send me that recording. I'd listen to it.""")
run("goodbye jules", "Jules", "car_near", """
> | [polite] Right here's fine.
j.early | [surprised, worried about him] Sam, it's pouring.
> | [gentle] I'm going to walk from here.
j.walk | [worried, wanting him to stay] It's miles.""")
# ---- Police, on the recording
run("radio", "Officer", "radio", """
r.1 | [calm, clipped, radio call] Four two, we're upstairs at the Marlow.
> | [routine] Four two, copy.
r.3 | [tired, radio call] Can you get somebody to that van? [weary] The horn's stuck.
> | [routine] On it now, four two.
r.5 | [end of a long night] We're done up here. Pulling the door shut.""")
run("radio desk", "Dispatch", "radio", """
> | [calm, radio call] Four two, we're upstairs at the Marlow.
r.2 | [routine, awake, kind underneath] Four two, copy.
> | [tired] Can you get somebody to that van?
r.4 | [routine, brisk] On it now, four two.""")


def phrases(text):
    """The sentences of a line, each with the direction that holds for it. Laughs, breaths and pauses are the actor's and have no words."""
    out, how = [], ""
    for bit in re.findall(r"\[[^\]]*\]|[^\[]+", re.sub(r"<[^>]*>", "", text)):
        if bit.startswith("["): how = bit if not re.fullmatch(r"\[(pause|breath|chuckles|soft laugh|small laugh)\]", bit) else how; continue
        out += [(how + " " + s.strip()).strip() for s in re.findall(r"[^.!?…]+[.!?…]*", bit) if re.search(r"\w", s)]
    return out or [text]


# id: (who, where, [phrase, phrase, ...])
L = {}
for _, (_who, _where, _t) in RUNS.items():
    for _i, _p in _t:
        if _i not in ("=", ">"): _n, _, _w = _i.partition("@"); assert _n not in L, _n; L[_n] = (_who, _w or _where, phrases(_p))


# ---- Sam and Jules talking to each other: one take for both, both with their own voice (audition3.py, kettle.py). The words and directions come from the lines above;
# S: and J: are said by Sam or Jules so that the other has something to answer, and are not kept. These are what gets recorded; the runs above with a made-up partner are what was recorded before.
TALKS = {}
def talk(name, text): TALKS[name] = [("s" if l.startswith(("s.", "S:")) else "j", None if l[:2] in ("S:", "J:") else l.strip(), l[2:].strip() if l[:2] in ("S:", "J:") else None) for l in text.strip().splitlines()]
talk("street", """
s.maya
J: [softly] No. It's me.
s.jules
s.rang
j.upstairs
s.message
j.soaked
s.walked
j.getin""")
talk("lookout", """
s.lookout
J: [tired] Okay.
s.anyway""")
talk("message go", """
s.a
j.a.go
s.a.go1
j.a.wait
s.a.go2""")
talk("message press", """
S: [caught out, trying to make it sound small] I just wanted to hear the message. That's all it was.
j.a.press
s.a.press""")
talk("message play", """
S: [caught out] I just wanted to hear the message.
J: [tired] Listen.
s.a.play""")
talk("right go", """
s.b
j.b.go
s.b.go""")
talk("right press", """
S: [too casual] We were okay, me and her.
j.b.press
s.b.press""")
talk("right play", """
S: [too casual] We were okay, me and her.
j.b.play
s.b.play1
s.b.play2
j.b.fair
s.b.play3""")
talk("happy go", """
s.c
j.c.go
s.c.go""")
talk("happy press", """
S: [careful] She sounded happy. At the end.
j.c.press
s.c.press""")
talk("seven", """
s.c.seven
s.c.spoon
j.c.knew
s.c.mic
s.c.time
j.c.police
s.c.no
j.c.who
s.c.three
j.c.mom
s.c.first""")
talk("fall", """
s.p912
s.p912b
j.p912
s.p912c""")
talk("back", """
s.p913
J: [asking softly] Do you know?
s.p913b""")
talk("desk go", """
j.d
s.d
J: [tired] Okay.
s.d.go""")
talk("desk press", """
J: [careful, just asking] Where were you? At nine twelve.
S: [too quick] At nine twelve? At my desk.
j.d.press
s.d.press
J: [tired, holding up the phone] It's all on here.
s.d.play
s.wrong""")
talk("road 1", """
s.clock
J: [a small smile] Yeah, she did.
s.garden
J: [a small laugh] One?
s.quiet""")
talk("road 2", """
s.gentle
J: [a small laugh] Thanks.
s.fair
J: [a small laugh] Of course she did.
s.quay""")
talk("road 3", """
s.tv
J: [tired] I saw.
s.market
J: [tired] I don't know.
s.hospital""")
talk("road 4", """
s.hard1
J: [tense] I'm fine.
s.hard2
J: [tense] I said I'm fine.
s.hard3""")
talk("road 5", """
s.hit
J: [shaken] Sorry.
s.horn
J: [embarrassed] Nobody.
s.stop
J: [tired] I need a minute.
s.light""")
talk("road 6", """
s.away
J: [tired] Sorry.
s.parked""")
talk("early", """
s.early
j.early
s.early2""")
talk("walk", """
s.walk
j.walk
s.walk2""")
def spoken(name):
    """-> [(id or '', 0 for Sam and 1 for Jules, '[direction] words')], as audition3.py takes it"""
    T = {i.partition("@")[0]: p for _, _, t in RUNS.values() for i, p in t if i not in ("=", ">")}
    return [(i or "", int(w == "j"), p or T[i]) for w, i, p in TALKS[name]]
