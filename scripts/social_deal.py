"""Kiest elke dag een extra deal om te delen op TikTok (en andere socials): de "social deal".

Draait in de dagelijkse workflow na deal_van_de_dag.py. Hoe het werkt:
- Dezelfde rangorde als de deal van de dag (beste prijs-kwaliteit, weer, afwisseling), maar het is een vierde,
  andere deal: niet een van de 3 deals van de dag, uit een ander land dan die 3, en een hotel dat de afgelopen
  30 dagen niet als social deal (of als deal van de dag) voorbijkwam.
- Ook deze deal moet door de prijscontrole op de site van de aanbieder (scripts/prijscheck.py). Lukt dat bij
  geen enkele, dan blijft de social deal van gisteren staan.
- Het moet een deal zijn die aanslaat op TikTok (Silke 17-12: "Chambéry in Frankrijk gaat niet aanslaan"):
  een stedentrip naar een bekende stad, een echte zonvakantie (populaire zonbestemming, warm genoeg) of een
  vroegboekdeal voor de zomervakantie. Elke dag is een ander soort aan de beurt (zon, stad, zomer), zie leuk().
- Draait het script vaker op één dag, dan blijft de social deal van die dag staan (zolang hij in de feed staat).

Schrijft:
- docs/social-deal.json                     de social deal van vandaag (+ geschiedenis van 60 dagen)
- docs/social-deal/<datum>.json             elke dag blijft voor altijd online
- docs/social-deal/archief.json             lijst van alle dagen
- docs/social-deal/tiktok-tekst.txt         TikTok-tekst: openingszin, oproep om te reageren, details, hashtags
                                            (ook als tiktok-tekst-<datum>.txt, de laatste 14 dagen)

De pagina is https://www.vakantiedealsvoorjou.nl/gezien-op-de-socials (altijd de deal van vandaag) en elke dag
heeft een eigen pagina: /gezien-op-de-socials?datum=JJJJ-MM-DD.
"""
import glob
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

from deal_van_de_dag import (DAGNAMEN, MAANDEN, MIN_DAGEN_VER, NL, datum_nl, euro, kies_gecontroleerd, land_van,
                             rangorde, sleutel, ver_weg, teksten, temperatuur, vz_groep, zonvakantie)

HIER = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HIER, '..', 'docs')
MAP = os.path.join(DOCS, 'social-deal')
PAD = os.path.join(DOCS, 'social-deal.json')
SITE = 'https://www.vakantiedealsvoorjou.nl/gezien-op-de-socials'
BEWAAR_BEELDEN = 14  # zoveel dagen TikTok-teksten bewaren we


def schoon(t):
    import unicodedata
    t = unicodedata.normalize('NFD', (t or '').lower().replace('-', ' '))
    return ''.join(c for c in t if not unicodedata.combining(c)).strip()


