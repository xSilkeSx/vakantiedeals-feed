"""TikTok-foto van de social deal (1080x1920): zelfde stijl als de Instagram story van de deal van de dag
(foto over het hele scherm, bestemming groot, sterren, blauwe prijsbalk), met daaronder 'Link in bio',
want links in een TikTok-tekst zijn niet klikbaar. Wordt aangeroepen vanuit social_deal.py."""
from PIL import ImageDraw

import maak_story
from maak_story import B, font


def maak(j):
    # nr > 1: de eigen foto van de deal van de dag (foto-<datum>.jpg) hoort niet bij deze deal
    img = maak_story.maak(dict(j, nr=9)).convert('RGBA')
    draw = ImageDraw.Draw(img)
    tekst = 'LINK IN BIO'
    f = font(True, 54)
    w = draw.textlength(tekst, font=f)
    a, d = f.getmetrics()
    x, y, px, py = (B - w) / 2 - 44, 1290, 44, 22
    draw.rounded_rectangle((x, y, x + w + 2 * px, y + a + d + 2 * py), radius=(a + d + 2 * py) // 2, fill='white')
    draw.text((x + px, y + py), tekst, font=f, fill=(25, 150, 230))
    return img.convert('RGB')
