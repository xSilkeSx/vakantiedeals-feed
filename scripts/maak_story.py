"""Maakt van de deal van de dag een Instagram story (1080x1920) in de stijl van de eigen stories.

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
    """Nunito (variabel lettertype): Black voor koppen, ExtraBold voor de rest."""
    f = ImageFont.truetype(os.path.join(DOCS, 'fonts', 'Nunito.ttf'), grootte)
    f.set_variation_by_name('Black' if dik else 'ExtraBold')
    return f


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


def schaduwtekst(doek, xy, tekst, f, kleur='white', blur=10, sterkte=150):
    """Witte tekst met een zachte schaduw, zodat hij op elke foto leesbaar is."""
    laag = Image.new('RGBA', doek.size, (0, 0, 0, 0))
    ImageDraw.Draw(laag).text((xy[0] + 3, xy[1] + 5), tekst, font=f, fill=(0, 0, 0, sterkte))
    laag = laag.filter(ImageFilter.GaussianBlur(blur))
    doek.paste(laag, (0, 0), laag)
    ImageDraw.Draw(doek).text(xy, tekst, font=f, fill=kleur)


def passend(draw, tekst, dik, start, breed, minimaal=70):
    g = start
    while g > minimaal and draw.textlength(tekst, font=font(dik, g)) > breed:
        g -= 4
    return font(dik, g)


def maak(j):
    """Stijl zoals de eigen Bonaire-story: foto over het hele scherm, grote witte bestemming in het midden,
    korte subregel, blauwe prijsbalk en onderin veel ruimte voor de linksticker."""
    d = j['deal']
    plaats = (d.get('plaats') or d['land']).strip()
    doek = vul(haal_foto(d['foto']), B, H).convert('RGBA')

    # lichte donkere waas achter de tekst (midden) en bovenin voor het 'via'-regeltje
    waas = Image.new('L', (1, H), 0)
    for y in range(H):
        midden = max(0, 1 - abs(y - 760) / 520)
        boven = max(0, 1 - y / 300)
        waas.putpixel((0, y), int(95 * midden ** 1.3 + 90 * boven))
    zwart = Image.new('RGBA', (B, H), (0, 0, 0, 255))
    doek.paste(zwart, (0, 0), waas.resize((B, H)))
    draw = ImageDraw.Draw(doek)

    # klein regeltje rechtsboven, zoals "Via de VakantieDiscounter"
    via = f'Via {d["aanbieder"]}'
    f_via = font(False, 38)
    schaduwtekst(doek, (B - 60 - draw.textlength(via, font=f_via), 230), via, f_via, blur=6, sterkte=170)

    # label
    f_label = font(False, 40)
    label = 'DEAL VAN DE DAG'
    lw = draw.textlength(label, font=f_label) + 56
    pil(draw, ((B - lw) / 2, 470), label, f_label, GEEL, DONKER, px=28, py=14)

    # bestemming groot in hoofdletters (zo nodig over twee regels)
    titel = plaats.upper()
    f_titel = passend(draw, titel, True, 170, B - 120, minimaal=110)
    rijen = [titel] if draw.textlength(titel, font=f_titel) <= B - 120 else regels(draw, titel, f_titel, B - 120)[:2]
    y = 590
    for r in rijen:
        schaduwtekst(doek, ((B - draw.textlength(r, font=f_titel)) / 2, y), r, f_titel)
        y += int(f_titel.size * 1.05)

    # subregel: land + verzorging, of het hotel
    stukken = [d['land']] if plaats.lower() != d['land'].lower() else []
    if d.get('verzorging'):
        stukken.append(d['verzorging'].lower() if stukken else d['verzorging'])
    sub = ', '.join(stukken) + (' incl. vlucht' if d.get('vlucht') else '') if stukken else (d.get('hotel') or d['titel'])
    sub = sub[0].upper() + sub[1:]
    f_sub = passend(draw, sub, False, 66, B - 140, minimaal=44)
    y += 10
    schaduwtekst(doek, ((B - draw.textlength(sub, font=f_sub)) / 2, y), sub, f_sub, blur=8)
    y += f_sub.size + 50

    # blauwe prijsbalk
    prijs = f'{d["dagen"]} dagen voor {euro(d["prijs"])}'
    f_prijs = font(False, 76)
    pw = draw.textlength(prijs, font=f_prijs)
    a, dd = f_prijs.getmetrics()
    x0, x1 = (B - pw) / 2 - 36, (B + pw) / 2 + 36
    draw.rounded_rectangle((x0, y, x1, y + a + dd + 40), radius=18, fill=(25, 150, 230))
    draw.text(((B - pw) / 2, y + 20), prijs, font=f_prijs, fill='white')
    # onderste helft blijft leeg voor de linksticker
    return doek.convert('RGB')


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