# Bekende steden voor een stedentrip (zonder accenten, kleine letters)
STEDEN = {
    'barcelona', 'madrid', 'malaga', 'sevilla', 'valencia', 'lissabon', 'porto', 'rome', 'milaan', 'venetie',
    'florence', 'napels', 'athene', 'istanbul', 'marrakech', 'parijs', 'londen', 'berlijn', 'praag', 'boedapest',
    'wenen', 'kopenhagen', 'stockholm', 'krakau', 'edinburgh', 'dublin', 'dubrovnik', 'valletta', 'new york',
    'dubai', 'hamburg', 'munchen', 'brussel', 'antwerpen', 'nice', 'bologna', 'verona', 'palermo', 'riga',
    'tallinn', 'warschau', 'oslo', 'reykjavik', 'bangkok', 'tokio', 'las vegas', 'miami',
    'london', 'liverpool', 'manchester', 'abu dhabi',
}
# Echte wintersportplaatsen (in de feed heten ook stadshotels in Graz of Bern 'wintersport'; die tellen niet)
WINTERSPORT = {
    'solden', 'ischgl', 'saalbach', 'hinterglemm', 'zell am see', 'kaprun', 'mayrhofen', 'kitzbuhel', 'obergurgl',
    'st anton', 'sankt anton', 'lech', 'serfaus', 'gerlos', 'flachau', 'schladming', 'bad gastein', 'bad hofgastein',
    'bischofshofen', 'obertauern', 'zillertal', 'kuhtai', 'seefeld', 'westendorf', 'soll', 'ellmau', 'alpbach',
    'val thorens', 'tignes', 'val d isere', 'les deux alpes', 'alpe d huez', 'la plagne', 'les arcs', 'courchevel',
    'meribel', 'chamonix', 'avoriaz', 'morzine', 'livigno', 'cortina d ampezzo', 'auronzo', 'val di fassa',
    'canazei', 'selva', 'val gardena', 'bormio', 'cervinia', 'madonna di campiglio', 'zermatt', 'verbier',
    'grindelwald', 'davos', 'st moritz', 'saas fee', 'laax', 'andorra', 'soldeu', 'pas de la casa', 'arinsal',
}
# Zonbestemmingen die mensen kennen en waar ze van dromen (geen Bulgarije, Albanië of Gambia)
ZONLANDEN = {
    'Griekenland', 'Spanje', 'Egypte', 'Turkije', 'Portugal', 'Italië', 'Cyprus', 'Malta', 'Kroatië', 'Marokko',
    'Kaapverdië', 'Verenigde Arabische Emiraten', 'Qatar', 'Oman', 'Thailand', 'Indonesië', 'Sri Lanka',
    'Malediven', 'Tanzania', 'Curaçao', 'Bonaire', 'Aruba', 'Dominicaanse Republiek', 'Jamaica', 'Mexico',
    'Mauritius', 'Tunesië',
}
SOORTEN = ['zon', 'stad', 'zomer', 'winter']  # elke dag is een ander soort als eerste aan de beurt


def kerst(d):
    """Vertrek rond de kerst (19 t/m 31 december): die deals gaan in december voor alles."""
    v = d.get('vertrek') or ''
    return v[5:7] == '12' and v[8:10] >= '19'


# Verre bestemmingen (VER_WEG, MIN_DAGEN_VER, ver_weg) staan nu in deal_van_de_dag.py (Silke 22-12)
LAND_PAUZE = 7  # zoveel dagen komt hetzelfde land niet terug als social deal (Silke 22-12)


def soort(d, vandaag):
    """'stad', 'winter', 'zomer' (vroegboek zomervakantie), 'zon', of None als de deal niet leuk genoeg is."""
    themas = set(d.get('themas') or [])
    if ver_weg(d) and (d.get('dagen') or 0) < MIN_DAGEN_VER:
        return None  # verre reis korter dan 8 dagen: niet als social deal
    plaats = schoon(d.get('plaats'))
    if plaats in WINTERSPORT and (d.get('vertrek') or '9') <= (vandaag + timedelta(days=120)).isoformat():
        return 'winter'
    if themas & {'wintersport', 'vakantieparken', 'dagjesuit'}:
        return None
    if plaats in STEDEN and ('stedentrip' in themas or 'weekendjeweg' in themas or d.get('dagen', 9) <= 6):
        return 'stad'
    if land_van(d) not in ZONLANDEN or not zonvakantie(d):
        return None
    if int(d.get('sterren') or 0) < 4:
        return None  # zonvakantie op TikTok: minimaal 4 sterren
    warm = temperatuur(d, vandaag)
    if warm is None or warm < 22 or warm > 36:
        return None  # te fris, of juist veel te heet (Dubai in juli)
    vertrek = d.get('vertrek') or ''
    if vertrek[5:7] in ('06', '07', '08') and vertrek >= (vandaag.replace(day=1)).isoformat()[:4] + '-05':
        return 'zomer'
    if vertrek and vertrek > (vandaag + timedelta(days=150)).isoformat():
        return None  # zonvakantie pas over een half jaar of later spreekt minder aan (zomer telt wel)
    return 'zon'


