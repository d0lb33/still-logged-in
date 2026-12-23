"""Moves a face to the recorded lines.   python3 tools/audio/lips.py [learn] [look ID ...] [one ...]
Reads build/voice/clean/ID.wav (or, until the session is over, puts a line together from the raw takes), finds every speech sound in it,
and writes Slice/lips.json: one track of face shapes per line, 60 a second, and one idle track. Slice/Lips.swift reads it.
one FILE.wav "text with [directions]" OUT.json [Sam|Jules|Maya]: the same for any sentence, in a few seconds. Words not in the table are sounded out, and named in the output.
learn: relearn how these voices make each sound, from all the raw takes. look: a picture of each line with its sounds marked, in build/lips/look."""
import base64, json, re, runpy, subprocess, sys, zlib
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.linalg import solveh_banded
HERE = Path(__file__).resolve().parent; G = HERE.parents[1]; W = G / "build/voice"; OUT = G / "build/lips"; TAKES = W / "takes"
sys.path.insert(0, str(HERE)); import voices as VO
SR, HOP = 48000, 240                                   # sounds are placed on a 5 ms grid
LINES = VO.LINES

# ---------------------------------------------------------------- how each word is said
# 1 marks the stressed vowel. a/b: said either way, the recording decides.
SAID = """
a: AH / EY1
after: AE1 F T ER
again: AH G EH1 N
all: AO1 L
am: AE1 M / AH M
an: AE1 N / AH N
and: AE N D / AH N D / AH N
animal: AE1 N AH M AH L
any: EH1 N IY
anything: EH1 N IY TH IH NG
anyway: EH1 N IY W EY
archive: AA1 R K AY V
are: AA1 R / ER
as: AE Z / AH Z
ask: AE1 S K
at: AE T / AH T
audio: AO1 D IY OW
back: B AE1 K
be: B IY
been: B IH N
beep: B IY1 P
before: B IH F AO1 R
behind: B IH HH AY1 N D / B IH HH AY1 N
better: B EH1 DX ER / B EH1 T ER
birthday: B ER1 TH D EY
blackbird: B L AE1 K B ER D
board: B AO1 R D
boats: B OW1 T S
button: B AH1 T AH N
buttons: B AH1 T AH N Z
by: B AY1
can: K AE1 N / K AH N
can't: K AE1 N T / K AE1 N
click: K L IH1 K
clock's: K L AA1 K S
come: K AH1 M
coming: K AH1 M IH NG
cut: K AH1 T
day: D EY1
desk: D EH1 S K
did: D IH1 D
didn't: D IH1 D AH N T / D IH1 D AH N
died: D AY1 D
diner's: D AY1 N ER Z
do: D UW1
does: D AH1 Z
doing: D UW1 IH NG
don't: D OW1 N T / D OW1 N
done: D AH1 N
door: D AO1 R
down: D AW1 N
dreadful: D R EH1 D F AH L
drive: D R AY1 V
edit: EH1 DX IH T / EH1 D IH T
end: EH1 N D
even: IY1 V AH N
every: EH1 V R IY
everybody: EH1 V R IY B AA DX IY / EH1 V R IY B AH DX IY
everything: EH1 V R IY TH IH NG
far: F AA1 R
fine: F AY1 N
finger: F IH1 NG G ER
first: F ER1 S T
five: F AY1 V
for: F AO R / F ER
forget: F ER G EH1 T
found: F AW1 N D / F AW1 N
four: F AO1 R
from: F R AH1 M
gave: G EY1 V
get: G EH1 T
girl: G ER1 L
go: G OW1
god: G AA1 D
going: G OW1 IH NG
good: G UH1 D
got: G AA1 T
growing: G R OW1 IH NG
had: HH AE1 D / HH AH D / AH D
hands: HH AE1 N D Z / HH AE1 N Z
hanging: HH AE1 NG IH NG
happy: HH AE1 P IY
harbor: HH AA1 R B ER
hate: HH EY1 T
have: HH AE1 V / HH AH V / AH V
he's: HH IY Z
headphones: HH EH1 D F OW N Z
hear: HH IH1 R
heard: HH ER1 D
held: HH EH1 L D
hello: HH AH L OW1
her: HH ER / ER
here: HH IH1 R
here's: HH IH1 R Z
hers: HH ER1 Z
hold: HH OW1 L D / HH OW1 L
horn's: HH AO1 R N Z
horrible: HH AO1 R AH B AH L
hospital: HH AA1 S P IH DX AH L / HH AA1 S P IH T AH L
hours: AW1 ER Z
how: HH AW1
hurry: HH ER1 IY
i: AY
i'd: AY D
i'll: AY L
i'm: AY M
if: IH F
in: IH N
inside: IH N S AY1 D
is: IH Z
it: IH T
it's: IH T S
jesus: JH IY1 Z AH S
jules: JH UW1 L Z
june: JH UW1 N
just: JH AH1 S T / JH AH S
kept: K EH1 P T
kettle: K EH1 DX AH L / K EH1 T AH L
key: K IY1
kit: K IH1 T
kit's: K IH1 T S
kitchen: K IH1 CH AH N
knew: N UW1
know: N OW1
laugh: L AE1 F
leave: L IY1 V
lectern: L EH1 K T ER N
left: L EH1 F T
let's: L EH1 T S
lift: L IH1 F T
light: L AY1 T
like: L AY1 K
liked: L AY1 K T
listen: L IH1 S AH N
listening: L IH1 S AH N IH NG
little: L IH1 DX AH L / L IH1 T AH L
locks: L AA1 K S
long: L AO1 NG
lookout: L UH1 K AW T
loud: L AW1 D
made: M EY1 D
many: M EH1 N IY
marlow: M AA1 R L OW
maya: M AY1 AH
me: M IY1
measured: M EH1 ZH ER D
memorial: M AH M AO1 R IY AH L
message: M EH1 S IH JH
mic: M AY1 K
microphone: M AY1 K R AH F OW N
miles: M AY1 L Z
mind: M AY1 N D / M AY1 N
mine: M AY1 N
minute: M IH1 N AH T
minutes: M IH1 N AH T S
mom's: M AA1 M Z
monday: M AH1 N D EY
morning: M AO1 R N IH NG
mornings: M AO1 R N IH NG Z
mostly: M OW1 S T L IY / M OW1 S L IY
movie: M UW1 V IY
my: M AY
myself: M AY S EH1 L F
name: N EY1 M
night: N AY1 T
nine: N AY1 N
no: N OW1
not: N AA1 T
now: N AW1
of: AH V / AH
off: AO1 F
oh: OW1
okay: OW K EY1
ok: OW K EY1
old: OW1 L D / OW1 L
on: AA N
one: W AH1 N
open: OW1 P AH N
other: AH1 DH ER
out: AW1 T
outside: AW T S AY1 D
over: OW1 V ER
own: OW1 N
past: P AE1 S T
people: P IY1 P AH L
phone: F OW1 N
place: P L EY1 S
play: P L EY1
please: P L IY1 Z
police: P AH L IY1 S
pouring: P AO1 R IH NG
press: P R EH1 S
pressed: P R EH1 S T
probably: P R AA1 B AH B L IY / P R AA1 B L IY
pulling: P UH1 L IH NG
push: P UH1 SH
pushing: P UH1 SH IH NG
put: P UH1 T
rain: R EY1 N
really: R IY1 L IY
received: R IH S IY1 V D
record: R IH K AO1 R D
recorded: R IH K AO1 R D IH D
recording: R IH K AO1 R D IH NG
reel: R IY1 L
release: R IH L IY1 S
remember: R IH M EH1 M B ER
rest: R EH1 S T
right: R AY1 T
running: R AH1 N IH NG
said: S EH1 D
sam: S AE1 M
same: S EY1 M
saw: S AO1
say: S EY1
see: S IY1
send: S EH1 N D / S EH1 N
sent: S EH1 N T / S EH1 N
seven: S EH1 V AH N
she: SH IY
she'd: SH IY D
she'll: SH IY L
shh: SH
shoes: SH UW1 Z
should: SH UH D
sick: S IH1 K
signed: S AY1 N D
since: S IH1 N S
six: S IH1 K S
sixteen: S IH K S T IY1 N
slip: S L IH1 P
slow: S L OW1
so: S OW1
soaked: S OW1 K T
somebody: S AH1 M B AA DX IY / S AH1 M B AH DX IY
something: S AH1 M TH IH NG
sorry: S AA1 R IY
sound: S AW1 N D / S AW1 N
sounded: S AW1 N D IH D
spare: S P EH1 R
speakers: S P IY1 K ER Z
spelled: S P EH1 L D
split: S P L IH1 T
spoon: S P UW1 N
spring: S P R IH1 NG
stand: S T AE1 N D / S T AE1 N
star: S T AA1 R
starting: S T AA1 R T IH NG / S T AA1 R DX IH NG
stayed: S T EY1 D
still: S T IH1 L
stood: S T UH1 D
stop: S T AA1 P
stopped: S T AA1 P T
stuck: S T AH1 K
take: T EY1 K
talk: T AO1 K
talking: T AO1 K IH NG
tell: T EH1 L
ten: T EH1 N
terrible: T EH1 R AH B AH L
than: DH AE N / DH AH N
thanks: TH AE1 NG K S
that: DH AE T / DH AH T
that's: DH AE1 T S
the: DH AH / DH IY
them: DH EH M / DH AH M
then: DH EH1 N
there: DH EH1 R
there's: DH EH1 R Z / DH ER Z
these: DH IY1 Z
they: DH EY
they've: DH EY V
think: TH IH1 NG K
this: DH IH1 S
thought: TH AO1 T
three: TH R IY1
thursday: TH ER1 Z D EY
time: T AY1 M
times: T AY1 M Z
to: T UW / T AH / DX AH
told: T OW1 L D / T OW1 L
tonight: T AH N AY1 T
too: T UW1
took: T UH1 K
turn: T ER1 N
twelve: T W EH1 L V
two: T UW1
umbrella: AH M B R EH1 L AH
under: AH1 N D ER
up: AH1 P
upstairs: AH P S T EH1 R Z
us: AH S
used: Y UW1 S T / Y UW1 Z D
van: V AE1 N
wait: W EY1 T
waited: W EY1 DX IH D / W EY1 T IH D
walk: W AO1 K
walked: W AO1 K T
wanted: W AA1 N T IH D / W AA1 N IH D
warm: W AO1 R M
was: W AH Z
way: W EY1
we: W IY
we're: W IH R / W ER
weeks: W IY1 K S
were: W ER
wet: W EH1 T
what: W AH1 T
wheel: W IY1 L
when: W EH1 N
where: W EH1 R
who: HH UW1
whole: HH OW1 L
why: W AY1
with: W IH DH / W IH TH
work: W ER1 K
would: W UH D
wouldn't: W UH1 D AH N T / W UH1 D AH N
wrong: R AO1 NG
y: W AY1
yeah: Y AE1 / Y EH1 AH
year: Y IH1 R
you: Y UW / Y AH
you'd: Y UW D
you're: Y UH R / Y ER
your: Y AO R / Y ER
"""
DICT = {l.split(":")[0]: [p.split() for p in l.split(":")[1].split(" / ")] for l in SAID.strip().splitlines()}
VOWELS = set("AA AE AH AO AW AY EH ER EY IH IY OW OY UH UW".split()); STOPS = set("P B T D K G".split()); NOISY = set("S Z SH ZH CH JH F TH".split()); NASAL = set("M N NG".split())
PH = sorted(VOWELS - {"OY"} | set("B CH D DH DX F G HH JH K L M N NG P R S SH T TH V W Y Z ZH".split())) + ["sil", "OY"]; PI = {p: i for i, p in enumerate(PH)}
# more everyday words that English does not spell the way it says them, so that any sentence can be typed
OFTEN = """about AH B AW1 T;above AH B AH1 V;across AH K R AO1 S;actually AE1 K CH AH L IY;address AH D R EH1 S;afraid AH F R EY1 D;afternoon AE F T ER N UW1 N;against AH G EH1 N S T;ago AH G OW1;alive AH L AY1 V;alone AH L OW1 N;along AH L AO1 NG;already AO L R EH1 D IY;alright AO L R AY1 T;although AO L DH OW1;always AO1 L W EY Z;angry AE1 NG G R IY;another AH N AH1 DH ER;answer AE1 N S ER;anybody EH1 N IY B AA D IY;anyone EH1 N IY W AH N;apart AH P AA1 R T;apartment AH P AA1 R T M AH N T;aren't AA1 R AH N T;around AH R AW1 N D;arrive AH R AY1 V;asleep AH S L IY1 P;aunt AE1 N T;autumn AO1 T AH M;awake AH W EY1 K;away AH W EY1;baby B EY1 B IY;bear B EH1 R;beautiful B Y UW1 T AH F AH L;because B IH K AO1 Z;become B IH K AH1 M;bed B EH1 D;behaviour B IH HH EY1 V Y ER;believe B IH L IY1 V;between B IH T W IY1 N;blood B L AH1 D;body B AA1 D IY;both B OW1 TH;bought B AO1 T;break B R EY1 K;breath B R EH1 TH;breathe B R IY1 DH;bring B R IH1 NG;broken B R OW1 K AH N;brother B R AH1 DH ER;brought B R AO1 T;build B IH1 L D;building B IH1 L D IH NG;built B IH1 L T;business B IH1 Z N AH S;busy B IH1 Z IY;buy B AY1;calm K AA1 M;camera K AE1 M R AH;cannot K AE1 N AA T;caught K AO1 T;chance CH AE1 N S;change CH EY1 N JH;child CH AY1 L D;children CH IH1 L D R AH N;city S IH1 T IY;clothes K L OW1 Z;coffee K AO1 F IY;cold K OW1 L D;colour K AH1 L ER;color K AH1 L ER;could K UH1 D;couldn't K UH1 D AH N T;country K AH1 N T R IY;couple K AH1 P AH L;course K AO1 R S;cover K AH1 V ER;crazy K R EY1 Z IY;danger D EY1 N JH ER;daughter D AO1 T ER;dead D EH1 D;death D EH1 TH;december D IH S EH1 M B ER;decide D IH S AY1 D;dinner D IH1 N ER;doctor D AA1 K T ER;doesn't D AH1 Z AH N T;double D AH1 B AH L;dream D R IY1 M;ear IH1 R;early ER1 L IY;earth ER1 TH;easy IY1 Z IY;eight EY1 T;eighteen EY T IY1 N;eighty EY1 T IY;either IY1 DH ER;eleven IH L EH1 V AH N;else EH1 L S;empty EH1 M P T IY;enough IH N AH1 F;evening IY1 V N IH NG;ever EH1 V ER;everyone EH1 V R IY W AH N;evidence EH1 V IH D AH N S;exactly IH G Z AE1 K T L IY;except IH K S EH1 P T;eye AY1;eyes AY1 Z;face F EY1 S;family F AE1 M L IY;father F AA1 DH ER;favourite F EY1 V R IH T;favorite F EY1 V R IH T;fear F IH1 R;few F Y UW1;fifteen F IH F T IY1 N;fifty F IH1 F T IY;film F IH1 L M;floor F L AO1 R;follow F AA1 L OW;foot F UH1 T;forty F AO1 R T IY;fourteen F AO R T IY1 N;friend F R EH1 N D;friends F R EH1 N D Z;full F UH1 L;funny F AH1 N IY;ghost G OW1 S T;give G IH1 V;gives G IH1 V Z;glass G L AE1 S;gone G AO1 N;great G R EY1 T;group G R UW1 P;guess G EH1 S;guy G AY1;half HH AE1 F;happen HH AE1 P AH N;has HH AE1 Z;hasn't HH AE1 Z AH N T;haven't HH AE1 V AH N T;head HH EH1 D;heart HH AA1 R T;heavy HH EH1 V IY;hi HH AY1;him HH IH1 M;himself HH IH M S EH1 L F;his HH IH1 Z;home HH OW1 M;honest AA1 N AH S T;honestly AA1 N AH S T L IY;hour AW1 ER;house HH AW1 S;hundred HH AH1 N D R AH D;i've AY1 V;idea AY D IY1 AH;important IH M P AO1 R T AH N T;instead IH N S T EH1 D;into IH1 N T UW;isn't IH1 Z AH N T;island AY1 L AH N D;kind K AY1 N D;knife N AY1 F;knock N AA1 K;known N OW1 N;lady L EY1 D IY;language L AE1 NG G W IH JH;large L AA1 R JH;later L EY1 T ER;learn L ER1 N;letter L EH1 T ER;library L AY1 B R EH R IY;lie L AY1;life L AY1 F;listened L IH1 S AH N D;live L IH1 V;lived L IH1 V D;lives L IH1 V Z;living L IH1 V IH NG;lose L UW1 Z;love L AH1 V;loved L AH1 V D;machine M AH SH IY1 N;man M AE1 N;married M EH1 R IY D;matter M AE1 T ER;maybe M EY1 B IY;mean M IY1 N;meant M EH1 N T;men M EH1 N;middle M IH1 D AH L;million M IH1 L Y AH N;mirror M IH1 R ER;miss M IH1 S;money M AH1 N IY;month M AH1 N TH;months M AH1 N TH S;more M AO1 R;most M OW1 S T;mother M AH1 DH ER;move M UW1 V;moved M UW1 V D;mum M AH1 M;murder M ER1 D ER;music M Y UW1 Z IH K;must M AH1 S T;near N IH1 R;neighbour N EY1 B ER;neither N IY1 DH ER;never N EH1 V ER;new N UW1;news N UW1 Z;next N EH1 K S T;nineteen N AY N T IY1 N;ninety N AY1 N T IY;nobody N OW1 B AA D IY;none N AH1 N;nothing N AH1 TH IH NG;number N AH1 M B ER;ocean OW1 SH AH N;office AO1 F IH S;often AO1 F AH N;once W AH1 N S;only OW1 N L IY;or AO1 R;orange AO1 R IH N JH;our AW1 ER;ourselves AW ER S EH1 L V Z;paper P EY1 P ER;parents P EH1 R AH N T S;perfect P ER1 F IH K T;person P ER1 S AH N;picture P IH1 K CH ER;piece P IY1 S;poor P UH1 R;possible P AA1 S AH B AH L;pretty P R IH1 T IY;problem P R AA1 B L AH M;promise P R AA1 M IH S;pull P UH1 L;question K W EH1 S CH AH N;quiet K W AY1 AH T;quite K W AY1 T;radio R EY1 D IY OW;read R IY1 D / R EH1 D;ready R EH1 D IY;real R IY1 L;reason R IY1 Z AH N;river R IH1 V ER;road R OW1 D;room R UW1 M;says S EH1 Z;school S K UW1 L;scissors S IH1 Z ER Z;sea S IY1;second S EH1 K AH N D;secret S IY1 K R AH T;seen S IY1 N;serious S IH1 R IY AH S;seventeen S EH V AH N T IY1 N;seventy S EH1 V AH N T IY;several S EH1 V R AH L;sew S OW1;shoe SH UW1;short SH AO1 R T;shoulder SH OW1 L D ER;shouldn't SH UH1 D AH N T;sign S AY1 N;simple S IH1 M P AH L;sister S IH1 S T ER;sixty S IH1 K S T IY;sleep S L IY1 P;smile S M AY1 L;some S AH1 M;someone S AH1 M W AH N;sometimes S AH1 M T AY M Z;somewhere S AH1 M W EH R;son S AH1 N;soon S UW1 N;soul S OW1 L;special S P EH1 SH AH L;stairs S T EH1 R Z;stomach S T AH1 M AH K;story S T AO1 R IY;strange S T R EY1 N JH;street S T R IY1 T;stupid S T UW1 P IH D;sugar SH UH1 G ER;sun S AH1 N;sure SH UH1 R;sweat S W EH1 T;sword S AO1 R D;table T EY1 B AH L;taught T AO1 T;tear T IH1 R / T EH1 R;theatre TH IY1 AH T ER;theater TH IY1 AH T ER;their DH EH1 R;they're DH EH1 R;they'd DH EY1 D;they'll DH EY1 L;thing TH IH1 NG;things TH IH1 NG Z;thirteen TH ER T IY1 N;thirty TH ER1 T IY;those DH OW1 Z;though DH OW1;thousand TH AW1 Z AH N D;threw TH R UW1;through TH R UW1;today T AH D EY1;together T AH G EH1 DH ER;tomorrow T AH M AA1 R OW;tongue T AH1 NG;touch T AH1 CH;tough T AH1 F;toward T AO1 R D;towards T AO1 R D Z;train T R EY1 N;trouble T R AH1 B AH L;true T R UW1;truth T R UW1 TH;tv T IY V IY1;twenty T W EH1 N T IY;uncle AH1 NG K AH L;understand AH N D ER S T AE1 N D;until AH N T IH1 L;usual Y UW1 ZH AH W AH L;usually Y UW1 ZH AH W AH L IY;very V EH1 R IY;video V IH1 D IY OW;view V Y UW1;village V IH1 L IH JH;voice V OY1 S;want W AA1 N T;war W AO1 R;wasn't W AH1 Z AH N T;watch W AA1 CH;water W AO1 DX ER / W AO1 T ER;we'd W IY1 D;we'll W IY1 L;we've W IY1 V;wear W EH1 R;weather W EH1 DH ER;wednesday W EH1 N Z D EY;weren't W ER1 AH N T;what's W AH1 T S;where's W EH1 R Z;which W IH1 CH;while W AY1 L;who's HH UW1 Z;whose HH UW1 Z;will W IH1 L;window W IH1 N D OW;woman W UH1 M AH N;women W IH1 M AH N;won't W OW1 N T;wonder W AH1 N D ER;wonderful W AH1 N D ER F AH L;wood W UH1 D;word W ER1 D;words W ER1 D Z;world W ER1 L D;worry W ER1 IY;worse W ER1 S;worst W ER1 S T;worth W ER1 TH;wound W UW1 N D;write R AY1 T;written R IH1 T AH N;yes Y EH1 S;yesterday Y EH1 S T ER D EY;yet Y EH1 T;you'll Y UW1 L;you've Y UW1 V;young Y AH1 NG;yours Y AO1 R Z;yourself Y ER S EH1 L F;zero Z IH1 R OW;zoo Z UW1;oy OY1;boy B OY1;joy JH OY1;hey HH EY1;wow W AW1;ruth R UW1 TH;mum's M AH1 M Z;paul P AO1 L;john JH AA1 N;george JH AO1 R JH;street's S T R IY1 T S;bus B AH1 S;gas G AE1 S;plus P L AH1 S;wind W IH1 N D;bowl B OW1 L;low L OW1;show SH OW1;snow S N OW1;throw TH R OW1;grow G R OW1;window's W IH1 N D OW Z;tomb T UW1 M;comb K OW1 M;climb K L AY1 M;sleeve S L IY1 V;move's M UW1 V Z;prove P R UW1 V;police's P AH L IY1 S IH Z;soup S UW1 P;youth Y UW1 TH;fruit F R UW1 T;suit S UW1 T;ache EY1 K;echo EH1 K OW;school's S K UW1 L Z;alibi AE1 L AH B AY;hotel HH OW T EH1 L;engine EH1 N JH AH N;forever F ER EH1 V ER;whatever W AH T EH1 V ER;however HH AW EH1 V ER"""
ALL = {**{e.split(" ", 1)[0]: [q.split() for q in e.split(" ", 1)[1].split(" / ")] for e in OFTEN.split(";")}, **DICT}
# How letters are usually said, for a word nobody wrote down. First rule that fits wins: (letters, sounds); ( before | after ) are only looked at. V a vowel, C a consonant.
RULES = r"""
a: ^a(?=[bcdfglmnprstv]{1,2}[aeiouy]..)=AH|augh=AO|aught=AO T|au=AO|aw=AO|air=EH R|ai=EY|ay=EY|arr=AE R|are$=EH R|ar(?=[aeiou])=EH R|(?<=w)ar=AO R|ar$=AA R|ar=AA R|all=AO L|al(?=k)=AO|alm=AA M|al$=AH L|als$=AH L Z|(?<=[^aeiou]w)a=AA|(?<=^w)a(?=[lnst])=AA|a(?=tion)=EY|a(?=ble$)=AH|age$=IH JH|a(?=[bcdfgklmnpstvz]e(?:s|d|r|rs)?$)=EY|a(?=[bcdfgklmnpstvz]ing$)=EY|a(?=nge)=EY|a(?=ste)=EY|a$=AH|a=AE
b: bb=B|(?<=m)b$=|bt$=T|b=B
c: ck=K|cc(?=[eiy])=K S|cc=K|ch(?=r)=K|(?<=s)ch=K|ch=CH|cian=SH AH N|ci(?=[aou])=SH|c(?=[eiy])=S|c=K
d: dge=JH|dg=JH|dd=D|(?<=[pkfs])ed$=T|d=D
e: ^ear(?=[lnt])=ER|earn=ER N|ear(?=th|ch|n|l)=ER|ear=IH R|eau=OW|ead$=EH D|ea(?=th|sure|v[yei]|lth)=EH|ea=IY|eer=IH R|ee=IY|eigh=EY|ei(?=[nlv])=IY|ei=IY|ew(?<=[rlj]ew)=UW|ew=Y UW|eu=Y UW|ey$=IY|ey=EY|ere$=IH R|er(?=[aeiou])=EH R|er=ER|(?<=[td])ed$=IH D|(?<=[^aeiou]l)ed$=D|ed$=D|(?<=[sxz])es$=IH Z|(?<=[cs]h)es$=IH Z|(?<=[cg])es$=IH Z|es$=Z|(?<=[aeiouy][bcdfgklmnprstvz])e$=|(?<=[^aeiou]l)e$=|(?<=^.)e$=IY|(?<=^..)e$=IY|e$=|e(?=ly$|ment|ful$|less$)=|^e(?=[lmnv][aeiou])=IH|e(?=[bcdfgklmnpstvz]e$)=IY|en$=AH N|el$=AH L|et$=AH T|e(?=ous|um)=IY|e=EH
f: ff=F|f=F
g: gg=G|gh(?=t)=|(?<=ou)gh=|(?<=^)gh=G|gh=|^gn=N|gn$=N|ge$=JH|g(?=[iy](?!v|r|ft))=JH|g(?=e[^t])=JH|gu(?=[eiy])=G|g=G
h: ^h=HH|(?<=[aeiou])h(?=[aeiou])=HH|(?<=[^aeioucstpgw])h=HH|h=
i: igh=AY|ign$=AY N|ind$=AY N D|ild$=AY L D|ire=AY ER|irr=IH R|ir=ER|ie(?=ld|f|ve|ce)=IY|ive$=IH V|ie$=AY|(?<=^.)ies$=AY Z|(?<=^.)ied$=AY D|(?<=^..)ies$=AY Z|(?<=^..)ied$=AY D|ies$=IY Z|ied$=IY D|ier=IY ER|ique=IY K|i(?=[bcdfgklmnpstvz]e(?:s|d|r|rs)?$)=AY|i(?=[bcdfgklmnpstvz]ing$)=AY|ion$=Y AH N|i(?=a|o|u)=IY|i$=IY|^i(?=[bcdfgklmnpstvz]o)=AY|i=IH
j: j=JH
k: ^kn=N|kk=K|k=K
l: ll=L|(?<=[^aeiou])le$=AH L|(?<=[^aeiou])les$=AH L Z|(?<=[^aeiou])led$=AH L D|l=L
m: mm=M|mn$=M|m=M
n: ng(?=er|le)=NG G|n(?=ge$|ges$|ged$|gy$)=N|ng=NG|n(?=k)=NG|nn=N|n=N
o: ough(?=t)=AO|ough=OW|ould=UH D|oul=OW L|ou(?=s$)=AH|our=AO R|ou(?=ble|ple|ch)=AH|ou=AW|own$=AW N|ow(?=n|l|d|er)=AW|(?<=[nlrh])ow$=OW|ow$=AW|ow=OW|orr=AA R|oor=AO R|oo(?=k|d$|t$)=UH|oo=UW|oar=AO R|oa=OW|oe$=OW|oi=OY|oy=OY|ore=AO R|(?<=w)or=ER|or$=ER|ors$=ER Z|or=AO R|old=OW L D|oll$=OW L|olt=OW L T|ost$=OW S T|o(?=th)=AO|o(?=[bcdfgklmnpstvz]e(?:s|d|r|rs)?$)=OW|o(?=[bcdfgklmnpstvz]ing$)=OW|o(?=tion)=OW|on$=AH N|ong=AO NG|o$=OW|o(?=ve)=AH|o(?=ff|ss|g$)=AO|o=AA
p: ph=F|pp=P|^ps=S|^pn=N|p=P
q: que$=K|qu=K W|q=K
r: rr=R|^wr=R|rh=R|r=R
s: sch=S K|sh=SH|ssion=SH AH N|(?<=[aeiou])sion=ZH AH N|sion=SH AH N|(?<=[aeiou])sure$=ZH ER|sure$=SH ER|ss=S|sc(?=[eiy])=S|(?<=[aeiou])se$=Z|(?<=[aeiou])s(?=[aeiou])=Z|(?<=[bdgvlmnrwy])s$=Z|(?<=[eao])s$=Z|(?<=th)s$=S|st(?=le)=S|s=S
t: tch=CH|tion=SH AH N|tious=SH AH S|tial=SH AH L|ture$=CH ER|tured$=CH ER D|tures$=CH ER Z|tual=CH UW AH L|^th(?=e[mnysr]?$|is$|at$|os|us$)=DH|(?<=[aeiou])th(?=e|i)=DH|th=TH|tt=T|t=T
u: ^un(?=[^i])=AH N|uy=AY|ui=UW|ue$=UW|urr=ER|ur(?=[aeiou])=Y UH R|ur=ER|(?<=[bpf])u(?=ll|sh|t$)=UH|(?<=[rljc])u(?=[bcdfgklmnpstvz][aeiou])=UW|(?<=[dtns])u(?=[bcdfgklmnpstvz][aeiou])=UW|u(?=[bcdfgklmnpstvz][aeiou])=Y UW|^u(?=ni)=Y UW|u$=UW|u=AH
v: vv=V|v=V
w: ^wr=R|^who=HH UW|wh=W|w=W
x: ^x=Z|x=K S
y: ^y=Y|(?<=^[^aeiou])y$=AY|(?<=^[^aeiou][^aeiou])y$=AY|y(?=[bcdfgklmnpstvz]e$)=AY|y$=IY|(?<=[^aeiou])y=IH|y=IY
z: zz=Z|z=Z"""
SPELT = {l[0]: [(re.compile(r.rsplit("=", 1)[0]), r.rsplit("=", 1)[1].split()) for r in re.split(r"\|(?![^(]*\))(?![^\[]*\])", l[3:])] for l in RULES.strip().splitlines()}


