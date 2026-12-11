"""Maakt van de deal van de dag een Facebook-post: een afbeelding van het hotel (1080x1350) en de posttekst
met de link naar de deal op de site. Draait in de dagelijkse workflow direct na het kiezen van de deal, dus de
post is klaar zodra de deal online staat.

Schrijft:
- docs/deal-van-de-dag/facebook.jpg             (altijd de post van vandaag)
- docs/deal-van-de-dag/facebook-<datum>.jpg     (de laatste 14 dagen blijven bewaard)
- docs/deal-van-de-dag/facebook-tekst.txt       (posttekst met link)
Stijl zoals de eigen Facebook-posts: foto, blauw label, grote witte tekst, logo onderin.
"""
import glob
import json
import os

from PIL import Image, ImageDraw

from maak_story import DOCS, MAP, euro, font, haal_foto, passend, pil, regels, schaduwtekst, vul

B, H = 1080, 1350
FOTO_H = 760
BLAUW, LABEL, DONKER = (25, 150, 230), (76, 170, 201), (11, 34, 54)
SITE = 'https://www.vakantiedealsvoorjou.nl/deal-van-de-dag'


def hashtag(woord):
    import unicodedata
    w = unicodedata.normalize('NFD', woord.lower())
    return ''.join(c for c in w if c.isalnum() and not unicodedata.combining(c))


def link(j):
    return f'{SITE}?datum={j["datum"]}'


def maak(j):
    d = j['deal']
    foto = haal_foto(d['foto'])
    doek = Image.new('RGBA', (B, H), DONKER + (255,))
    # bovenkant: de hotelfoto zo scherp mogelijk; onderkant: dezelfde foto vervaagd en donker, voor de tekst
    from PIL import ImageFilter
    achter = vul(foto, B, H).filter(ImageFilter.GaussianBlur(28)).convert('RGBA')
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
    pil(draw, (60, 60), 'Deal van de dag', font(False, 44), LABEL, 'white')

    naam = (d.get('hotel') or d['titel']).strip()
    plaats = (d.get('plaats') or d['land']).strip()
    y = FOTO_H - 40
    f_land = passend(draw, d['land'].upper(), True, 120, B - 120, minimaal=72)
    schaduwtekst(doek, (60, y), d['land'].upper(), f_land)
    y += int(f_land.size * 1.18)
    f_naam = font(False, 46)
    for r in regels(draw, f'{naam} · {plaats}', f_naam, B - 120)[:2]:
        schaduwtekst(doek, (60, y), r, f_naam, blur=6)
        y += int(f_naam.size * 1.25)
    v = (d.get('verzorging') or '').strip().lower()
    sub = ', '.join(x for x in [f'{d["sterren"]} sterren' if d.get('sterren') else '', v,
                                'incl. vlucht' if d.get('vlucht') else ''] if x)
    if sub:
        f_sub = font(False, 40)
        schaduwtekst(doek, (60, y + 4), sub[0].upper() + sub[1:], f_sub, kleur=(215, 232, 245), blur=6)
        y += f_sub.size + 34

    prijs = f'{d["dagen"]} dagen voor {euro(d["prijs"])}'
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
    regels_ = [f'☀️ Deal van de dag: {d["dagen"]} dagen {plaats} voor {euro(d["prijs"])} p.p.!', '']
    regels_.append(f'🏨 {naam}' + (f' ({d["sterren"]} sterren)' if d.get('sterren') else ''))
    if d.get('vlucht'):
        regels_.append('✈️ Inclusief vluchten' + (f' vanaf {d["luchthaven"]}' if d.get('luchthaven') else ''))
    if v:
        regels_.append(f'🍽️ {v[0].upper() + v[1:]}')
    if d.get('vertrek'):
        from deal_van_de_dag import datum_nl
        regels_.append(f'📅 Vertrek {datum_nl(d["vertrek"])}')
    regels_ += ['', f'👉 Bekijk de deal: {link(j)}', '',
                'Let op: prijzen en beschikbaarheid kunnen snel veranderen.', '',
                f'#dealvandedag #vakantiedeal #{hashtag(d["land"])} #goedkopevakantie']
    return '\n'.join(regels_) + '\n'


def main():
    j = json.load(open(os.path.join(DOCS, 'deal-van-de-dag.json'), encoding='utf-8'))
    os.makedirs(MAP, exist_ok=True)
    pad_dag = os.path.join(MAP, f'facebook-{j["datum"]}.jpg')
    if os.path.exists(pad_dag) and os.environ.get('OPNIEUW') != '1':
        print('Facebook-post van vandaag bestaat al.')
        return
    img = maak(j)
    for pad in (pad_dag, os.path.join(MAP, 'facebook.jpg')):
        img.save(pad, 'JPEG', quality=88, optimize=True, progressive=True)
    with open(os.path.join(MAP, 'facebook-tekst.txt'), 'w', encoding='utf-8') as fh:
        fh.write(tekst(j))
    for oud in sorted(glob.glob(os.path.join(MAP, 'facebook-2*.jpg')))[:-14]:
        os.remove(oud)
    print(f'Facebook-post gemaakt: {pad_dag}')


if __name__ == '__main__':
    main()
