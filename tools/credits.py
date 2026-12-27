"""credits.py: painters of the other three movies, used by tools/movietext.py: the scrolling staff credits (finalend),
the still company credits (end, finalend) and the kana under the logo (op).

The credits scroll at 1.65 px a frame over a picture that changes slowly, so frames averaged along the scroll give one
clean strip of the Japanese text: that says which pixels to repaint. `at` of a `credit` row is its top in the strip."""
import cv2
import numpy as np
from PIL import Image, ImageDraw

import movie
import movietext
import stills
from labelfont import font

SPEED = 1.65
LEFT = 36
STRIP_FRAMES = 1420                                 # the last line has left the screen by then
STILL = (118, 166)                                  # rows of the still credits
LOGO_FROM = 1964                                    # op: the kana fade in after this frame


class Credits:
    def __init__(self, name):
        data = movie.source(name)
        self.rows = [r for r in movietext.rows(name) if r["box"] == "credit"]
        self.captions = [movietext.Caption(r, STILL, plain=True) for r in movietext.rows(name) if r["box"] == "caption"]
        bands, height = [], int(movie.H + SPEED * STRIP_FRAMES) + 4
        total, count = np.zeros((height, movie.W), np.float32), np.zeros((height, 1), np.float32)
        for f, picture in enumerate(movie.frames(data)):
            dark = picture.min(2)
            bands.append(dark[STILL[0]:STILL[1]])
            if self.rows and f < STRIP_FRAMES:
                top = SPEED * f
                y, t = int(top), top - int(top)
                for at, share in ((y, 1 - t), (y + 1, t)):
                    total[at:at + movie.H] += dark * share
                    count[at:at + movie.H] += share
        bands = np.stack(bands)
        for cap in self.captions:
            movietext.study(cap, bands, 0)
            cap.layers = movietext.caption_layers(cap)
        if self.rows:
            strip = total / count.clip(1)
            text = (strip - cv2.GaussianBlur(strip, (0, 0), 14) > 28) & (strip > 70)
            allowed = np.zeros_like(text)
            letters = Image.new("L", (movie.W, height), 0)
            for row in self.rows:
                y = int(row["at"])
                allowed[y - 4:y + 20, LEFT - 4:372] = True
                ImageDraw.Draw(letters).text((LEFT + 1, y + 13), row["en"], fill=255, font=font("sans", 15), anchor="ls")
            self.holes = cv2.dilate((text & allowed).astype(np.uint8), np.ones((5, 5), np.uint8))
            self.letters = np.asarray(letters, np.float32) / 255

    def edit(self, f, picture):
        changed = False
        if self.rows and f < STRIP_FRAMES:
            y = round(SPEED * f)
            holes = self.holes[y:y + movie.H]
            if holes.any():
                picture[:] = cv2.inpaint(picture.copy(), holes, 3, cv2.INPAINT_TELEA)
                move = np.float32([[1, 0, 0], [0, 1, -SPEED * f]])
                letters = cv2.warpAffine(self.letters, move, (movie.W, movie.H), flags=cv2.INTER_LINEAR)[..., None]
                picture[:] = (picture * (1 - letters) + 255 * letters).round().astype(np.uint8)
                changed = True
        for cap in self.captions:
            if f in cap.strength:
                movietext.show(picture, cap, f)
                changed = True
        return picture if changed else None


class Logo:
    def __init__(self, name):
        self.rects = [row["rect"] for row in stills.labels() if f"movie/{name}" in row["images"]]

    def edit(self, f, picture):
        if f < LOGO_FROM or not picture.any():
            return None
        for x, y, w, h in self.rects:                   # the ground there is black; the letters' glow fades into it
            picture[y:y + h, x:x + w] = 0
            for row, share in ((y - 1, 0.35), (y - 2, 0.7)):
                picture[row, x:x + w] = (picture[row, x:x + w] * share).astype(np.uint8)
        return picture