def spell(w):
    """Letters to sounds."""
    i, o = 0, []
    while i < len(w):
        for pat, ph in SPELT.get(w[i], ()):
            m = pat.match(w, i)
            if m and m.end() > i: o += ph; i = m.end(); break
        else: i += 1
    v = [k for k, p in enumerate(o) if p in VOWELS]
    if v: k = v[1] if len(v) > 1 and re.match(r"(a(?=[^aeiou]{1,2}[aeiou])|be|de|re|con|com|ex|im|in|un|dis|for|pre|pro)[^aeiou]", w) and len(w) > 5 and o[v[1]] not in ("AH", "ER") else v[0]; o[k] += "1"
    return o or ["AH"]


def said(w):
    """-> the ways to say it, and whether that was a guess. A known word with an ending, or two known words run together, is not a guess."""
    if w in ALL: return ALL[w], False
    w = w.strip("'")
    if w in ALL: return ALL[w], False
    def tail(ph): z = ph[-1].rstrip("1"); return ["IH", "Z"] if z in ("S", "Z", "SH", "ZH", "CH", "JH") else ["S"] if z in ("P", "T", "K", "F", "TH") else ["Z"]
    def past(ph): z = ph[-1].rstrip("1"); return ["IH", "D"] if z in ("T", "D") else ["T"] if z in ("P", "K", "F", "S", "SH", "CH", "TH") else ["D"]
    for end, f in (("'s", tail), ("s", tail), ("es", tail), ("ed", past), ("d", past), ("ing", lambda p: ["IH", "NG"]), ("er", lambda p: ["ER"]), ("ers", lambda p: ["ER", "Z"]), ("est", lambda p: ["AH", "S", "T"]), ("ly", lambda p: ["L", "IY"]), ("y", lambda p: ["IY"]), ("ness", lambda p: ["N", "AH", "S"]), ("ful", lambda p: ["F", "AH", "L"]), ("less", lambda p: ["L", "AH", "S"]), ("'ll", lambda p: ["AH", "L"]), ("'d", lambda p: ["D"]), ("'ve", lambda p: ["AH", "V"]), ("'re", lambda p: ["ER"])):
        if not w.endswith(end) or len(w) - len(end) < 2: continue
        b = w[:-len(end)]
        for r in (b, b + "e" if end[0] in "ei" or end == "y" else b, b[:-1] if len(b) > 3 and b[-1] == b[-2] and end[0] in "eiy" else b, b[:-1] + "y" if b[-1] == "i" else b):
            if r in ALL and len(r) > 1: return [v + f(v) for v in ALL[r]], False
    for k in range(3, len(w) - 2):
        if w[:k] in ALL and w[k:] in ALL: return [a + [p.rstrip("1") for p in b] for a in ALL[w[:k]][:1] for b in ALL[w[k:]][:1]], False
    a = spell(w); ways = [a]                                                                  # the recording chooses between the likeliest readings
    for x, y in (("AA1", "OW1"), ("AE1", "EY1"), ("IH1", "AY1"), ("EH1", "IY1"), ("EY1", "AE1"), ("OW1", "AA1"), ("AY1", "IH1"), ("AH1", "UW1")):
        if x in a: ways.append([y if p == x else p for p in a])
    return ways, True


