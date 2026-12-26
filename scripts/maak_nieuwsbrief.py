"""Maakt drie keer per week de nieuwsbrief uit de deals en zet die in een RSS-feed, die Mailchimp automatisch verstuurt.

Schema (onderzocht in december 2026, zie README):
  dinsdag 09:00  Deals van de week       deal van de dag + de beste zon- en all-inclusive-deals
  donderdag 12:00  Last minute           vertrek binnen 4 weken, net voor het weekend
  zaterdag 10:00  Plan je volgende reis  verre reizen en vroegboekdeals, rustig in het weekend

Het script draait elke ochtend in de workflow. Op dinsdag, donderdag en zaterdag maakt het de editie van die dag:
- docs/nieuwsbrief/<datum>.html         de nieuwsbrief als losse pagina (ook "bekijk in je browser")
- docs/nieuwsbrief/<editie>.xml         RSS-feed per editie (dinsdag.xml, donderdag.xml, zaterdag.xml) voor Mailchimp
- docs/nieuwsbrief/archief.json         welke edities er zijn gemaakt en welke hotels erin stonden
Op andere dagen doet het niets. Mailchimp kijkt op het ingestelde tijdstip in de feed en verstuurt alleen
als er een nieuwe editie in staat.

Prijsregel: er komt alleen een deal in de nieuwsbrief als de prijs ook echt op de site van de aanbieder staat
(scripts/prijscheck.py), net als bij de deal van de dag. We tonen dan de prijs die op die site staat.

Testen zonder browser:  PRIJSCHECK=0 NIEUWSBRIEF_EDITIE=dinsdag python scripts/maak_nieuwsbrief.py
"""
import html
import json
import re
import os
import sys
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
from zoneinfo import ZoneInfo

from deal_van_de_dag import DAGNAMEN, DOCS, MAANDEN, PAGES, land_van, rangorde, sleutel, temperatuur, teksten
from prijscheck import Controleur

NL = ZoneInfo('Europe/Amsterdam')
MAP = os.path.join(DOCS, 'nieuwsbrief')
SITE = 'https://www.vakantiedealsvoorjou.nl'
AANTAL = 6                      # deals per nieuwsbrief (naast de deal van de dag op dinsdag)
MAX_CONTROLES = int(os.environ.get('NIEUWSBRIEF_CONTROLES', '30'))
# Bij deze aanbieders staat er geen datum in de link, dus ziet de bezoeker een andere prijs: niet proberen.
GEEN_DATUM = {'D-reizen', 'Reisknaller'}
# Prijsvrij mag wel (Silke 17-12, net als bij de deal van de dag): de prijscheck keurt een Prijsvrij-deal goed als de
# reis op de site niet duurder is, of als de "vanaf"-prijs zonder datum niet hoger is dan de feed. Dan tonen we
# "v.a. €X" en "kies zelf je datum".
MAX_PER_AANBIEDER = 3  # voor afwisseling; alleen als er te weinig andere deals kloppen, mag het er meer zijn

# stijl zoals het aanmeldformulier op de site: wit, licht, blauwe koppen en knoppen (#4caac9), Roboto
BLAUW, DONKER, GEEL, LICHT = '#4caac9', '#333333', '#f5b301', '#eef7fb'
FONT = "Roboto,'Open Sans','Segoe UI',Helvetica,Arial,sans-serif"
KOP = "'Open Sans',Roboto,'Segoe UI',Helvetica,Arial,sans-serif"


def in_dagen(d, vandaag):
    if not d.get('vertrek'):
        return None
    return (date.fromisoformat(d['vertrek'][:10]) - vandaag).days


# weekday(): maandag 0 ... zondag 6
EDITIES = {
    1: {
        'naam': 'dinsdag', 'kop': 'Deals van de week', 'tijd': '09:00',
        'intro': 'We zochten de scherpste vakantiedeals van deze week voor je uit, '
                 'en checkten vanochtend elke prijs bij de reisorganisatie.',
        'onderwerp': 'De beste vakantiedeals van deze week ☀️ vanaf {prijs}',
        'filter': lambda d, v: True,
    },
    3: {
        'naam': 'donderdag', 'kop': 'Last minute: snel weg', 'tijd': '12:00',
        'intro': 'Zin om er snel tussenuit te gaan? Deze reizen vertrekken binnen 4 weken. Wees er snel bij, '
                 'want last minutes zijn vaak zo weg!',
        'onderwerp': 'Last minute: binnen 4 weken in de zon, vanaf {prijs}',
        'filter': lambda d, v: (in_dagen(d, v) or 999) <= 28,
    },
    5: {
        'naam': 'zaterdag', 'kop': 'Plan je volgende vakantie', 'tijd': '10:00',
        'intro': 'Tijd om lekker weg te dromen. Deze verre reizen en vroegboekdeals zijn nu extra voordelig, '
                 'en je hebt nog volop keus.',
        'onderwerp': 'Plan je volgende vakantie: verre reizen en vroegboekdeals vanaf {prijs}',
        'filter': lambda d, v: 'verrereizen' in (d.get('themas') or []) or (in_dagen(d, v) or 0) >= 60,
    },
}


def euro(n):
    return f'€{round(n):,}'.replace(',', '.')


# Nederlandse afkortingen (maart = mrt, niet 'maa')
MAAND_KORT = ['jan', 'feb', 'mrt', 'apr', 'mei', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'dec']


def datum_kort(iso):
    j, m, dg = (int(x) for x in iso[:10].split('-'))
    jaar = f' {j}' if j != datetime.now(NL).year else ''
    return f'{dg} {MAAND_KORT[m - 1]}{jaar}'


def e(t):
    return html.escape(str(t or ''), quote=True)


# ---------------------------------------------------------------- deals kiezen

# Speciale edities op een vaste datum (thema gekozen door Silke). Die gaan voor de gewone editie van die dag;
# kloppen er minder dan 3 prijzen, dan komt alsnog de gewone editie.
# Hele woorden, zodat Interlaken (aken) en Zeebrugge (brugge) niet meetellen.
KERSTSTEDEN = re.compile(r'\b(?:valkenburg|maastricht|aken|aachen|keulen|k[oö]ln|d[uü]e?sseldorf|monschau|gent|brugge|antwerpen|'
                         r'berlijn|berlin|hamburg|bremen|dresden|neurenberg|m[uü]nster|essen|oberhausen|straatsburg|'
                         r'strasbourg|colmar|wenen|praag|boedapest|kopenhagen|londen|edinburgh)\b', re.I)
