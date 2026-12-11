"""Controleert of de prijs uit de feed ook echt op de website van de aanbieder staat.

De feeds lopen vaak achter: een reis is al uitverkocht of de prijs is gestegen, terwijl de feed nog de oude prijs
geeft. Ook landen bezoekers bij sommige aanbieders op een pagina zonder de juiste datum, zodat ze daar een andere
prijs zien. Daarom openen we de pagina van de aanbieder in een echte (headless) browser, laten we de prijzen
inladen en kijken we of de prijs van de deal daar zichtbaar is.

Uitkomst per deal:
  ok       de prijs staat op de pagina (met een prijsteken ervoor of erna, zoals €, p.p., v.a. of ,-)
  weg      de aanbieder meldt dat de reis niet meer beschikbaar is
  anders   de pagina laadde, maar de prijs van de deal staat er niet op (de gevonden prijzen staan erbij)
  onbekend we weten niet welke pagina bij de link hoort, of de pagina laadde niet

We openen altijd de pagina van de aanbieder zelf, nooit de affiliate-link, zodat de controle geen kliks telt.

Los te draaien om te testen:  python scripts/prijscheck.py [aantal per aanbieder]
"""
import json
import os
import re
import sys
from urllib.parse import parse_qs, unquote, urljoin, urlparse

HIER = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HIER, '..', 'docs')

# Daisycon-links (ds1.nl, bdt9.net, ...) geven alleen het pad (dl=); het domein hoort bij het programma (si=).
DAISYCON_DOMEIN = {
    '2916': 'https://www.prijsvrij.nl/',
    '7805': 'https://www.vakantiediscounter.nl/',
    '19222': 'https://www.vialuxury.nl/',
}

WEG = re.compile(r'niet meer beschikbaar|is uitverkocht|helaas,? (?:deze|dit) (?:reis|vakantie|accommodatie) is|'
                 r'geen beschikbaarheid gevonden|deze reis is vol', re.I)
VOOR = re.compile(r'(?:€|eur|v\.a\.|vanaf|voor|prijs(?: p\.p\.)?|totaal)\s*\*?\s*$', re.I)   # direct voor het bedrag
NA = re.compile(r'^\s*(?:,\s*[-–]|,00|€|euro|p\.\s?p\.|per persoon|pp\b)', re.I)             # direct na het bedrag
GETAL = r'(?<![\d.,])(?:{})(?![\d.]?\d)'


def bestemming(link):
    """Haalt de echte pagina van de aanbieder uit een affiliate-link."""
    if not link:
        return None
    u = urlparse(link)
    q = parse_qs(u.query)
    for k in ('u', 'r', 'url'):
        for v in q.get(k, []):
            v = unquote(v) if '%3A' in v[:12] else v
            if v.startswith('http'):
                return v
    m = re.search(r'url\((https?%3A%2F%2F[^)]+|https?://[^)]+)\)', link)  # tradedoubler: ...url(https%3A%2F%2F...)
    if m:
        return unquote(m.group(1))
    if q.get('dl') and q.get('si') and q['si'][0] in DAISYCON_DOMEIN:
        return DAISYCON_DOMEIN[q['si'][0]] + unquote(q['dl'][0]).lstrip('/')
    host = u.netloc.lower()
    tracking = ('ds1.nl', 'bdt9.net', 'tradedoubler', 'tradetracker', 'referral.', 'awin', 'daisycon', 'tc.')
    if not any(t in host for t in tracking) and '?tt=' not in link and '&tt=' not in link:
        return link  # al een gewone link naar de aanbieder
    return None


def schrijfwijzen(prijs):
    p = int(round(prijs))
    vormen = {str(p)}
    if p >= 1000:
        vormen.add(f'{p:,}'.replace(',', '.'))
    return vormen


def zoek_prijs(tekst, prijs, marge=2):
    """Staat de prijs (of iets binnen de marge) met een prijsteken in de buurt op de pagina?"""
    for p in range(int(round(prijs)) - marge, int(round(prijs)) + marge + 1):
        patroon = GETAL.format('|'.join(re.escape(v) for v in sorted(schrijfwijzen(p), key=len, reverse=True)))
        for m in re.finditer(patroon, tekst):
            if VOOR.search(tekst[max(0, m.start() - 20):m.start()]) or NA.search(tekst[m.end():m.end() + 15]):
                return p
    return None