def bekend(d):
    """Kent iedereen deze plek? (eiland zoals Kreta, of een bekende plaats zoals Hurghada of Barcelona)"""
    from maak_story import BEKEND, eiland
    p = schoon(d.get('plaats'))
    return p in STEDEN or p in {schoon(b) for b in BEKEND} or bool(eiland(d))


def leuk(kandidaten, vandaag):
    """Alleen deals die aanslaan op TikTok; het soort van vandaag (zon / stad / zomer) eerst."""
    eerst = SOORTEN[vandaag.toordinal() % len(SOORTEN)]
    met = [(k, soort(k[0], vandaag)) for k in kandidaten]
    met = [(k, s) for k, s in met if s]
    # volgorde: soort van vandaag eerst, daarbinnen bekende plekken eerst, verder de rangorde (prijs-kwaliteit)
    return [k for _, k, _ in sorted(((i, k, s) for i, (k, s) in enumerate(met)),
                                     key=lambda x: (not kerst(x[1][0]), x[2] != eerst, not bekend(x[1][0]), x[0]))]


def verdacht(deal, feedprijs):
    """Een 'vanaf'-prijs op de site die veel lager is dan in de feed, is vaak zonder vlucht of een andere reis
    (17-12: Londen feed €370, site 'vanaf €131'). Die zetten we niet op TikTok."""
    # Silke 17-12 ("met een prijs die klopt aub"): een vanaf-prijs zonder vaste datum (Prijsvrij) is op de site
    # vaak niet de prijs die de kijker ziet. Op TikTok alleen deals met een vaste datum en precies die prijs.
    return bool(deal.get('vanaf') or not deal.get('vertrek'))


# zonder datum in de link (kijker ziet een andere prijs) of een botcontrole die de prijscheck altijd tegenhoudt.
# Prijsvrij mag weer (Silke 20-12), maar alleen als de prijscheck op de site een reis met vaste datum en prijs vindt
# (reis_van_site); een losse 'vanaf'-prijs zonder datum keurt verdacht() af. VakantieDiscounter toont de prijscheck
# een botcontrole ('Beveiliging wordt geverifieerd'); die omzeilen we niet, dus hun prijs is niet na te kijken.
ZONDER_DATUM = {'D-reizen', 'Reisknaller', 'de VakantieDiscounter'}
AFGEKEURD = os.path.join(DOCS, 'social-deal', 'afgekeurd.json')


def afgekeurd_door_silke():
    """Links van social deals die Silke heeft afgekeurd (bijv. omdat de prijs op de site niet klopte).
    Die komen nooit meer terug als social deal."""
    try:
        return {a['link'] for a in json.load(open(AFGEKEURD, encoding='utf-8'))}
    except Exception:
        return set()


def lees(pad):
    try:
        return json.load(open(pad, encoding='utf-8'))
    except Exception:
        return {}


def deals_van_vandaag(dvdd, vandaag):
    """De 3 deals van de dag (als ze van vandaag zijn): die mogen niet ook de social deal zijn."""
    if dvdd.get('datum') != vandaag.isoformat() or not dvdd.get('deal'):
        return []
    return [dvdd['deal']] + [e['deal'] for e in dvdd.get('extra') or [] if e.get('deal')]


