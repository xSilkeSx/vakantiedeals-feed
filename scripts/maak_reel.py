"""Maakt van de deal van de dag een korte TikTok-video / Instagram reel (1080x1920, MP4, ca. 14 sec.).

Stijl zoals de eigen reels: echte videobeelden van de bestemming over het hele beeld (gratis stockvideo's
van Pexels, mag zonder naamsvermelding gebruikt worden), met blauwe tekstblokjes (witte letters) die na
elkaar in beeld komen. Zonder Pexels-sleutel (geheim PEXELS_KEY) of als er niets gevonden wordt, valt hij
terug op de foto van de deal die langzaam inzoomt. Er zit een stil geluidsspoor onder:
muziek voeg je zelf toe in TikTok of Instagram.

Leest docs/deal-van-de-dag.json en schrijft:
- docs/deal-van-de-dag/reel.mp4              (altijd de reel van vandaag)
- docs/deal-van-de-dag/reel-<datum>.mp4      (de laatste 7 dagen blijven bewaard)
- docs/deal-van-de-dag/reel-tekst.txt        (bijschrift met hashtags om te plakken)
Voor de 2e en 3e deal van de dag komt er -2 / -3 achter de naam: reel-2.mp4, reel-tekst-2.txt, enz.
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from maak_story import DOCS, MAP, achtervoegsel, euro, eigen_foto, font, haal_foto, opruimen, ruim_losse_op, varianten  # noqa: E402

B, H = 1080, 1920
FPS = 30
BLAUW = (25, 150, 230)
STER = (255, 200, 40)
BEWAAR = 7


# ---------- teksten ----------

def scenes(d):
    """De tekstblokjes, in volgorde. Elk blok is een lijst regels; '*' in een regel wordt een sterretje."""
    plaats = (d.get('plaats') or d['land']).strip()
    land = d['land'].strip()
    in_op = 'op' if re.search(r'canaria|tenerife|lanzarote|fuerteventura|mallorca|ibiza|kreta|rhodos|kos|'
                              r'cyprus|malta|bonaire|aruba|curacao|curaçao|sicilie|sicilië|sardinie|sardinië|'
                              r'corfu|zakynthos|madeira|bali|mauritius|lefkas|samos|menorca', plaats, re.I) else 'in'
    s = int(d.get('sterren') or 0)
    eerste = [f'{d["dagen"]} dagen naar een' + (' luxe' if s >= 5 else ''), f'{s} * hotel {in_op} {plaats}'] if s >= 3 else \
             [f'{d["dagen"]} dagen naar', f'{plaats}, {land}' if plaats != land else plaats]
    v = (d.get('verzorging') or '').strip()
    tweede = []
    if v and v.lower() not in ('logies', 'alleen verblijf'):
        tweede.append(v[0].upper() + v[1:])
    if d.get('vlucht'):
        lh = (d.get('luchthaven') or '').strip()
        tweede.append(f'Incl. vlucht vanaf {lh}' if lh else 'Inclusief vluchten')
    blokken = [eerste]
    if tweede:
        blokken.append(tweede)
    blokken.append(['Vanaf maar' if d.get('vanaf') else 'Voor maar', f'{euro(d["prijs"]).replace(",-", "")}!'])
    blokken.append(['Comment LINK', 'en wij sturen je de deal'])
    return blokken


def bijschrift(d):
    plaats = (d.get('plaats') or d['land']).strip()
    s = int(d.get('sterren') or 0)
    regels = [f'{d["dagen"]} dagen naar {plaats} {'vanaf' if d.get('vanaf') else 'voor'} {euro(d["prijs"]).replace(",-", "")}? 😱 Het kan echt! '
              f'Laat een comment achter & wij sturen de link van deze deal naar je toe ☀️', '']
    if d.get('vlucht'):
        regels.append('✈️ Inclusief vluchten')
    v = (d.get('verzorging') or '').strip()
    if v and v.lower() not in ('logies', 'alleen verblijf'):
        regels.append(f'🍹 {v[0].upper() + v[1:]}')
    if s:
        regels.append(f'⭐️ {s} sterren')
    regels.append('')
    tag = lambda t: '#' + re.sub(r'[^a-z0-9]', '', t.lower().replace('ë', 'e').replace('ï', 'i').replace('ç', 'c'))
    tags = [tag(plaats), tag('vakantie' + d['land']), '#goedkopevakantie', '#dealvandedag', '#vakantiedeal']
    if 'lastminute' in (d.get('themas') or []):
        tags.append('#lastminutedeal')
    if 'allinclusive' in (d.get('themas') or []):
        tags.append('#allinclusive')
    regels.append(' '.join(dict.fromkeys(tags)))
    return '\n'.join(regels) + '\n'


# ---------- tekenen ----------

def ster(draw, cx, cy, r, kleur):
    pt = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pt.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    draw.polygon(pt, fill=kleur)


def regelbreedte(draw, tekst, f):
    """Breedte van een regel waarin '*' een sterretje (zo breed als de lettergrootte) is."""
    delen = tekst.split('*')
    return sum(draw.textlength(p, font=f) for p in delen) + (len(delen) - 1) * f.size


def tekstblok(regels, groot=False):
    """Blauwe blokjes zoals de Instagram/TikTok-tekst 'met achtergrond': elke regel een eigen afgerond vlak."""
    f = font(groot, 92 if groot else 66)
    meet = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    while max(regelbreedte(meet, r, f) for r in regels) > B - 160 and f.size > 40:
        f = font(groot, f.size - 4)
    a, dd = f.getmetrics()
    px, py = 26, 8
    rij_h = a + dd + 2 * py - 6
    breed = [regelbreedte(meet, r, f) for r in regels]
    w, h = int(max(breed) + 2 * px + 4), int(rij_h * len(regels) + 6)
    laag = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(laag)
    for i, (r, bw) in enumerate(zip(regels, breed)):
        x0 = (w - bw) / 2 - px
        y0 = i * rij_h
        draw.rounded_rectangle((x0, y0, x0 + bw + 2 * px, y0 + rij_h + 6), radius=16, fill=BLAUW)
    for i, (r, bw) in enumerate(zip(regels, breed)):
        x = (w - bw) / 2
        y = i * rij_h + py
        for j, deel in enumerate(r.split('*')):
            if j:
                ster(draw, x + f.size / 2, y + a * 0.6, f.size * 0.42, STER)
                x += f.size
            draw.text((x, y), deel, font=f, fill='white')
            x += draw.textlength(deel, font=f)
    return laag


def achtergronden(foto):
    """Geeft een functie die voor tijdstip t (0..1) het beeld zonder tekst geeft.

    Grote foto: over het hele beeld, langzaam inzoomen en een stukje opzij.
    Kleine foto (de meeste feeds geven ca. 600 px breed): vervaagde versie over het hele beeld en de scherpe
    foto groot in het midden, die langzaam inzoomt. Zo blijft hij scherp genoeg."""
    schaal_vol = max(B / foto.width, H / foto.height)
    if schaal_vol <= 2.2:
        def beeld(t):
            z = 1.0 + 0.12 * t
            bw, bh = B / (schaal_vol * z), H / (schaal_vol * z)
            cx = foto.width / 2 + (foto.width - bw) / 2 * (0.6 * t - 0.3)
            cy = foto.height / 2
            box = (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)
            return foto.resize((B, H), Image.BICUBIC, box=box)
        return beeld

    s = max(B / foto.width, H / foto.height)
    bg = foto.resize((round(foto.width * s), round(foto.height * s)), Image.BICUBIC)
    x, y = (bg.width - B) // 2, (bg.height - H) // 2
    bg = bg.crop((x, y, x + B, y + H)).filter(ImageFilter.GaussianBlur(40))
    bg = Image.blend(bg, Image.new('RGB', (B, H), (0, 0, 0)), 0.25)
    # voorgrond: hoog genoeg om het grootste deel van het scherm te vullen, maar niet té ver opgeschaald
    fh = min(int(H * 0.62), int(foto.height * 2.6))
    fw = int(fh * foto.width / foto.height)
    if fw < B:
        fw, fh = B, int(B * foto.height / foto.width)
    groot = foto.resize((fw, fh), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 60, 2))
    vw = min(fw, B)  # zichtbaar deel

    def beeld(t):
        z = 1.0 + 0.10 * t
        bw, bh = vw / z, fh / z
        cx = fw / 2 + (fw - bw) / 2 * (0.7 * t - 0.35)
        box = (cx - bw / 2, fh / 2 - bh / 2, cx + bw / 2, fh / 2 + bh / 2)
        voor = groot.resize((vw, fh), Image.BICUBIC, box=box)
        doek = bg.copy()
        doek.paste(voor, ((B - vw) // 2, (H - fh) // 2 - 60))
        return doek
    return beeld


# ---------- stockvideo's (Pexels) ----------

GEBRUIKT = os.path.join(MAP, 'reel-videos.json')   # recent gebruikte video's, zodat ze niet steeds terugkomen
ENGELS = {'turkije': 'turkey', 'spanje': 'spain', 'griekenland': 'greece', 'egypte': 'egypt', 'italie': 'italy',
          'italië': 'italy', 'portugal': 'portugal', 'kroatie': 'croatia', 'kroatië': 'croatia', 'cyprus': 'cyprus',
          'tunesie': 'tunisia', 'tunesië': 'tunisia', 'marokko': 'morocco', 'kaapverdie': 'cape verde',
          'kaapverdië': 'cape verde', 'frankrijk': 'france', 'oostenrijk': 'austria', 'duitsland': 'germany',
          'nederland': 'netherlands', 'engeland': 'england', 'hongarije': 'hungary', 'tsjechie': 'prague',
          'tsjechië': 'prague', 'thailand': 'thailand', 'indonesie': 'bali', 'indonesië': 'bali', 'malediven': 'maldives',
          'curacao': 'curacao', 'curaçao': 'curacao', 'dominicaanse republiek': 'dominican republic',
          'verenigde arabische emiraten': 'dubai', 'mexico': 'cancun', 'verenigde staten': 'usa', 'japan': 'japan',
          'vietnam': 'vietnam', 'sri lanka': 'sri lanka', 'mauritius': 'mauritius', 'gambia': 'gambia',
          'oman': 'oman', 'qatar': 'doha', 'malta': 'malta', 'bonaire': 'bonaire', 'aruba': 'aruba'}


def pexels(zoek, sleutel):
    url = 'https://api.pexels.com/videos/search?' + urllib.parse.urlencode(
        {'query': zoek, 'orientation': 'portrait', 'size': 'medium', 'per_page': 15})
    req = urllib.request.Request(url, headers={'Authorization': sleutel, 'User-Agent': 'deal-van-de-dag reel'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r).get('videos', [])


def kies_videos(d, aantal=3):
    """Zoekt staande video's van de plaats, anders van het land. Geeft een lijst lokale bestanden."""
    sleutel = os.environ.get('PEXELS_KEY', '').strip()
    if not sleutel:
        print('Geen PEXELS_KEY: reel met de foto van de deal.', file=sys.stderr)
        return []
    try:
        gebruikt = json.load(open(GEBRUIKT, encoding='utf-8'))
    except Exception:
        gebruikt = []
    plaats = (d.get('plaats') or '').strip()
    land = ENGELS.get(d['land'].strip().lower(), d['land'].strip())
    zoektermen = [f'{plaats} beach', plaats, f'{land} beach', f'{land} travel', land] if plaats else \
                 [f'{land} beach', f'{land} travel', land]
    gekozen, ids = [], set()
    for zoek in dict.fromkeys(z for z in zoektermen if z):
        try:
            videos = pexels(zoek, sleutel)
        except Exception as e:
            print(f'Pexels-zoekopdracht "{zoek}" mislukt: {e}', file=sys.stderr)
            continue
        for v in videos:
            if v['id'] in ids or v['id'] in gebruikt or v.get('duration', 0) < 4:
                continue
            files = [f for f in v.get('video_files', []) if f.get('height') and f.get('width')
                     and f['height'] > f['width'] and f.get('file_type') == 'video/mp4']
            if not files:
                continue
            # het kleinste bestand dat nog minstens 1920 hoog is, anders het grootste
            groot = [f for f in files if f['height'] >= 1920]
            f = min(groot, key=lambda f: f['height']) if groot else max(files, key=lambda f: f['height'])
            gekozen.append((v['id'], f['link']))
            ids.add(v['id'])
            if len(gekozen) >= aantal:
                break
        if len(gekozen) >= aantal:
            break
    paden = []
    for i, (vid, link) in enumerate(gekozen):
        pad = os.path.join(tempfile.gettempdir(), f'reel-{vid}.mp4')
        try:
            req = urllib.request.Request(link, headers={'User-Agent': 'Mozilla/5.0 (deal-van-de-dag reel)'})
            with urllib.request.urlopen(req, timeout=120) as r, open(pad, 'wb') as fh:
                shutil.copyfileobj(r, fh)
            paden.append(pad)
            gebruikt.append(vid)
        except Exception as e:
            print(f'Video {vid} niet te downloaden: {e}', file=sys.stderr)
    if paden:
        with open(GEBRUIKT, 'w', encoding='utf-8') as fh:
            json.dump(gebruikt[-200:], fh)
    print(f'{len(paden)} stockvideo(s) gebruikt van Pexels.')
    return paden


