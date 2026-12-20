"""Dagelijkse tekst voor het Instagram-kanaal (uitzendkanaal) van Vakantiedeals voor jou.

Silke 20-12: elke dag een tekst voor het kanaal met de deals van vandaag (de 3 deals van de dag + de extra social deal),
met ⭐ in plaats van * bij de sterren en zonder slotvraag.

Leest docs/deal-van-de-dag.json en docs/social-deal.json en schrijft docs/kanaal/kanaal-tekst.txt
(+ kanaal-tekst-<datum>.txt, de laatste 14 dagen). Alleen deals van vandaag komen erin.
"""
import glob
import json
import os
import re
import unicodedata
from datetime import datetime
from zoneinfo import ZoneInfo

DOCS = os.path.join(os.path.dirname(__file__), '..', 'docs')
MAP = os.path.join(DOCS, 'kanaal')
DVDD = 'vakantiedealsvoorjou.nl/deal-van-de-dag'
SOCIAL = 'vakantiedealsvoorjou.nl/gezien-op-de-socials'
BEWAAR = 14

MAANDEN = ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober',
           'november', 'december']

# landnaam (zonder accenten, kleine letters) -> ISO-code voor de vlag-emoji
LANDCODES = {
    'spanje': 'ES', 'portugal': 'PT', 'italie': 'IT', 'griekenland': 'GR', 'turkije': 'TR', 'cyprus': 'CY',
    'malta': 'MT', 'kroatie': 'HR', 'frankrijk': 'FR', 'duitsland': 'DE', 'oostenrijk': 'AT', 'zwitserland': 'CH',
    'belgie': 'BE', 'nederland': 'NL', 'engeland': 'GB', 'verenigd koninkrijk': 'GB', 'ierland': 'IE',
    'hongarije': 'HU', 'tsjechie': 'CZ', 'polen': 'PL', 'bulgarije': 'BG', 'albanie': 'AL', 'montenegro': 'ME',
    'slovenie': 'SI', 'denemarken': 'DK', 'noorwegen': 'NO', 'zweden': 'SE', 'finland': 'FI', 'ijsland': 'IS',
    'egypte': 'EG', 'marokko': 'MA', 'tunesie': 'TN', 'gambia': 'GM', 'kaapverdie': 'CV', 'mauritius': 'MU',
    'seychellen': 'SC', 'tanzania': 'TZ', 'kenia': 'KE', 'zuid afrika': 'ZA', 'thailand': 'TH', 'indonesie': 'ID',
    'vietnam': 'VN', 'maleisie': 'MY', 'sri lanka': 'LK', 'malediven': 'MV', 'japan': 'JP', 'india': 'IN',
    'verenigde arabische emiraten': 'AE', 'qatar': 'QA', 'oman': 'OM', 'jordanie': 'JO', 'israel': 'IL',
    'curacao': 'CW', 'aruba': 'AW', 'bonaire': 'BQ', 'dominicaanse republiek': 'DO', 'mexico': 'MX', 'cuba': 'CU',
    'jamaica': 'JM', 'verenigde staten': 'US', 'canada': 'CA', 'brazilie': 'BR', 'suriname': 'SR',
}


def schoon(t):
    t = unicodedata.normalize('NFD', (t or '').lower())
    return ''.join(c for c in t if not unicodedata.combining(c)).replace('-', ' ').strip()


def vlag(land):
    code = LANDCODES.get(schoon(land))
    if not code:
        return '🌍'
    return ''.join(chr(0x1F1E6 + ord(c) - ord('A')) for c in code)


def euro(n):
    return f'€{round(n):,}'.replace(',', '.')


def datum_nl(iso):
    j, m, dg = (int(x) for x in iso[:10].split('-'))
    return f'{dg} {MAANDEN[m - 1]} {j}'


def plek(d):
    """Eiland of bekende plaats (Kreta, Marmaris), anders het land: zoals op de story."""
    try:
        from maak_story import kop
        k = kop(d)
        if k and k != 'CRUISE':
            return ' '.join(w.capitalize() for w in k.lower().split())
    except Exception:
        pass
    return d.get('land') or ''


def blok(d, link, extra=False):
    s = int(d.get('sterren') or 0)
    v = (d.get('verzorging') or '').strip()
    ai = schoon(v) == 'all inclusive'
    kop = f'{"🌴 Extra: " if extra else vlag(d.get("land")) + " "}{plek(d)} – {d["dagen"]} dagen'
    kop += f'{" all inclusive" if ai else ""} {"vanaf" if d.get("vanaf") else "voor"} {euro(d["prijs"])} p.p.'
    naam = (d.get('hotel') or d.get('titel') or '').strip()
    plaats = (d.get('plaats') or '').strip()
    r2 = ('✨ Luxe ' if s >= 5 else '') + (f'{s}⭐ ' if s else '') + naam
    if plaats and schoon(plaats) not in schoon(naam) and schoon(plaats) != schoon(plek(d)):
        r2 += f' in {plaats}'
    mee = []
    if d.get('vlucht'):
        mee.append('vlucht')
    if v and not ai and schoon(v) not in ('logies', 'alleen verblijf'):
        mee.append(v[0].lower() + v[1:] if not v.lower().startswith('logies en ') else v[10:])
    if mee:
        r2 += ', incl. ' + ' & '.join(mee)
    r2 += '.'
    if d.get('vertrek'):
        r2 += f' Vertrek {datum_nl(d["vertrek"])}'
    elif d.get('vanaf'):
        r2 += ' Kies zelf je vertrekdatum'
    return f'{kop}\n{r2}\n👉 {link}'


def lees(pad):
    try:
        return json.load(open(pad, encoding='utf-8'))
    except Exception:
        return {}


def tekst(dvdd, social, vandaag):
    blokken = []
    if dvdd.get('datum') == vandaag and dvdd.get('deal'):
        kort = f'{DVDD}?{int(vandaag[8:10])}-{int(vandaag[5:7])}'
        blokken.append(blok(dvdd['deal'], kort))
        for nr, e in enumerate(dvdd.get('extra') or [], start=2):
            if e.get('deal'):
                blokken.append(blok(e['deal'], f'{kort}-{nr}'))
    if social.get('datum') == vandaag and social.get('deal'):
        blokken.append(blok(social['deal'], f'{SOCIAL}?datum={vandaag}', extra=True))
    if not blokken:
        return None
    return '☀️ Dit zijn de deals van vandaag! ☀️\n\n' + '\n\n'.join(blokken) + '\n'


def main():
    vandaag = datetime.now(ZoneInfo('Europe/Amsterdam')).date().isoformat()
    t = tekst(lees(os.path.join(DOCS, 'deal-van-de-dag.json')), lees(os.path.join(DOCS, 'social-deal.json')), vandaag)
    if not t:
        print('Geen deals van vandaag: geen kanaaltekst.')
        return
    os.makedirs(MAP, exist_ok=True)
    for naam in (f'kanaal-tekst-{vandaag}.txt', 'kanaal-tekst.txt'):
        with open(os.path.join(MAP, naam), 'w', encoding='utf-8') as fh:
            fh.write(t)
    oud = sorted(p for p in glob.glob(os.path.join(MAP, 'kanaal-tekst-*.txt'))
                 if re.search(r'\d{4}-\d{2}-\d{2}\.txt$', p))
    for p in oud[:-BEWAAR]:
        os.remove(p)
    print(t)


if __name__ == '__main__':
    main()