def samen_geschiedenis(dvdd, social):
    """De geschiedenis van de deal van de dag, met de social deal van elke dag erbij als 'extra'.
    Zo telt de social deal mee voor 'niet hetzelfde hotel binnen 30 dagen' en 'niet dezelfde plaats binnen 14 dagen'."""
    per_dag = {}
    for g in social.get('geschiedenis') or []:
        per_dag.setdefault(g['datum'], []).append({k: g.get(k) for k in ('sleutel', 'land', 'plaats')})
    uit = []
    for g in dvdd.get('geschiedenis') or []:
        g = dict(g, extra=list(g.get('extra') or []) + per_dag.pop(g.get('datum'), []))
        uit.append(g)
    # dagen met een social deal maar zonder deal van de dag (komt bijna niet voor): los toevoegen
    for datum, extra in per_dag.items():
        uit.append({'datum': datum, 'extra': extra})
    uit.sort(key=lambda g: g.get('datum') or '', reverse=True)
    return uit


def archiveer(uit):
    os.makedirs(MAP, exist_ok=True)
    dag = {k: uit[k] for k in ('datum', 'datum_tekst', 'deal', 'teksten') if k in uit}
    with open(os.path.join(MAP, uit['datum'] + '.json'), 'w', encoding='utf-8') as fh:
        json.dump(dag, fh, ensure_ascii=False, indent=1)
    pad = os.path.join(MAP, 'archief.json')
    archief = lees(pad).get('dagen') or []
    d = uit['deal']
    regel = {'datum': uit['datum'], 'titel': d.get('hotel') or d['titel'], 'plaats': d.get('plaats') or d['land'],
             'land': d['land'], 'prijs': d['prijs'], 'dagen': d['dagen'], 'sterren': d['sterren'],
             'verzorging': d.get('verzorging') or '', 'vertrek': d.get('vertrek'), 'vanaf': bool(d.get('vanaf')),
             'foto': d['foto']}
    archief = [regel] + [a for a in archief if a.get('datum') != uit['datum']]
    archief.sort(key=lambda a: a['datum'], reverse=True)
    with open(pad, 'w', encoding='utf-8') as fh:
        json.dump({'aantal': len(archief), 'dagen': archief}, fh, ensure_ascii=False, indent=1)


def link(j):
    return f'{SITE}?datum={j["datum"]}'


def hashtag(woord):
    import unicodedata
    w = unicodedata.normalize('NFD', woord.lower())
    return ''.join(c for c in w if c.isalnum() and not unicodedata.combining(c))


# Openingszinnen (passen bij elke bestemming, ook stad of bergen): elke dag een andere (op volgorde van de datum). {p} = plaats, {d} = dagen, {e} = prijs.
# Openingszinnen (passen bij elke bestemming): elke dag een andere. Daarachter komt altijd, zoals Silke het wil
# (21-12): " 🤩 8 dagen voor €865,- per persoon 😱".
OPENINGEN = [
    'Wie gaat er mee naar {p}?',
    'Dit is je teken om {p} te boeken',
    'Deze deal naar {p} is te mooi om te laten liggen',
    'Tag degene met wie je naar {p} gaat',
    'POV: je zit over een paar weken in {p}',
    'Wanneer vertrekken we naar {p}?',
    '{p} roept!',
]
KERST_ZON = ['Kerst onder de zon in {p}? 🎄', 'Deze kerst ruil je de kou in voor {p} 🎄']
KERST = ['Deze kerst naar {p}? 🎄', 'Kerst vieren in {p} 🎄']
WINTER = ['Wie gaat er mee skiën in {p}?', 'Sneeuw, pistes en après-ski in {p}']


