"""Maakt van de deal van de dag een Facebook-post: een afbeelding van het hotel (1080x1350) en de posttekst
met de link naar de deal op de site. Draait in de dagelijkse workflow direct na het kiezen van de deal, dus de
post is klaar zodra de deal online staat.

Schrijft:
- docs/deal-van-de-dag/facebook.jpg             (altijd de post van vandaag)
- docs/deal-van-de-dag/facebook-<datum>.jpg     (de laatste 14 dagen blijven bewaard)
- docs/deal-van-de-dag/facebook-tekst.txt       (posttekst met link)
Voor de 2e en 3e deal van de dag komt er -2 / -3 achter de naam: facebook-2.jpg, facebook-tekst-2.txt, enz.
Die krijgen het label 'Topdeal van vandaag' in plaats van 'Deal van de dag'.
Stijl zoals de eigen Facebook-posts: foto, blauw label, grote witte tekst, logo onderin.
"""
import json
import os

from PIL import Image, ImageDraw

from maak_story import (DOCS, MAP, achtervoegsel, euro, font, foto_voor, kop, opruimen, passend, pil, regels,
                        ruim_losse_op, schaduwtekst, varianten, vul)

B, H = 1080, 1350
FOTO_H = 760
BLAUW, LABEL, DONKER = (25, 150, 230), (76, 170, 201), (11, 34, 54)
SITE = 'https://www.vakantiedealsvoorjou.nl/deal-van-de-dag'
KORT = 'vakantiedealsvoorjou.nl/deal-van-de-dag'  # zonder https://www: Facebook maakt er zelf een link van


def hashtag(woord):
    import unicodedata
    w = unicodedata.normalize('NFD', woord.lower())
    return ''.join(c for c in w if c.isalnum() and not unicodedata.combining(c))


def link(j):
    # Korte link (Silke 20-12: "kunnen die links wat leuker?"): vakantiedealsvoorjou.nl/deal-van-de-dag?20-12
    # voor de deal van de dag, ?20-12-2 / ?20-12-3 springt direct naar deal 2 of 3 (docs/deal-van-de-dag.js)
    d = j['datum']
    return (f'{KORT}?{int(d[8:10])}-{int(d[5:7])}' + (f'-{j["nr"]}' if j.get('nr', 1) > 1 else ''))


def label(j):
    return 'Deal van de dag' if j.get('nr', 1) == 1 else 'Topdeal van vandaag'


def maak(j):
    d = j['deal']
    foto = foto_voor(j)
    doek = Image.new('RGBA', (B, H), DONKER + (255,))
    # bovenkant: de hotelfoto zo scherp mogelijk; onderkant: dezelfde foto vervaagd en donker, voor de tekst
    from PIL import ImageFilter
    achter = vul(foto, B, H, scherp=False).filter(ImageFilter.GaussianBlur(28)).convert('RGBA')
    achter.paste(Image.new('RGBA', (B, H), DONKER + (255,)), (0, 0), Image.new('L', (B, H), 150))
    doek.paste(achter, (0, 0))
    doek.paste(vul(foto, B, FOTO_H), (0, 0))
    # zachte overgang van foto naar tekstvlak
    overgang = Image.new('L', (1, 140))
    for y in range(140):
        overgang.putpixel((0, y), int(255 * (y / 139) ** 1.6))
    strook = achter.crop((0, FOTO_H - 140, B, FOTO_H))
    doek.paste(strook, (0, FOTO_H - 140), overgang.resize((B, 140)))
    draw = ImageDraw.Draw(doek)

    # label over de foto
    pil(draw, (60, 60), label(j), font(False, 44), LABEL, 'white')

    naam = (d.get('hotel') or d['titel']).strip()
    plaats = (d.get('plaats') or d['land']).strip()
    y = FOTO_H - 40
    f_land = passend(draw, kop(d), True, 120, B - 120, minimaal=50)
    schaduwtekst(doek, (60, y), kop(d), f_land)
    y += int(f_land.size * 1.18)
    f_naam = font(False, 46)
    for r in regels(draw, f'{naam} · {plaats}', f_naam, B - 120)[:2]:
        schaduwtekst(doek, (60, y), r, f_naam, blur=6)
        y += int(f_naam.size * 1.25)
    v = (d.get('verzorging') or '').strip().lower()
    sub = ', '.join(x for x in [('luxe 5-sterrenhotel' if int(d.get('sterren') or 0) >= 5 else f'{d["sterren"]} sterren')
                                if d.get('sterren') else '', v,
                                'incl. vlucht' if d.get('vlucht') else ''] if x)
    if sub:
        f_sub = font(False, 40)
        schaduwtekst(doek, (60, y + 4), sub[0].upper() + sub[1:], f_sub, kleur=(215, 232, 245), blur=6)
        y += f_sub.size + 34

    prijs = f'{d["dagen"]} dagen {'vanaf' if d.get('vanaf') else 'voor'} {euro(d["prijs"])}'
    f_prijs = font(True, 70)
    pw = draw.textlength(prijs, font=f_prijs)
    a, dd = f_prijs.getmetrics()
    draw.rounded_rectangle((60, y, 60 + pw + 72, y + a + dd + 36), radius=20, fill=BLAUW)
    draw.text((96, y + 18), prijs, font=f_prijs, fill='white')

    logo = Image.open(os.path.join(DOCS, 'logos', 'vakantiedeals-voor-jou-wit.png')).convert('RGBA')
    logo = logo.resize((360, round(360 * logo.height / logo.width)), Image.LANCZOS)
    doek.paste(logo, (B - logo.width - 50, H - logo.height - 40), logo)
    return doek.convert('RGB')


