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
# ---- The drive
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
        for s in re.findall(r"[^.!?…]+[.!?…]*", bit):
            if not re.search(r"\w", s): continue
            if out and s.strip()[0].islower() and s != bit and not bit.startswith(s): out[-1] += " " + s.strip()          # "Just... any other street." is one thought
            else: out.append((how + " " + s.strip()).strip())
    return out or [text]


# id: (who, where, [phrase, phrase, ...])
L = {}
for _, (_who, _where, _t) in RUNS.items():
    for _i, _p in _t:
        if _i not in ("=", ">"): _n, _, _w = _i.partition("@"); assert _n not in L, _n; L[_n] = (_who, _w or _where, phrases(_p))


# ---- Sam and Jules talking to each other. A scene is said in one go by both of them (tools/audio/talk.py), with the two samples the player approved, and cut into these lines afterwards; the pauses they left are "gap" in voices.json.
# Low, dry, held back: nobody performs the grief. One short direction a turn. No [pause] and no [breath]: they make a take run away. A turn is a whole sentence: one of two words loses its speaker.
# ~: said so that the other has something to answer; not kept. TAKE: which take is in the game. Kettle is the one the player picked ("C"): never record it again.
TALKS, PLACE, TAKE = {}, {}, {}
def talk(name, take, text, where=("car", "car_near")): TALKS[name] = [(l.split("|", 1)[0].strip(), l.split("|", 1)[1].strip()) for l in text.strip().splitlines()]; PLACE[name] = where; TAKE[name] = take
talk("kettle", 0, """
s.a | [low, tired, looking out of the window] I just wanted to hear the message.
j.a.go | [soft, tired] Yeah. I called it too.
s.a.go1 | [dry, tired, half a smile] She was horrible in the mornings. She'd stand there with the headphones on, recording the kettle. You'd say good morning, she'd just hold up a finger.
j.a.wait | [softly, knowing the answer] And you'd wait for her.
s.a.go2 | [plain, quiet] Every day. [very quiet, keeping his voice steady] I'd have waited all day.""")
talk("street", 1, """
s.maya | [stunned, barely aloud] Maya?
~J | [quiet] No, Sam. It's me. It's Jules.
s.jules | [low, embarrassed, looking away] Jules. God. Sorry.
s.rang | [low, tired, explaining it to himself] I saw it light up. I thought...
j.upstairs | [soft, tired] It was upstairs. It was just sitting on the desk.
s.message | [low, embarrassed] I just wanted to hear the message.
j.soaked | [quiet, noticing] You're soaked, Sam.
s.walked | [flat, tired] I walked. I don't know how long.
j.getin | [tired, kind] Come on. Get in the car.""", ("street", "street_near"))
talk("lookout", 1, """
s.lookout | [low, careful, looking out of the window] Can we go up by the lookout? She used to record there.
~J | [quiet] Okay. Yeah, we can do that.
s.anyway | [low, tired] Whatever way you want. I'm in no hurry.
~J | [quiet] Okay. Me neither.
s.quiet | [low, kind] You don't have to talk.""")
talk("message press", 2, """
~S | [low, tired, looking out of the window] I just wanted to hear the message.
j.a.press | [soft, careful] How many times did you call?
s.a.press | [low, dry, embarrassed] Four. Five. I kept hanging up before the beep. I mean, what would I say?
~J | [quiet] Yeah. I know what you mean.""")
talk("message play", 0, """
~S | [low, tired] I just wanted to hear the message.
~J | [quiet] Then listen to it. Here.
s.a.play | [low, turning away] Don't. Not out loud.""")
talk("right go", 0, """
s.b | [low, a little too casual] We were okay, me and her.
j.b.go | [quiet, leaving it there] Okay, Sam.
s.b.go | [low, less sure] We were. Mostly.""")
talk("right press", 0, """
~S | [low, a little too casual] We were okay, me and her.
j.b.press | [soft, not wanting to say it] You split up in June, Sam.
s.b.press | [low, dry] That's not the same as not okay.""")
talk("right play", 1, """
~S | [low, a little too casual] We were okay, me and her.
j.b.play | [quiet, level, reading it from a phone] "You signed my name. You even put the little star on the y."
s.b.play1 | [low, ashamed, plain] It was a release. Harbor wanted the memorial audio, and I was six weeks behind. She was at work, so I signed it.
s.b.play2 | [low, flat] I sent it back. All of it, tonight. She was going to tell them anyway.
j.b.fair | [soft, really asking] Was she wrong, though?
s.b.play3 | [quiet, plain] No. No, she wasn't.""")
talk("happy go", 1, """
s.c | [low, careful, not looking] She sounded happy. At the end.
j.c.go | [quiet, wanting it to be true] Yeah. She did.
s.c.go | [low, holding on to it] The whole place stood up. For her.""")
talk("happy press", 0, """
~S | [low, careful, not looking] She sounded happy. At the end.
j.c.press | [quiet, plain question] When was that?
s.c.press | [low, a little too quick] Over the speakers. Everybody heard it, Jules.""")
talk("seven", 3, """
s.c.seven | [hollow, low] That's take seven.
s.c.spoon | [low, plain] Thursday. In her kitchen. There's a spoon in it. I told her to do it again and she wouldn't.
j.c.knew | [quiet, it sinks in] So you knew, Sam.
s.c.mic | [low, slow, plain] I thought the mic had died. That's what the spare is for. I thought, she'll hate that. She'll laugh.
s.c.time | [low, flat] Then they told us what time they found her.
~J | [quiet, hoping] And you told the police that.""")
talk("seven b", 2, """
~S | [low, flat] Then they told us what time they found her.
j.c.police | [quiet, hoping] And you told the police that.
s.c.no | [low, ashamed] No. I cut it, Jules. It's my edit.
j.c.who | [quiet, thinking] Okay. So who can play it?
s.c.three | [low, steadier, thinking] There's three buttons. Kit's light board. My desk. And one under the lectern.
j.c.mom | [quiet, thinking aloud] Mom's lectern.
s.c.first | [low, matter of fact] First press locks out the other two.""")
talk("fall", 2, """
~J | [quiet, tired] There. Did you hear that?
s.p912 | [low, urgent] Turn it off. Turn it off, please.
s.p912b | [low, unsteady] What time is that?
j.p912 | [quiet, plain] That was nine twelve.
s.p912c | [low, confused] No. She was on the speakers after that. She was...""")
talk("back", 2, """
~J | [quiet] Listen. There's somebody else.
s.p913 | [low, puzzled] Who is that? Play it again.
~J | [soft] Do you know who it is?
s.p913b | [low, tired, still listening] I can't tell. That's just somebody in wet shoes.""")
talk("desk go", 0, """
j.d | [soft, careful] Where were you, Sam? At nine twelve.
s.d | [low, a little too quick] At nine twelve? At my desk.
~J | [quiet, waiting] Okay. If you say so.
s.d.go | [low, to the window] It's really coming down.""")
talk("desk press", 0, """
~J | [soft, careful] Where were you, Sam? At nine twelve.
~S | [low, a little too quick] At nine twelve? At my desk.
j.d.press | [soft, wanting to believe him] The whole time?
s.d.press | [low, closing up] I just said that.
~J | [quiet, tired] It's all on here, Sam. All of it.
s.d.play | [low, tired] I'm not on there, Jules. You can play it all night.
~J | [quiet, tired] Then listen to this part.
s.wrong | [low, puzzled] What am I listening for?""")
talk("road 1", 0, """
~J | [quiet, tired] What are you looking at?
s.clock | [low, dry, looking out of the window] That clock's four minutes slow. She liked that. She said somebody should be.
~J | [quiet, half a smile] Yeah. That sounds like her.
s.garden | [low, dry, half a smile] I held an umbrella over a microphone in there. Two hours. For one blackbird.
~J | [quiet, half a smile] One blackbird? You're kidding.
s.gentle | [low, dry] You drive better than she did. Everybody does.
~J | [quiet, half a smile] Thanks. I guess.""")
talk("road 2", 1, """
~J | [quiet, half a smile] Remember the big wheel?
s.fair | [low, dry, half a smile] She got sick on that wheel. She recorded it.
~J | [quiet] Of course she did.
s.quay | [low, plain] She was starting on the boats. Monday.
~J | [quiet] Yeah. She told me about the boats.
s.market | [low, tired] That diner's still open. How is anything still open?
~J | [quiet, tired] I don't know, Sam.""")
talk("road 3", 0, """
~J | [quiet] There's a screen on up there.
s.tv | [low, flat] They've been running it since ten. They spelled her name wrong.
~J | [quiet, tired] Yeah. I saw that.
s.hospital | [low, tight] Can we not go by the hospital? Just... any other street.
~J | [quiet] Okay. We'll go around.
s.away | [low, not minding] I think it's the other way. It's okay.
~J | [quiet, tired] Sorry. I'll turn around.""")
talk("road 4", 0, """
s.hard1 | [low, tense] Hey. Slow down.
~J | [tight] I'm fine, Sam. I'm driving.
s.hard2 | [low, scared, holding it down] Jules. Please.
~J | [tight] I said I'm fine.
s.hard3 | [low, cold] I'm not talking to you like this.""")
talk("road 5", 0, """
~J | [quiet, tired] Hold on a second.
s.hit | [startled, under his breath] Jesus.
~J | [shaken, quiet] Sorry. Sorry. I didn't see it.
s.horn | [low, dry] Who was that for?
~J | [quiet, embarrassed] Nobody. I don't know.
s.stop | [low, wary] Why are we stopping?
~J | [quiet, tired] I just need a minute.
s.light | [low, quiet] Can you turn that light off?""")
talk("walk", 3, """
s.parked | [low, looking at the city] Leave it running a minute. It's warm.
~J | [quiet] Okay. Take your time.
s.walk | [low, making up his mind] I'm going to walk from here.
j.walk | [quiet, worried] Sam, it's miles.
s.walk2 | [low, plain] I know how far it is. Don't send me that recording. I'd listen to it.""")
talk("early", 1, """
s.early | [low, polite, closed] Right here's fine.
j.early | [quiet, worried] Sam, it's pouring.
s.early2 | [low, polite] I know. Thanks for the ride.""")
for _n, _t in TALKS.items():
    for _i, _p in _t:
        if _i[0] != "~": assert _i not in L, _i; L[_i] = (("Sam", "Jules")[_i[0] == "j"], PLACE[_n][_i[0] == "j"], phrases(_p.replace('"', "")))