SPECIALS = {
    '2026-12-19': {  # Silke 17-12: "kerstmarkt special"
        'naam': 'zaterdag', 'kop': 'Kerstmarkt special', 'tijd': '10:00', 'special': 'kerstmarkt',
        'tot': '2026-12-24', 'emoji': '🎄', 'groet': 'Fijn weekend! 🎄', 'label': 'Kerstmarkt-tip',
        'intro': 'Glühwein, lichtjes en kraampjes vol lekkers: dit is je kans om nog een kerstmarkt mee te pakken. '
                 'We zochten hotels bij de gezelligste kerstmarkten voor je uit.',
        'onderwerp': 'Kerstmarkt special 🎄 hotels bij de gezelligste kerstmarkten vanaf {prijs}',
        'tip': 'Kijk voor je gaat even op de site van de kerstmarkt: de meeste stoppen rond kerst, '
               'en sommige zijn op eerste kerstdag dicht.',
        'filter': lambda d, v: True,
    },
    '2026-12-22': {  # Silke 20-12: "weekendje weg editie met Landal en Center Parcs deals"
        'naam': 'dinsdag', 'kop': 'Weekendje weg special', 'tijd': '09:00', 'special': 'weekendjeweg',
        'tot': '2027-03-31', 'emoji': '🏡', 'groet': 'Hoi reiziger! 👋', 'label': 'Weekendje-weg-tip',
        'intro': 'Even er tussenuit, zonder vliegen: een huisje in het bos, aan zee of bij een subtropisch zwemparadijs. '
                 'We zochten de leukste deals van Landal en Center Parcs voor je uit.',
        'onderwerp': 'Weekendje weg special 🏡 Landal en Center Parcs vanaf {prijs}',
        'tip': 'Kijk bij een huisje altijd wat er nog bij komt: schoonmaak, beddengoed en toeristenbelasting '
               'staan niet altijd in de prijs. De prijs is voor het hele huisje, niet per persoon.',
        'filter': lambda d, v: True,
    },
}

# Weekendje weg special: alleen deze vakantieparken (Silke 20-12). Landal ook via BungalowSpecials.
PARKAANBIEDERS = ('Landal', 'Center Parcs')


# Favotrip heeft geen feed; Silke (17-12) wil hun kerstmarktdeals met haar ref-link. Prijs = "nu vanaf" per persoon
# op favotrip.nl/packages/kerstmarkten (17-12); de prijscheck controleert hem op de dag zelf opnieuw.
FAVOTRIP_REF = 'ref=vakantiedealsvoorjou'
FAVOTRIP_KERST = [
    # (titel, plaats, land, prijs p.p., pad)
    ('Kerstmarkt Reims', 'Reims', 'Frankrijk', 69, 'kerstmarkt-reims?q=1120'),
    ('Kerstmarkt Lille', 'Lille', 'Frankrijk', 69, 'kerstmarkt-lille?q=1022'),
    ('Kerstmarkt Berlijn', 'Berlijn', 'Duitsland', 79, 'kerstmarkt-berlijn?q=1018'),
    ('Kerstmarkt Gent', 'Gent', 'België', 89, 'kerstmarkt-gent?q=1024'),
    ('Kerstmarktbezoek Düsseldorf', 'Düsseldorf', 'Duitsland', 89, 'kerstmarktbezoek-dusseldorf?q=469'),
    ('Kerstmarktbezoek Brussel', 'Brussel', 'België', 99, 'kerstmarktbezoek-brussel?q=1093'),
    ('Kerstmarkt Metz', 'Metz', 'Frankrijk', 99, 'kerstmarkt-metz?q=1127'),
    ('Kerstmarkt Maastricht', 'Maastricht', 'Nederland', 119, 'kerstmarkt-maastricht?q=1118'),
    ('Kerstmarkt Luik', 'Luik', 'België', 119, 'kerstmarkt-luik?q=1141'),
    ('Kerstmarkt Brugge', 'Brugge', 'België', 149, 'kerstmarkt-brugge?q=1023'),
]


def favotrip_deals():
    return [{'titel': t, 'hotel': '', 'plaats': pl, 'land': la, 'prijs': pr, 'sterren': None, 'dagen': None,
             'vertrek': None, 'verzorging': '', 'vlucht': False, 'luchthaven': '', 'oud': None, 'korting': None,
             'themas': ['stedentrip', 'weekendjeweg'], 'foto': '', 'aanbieder': 'Favotrip',
             'link': f'https://www.favotrip.nl/packages/kerstmarkten/{pad}&{FAVOTRIP_REF}'}
            for t, pl, la, pr, pad in FAVOTRIP_KERST]


def park_aankomst(d):
    """Landal zet de aankomstdatum alleen in de link (arrival%3D21-12-2026)."""
    m = re.search(r'arrival(?:%3D|=)(\d{2})-(\d{2})-(\d{4})', d.get('link') or '')
    return f'{m.group(3)}-{m.group(2)}-{m.group(1)}' if m else None


def kandidaten_parken(deals, vandaag, editie, uitsluiten):
    """Landal en Center Parcs: elk park één keer, goedkoopste eerst, Landal en Center Parcs om en om.
    Eerst deals met een vaste aankomstdatum (prijs klopt dan precies), daarna Landal-parken via BungalowSpecials."""
    eerste = (vandaag + timedelta(days=3)).isoformat()
    rijen, gezien = {'Landal': [], 'Center Parcs': [], 'BungalowSpecials': []}, set(uitsluiten)
    for d in sorted(deals, key=lambda d: d.get('prijs') or 9999):
        a = d['aanbieder']
        if a not in rijen or (a == 'BungalowSpecials' and not d['titel'].startswith('Landal')):
            continue
        if not d.get('foto') or not d.get('link') or not d.get('prijs'):
            continue
        if land_van(d) not in ('Nederland', 'België', 'Duitsland'):
            continue  # een weekendje weg moet met de auto te doen zijn
        vertrek = d.get('vertrek') or park_aankomst(d)
        if vertrek and not (eerste <= vertrek[:10] <= editie['tot']):
            continue
        k = sleutel(d['titel'])
        if k in gezien:
            continue
        gezien.add(k)
        titel = d['titel'].split(' | ')[0].strip()
        if a == 'Landal' and not titel.startswith('Landal'):
            titel = f'Landal {titel}'
        if a == 'Center Parcs' and not titel.startswith('Center Parcs'):
            titel = f'Center Parcs {titel}'
        rijen[a].append(dict(d, titel=titel, vertrek=vertrek, vlucht=False, _vergelijking=(0, 0, 0),
                             _special=editie['special'], zonder_pp=True, vanaf=not vertrek))
    uit, twee = [], sorted((rijen['Landal'], rijen['Center Parcs']), key=lambda l: l[0]['prijs'] if l else 9999)
    for i in range(max(len(l) for l in twee)):
        uit += [l[i] for l in twee if len(l) > i]
    return uit + rijen['BungalowSpecials']


def kandidaten_special(deals, vandaag, editie, uitsluiten):
    """Hotels in kerstmarktsteden: per stad de goedkoopste eerst, steden om en om, hooguit 2 per stad."""
    if editie['special'] == 'weekendjeweg':
        return kandidaten_parken(deals, vandaag, editie, uitsluiten)
    eerste = (vandaag + timedelta(days=1)).isoformat()
    per_stad, gezien = {}, set(uitsluiten)
    fav = favotrip_deals() if editie['special'] == 'kerstmarkt' else []
    for d in fav + sorted(deals, key=lambda d: d.get('prijs') or 9999):
        plaats = (d.get('plaats') or '').strip()
        favo = d['aanbieder'] == 'Favotrip'  # geen foto in de lijst: die komt uit de prijscheck (hoofdfoto van de pagina)
        if d['aanbieder'] in GEEN_DATUM or not (d.get('foto') or favo) or not d.get('link') or not d.get('prijs'):
            continue
        if not favo and not KERSTSTEDEN.search(plaats):
            continue
        if d.get('vertrek') and not (eerste <= d['vertrek'][:10] <= editie['tot']):
            continue
        k = sleutel(d['titel'])
        if k in gezien:
            continue
        gezien.add(k)
        titel = d['titel'].split(' | ')[0].strip()
        per_stad.setdefault(plaats.lower(), []).append(
            dict(d, titel=titel, _vergelijking=(0, 0, 0), _special=editie['special'],
                 zonder_pp=not favo and not d.get('vlucht'), vanaf=not d.get('vertrek')))
    rijen = sorted(per_stad.values(), key=lambda l: l[0]['prijs'])
    uit = []
    for ronde in range(2):
        uit += [l[ronde] for l in rijen if len(l) > ronde]
    return uit