def tekst(j):
    d = j['deal']
    plaats = (d.get('plaats') or d['land']).strip()
    naam = (d.get('hotel') or d['titel']).strip()
    v = (d.get('verzorging') or '').strip()
    # volgorde zoals Silke het wil: kop, direct de link, dan de details
    regels_ = [f'☀️ {label(j)}: {d["dagen"]} dagen {plaats} {'vanaf' if d.get('vanaf') else 'voor'} {euro(d["prijs"])} p.p.!', '',
               f'👉 Bekijk de deal: {link(j)}', '']
    s = int(d.get('sterren') or 0)
    regels_.append(f'🏨 {naam}' + (f' ({s} sterren)' if s else '') + (' ✨ Luxe!' if s >= 5 else ''))
    if d.get('vlucht'):
        regels_.append('✈️ Inclusief vluchten' + (f' vanaf {d["luchthaven"]}' if d.get('luchthaven') else ''))
    if v:
        regels_.append(f'🍽️ {v[0].upper() + v[1:]}')
    if d.get('vertrek'):
        from deal_van_de_dag import datum_nl
        regels_.append(f'📅 Vertrek {datum_nl(d["vertrek"])}')
    elif d.get('vanaf'):
        regels_.append('📅 Kies zelf je vertrekdatum')
    regels_ += ['', 'Let op: prijzen en beschikbaarheid kunnen snel veranderen.', '',
                f'#dealvandedag #vakantiedeal #{hashtag(d["land"])} #goedkopevakantie']
    return '\n'.join(regels_) + '\n'


def main():
    j = json.load(open(os.path.join(DOCS, 'deal-van-de-dag.json'), encoding='utf-8'))
    os.makedirs(MAP, exist_ok=True)
    alle = varianten(j)
    for nr, jj in alle:
        n = achtervoegsel(nr)
        pad_dag = os.path.join(MAP, f'facebook-{j["datum"]}{n}.jpg')
        if os.path.exists(pad_dag) and os.environ.get('OPNIEUW') != '1':
            print(f'Facebook-post {nr} van vandaag bestaat al.')
            continue
        img = maak(jj)
        for pad in (pad_dag, os.path.join(MAP, f'facebook{n}.jpg')):
            img.save(pad, 'JPEG', quality=94, subsampling=0, optimize=True, progressive=True)
        with open(os.path.join(MAP, f'facebook-tekst{n}.txt'), 'w', encoding='utf-8') as fh:
            fh.write(tekst(jj))
        print(f'Facebook-post gemaakt: {pad_dag}')
    ruim_losse_op(['facebook{n}.jpg', 'facebook-tekst{n}.txt'], len(alle))
    opruimen('facebook', 'jpg', 14)


if __name__ == '__main__':
    main()