def prijzen_op_pagina(tekst, n=8):
    """Een paar bedragen die op de pagina staan, voor in het logboek als de prijs niet klopt."""
    gevonden = []
    for m in re.finditer(r'(?:€\s?|v\.a\.\s*|vanaf\s*)(\d{1,2}\.\d{3}|\d{2,4})(?![\d])', tekst, re.I):
        w = int(m.group(1).replace('.', ''))
        if w >= 50 and w not in gevonden:
            gevonden.append(w)
        if len(gevonden) >= n:
            break
    return gevonden


class Controleur:
    """Eén browser voor alle controles van een run. Gebruik: with Controleur() as c: c.controleer(deal)."""

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        pad = os.environ.get('CHROMIUM_PAD')
        self._browser = self._pw.chromium.launch(**({'executable_path': pad} if pad else {}))
        self._ctx = self._browser.new_context(
            locale='nl-NL', timezone_id='Europe/Amsterdam', viewport={'width': 1366, 'height': 900},
            user_agent=('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
                        'Chrome/131.0.0.0 Safari/537.36'))
        return self

    def __exit__(self, *a):
        try:
            self._browser.close()
        finally:
            self._pw.stop()

    def tekst(self, url):
        """Geeft (tekst van de pagina, hoofdfoto van de pagina of None)."""
        pagina = self._ctx.new_page()
        try:
            pagina.goto(url, wait_until='domcontentloaded', timeout=45000)
            try:
                pagina.wait_for_load_state('networkidle', timeout=20000)
            except Exception:
                pass
            pagina.wait_for_timeout(4000)  # prijzen worden vaak pas na het laden opgehaald
            tekst = pagina.inner_text('body', timeout=10000)
            foto = None
            for sel in ('meta[property="og:image"]', 'meta[name="og:image"]', 'meta[name="twitter:image"]'):
                el = pagina.query_selector(sel)
                if el and el.get_attribute('content'):
                    foto = urljoin(url, el.get_attribute('content').strip())
                    break
            if foto and (not foto.startswith('http') or re.search(r'logo|favicon|icon|placeholder|thumbnail', foto, re.I)):
                foto = None
            if foto:
                foto = foto.replace('fm=webp', 'fm=jpg')  # jpg werkt overal (story, reel, oude browsers)
            return tekst, foto
        finally:
            pagina.close()

    def controleer(self, deal):
        url = bestemming(deal.get('link'))
        if not url:
            return {'status': 'onbekend', 'reden': 'geen pagina van de aanbieder in de link'}
        try:
            tekst, foto = self.tekst(url)
        except Exception as e:  # time-out, geblokkeerd, ...
            return {'status': 'onbekend', 'url': url, 'reden': f'pagina laadde niet: {type(e).__name__}'}
        gevonden = zoek_prijs(tekst, deal['prijs'])
        if gevonden is not None:
            uit = {'status': 'ok', 'url': url, 'prijs_op_site': gevonden}
            if foto:
                uit['foto_site'] = foto  # de hoofdfoto van de aanbieder (meestal zwembad, strand of buitenkant)
            return uit
        if WEG.search(tekst):
            return {'status': 'weg', 'url': url}
        return {'status': 'anders', 'url': url, 'prijzen_op_site': prijzen_op_pagina(tekst)}


def main():
    """Test: controleer een paar deals per aanbieder en schrijf de uitkomst naar docs/prijscheck-test.json."""
    per = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    deals = json.load(open(os.path.join(DOCS, 'deals.json'), encoding='utf-8'))['deals']
    teller, uit = {}, []
    with Controleur() as c:
        for d in deals:
            a = d.get('aanbieder')
            if d.get('eigen') or teller.get(a, 0) >= per:
                continue
            teller[a] = teller.get(a, 0) + 1
            r = c.controleer(d)
            r.update(aanbieder=a, titel=d['titel'], prijs=d['prijs'], vertrek=d.get('vertrek'), dagen=d.get('dagen'))
            print(json.dumps(r, ensure_ascii=False), flush=True)
            uit.append(r)
    with open(os.path.join(DOCS, 'prijscheck-test.json'), 'w', encoding='utf-8') as fh:
        json.dump(uit, fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
