"""What they say when somebody pulls at their face.   python3 SandboxPhone/touch.py   Makes only what is missing: touch/NAME/N.m4a, .json (the face), .txt (the words)."""
import re, subprocess, sys
from pathlib import Path
here = Path(__file__).resolve().parent
LINES = {
    "sam": ["[surprised] Ow.", "[dry] What are you doing.", "[amused] That's attached, you know.", "[tired] Are you finished?", "[laughing softly] Okay. Okay, stop.", "[warm] You're having a great time, aren't you.", "[dry] Seriously?", "[amused] It does not come off."],
    "jules": ["[dry] Hey. Hands.", "[deadpan] That's my face.", "[surprised] Ow. That one hurt.", "[dry] Do you do this to everyone?", "[amused] Very professional.", "[tired] I'm soaked, I'm tired, and you're doing this.", "[dry] Put it back.", "[amused] Are we done?"]}
for who, lines in LINES.items():
    for i, t in enumerate(lines, 1):
        o = here / "touch" / who / str(i)
        if o.with_suffix(".json").exists() and o.with_suffix(".txt").exists(): continue
        r = subprocess.run([sys.executable, "tools/audio/say.py", str(o), t, who.capitalize(), "dry"], cwd=here.parent, capture_output=True, text=True)
        print(who, i, "ok" if r.returncode == 0 else (r.stderr.strip().splitlines() or ["?"])[-1], flush=True)
        if r.returncode == 0: o.with_suffix(".txt").write_text(re.sub(r"\[.*?\]\s*", "", t)); o.with_suffix(".wav").unlink(missing_ok=True)
print("all done", flush=True)
