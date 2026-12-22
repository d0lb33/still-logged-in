"""Edit list for each opening. (shot, seconds, frames it overlaps the shot before)."""
FPS = 24
CUTS = {
    "marlow": [("projector", 5.5, 0), ("countdown", 2.3, 5), ("seats", 3.4, 0), ("title", 4.2, 0), ("marquee", 5.6, 9), ("kitchen", 7.2, 8)],
    "tide": [("postmark", 5.0, 0), ("string", 5.2, 7), ("paloma", 5.8, 9), ("key", 5.4, 0), ("title", 6.0, 9)],
    "pineglass": [("mast", 5.9, 0), ("car_radio", 5.4, 7), ("tape", 5.6, 0), ("booth", 6.2, 0), ("title", 4.6, 7)],
}


def timeline(film):
    """First frame and frame count of every shot, then the length of the film in frames."""
    at, rows = 0, []
    for name, seconds, overlap in CUTS[film]:
        count = round(seconds * FPS)
        at -= overlap
        rows.append((name, at, count, overlap))
        at += count
    return rows, at


def start(film, shot):
    return next(at for name, at, _, _ in timeline(film)[0] if name == shot) / FPS


def length(film):
    return timeline(film)[1] / FPS