def teksten_parken(d):
    plaats, land = (d.get('plaats') or '').strip() or land_van(d), land_van(d)
    acc = f'{d["titel"]} ligt in {plaats}' + (f', {land}' if land and land != plaats else '') + '. '
    if d.get('dagen'):
        acc += f'Je verblijft hier {d["dagen"]} dagen. '
    acc += 'De datum kies je zelf bij het boeken.' if not d.get('vertrek') else f'Aankomst op {datum_kort(d["vertrek"])}.'
    return {
        'waarom': 'Een weekendje-weg-tip uit onze nieuwsbrief!',
        'accommodatie': acc,
        'vervoer': 'Je gaat met de auto of de trein, dus geen gedoe met vliegen. De prijs is voor het hele huisje.',
        'bestemming': (f'Bij een vakantiepark als dit heb je alles bij de hand: een eigen huisje, natuur om je heen en '
                       'genoeg te doen voor jong en oud. Perfect om even helemaal bij te komen.'),
        'boeken': ('Wil je meer weten of de foto\'s van het park bekijken? Klik dan op de knop hieronder om naar de '
                   'website van ' + d['aanbieder'] + ' te gaan. Let op: prijzen en beschikbaarheid kunnen snel veranderen.'),
    }


def teksten_special(d):
    if d.get('_special') == 'weekendjeweg':
        return teksten_parken(d)
    plaats, land = (d.get('plaats') or '').strip() or land_van(d), land_van(d)
    naam = (d.get('hotel') or '').strip() or d['titel']
    acc = f'{naam} ligt in {plaats}' + (f', {land}' if land and land != plaats else '') + '. '
    if d.get('dagen'):
        acc += f'Je verblijft hier {d["dagen"]} dagen. '
    acc += 'De datum kies je zelf bij het boeken.' if not d.get('vertrek') else f'Aankomst op {datum_kort(d["vertrek"])}.'
    if d.get('vlucht'):
        vervoer = 'De vluchten zijn bij de prijs inbegrepen.'
    elif land in ('Nederland', 'Duitsland', 'België', 'Belgie'):
        vervoer = 'Dit is een hotelaanbieding zonder vlucht. Vanuit Nederland ben je er zo met de auto of de trein.'
    else:
        vervoer = 'Dit is een hotelaanbieding zonder vlucht; de reis ernaartoe regel je zelf.'
    return {
        'waarom': 'Een kerstmarkt-tip uit onze nieuwsbrief!',
        'accommodatie': acc,
        'vervoer': vervoer,
        'bestemming': (f'In december is {plaats} op zijn gezelligst, met kerstverlichting, kraampjes en glühwein. '
                       'Kijk voor vertrek even welke dagen de kerstmarkt open is.'),
        'boeken': ('Wil je meer weten of de foto\'s van het hotel bekijken? Klik dan op de knop hieronder om naar de '
                   'website van ' + d['aanbieder'] + ' te gaan. Let op: prijzen en beschikbaarheid kunnen snel veranderen.'),
    }


def kandidaten(deals, vandaag, editie, uitsluiten):
    """Geschikte deals voor deze editie, beste eerst, met hooguit 2 per land en elk hotel één keer.
    Alleen Prijsvrij krijgt hier voorrang: de VakantieDiscounter houdt de prijscheck tegen en zou zo plekken per land
    innemen van deals die we wel kunnen controleren."""
    uit, per_land = [], {}
    for d, vergelijking in rangorde(deals, vandaag, [], voorkeur={'Prijsvrij'}):
        if d['aanbieder'] in GEEN_DATUM or not editie['filter'](d, vandaag):
            continue
        if sleutel(d['titel']) in uitsluiten:
            continue
        land = land_van(d)
        if per_land.get(land, 0) >= 2:
            continue
        per_land[land] = per_land.get(land, 0) + 1
        uit.append(dict(d, _vergelijking=vergelijking))
    return uit


def gecontroleerd(lijst, aantal, editie=None, vandaag=None):
    """De eerste `aantal` deals waarvan de prijs op de site van de aanbieder klopt (met die prijs en de hoofdfoto).
    Hooguit MAX_PER_AANBIEDER per aanbieder; zijn er te weinig, dan worden de overgeslagen deals alsnog gebruikt."""
    gekozen, reserve, logboek = [], [], []
    if os.environ.get('PRIJSCHECK') == '0':  # alleen lokaal testen
        return lijst[:aantal], logboek
    per_aanbieder = {}
    with Controleur() as c:
        for d in lijst[:MAX_CONTROLES]:
            if per_aanbieder.get(d['aanbieder'], 0) >= MAX_PER_AANBIEDER and len(reserve) >= aantal:
                continue
            r = c.controleer(d)
            logboek.append(dict(r, titel=d['titel'], aanbieder=d['aanbieder'], feedprijs=d['prijs']))
            print('Prijscheck nieuwsbrief:', json.dumps(logboek[-1], ensure_ascii=False), flush=True)
            if r['status'] != 'ok':
                continue
            d = dict(d, prijs=r['prijs_op_site'])
            reis = r.get('reis_van_site')
            if reis:
                # Prijsvrij: de bezoeker ziet de voordeligste reis op de site; die gegevens tonen we dan ook
                d.update(vertrek=reis['vertrek'], dagen=reis['dagen'], verzorging=reis['verzorging'],
                         luchthaven=reis.get('luchthaven') or d.get('luchthaven'))
                if vandaag and ((in_dagen(d, vandaag) or 0) < 3 or (editie and not editie['filter'](d, vandaag))):
                    continue
            if editie and editie.get('tot') and d.get('vertrek') and d['vertrek'][:10] > editie['tot']:
                continue
            if r.get('vanaf_site'):
                if editie and editie['naam'] == 'donderdag':
                    continue  # last minute moet een vaste vertrekdatum binnen 4 weken hebben
                d.update(vertrek=None, vanaf=True)
            if r.get('foto_site'):
                d['foto'] = r['foto_site']
            if not d.get('foto'):
                continue
            if per_aanbieder.get(d['aanbieder'], 0) >= MAX_PER_AANBIEDER:
                reserve.append(d)
                continue
            per_aanbieder[d['aanbieder']] = per_aanbieder.get(d['aanbieder'], 0) + 1
            gekozen.append(d)
            if len(gekozen) >= aantal:
                break
    return gekozen + reserve[:max(0, aantal - len(gekozen))], logboek


# ---------------------------------------------------------------- html

THEMA = '#4caac9'
ROZE, ZACHTGEEL, ZACHTBLAUW = '#e8603c', '#fff6db', '#eef7fb'