UNITS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(); TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
def number(n): return UNITS[n] if n < 20 else TENS[n // 10 - 2] + (" " + UNITS[n % 10] if n % 10 else "") if n < 100 else (UNITS[n // 100] + " hundred" + (" " + number(n % 100) if n % 100 else "")) if n < 1000 else (number(n // 1000) + " thousand" + (" " + number(n % 1000) if n % 1000 else "")) if n < 10**6 else " ".join(UNITS[int(c)] for c in str(n))
def words(text):
    t = VO.plain(text).lower().replace("’", "'").replace("&", " and ").replace("%", " percent "); t = re.sub(r"(\d{1,2}):(\d\d)", lambda m: number(int(m[1])) + " " + ("o'clock" if m[2] == "00" else "oh " + number(int(m[2])) if m[2][0] == "0" else number(int(m[2]))), t); t = re.sub(r"(?<=\d),(?=\d{3})", "", t); t = re.sub(r"\d+", lambda m: " " + number(int(m[0])) + " ", t); return [w for w in re.findall(r"[a-z']+", t) if w.strip("'")]


# ---------------------------------------------------------------- what it sounds like, every 5 ms
def mel(n, lo=80, hi=9000, nfft=1024):
    m = lambda f: 2595 * np.log10(1 + f / 700); e = 700 * (10 ** (np.linspace(m(lo), m(hi), n + 2) / 2595) - 1); f = np.fft.rfftfreq(nfft, 1 / SR); return np.clip(np.minimum((f - e[:-2, None]) / (e[1:-1] - e[:-2])[:, None], (e[2:, None] - f) / (e[2:] - e[1:-1])[:, None]), 0, None)
BANK = mel(28); DCT = np.cos(np.pi / 28 * (np.arange(28) + 0.5)[None] * np.arange(13)[:, None])


def frames(x, win, nfft):
    n = len(x) // HOP + 1; p = np.pad(x, (win // 2, win)); i = np.arange(n)[:, None] * HOP + np.arange(win); return np.abs(np.fft.rfft(p[i] * np.hanning(win), nfft)) ** 2


def pitch(x):
    """Pitch in Hz (0 where there is none) and how voiced it is, 0..1."""
    y = signal.sosfiltfilt(signal.butter(3, [70, 900], "band", fs=SR, output="sos"), x)[::6]; sr = SR // 6; n = len(x) // HOP + 1; w = 320; p = np.pad(y, (w // 2, 2 * w)); i = np.arange(n)[:, None] * (HOP // 6) + np.arange(w); f = p[i] - p[i].mean(1, keepdims=True)
    s = np.fft.irfft(np.abs(np.fft.rfft(f * np.hanning(w), 1024)) ** 2)[:, :200]; ww = np.fft.irfft(np.abs(np.fft.rfft(np.hanning(w), 1024)) ** 2)[:200]; r = s / (s[:, :1] + 1e-9) / (ww / ww[0]); lo, hi = sr // 330, sr // 65; r = r[:, lo:hi]; k = r.argmax(1); v = np.clip(r.max(1), 0, 1); v = v * np.clip((10 * np.log10(s[:, 0] + 1e-9) - 10 * np.log10(np.percentile(s[:, 0], 97) + 1e-9) + 42) / 12, 0, 1); return np.where(v > 0.5, sr / (k + lo), 0), v


def features(x):
    x = np.asarray(x, np.float64); x = x / (np.abs(x).max() + 1e-6) + 1e-4 * np.random.default_rng(0).standard_normal(len(x)); y = signal.lfilter([1, -0.95], 1, x); L = np.log(frames(y, 960, 1024) @ BANK.T + 1e-5); C = L @ DCT.T / 14; e = np.log(frames(y, 384, 1024) @ BANK.T + 1e-5); lo, hi = e[:, :12].mean(1), e[:, 20:].mean(1); _, v = pitch(x)
    top = np.percentile(L.mean(1), 95); C[:, 0] = L.mean(1) - top; X = np.column_stack([C, lo - top, hi - top, v * 2]); sp = C[:, 0] > -4.5; X[:, 1:13] -= X[sp, 1:13].mean(0) if sp.sum() > 20 else 0
    d = lambda a, k: (np.pad(a, ((k, k), (0, 0)), "edge")[2 * k:] - np.pad(a, ((k, k), (0, 0)), "edge")[:-2 * k]) / 2; return np.column_stack([X, d(X, 2) * 1.6, d(X, 5)])


# ---------------------------------------------------------------- finding the sounds: three steps per sound, learned from the takes
class Ear:
    def __init__(s, mu=None, var=None, w=None, dur=None): s.mu, s.var, s.w, s.dur = mu, var, w, dur
    def score(s, X):
        """log likelihood (frames, sounds * 3)"""
        S, K, D = s.mu.shape; o = np.empty((len(X), S, K)); iv = 1 / s.var; g = np.log(s.w) - 0.5 * (np.log(s.var).sum(2) + D * np.log(2 * np.pi))
        for k in range(K): o[:, :, k] = g[:, k] - 0.5 * ((X**2) @ iv[:, k].T - 2 * X @ (s.mu[:, k] * iv[:, k]).T + (s.mu[:, k] ** 2 * iv[:, k]).sum(1))
        m = o.max(2); return m + np.log(np.exp(o - m[..., None]).sum(2))


def first_guess(X):
    """Before anything is learned: loud, voiced, hissing or quiet is all we know."""
    n = len(X); e, hi, lo, v = X[:, 0], X[:, 14], X[:, 13], X[:, 15] / 2; o = np.zeros((n, len(PH) * 3)); q = lambda a, m, s: -0.5 * ((a - m) / s) ** 2
    for p, i in PI.items():
        b = p
        if p == "sil": s = [q(e, -7, 1.8)] * 3
        elif p in VOWELS: s = [q(e, -0.5, 1.4) + q(v, 0.95, 0.35)] * 3
        elif p in STOPS: s = [q(e, -5, 1.6), q(e, -5, 1.6), q(e, -2.5, 1.8) + q(hi, -1.5, 2)]
        elif p in ("S", "Z", "SH", "ZH", "CH", "JH"): s = [q(hi - lo, 3, 1.5)] * 3
        elif p in NOISY or p == "HH": s = [q(e, -3.2, 1.5) + q(v, 0.3, 0.5)] * 3
        else: s = [q(e, -2, 1.3) + q(v, 0.9, 0.4) + q(hi, -5, 2)] * 3
        o[:, i * 3:i * 3 + 3] = np.stack(s, 1) * 6
    return o


def align(X, said, like, spans=None, slack=0.12):
    """The best path through the words (any of their ways of being said, with a silence allowed between). -> [(word index, sound, stressed, t0, t1, tmid1, tmid2)]"""
    st, pre, seg = [], [], [0]                                      # st: (sound, step, word, stressed, which sound in the line); pre: for each state, the states that may come before it
    def add(ph, w, ends, stress=0):
        r = (3 if ph == "sil" and st else 1) if ph not in VOWELS else 4 if stress else 2; seg[0] += 1                # a vowel is never shorter than 30 ms, a stressed one never under 60
        for k in range(3):
            for c in range(r): st.append((PI[ph], k, w, stress, seg[0])); n = len(st) - 1; pre.append(([n] if c == r - 1 else []) + (list(ends) if n == 0 or st[n - 1][4] != seg[0] else [n - 1]))
        return [len(st) - 1]
    start = set(); ends = add("sil", -1, []); start.add(0); after = list(ends); first_word = True
    for w, ways in enumerate(said):
        new = []
        for va in ways:
            e = after
            for j, p in enumerate(va):
                h = len(st); e2 = add(p.rstrip("1"), w, e, p.endswith("1")); 
                if first_word and j == 0: start.add(h)
                e = e2
            new += e
        sil = add("sil", -1, new); after = new + sil; first_word = False
    N, T = len(st), len(X); K = max(map(len, pre)); P = np.array([(p or [i]) + [(p or [i])[0]] * (K - len(p or [i])) for i, p in enumerate(pre)]); sid = np.array([a[0] * 3 + a[1] for a in st]); B = like[:, sid].copy(); B[:, [i for i, a in enumerate(st) if i and a[0] == PI["sil"] and a[1] == 0 and st[i - 1][4] != a[4]]] -= 18; wd = np.array([a[2] for a in st])
    if spans is not None:
        t = np.arange(T) * HOP / SR
        for w, (a, b) in enumerate(spans):
            far = np.maximum(np.maximum(a - slack - t, t - b - slack), 0); B[:, wd == w] -= (far * 400)[:, None]
    s = np.full(N, -1e18); s[list(start)] = B[0, list(start)]; back = np.zeros((T, N), np.int16); r = np.arange(N)
    for t in range(1, T): c = s[P]; k = c.argmax(1); back[t] = P[r, k]; s = c[r, k] + B[t]
    k = max(after, key=lambda i: s[i]); total = s[k]; path = np.empty(T, int)
    for t in range(T - 1, -1, -1): path[t] = k; k = back[t, k]
    o, i = [], 0
    while i < T:                                                   # gather the steps of each sound
        j = i; base = st[path[i]][4]; cut = [i, i, i, i]
        while j < T and st[path[j]][4] == base: cut[st[path[j]][1] + 1] = j + 1; j += 1
        cut = np.maximum.accumulate(cut); q = st[path[i]]; o.append((q[2], PH[q[0]], bool(q[3]), *cut)); i = j
    return o, total / T, path, sid


def fit(X, lab, K, seed=0):
    """Learn each step's sound from the frames now given to it."""
    S = len(PH) * 3; D = X.shape[1]; mu, var, w = np.zeros((S, K, D)), np.ones((S, K, D)), np.full((S, K), 1e-6); g = X.var(0); rng = np.random.default_rng(seed)
    for s in range(S):
        Y = X[lab == s]; n = len(Y)
        if n < 8: mu[s] = X.mean(0) + (Y.mean(0) - X.mean(0) if n else 0); var[s] = g; w[s, 0] = 1; continue
        k = min(K, max(1, n // 60)); m = Y.mean(0) + rng.normal(0, 0.4, (k, D)) * Y.std(0) if k > 1 else Y.mean(0)[None]; v = np.tile(Y.var(0) + 0.05 * g, (k, 1)); p = np.full(k, 1 / k)
        for _ in range(12 if k > 1 else 1):
            l = np.stack([np.log(p[i]) - 0.5 * (np.log(v[i]) + (Y - m[i]) ** 2 / v[i]).sum(1) for i in range(k)], 1); l = np.exp(l - l.max(1, keepdims=True)); l /= l.sum(1, keepdims=True); c = l.sum(0) + 1e-3; m = (l.T @ Y) / c[:, None]; v = np.maximum(np.stack([(l[:, i:i + 1] * (Y - m[i]) ** 2).sum(0) / c[i] for i in range(k)]), 0.06 * g) + 0.02 * g; p = c / c.sum()
        mu[s, :k], var[s, :k], w[s, :k] = m, v, p
    return Ear(mu, var, w)


def hear(paths):
    """What this Mac's own recogniser hears, remembered between runs."""
    f = OUT / "heard.json"; book = json.loads(f.read_text()) if f.exists() else {}; tag = lambda p: f"{p.name}|{p.stat().st_size}|{int(p.stat().st_mtime)}"; new = [p for p in paths if tag(p) not in book]
    if new:
        got = VO.heard(new)
        for p in new: book[tag(p)] = got.get(str(p), {})
        f.write_text(json.dumps(book))
    return {p: book[tag(p)] for p in paths}


def spans_of(d, want):
    """The recogniser's word times laid on the words we know were said. None when it heard something else."""
    got = [(VO.bare(q["w"]).split(), q["a"], q["b"]) for q in d.get("words", [])]; g = []
    for ws, a, b in got: g += [(w, a + (b - a) * i / len(ws), a + (b - a) * (i + 1) / len(ws)) for i, w in enumerate(ws)]
    w = [VO.bare(x) for x in want]; f = []
    for x in w: f += x.split()
    if [q[0] for q in g] != f or len(f) != len(w): return None
    return [(a, b) for _, a, b in g]


def learn():
    todo = {VO.key(w, t): (w, t) for w, _, p in LINES.values() for t in p if isinstance(t, str) and words(t)}; P = [p for p in sorted(TAKES.glob("*.wav")) if p.stem.split("_")[0] in todo]; H = hear(P); data = []
    for p in P:
        who, t = todo[p.stem.split("_")[0]]; sp = spans_of(H[p], words(t))
        if sp: data.append((who, features(VO.load(p)), [said(w)[0] for w in words(t)], sp))
    print(len(data), "of", len(P), "takes heard word for word,", round(sum(len(d[1]) for d in data) / 200), "s"); X = np.vstack([d[1] for d in data]); who = np.concatenate([[d[0]] * len(d[1]) for d in data]); ear = None
    from concurrent.futures import ThreadPoolExecutor
    for it in range(16):
        K = 1 if it < 5 else 3 if it < 9 else 6; run = lambda d: align(d[1], d[2], (ear.score(d[1]) if ear else first_guess(d[1])), d[3], 0.12)
        with ThreadPoolExecutor(12) as ex: R = list(ex.map(run, data))
        lab = np.concatenate([r[3][r[2]] for r in R]); ear = fit(X, lab, K); print(it, K, round(float(np.mean([r[1] for r in R])), 2), flush=True)
    s = who == "Sam"; own = fit(X[s], lab[s], 4); thin = np.bincount(lab[s], minlength=len(PH) * 3) < 90
    for a in ("mu", "var", "w"): v = np.zeros_like(getattr(ear, a)) + (1 if a == "var" else 1e-6 if a == "w" else 0); u = getattr(own, a); v[:, :4] = u; v[thin] = getattr(ear, a)[thin]; setattr(own, a, v)
    np.savez(OUT / "ear.npz", **{f"{n}_{a}": getattr(e, a) for n, e in (("all", ear), ("Sam", own)) for a in ("mu", "var", "w")})


# ---------------------------------------------------------------- one line at a time
def takes_of(who, t): return sorted(TAKES.glob(VO.key(who, t) + "_*.wav"))


def line(ID):
    """The sound of a line, and its phrases: [(text with directions, from, to)]. The recorded line if there is one, else the best raw takes so far, put together the same way."""
    who, _, parts = LINES[ID]; f = VO.CLEAN / f"{ID}.wav"; ph = [p for p in parts if isinstance(p, str)]; book = json.loads((G / "Slice/voices.json").read_text()).get(ID)
    if f.exists() and book:
        x = VO.load(f); lead = 0.12 if LINES[ID][1] == "radio" else 0; ts = [(w["at"] - lead, w["to"] - lead) for w in book["words"]]; k = iter(ts)
        return x, [(p, *(next(k) if VO.plain(p) else (0, len(x) / SR))) for p in ph], True
    t, bits, out = 0.0, [], []
    for p in parts:
        if not isinstance(p, str): t += p; continue
        T = takes_of(who, p); H = hear(T); x = VO.trim(VO.load(min(T, key=lambda q: VO.judge(q, p, H[q])[0]))); d = " ".join(re.findall(r"\[.*?\]", p)); x = VO.level(x, -20 - (5 if re.search(VO.QUIET, d) else 0) + (3 if "shout" in d else 0)); bits.append((t, x)); out.append((p, t, t + len(x) / SR)); t += len(x) / SR
    y = np.zeros(int(t * SR) + 480, np.float32)
    for a, x in bits: i = int(a * SR); y[i:i + len(x)] += x[:len(y) - i]
    f = OUT / f"clean/{ID}.wav"; VO.write(f, y, "-c:a", "pcm_f32le"); return y, out, False


def tidy(o):
    """A silence too short to be one belongs to the sound next to it: to a stop or a hiss that follows, else to what went before."""
    r = []
    for i, s in enumerate(o):
        if s["p"] == "sil" and 0 < i < len(o) - 1 and s["b"] - s["a"] < 0.13 and o[i - 1]["ph"] == o[i + 1]["ph"]:
            if o[i + 1]["p"] in STOPS | NOISY | {"M", "W"}: o[i + 1]["a"] = s["a"]
            else: r[-1]["b"] = s["b"]
        else: r.append(s)
    return r


def ear_of(who):
    """What was learned, from everybody together: the ear of the first Sam is still in the file, but nobody speaks with his voice now. Nobody in the game ever says "oy": it is put together from its two halves."""
    z = np.load(OUT / "ear.npz"); n = "all"; v = [z[f"{n}_{a}"][:PI["OY"] * 3] for a in ("mu", "var", "w")]; k = [PI["AO"] * 3, PI["AO"] * 3 + 2, PI["IY"] * 3 + 1]; return Ear(*(np.concatenate([a, a[k]]) for a in v))


def sounds(ID):
    """-> sound, phrases, [dict(w, p, a, b, m1, m2, st, ph)] with times in seconds; w is the word's number in its phrase, ph the phrase's."""
    x, phr, final = line(ID); f = VO.CLEAN / f"{ID}.wav" if final else OUT / f"clean/{ID}.wav"; o = []; ear = ear_of(LINES[ID][0])
    sp = None; k = 0                                                                        # the words are known and voices.json has every phrase's place: no recogniser
    for i, (p, a, b) in enumerate(phr):
        w = words(p); i0 = int(a * SR); q = x[i0:int(b * SR) + 1]
        if not w: continue
        own = [(max(u - a, 0), min(v - a, b - a)) for u, v in sp[k:k + len(w)]] if sp else [(0, b - a)] * len(w); k += len(w); X = features(q); r = align(X, [said(v)[0] for v in w], ear.score(X), own, 0.15 if sp else 0.02)[0]
        for wi, s, st, t0, t1, t2, t3 in r: o.append(dict(w=wi, p=s, st=st, ph=i, a=a + t0 * HOP / SR, m1=a + t1 * HOP / SR, m2=a + t2 * HOP / SR, b=a + t3 * HOP / SR))
    return x, phr, tidy(o), final


def sounds_of(f, text, who):
    """The same for any recording of any sentence. Phrases are found by listening: a new direction, or a third of a second of quiet, starts one."""
    x = VO.load(f); bits = [(d, words(t), t) for d, t in re.findall(r"((?:\[[^\]]*\]\s*)*)([^\[]*)", text) if words(t) or d]; W0 = [(w, i) for i, (_, ws, _) in enumerate(bits) for w in ws]; T = len(x) / SR
    if not W0: return x, [(text, 0, T)], [], [], []
    got = []; g = [(w, q["a"] + (q["b"] - q["a"]) * i / n, q["a"] + (q["b"] - q["a"]) * (i + 1) / n) for q in got for ws in [words(q["w"])] for n in [len(ws)] for i, w in enumerate(ws)]; import difflib
    sp = [None] * len(W0)
    for a, b, n in difflib.SequenceMatcher(None, [w for w, _ in W0], [q[0] for q in g], False).get_matching_blocks():
        for k in range(n): sp[a + k] = g[b + k][1:]
    for i in range(len(sp)):                                                                 # a word he misheard lies between the ones he got
        if sp[i] is None: lo = max([q[1] for q in sp[:i] if q] + [0]); hi = min([q[0] for q in sp[i + 1:] if q] + [T]); sp[i] = (min(lo, hi), max(lo, hi)) + (0,)
    ways = [said(w) for w, _ in W0]; X = features(x); r = align(X, [q[0] for q in ways], ear_of(who).score(X), None)[0]; o = []; phr = []; n = -1; cur = None; end = -9
    for wi, s, st, *t in r:
        t = [q * HOP / SR for q in t]
        if s == "sil": o.append(dict(w=-1, p=s, st=st, ph=max(n, 0), a=t[0], m1=t[1], m2=t[2], b=t[3])); continue
        if W0[wi][1] != cur or (t[0] - end > 0.33 and (not o or o[-1].get("w") != wi)): cur = W0[wi][1]; n += 1; phr.append([bits[cur][0], t[0], t[3], W0[wi][1], wi, wi])
        phr[-1][2], phr[-1][5], end = t[3], wi, t[3]; o.append(dict(w=wi, p=s, st=st, ph=n, a=t[0], m1=t[1], m2=t[2], b=t[3]))
    last = {q[3]: i for i, q in enumerate(phr)}; out = [(f"{d} " + " ".join(w for w, _ in W0[i:j + 1]) + ("?" if last[b] == k and bits[b][2].strip().endswith("?") else "."), a, e) for k, (d, a, e, b, i, j) in enumerate(phr)]
    return x, out, tidy(o), sorted({w for (w, _), q in zip(W0, ways) if q[1]}), [w for w, _ in W0]


def look(ID, k=None):
    """The spectrogram with every sound marked."""
    from PIL import Image, ImageDraw, ImageFont
    x, phr, o, _ = sounds(ID); S = 10 * np.log10(frames(signal.lfilter([1, -0.95], 1, x), 384, 1536)[:, :256] + 1e-9); S = np.clip((S - S.max() + 62) / 62, 0, 1); px = 3; im = Image.fromarray((255 - S.T[::-1] * 255).astype(np.uint8)).resize((len(S) * px, 512), Image.BICUBIC).convert("RGB"); P = Image.new("RGB", (im.width, 580), "white"); P.paste(im, (0, 68)); d = ImageDraw.Draw(P); F = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 17)
    for s in o:
        a = s["a"] * SR / HOP * px; d.line([(a, 24), (a, 580)], fill=(220, 40, 40) if s["p"] in "MBPFV" else (60, 120, 230), width=1)
        for q in ("m1", "m2"): b = s[q] * SR / HOP * px; d.line([(b, 50), (b, 66)], fill=(150, 150, 150))
        d.text((a + 2, 26), s["p"] + ("'" if s["st"] else ""), fill=(0, 0, 0), font=F)
    for i in range(int(len(x) / SR * 10) + 1): d.line([(i * 60, 0), (i * 60, 8 if i % 10 else 16)], fill=(0, 0, 0))
    (OUT / "look").mkdir(exist_ok=True); P.save(OUT / f"look/{ID}.png"); return P


# ---------------------------------------------------------------- from sounds to a mouth
FPS, FINE = 60, 240; LEAD, TAIL = 0.5, 1.0             # a track starts half a second before the sound (the breath, the first shape) and ends a second after it
PAIR = "browDown browInnerUp browOuterUp cheekRaiser cheekSquint eyeBlink eyeLookDown eyeLookIn eyeLookOut eyeLookUp eyeSquint eyeWide mouthDimple mouthFrown mouthLowerDown mouthPress mouthSmile mouthStretch mouthUpperUp noseSneer".split()
ONE = "jawOpen jawForward jawLeft jawRight mouthClose mouthFunnel mouthPucker mouthLeft mouthRight mouthRollLower mouthRollUpper mouthShrugLower mouthShrugUpper tongueUp tongueOut swallow".split()
MORE = "headYaw headPitch headRoll meet breath".split()                    # degrees (to his left, up, onto his left shoulder), how much he looks at Jules 0..1, the chest 0..1
CH = [f"{p}_{q}" for p in PAIR for q in "LR"] + ONE + MORE; CI = {c: i for i, c in enumerate(CH)}
# what each shape does to the opening between the lips on this face, mm at full strength (measured on sam_kit): needed to know how much closes it
GAP = dict(jawOpen=32.8, mouthFunnel=13.7, mouthPucker=-0.5, mouthLowerDown=6.8, mouthUpperUp=7.1, mouthRollLower=-3.7, mouthRollUpper=1.8, mouthPress=-2.5, mouthShrugLower=-6.9, mouthShrugUpper=5.3, mouthClose=-38.9); REST = 0.86

# what each sound asks for: (value, how much it insists). Vowels that move have a second half after "/". What is not named is let be.
#        jaw            lips forward    lips in a ring  spread          upper lip up    lower lip down
ASK = """
AA  .23 1      0 .5      .08 .4    .05 .3    .08 .4    .20 .5
AE  .21 1      0 .6      0 .5      .50 .5    .22 .5    .32 .6
AH  .135 .7    0 .15     .04 .1    .10 .15   .08 .3    .16 .4
AO  .18 1      .18 .8    .42 .9    0 .6      .06 .4    .14 .4
AW  .22 1      0 .5      .10 .5    .15 .4    .12 .4    .26 .5  / .085 .8   .55 .8   .20 .7   0 .6    0 .4   0 .4
AY  .23 1      0 .5      .05 .4    .15 .4    .12 .4    .26 .5  / .085 .8   0 .4     0 .4     .60 .7  .12 .4 .22 .4
EH  .165 1     0 .5      0 .4      .35 .5    .18 .5    .28 .5
ER  .095 .8    .28 .5    .24 .5    0 .4      .10 .4    .16 .4
EY  .145 1     0 .5      0 .4      .50 .6    .16 .5    .28 .5  / .075 .8   0 .5     0 .5     .85 .8  .14 .4 .24 .4
IH  .10 .8     0 .3      0 .3      .40 .5    .12 .4    .22 .4
IY  .075 .9    0 .7      0 .6      1 1       .15 .5    .25 .5
OW  .16 1      .32 .8    .38 .9    0 .7      .04 .4    .10 .4  / .075 .8   .72 1    .22 .8   0 .7    0 .4   0 .4
OY  .18 1      .20 .8    .42 .9    0 .6      .06 .4    .14 .4  / .080 .8   0 .5     0 .5     .75 .8  .14 .4 .24 .4
UH  .10 .8     .38 .7    .24 .6    0 .4      .06 .4    .12 .4
UW  .055 .9    .85 1.4   .16 .9    0 .7      0 .4      0 .4
B   .07 .15    0 .03     0 .15     0 .03     0 .5      0 .5
CH  .05 1      .24 .7    .44 .8    0 .3      .11 .5    .16 .5
D   .075 .5    0 .03     0 .03     .15 .04   .10 .2    .16 .2
DH  .10 .6     0 .04     0 .05     .10 .04   .12 .4    .20 .4
DX  .09 .3     0 .02     0 .02     .15 .02   .08 .1    .14 .1
F   .060 1.2   0 .1      0 .35     .10 .1    .22 .9    0 .7
G   .10 .25    0 .02     0 .02     .15 .02   .06 .1    .12 .1
HH  .12 .05    0 .01     0 .01     .10 .01   .06 .05   .12 .05
JH  .05 1      .24 .7    .44 .8    0 .3      .11 .5    .16 .5
K   .10 .25    0 .02     0 .02     .15 .02   .06 .1    .12 .1
L   .12 .5     0 .04     0 .05     .10 .04   .12 .3    .18 .3
M   .055 .15   0 .03     0 .15     0 .03     0 .5      0 .5
N   .085 .5    0 .03     0 .03     .15 .04   .10 .2    .16 .2
NG  .09 .3     0 .02     0 .02     .15 .02   .06 .1    .12 .1
P   .07 .15    0 .03     0 .15     0 .03     0 .5      0 .5
R   .075 .6    .30 .45   .24 .45   0 .15     .08 .3    .14 .3
S   .035 1.4   0 .06     0 .08     .28 .25   .20 .7    .32 .7
SH  .045 1.4   .24 .8    .46 .9    0 .4      .11 .6    .16 .6
T   .065 .6    0 .03     0 .03     .15 .05   .12 .25   .18 .25
TH  .10 1      0 .06     0 .08     .10 .08   .14 .5    .22 .5
V   .060 1.2   0 .1      0 .35     .10 .1    .20 .9    0 .7
W   .045 1.2   .95 2.6   .10 1.2    0 .7      0 .5      0 .5
Y   .07 .7     0 .3      0 .3      .80 .6    .12 .4    .22 .4
Z   .035 1.4   0 .06     0 .08     .28 .25   .20 .7    .32 .7
ZH  .045 1.4   .24 .8    .44 .9    0 .4      .11 .6    .16 .6
"""
SHAPE = {}; MORE_ = (1.22, 1.0, 1.0, 1.0, 1.45, 1.35)            # measured by eye on his face, over the whole table
for l in ASK.strip().splitlines(): k, r = l.split(None, 1); SHAPE[k] = [np.array(q.split(), float).reshape(6, 2) for q in r.split("/")]
SLOW = (0.030, 0.042, 0.042, 0.045, 0.032, 0.032)      # how heavy each part is, seconds: a jaw is quick, a cheek is not


def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def settle(want, sure, tau):
    """The least hurried movement that still gets where it must: small acceleration against being on time. Looking ahead comes free, as it does in a mouth."""
    n = len(want); k = (tau * FINE) ** 4; d = np.array([1.0, -2.0, 1.0]); B = np.zeros((3, n)); w = np.maximum(sure, 1e-4)
    B[2] = w + k * (np.r_[1, 5, np.full(n - 4, 6), 5, 1]); B[1, 1:] = -k * np.r_[2, np.full(n - 3, 4), 2]; B[0, 2:] = k; return solveh_banded(B, w * want)


def bump(t, at, up, hold, down): return ease((t - at) / up) * ease(1 - (t - at - up - hold) / down)
def drift(t, seed, per=(2.3, 3.7, 6.1, 9.7), loop=None):
    """Slow wandering, about -1..1. With loop it meets its own beginning."""
    g = np.random.default_rng(seed); o = 0
    for i, p in enumerate(per):
        if loop: p = loop / max(1, round(loop / p))
        o = o + g.normal(0, 1) * np.sin(2 * np.pi * t / p + g.uniform(0, 6.28)) * (p / per[-1]) ** 0.35
    return o / 1.6


def tone(x):
    """Loudness in dB and pitch in half tones about the middle, on the 5 ms grid."""
    e = 10 * np.log10(frames(x, 960, 1024)[:, 3:110].sum(1) + 1e-9); f, v = pitch(x); ok = (v > 0.55) & (f > 0); m = np.median(f[ok]) if ok.sum() > 8 else 120; st = np.where(ok, 12 * np.log2(np.maximum(f, 40) / m), np.nan); i = np.arange(len(st)); g = ~np.isnan(st) & (np.abs(np.nan_to_num(st, nan=99)) < 11); st = np.interp(i, i[g], st[g]) if g.sum() > 3 else np.zeros(len(st)); return e, signal.savgol_filter(st, 15, 1) if len(st) > 15 else st, v


def mouth_of(o, t, e, act):
    """Six slow parts, the closures, the bitten lip, the tongue. act(time) -> how big this person is speaking."""
    n = len(t); W_ = np.zeros((6, n)); T_ = np.zeros((6, n)); shut, bite, up, out = [np.zeros(n) for _ in range(4)]; ws = [np.full(n, 0.02) for _ in range(4)]
    def put(a, b, k, row, amp, p):
        i = np.where((t >= a) & (t < b))[0]
        if len(i) == 0: i = np.array([np.argmin(abs(t - (a + b) / 2))])
        u = (t[i] - a) / max(b - a, 1e-3); w = 0.25 + 0.75 * ease(np.minimum(u, 1 - u) / 0.3)
        for c in range(6): v = row[c, 0] * MORE_[c] * (amp if (c == 0 or c > 3) and p in VOWELS else 0.5 + 0.5 * amp); q = row[c, 1] * w * k; T_[c, i] = v; W_[c, i] = q
    def hold(ch, wt, a, b, v, k=6.0): i = (t >= a) & (t <= b); ch[i] = v; wt[i] = k; j = np.argmin(abs(t - (a + b) / 2)); ch[j] = v; wt[j] = k
    for j, s in enumerate(o):
        p, a, b = s["p"], s["a"], s["b"]; amp = act((a + b) / 2)
        if p == "sil": continue
        big = amp if p in VOWELS else 0.6 + 0.4 * min(amp, 1); big *= 1.12 if s["st"] else 0.86 if p in VOWELS and p not in ("AW", "AY", "OW") else 1; k = min(1.0, 0.45 + (b - a) / 0.16)       # a quick vowel does not get all the way
        r = SHAPE[p]
        if len(r) == 1: put(a, b, k, r[0], big, p)
        else: c = a + (b - a) * 0.52; put(a, c, k, r[0], big, p); put(c, b, k, r[1], big, p)
        for ch, wt in ((shut, ws[0]), (bite, ws[1])): hold(ch, wt, a, b, 0, 0.5 if p in VOWELS else 0.12)
        if p in "MBP": z = b if p == "M" else max(s["m2"], a + 0.035); hold(shut, ws[0], a + 0.004, z - 0.004, 1, 9)
        if p in "FV": hold(bite, ws[1], a + 0.008, b - 0.008, 1 if p == "F" else 0.9, 6)
        if p in ("L", "T", "D", "N", "DX"): hold(up, ws[2], a, b if p in "LN" else s["m2"], 1 if s["st"] or p in "LN" else 0.9, 4)
        elif p in ("S", "Z", "CH", "JH", "SH"): hold(up, ws[2], a, b, 0.45, 2)
        elif p in ("TH", "DH"): hold(out, ws[3], a, b, 0.9 if p == "TH" else 0.6, 4)
        elif p in VOWELS: hold(up, ws[2], a, b, 0, 1); hold(out, ws[3], a, b, 0, 1)
    return T_, W_, shut, bite, up, out, ws


# ---------------------------------------------------------------- acting: what the direction in the script does to a face
FEEL = dict(
    sad="hollow breaking crushed lost bleak raw weak ashamed shame awful barely cracking trailing sad horror catching final small caught sorry resisting exposed clinging quieter",
    fear="frightened horrified panicked startled begging pleading flinching sharp shaking gasp struggling stunned shaky breathing",
    hard="defensive stung cold bitter tense tight clipped firm closing short sick certain",
    warm="warmer warm fond amused laugh smiling smile playful delighted dry wry kind gentle relaxing laughing pleased tender gently casual polite",
    still="flat level careful technical holding embarrassed quiet low plain steady voiced explaining avoid surely shame hollow stunned silence",
    tired="tired exhausted weary dazed vague shivering exhale exhausting long",
    think="thinking puzzled counting remembering listening confused hesitant slowly slow realising thrown working uneasy wary reluctant honest catching out")
AWAY = "window|away|not looking|ashamed|embarrassed|avoid|city|shame|remembering|counting|thinking|hollow|vague|lost|tired|barely|raw|hesitant|trailing|resisting|flat"; AT = "pleading|begging|stung|thrown|kind|gently|gentle|slow|horrified|wary|final|honest|firm|too quick|exposed|quick|warm|dry"; SMALL = r"whisper|barely|inaudible|mumbl|breath|very quiet|very soft|under the"
def feel(d):
    d = d.lower(); w = set(re.findall(r"[a-z]+", d)); return {k: min(1.0, 0.75 * len(w & set(v.split())) ** 0.6) if w & set(v.split()) else 0.0 for k, v in FEEL.items()}
# what a feeling looks like, at its full strength. Small: the camera is seventy centimetres away.
LOOKS = dict(
    sad=dict(browInnerUp=0.50, browDown=0.14, eyeBlink=0.13, eyeSquint=0.08, mouthFrown=0.13, mouthShrugLower=0.05, headPitch=-1.8),
    fear=dict(browInnerUp=0.42, browOuterUp=0.14, eyeWide=0.26, mouthStretch=0.10, noseSneer=0.03, headPitch=0.6),
    hard=dict(browDown=0.36, eyeSquint=0.20, mouthPress=0.10, noseSneer=0.05, mouthFrown=0.05, headPitch=-0.8),
    warm=dict(cheekRaiser=0.20, cheekSquint=0.18, mouthSmile=0.17, eyeSquint=0.14, browOuterUp=0.08, browInnerUp=0.06, headRoll=1.2),
    still=dict(eyeSquint=0.05, mouthPress=0.04),
    tired=dict(eyeBlink=0.20, browInnerUp=0.10, mouthFrown=0.05, headPitch=-1.2),
    think=dict(browDown=0.20, eyeSquint=0.15, browInnerUp=0.05, mouthPress=0.05, headRoll=-0.8))


class Face:
    """Everything a face does, on a fine clock."""
    def __init__(s, t, seed): s.t = t; s.c = {c: np.zeros(len(t)) for c in CH}; s.g = np.random.default_rng(seed); s.seed = seed; s.blinks = []
    def add(s, name, v, lean=0.0):
        """lean > 0: stronger on his left."""
        if name in CI: s.c[name] += v
        else: s.c[name + "_L"] += v * (1 + lean); s.c[name + "_R"] += v * (1 - lean)
    def blink(s, at, size=1.0, slow=1.0):
        if any(abs(at - b) < 0.45 for b in s.blinks) or at < s.t[0] + 0.05 or at > s.t[-1] - 0.35: return
        s.blinks.append(at); t = s.t - at; g = s.g.uniform(0.9, 1.15) * slow; d, h, u = 0.075 * g, 0.025 * g, 0.19 * g
        v = np.where(t < d + h, ease(t / d), (1 - ease((t - d - h) / u)) ** 1.35) * (t > 0); s.lid = np.maximum(getattr(s, "lid", 0 * t), v * size)
    def gaze(s, stops, loop=False):
        """stops: (time, yaw, pitch, meet) - eyes jump, they do not slide."""
        yaw, pit, meet = [np.zeros(len(s.t)) for _ in range(3)]; last = stops[-1] if loop else stops[0]; yaw += last[1]; pit += last[2]; meet += last[3]
        for at, y, p, m in stops:
            size = np.hypot(y - last[1], p - last[2]) + 30 * abs(m - last[3]); k = ease((s.t - at) / (0.022 + 0.0022 * size)); yaw += (y - last[1]) * k; pit += (p - last[2]) * k; meet += (m - last[3]) * k; last = (at, y, p, m)
        s.yaw, s.pit = yaw, pit; s.c["meet"] += meet
        s.c["eyeLookOut_L"] += np.maximum(yaw, 0) / 34; s.c["eyeLookIn_R"] += np.maximum(yaw, 0) / 34; s.c["eyeLookIn_L"] += np.maximum(-yaw, 0) / 34; s.c["eyeLookOut_R"] += np.maximum(-yaw, 0) / 34; s.add("eyeLookUp", np.maximum(pit, 0) / 27); s.add("eyeLookDown", np.maximum(-pit, 0) / 30)
    def done(s, loop=None):
        """Left and right are never quite the same, lids meet, nothing leaves its range."""
        t = s.t; c = s.c
        for k, p in enumerate(PAIR):
            if p.startswith("eye") and p not in ("eyeSquint",): continue
            j = 0.05 * drift(t, s.seed * 31 + k, (3.1, 5.3, 8.9), loop) + {"mouthSmile": 0.13, "mouthUpperUp": 0.07, "mouthLowerDown": -0.06, "mouthFrown": -0.10, "browOuterUp": 0.12, "browInnerUp": 0.05, "browDown": -0.08, "eyeSquint": 0.05, "mouthStretch": 0.05, "mouthPress": -0.08}.get(p, 0); c[p + "_L"] = c[p + "_L"] * (1 + j); c[p + "_R"] = c[p + "_R"] * (1 - j)
        lid = getattr(s, "lid", np.zeros(len(t)))
        for q, late in (("L", 0), ("R", 1)):
            l = np.roll(lid, late); b = c["eyeBlink_" + q]; c["eyeBlink_" + q] = b + (1 - b) * l; c["eyeWide_" + q] *= 1 - l; c["eyeSquint_" + q] += 0.10 * l; c["browDown_" + q] += 0.02 * l; c["eyeLookDown_" + q] *= 1 - 0.5 * l
        A_ = np.stack([c[n] for n in CH], 1); k = [CI[n] for n in CH if n not in MORE]; A_[:, k] = np.clip(A_[:, k], 0, 1); A_[:, CI["meet"]] = np.clip(A_[:, CI["meet"]], 0, 1); return A_


def shut_lips(c, shut, bite):
    """mouthClose is worked out, not guessed: just enough to bring the lips together over wherever the jaw is."""
    two = lambda n: (c[n + "_L"] + c[n + "_R"]) / 2; shut = np.clip(shut, 0, 1); bite = np.clip(bite, 0, 1); c["mouthFunnel"] *= 1 - 0.75 * shut
    for q in "LR": c["mouthUpperUp_" + q] *= 1 - shut; c["mouthLowerDown_" + q] *= (1 - shut) * (1 - bite)
    F_ = bite * (1 - shut); c["mouthRollLower"] += 0.24 * shut + 0.50 * F_; c["mouthRollUpper"] += 0.20 * shut; [c.__setitem__("mouthPress_" + q, c["mouthPress_" + q] + 0.30 * shut ** 2) for q in "LR"]
    gap = REST + sum(k * (two(n) if n in PAIR else c[n]) for n, k in GAP.items() if n != "mouthClose"); c["mouthClose"] += np.maximum(shut * (gap + 0.15), bite * np.maximum(gap - 3.6, 0) * 0.8) / 38.9; c["mouthClose"] = np.clip(c["mouthClose"], 0, None); return gap - 38.9 * c["mouthClose"]


REF = {}
def loud(e, o):
    v = [np.percentile(e[int(s["a"] * 200):int(s["b"] * 200) + 1], 70) for s in o if s["p"] in VOWELS and s["st"]]; return float(np.median(v)) if v else None


def act_line(ID): x, phr, o, _ = sounds(ID); return act(x, phr, o, LINES[ID][0], sum(map(ord, ID)) * 7 + 3)


def act(x, phr, o, who, seed):
    e, st, vo = tone(x); long = len(x) / SR; t = np.arange(int((LEAD + long + TAIL) * FINE)) / FINE - LEAD; F = Face(t, seed); g = F.g; c = F.c; te = np.arange(len(e)) * HOP / SR
    D = [" ".join(re.findall(r"\[(.*?)\]", p)) for p, _, _ in phr]
    for i in range(1, len(D)):
        if not D[i]: D[i] = D[i - 1]                                                      # a direction holds until the next one
    P = []                                                                              # phrases by when they are really spoken
    for i, (p, a, b) in enumerate(phr):
        q = [s for s in o if s["ph"] == i and s["p"] != "sil"]; P.append(dict(a=q[0]["a"] if q else a, b=q[-1]["b"] if q else b, d=D[i], feel=feel(D[i]), text=re.sub(r"\[.*?\]", "", p).strip(), q=q))
    ref = REF.get(who, loud(e, o) or -20); lv = np.interp(t, te, signal.savgol_filter(e, 31, 1) if len(e) > 31 else e); size = np.clip(1.0 + (lv - ref) / 30, 0.68, 1.2); small = np.zeros(len(t)) + 1
    for p in P: small = np.where(t >= p["a"] - 0.15, 0.80 if re.search(SMALL, p["d"]) else 0.93 if p["feel"]["still"] > 0.3 else 1.0, small)
    amp = lambda at: float(np.interp(at, t, size * small))
    # --- the mouth
    T_, W_, shut, bite, up, out, ws = mouth_of(o, t, e, amp); idle = np.ones(len(t))
    for p in P: idle *= ~((t > p["a"] - 0.03) & (t < p["b"] + 0.03))
    speak = [(p["a"], p["b"]) for p in P]; rest = np.full(len(t), 0.012)                        # between phrases: parted a moment, then closing; open for a breath before the next
    for i, (a, b) in enumerate(speak):
        after = speak[i + 1][0] if i + 1 < len(speak) else long + TAIL; gapt = after - b; u = t - b; k = (u > 0) & (t < after); rest = np.where(k, 0.045 - 0.043 * ease((u - 0.10) / 0.35), rest)
        if gapt > 0.30 or i == 0: pass
    for i, (a, b) in enumerate(speak):
        room = a - (speak[i - 1][1] if i else -LEAD); k = min(1.0, room / 0.45); at = a - 0.36 * k - 0.05; deep = (0.055 if small[np.argmin(abs(t - a))] > 0.8 else 0.035) * k; rest = rest + deep * bump(t, at, 0.18 * k + 0.02, 0.10 * k, 0.14); br = bump(t, at, 0.26 * k + 0.02, 0.05, max(0.6, b - a + 0.3)); c["breath"] += br * (0.35 + 0.5 * k); F.add("noseSneer", 0.05 * bump(t, at, 0.16, 0.05, 0.2) * k)
    sil = idle.astype(bool); T_[0, sil] = rest[sil]; W_[0, sil] = 0.35; W_[1:, sil] = np.maximum(W_[1:, sil], 0.12); ws[0][sil] = 0.4; ws[1][sil] = 0.4
    M = [settle(T_[i], W_[i], SLOW[i]) for i in range(6)]; shut, bite, up, out = [settle(v, w, tau) for v, w, tau in zip((shut, bite, up, out), ws, (0.014, 0.016, 0.018, 0.018))]
    parted = (0.10 + 0.05 * drift(t, seed + 5)) * idle; quiet = signal.sosfiltfilt(signal.butter(2, 5, fs=FINE, output="sos"), idle)
    c["jawOpen"] += np.clip(M[0], 0, None); c["mouthPucker"] += np.clip(M[1], 0, None); c["mouthFunnel"] += np.clip(M[2], 0, None); sp = np.clip(M[3], 0, 1.2); F.add("mouthStretch", 0.30 * sp); F.add("mouthSmile", 0.20 * sp); F.add("mouthDimple", 0.10 * sp); F.add("mouthUpperUp", np.clip(M[4], 0, None)); F.add("mouthLowerDown", np.clip(M[5], 0, None)); c["tongueUp"] += np.clip(up, 0, 1); c["tongueOut"] += np.clip(out, 0, 1)
    # --- the feeling, which comes a little before the words and stays after them
    now = {k: np.zeros(len(t)) for k in LOOKS}; edge = [-9] + [p["a"] - min(0.35, (p["a"] - P[i]["b"]) * 0.6 if i < len(P) else 0.35) for i, p in enumerate(P[1:])] + [99]
    for i, p in enumerate(P):
        w = ease((t - edge[i]) / 0.42) * (1 - ease((t - edge[i + 1]) / 0.42))
        for k, v in p["feel"].items(): now[k] += v * w
    for k, w in now.items():
        for sh, v in LOOKS[k].items(): F.add(sh, v * w * (1 + 0.18 * drift(t, seed + len(k) * 13 + len(sh))))
    held = np.clip(now["still"], 0, 1); upset = np.clip(now["sad"] + now["fear"], 0, 1)
    # --- stress: the head goes first, by about a tenth of a second
    V = [s for s in o if s["p"] in VOWELS and s["st"]]; E_ = np.array([np.interp((s["a"] + s["b"]) / 2, te, e) for s in V]); Q = np.array([np.interp((s["a"] + s["b"]) / 2, te, st) for s in V]); strong = np.clip((E_ - E_.mean()) / 7 + (Q - Q.mean()) / 5 + 0.35, 0, 1.5) if len(V) else []
    lastn = -9
    for s, k, q in zip(V, strong, Q):
        if k < 0.35 or s["a"] - lastn < 0.32: continue
        lastn = s["a"]; h = float(np.interp(s["a"], t, 1 - 0.6 * held)); at = s["a"] - 0.12; F.add("headPitch", -1.7 * k * h * bump(t, at, 0.17, 0.02, 0.34)); F.add("headYaw", g.normal(0, 0.7) * k * h * bump(t, at, 0.2, 0.1, 0.5)); b = 0.13 * k * h * bump(t, at, 0.15, 0.05, 0.38); F.add("browInnerUp", b * 0.9); F.add("browOuterUp", b * (1.0 if q > Q.mean() else 0.4)); F.add("cheekRaiser", 0.05 * k * bump(t, at, 0.14, 0.05, 0.25))
    for p in P:
        if p["text"].endswith("?"): b = bump(t, p["b"] - 0.35, 0.3, 0.35, 0.6); F.add("browInnerUp", 0.16 * b); F.add("browOuterUp", 0.12 * b); F.add("headPitch", 0.9 * b); F.add("headRoll", 1.1 * b)
    # --- the head is never quite still, unless he is holding on to something
    free = 1 - 0.62 * held
    for k, (n, d) in enumerate((("headYaw", 1.0), ("headPitch", 0.75), ("headRoll", 0.65))): F.add(n, d * drift(t, seed + 40 + k) * free)
    if upset.max() > 0.3: F.add("headPitch", 0.10 * np.sin(2 * np.pi * 5.7 * t + 1) * upset * now["fear"]); F.add("mouthShrugLower", 0.025 * (1 + np.sin(2 * np.pi * 6.3 * t)) * now["sad"] * quiet)          # a chin that will not quite hold
    pose = np.zeros((3, len(t))); goal = np.zeros(3)
    for p in P: new = g.normal(0, 1, 3) * (1.5, 0.9, 1.1) * (1 - 0.5 * p["feel"]["still"]); pose += np.outer(new - goal, ease((t - p["a"] + 0.25) / 0.75)); goal = new
    for i, n in enumerate(("headYaw", "headPitch", "headRoll")): F.add(n, pose[i])
    # --- where he looks: away while he finds it, at her when it lands
    stops = [(-LEAD - 0.1, 0.0, -2.0, 0.0)]
    for i, p in enumerate(P):
        away = bool(re.search(AWAY, p["d"].lower())); at_ = bool(re.search(AT, p["d"].lower())); k = p["feel"]; far = "window" in p["d"] or "city" in p["d"]; d = (g.uniform(2, 7) if not far else 16, g.uniform(-9, -4) if k["sad"] or k["still"] else g.uniform(-3, 3)); m = 0.0 if away else 1.0 if at_ else 0.5 if g.random() < 0.5 else 0.0
        if m == 0.5: m = 1.0
        stops.append((p["a"] - 0.22, 0 if m else d[0], 0 if m else d[1], m))
        if p["text"].endswith("?") or (i == len(P) - 1 and not far and "barely" not in p["d"]): stops.append((max(p["a"] + 0.1, p["b"] - 0.30), 0, 0, 1.0))
        elif p["b"] - p["a"] > 1.6 and not k["still"] > 0.6: h = p["a"] + (p["b"] - p["a"]) * g.uniform(0.4, 0.6); stops.append((h, *((g.uniform(3, 8), g.uniform(-6, 1), 0.0) if m else (0, 0, 1.0))))
    stops.append((long + 0.75, g.uniform(-1, 5), g.uniform(-7, -3), 0.0)); big_ = [s[0] for a, s in zip(stops, stops[1:]) if abs(a[3] - s[3]) > 0.5 or abs(a[1] - s[1]) > 7]; full = []
    for s_, n_ in zip(stops, stops[1:] + [(t[-1], 0, 0, 0)]):                               # small darts while he looks at one thing
        full.append(s_); u = s_[0] + g.uniform(0.35, 0.8)
        while u < n_[0] - 0.2: full.append((u, s_[1] + g.normal(0, 0.9), s_[2] + g.normal(0, 0.6), s_[3])); u += g.uniform(0.35, 1.1)
    F.gaze(full)
    # --- blinks: with the larger looks, at the ends of phrases, and more of them when it hurts
    for b in big_: g.random() < 0.7 and F.blink(b - 0.02, g.uniform(0.92, 1.0))
    for p in P: g.random() < 0.65 * (1 - 0.6 * p["feel"]["still"]) and F.blink(p["b"] + g.uniform(-0.05, 0.12))
    u = t[0] + g.uniform(0.5, 2.5)
    while u < t[-1] - 0.4: k = float(np.interp(u, t, upset)); F.blink(u, g.uniform(0.85, 1.0)); u += g.exponential(3.2 - 1.6 * k) + 0.7 + 2.0 * float(np.interp(u, t, held))
    # --- long silences: lips press, or he swallows
    did = None
    for (a, b), (a2, b2) in zip(speak, speak[1:] + [(long + TAIL + 0.4, 0)]):                # no pause is filled the way the last one was
        if a2 - b < 0.62: continue
        tight = float(np.interp(b + 0.2, t, np.clip(now["still"] + now["hard"] + now["sad"], 0, 1))); m = b + g.uniform(0.12, 0.26); room = a2 - m - 0.42; does = g.choice([q for q in ("press", "swallow", "part") if q != did and (q != "swallow" or (a2 - b > 0.75 and tight > 0.3))])
        if does == "press": k = (0.20 + 0.22 * tight) * g.uniform(0.7, 1.1); w = bump(t, m, 0.18, max(0.04, min(room - 0.36, 0.45)), 0.18) * (room > 0.25); F.add("mouthPress", k * w, g.uniform(-0.25, 0.25)); c["mouthRollLower"] += 0.35 * k * w; c["mouthRollUpper"] += 0.25 * k * w; shut = np.maximum(shut, w)
        elif does == "swallow": w = bump(t, m, 0.20, 0.06, 0.26); c["swallow"] += w; F.add("headPitch", 0.5 * w); c["tongueUp"] += 0.5 * w; F.add("mouthPress", 0.10 * w); shut = np.maximum(shut, w)
        else: w = bump(t, m, 0.2, max(0.1, room), 0.25); c["jawOpen"] += 0.018 * w; F.add("mouthShrugLower", 0.05 * tight * w)          # lips a little apart, the next thing not said yet
        did = does
    if not o:                                                                           # a breath and nothing else
        w = bump(t, 0.02, 0.45, 0.15, 0.5) + 0.6 * bump(t, 0.95, 0.25, 0.05, 0.4); c["jawOpen"] += 0.075 * w; F.add("noseSneer", 0.08 * w); c["breath"] = np.clip(w, 0, 1); shut = 0 * t
    c["mouthLeft"] += np.clip(0.035 * drift(t, seed + 70) + 0.02, 0, 1) * 1.0; c["jawLeft"] += np.clip(0.05 * drift(t, seed + 71), 0, 1); c["jawRight"] += np.clip(-0.05 * drift(t, seed + 71), 0, 1); c["breath"] = np.clip(c["breath"], 0, 1); gap = shut_lips(c, shut, bite); return t, F.done(), o, P, gap, x


def idle(T=24.0):
    """He listens. It ends as it began."""
    t = np.arange(int(3 * T * FINE)) / FINE; F = Face(t, 77); g = np.random.default_rng(12); c = F.c; loop = T; tile = lambda f: sum(f(t - k * T) for k in range(-1, 4))
    for k, (n, d) in enumerate((("headYaw", 1.1), ("headPitch", 0.7), ("headRoll", 0.7))): F.add(n, d * drift(t, 300 + k, (3.0, 4.8, 8.0, 12.0), loop))
    c["breath"] += 0.32 * (0.5 - 0.5 * np.cos(2 * np.pi * t / (T / 6))) ** 1.3; F.add("headPitch", 0.22 * np.sin(2 * np.pi * t / (T / 6) - 0.8)); F.add("noseSneer", 0.02 * (0.5 - 0.5 * np.cos(2 * np.pi * t / (T / 6))))
    F.add("browInnerUp", 0.13 + 0.05 * drift(t, 310, (6, 8, 12), loop)); F.add("browDown", 0.05 + 0.03 * drift(t, 311, (6, 8, 12), loop)); F.add("eyeBlink", 0.09); F.add("mouthFrown", 0.05); c["jawOpen"] += 0.012
    F.add("browInnerUp", tile(lambda u: 0.14 * bump(u, 7.2, 0.35, 0.9, 0.9))); F.add("browDown", tile(lambda u: 0.16 * bump(u, 14.6, 0.4, 1.6, 1.0))); F.add("eyeSquint", tile(lambda u: 0.12 * bump(u, 14.6, 0.4, 1.6, 1.0)))
    press = tile(lambda u: bump(u, 10.4, 0.22, 0.55, 0.35)); F.add("mouthPress", 0.42 * press); c["mouthRollLower"] += 0.22 * press; c["mouthRollUpper"] += 0.15 * press
    sw = tile(lambda u: bump(u, 18.7, 0.24, 0.08, 0.30)); c["swallow"] += sw; F.add("mouthPress", 0.22 * sw); F.add("headPitch", 0.7 * sw); part = tile(lambda u: bump(u, 3.0, 0.4, 0.5, 0.5) + 0.8 * bump(u, 21.4, 0.4, 0.4, 0.5)); c["jawOpen"] += 0.035 * part
    look_ = [(0.6, 2, -4, 0), (4.3, 0, 0, 1), (6.4, 3, -8, 0), (9.0, 9, -1, 0), (12.1, 0, 0, 1), (13.0, 1, 1, 1), (14.4, -2, -9, 0), (17.9, 5, -3, 0), (20.6, 0, 0, 1), (22.8, 4, -6, 0)]; full = []
    for s_, n_ in zip(look_, look_[1:] + [(T + 0.6,)]):
        full.append(s_); u = s_[0] + g.uniform(0.4, 0.9)
        while u < n_[0] - 0.25: full.append((u, s_[1] + g.normal(0, 0.8), s_[2] + g.normal(0, 0.5), s_[3])); u += g.uniform(0.4, 1.3)
    F.gaze([(u + k * T, *r) for k in range(3) for u, *r in full], True)
    for k in range(3):
        F.g = np.random.default_rng(5)
        for b, z in ((0.62, 1), (4.25, 0.97), (9.0, 1), (9.55, 0.9), (12.9, 0.95), (17.88, 1), (19.4, 1), (22.8, 0.96)): F.blink(b + k * T, z)
    shut = np.clip(1.0 - part, 0, 1); shut_lips(c, shut * 0.55 + press * 0.45, 0 * t); A_ = F.done(loop); return A_[int(T * FINE):int(2 * T * FINE)]


# ---------------------------------------------------------------- the file
TOP = {"headYaw": 12.0, "headPitch": 12.0, "headRoll": 12.0}                         # degrees at full scale
def pack(A_):
    """(frames, channels) -> the steps from frame to frame, squeezed. Whole numbers: 4095 is 1.0, or 12 degrees."""
    k = np.array([4095 / TOP.get(c, 1.0) for c in CH]); q = np.clip(np.round(A_ * k), -8000, 8000).astype(np.int16); d = np.diff(q, axis=0, prepend=np.zeros((1, len(CH)), np.int16)).astype("<i2").T; z = zlib.compressobj(9, zlib.DEFLATED, -15); return base64.b64encode(z.compress(d.tobytes()) + z.flush()).decode()


def track(A_):
    B = signal.sosfiltfilt(signal.butter(4, 26, fs=FINE, output="sos"), A_, axis=0)[::FINE // FPS]; k = [CI[c] for c in CH if c not in MORE]; B[:, k] = np.clip(B[:, k], 0, 1); return dict(n=len(B), d=pack(B))


def one(f, text, out, who="Sam"):
    """Any recording of any sentence, by itself: the same file, with one line in it called "line", and what was made of the words."""
    f = Path(f).resolve(); REF.update(json.loads((OUT / "ref.json").read_text()) if (OUT / "ref.json").exists() else {}); x, phr, o, guessed, ws = sounds_of(f, text, who)
    if who not in REF or abs((loud(tone(x)[0], o) or REF[who]) - REF[who]) > 9: REF.pop(who, None)          # recorded at another level: measure it by itself
    t, A_, *_ = act(x, phr, o, who, zlib.crc32(text.encode()) % 100000); w = {}
    for s in o:
        if s["w"] >= 0: q = w.setdefault(s["w"], [ws[s["w"]], s["a"], s["b"], []]); q[2] = s["b"]; q[3].append(s["p"])
    Path(out).write_text(json.dumps(dict(fps=FPS, lead=LEAD, unit=4095, channels=CH, top=[TOP.get(c, 1.0) for c in CH], lines=dict(line=track(A_)), guessed=guessed, words=[dict(w=a, a=round(b, 3), b=round(c, 3), said=" ".join(p)) for a, b, c, p in w.values()], sounds=[[s["p"], round(s["a"], 3), round(s["b"], 3)] for s in o]), separators=(",", ":"))); print(len(w), "words, guessed:", ", ".join(guessed) or "none")


def make(ids=None):
    for w in ("Sam", "Jules", "Maya", "Officer", "Dispatch"):
        v = [loud(tone(x)[0], o) for x, _, o, _ in (sounds(i) for i in LINES if LINES[i][0] == w) if o]; REF[w] = float(np.median([a for a in v if a is not None]))
    (OUT / "ref.json").write_text(json.dumps(REF)); f = G / "Slice/lips.json"; book = json.loads(f.read_text())["lines"] if ids else {}; book.update({i: track(act_line(i)[1]) for i in ids or LINES}); step = FINE // FPS
    I = idle()[::step]; out = dict(fps=FPS, lead=LEAD, unit=4095, channels=CH, top=[TOP.get(c, 1.0) for c in CH], idle=dict(n=len(I), d=pack(I)), lines=book); f = G / "Slice/lips.json"; f.write_text(json.dumps(out, separators=(",", ":"))); print(len(book), "lines,", len(CH), "channels,", f.stat().st_size // 1024, "KB"); return out


def unpack(book, r): q = np.frombuffer(zlib.decompress(base64.b64decode(r["d"]), -15), "<i2").reshape(len(book["channels"]), r["n"]).T.astype(np.int32).cumsum(0); return q / book["unit"] * np.array(book["top"])


if __name__ == "__main__":
    a = sys.argv[1:]; OUT.mkdir(parents=True, exist_ok=True)
    if "learn" in a or not (OUT / "ear.npz").exists(): learn()
    if a[:1] == ["one"]: one(a[1], a[2], a[3], *(a[4:5]))
    elif a[:1] == ["look"]: [look(i) for i in a[1:]]
    else: make(a[1:] if a[:1] == ["only"] else None)
