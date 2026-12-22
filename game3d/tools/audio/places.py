"""How each zone sounds, and which things in it are allowed to make a noise on their own.

Positions are metres in the theatre's own space, Z up. A cause is only ever something you can walk to."""

ZONES = {
    "kitchen": dict(bed="bed_kitchen", reverb="smallRoom", wet=0, blend=0.16, causes=[]),
    "street": dict(bed="bed_street", reverb="mediumRoom", wet=-14, blend=0.06, causes=[]),
    "alley": dict(bed="bed_alley", reverb="mediumRoom", wet=-3, blend=0.16, causes=[dict(sound="tape_flap", at=[-9.4, 9.0, 1.1])]),
    "lobby": dict(bed="bed_lobby", reverb="largeRoom", wet=-5, blend=0.20, causes=[dict(sound="dread_settle", at=[2.0, 9.5, 4.2]), dict(sound="dread_door", at=[2.6, 11.1, 1.2]), dict(sound="dread_pipe", at=[6.6, 8.5, 3.6])]),
    "offices": dict(bed="bed_offices", reverb="smallRoom", wet=0, blend=0.12, causes=[dict(sound="dread_settle", at=[-6.2, 6.4, 2.8]), dict(sound="dread_door", at=[-4.5, 4.0, 1.2])]),
    "passage": dict(bed="bed_passage", reverb="mediumRoom", wet=-3, blend=0.20, causes=[dict(sound="dread_chain", at=[-8.4, 11.9, 1.2]), dict(sound="dread_settle", at=[4.0, 12.6, 2.8])]),
    "house": dict(bed="bed_house", reverb="largeHall", wet=0, blend=0.28, causes=[dict(sound="dread_curtain", at=[0.0, 36.0, 3.0]), dict(sound="dread_seat", at=[-6.5, 29.0, -0.3]), dict(sound="dread_settle", at=[7.5, 22.0, 6.5])]),
    "stairs": dict(bed="bed_stairs", reverb="mediumChamber", wet=-2, blend=0.30, causes=[dict(sound="dread_pipe", at=[7.6, 10.8, 3.0]), dict(sound="dread_skylight", at=[6.6, 8.5, 10.2]), dict(sound="dread_door", at=[6.6, 6.0, 1.2])]),
    "booth": dict(bed="bed_booth", reverb="smallRoom", wet=-1, blend=0.15, causes=[dict(sound="dread_reel", at=[-5.6, 7.0, 8.7]), dict(sound="dread_seat", at=[1.2, 21.0, 0.3])]),
    "balcony": dict(bed="bed_balcony", reverb="mediumRoom", wet=-20, blend=0.03, causes=[]),
}
