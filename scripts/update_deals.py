"""Haalt Daisycon-productfeeds op en schrijft de beste deals naar docs/deals.json.

De feedlinks komen uit de omgevingsvariabele FEEDS (een GitHub Secret), als JSON:
  [{"naam": "Prijsvrij", "url": "https://daisycon.io/datafeed/?..."}, ...]
Zonder FEEDS gebruikt het script feeds.example.json (handig om lokaal te testen).
"""
import csv, heapq, io, json, os, re, sys, urllib.request
from datetime import date, datetime, timezone

csv.field_size_limit(10_000_000)
HIER = os.path.dirname(os.path.abspath(__file__))
UIT = os.path.join(HIER, '..', 'docs')
PER_FEED = int(os.environ.get('PER_FEED', '40'))     # max deals per aanbieder
PER_THEMA = int(os.environ.get('PER_THEMA', '15'))   # extra deals per thema per aanbieder

# Daisycon-velden kunnen per standaard iets anders heten: we proberen ze op volgorde.
VELDEN = {
    'titel': ['title', 'name'],
    'hotel': ['accommodation_name'],
    'link': ['link'],
    'foto': ['image_large', 'image_default', 'image_medium', 'image', 'image_1'],
    'prijs': ['price', 'accommodation_lowest_price'],
    'oud': ['price_old'],
    'korting_pct': ['discount_percentage'],
    'korting_bedrag': ['discount_amount'],
    'land': ['destination_country'],
    'regio': ['destination_region'],
    'plaats': ['destination_city'],
    'sterren': ['star_rating', 'accommodation_star_rating'],
    'dagen': ['duration_days'],
    'nachten': ['duration_nights'],
    'vertrek': ['departure_date', 'accommodation_lowest_date', 'arrival_date', 'available_from'],
    'verzorging': ['travel_trip_type', 'board_type', 'meal_type'],
    'type': ['trip_holiday_type', 'category', 'accommodation_type'],
    'lastminute': ['trip_lastminute'],
    'vervoer': ['travel_transportation_type'],
    'luchthaven': ['airport_departure', 'airportcode_departure'],
    'aanbieder': ['travel_tour_operator', 'brand'],
    'acc_type': ['accommodation_type'],
    'park': ['accommodation_on_holiday_park'],
    'categorie': ['category'],
}

VERZORGING_CODE = {'AI': 'All inclusive', 'UAI': 'Ultra all inclusive', 'FB': 'Volpension', 'VP': 'Volpension',
                   'HB': 'Halfpension', 'HP': 'Halfpension', 'LO': 'Logies en ontbijt', 'BB': 'Logies en ontbijt',
                   'LG': 'Logies', 'RO': 'Logies'}
VERZORGING = [
    (r'all.?in|alles inbegrepen|\bai\b', 'All inclusive'),
    (r'vol.?pension|full.?board|\bvp\b', 'Volpension'),
    (r'half.?pension|half.?board|\bhp\b', 'Halfpension'),
    (r'ontbijt|breakfast|\blo\b|\bbb\b', 'Logies en ontbijt'),
    (r'logies|room.?only|zonder maaltijd|\blg\b|\bro\b', 'Logies'),
]
WINTER = re.compile(r'winter|ski|sneeuw|snow', re.I)
STAD = re.compile(r'stedentrip|city.?trip|stedenreis', re.I)
ZONLANDEN = {'turkije', 'spanje', 'griekenland', 'egypte', 'portugal', 'cyprus', 'bulgarije', 'tunesie', 'tunesië',
             'marokko', 'kaapverdie', 'kaapverdië', 'curacao', 'curaçao', 'aruba', 'bonaire', 'italie', 'italië',
             'kroatie', 'kroatië', 'malta', 'mexico', 'dominicaanse republiek', 'verenigde arabische emiraten', 'thailand'}


