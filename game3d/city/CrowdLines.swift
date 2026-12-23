import Foundation

/// What strangers say, and why. One line each: id | cause | how it is meant | the words.
/// The id is also the name of the recording: a clip of that name is played and its length taken, if there is one; until then the words are only shown.
/// build/crowd13/lines.py makes the list for the voices from this table. Nothing here touches the case: no times of night, nothing seen or heard, no names.
enum CrowdLines {
    /// touch: stopped on the way. wait: at a bus stop. dry: under a roof. again: asked once more. leave: enough. bump: walked into. rain: a downpour. crash: something was hit near by. car: a car came too close.
    enum Cause: String, CaseIterable { case touch, wait, dry, again, leave, bump, rain, crash, car }
    struct Line { let id: String, who: Int, cause: Cause, how: String, text: String }

    static let all: [Line] = table.split(separator: "\n").compactMap { row in
        let p = row.split(separator: "|").map { $0.trimmingCharacters(in: .whitespaces) }
        guard p.count == 4, p[0].hasPrefix("p"), let n = Int(p[0].dropFirst().prefix(2)), let c = Cause(rawValue: p[1]) else { return nil }
        return Line(id: "crowd." + p[0], who: n - 1, cause: c, how: p[2], text: p[3])
    }
    /// How long the words stay when there is no recording.
    static func seconds(_ text: String) -> Double { 0.9 + Double(text.split(separator: " ").count) * 0.34 }