def tiktok_tekst(j):
    """TikTok-tekst precies in Silke's format (21-12):
    openingszin 🤩 X dagen voor €Y per persoon 😱 / oproep om te reageren / 📍 plaats / 🏨 4⭐ hotel /
    ✈ vluchten / 🍕 verzorging / hashtags. Geen hotelnaam en geen vertrekdatum.
    Links zijn op TikTok niet klikbaar, dus wie reageert krijgt de link van ons."""
    d = j['deal']
    plaats = (d.get('plaats') or d['land']).strip()
    from maak_story import eiland
    # in de openingszin een plek die mensen kennen: het eiland (Kreta), een bekende plaats, anders het land
    plek = eiland(d) or (plaats if bekend(d) or schoon(plaats) in WINTERSPORT else land_van(d))
    v = (d.get('verzorging') or '').strip()
    s = int(d.get('sterren') or 0)
    dag = datetime.fromisoformat(j['datum']).toordinal()
    prijs = ('vanaf ' if d.get('vanaf') else 'voor ') + euro(d['prijs'])
    lijst = OPENINGEN
    if kerst(d):
        lijst = KERST_ZON if soort(d, datetime.fromisoformat(j['datum']).date()) == 'zon' else KERST
    elif soort(d, datetime.fromisoformat(j['datum']).date()) == 'winter' or 'skipas' in (d.get('themas') or []):
        lijst = WINTER
    opening = f"{lijst[dag % len(lijst)].format(p=plek)} 🤩 {d['dagen']} dagen {prijs} per persoon 😱"
    e = eiland(d)
    # waar ligt het: plaats + eiland (Puerto de la Cruz, Tenerife), of plaats + land
    waar = plaats + (f', {e}' if e and schoon(e) != schoon(plaats) else
                     (f', {land_van(d)}' if schoon(plaats) != schoon(land_van(d)) else ''))
    regels = [opening, '', 'Benieuwd naar deze deal? Laat een comment achter & wij sturen de link naar je toe! 💬', '',
              f'📍 {waar}']
    if s:
        regels.append(f'🏨 {s}⭐ hotel')
    if d.get('vlucht'):
        regels.append('✈ Inclusief vluchten' + (f' vanaf {d["luchthaven"]}' if d.get('luchthaven') else ''))
    if v:
        regels.append(f'🍕 {v[0].upper() + v[1:]}')
    if 'skipas' in (d.get('themas') or []):
        regels.append('⛷️ Inclusief skipas')
    land = hashtag(d['land'])
    pl = hashtag(plaats)
    ei = hashtag(e) if e else ''
    # precies 5 hashtags (Silke 20-12): #vakantiedeal, eiland/plaats, land, aangevuld met vaste tags
    tags = []
    for t in ['vakantiedeal', ei, pl, land, 'goedkopevakantie', 'reizen', 'vakantie']:
        if t and f'#{t}' not in tags and len(tags) < 5:
            tags.append(f'#{t}')
    regels += ['', '', ' '.join(tags)]
    return '\n'.join(regels) + '\n'


def schrijf_tekst(j):
    """TikTok-tekst van vandaag (ook per datum bewaard, de laatste 14 dagen). De foto van de deal komt als los bestand mee."""
    os.makedirs(MAP, exist_ok=True)
    tekst = tiktok_tekst(j)
    for naam in (f'tiktok-tekst-{j["datum"]}.txt', 'tiktok-tekst.txt'):
        with open(os.path.join(MAP, naam), 'w', encoding='utf-8') as fh:
            fh.write(tekst)
    bestanden = sorted(p for p in glob.glob(os.path.join(MAP, 'tiktok-tekst-*.txt'))
                       if re.search(r'\d{4}-\d{2}-\d{2}\.', os.path.basename(p)))
    for p in bestanden[:-BEWAAR_BEELDEN]:
        os.remove(p)
    print(tekst)
    bewaar_foto(j)


