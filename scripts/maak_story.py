"""Maakt van de deal van de dag een Instagram story (1080x1920) in de stijl van de eigen stories.

Leest docs/deal-van-de-dag.json en schrijft:
- docs/deal-van-de-dag/story.jpg            (altijd de story van vandaag)
- docs/deal-van-de-dag/story-<datum>.jpg    (de laatste 14 dagen blijven bewaard)
Voor de 2e en 3e deal van de dag ("extra" in deal-van-de-dag.json) komt er -2 / -3 achter de naam:
story-2.jpg, story-<datum>-2.jpg, enz.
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
BLAUW, DONKER, GEEL = (76, 170, 201), (11, 34, 54), (255, 205, 60)  # GEEL wordt niet meer gebruikt
MAANDEN = ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober',
           'november', 'december']


def font(dik, grootte):
    """Outfit (variabel lettertype, lijkt op de strakke letter uit de voorbeeldstories): Bold voor koppen,
    SemiBold voor de rest."""
    f = ImageFont.truetype(os.path.join(DOCS, 'fonts', 'Outfit.ttf'), grootte)
    f.set_variation_by_name('Bold' if dik else 'SemiBold')
    return f


# Is de plaats bekend (een stad of eiland dat iedereen kent), dan staat die groot in beeld (MIAMI i.p.v.
# VERENIGDE STATEN); anders het land (bijv. MALTA bij een onbekend dorpje). Silke, 14-12-2026.
BEKEND = {
    # Spanje
    'barcelona', 'madrid', 'malaga', 'málaga', 'sevilla', 'valencia', 'benidorm', 'salou', 'lloret de mar',
    'marbella', 'ibiza', 'mallorca', 'palma', 'palma de mallorca', 'menorca', 'tenerife', 'gran canaria',
    'lanzarote', 'fuerteventura', 'la palma',
    # Portugal
    'lissabon', 'porto', 'madeira', 'funchal', 'algarve', 'albufeira',
    # Italië
    'rome', 'milaan', 'venetië', 'florence', 'napels', 'sicilië', 'sardinië', 'gardameer',
    # Griekenland
    'athene', 'kreta', 'rhodos', 'kos', 'corfu', 'zakynthos', 'santorini', 'mykonos', 'lefkas', 'samos',
    # Turkije
    'istanbul', 'antalya', 'alanya', 'side', 'belek', 'bodrum', 'marmaris', 'kusadasi', 'kemer',
    # Egypte en Noord-Afrika
    'hurghada', 'sharm el sheikh', 'marsa alam', 'el gouna', 'makadi bay', 'luxor', 'marrakech', 'agadir',
    # Steden in Europa
    'parijs', 'londen', 'berlijn', 'praag', 'boedapest', 'wenen', 'kopenhagen', 'dubrovnik', 'split',
    # Verre reizen
    'dubai', 'abu dhabi', 'new york', 'miami', 'orlando', 'las vegas', 'los angeles', 'san francisco',
    'cancun', 'cancún', 'punta cana', 'bali', 'phuket', 'bangkok', 'zanzibar', 'kaapstad', 'tokio',
}


# Eilanden: ligt een (onbekende) plaats op een van deze eilanden, dan staat het eiland groot in plaats van het land
# (Silke 16-12: Ixia -> RHODOS). Het eiland halen we uit de link van de aanbieder (.../griekenland/rhodos/ixia/...).
EILANDEN = {
    'kreta': 'Kreta', 'rhodos': 'Rhodos', 'kos': 'Kos', 'corfu': 'Corfu', 'zakynthos': 'Zakynthos',
    'santorini': 'Santorini', 'mykonos': 'Mykonos', 'lefkas': 'Lefkas', 'samos': 'Samos', 'karpathos': 'Karpathos',
    'kefalonia': 'Kefalonia', 'lesbos': 'Lesbos', 'thassos': 'Thassos', 'chios': 'Chios', 'naxos': 'Naxos',
    'paros': 'Paros', 'skiathos': 'Skiathos', 'mallorca': 'Mallorca', 'ibiza': 'Ibiza', 'menorca': 'Menorca',
    'formentera': 'Formentera', 'tenerife': 'Tenerife', 'gran canaria': 'Gran Canaria', 'lanzarote': 'Lanzarote',
    'fuerteventura': 'Fuerteventura', 'la palma': 'La Palma', 'la gomera': 'La Gomera', 'madeira': 'Madeira',
    'sicilie': 'Sicilië', 'sardinie': 'Sardinië', 'elba': 'Elba', 'gozo': 'Gozo', 'djerba': 'Djerba',
    'bali': 'Bali', 'phuket': 'Phuket', 'koh samui': 'Koh Samui', 'zanzibar': 'Zanzibar', 'mauritius': 'Mauritius',
}


def eiland(d):
    """Het eiland waarop de deal ligt, uit het pad van de aanbieder-link; None als dat niet blijkt."""
    try:
        from prijscheck import bestemming
        url = bestemming(d.get('link')) or ''
    except Exception:
        return None
    from urllib.parse import urlparse
    delen = [p.lower().replace('-', ' ') for p in urlparse(url).path.split('/') if p]
    for p in delen[:-1]:  # het laatste stuk is het hotel zelf
        if p in EILANDEN:
            return EILANDEN[p]
    return None


def cruise(d):
    """Is de deal een cruise? (Silke 19-12: dat moet op de story staan)"""
    tekst = ' '.join([d.get('titel') or '', d.get('plaats') or ''] + list(d.get('themas') or [])).lower()
    return 'cruise' in tekst


def kop(d):
    """De grote tekst op story en Facebook-post: het eiland als de deal op een eiland ligt, anders de plaats als die
    bekend is, anders het land. (Eiland eerst: 'Las Vegas' op Tenerife moet TENERIFE worden.)"""
    plaats = (d.get('plaats') or '').strip()
    if cruise(d):
        return 'CRUISE'
    e = eiland(d)
    if e:
        return e.upper()
    return (plaats if plaats.lower().replace('-', ' ') in BEKEND else d['land']).upper()


def varianten(j):
    """De deal van de dag en de extra deals van die dag, als [(nummer, j)], met voor elke extra deal een j
    waarin 'deal' en 'teksten' die van de extra deal zijn."""
    uit = [(1, j)]
    for nr, e in enumerate(j.get('extra') or [], start=2):
        uit.append((nr, dict(j, deal=e['deal'], teksten=e.get('teksten') or {}, nr=nr)))
    return uit


def achtervoegsel(nr):
    return '' if nr == 1 else f'-{nr}'


DAGBESTAND = r'-\d{4}-\d{2}-\d{2}(-\d)?\.'


def opruimen(soort, ext, bewaar_dagen):
    """Bewaart van <soort>-<datum>[-n].<ext> alleen de laatste dagen, en haalt losse -n-bestanden van deals
    die er vandaag niet meer zijn weg."""
    bestanden = [p for p in glob.glob(os.path.join(MAP, f'{soort}-*.{ext}'))
                 if re.search(soort + DAGBESTAND + ext + '$', os.path.basename(p))]
    dagen = sorted({re.search(r'\d{4}-\d{2}-\d{2}', os.path.basename(p)).group() for p in bestanden})
    weg = set(dagen[:-bewaar_dagen])
    for p in bestanden:
        if re.search(r'\d{4}-\d{2}-\d{2}', os.path.basename(p)).group() in weg:
            os.remove(p)


def ruim_losse_op(namen, aantal):
    """Haalt story-3.jpg e.d. weg als er vandaag minder extra deals zijn."""
    for nr in range(aantal + 1, 10):
        for naam in namen:
            pad = os.path.join(MAP, naam.format(n=achtervoegsel(nr)))
            if os.path.exists(pad):
                os.remove(pad)


def eigen_foto(j):
    """Een zelf gekozen foto voor die dag (docs/deal-van-de-dag/foto-<datum>.jpg) gaat voor de foto uit de feed.
    Die hoort bij de deal van de dag zelf, niet bij de extra deals."""
    if j.get('nr', 1) > 1:
        return None
    pad = os.path.join(MAP, f'foto-{j["datum"]}.jpg')
    return Image.open(pad).convert('RGB') if os.path.exists(pad) else None


def foto_voor(j):
    return eigen_foto(j) or haal_foto(j['deal']['foto'])


def haal_foto(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (deal-van-de-dag story)'})
        with urllib.request.urlopen(req, timeout=30) as r:
            return Image.open(io.BytesIO(r.read())).convert('RGB')
    except Exception as e:
        print(f'Foto niet op te halen ({e}); reservefoto gebruikt.', file=sys.stderr)
        return Image.open(os.path.join(DOCS, 'img', 'kop-strand.jpg')).convert('RGB')


MODEL = os.path.join(HIER, 'modellen', 'scherper-x4.onnx')
_sessie = []


def ai_x4(img):
    """Maakt een foto 4x zo groot met Real-ESRGAN (scripts/modellen), zodat hij niet wazig wordt als hij
    flink vergroot moet worden. Geeft None als onnxruntime of het model er niet is."""
    try:
        import numpy as np
        import onnxruntime as ort
        if not _sessie:
            _sessie.append(ort.InferenceSession(MODEL, providers=['CPUExecutionProvider']))
        x = np.asarray(img.convert('RGB'), np.float32).transpose(2, 0, 1)[None] / 255
        y = _sessie[0].run(None, {'input': x})[0][0].transpose(1, 2, 0)
        return Image.fromarray((np.clip(y, 0, 1) * 255 + 0.5).astype(np.uint8))
    except Exception as e:
        print(f'Scherper vergroten lukt niet ({e}); gewone vergroting gebruikt.', file=sys.stderr)
        return None


def vul(img, b, h, scherp=True):
    """Schaal en snijd bij zodat het hele vlak gevuld is. Moet de foto flink vergroot worden (de feedfoto's zijn
    meestal maar 1200x800), dan wordt eerst het stuk dat in beeld komt met AI scherp vergroot."""
    s = max(b / img.width, h / img.height)
    bw, bh = b / s, h / s  # het stuk van de originele foto dat in beeld komt
    # afronding kan net een fractie buiten de foto uitkomen (bijv. x = -0.0000001): binnen de foto houden
    bw, bh = min(bw, img.width), min(bh, img.height)
    x, y = max(0.0, (img.width - bw) / 2), max(0.0, (img.height - bh) / 2)
    if scherp and s > 1.15:
        # een paar pixels marge, zodat de randen van het uitsnede net zo scherp worden als het midden
        m = 8
        x0, y0 = max(0, int(x) - m), max(0, int(y) - m)
        x1, y1 = min(img.width, int(x + bw + 1) + m), min(img.height, int(y + bh + 1) + m)
        groot = ai_x4(img.crop((x0, y0, x1, y1)))
        if groot is not None:
            f = groot.width / (x1 - x0)
            return groot.resize((b, h), Image.LANCZOS,
                                box=((x - x0) * f, (y - y0) * f, (x - x0 + bw) * f, (y - y0 + bh) * f))
    return img.resize((b, h), Image.LANCZOS, box=(x, y, x + bw, y + bh))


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
    korte subregel, blauwe prijsbalk (geen geel) en onderin veel ruimte voor de linksticker."""
    d = j['deal']
    plaats = (d.get('plaats') or d['land']).strip()
    doek = vul(foto_voor(j), B, H).convert('RGBA')

    # lichte donkere waas achter de tekst (midden)
    waas = Image.new('L', (1, H), 0)
    for y in range(H):
        midden = max(0, 1 - abs(y - 760) / 520)
        waas.putpixel((0, y), int(95 * midden ** 1.3))
    zwart = Image.new('RGBA', (B, H), (0, 0, 0, 255))
    doek.paste(zwart, (0, 0), waas.resize((B, H)))
    draw = ImageDraw.Draw(doek)

    # bestemming groot in hoofdletters (zo nodig over twee regels)
    titel = kop(d)
    f_titel = passend(draw, titel, True, 170, B - 120, minimaal=110)
    rijen = [titel]
    if draw.textlength(titel, font=f_titel) > B - 120:
        # lange landnaam (bijv. NOORD-MACEDONIË): over twee regels, ook bij een streepje; past het dan
        # nog niet, of is het één lang woord, dan wordt de letter kleiner tot hij op de foto past
        delen = titel.replace('-', '- ').split()
        if len(delen) > 1:
            midden = min(range(1, len(delen)), key=lambda i: abs(len(''.join(delen[:i])) - len(''.join(delen[i:]))))
            rijen = [' '.join(delen[:midden]).replace('- ', '-'), ' '.join(delen[midden:]).replace('- ', '-')]
        langste = max(rijen, key=lambda r: draw.textlength(r, font=f_titel))
        f_titel = passend(draw, langste, True, f_titel.size, B - 120, minimaal=50)
    y = 560
    for r in rijen:
        schaduwtekst(doek, ((B - draw.textlength(r, font=f_titel)) / 2, y), r, f_titel)
        y += int(f_titel.size * 1.05)

    # sterren van het hotel (Silke 14-12); bij 5 sterren ook een 'LUXE'-label erachter
    s = int(d.get('sterren') or 0)
    if s >= 3:
        r_ster, stap = 30, 72
        breed = s * stap - (stap - 2 * r_ster)
        f_luxe = font(True, 40)
        luxe_b = (draw.textlength('LUXE', font=f_luxe) + 56 + 24) if s >= 5 else 0
        x = (B - breed - luxe_b) / 2 + r_ster
        y += 12
        for i in range(s):
            ster(draw, x + i * stap + 2, y + r_ster + 3, r_ster, (0, 0, 0, 90))  # zachte schaduw
            ster(draw, x + i * stap, y + r_ster, r_ster, 'white')
        if s >= 5:
            a_, d_ = f_luxe.getmetrics()
            px = x - r_ster + breed + 24
            py = y + r_ster - (a_ + d_ + 20) / 2
            draw.rounded_rectangle((px, py, px + luxe_b - 24, py + a_ + d_ + 20), radius=(a_ + d_ + 20) // 2,
                                   fill='white')
            draw.text((px + 28, py + 10), 'LUXE', font=f_luxe, fill=(25, 150, 230))
        y += 2 * r_ster + 18

    # subregel: verzorging + vlucht (de bestemming staat al groot)
    v = (d.get('verzorging') or '').strip()
    sub = (v + (' incl. vlucht' if d.get('vlucht') else '')) if v else ('Incl. vlucht' if d.get('vlucht') else plaats)
    if cruise(d):
        # route uit de titel, bijv. 'Cruise langs de Spaanse & Portugese kust' -> 'Langs de Spaanse & Portugese kust'
        route = re.sub(r'^\s*cruise\s*', '', d.get('titel') or '', flags=re.I).strip()
        sub = route or sub
    sub = sub[0].upper() + sub[1:]
    f_sub = passend(draw, sub, False, 66, B - 140, minimaal=44)
    y += 10
    schaduwtekst(doek, ((B - draw.textlength(sub, font=f_sub)) / 2, y), sub, f_sub, blur=8)
    y += f_sub.size + 50

    # blauwe prijsbalk
    prijs = f'{d["dagen"]} dagen {'vanaf' if d.get('vanaf') else 'voor'} {euro(d["prijs"])}'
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
    alle = varianten(j)
    for nr, jj in alle:
        n = achtervoegsel(nr)
        pad_dag = os.path.join(MAP, f'story-{j["datum"]}{n}.jpg')
        if os.path.exists(pad_dag) and os.environ.get('OPNIEUW') != '1':
            print(f'Story {nr} van vandaag bestaat al.')
            continue
        img = maak(jj)
        for pad in (pad_dag, os.path.join(MAP, f'story{n}.jpg')):
            img.save(pad, 'JPEG', quality=94, subsampling=0, optimize=True, progressive=True)
        print(f'Story gemaakt: {pad_dag}')
    ruim_losse_op(['story{n}.jpg'], len(alle))
    opruimen('story', 'jpg', 14)


if __name__ == '__main__':
    main()
