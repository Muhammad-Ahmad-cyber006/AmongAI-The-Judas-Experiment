from pathlib import Path

import pygame as pg

ASSETS = Path(__file__).parent.parent / "assets"


def scaled(path, zoom):
    img = pg.image.load(path).convert_alpha()
    return pg.transform.smoothscale(img, (int(img.get_width() * zoom), int(img.get_height() * zoom)))


def load_sprites(team, zoom):
    # For each character: walking frames in 4 directions, a dead body, and a small face for the meeting screen.
    out = []
    for ch in team:
        d = ASSETS / "players" / ch.sprite
        walk = {k: [scaled(f, zoom) for f in sorted((d / k).glob("step*.png"), key=lambda f: int(f.stem[4:]))]
                for k in ("left", "right", "up", "down")}
        out.append({"walk": walk, "dead": scaled(d / "dead.png", zoom), "face": scaled(d / "down" / "step1.png", 0.55)})
    return out