THEMA_KNOPPEN = [
    ('☀️ Zonvakanties', f'{SITE}/vakanties/zonvakanties'),
    ('⏰ Last minute', f'{SITE}/vakanties/last-minutes'),
    ('🍹 All inclusive', f'{SITE}/vakanties/all-inclusives'),
    ('🌴 Verre reizen', f'{SITE}/vakanties/verre-reizen'),
]

GROET = {
    'dinsdag': 'Hoi reiziger! 👋',
    'donderdag': 'Het weekend komt eraan! 🎉',
    'zaterdag': 'Fijn weekend! ☀️',
}
EMOJI = {'dinsdag': '☀️', 'donderdag': '⏰', 'zaterdag': '🌴'}

TIPS = {
    'dinsdag': [
        'Kijk bij de prijs altijd of de transfer en koffers erbij zitten. Een iets duurdere reis is soms all-in juist goedkoper.',
        'Op een doordeweekse dag vertrekken is vaak tientallen euro\'s per persoon goedkoper dan op zaterdag.',
        'Twijfel je tussen twee hotels? Kijk naar de ligging: 200 meter van het strand voelt heel anders dan 2 kilometer.',
        'All inclusive loont vooral met kinderen of als je graag een drankje aan het zwembad drinkt. Anders is halfpension vaak voordeliger.',
    ],
    'donderdag': [
        'Last minute boeken? Zorg dat je paspoort of ID nog minstens 3 maanden geldig is na terugkomst.',
        'Bij last minutes is de prijs vaak per uur anders. Zie je iets leuks, wacht dan niet te lang.',
        'Neem je handbagage slim mee: met alleen handbagage ben je na de landing meteen weg.',
        'Check vlak voor vertrek de inchecktijden: bij veel maatschappijen kun je 24 tot 48 uur vooraf online inchecken.',
    ],
    'zaterdag': [
        'Vroeg boeken loont: je hebt de meeste keus in hotels en kamers, en vaak een lagere aanbetaling.',
        'Verre reis? Kijk ruim van tevoren welke vaccinaties of welk visum je nodig hebt.',
        'De mooiste kamers (zeezicht, rustige kant) zijn het eerst weg. Nog een reden om op tijd te boeken.',
        'In het voor- en naseizoen is het vaak nog heerlijk warm, maar een stuk rustiger en goedkoper.',
    ],
}


def details(d):
    """Kleine labels onder de titel: duur, verzorging, vertrek en vlucht."""
    delen = []
    if d.get('dagen'):
        delen.append(f"🗓️ {d['dagen']} dagen")
    if d.get('verzorging'):
        delen.append(f"🍽️ {d['verzorging'].capitalize()}")
    if d.get('vertrek'):
        delen.append(f"{'📅' if d.get('vlucht') is False else '🛫'} {datum_kort(d['vertrek'])}")
    elif d.get('vanaf'):
        delen.append('📅 Kies zelf je datum')
    if d.get('_special') == 'weekendjeweg':
        delen.append('🏡 Prijs voor het hele huisje')
    elif d.get('vlucht') is False:
        delen.append('🏨 Hotel, zonder vlucht')
    if d.get('vlucht') and d.get('luchthaven'):
        delen.append(f"✈️ vanaf {d['luchthaven']}")
    return delen


def graden(d, vandaag):
    if 'wintersport' in (d.get('themas') or []):
        return None
    try:
        return temperatuur(d, vandaag)
    except Exception:
        return None


def chips(d, vandaag, klein=False):
    delen = details(d)
    t = graden(d, vandaag)
    if t:
        delen.insert(0, f'🌡️ {round(t)}°C')
    if klein:
        delen = delen[:3]
    grootte = '12px' if klein else '13px'
    return ''.join(
        f'<span style="display:inline-block;background:{ZACHTBLAUW};color:#555555;font-size:{grootte};font-weight:400;'
        f'padding:4px 9px;border-radius:4px;margin:0 4px 6px 0;white-space:nowrap;">{e(x)}</span>' for x in delen)


def korting(d):
    if d.get('oud') and d['oud'] > d['prijs']:
        pct = round((1 - d['prijs'] / d['oud']) * 100)
        if pct >= 5:
            return pct
    return None


def knop(tekst, url, kleur=BLAUW, tekstkleur='#ffffff', groot=False):
    pad = '13px 28px' if groot else '10px 20px'
    grootte = '18px' if groot else '15px'
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 0 0;"><tr>'
            f'<td style="border-radius:4px;background:{kleur};">'
            f'<a href="{e(url)}" target="_blank" style="display:inline-block;padding:{pad};font-family:{FONT};'
            f'font-size:{grootte};font-weight:700;color:{tekstkleur};text-decoration:none;border-radius:4px;">{e(tekst)}</a>'
            f'</td></tr></table>')


def prijsblok(d, groot=False):
    pct = korting(d)
    oud = (f'<span style="color:#8aa0ae;text-decoration:line-through;font-size:{"16px" if groot else "13px"};">'
           f'{euro(d["oud"])}</span>&nbsp;' if pct else '')
    badge = (f'<span style="display:inline-block;background:{ROZE};color:#fff;font-weight:700;font-size:12px;'
             f'padding:3px 8px;border-radius:6px;vertical-align:middle;">-{pct}%</span>&nbsp;' if pct else '')
    return (f'{badge}{oud}<span style="font-size:13px;color:#666666;">v.a.</span> '
            f'<span style="font-size:{"32px" if groot else "23px"};font-weight:700;color:{BLAUW};">{euro(d["prijs"])}</span>'
            + ('' if d.get('zonder_pp') else '<span style="font-size:13px;color:#666666;"> p.p.</span>'))


def plek(d):
    return ', '.join(x for x in (d.get('plaats'), land_van(d)) if x)


def hoofddeal(d, vandaag, label, link=None):
    """De grote uitgelichte deal bovenaan."""
    url = link or d.get('site') or SITE
    sterren = '★' * int(d.get('sterren') or 0)
    return f'''
<tr><td style="padding:0 20px 8px;">
 <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#ffffff;border-radius:8px;overflow:hidden;box-shadow:0 4px 10px rgba(0,0,0,.1);">
  <tr><td style="position:relative;"><a href="{e(url)}" target="_blank"><img src="{e(d.get('mailfoto') or d['foto'])}" width="560" alt="{e(d['titel'])}" style="display:block;width:100%;max-width:560px;height:auto;border:0;border-radius:8px 8px 0 0;"></a></td></tr>
  <tr><td style="padding:18px 22px 22px;font-family:{FONT};color:{DONKER};">
   <div style="display:inline-block;background:{BLAUW};color:#ffffff;font-weight:700;font-size:13px;padding:5px 11px;border-radius:4px;margin-bottom:10px;">⭐ {e(label)}</div>
   <div style="font-family:{KOP};font-size:25px;font-weight:700;line-height:1.25;color:{DONKER};">{e(d['titel'])}</div>
   <div style="font-size:15px;color:#666666;margin:4px 0 12px;">📍 {e(plek(d))} &nbsp;<span style="color:{GEEL};letter-spacing:1px;">{sterren}</span></div>
   <div>{chips(d, vandaag)}</div>
   <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-top:10px;"><tr>
    <td style="font-family:{FONT};vertical-align:middle;padding:6px 0;">{prijsblok(d, groot=True)}<br><span style="font-size:12px;color:#888888;">bij {e(d['aanbieder'])}</span></td>
   </tr><tr><td style="padding-top:12px;">{knop('Ja, deze wil ik zien! →', url, groot=True)}</td></tr></table>
  </td></tr>
 </table>
</td></tr>'''


