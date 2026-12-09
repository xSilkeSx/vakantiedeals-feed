"""Maakt van de deal van de dag een Instagram story (1080x1920) in de huisstijl.

Leest docs/deal-van-de-dag.json en schrijft:
- docs/deal-van-de-dag/story.jpg            (altijd de story van vandaag)
- docs/deal-van-de-dag/story-<datum>.jpg    (de laatste 14 dagen blijven bewaard)
"""
import glob
import io
import json
import os
import re
import sys
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HIER = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HIER, '..', 'docs')
MAP = os.path.join(DOCS, 'deal-van-de-dag')
B, H = 1080, 1920
BLAUW, DONKER, GEEL = (76, 170, 201), (11, 34, 54), (255, 205, 60)
MAANDEN = ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober',
           'november', 'december']


def font(dik, grootte):
    return ImageFont.truetype(os.path.join(DOCS, 'fonts', 'Oxygen-Bold.ttf' if dik else 'Oxygen-Regular.ttf'), grootte)


def haal_foto(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (deal-van-de-dag story)'})
        with urllib.request.urlopen(req, timeout=30) as r:
            return Image.open(io.BytesIO(r.read())).convert('RGB')
    except Exception as e:
        print(f'Foto niet op te halen ({e}); reservefoto gebruikt.', file=sys.stderr)
        return Image.open(os.path.join(DOCS, 'img', 'kop-strand.jpg')).convert('RGB')


def vul(img, b, h):
    """Schaal en snijd bij zodat het hele vlak gevuld is."""
    s = max(b / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    x, y = (img.width - b) // 2, (img.height - h) // 2
    return img.crop((x, y, x + b, y + h))


def regels(draw, tekst, f, breed):
    woorden, uit, nu = tekst.split(), [], ''
    for w in woorden:
        test = (nu + ' ' + w).strip()
        if draw.textlength(test, font=f) <= breed or not nu:
            nu = test
        else:
            uit.append(nu)
            nu = w
    if nu:
        uit.append(nu)
    return uit


def pil(draw, xy, tekst, f, vulkleur, tekstkleur, px=34, py=18):
    x, y = xy
    w = draw.textlength(tekst, font=f)
    a, d = f.getmetrics()
    draw.rounded_rectangle((x, y, x + w + 2 * px, y + a + d + 2 * py), radius=(a + d + 2 * py) // 2, fill=vulkleur)
    draw.text((x + px, y + py), tekst, font=f, fill=tekstkleur)
    return x + w + 2 * px, y + a + d + 2 * py


def ster(draw, cx, cy, r, kleur):
    import math
    punten = []
    for i in range(10):
        hoek = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        punten.append((cx + rr * math.cos(hoek), cy + rr * math.sin(hoek)))
    draw.polygon(punten, fill=kleur)


def euro(n):
    return f'€{round(n):,}'.replace(',', '.') + ',-'


def maak(j):
    d = j['deal']
    naam = d.get('hotel') or d['titel']
    plaats = d.get('plaats') or d['land']
    m = re.search(r'(\d+)% goedkoper', j.get('teksten', {}).get('waarom', ''))
    korting = d.get('korting') or (int(m.group(1)) if m else None)

    doek = Image.new('RGB', (B, H), DONKER)
    foto_h = 1180
    doek.paste(vul(haal_foto(d['foto']), B, foto_h), (0, 0))

    # zachte overgang van foto naar donkerblauw, en een donker randje bovenaan voor het logo
    verloop = Image.new('L', (1, H), 0)
    for y in range(H):
        if y < 260:
            verloop.putpixel((0, y), int(150 * (1 - y / 260)))
        elif y > foto_h - 420:
            verloop.putpixel((0, y), min(255, int(255 * (y - (foto_h - 420)) / 420)))
    doek.paste(Image.new('RGB', (B, H), DONKER), (0, 0), verloop.resize((B, H)))

    draw = ImageDraw.Draw(doek)
    logo = Image.open(os.path.join(HIER, 'story', 'logo-wit.png')).convert('RGBA')
    logo = logo.resize((420, round(logo.height * 420 / logo.width)), Image.LANCZOS)
    doek.paste(logo, ((B - logo.width) // 2, 70), logo)

    # label "Deal van de dag" + datum
    j_, mnd, dag = (int(x) for x in j['datum'].split('-'))
    y = 860
    x2, y2 = pil(draw, (70, y), 'DEAL VAN DE DAG', font(True, 44), GEEL, DONKER)
    draw.text((x2 + 24, y + 22), f'{dag} {MAANDEN[mnd - 1]}', font=font(True, 40), fill='white')

    # hotelnaam (max 3 regels), sterren, plaats
    y = y2 + 40
    f_naam = font(True, 84 if len(naam) < 26 else 70)
    for r in regels(draw, naam, f_naam, B - 140)[:3]:
        draw.text((70, y), r, font=f_naam, fill='white')
        y += f_naam.size + 14
    y += 6
    if d.get('sterren'):
        for i in range(d['sterren']):
            ster(draw, 70 + 26 + i * 58, y + 26, 26, GEEL)
        y += 70
    draw.text((70, y), f'{plaats}, {d["land"]}' if plaats != d['land'] else plaats, font=font(False, 46),
              fill=(220, 236, 243))
    y += 80

    # feiten in pillen
    feiten = [f'{d["dagen"]} dagen']
    if d.get('verzorging'):
        feiten.append(d['verzorging'])
    if d.get('vlucht'):
        feiten.append('incl. vlucht' + (f' vanaf {d["luchthaven"]}' if d.get('luchthaven') and len(feiten) < 2 else ''))
    x = 70
    for f_ in feiten:
        w = draw.textlength(f_, font=font(True, 38)) + 56
        if x + w > B - 70:
            x, y = 70, y + 96
        x, _ = pil(draw, (x, y), f_, font(True, 38), (255, 255, 255), DONKER, px=28, py=16)
        x += 16
    y += 140

    # prijs
    draw.text((70, y), 'vanaf', font=font(False, 44), fill=(220, 236, 243))
    f_prijs = font(True, 150)
    draw.text((66, y + 40), euro(d['prijs']), font=f_prijs, fill='white')
    pw = draw.textlength(euro(d['prijs']), font=f_prijs)
    draw.text((86 + pw, y + 118), 'p.p.', font=font(True, 50), fill='white')
    if korting:
        # ronde sticker met het voordeel
        cx, cy, r = B - 200, y + 120, 130
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GEEL)
        for t, f_, dy in ((f'-{korting}%', font(True, 76), -48), ('voordeel', font(True, 36), 38)):
            w = draw.textlength(t, font=f_)
            draw.text((cx - w / 2, cy + dy), t, font=f_, fill=DONKER)

    # onderbalk
    f_onder = font(True, 46)
    t = 'Boek via de link in onze bio'
    w = draw.textlength(t, font=f_onder) + 80
    pil(draw, ((B - w) // 2, H - 250), t, f_onder, BLAUW, 'white', px=40, py=24)
    t2 = 'vakantiedealsvoorjou.nl/deal-van-de-dag'
    f2 = font(False, 36)
    draw.text(((B - draw.textlength(t2, font=f2)) / 2, H - 110), t2, font=f2, fill=(200, 222, 232))
    return doek


def main():
    j = json.load(open(os.path.join(DOCS, 'deal-van-de-dag.json'), encoding='utf-8'))
    os.makedirs(MAP, exist_ok=True)
    pad_dag = os.path.join(MAP, f'story-{j["datum"]}.jpg')
    if os.path.exists(pad_dag) and os.environ.get('OPNIEUW') != '1':
        print('Story van vandaag bestaat al.')
        return
    img = maak(j)
    for pad in (pad_dag, os.path.join(MAP, 'story.jpg')):
        img.save(pad, 'JPEG', quality=88, optimize=True, progressive=True)
    for oud in sorted(glob.glob(os.path.join(MAP, 'story-*.jpg')))[:-14]:
        os.remove(oud)
    print(f'Story gemaakt: {pad_dag}')


if __name__ == '__main__':
    main()