    static let table = """
    p01.a | touch | kindly, not stopping | Evening, dear. Watch the puddles.
    p01.b | touch | dry, amused at herself | My sister said take a cab. I said it's only a little rain.
    p01.c | touch | brisk, cheerful | Can't stop. My feet are soaked and I've got soup at home.
    p01.d | wait | patient, a little tired | It'll come. They always do, just never while you're looking.
    p01.e | dry | content, watching the weather | I'm letting the worst of it go by.
    p01.f | again | still polite, less warm | Yes, dear. You told me.
    p01.g | again | puzzled | Did you want something, or just the company?
    p01.h | leave | firm, polite | I'll say good night now.
    p01.i | bump | startled, then forgiving | Oh! Careful. I don't bounce like I used to.
    p01.j | bump | sharp | There's a whole sidewalk, you know.
    p01.k | rain | half laughing, over the noise of it | Well, that's not what they promised!
    p01.l | crash | shocked, a hand to her chest | Good heavens. Is everybody all right?
    p01.m | car | frightened, then cross | Slow down! There are people here!

    p02.a | touch | friendly, worn out | Hey. Long shift. Going home.
    p02.b | touch | wry | Twenty years unloading fish, and I still forget my gloves.
    p02.c | touch | good humored | If you're selling something, my wallet's as wet as I am.
    p02.d | wait | grumbling, making conversation | I'd walk, but my knees voted no.
    p02.e | dry | easy, making room | Room for one more, if you don't mind the drip.
    p02.f | again | losing patience, still smiling | You're a talker, huh?
    p02.g | again | flat | I got nothing else for you.
    p02.h | leave | tired, final | Okay. I'm going. Good night.
    p02.i | bump | gruff, not angry | Whoa. Easy.
    p02.j | bump | annoyed | Hey. Watch where you're going.
    p02.k | rain | over the noise of it, laughing | Oh, come on!
    p02.l | crash | stunned, low | Oh, that's gonna cost somebody.
    p02.m | car | angry, scared | Hey! Watch it!

    p03.a | touch | wary, short | Sorry. In a hurry.
    p03.b | touch | guarded, polite | You need something?
    p03.c | touch | flat, thawing a little | I just came out for milk. That's my whole story.
    p03.d | wait | bored | No idea when. I've stopped guessing.
    p03.e | dry | quiet | Just waiting it out.
    p03.f | again | cool | I'm good, thanks.
    p03.g | again | irritated | Do I know you?
    p03.h | leave | done with it | Yeah. I'm gonna go.
    p03.i | bump | irritated | Seriously?
    p03.j | bump | under his breath | Yeah, no, go ahead.
    p03.k | rain | resigned | Great. Perfect.
    p03.l | crash | shaken | Jeez. That was bad.
    p03.m | car | furious, out of breath | Are you out of your mind?

    p04.a | touch | shy, quick smile | Oh. Hi. Sorry, I was a million miles away.
    p04.b | touch | soft, tired | Late class. I teach it, so I can't even complain.
    p04.c | touch | embarrassed, warm | These shoes were a mistake.
    p04.d | wait | hopeful, then not | I think that's it. No. That's a truck.
    p04.e | dry | shy, friendly | It's kind of nice from under here.
    p04.f | again | awkward | Um. Hi again.
    p04.g | again | uneasy, polite | I'm not very good at small talk. Sorry.
    p04.h | leave | polite, uncomfortable | I should get going. Take care.
    p04.i | bump | startled, apologizing by habit | Oh! Sorry. Wait, that was you.
    p04.j | bump | small, hurt | Ow. Okay.
    p04.k | rain | a gasp, then a laugh | Okay, now I'm running!
    p04.l | crash | frightened, quiet | Oh my God.
    p04.m | car | shaken | That was really close.

    p05.a | touch | delighted to be asked | Good evening! Doctor says walk every day. Didn't say which weather.
    p05.b | touch | proud | Seventy-two, and I still beat the bus.
    p05.c | touch | confiding, cheerful | My wife thinks I'm buying eggs. I'm mostly admiring the boats.
    p05.d | wait | cheerful, patient | I'm not even in a hurry. I just like the bench.
    p05.e | dry | content | The ocean smells better in the rain. You ever notice?
    p05.f | again | amused | Now you're just being kind to an old man.
    p05.g | again | mild, a little weary | I'm all out of wisdom, I guess.
    p05.h | leave | gentle | Well. These legs won't walk themselves.
    p05.i | bump | winded, good about it | Oof! Easy there.
    p05.j | bump | stern, grandfatherly | Slow down. You'll get there.
    p05.k | rain | thrilled | Ha! Now that's weather!
    p05.l | crash | grave | Oh, no. That's bad. That's very bad.
    p05.m | car | shaken, loud | Brakes! They have brakes!

    p06.a | touch | brief, polite | Evening.
    p06.b | touch | tired, honest | I iron other people's shirts all day. I just want my bed.
    p06.c | touch | dry | There's lint in my hair, isn't there? Don't tell me.
    p06.d | wait | weary | If I sit down I'll fall asleep, so I'm standing.
    p06.e | dry | quiet, rueful | I had an umbrella this morning.
    p06.f | again | polite, closing the subject | Mm-hm. Good night.
    p06.g | again | worn out | I'm really very tired.
    p06.h | leave | short | Excuse me.
    p06.i | bump | startled breath | Ah. Excuse you.
    p06.j | bump | tight | Please watch where you walk.
    p06.k | rain | dismayed | Oh no, no, no. My groceries!
    p06.l | crash | sharp breath, then low | Somebody should help them.
    p06.m | car | trembling | They didn't even slow down.

    p07.a | touch | wary, teenage | Um. Hey?
    p07.b | touch | defensive, then funny | I'm eighteen. I'm allowed to be outside.
    p07.c | touch | grudging | Band practice. I'm the drummer. Yes, my arms hurt.
    p07.d | wait | bored to death | I've read this poster, like, nine times.
    p07.e | dry | sulky, amused | My hair takes an hour. I'm not going out there.
    p07.f | again | suspicious | Okay, why are you still talking to me?
    p07.g | again | deadpan | Wow. Round two.
    p07.h | leave | done, a bit nervous | Yeah, bye.
    p07.i | bump | outraged | Hello? Person here!
    p07.j | bump | muttering | Unbelievable.
    p07.k | rain | a shriek, then laughing | Oh my God, it's freezing!
    p07.l | crash | awed, scared | Whoa. Whoa! Are they okay?
    p07.m | car | shrill, frightened | What is wrong with you!

    p08.a | touch | warm, quick | Hi! Sorry, I'm late for my own couch.
    p08.b | touch | cheerful, tired | Double shift at the clinic. My feet already quit.
    p08.c | touch | friendly | You look about as wet as I feel.
    p08.d | wait | chatty | I always say I'll walk. And then I remember the hill.
    p08.e | dry | smiling | Two minutes. I keep telling myself two minutes.
    p08.f | again | light, a little puzzled | Hi again. Everything okay?
    p08.g | again | kind, with a limit | I really do have to get some sleep.
    p08.h | leave | friendly, firm | All right. Good night, you.
    p08.i | bump | surprised laugh | Oop! My fault. No, wait. Yours.
    p08.j | bump | less amused | Okay, ouch.
    p08.k | rain | laughing, running | Nope! Nope, nope, nope!
    p08.l | crash | alert, all business | Is anybody hurt? Don't move them if they are.
    p08.m | car | shaken, loud | Hey! Look where you're going!

    p09.a | touch | deep, courteous | Good evening. Rough night for a walk.
    p09.b | touch | amused | My daughter says this umbrella makes me look like a butler.
    p09.c | touch | easy, warm | Just stretching my legs. The baby's finally asleep.
    p09.d | wait | calm | The bus and I have an understanding. I wait, and it's late.
    p09.e | dry | content | Even the umbrella needs a rest.
    p09.f | again | courteous, amused | I believe we've met.
    p09.g | again | courteous, cooler | I think that's all I have, friend.
    p09.h | leave | dignified | You have a good night, now.
    p09.i | bump | calm surprise | Easy. You all right?
    p09.j | bump | firm | I'd slow down if I were you.
    p09.k | rain | rueful | And that is why I brought it.
    p09.l | crash | grave, taking charge | Everybody stay back. Give them room.
    p09.m | car | angry, controlled | That could have been the end of me.

    p10.a | touch | mumbled, shy | Oh, hey.
    p10.b | touch | shy, honest | I'm lost, but, like, on purpose.
    p10.c | touch | awkward, trying | First week in town. Is it always this wet?
    p10.d | wait | unsure | I think this is the right stop. I hope so.
    p10.e | dry | shy, dry | I told everyone I like rain. I may have oversold it.
    p10.f | again | nervous laugh | Hey. Again.
    p10.g | again | uncomfortable | Did I, um, do something?
    p10.h | leave | mumbling | I'm just gonna go this way.
    p10.i | bump | flustered | Sorry! Sorry. My bad.
    p10.j | bump | quietly put out | Okay, that one wasn't me.
    p10.k | rain | miserable | My shoes. Oh, my shoes.
    p10.l | crash | stunned | Oh, man. Oh, man.
    p10.m | car | breathless | It just missed me.
    """
}
