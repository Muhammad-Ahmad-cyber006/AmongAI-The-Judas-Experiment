import os
import random

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame as pg

from characters import build_team
from characters.storage import load_latest_tables
from ui.viewer import Viewer

USE_LLM = False


def watch():
    tables = load_latest_tables()
    if tables is None:
        print("No trained models found. Using initial personalities.")
    viewer = Viewer(build_team(tables=tables), random.randrange(10**6), USE_LLM)
    clock = pg.time.Clock()

    try:
        while True:
            for event in pg.event.get():
                if event.type == pg.QUIT or (event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE):
                    return
                if event.type == pg.KEYDOWN:
                    viewer.key(event.key)
                elif event.type == pg.MOUSEWHEEL and viewer.meeting:
                    viewer.meeting.scroll_chat(event.y)
                elif event.type == pg.MOUSEBUTTONDOWN:
                    viewer.click(event.pos)

            dt = clock.tick(60)
            viewer.t += dt
            viewer.update(dt)
            viewer.draw()
    finally:
        pg.quit()


if __name__ == "__main__":
    watch()