LANDEN = {'NL': 'Nederland', 'BE': 'België', 'DE': 'Duitsland', 'FR': 'Frankrijk', 'ES': 'Spanje', 'PT': 'Portugal',
          'IT': 'Italië', 'GR': 'Griekenland', 'TR': 'Turkije', 'EG': 'Egypte', 'CY': 'Cyprus', 'MT': 'Malta', 'HR': 'Kroatië',
          'BG': 'Bulgarije', 'AT': 'Oostenrijk', 'CH': 'Zwitserland', 'PL': 'Polen', 'CZ': 'Tsjechië', 'HU': 'Hongarije',
          'GB': 'Verenigd Koninkrijk', 'UK': 'Verenigd Koninkrijk', 'IE': 'Ierland', 'LU': 'Luxemburg', 'DK': 'Denemarken',
          'SE': 'Zweden', 'NO': 'Noorwegen', 'FI': 'Finland', 'IS': 'IJsland', 'MA': 'Marokko', 'TN': 'Tunesië',
          'CV': 'Kaapverdië', 'AE': 'Verenigde Arabische Emiraten', 'TH': 'Thailand', 'ID': 'Indonesië', 'MX': 'Mexico',
          'DO': 'Dominicaanse Republiek', 'CW': 'Curaçao', 'AW': 'Aruba', 'BQ': 'Bonaire', 'US': 'Verenigde Staten',
          'SI': 'Slovenië', 'SK': 'Slowakije', 'ME': 'Montenegro', 'AL': 'Albanië', 'RO': 'Roemenië', 'GE': 'Georgië',
          'JO': 'Jordanië', 'OM': 'Oman', 'QA': 'Qatar', 'MV': 'Malediven', 'LK': 'Sri Lanka', 'GM': 'Gambia', 'ZA': 'Zuid-Afrika',
          'KE': 'Kenia', 'TZ': 'Tanzania', 'MU': 'Mauritius', 'SC': 'Seychellen', 'CU': 'Cuba', 'JM': 'Jamaica', 'BR': 'Brazilië'}
LUCHTHAVENS = {'AMS': 'Amsterdam', 'EIN': 'Eindhoven', 'RTM': 'Rotterdam', 'GRQ': 'Groningen', 'MST': 'Maastricht',
               'NRN': 'Weeze', 'DUS': 'Düsseldorf', 'CGN': 'Keulen', 'DTM': 'Dortmund', 'BRE': 'Bremen', 'MSR': 'Münster',
               'BRU': 'Brussel', 'CRL': 'Charleroi', 'LIL': 'Rijsel', 'HHN': 'Frankfurt-Hahn', 'FRA': 'Frankfurt', 'ANR': 'Antwerpen', 'LGG': 'Luik', 'OST': 'Oostende'}
ZONLANDEN_CODE = {'ES', 'PT', 'IT', 'GR', 'TR', 'EG', 'CY', 'MT', 'HR', 'BG', 'MA', 'TN', 'CV', 'AE', 'TH', 'MX', 'DO', 'CW',
                  'AW', 'BQ', 'MV', 'GM', 'MU', 'SC', 'CU', 'JM', 'ME', 'AL', 'ID', 'LK', 'OM', 'QA', 'JO'}


PROEF = ['star_rating', 'travel_trip_type', 'trip_holiday_type', 'discount_percentage', 'discount_amount', 'price_old',
         'destination_country', 'duration_days', 'trip_lastminute', 'travel_transportation_type', 'accommodation_type', 'category']


def eerste(rij, sleutels):
    for k in sleutels:
        v = (rij.get(k) or '').strip()
        if v:
            return v
    return ''


def getal(s):
    if not s:
        return None
    s = re.sub(r'[^\d,.\-]', '', s)
    if s.count(',') and s.count('.'):
        s = s.replace('.', '').replace(',', '.') if s.rfind(',') > s.rfind('.') else s.replace(',', '')
    else:
        s = s.replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return None


def datum(s):
    if not s:
        return None
    s = s.strip()[:10]
    for f in ('%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y', '%Y/%m/%d'):
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


def ja(s):
    return (s or '').strip().lower() in ('1', 'true', 'yes', 'ja', 'y')