def bewaar_foto(j):
    """De foto van de deal als los bestand (foto.jpg en foto-<datum>.jpg), zodat Silke hem kan gebruiken als
    afbeelding voor de pagina of een advertentie (17-12: 'de foto van de deal, niet het logo')."""
    import urllib.request
    pad_dag = os.path.join(MAP, f'foto-{j["datum"]}.jpg')
    if os.path.exists(pad_dag) and os.environ.get('OPNIEUW') != '1':
        return
    d = j['deal']
    for url in (d.get('foto'), d.get('feedfoto')):
        if not url:
            continue
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (vakantiedeals social deal)'})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read()
            if len(data) < 5000:
                continue
            for pad in (pad_dag, os.path.join(MAP, 'foto.jpg')):
                with open(pad, 'wb') as fh:
                    fh.write(data)
            print(f'Foto bewaard: {pad_dag}')
            break
        except Exception as e:
            print(f'Foto niet op te halen ({e})', file=sys.stderr)
    fotos = sorted(p for p in glob.glob(os.path.join(MAP, 'foto-*.jpg'))
                   if re.search(r'\d{4}-\d{2}-\d{2}\.', os.path.basename(p)))
    for p in fotos[:-BEWAAR_BEELDEN]:
        os.remove(p)


WENS = os.path.join(DOCS, 'social-deal', 'wens.json')


def wens_van(vandaag):
    """Een speciale wens van Silke voor een dag, uit docs/social-deal/wens.json, bijv.
    {"2026-12-22": {"soort": "skipas", "vertrek_uiterlijk": "2027-03-31"}} (21-12: skivakantie incl. skipas,
    vertrek uiterlijk maart). Zonder wens: None."""
    return lees(WENS).get(vandaag.isoformat())


def past_bij_wens(d, wens, vandaag):
    if not wens:
        return False
    if wens.get('soort') == 'skipas' and 'skipas' not in (d.get('themas') or []):
        return False
    v = d.get('vertrek') or ''
    if not v or v < (vandaag + timedelta(days=3)).isoformat():
        return False
    if wens.get('vertrek_uiterlijk') and v > wens['vertrek_uiterlijk']:
        return False
    return bool(d.get('prijs') and d.get('link') and d.get('foto') and 2 <= (d.get('dagen') or 0) <= 16)


def wens_kandidaten(deals, wens, vandaag, nee):
    """Kandidaten voor een wensdag: meeste sterren eerst, dan laagste prijs per dag. Ook zonder vlucht (ski
    met eigen vervoer), maar wel met vaste datum en een prijs die we op de site nakijken."""
    ks = [d for d in deals if past_bij_wens(d, wens, vandaag) and d['link'] not in nee
          and d['aanbieder'] not in ZONDER_DATUM]
    ks.sort(key=lambda d: (-(d.get('sterren') or 0), d['prijs'] / d['dagen']))
    return [(d, (d['prijs'] / d['dagen'], 1, 0)) for d in ks]


def ruim_genoeg(d):
    """Ruimere ronde: een vliegvakantie van minstens 4 dagen, geen korte verre reis, geen park of dagje uit."""
    themas = set(d.get('themas') or [])
    if not d.get('vlucht') or (d.get('dagen') or 0) < 4:
        return False
    if themas & {'vakantieparken', 'dagjesuit', 'cruises', 'rondreizen'}:
        return False
    if ver_weg(d) and (d.get('dagen') or 0) < MIN_DAGEN_VER:
        return False
    if 'wintersport' in themas and schoon(d.get('plaats')) not in WINTERSPORT:
        return False  # stadshotel dat de feed als wintersport aanmerkt
    return int(d.get('sterren') or 0) >= 3


def reserve_van_vandaag(dvdd, vandaag, recente_landen):
    """Laatste redmiddel: een deal van de dag van vandaag (die is al op prijs gecontroleerd).
    Liefst deal 3, dan 2, dan 1; een land van de afgelopen week alleen als het niet anders kan."""
    if dvdd.get('datum') != vandaag.isoformat():
        return None
    opties = [e for e in reversed(dvdd.get('extra') or []) if e.get('deal')]
    if dvdd.get('deal'):
        opties.append({'deal': dvdd['deal'], 'teksten': dvdd.get('teksten')})
    nee = afgekeurd_door_silke()
    # zelfde vaste regels: vaste datum, exact gecontroleerde prijs (geen vanaf), verre reis minimaal 8 dagen
    opties = [e for e in opties if e['deal'].get('vertrek') and not e['deal'].get('vanaf')
              and e['deal'].get('prijs_gecontroleerd') and e['deal'].get('link') not in nee
              and e['deal'].get('aanbieder') not in ZONDER_DATUM
              and not (ver_weg(e['deal']) and (e['deal'].get('dagen') or 0) < MIN_DAGEN_VER)]
    goed = [e for e in opties if land_van(e['deal']) not in recente_landen]
    return (goed or opties or [None])[0]


