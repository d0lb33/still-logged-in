"""Decodes every file as shipped and asks it: level, peak, offset, edges, seam. With a folder, also draws them.

    /opt/miniconda3/bin/python3 game3d/city/sound/check.py [PICTURES_FOLDER]"""
import json
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import motor  # noqa: F401
import lab as L
import make as K
from scipy.io import wavfile

np = L.np
warnings.filterwarnings("ignore")
dB = lambda v: 20 * np.log10(np.abs(v) + 1e-9)
OCT = [(31, 63), (63, 125), (125, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 16000)]


def decode(p):
    with tempfile.NamedTemporaryFile(suffix=".wav") as f:
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEF32", str(p), f.name], check=True)
        sr, x = wavfile.read(f.name)
    assert sr == L.SR, p
    return np.atleast_2d(x.T).astype(float)


def seam(x):
    """The join against everything around it: the loudest 1 ms of edge at the seam, over the 99th percentile elsewhere, in dB."""
    y = np.concatenate([x[:, -L.SR // 2 :], x[:, : L.SR // 2]], 1)
    e = np.sqrt(np.convolve((np.diff(y, 2, axis=1) ** 2).sum(0), np.ones(44) / 44, "same"))
    k = L.SR // 2
    here = e[k - 44 : k + 44].max()
    e[k - 100 : k + 100] = 0
    return dB(here) - dB(np.percentile(e, 99))


def octaves(x):
    f = np.fft.rfftfreq(x.shape[1], 1 / L.SR)
    p = (np.abs(np.fft.rfft(x)) ** 2).sum(0)
    return [10 * np.log10(p[(f >= a) & (f < b)].sum() / p.sum() + 1e-9) for a, b in OCT]


def main():
    book = json.loads((L.GAME / "Engine" / "sounds.json").read_text())["sounds"]
    bad, shown, total = [], [], 0
    print(f"{'file':26}{'sec':>7}{'LUFS':>7}{'50ms':>7}{'peak':>7}{'seam':>7}   octaves from 31 Hz")
    for name in K.REG:
        s = book[name]
        for f in s["files"]:
            p = L.AUDIO / f
            total += p.stat().st_size
            x = decode(p)
            if s["stream"]:
                head, after = x[:, s["start"] : s["start"] + 20000], x[:, s["start"] + s["frames"] :][:, :20000]
                same = np.corrcoef(L.low(head, 1500).ravel(), L.low(after, 1500).ravel())[0, 1]
                x = x[:, s["start"] : s["start"] + s["frames"]]
                if same < 0.98:
                    bad.append((f, f"does not repeat, {same:.3f}"))
            j = seam(x) if s["loop"] else None
            peak = dB(np.abs(x).max())
            print(f"{f:26}{x.shape[1] / L.SR:7.2f}{L.loudness(x):7.1f}{L.level50(x):7.1f}{peak:7.1f}{'' if j is None else f'{j:+.1f}':>7}  ", " ".join(f"{o:4.0f}" for o in octaves(x)))
            if peak > -1:
                bad.append((f, f"peak {peak:.1f}"))
            if x.shape[1] > L.SR // 5 and np.abs(x.mean(1)).max() > 5e-4:
                bad.append((f, "offset"))
            if j is not None and j > 3:
                bad.append((f, f"seam {j:.1f}"))
            if j is None and max(abs(x[0, 0]), abs(x[0, -1])) > 0.002:
                bad.append((f, "edge"))
            shown.append((f, x[0]))
    print(f"{total / 1e6:.1f} MB\nPROBLEMS:", bad or "none")
    if len(sys.argv) > 1:
        draw(shown, Path(sys.argv[1]))


def draw(shown, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out.mkdir(parents=True, exist_ok=True)
    for page in range(0, len(shown), 24):
        fig, axes = plt.subplots(6, 8, figsize=(30, 22), gridspec_kw=dict(width_ratios=[1.0, 1.6] * 4))
        for (name, x), k in zip(shown[page : page + 24], range(24)):
            a, b = axes[k // 4][2 * (k % 4)], axes[k // 4][2 * (k % 4) + 1]
            a.plot(np.arange(len(x)) / L.SR, x, lw=0.3)
            a.set_ylim(-0.8, 0.8)
            a.set_title(name, fontsize=11)
            n = 1024 if len(x) < 3 * L.SR else 4096
            b.specgram(np.pad(x, (0, max(0, n * 2 - len(x)))) + 1e-7, NFFT=n, Fs=L.SR, noverlap=n * 3 // 4, vmin=-130, vmax=-40, cmap="magma")
            b.set_yscale("symlog", linthresh=500)
            b.set_ylim(0, 16000)
        fig.tight_layout()
        fig.savefig(out / f"sounds_{page // 24 + 1}.png", dpi=52)
        plt.close(fig)


if __name__ == "__main__":
    main()
