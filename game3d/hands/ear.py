"""Where the wrist must be for the phone to lie at the ear, in the body's standing pose. hands/ear.py WHO : reads build/people/WHO_body_contract.json (poses.stand.skull and .hand_R) and grip_WHO.json, prints the wrist for hands/standing_WHO.json"""
import json, numpy as np
from persons import ROOT, OUT, asked
from scipy.spatial.transform import Rotation as Q
u = lambda v: np.asarray(v, float) / np.linalg.norm(v)


def ear_phone(S, out=0.0, lift=0.0):
    """The phone at the right ear, from the skull's matrix: its loudspeaker on the ear, its lower end by the corner of the mouth. Returns R (across, up, out of the glass) and the middle, metres."""
    ear, mouth = np.array([-0.084 - out, 0.098, -0.012]), np.array([-0.064 - out - lift, -0.030, -0.082]); d = u(mouth - ear); Z = np.array([1.0, 0, 0]); Z = u(Z - d * (Z @ d)); R = np.stack([np.cross(-d, Z), -d, Z], 1); return S[:3, :3] @ R, S[:3, :3] @ (ear + d * 0.058 - Z * 0.004) + S[:3, 3]


def wrist(R, c, g):
    """The wrist's 4 x 4 that puts the phone, held as in grip g, at (R, c): for hands/standing_WHO.json. The same for the ear and for the phone lowered to read."""
    H = np.asarray(R) @ np.array(g["R"]).T; M = np.eye(4); M[:3, :3], M[:3, 3] = H, np.asarray(c) - H @ np.array(g["at"]) / 1000; return M


if __name__ == "__main__":
    who = asked(); np.set_printoptions(precision=4, suppress=True, linewidth=160); p = json.load(open(ROOT / f"build/people/{who}_body_contract.json"))["poses"]["stand"]; g = json.load(open(OUT / f"grip_{who}.json"))["ear"]; R, c = ear_phone(np.array(p["skull"])); M = wrist(R, c, g); H, w = M[:3, :3], M[:3, 3]; O = np.array(p["hand_R"])
    print("wrist", w, "was", O[:3, 3], "moves", (w - O[:3, 3]) * 1000, "mm; turns", np.degrees(np.linalg.norm(Q.from_matrix(H @ O[:3, :3].T).as_rotvec())).round(1), "degrees\nback", H[:, 1], "was", O[:3, 1], "\nfingers", H[:, 2], "was", O[:3, 2])
    print("for standing_%s.json: " % who + json.dumps(dict(stand=dict(hand_R=M.round(6).tolist()))))