def main():
    vandaag = datetime.now(NL).date()
    wens = wens_van(vandaag)
    deals = json.load(open(os.path.join(DOCS, 'deals.json'), encoding='utf-8'))['deals']
    dvdd = lees(os.path.join(DOCS, 'deal-van-de-dag.json'))
    oud = lees(PAD)
    links = {d['link'] for d in deals}
    feedprijs = {d['link']: d['prijs'] for d in deals}

    nee = afgekeurd_door_silke()
    # landen van de social deals van de afgelopen dagen (vandaag zelf niet meegeteld)
    recente_landen = {g.get('land') for g in (oud.get('geschiedenis') or [])
                      if g.get('datum') and g['datum'] != vandaag.isoformat()
                      and g['datum'] >= (vandaag - timedelta(days=LAND_PAUZE)).isoformat()}
    wens_mogelijk = bool(wens and wens_kandidaten(deals, wens, vandaag, nee))
    if (oud.get('datum') == vandaag.isoformat() and oud.get('deal', {}).get('link') in links
            and oud['deal']['link'] not in nee
            and oud['deal'].get('prijs_gecontroleerd')
            and (past_bij_wens(oud['deal'], wens, vandaag) if wens_mogelijk
                 else (soort(oud['deal'], vandaag) and land_van(oud['deal']) not in recente_landen))
            and not verdacht(oud['deal'], feedprijs.get(oud['deal']['link']))):
        print(f"Social deal stond al: {oud['deal']['titel']}")
        archiveer(oud)
        schrijf_tekst(oud)
        return

    social_geschiedenis = [g for g in oud.get('geschiedenis') or [] if g.get('datum') != vandaag.isoformat()]
    al = deals_van_vandaag(dvdd, vandaag)
    # de deals van vandaag zelf horen niet in de geschiedenis (anders tellen ze dubbel als 'recent land')
    geschiedenis = [g for g in samen_geschiedenis(dvdd, {'geschiedenis': social_geschiedenis})
                    if g.get('datum') != vandaag.isoformat()]
    alles = rangorde(deals, vandaag, geschiedenis)
    kandidaten = leuk(alles, vandaag)
    if wens:
        eigen = wens_kandidaten(deals, wens, vandaag, nee)
        print(f'Wens voor vandaag: {wens} -> {len(eigen)} kandidaten')
        if eigen:
            kandidaten = eigen

    def bruikbaar(lijst):
        # Alleen aanbieders waarvan we de prijs met datum echt kunnen nakijken (zie ZONDER_DATUM).
        lijst = [k for k in lijst if k[0]['link'] not in nee and k[0].get('vertrek')
                 and k[0]['aanbieder'] not in ZONDER_DATUM]
        # niet te vaak hetzelfde land achter elkaar (Silke 22-12): landen van de afgelopen week komen achteraan
        return ([k for k in lijst if land_van(k[0]) not in recente_landen]
                + [k for k in lijst if land_van(k[0]) in recente_landen])

    # Silke 26-12: "ik mis elke dag de social deal". 25-12 bleven er na de strenge selectie maar 5 deals over en
    # kwam er geen door de prijscheck. Daarom in rondes: eerst de leuke deals, dan een ruimere lijst
    # (elke vliegvakantie die geen korte verre reis is), en als laatste een van de deals van de dag.
    rondes = [('leuk', bruikbaar(kandidaten)),
              ('ruim', bruikbaar(sorted([k for k in alles if ruim_genoeg(k[0])],
                                        key=lambda k: (not bekend(k[0]), land_van(k[0]) in recente_landen)))[:25])]  # max 25 extra controles
    gekozen, logboek, afgekeurd, geen_datum, geprobeerd = [], [], set(), set(), set()
    for naam_ronde, lijst in rondes:
        lijst = [k for k in lijst if k[0]['link'] not in geprobeerd]
        for _ in range(12):  # verdachte vanaf-prijs? dan de volgende kandidaat
            gekozen, log = kies_gecontroleerd([k for k in lijst if k[0]['link'] not in afgekeurd
                                               and k[0]['aanbieder'] not in geen_datum], 1, al)
            logboek += log
            geprobeerd |= {k[0]['link'] for k in lijst}
            if not gekozen or not verdacht(gekozen[0][0], feedprijs.get(gekozen[0][0]['link'])):
                break
            print(f"Verdachte vanaf-prijs, volgende: {gekozen[0][0]['titel']}")
            afgekeurd.add(gekozen[0][0]['link'])
            if gekozen[0][0].get('vanaf') or not gekozen[0][0].get('vertrek'):
                # 21-12: toont een aanbieder geen datum, dan de rest van die aanbieder vandaag overslaan
                geen_datum.add(gekozen[0][0]['aanbieder'])
            gekozen = []
        if gekozen:
            print(f'Social deal gevonden in ronde {naam_ronde}')
            break
    vaste_teksten = None
    if not gekozen:
        reserve = reserve_van_vandaag(dvdd, vandaag, recente_landen)
        if reserve:
            print(f"Geen eigen social deal gevonden; reserve: deal van de dag {reserve['deal']['titel']}")
            gekozen = [(reserve['deal'], None)]
            vaste_teksten = dict(reserve.get('teksten') or {})
    if logboek:
        with open(os.path.join(DOCS, 'prijscheck-social.json'), 'w', encoding='utf-8') as fh:
            json.dump({'datum': vandaag.isoformat(), 'gekozen': gekozen[0][0]['titel'] if gekozen else None,
                       'controles': logboek}, fh, ensure_ascii=False, indent=1)
    if not gekozen:
        print('Geen social deal gevonden waarvan de prijs klopt; social-deal.json blijft zoals hij was.',
              file=sys.stderr)
        return
    deal, vergelijking = gekozen[0]
    deal = dict(deal, land=land_van(deal), verzorging=deal.get('verzorging') or '')
    t = vaste_teksten if vaste_teksten is not None else teksten(deal, vergelijking)
    t.setdefault('waarom', '')
    t['waarom'] = t['waarom'].replace('Dit is de beste deal van vandaag', 'Deze deal zag je op onze socials')
    uit = {
        'datum': vandaag.isoformat(),
        'datum_tekst': f'{DAGNAMEN[vandaag.weekday()]} {vandaag.day} {MAANDEN[vandaag.month - 1]}',
        'bijgewerkt': datetime.now(timezone.utc).isoformat(timespec='minutes'),
        'deal': deal,
        'teksten': t,
        'geschiedenis': ([{'datum': vandaag.isoformat(), 'titel': deal['titel'], 'land': deal['land'],
                           'sleutel': sleutel(deal['titel']), 'vz': vz_groep(deal), 'plaats': deal.get('plaats'),
                           'prijs': deal['prijs']}] + social_geschiedenis)[:60],
    }
    with open(PAD, 'w', encoding='utf-8') as fh:
        json.dump(uit, fh, ensure_ascii=False, indent=1)
    archiveer(uit)
    schrijf_tekst(uit)
    print(f"Social deal: {deal['titel']} ({deal['land']}) {euro(deal['prijs'])} bij {deal['aanbieder']} -> {link(uit)}")


if __name__ == '__main__':
    main()