def kleine_kaart(d, vandaag):
    """Inhoud van één kaart; de kaart zelf is de tabelcel in raster(), zodat kaarten naast elkaar even hoog zijn."""
    sterren = '★' * int(d.get('sterren') or 0)
    return f'''<a href="{e(d.get('site') or SITE)}" target="_blank"><img src="{e(d.get('mailfoto') or d['foto'])}" width="262" height="175" alt="{e(d['titel'])}" style="display:block;width:100%;max-width:100%;height:auto;border:0;border-radius:8px 8px 0 0;"></a>
  <div style="padding:12px 14px 16px;font-family:{FONT};color:{DONKER};">
   <div style="font-family:{KOP};font-size:17px;font-weight:700;line-height:1.3;color:{DONKER};">{e(d['titel'])}</div>
   <div style="font-size:13px;color:#666666;margin:3px 0 8px;">📍 {e(plek(d))} <span style="color:{GEEL};">{sterren}</span></div>
   <div>{chips(d, vandaag, klein=True)}</div>
   <div style="margin:6px 0 10px;">{prijsblok(d)}</div>
   {knop('Bekijk deal', d.get('site') or SITE)}
  </div>'''


def raster(deals, vandaag):
    """Twee even grote kaarten naast elkaar (zelfde tabelrij = zelfde hoogte); op een telefoon onder elkaar."""
    kaart_td = ('class="vvj-kol" width="50%" valign="top" style="width:50%;background:#ffffff;border-radius:8px;'
                'box-shadow:0 4px 10px rgba(0,0,0,.1);vertical-align:top;"')
    rijen = []
    for i in range(0, len(deals), 2):
        paar = deals[i:i + 2]
        cellen = f'<td {kaart_td}>{kleine_kaart(paar[0], vandaag)}</td>'
        cellen += '<td class="vvj-tussen" width="16" style="width:16px;font-size:0;line-height:0;">&nbsp;</td>'
        cellen += f'<td {kaart_td}>{kleine_kaart(paar[1], vandaag)}</td>' if len(paar) > 1 else '<td class="vvj-kol" width="50%">&nbsp;</td>'
        rijen.append(f'<tr><td style="padding:0 20px 16px;"><table role="presentation" width="100%" cellpadding="0" '
                     f'cellspacing="0" border="0" style="table-layout:fixed;"><tr>{cellen}</tr></table></td></tr>')
    return ''.join(rijen)


def kopje(tekst):
    return (f'<tr><td style="padding:22px 26px 12px;font-family:{KOP};font-size:21px;font-weight:700;color:{BLAUW};">'
            f'{tekst}</td></tr>')


def mailfoto(url, naam, b, h):
    """Haalt de foto op, snijdt hem bij tot precies b x h en zet hem op GitHub Pages, zodat alle kaarten in de mail
    even groot zijn (mailprogramma's kunnen zelf niet netjes bijsnijden). Lukt het niet, dan de originele foto."""
    try:
        import io
        import urllib.request
        from PIL import Image, ImageOps
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (nieuwsbrief)'})
        with urllib.request.urlopen(req, timeout=30) as r:
            img = Image.open(io.BytesIO(r.read())).convert('RGB')
        img = ImageOps.fit(img, (b, h), Image.LANCZOS, centering=(0.5, 0.5))
        os.makedirs(os.path.join(MAP, 'img'), exist_ok=True)
        img.save(os.path.join(MAP, 'img', naam + '.jpg'), 'JPEG', quality=82, optimize=True, progressive=True)
        return f'{PAGES}nieuwsbrief/img/{naam}.jpg'
    except Exception as fout:
        print(f'Foto {naam} niet bij te snijden ({fout}); originele foto gebruikt.', file=sys.stderr)
        return url


def mail_link(d):
    """Waar een deal in de mail heen linkt: altijd de eigen tussenpagina, behalve Favotrip.
    Silke (17-12): Favotrip-deals mogen direct naar Favotrip (met haar ref-link), alle andere deals niet."""
    if d.get('aanbieder') == 'Favotrip' and 'favotrip.nl' in (d.get('link') or ''):
        return d['link']
    return d['eigen']


def tussenpaginas(vandaag, deals):
    """Elke deal krijgt een eigen, blijvende pagina op de site (/nieuwsbrief-deal?deal=<id>), in de layout van de
    deal van de dag. De mail linkt daarheen, nooit direct naar de reisorganisatie. Deze bestanden blijven altijd
    bewaard, zodat oude links uit eerdere nieuwsbrieven blijven werken."""
    map_deals = os.path.join(MAP, 'deals')
    os.makedirs(map_deals, exist_ok=True)
    pad_lijst = os.path.join(map_deals, 'archief.json')
    lijst = json.load(open(pad_lijst, encoding='utf-8'))['deals'] if os.path.exists(pad_lijst) else []
    nieuw = []
    for i, d in enumerate(deals, 1):
        did = f'{vandaag.isoformat()}-{i}'
        schoon = {k: v for k, v in d.items() if not k.startswith('_')}
        schoon.update(land=land_van(d), verzorging=d.get('verzorging') or '')
        if d.get('_special'):
            t = teksten_special(schoon)
        else:
            t = teksten(schoon, d['_vergelijking'], vandaag.toordinal() + i)
            t['waarom'] = t['waarom'].replace('Dit is de beste deal van vandaag', 'Een topdeal uit onze nieuwsbrief')
        with open(os.path.join(map_deals, did + '.json'), 'w', encoding='utf-8') as fh:
            json.dump({'datum': vandaag.isoformat(), 'nieuwsbrief': True, 'deal': schoon, 'teksten': t},
                      fh, ensure_ascii=False, indent=1)
        d['eigen'] = f'{SITE}/nieuwsbrief-deal?deal={did}'
        d['site'] = mail_link(d)
        d['mailfoto'] = mailfoto(d['foto'], did, 560, 374) if os.environ.get('PRIJSCHECK') != '0' else d['foto']
        nieuw.append({'id': did, 'datum': vandaag.isoformat(), 'titel': schoon['titel'], 'land': schoon['land'],
                      'plaats': schoon.get('plaats') or schoon['land'], 'dagen': schoon.get('dagen'),
                      'verzorging': schoon['verzorging'], 'prijs': schoon['prijs'], 'foto': schoon.get('foto'),
                      'vertrek': schoon.get('vertrek'), 'vanaf': bool(schoon.get('vanaf')),
                      'zonder_pp': bool(schoon.get('zonder_pp'))})
    ids = {n['id'] for n in nieuw}
    lijst = nieuw + [x for x in lijst if x['id'] not in ids]
    with open(pad_lijst, 'w', encoding='utf-8') as fh:
        json.dump({'deals': lijst}, fh, ensure_ascii=False, indent=1)


