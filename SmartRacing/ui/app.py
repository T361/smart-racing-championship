"""Application shell: letterboxed canvas, scene switching, on-screen error handling (never crash)."""
import os
import sys
import traceback
import pygame
from .common import W, H, BG, text, BAD, TEXT
from .session import Session


class App:
    def __init__(self, size=(W, H)):
        pygame.init()
        pygame.font.init()
        pygame.display.set_caption("Smart Racing Championship")
        self.window = pygame.display.set_mode(size, pygame.RESIZABLE)
        self.canvas = pygame.Surface((W, H))
        self.session = Session()
        self.scene = None
        self.clock = pygame.time.Clock()
        self.error = None
        self.error_t = 0.0
        self.running = True

    def goto(self, scene):
        self.scene = scene

    def to_canvas(self, pos):
        ww, wh = self.window.get_size()
        s = min(ww / W, wh / H)
        ox, oy = (ww - W * s) / 2, (wh - H * s) / 2
        return (int((pos[0] - ox) / s), int((pos[1] - oy) / s))

    def mouse(self):
        return self.to_canvas(pygame.mouse.get_pos())

    def translate(self, e):
        if hasattr(e, "pos"):
            d = dict(e.dict)
            d["pos"] = self.to_canvas(e.pos)
            return pygame.event.Event(e.type, d)
        return e

    def safe(self, fn, *a):
        try:
            return fn(*a)
        except Exception as ex:                       # show on screen, keep running
            self.error = f"{type(ex).__name__}: {ex}"
            self.error_t = 6.0
            if os.environ.get("SR_DEBUG"):
                traceback.print_exc()

    def frame(self, dt, events=None):
        for e in (events if events is not None else pygame.event.get()):
            if e.type == pygame.QUIT:
                self.running = False
            elif e.type == pygame.VIDEORESIZE:
                pass
            else:
                self.safe(self.scene.handle, self.translate(e))
        self.safe(self.scene.update, dt)
        self.canvas.fill(BG)
        self.safe(self.scene.draw, self.canvas)
        if self.error and self.error_t > 0:
            self.error_t -= dt
            pygame.draw.rect(self.canvas, (90, 20, 20), (0, H - 34, W, 34))
            text(self.canvas, "Error (recovered): " + self.error[:150], (10, H - 28), 22, TEXT)
        ww, wh = self.window.get_size()
        s = min(ww / W, wh / H)
        scaled = pygame.transform.smoothscale(self.canvas, (int(W * s), int(H * s)))
        self.window.fill((0, 0, 0))
        self.window.blit(scaled, ((ww - scaled.get_width()) // 2, (wh - scaled.get_height()) // 2))
        pygame.display.flip()

    def run(self):
        from .menu import MenuScene
        self.goto(MenuScene(self))
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            self.frame(dt)
        pygame.quit()


def main():
    App().run()