def maak_deal(rij, aanbieder):
    g = {k: eerste(rij, v) for k, v in VELDEN.items()}
    prijs = getal(g['prijs'])
    if not g['link'] or not g['foto'] or not prijs or prijs < 50:
        return None
    if not g['link'].startswith('http') or not g['foto'].startswith('http'):
        return None
    vertrek = datum(g['vertrek'])
    vandaag = date.today()
    if vertrek and vertrek < vandaag:
        return None
    oud = getal(g['oud'])
    if not oud and getal(g['korting_bedrag']):
        oud = prijs + getal(g['korting_bedrag'])
    pct = getal(g['korting_pct'])
    if not pct and oud and oud > prijs:
        pct = round((oud - prijs) / oud * 100)
    if oud and oud <= prijs:
        oud = None
    sterren = getal(g['sterren'])
    if sterren and sterren > 5:
        sterren = sterren / 10 if sterren <= 50 else None  # sommige feeds gebruiken 0-50
    land_code = g['land'].upper() if len(g['land']) == 2 else ''
    land = LANDEN.get(land_code, g['land'])
    luchthaven = LUCHTHAVENS.get(g['luchthaven'].upper(), g['luchthaven']) if g['luchthaven'] else ''
    dagen = getal(g['dagen']) or ((getal(g['nachten']) or 0) + 1 if g['nachten'] else None)
    verz = VERZORGING_CODE.get(g['verzorging'].upper(), '')
    for patroon, naam in ([] if verz else VERZORGING):
        if re.search(patroon, g['verzorging'] or '', re.I):
            verz = naam
            break
    vlucht = g['vervoer'].upper().startswith(('VL', 'FLIGHT')) or bool(g['luchthaven'])
    tekst = ' '.join([g['type'], g['categorie'], g['titel'], g['regio'], g['acc_type']])
    dagen_ruw = getal(g['dagen']) or 0
    lastminute = ja(g['lastminute']) or (vertrek is not None and (vertrek - vandaag).days <= 21)
    themas = []
    if 'all inclusive' in verz.lower():
        themas.append('allinclusive')
    if lastminute:
        themas.append('lastminute')
    if WINTER.search(tekst):
        themas.append('wintersport')
    elif STAD.search(tekst) and (not vlucht or dagen_ruw <= 5):  # sommige feeds noemen alles 'citytrip'
        themas.append('stedentrip')
    elif land_code in ZONLANDEN_CODE or land.lower() in ZONLANDEN or re.search(r'zon|strand|beach', tekst, re.I):
        themas.append('zonvakantie')
    if not vlucht and (ja(g['park']) or re.search(r'vakantiepark|bungalow|vakantiehuis|chalet|lodge|camping', tekst, re.I)):
        themas.append('vakantieparken')
    if not vlucht and (re.search(r'weekend', tekst, re.I) or 0 < dagen_ruw <= 4):
        themas.append('weekendjeweg')
    if sterren and sterren >= 5:
        themas.append('luxe')
    titel = g['titel'] or g['hotel']
    hotel = g['hotel'] if g['hotel'] and g['hotel'].lower() not in titel.lower() else ''
    return {
        'titel': titel[:110],
        'hotel': hotel[:80],
        'land': land[:40],
        'plaats': (g['plaats'] or g['regio'])[:50],
        'sterren': int(sterren) if sterren and 1 <= sterren <= 5 else None,
        'dagen': int(dagen) if dagen and 1 <= dagen <= 60 else None,
        'vertrek': vertrek.isoformat() if vertrek else None,
        'verzorging': verz,
        'vlucht': vlucht,
        'luchthaven': luchthaven[:40],
        'prijs': round(prijs),
        'oud': round(oud) if oud else None,
        'korting': int(pct) if pct and 0 < pct < 90 else None,
        'themas': themas,
        'foto': g['foto'],
        'link': g['link'],
        'aanbieder': aanbieder,
    }


def score(d):
    # hoger is beter: korting telt zwaar, dan sterren en een echte vakantie (vlucht, een week of langer).
    # Een lage prijs per dag is een pluspunt, maar korte tripjes van 1-3 dagen zakken naar onderen.
    dagen = d['dagen'] or 4
    s = (d['korting'] or 0) * 3 + (d['sterren'] or 3) * 5 - (d['prijs'] / dagen) / 8
    if d['vlucht']:
        s += 10
        if d['luchthaven'] in ('Amsterdam', 'Eindhoven', 'Rotterdam', 'Groningen', 'Maastricht'):
            s += 6
    if dagen >= 7:
        s += 12
    elif dagen <= 3 and not set(d['themas']) & {'stedentrip', 'vakantieparken', 'weekendjeweg'}:
        s -= 15
    return s