def video_frames(paden, duur):
    """Leest de video's na elkaar in als 1080x1920 beelden (bijgesneden), samen precies 'duur' seconden."""
    per = duur / len(paden)
    invoer, filters = [], []
    for i, p in enumerate(paden):
        invoer += ['-stream_loop', '-1', '-t', f'{per:.3f}', '-i', p]
        filters.append(f'[{i}:v]scale={B}:{H}:force_original_aspect_ratio=increase,crop={B}:{H},'
                       f'fps={FPS},setsar=1,format=rgb24[v{i}]')
    filters.append(''.join(f'[v{i}]' for i in range(len(paden))) + f'concat=n={len(paden)}:v=1:a=0[uit]')
    proc = subprocess.Popen(['ffmpeg', '-loglevel', 'error', *invoer, '-filter_complex', ';'.join(filters),
                             '-map', '[uit]', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                            stdout=subprocess.PIPE)
    grootte = B * H * 3
    laatste = None
    try:
        while True:
            buf = proc.stdout.read(grootte)
            if len(buf) < grootte:
                break
            laatste = Image.frombytes('RGB', (B, H), buf)
            yield laatste
        while laatste is not None:   # mocht de video iets te kort zijn: laatste beeld vasthouden
            yield laatste
    finally:
        proc.kill()
        proc.wait()


def maak(j, uit):
    d = j['deal']
    blokken = scenes(d)
    duur = [3.5] * len(blokken)
    duur[-1] = 3.0
    totaal = sum(duur)
    lagen = [tekstblok(b, groot=(i == len(blokken) - 2)) for i, b in enumerate(blokken)]
    starts = [sum(duur[:i]) for i in range(len(duur))]
    eigen = eigen_foto(j)
    videos = None if eigen else kies_videos(d)  # zelf gekozen foto gaat voor de stockvideo's
    if videos:
        bron = video_frames(videos, totaal)
        volgende = lambda i, n: next(bron)
    else:
        beeld = achtergronden(eigen or haal_foto(d['foto']))
        volgende = lambda i, n: beeld(i / (n - 1))

    proc = subprocess.Popen(
        ['ffmpeg', '-y', '-loglevel', 'error',
         '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{B}x{H}', '-r', str(FPS), '-i', '-',
         '-f', 'lavfi', '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100',
         '-shortest', '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-pix_fmt', 'yuv420p',
         '-profile:v', 'high', '-movflags', '+faststart', '-c:a', 'aac', '-b:a', '128k', uit],
        stdin=subprocess.PIPE)
    n = int(totaal * FPS)
    for i in range(n):
        t = i / FPS
        doek = volgende(i, n).convert('RGBA')
        k = max(x for x in range(len(starts)) if starts[x] <= t)
        laag = lagen[k]
        # kort 'ploppen': klein beginnen en net iets te groot, dan op maat
        dt = t - starts[k]
        p = min(1.0, dt / 0.25)
        s = 0.6 + 0.4 * (1 - (1 - p) ** 3) + 0.05 * math.sin(math.pi * p)
        if s != 1.0:
            laag_s = laag.resize((max(1, int(laag.width * s)), max(1, int(laag.height * s))), Image.BICUBIC)
        else:
            laag_s = laag
        x = (B - laag_s.width) // 2
        y = int(H * 0.40) - laag_s.height // 2
        doek.alpha_composite(laag_s, (x, y))
        proc.stdin.write(doek.convert('RGB').tobytes())
    if videos:
        bron.close()
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit('ffmpeg is mislukt')


def main():
    j = json.load(open(os.path.join(DOCS, 'deal-van-de-dag.json'), encoding='utf-8'))
    os.makedirs(MAP, exist_ok=True)
    alle = varianten(j)
    for nr, jj in alle:
        n = achtervoegsel(nr)
        pad_dag = os.path.join(MAP, f'reel-{j["datum"]}{n}.mp4')
        if os.path.exists(pad_dag) and os.environ.get('OPNIEUW') != '1':
            print(f'Reel {nr} van vandaag bestaat al.')
            continue
        maak(jj, pad_dag)
        shutil.copyfile(pad_dag, os.path.join(MAP, f'reel{n}.mp4'))
        with open(os.path.join(MAP, f'reel-tekst{n}.txt'), 'w', encoding='utf-8') as fh:
            fh.write(bijschrift(jj['deal']))
        print(f'Reel gemaakt: {pad_dag}')
    ruim_losse_op(['reel{n}.mp4', 'reel-tekst{n}.txt'], len(alle))
    opruimen('reel', 'mp4', BEWAAR)


if __name__ == '__main__':
    main()