def onderwerp_van(editie, hoofd, aantal):
    """Silke 17-12: 13% opens bij een algemene onderwerpregel. Daarom een concrete bestemming en prijs van de
    topdeal bovenaan in het onderwerp (bijv. "Tenerife 8 dagen vanaf €399")."""
    plaats = (hoofd.get('plaats') or '').strip()
    waar = plaats if plaats and len(plaats) <= 18 else land_van(hoofd)
    prijs = euro(hoofd['prijs']) + ('' if hoofd.get('zonder_pp') else ' p.p.')
    if editie.get('special') == 'kerstmarkt':
        return f'Kerstmarkt {waar} vanaf {prijs} 🎄 + {aantal - 1} andere tips'
    if editie.get('special') == 'weekendjeweg':
        park = 'Center Parcs' if hoofd['aanbieder'] == 'Center Parcs' else 'Landal'
        return f'Weekendje weg: {park} {waar} vanaf {prijs} 🏡 + {aantal - 1} andere parken'
    wat = f"{waar} {hoofd['dagen']} dagen" if hoofd.get('dagen') else waar
    if editie['naam'] == 'donderdag':
        return f'Last minute: {wat} vanaf {prijs} ⏰'
    if editie['naam'] == 'zaterdag':
        return f'{wat} vanaf {prijs} 🌴 plan je volgende vakantie'
    return f'{wat} vanaf {prijs} ☀️ + {aantal - 1} andere deals'


LAND_EMOJI = {'Curaçao': '🌴', 'Aruba': '🌴', 'Bonaire': '🌴', 'Kaapverdië': '☀️', 'Egypte': '🐪', 'Turkije': '🌊',
              'Spanje': '☀️', 'Griekenland': '🏛️', 'Mexico': '🌮', 'Thailand': '🐘', 'Duitsland': '🎄', 'België': '🎄',
              'Frankrijk': '🥐', 'Nederland': '🇳🇱', 'Dominicaanse Republiek': '🌴', 'Marokko': '🕌'}


def community_tekst(editie, vandaag, alle):
    """Kant-en-klaar bericht voor het Instagram-community/broadcastkanaal (Silke 17-12: bij elke nieuwsbrief).
    Linkt naar de tussenpagina op de eigen site, nooit direct naar de reisorganisatie."""
    kop = {
        'dinsdag': '💌 Deals van de week!',
        'donderdag': '⏰ Last minute alert!',
        'zaterdag': '🌴 Plan je volgende vakantie!',
    }[editie['naam']]
    if editie.get('special') == 'kerstmarkt':
        kop = '🎄 Kerstmarkt special!'
    if editie.get('special') == 'weekendjeweg':
        kop = '🏡 Weekendje weg special!'
    # opbouw zoals Silke hem zelf aanpaste (17-12)
    kop += ' Onze nieuwsbrief is vandaag verstuurd en dit zijn de beste deals:'
    regels = [kop, '']
    for d in alle:
        plaats = (d.get('plaats') or '').strip()
        waar = plaats if plaats and plaats != land_van(d) else land_van(d)
        if plaats and plaats != land_van(d) and len(plaats) <= 18:
            waar = f'{plaats}, {land_van(d)}'
        naam = re.sub(r'^Fly & Go ', '', d['titel'].split(' | ')[0].strip())
        vertrek = d.get('vertrek') or ''
        woord = 'aankomst' if d.get('vlucht') is False else 'vertrek'
        vertrek = f"{woord} {int(vertrek[8:10])} {MAAND_KORT[int(vertrek[5:7]) - 1]}" if vertrek else ''
        extra = [f"{d['dagen']} dagen" if d.get('dagen') else '', (d.get('verzorging') or '').lower(), vertrek]
        extra = ', '.join(x for x in extra if x)
        prijs = 'v.a. ' + euro(d['prijs']) + ('' if d.get('zonder_pp') else ' p.p.')
        icoon = {'kerstmarkt': '🎄', 'weekendjeweg': '🏡'}.get(editie.get('special')) or LAND_EMOJI.get(land_van(d), '✈️')
        regels.append(f"{icoon} {waar}: {naam}" + (f' ({extra})' if extra else '') + f' {prijs}')
    eerste = next((d.get('eigen') for d in alle if d.get('eigen')), f'{SITE}/nieuwsbrief-deal')
    regels += ['', 'Wees er snel bij, want op = op!', '', f'👉 Bekijk de deals: {eerste}', '',
               'Wil jij deze deals in de toekomst als eerste ontvangen? Meld je aan via onze site '
               '(onderaan de pagina) en mis nooit meer een deal 💙']
    return '\n'.join(regels) + '\n'


def voorvertoning_van(editie, alle):
    """Korte voorvertoningstekst (de regel onder het onderwerp in de inbox)."""
    goedkoopst = euro(min(d['prijs'] for d in alle))
    return f'Plus {len(alle) - 1} andere deals vanaf {goedkoopst}. Prijzen vandaag gecheckt.'


def inhoud(editie, vandaag, deals, dvdd=None):
    """De nieuwsbrief zelf (zonder afmeldlink: die zet Mailchimp eronder via de template)."""
    alle = ([dvdd] if dvdd else []) + deals
    goedkoopst = min(d['prijs'] for d in alle)
    landen = {land_van(d) for d in alle}
    warm = max(((graden(d, vandaag) or 0, land_van(d)) for d in alle), default=(0, ''))
    voorvertoning = voorvertoning_van(editie, alle)
    datum = f'{DAGNAMEN[vandaag.weekday()]} {vandaag.day} {MAANDEN[vandaag.month - 1]}'
    webversie = f'{PAGES}nieuwsbrief/{vandaag.isoformat()}.html'
    tip = editie.get('tip') or TIPS[editie['naam']][vandaag.isocalendar()[1] % len(TIPS[editie['naam']])]

    if dvdd:
        boven = hoofddeal(dvdd, vandaag, 'Deal van de dag', f"{SITE}/deal-van-de-dag?datum={vandaag.isoformat()}")
        rest = deals
    else:
        boven = hoofddeal(deals[0], vandaag, editie.get('label', 'Topdeal van vandaag'))
        rest = deals[1:]

    feitjes = [(f'{len(alle)}', 'deals'), (euro(goedkoopst), 'laagste prijs'), (str(len(landen)), 'landen')]
    if warm[0] >= 20:
        feitjes.append((f'{round(warm[0])}°C', f'in {warm[1]}'))
    feit_html = ''.join(
        f'<td align="center" style="padding:10px 4px;font-family:{FONT};color:{DONKER};">'
        f'<div style="font-family:{KOP};font-size:21px;font-weight:700;color:{BLAUW};">{e(a)}</div>'
        f'<div style="font-size:12px;color:#666666;">{e(b)}</div></td>' for a, b in feitjes)
    thema_html = ''.join(
        f'<a href="{e(u)}" target="_blank" style="display:inline-block;margin:0 4px 8px;padding:8px 14px;border-radius:4px;'
        f'background:#ffffff;border:1px solid {BLAUW};color:{BLAUW};font-family:{FONT};font-size:14px;font-weight:700;'
        f'text-decoration:none;">{e(t)}</a>' for t, u in THEMA_KNOPPEN)

    return f'''<div style="display:none;max-height:0;overflow:hidden;opacity:0;">{e(voorvertoning)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{LICHT};">
<tr><td align="center" style="padding:14px 6px 0;">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px;">
 <tr><td style="padding:0 20px 10px;font-family:{FONT};font-size:12px;color:#888888;text-align:right;"><a href="{e(webversie)}" style="color:#888888;">Bekijk in je browser</a></td></tr>
 <tr><td style="padding:0 20px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td style="background:#ffffff;border-radius:8px;box-shadow:0 4px 10px rgba(0,0,0,.1);padding:28px 26px 22px;text-align:center;font-family:{FONT};">
  <a href="{SITE}" target="_blank"><img src="{PAGES}img/logo.png" width="190" alt="Vakantiedeals voor jou" style="display:inline-block;width:190px;max-width:60%;height:auto;border:0;"></a>
  <div style="margin-top:18px;font-family:{KOP};font-size:28px;line-height:1.2;font-weight:700;color:{BLAUW};">{e(editie.get('groet') or GROET[editie['naam']])}</div>
  <div style="margin:10px auto 0;max-width:470px;font-size:16px;line-height:1.6;color:{DONKER};">{e(editie['intro'])}</div>
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-top:18px;border-top:1px solid #e3eef3;"><tr>{feit_html}</tr></table>
 </td></tr></table></td></tr>
 <tr><td style="height:22px;line-height:22px;font-size:0;">&nbsp;</td></tr>
 {boven}
 {kopje('Meer deals die je niet wilt missen 👇') if rest else ''}
 {raster(rest, vandaag)}
 <tr><td style="padding:8px 20px 0;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#ffffff;border-radius:8px;box-shadow:0 4px 10px rgba(0,0,0,.1);"><tr>
   <td style="padding:18px 22px;font-family:{FONT};color:{DONKER};border-left:4px solid {BLAUW};border-radius:8px;">
    <div style="font-family:{KOP};font-size:17px;font-weight:700;color:{BLAUW};margin-bottom:6px;">💡 Reistip van de week</div>
    <div style="font-size:15px;line-height:1.6;color:{DONKER};">{e(tip)}</div>
   </td></tr></table>
 </td></tr>
 <tr><td align="center" style="padding:26px 20px 6px;font-family:{FONT};color:{DONKER};">
  <div style="font-family:{KOP};font-size:19px;font-weight:700;color:{BLAUW};margin-bottom:12px;">Waar heb jij zin in?</div>
  <div>{thema_html}</div>
 </td></tr>
 <tr><td align="center" style="padding:16px 28px 20px;font-family:{FONT};color:{DONKER};">
  <div style="font-size:16px;color:{DONKER};">Zonnige groet,<br>Vakantiedeals voor jou ☀️</div>
  <p style="margin:16px 0 0;font-size:11px;line-height:1.5;color:#8aa0ae;">Prijzen zijn {'vanafprijzen' if any(d.get('zonder_pp') for d in alle) else 'per persoon'} en op {e(datum)} nagekeken bij de reisorganisatie. Daarna kunnen prijs en beschikbaarheid veranderen. Via de links in deze mail kunnen wij een kleine vergoeding krijgen; jij betaalt daar niets extra voor.</p>
 </td></tr>
</table>
</td></tr></table>'''