def lees_feed(naam, url):
    req = urllib.request.Request(url, headers={'User-Agent': 'vakantiedeals-feed/1.0'})
    with urllib.request.urlopen(req, timeout=300) as r:
        tekst = io.TextIOWrapper(r, encoding='utf-8-sig', errors='replace', newline='')
        eerste_regel = tekst.readline()
        scheiding = max([';', ',', '\t', '|'], key=eerste_regel.count)
        kop = next(csv.reader([eerste_regel], delimiter=scheiding))
        kop = [k.strip().lower() for k in kop]
        lezer = csv.DictReader(tekst, fieldnames=kop, delimiter=scheiding)
        algemeen, per_thema, gezien, n = [], {}, set(), 0
        proef = {k: {} for k in PROEF}
        for rij in lezer:
            n += 1
            for k in PROEF:
                v = (rij.get(k) or '').strip()[:40]
                if v and (v in proef[k] or len(proef[k]) < 25):
                    proef[k][v] = proef[k].get(v, 0) + 1
            d = maak_deal(rij, naam)
            if not d:
                continue
            sleutel = (d['titel'].lower(), d['hotel'].lower())
            if sleutel in gezien:
                continue  # zelfde hotel/reis met andere datum: alleen de eerste houden
            gezien.add(sleutel)
            item = (score(d), n, d)
            heapq.heappush(algemeen, item)
            if len(algemeen) > PER_FEED:
                heapq.heappop(algemeen)
            for t in d['themas']:
                h = per_thema.setdefault(t, [])
                heapq.heappush(h, item)
                if len(h) > PER_THEMA:
                    heapq.heappop(h)
        gekozen = {id(i[2]): i for i in algemeen}
        for h in per_thema.values():
            for i in h:
                gekozen[id(i[2])] = i
        deals = [i[2] for i in sorted(gekozen.values(), key=lambda i: -i[0])]
        return deals, {'naam': naam, 'rijen': n, 'deals': len(deals), 'kolommen': kop,
                       'voorbeelden': {k: sorted(v.items(), key=lambda x: -x[1])[:12] for k, v in proef.items() if v}}


def main():
    feeds = os.environ.get('FEEDS')
    feeds = json.loads(feeds) if feeds else json.load(open(os.path.join(HIER, '..', 'feeds.example.json')))
    alle, rapport, fouten = [], [], 0
    for f in feeds:
        try:
            deals, info = lees_feed(f['naam'], f['url'])
            alle += deals
            rapport.append(info)
            print(f"{f['naam']}: {info['rijen']} regels gelezen, {info['deals']} deals gekozen")
        except Exception as e:  # een kapotte feed mag de rest niet tegenhouden
            fouten += 1
            rapport.append({'naam': f['naam'], 'fout': str(e)[:300]})
            print(f"{f['naam']}: FOUT {e}", file=sys.stderr)
    if not alle:
        print('Geen enkele deal gevonden; deals.json blijft zoals hij was.', file=sys.stderr)
        sys.exit(1)
    # beste deals eerst, maar aanbieders om en om zodat niet één aanbieder bovenaan alles vult
    per = {}
    for d in sorted(alle, key=score, reverse=True):
        per.setdefault(d['aanbieder'], []).append(d)
    gemengd = []
    while any(per.values()):
        for k in list(per):
            if per[k]:
                gemengd.append(per[k].pop(0))
    os.makedirs(UIT, exist_ok=True)
    nu = datetime.now(timezone.utc).isoformat(timespec='minutes')
    with open(os.path.join(UIT, 'deals.json'), 'w', encoding='utf-8') as fh:
        json.dump({'bijgewerkt': nu, 'aantal': len(gemengd), 'deals': gemengd}, fh, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(UIT, 'rapport.json'), 'w', encoding='utf-8') as fh:
        json.dump({'bijgewerkt': nu, 'feeds': rapport}, fh, ensure_ascii=False, indent=1)
    print(f'{len(gemengd)} deals opgeslagen.')


if __name__ == '__main__':
    main()
