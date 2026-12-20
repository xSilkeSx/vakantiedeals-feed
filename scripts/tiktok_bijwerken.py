"""Werkt het TikTok-blok op de site bij (docs/tiktok.json + docs/tiktok/<id>.jpg).

Leest de openbare TikTok-embedpagina van het account, zoekt daar de nieuwste
filmpjes in en zet nieuwe filmpjes bovenaan, met een titel uit de beschrijving
en de cover als jpg. Titels die al in tiktok.json staan blijven zoals ze zijn
(die kun je dus met de hand mooier maken). Lukt het ophalen niet, dan blijft
alles van gisteren staan.
"""
import io, json, os, re, sys, urllib.request
from datetime import datetime, timezone

ACCOUNT = 'vakantiedeals.voorjou'
MAX = 15
HIER = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HIER, '..', 'docs')
JSON_PAD = os.path.join(DOCS, 'tiktok.json')
COVER_MAP = os.path.join(DOCS, 'tiktok')
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0 Safari/537.36')


def haal(url, binair=False):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'nl-NL,nl;q=0.9'})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    return data if binair else data.decode('utf-8', 'replace')


def json_blokken(html):
    """Alle JSON-blokken uit <script>-tags van de pagina."""
    for m in re.finditer(r'<script[^>]*>(.*?)</script>', html, re.S):
        tekst = m.group(1).strip()
        if not tekst.startswith(('{', '[')):
            continue
        try:
            yield json.loads(tekst)
        except ValueError:
            pass


def zoek_videos(obj, uit):
    """Zoekt recursief naar objecten die op een TikTok-filmpje lijken."""
    if isinstance(obj, dict):
        vid = str(obj.get('id') or obj.get('itemId') or obj.get('videoId') or '')
        if re.fullmatch(r'\d{17,20}', vid):
            v = uit.setdefault(vid, {})
            for k in ('desc', 'description', 'title', 'caption'):
                if isinstance(obj.get(k), str) and obj[k].strip() and not v.get('desc'):
                    v['desc'] = obj[k].strip()
            cover = vind_cover(obj)
            if cover and not v.get('cover'):
                v['cover'] = cover
            if obj.get('imagePost') or obj.get('photoMode') or obj.get('isPhoto'):
                v['foto'] = True
        for w in obj.values():
            zoek_videos(w, uit)
    elif isinstance(obj, list):
        for w in obj:
            zoek_videos(w, uit)


def vind_cover(obj):
    for k in ('originCover', 'cover', 'coverUrl', 'dynamicCover', 'thumbnail_url', 'thumbnailUrl', 'coverImg'):
        w = obj.get(k)
        if isinstance(w, list) and w:
            w = w[0]
        if isinstance(w, dict):
            w = w.get('url') or (w.get('url_list') or [None])[0]
        if isinstance(w, str) and w.startswith('http'):
            return w
    video = obj.get('video')
    if isinstance(video, dict):
        return vind_cover(video)
    return None


def maak_titel(desc):
    """Eerste echte zin van de beschrijving, zonder hashtags en zonder 'laat een comment achter'."""
    t = re.sub(r'#\S+', '', desc or '')
    stukken = []
    for regel in t.splitlines():
        # knip na . ! ? plus eventuele emoji's erachter
        stukken += [z.strip() for z in re.findall(r'.*?[.!?]+(?:\s*[^\w\s€,.!?&()-]+)*(?=\s|$)|.+$', regel.strip()) if z.strip()]
    weg = re.compile(r'comment|linkje|de link|sla op|interesse|tag iemand|stuur|dm ', re.I)
    goed = [z for z in stukken if not weg.search(z) and len(re.findall(r'[A-Za-zÀ-ÿ]{2,}', z)) >= 2]
    titel = re.sub(r'\s+', ' ', (goed or [''])[0]).strip(' -–')
    if len(titel) > 80:
        titel = titel[:77].rsplit(' ', 1)[0] + '…'
    return titel


