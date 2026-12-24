"""Affiliate-links verbergen in de openbare bestanden (docs/, via GitHub Pages en de openbare repo te lezen).

Waarom (Silke, 23-12-2026): kliks uit China bij Corendon / By June. Bots lezen deals.json en de archieven en openen
elke link die ze vinden. Daarom staat in de gepubliceerde bestanden bij een deal alleen de gewone link van de
aanbieder (link) en de affiliate-link versleuteld (uit). docs/uitlink.js zet die pas om bij een echte klik.

    python scripts/links_verbergen.py dicht   # voor het opslaan: affiliate-links -> gewone link + versleuteld
    python scripts/links_verbergen.py open    # na het uitchecken: alles weer terug, zodat de scripts werken zoals altijd

Versleuteling: de link achterstevoren, dan base64. Geen echte beveiliging, maar een bot die naar 'https://' zoekt,
vindt niets meer. Moet gelijk blijven aan ontsleutel() in docs/uitlink.js.
Een veld X met een affiliate-link wordt X = gewone link plus X_uit = versleuteld; het veld 'link' krijgt 'uit'.
"""
import base64
import glob
import json
import os
import re
import sys
from urllib.parse import parse_qs, unquote, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prijscheck import bestemming  # noqa: E402

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs')
NETWERK = re.compile(r'(^|\.)(ds1\.nl|lt45\.net|bdt9\.net|daisycon\.io|tradedoubler\.com|tradetracker\.(?:net|com)|awin1\.com|'
                     r'dpbolvw\.net|anrdoezrs\.net|jdoqocy\.com|tkqlhce\.com|kqzyfj\.com|glp8\.net|pzz\.to|pzz\.io)$', re.I)
TRADETRACKER = {'20132': 'https://www.landal.nl', '14392': 'https://www.trivago.nl', '32870': 'https://www.belvilla.nl',
                '35596': 'https://www.zoover.nl'}
AFBEELDING = re.compile(r'\.(jpe?g|png|gif|webp|svg)(\?|$)', re.I)


def is_affiliate(link):
    if not isinstance(link, str) or not link.startswith('http') or AFBEELDING.search(link):
        return False
    u = urlparse(link)
    host = u.hostname or ''
    return bool(NETWERK.search(host) or host.startswith('referral.') or 'tt' in parse_qs(u.query))


def schoon(link):
    """De gewone pagina van de aanbieder ('' als die niet te achterhalen is)."""
    s = bestemming(link)
    if s and not is_affiliate(s):
        return s
    u = urlparse(link)
    host = u.hostname or ''
    q = parse_qs(u.query)
    thuis = ''
    if host.startswith('referral.'):
        thuis = 'https://www.' + host[len('referral.'):]
    elif host.endswith('tradetracker.net') and q.get('c', [''])[0] in TRADETRACKER:
        thuis = TRADETRACKER[q['c'][0]]
    elif not NETWERK.search(host):
        thuis = f'{u.scheme}://{u.netloc}'
    for k in ('u', 'r', 'url'):
        v = unquote(q.get(k, [''])[0])
        if v.startswith('/') and thuis:
            return thuis + v
    return thuis + '/' if thuis else ''


def versleutel(link):
    return base64.b64encode(link[::-1].encode('utf-8')).decode('ascii')


def ontsleutel(tekst):
    return base64.b64decode(tekst).decode('utf-8')[::-1]


def uit_veld(k):
    return 'uit' if k == 'link' else k + '_uit'


def dicht(o):
    """Geeft True als er iets veranderd is."""
    veranderd = False
    if isinstance(o, dict):
        for k in list(o.keys()):
            v = o[k]
            if isinstance(v, str) and is_affiliate(v):
                o[k] = schoon(v)
                o[uit_veld(k)] = versleutel(v)
                veranderd = True
            elif isinstance(v, (dict, list)):
                veranderd = dicht(v) or veranderd
    elif isinstance(o, list):
        for v in o:
            veranderd = dicht(v) or veranderd
    return veranderd


def open_(o):
    veranderd = False
    if isinstance(o, dict):
        for k in list(o.keys()):
            v = o[k]
            basis = 'link' if k == 'uit' else (k[:-4] if k.endswith('_uit') else None)
            if basis and isinstance(v, str) and basis in o:
                try:
                    o[basis] = ontsleutel(v)
                except Exception:
                    continue
                del o[k]
                veranderd = True
            elif isinstance(v, (dict, list)):
                veranderd = open_(v) or veranderd
    elif isinstance(o, list):
        for v in o:
            veranderd = open_(v) or veranderd
    return veranderd


def stijl(tekst):
    """Schrijf het bestand terug in dezelfde stijl (compact of ingesprongen) als het was."""
    if tekst.lstrip().startswith('{\n') or tekst.lstrip().startswith('[\n'):
        m = re.match(r'[\[{]\n( +)', tekst.lstrip())
        return {'indent': len(m.group(1)) if m else 1}
    return {'separators': (',', ':')}


def main():
    modus = sys.argv[1] if len(sys.argv) > 1 else ''
    if modus not in ('dicht', 'open'):
        sys.exit('Gebruik: links_verbergen.py dicht|open')
    stap = dicht if modus == 'dicht' else open_
    aantal = 0
    for pad in sorted(glob.glob(os.path.join(DOCS, '**', '*.json'), recursive=True)):
        with open(pad, encoding='utf-8') as fh:
            tekst = fh.read()
        try:
            data = json.loads(tekst)
        except ValueError:
            continue
        if stap(data):
            with open(pad, 'w', encoding='utf-8') as fh:
                json.dump(data, fh, ensure_ascii=False, **stijl(tekst))
                if tekst.endswith('\n'):
                    fh.write('\n')
            aantal += 1
    print(f'links_verbergen {modus}: {aantal} bestanden aangepast')


if __name__ == '__main__':
    main()