MOBIEL = ('<style>@media only screen and (max-width:520px){.vvj-kol{display:block!important;width:100%!important;'
          'margin-bottom:16px!important}.vvj-tussen{display:none!important}}</style>')


def pagina(titel, body):
    return (f'<!DOCTYPE html><html lang="nl"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1"><title>{e(titel)}</title><link href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@700&family=Roboto:wght@400;700&display=swap" rel="stylesheet">{MOBIEL}</head>'
            f'<body style="margin:0;padding:0;background:{LICHT};">{body}</body></html>')


# ---------------------------------------------------------------- rss

def rss(naam, items):
    kanaal = {'dinsdag': 'dinsdag 09:00', 'donderdag': 'donderdag 12:00', 'zaterdag': 'zaterdag 10:00'}[naam]
    regels = ['<?xml version="1.0" encoding="UTF-8"?>',
              '<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/">',
              '<channel>',
              f'<title>Vakantiedeals voor jou: nieuwsbrief {kanaal}</title>',
              f'<link>{SITE}</link>',
              '<description>Automatische nieuwsbrief met gecontroleerde vakantiedeals</description>',
              '<language>nl-nl</language>']
    for it in items:
        body = open(os.path.join(MAP, it['bestand'] + '.inhoud.html'), encoding='utf-8').read()
        body = body.replace(']]>', ']]]]><![CDATA[>')
        url = f"{PAGES}nieuwsbrief/{it['bestand']}.html"
        regels += ['<item>',
                   f"<title>{e(it['onderwerp'])}</title>",
                   f'<link>{url}</link>',
                   f'<guid isPermaLink="true">{url}</guid>',
                   f"<pubDate>{it['pubdate']}</pubDate>",
                   f'<description><![CDATA[{body}]]></description>',
                   f'<content:encoded><![CDATA[{body}]]></content:encoded>',
                   '</item>']
    regels += ['</channel>', '</rss>', '']
    return '\n'.join(regels)


# ---------------------------------------------------------------- main

def naar_mailchimp(item, editie, vandaag, body):
    """Zet de editie direct in Mailchimp en plant hem in (als het secret MAILCHIMP_KEY er is)."""
    if not os.environ.get('MAILCHIMP_KEY'):
        print('Geen MAILCHIMP_KEY: alleen de RSS-feed bijgewerkt.')
        return
    from mailchimp_nieuwsbrief import MailchimpFout, inplannen
    n = len(item.get('hotels', []))
    voorvertoning = item.get('voorvertoning') or f"{n} deals, prijzen vandaag gecheckt. {editie.get('emoji') or EMOJI[editie['naam']]}"
    try:
        cid, status = inplannen(editie, vandaag, item['onderwerp'], body, voorvertoning)
        item['campagne'] = cid
        print(f'Mailchimp: campagne {cid} {status}')
    except (MailchimpFout, OSError, KeyError) as fout:
        print(f'Mailchimp lukte niet: {fout}', file=sys.stderr)


def opnieuw_opmaken(item, editie, vandaag):
    """Maakt de editie van vandaag opnieuw op met de nieuwste opmaak, met dezelfde (al gecontroleerde) deals en
    dezelfde tussenpagina's, en zet hem als nieuw concept in Mailchimp. Er gaat niets automatisch de deur uit:
    het oude concept blijft staan en Silke keurt het nieuwe zelf goed. Starten via de Action 'Nieuwsbrief opnieuw'."""
    map_deals = os.path.join(MAP, 'deals')
    deals = []
    for i in range(1, 50):
        pad = os.path.join(map_deals, f'{vandaag.isoformat()}-{i}.json')
        if not os.path.exists(pad):
            break
        d = json.load(open(pad, encoding='utf-8'))['deal']
        did = f'{vandaag.isoformat()}-{i}'
        d['eigen'] = f'{SITE}/nieuwsbrief-deal?deal={did}'
        d['site'] = mail_link(d)
        d['mailfoto'] = mailfoto(d['foto'], did, 560, 374)
        deals.append(d)
    dvdd = None
    if editie['naam'] == 'dinsdag':
        try:
            j = json.load(open(os.path.join(DOCS, 'deal-van-de-dag.json'), encoding='utf-8'))
            if j.get('datum') == vandaag.isoformat() and j.get('deal', {}).get('prijs_gecontroleerd'):
                dvdd = dict(j['deal'])
                dvdd['mailfoto'] = mailfoto(dvdd['foto'], f'{vandaag.isoformat()}-dvdd', 560, 374)
        except Exception:
            pass
    if not deals:
        print('Geen opgeslagen deals van vandaag gevonden; niets opnieuw gemaakt.', file=sys.stderr)
        return
    body = inhoud(editie, vandaag, deals, dvdd)
    with open(os.path.join(MAP, item['bestand'] + '.inhoud.html'), 'w', encoding='utf-8') as fh:
        fh.write(body)
    with open(os.path.join(MAP, item['bestand'] + '.html'), 'w', encoding='utf-8') as fh:
        fh.write(pagina(item['onderwerp'], body))
    oud = item.get('campagne')
    naar_mailchimp(item, editie, vandaag, body)
    if oud and item.get('campagne') != oud:
        item.setdefault('oude_campagnes', []).append(oud)
    print(f"Nieuwsbrief {editie['naam']} opnieuw opgemaakt ({len(deals)} deals); nieuw concept: {item.get('campagne')}")


