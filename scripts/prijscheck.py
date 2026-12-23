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
  overgeslagen  aanbieder waarvan we de prijs niet betrouwbaar kunnen controleren (telt niet als controle)

Prijsvrij: de link in de feed heeft geen datum. Een bezoeker ziet daar bovenaan de voordeligste reis van dat hotel
(datum, reisduur, verzorging, luchthaven en prijs), en dat is vaak een andere reis dan in de feed. Die reis lezen we
uit en die wordt dan de deal (status ok, met 'reis_van_site'), zodat wat wij laten zien klopt met wat de bezoeker ziet.
Reisknaller: de site laat pas een prijs zien nadat je zelf een datum kiest, en de feedprijzen staan er vrijwel nooit
op. Die slaan we over.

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
OVERSLAAN = ('reisknaller.nl',)
# De aanbieder houdt onze controle tegen (VakantieDiscounter). Dat omzeilen we niet: na MAX_BOTCONTROLE keer slaan we
# die site de rest van de run over, zodat we niet blijven aankloppen en de controles naar andere deals gaan.
BOTCONTROLE = re.compile(r'sorry, you have been blocked|beveiliging wordt geverifieerd', re.I)
MAX_BOTCONTROLE = 2
MAANDEN = ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober',
           'november', 'december']
# Prijsvrij, bovenaan de pagina: "Do 7 januari (9 dagen, Logies & ontbijt) p.p. vanaf * 379,- Vanaf Brussel Charleroi"
PRIJSVRIJ_REIS = re.compile(
    r'\b(?:ma|di|wo|do|vr|za|zo)\w*\.?\s+(\d{1,2})\s+(' + '|'.join(MAANDEN) + r')\s*\(\s*(\d{1,2})\s*dagen,\s*([^)]+?)\s*\)'
    r'\s*p\.p\.\s*vanaf\s*\*?\s*(\d{1,2}\.\d{3}|\d{2,4})\s*,\s*-?\s*(?:Vanaf\s+([^\n]+))?', re.I)

PRIJSVRIJ_VANAF = re.compile(r'p\.p\.\s*vanaf\s*\*?\s*€?\s*(\d{1,2}\.\d{3}|\d{2,4})\s*,', re.I)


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


def prijsvrij_reis(tekst, vandaag=None):
    """Leest de reis die Prijsvrij bovenaan de pagina laat zien. Geeft None als die er niet (herkenbaar) staat."""
    from datetime import date
    m = PRIJSVRIJ_REIS.search(tekst)
    if not m:
        return None
    vandaag = vandaag or date.today()
    dag, maand = int(m.group(1)), MAANDEN.index(m.group(2).lower()) + 1
    jaar = vandaag.year + (1 if (maand, dag) < (vandaag.month, vandaag.day) else 0)
    try:
        vertrek = date(jaar, maand, dag).isoformat()
    except ValueError:
        return None
    verzorging = m.group(4).strip().replace('&', 'en')
    luchthaven = (m.group(6) or '').strip()
    return {'vertrek': vertrek, 'dagen': int(m.group(3)), 'verzorging': verzorging[:1].upper() + verzorging[1:],
            'prijs': int(m.group(5).replace('.', '')), 'luchthaven': luchthaven or None}


class Controleur:
    """Eén browser voor alle controles van een run. Gebruik: with Controleur() as c: c.controleer(deal)."""

    def __enter__(self):
        self._botcontroles = {}  # per site: hoe vaak we een botcontrole kregen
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

    @staticmethod
    def _cookies_weg(pagina):
        """Klikt een cookieknop weg (alleen noodzakelijke cookies als dat kan). True als er geklikt is."""
        for naam in (r'alleen (functionele|noodzakelijke)', r'weigeren', r'alles? accepteren', r'accepteren',
                     r'akkoord', r'accept all', r'accept'):
            try:
                knop = pagina.get_by_role('button', name=re.compile(naam, re.I)).first
                if knop.count() and knop.is_visible():
                    knop.click(timeout=3000)
                    return True
            except Exception:
                pass
        return False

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
            if len(tekst) < 400 or re.search(r'gebruik van cookies|cookie-?instellingen|cookies accepteren', tekst[:600], re.I):
                # Sunweb (22-12) toont eerst alleen een cookiemelding en laadt de reis pas na een keuze
                if self._cookies_weg(pagina):
                    try:
                        pagina.wait_for_load_state('networkidle', timeout=20000)
                    except Exception:
                        pass
                    pagina.wait_for_timeout(5000)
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
        site = urlparse(url).netloc.lower()
        if any(h in site for h in OVERSLAAN):
            return {'status': 'overgeslagen', 'url': url}
        if self._botcontroles.get(site, 0) >= MAX_BOTCONTROLE:
            return {'status': 'overgeslagen', 'url': url, 'reden': 'botcontrole van de aanbieder'}
        try:
            tekst, foto = self.tekst(url)
        except Exception as e:  # time-out, geblokkeerd, ...
            return {'status': 'onbekend', 'url': url, 'reden': f'pagina laadde niet: {type(e).__name__}'}
        if BOTCONTROLE.search(tekst[:1000]):
            self._botcontroles[site] = self._botcontroles.get(site, 0) + 1
        gevonden = zoek_prijs(tekst, deal['prijs'])
        if gevonden is not None:
            uit = {'status': 'ok', 'url': url, 'prijs_op_site': gevonden}
            if foto:
                uit['foto_site'] = foto  # de hoofdfoto van de aanbieder (meestal zwembad, strand of buitenkant)
            return uit
        if WEG.search(tekst):
            return {'status': 'weg', 'url': url}
        if 'prijsvrij.nl' in url:
            reis = prijsvrij_reis(tekst)
            # de voordeligste reis op de site; mag niet (veel) duurder zijn dan de feed, anders is het geen deal meer
            if reis and reis['prijs'] <= deal['prijs'] * 1.05:
                uit = {'status': 'ok', 'url': url, 'prijs_op_site': reis['prijs'], 'reis_van_site': reis}
                if foto:
                    uit['foto_site'] = foto
                return uit
            # Zonder datum toont Prijsvrij alleen "p.p. vanaf 277,-". Silke (14-12): goedkeuren als die vanaf-prijs
            # niet hoger is dan de feed; wij tonen dan "vanaf €277" zonder vaste vertrekdatum.
            m = PRIJSVRIJ_VANAF.search(tekst)
            if m:
                vanaf = int(m.group(1).replace('.', ''))
                if 50 <= vanaf <= deal['prijs']:
                    uit = {'status': 'ok', 'url': url, 'prijs_op_site': vanaf, 'vanaf_site': True}
                    if foto:
                        uit['foto_site'] = foto
                    return uit
        prijzen = prijzen_op_pagina(tekst)
        uit = {'status': 'anders', 'url': url, 'prijzen_op_site': prijzen}
        if not prijzen:  # geen enkel bedrag: misschien een cookiemuur of botcontrole; een stukje tekst helpt bij uitzoeken
            uit['begin_pagina'] = re.sub(r'\s+', ' ', tekst)[:200]
        return uit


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