def datum_uit_id(vid):
    return datetime.fromtimestamp(int(vid) >> 32, tz=timezone.utc).strftime('%Y-%m-%d')


def bewaar_cover(url, vid):
    from PIL import Image
    im = Image.open(io.BytesIO(haal(url, binair=True))).convert('RGB')
    w, h = im.size
    # zelfde 3:4-uitsnede als de kaarten, iets boven het midden
    if w / h > 3 / 4:
        nw = int(h * 3 / 4); x = (w - nw) // 2; im = im.crop((x, 0, x + nw, h))
    else:
        nh = int(w * 4 / 3); y = max(0, int((h - nh) * 0.45)); im = im.crop((0, y, w, y + nh))
    im.thumbnail((504, 672))
    os.makedirs(COVER_MAP, exist_ok=True)
    im.save(os.path.join(COVER_MAP, vid + '.jpg'), quality=86)


def main():
    with open(JSON_PAD, encoding='utf-8') as f:
        data = json.load(f)
    bekend = {v['id']: v for v in data.get('videos', [])}

    try:
        html = haal('https://www.tiktok.com/embed/@' + ACCOUNT)
    except Exception as e:
        print('TikTok-embedpagina niet bereikbaar:', e); return
    gevonden = {}
    for blok in json_blokken(html):
        zoek_videos(blok, gevonden)
    links = {}
    for soort, vid in re.findall(r'/@%s/(video|photo)/(\d{17,20})' % re.escape(ACCOUNT), html):
        links[vid] = soort
    # alleen echte filmpjes: met een link ernaartoe of met een cover (geen account-id e.d.)
    gevonden = {vid: info for vid, info in gevonden.items() if vid in links or info.get('cover')}
    for vid, soort in links.items():
        gevonden.setdefault(vid, {})
        if soort == 'photo':
            gevonden[vid]['foto'] = True
    print('Gevonden op TikTok:', len(gevonden), 'filmpjes')
    if not gevonden:
        print('Niets gevonden (pagina veranderd of geblokkeerd); tiktok.json blijft zoals hij was.')
        return

    nieuw = 0
    for vid, info in gevonden.items():
        if vid in bekend:
            continue
        if not info.get('desc') or not info.get('cover'):
            # per filmpje de embedpagina proberen voor beschrijving en cover
            try:
                extra = {}
                for blok in json_blokken(haal('https://www.tiktok.com/embed/v2/' + vid)):
                    zoek_videos(blok, extra)
                for k, w in extra.get(vid, {}).items():
                    info.setdefault(k, w)
            except Exception as e:
                print('  embed van', vid, 'mislukt:', e)
        titel = maak_titel(info.get('desc', ''))
        if not titel:
            print('  overgeslagen (geen beschrijving):', vid); continue
        if info.get('cover'):
            try:
                bewaar_cover(info['cover'], vid)
            except Exception as e:
                print('  cover van', vid, 'mislukt:', e)
        if not os.path.exists(os.path.join(COVER_MAP, vid + '.jpg')):
            print('  overgeslagen (geen cover):', vid); continue
        v = {'id': vid, 'titel': titel, 'datum': datum_uit_id(vid)}
        if info.get('foto'):
            v['foto'] = True
        bekend[vid] = v
        nieuw += 1
        print('  nieuw:', v['datum'], titel)

    videos = sorted(bekend.values(), key=lambda v: int(v['id']), reverse=True)[:MAX]
    houden = {v['id'] for v in videos}
    for naam in os.listdir(COVER_MAP):
        if naam.endswith('.jpg') and naam[:-4] not in houden:
            os.remove(os.path.join(COVER_MAP, naam))
    data['videos'] = videos
    with open(JSON_PAD, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(nieuw, 'nieuwe filmpjes toegevoegd;', len(videos), 'in het blok.')


if __name__ == '__main__':
    sys.exit(main())