def main():
    nu = datetime.now(NL)
    vandaag = nu.date()
    forceer = os.environ.get('NIEUWSBRIEF_EDITIE')
    if forceer:
        editie = next(v for v in EDITIES.values() if v['naam'] == forceer)
    elif vandaag.weekday() in EDITIES:
        editie = EDITIES[vandaag.weekday()]
    else:
        print('Vandaag geen nieuwsbrief (alleen dinsdag, donderdag en zaterdag).')
        return
    special = SPECIALS.get(os.environ.get('NIEUWSBRIEF_SPECIAL') or vandaag.isoformat())
    if special and (not forceer or forceer == special['naam']):
        editie = special
    os.makedirs(MAP, exist_ok=True)
    pad_archief = os.path.join(MAP, 'archief.json')
    archief = json.load(open(pad_archief, encoding='utf-8')) if os.path.exists(pad_archief) else []
    bestaand = next((a for a in archief if a['datum'] == vandaag.isoformat() and a['editie'] == editie['naam']), None)
    if bestaand and os.environ.get('NIEUWSBRIEF_OPNIEUW') == '1':
        opnieuw_opmaken(bestaand, editie, vandaag)
        with open(pad_archief, 'w', encoding='utf-8') as fh:
            json.dump(archief, fh, ensure_ascii=False, indent=1)
        return
    if bestaand and not forceer:
        print('De nieuwsbrief van vandaag staat er al; niet opnieuw maken.')
        if not bestaand.get('campagne'):  # vorige keer niet in Mailchimp gekomen? dan nu nog proberen
            body = open(os.path.join(MAP, bestaand['bestand'] + '.inhoud.html'), encoding='utf-8').read()
            naar_mailchimp(bestaand, editie, vandaag, body)
            with open(pad_archief, 'w', encoding='utf-8') as fh:
                json.dump(archief, fh, ensure_ascii=False, indent=1)
        return

    deals = json.load(open(os.path.join(DOCS, 'deals.json'), encoding='utf-8'))['deals']

    # deal van de dag (alleen dinsdag), en die is al gecontroleerd
    dvdd = None
    if editie['naam'] == 'dinsdag':
        try:
            j = json.load(open(os.path.join(DOCS, 'deal-van-de-dag.json'), encoding='utf-8'))
            if j.get('datum') == vandaag.isoformat() and j.get('deal', {}).get('prijs_gecontroleerd'):
                dvdd = j['deal']
        except Exception:
            pass

    # hotels uit de vorige twee edities niet meteen herhalen
    uitsluiten = {k for a in archief[:2] for k in a.get('hotels', [])}
    if dvdd:
        uitsluiten.add(sleutel(dvdd['titel']))
    gekozen, logboek = [], []
    if editie.get('special'):
        lijst = kandidaten_special(deals, vandaag, editie, uitsluiten)
        print(f"Special {editie['special']}: {len(lijst)} kandidaten")
        gekozen, logboek = gecontroleerd(lijst, AANTAL, editie, vandaag)
        if len(gekozen) < 3:
            print(f'Special: maar {len(gekozen)} kloppende prijzen; dan de gewone editie.', file=sys.stderr)
            editie = next(v for v in EDITIES.values() if v['naam'] == editie['naam'])
    if editie.get('special'):
        dvdd = None  # een special gaat helemaal over zijn thema, zonder deal van de dag erboven
    if not editie.get('special'):
        lijst = kandidaten(deals, vandaag, editie, uitsluiten)
        gekozen, meer = gecontroleerd(lijst, AANTAL, editie, vandaag)
        logboek += meer
    if len(gekozen) < 3 and not dvdd:
        print(f'Maar {len(gekozen)} deals met een kloppende prijs; geen nieuwsbrief vandaag (Mailchimp verstuurt dan niets).',
              file=sys.stderr)
        return

    tussenpaginas(vandaag, gekozen)
    if dvdd and os.environ.get('PRIJSCHECK') != '0':
        dvdd = dict(dvdd, mailfoto=mailfoto(dvdd['foto'], f'{vandaag.isoformat()}-dvdd', 560, 374))
    alle = ([dvdd] if dvdd else []) + gekozen
    onderwerp = onderwerp_van(editie, alle[0], len(alle))
    body = inhoud(editie, vandaag, gekozen, dvdd)
    bestand = vandaag.isoformat()
    with open(os.path.join(MAP, bestand + '.inhoud.html'), 'w', encoding='utf-8') as fh:
        fh.write(body)
    with open(os.path.join(MAP, bestand + '.html'), 'w', encoding='utf-8') as fh:
        fh.write(pagina(onderwerp, body))

    archief = [a for a in archief if a['bestand'] != bestand]
    archief.insert(0, {
        'datum': vandaag.isoformat(), 'editie': editie['naam'], 'bestand': bestand, 'onderwerp': onderwerp,
        'pubdate': format_datetime(datetime.now(timezone.utc)),
        'hotels': [sleutel(d['titel']) for d in gekozen] + ([sleutel(dvdd['titel'])] if dvdd else []),
        'deals': [{'titel': d['titel'], 'aanbieder': d['aanbieder'], 'prijs': d['prijs']} for d in gekozen],
        'controles': len(logboek),
        'voorvertoning': voorvertoning_van(editie, alle),
    })
    with open(os.path.join(MAP, bestand + '-instagram.txt'), 'w', encoding='utf-8') as fh:
        fh.write(community_tekst(editie, vandaag, alle))
    if not forceer:
        naar_mailchimp(archief[0], editie, vandaag, body)
    archief = archief[:60]
    with open(pad_archief, 'w', encoding='utf-8') as fh:
        json.dump(archief, fh, ensure_ascii=False, indent=1)

    # feeds: per editie de laatste 4
    for naam in ('dinsdag', 'donderdag', 'zaterdag'):
        items = [a for a in archief if a['editie'] == naam][:4]
        with open(os.path.join(MAP, f'{naam}.xml'), 'w', encoding='utf-8') as fh:
            fh.write(rss(naam, items))

    # oude bestanden opruimen (ouder dan 8 weken)
    grens = (vandaag - timedelta(weeks=8)).isoformat()
    for f in os.listdir(MAP):
        if f[:10] < grens and f[:4].isdigit():
            os.remove(os.path.join(MAP, f))
    print(f"Nieuwsbrief {editie['naam']} gemaakt: {onderwerp} ({len(gekozen)} deals"
          f"{' + deal van de dag' if dvdd else ''}, {len(logboek)} prijzen gecontroleerd)")


if __name__ == '__main__':
    main()
