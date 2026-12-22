"""Haalt Daisycon-productfeeds op en schrijft de beste deals naar docs/deals.json.

De feedlinks komen uit de omgevingsvariabele FEEDS (een GitHub Secret), als JSON:
  [{"naam": "Prijsvrij", "url": "https://daisycon.io/datafeed/?..."}, ...]
Zonder FEEDS gebruikt het script feeds.example.json (handig om lokaal te testen).
"""
import csv, heapq, html, io, json, os, re, sys, urllib.error, urllib.request
from datetime import date, datetime, timezone

csv.field_size_limit(10_000_000)
HIER = os.path.dirname(os.path.abspath(__file__))
UIT = os.path.join(HIER, '..', 'docs')
PER_FEED = int(os.environ.get('PER_FEED', '30'))     # max deals per aanbieder
PER_THEMA = int(os.environ.get('PER_THEMA', '10'))
def _komende_maanden(n=12):
    d = date.today().replace(day=1)
    uit = []
    for _ in range(n):
        uit.append(d.strftime('%Y-%m'))
        d = (d.replace(day=28) + __import__('datetime').timedelta(days=4)).replace(day=1)
    return set(uit)
MAANDEN = _komende_maanden()   # extra deals per thema per aanbieder

# Daisycon-velden kunnen per standaard iets anders heten: we proberen ze op volgorde.
VELDEN = {
    'titel': ['title', 'name', 'productname'],
    'hotel': ['accommodation_name', 'accommodationname', 'hotelname', 'hotel'],
    'link': ['link', 'producturl', 'offersproducturl', 'product_url', 'url', 'deeplink'],
    'foto': ['productimageurl', 'imageurl', 'image_large', 'image_default', 'image_medium', 'image', 'imageurl', 'image_url', 'imagelarge', 'image_1', 'images'],
    'prijs': ['price', 'offerspricehistorypricevalue', 'offerspricevalue', 'pricevalue', 'accommodation_lowest_price', 'saleprice', 'priceperperson'],
    'oud': ['price_old', 'oldprice', 'fromprice', 'originalprice', 'regularprice'],
    'korting_pct': ['discount_percentage', 'discountpercentage', 'discount'],
    'korting_bedrag': ['discount_amount', 'discountamount'],
    'land': ['destination_country', 'country', 'destinationcountry', 'land', 'isocodearrival', 'merchantcategoryname'],
    'regio': ['destination_region', 'region', 'destinationregion', 'regio', 'province'],
    'plaats': ['destination_city', 'city', 'destinationcity', 'place', 'plaats', 'location', 'fielddestinationname'],
    'sterren': ['star_rating', 'accommodation_star_rating', 'stars', 'starrating', 'sterren', 'classification'],
    'dagen': ['duration_days', 'durationdays', 'duration', 'days', 'traveldays', 'fieldduration'],
    'nachten': ['duration_nights', 'durationnights', 'nights', 'numberofnights'],
    'duur_eenheid': ['durationtype'],
    'park': ['parkname'],
    'omschrijving': ['descriptionlong', 'description'],
    'vertrek': ['departure_date', 'departuredate', 'accommodation_lowest_date', 'startdate', 'arrival_date', 'arrivaldate', 'fieldarrivaldate', 'available_from'],
    'verzorging': ['travel_trip_type', 'board_type', 'boardtype', 'board', 'meal_type', 'mealplan', 'verzorging', 'catering', 'servicetype', 'accommodationtype'],
    'type': ['trip_holiday_type', 'holidaytype', 'traveltype', 'categories', 'category', 'accommodation_type', 'accommodationtype'],
    'lastminute': ['trip_lastminute', 'lastminute'],
    'vervoer': ['travel_transportation_type', 'transporttype', 'transport', 'transportation'],
    'vlucht_incl': ['flightincluded'],
    'luchthaven': ['airport_departure', 'departureairport', 'iatadeparture', 'airportcode_departure', 'departure_airport', 'airport'],
    'aanbieder': ['travel_tour_operator', 'brand', 'programname', 'offersprogramname', 'advertiser', 'campaignname', 'touroperator'],
    'acc_type': ['accommodation_type', 'accommodationtype', 'fieldaccommodtype', 'accommodation'],
    'op_park': ['accommodation_on_holiday_park'],
    'categorie': ['category', 'categories', 'categorypath'],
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
SKIPAS = re.compile(r'(?<!excl\. )(?<!exclusief )(?<!zonder )\b(?:incl(?:\.|usief)?\s+)?(?:ski|lift)[ -]?pas(?:s|sen)?\b', re.I)
WINTER = re.compile(r'wintersport|\bski(?:en|ën|vakantie|gebied|pas|reis|resort|dorp|piste|s)?\b|skiën|sneeuw|snow|apr[eè]s.?ski|\bpiste', re.I)
VERRE = re.compile(r'\b(?:indonesi|bali\b|thailand|curacao|curaçao|bonaire|aruba|emiraten|dubai|abu dhabi|qatar|oman|tanzania|zanzibar|kenia|mauritius|seychellen|malediven|maleisi|sri lanka|india|vietnam|cambodja|laos|filipijnen|japan|china|singapore|zuid-afrika|namibi|botswana|madagaskar|verenigde staten|amerika|^vs$|^usa$|canada|mexico|cuba|jamaica|dominicaanse|costa rica|brazili|peru|argentini|chili|colombia|australi|nieuw-zeeland|suriname|sint maarten|barbados|bahama)', re.I)
VERRE_CODE = {'ID','TH','CW','BQ','AW','AE','QA','OM','TZ','KE','MU','SC','MV','MY','LK','IN','VN','KH','LA','PH','JP','CN','SG','ZA','NA','BW','MG','US','CA','MX','CU','JM','DO','CR','BR','PE','AR','CL','CO','AU','NZ','SR','SX','BB','BS'}
ADULTS = re.compile(r'adults?[\s-]*only|adult[\s-]*friendly|alleen\s+(?:voor\s+)?volwassenen|volwassenenhotel|only\s+adults|\b(?:16|18)\s?\+\s?(?:hotel|resort|only)', re.I)
CRUISE = re.compile(r'cruise|riviercruise|zeereis|schiffsreise|cruiseschip|msc |costa crociere|royal caribbean|\baida\b|scheepvaart|bootreis', re.I)
RONDREIS = re.compile(r'rondreis|round\s?trip|fly\s?(?:&|and|en)\s?drive|autorondreis|groepsreis|treinreis|island\s?hopping|eilandhoppen|safari(?![\s-]?(?:tent|lodge|resort|huis|chalet))', re.I)
# Kerstmarktdeals (Silke 17-12: "echt de kerstmarktdeals van Favotrip en Weekendjeweg"): arrangementen die de
# kerstmarkt noemen in titel, categorie, omschrijving of link. Die houden we allemaal (PER_THEMA_KERST), want de
# kerstmarktenpagina toont alleen deze deals.
KERSTMARKT = re.compile(r'kerst\s?markt|weihnachtsmarkt|christmas\s?market|march[eé]\s?de\s?no[eë]l|christkindl', re.I)
PER_THEMA_KERST = int(os.environ.get('PER_THEMA_KERST', '80'))
SKILANDEN = {'oostenrijk','zwitserland','frankrijk','italie','italië','andorra','slovenie','slovenië','noorwegen','zweden','finland'}
DAGJE = re.compile(r'dagje|dagjes\s?uit|dagtocht|attractie|pretpark|dierentuin|museum|ticket|entree|toegangs|excursie|activiteit|rondvaart|escape\s?room|kerstmarkt', re.I)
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
               'NRN': 'Weeze', 'DUS': 'Düsseldorf', 'CGN': 'Keulen', 'DTM': 'Dortmund', 'BRE': 'Bremen', 'MSR': 'Münster', 'FMO': 'Münster',
               'BRU': 'Brussel', 'CRL': 'Charleroi', 'LIL': 'Rijsel', 'HHN': 'Frankfurt-Hahn', 'FRA': 'Frankfurt', 'ANR': 'Antwerpen', 'LGG': 'Luik', 'OST': 'Oostende'}
ISO3 = {'NLD': 'NL', 'BEL': 'BE', 'DEU': 'DE', 'FRA': 'FR', 'ESP': 'ES', 'PRT': 'PT', 'ITA': 'IT', 'GRC': 'GR', 'TUR': 'TR',
        'EGY': 'EG', 'AUT': 'AT', 'CHE': 'CH', 'GBR': 'GB', 'LUX': 'LU', 'DNK': 'DK', 'CZE': 'CZ', 'HRV': 'HR', 'CYP': 'CY'}
ZONLANDEN_CODE = {'ES', 'PT', 'IT', 'GR', 'TR', 'EG', 'CY', 'MT', 'HR', 'BG', 'MA', 'TN', 'CV', 'AE', 'TH', 'MX', 'DO', 'CW',
                  'AW', 'BQ', 'MV', 'GM', 'MU', 'SC', 'CU', 'JM', 'ME', 'AL', 'ID', 'LK', 'OM', 'QA', 'JO'}


PROEF = ['star_rating', 'stars', 'travel_trip_type', 'boardtype', 'board', 'trip_holiday_type', 'discount_percentage', 'price_old',
         'oldprice', 'fromprice', 'destination_country', 'country', 'duration_days', 'duration', 'trip_lastminute',
         'travel_transportation_type', 'transporttype', 'accommodation_type', 'accommodationtype', 'category', 'categories']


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
    s = s.strip()[:10].strip()
    for f in ('%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y', '%m/%d/%Y', '%Y/%m/%d', '%Y%m%d'):
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


MOOIE_NAMEN = {'byjune': 'By June', 'd-reizen': 'D-reizen', 'elizawashere': 'Eliza was here', 'zoweg': 'ZoWeg',
               'beerzebulten': 'Beerze Bulten', 'bungalowspecials': 'BungalowSpecials', '333travel': '333travel',
               'vakantiediscounter': 'de VakantieDiscounter', 'centerparcs': 'Center Parcs',
               'weekendjeweg': 'Weekendjeweg'}
TRACKERS = ('tradetracker', 'tradedoubler', 'daisycon', 'ds1.nl', 'lt45.net', 'bdt9.net', 'awin', 'tc.', 'pdt.')


def naam_uit_link(link):
    # Haal de winkelnaam uit de bestemming (u=, r= of url=) of anders uit de link zelf, als dat geen trackingdomein is.
    from urllib.parse import urlparse, parse_qs, unquote
    deel = urlparse(link)
    q = parse_qs(deel.query)
    kandidaten = [unquote(q[k][0]) for k in ('u', 'r', 'url') if q.get(k) and q[k][0].startswith('http')]
    kandidaten.append(link)
    for doel in kandidaten:
        host = urlparse(doel).netloc.lower()
        if not host or any(t in host for t in TRACKERS):
            continue
        delen = host.split('.')
        naam = delen[-2] if len(delen) >= 2 else delen[0]
        return MOOIE_NAMEN.get(naam, naam[:1].upper() + naam[1:])
    return ''


def mooi(naam):
    naam = (naam or '').strip()
    if len(naam) < 3:  # afkortingen zoals 'rr' zijn geen echte naam; dan nemen we de naam uit de link
        return ''
    return MOOIE_NAMEN.get(naam.lower().replace(' ', ''), naam[:1].upper() + naam[1:])


def positief(rij, sleutels):
    for k in sleutels:
        v = getal(rij.get(k))
        if v and v > 0:
            return v
    return None


def ja(s):
    return (s or '').strip().lower() in ('1', 'true', 'yes', 'ja', 'y')


def maak_deal(rij, aanbieder):
    g = {k: eerste(rij, v) for k, v in VELDEN.items()}
    prijs = positief(rij, ['price', 'priceafterdiscount', 'saleprice', 'accommodation_lowest_price', 'priceperperson',
                           'offerspricehistorypricevalue', 'pricevalue']) or positief(rij, ['fromprice', 'fieldfromprice'])
    oud_kandidaat = positief(rij, ['price_old', 'oldprice', 'pricestandard', 'fromprice', 'fieldfromprice', 'originalprice', 'regularprice'])
    if oud_kandidaat and prijs and oud_kandidaat > prijs:
        g['oud'] = str(oud_kandidaat)
    elif not getal(g['korting_bedrag']):
        g['oud'] = ''
    if not g['link'] or not g['foto'] or not prijs or prijs < 50:
        return None
    if not g['link'].startswith('http') or not g['foto'].startswith('http'):
        return None
    vertrek = datum(g['vertrek'])
    # Sunweb en Eliza was here: de feed geeft geen duur en een andere vertrekdatum dan de link.
    # De link opent precies de reis met Duration[0] en DepartureDate[0]; die nemen we over (22-12).
    from urllib.parse import unquote
    _link = unquote(unquote(g['link'] or ''))
    _duur = re.search(r'[?&]Duration\[0\]=(\d{1,2})\b', _link)
    _datum = re.search(r'[?&]DepartureDate\[0\]=(\d{4}-\d{2}-\d{2})', _link)
    if _datum and datum(_datum.group(1)):
        vertrek = datum(_datum.group(1))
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
    land_code = g['land'].upper() if len(g['land']) == 2 else ISO3.get(g['land'].upper(), '')
    land = LANDEN.get(land_code, g['land'])
    luchthaven = LUCHTHAVENS.get(g['luchthaven'].upper(), g['luchthaven']) if g['luchthaven'] else ''
    dagen = getal(g['dagen'])
    if dagen and 'nacht' in g['duur_eenheid'].lower():
        dagen += 1
    if not dagen and getal(g['nachten']):
        dagen = getal(g['nachten']) + 1
    if not dagen and _duur:
        dagen = int(_duur.group(1))
    verz = VERZORGING_CODE.get(g['verzorging'].upper(), '')
    if not verz:
        m = re.search(r'verzorging:\s*([^\n•|;]{2,30})', g['omschrijving'], re.I)
        if m:
            g['verzorging'] = m.group(1)
    for patroon, naam in ([] if verz else VERZORGING):
        if re.search(patroon, g['verzorging'] or '', re.I):
            verz = naam
            break
    vlucht = g['vervoer'].upper().startswith(('VL', 'FLIGHT')) or ja(g['vlucht_incl']) or bool(g['luchthaven'])
    aanbieder = aanbieder if aanbieder and aanbieder != 'auto' else mooi(g['aanbieder']) or naam_uit_link(g['link']) or 'Reisaanbieder'
    tekst = ' '.join([g['type'], g['categorie'], g['titel'], g['regio'], g['acc_type'], aanbieder])
    dagen_ruw = getal(g['dagen']) or 0
    lastminute = ja(g['lastminute']) or (vertrek is not None and (vertrek - vandaag).days <= 21)
    themas = []
    if 'all inclusive' in verz.lower():
        themas.append('allinclusive')
    if lastminute:
        themas.append('lastminute')
    if WINTER.search(tekst) or (re.search(r'\bwinter\b', tekst, re.I) and land.lower() in SKILANDEN and not vlucht_zon(tekst)):
        themas.append('wintersport')
    elif STAD.search(tekst) and (not vlucht or dagen_ruw <= 5):  # sommige feeds noemen alles 'citytrip'
        themas.append('stedentrip')
    elif land_code in ZONLANDEN_CODE or land.lower() in ZONLANDEN or re.search(r'zon|strand|beach', tekst, re.I):
        themas.append('zonvakantie')
    if not vlucht and (ja(g['op_park']) or re.search(r'vakantiepark|bungalow|vakantiehuis|chalet|lodge|camping|center ?parcs|landal|roompot|europarcs', tekst, re.I)):
        themas.append('vakantieparken')
    if not vlucht and (re.search(r'weekend', tekst, re.I) or 0 < dagen_ruw <= 4):
        themas.append('weekendjeweg')
    if vlucht is not None and (land_code in VERRE_CODE or VERRE.search(land or '') or VERRE.search(g['regio'] or '')):
        themas.append('verrereizen')
    if ADULTS.search(' '.join([tekst, g['hotel'], g['omschrijving'][:2000]])):
        themas.append('adultsonly')
    if CRUISE.search(tekst + ' ' + g['hotel']):
        themas.append('cruises')
    elif 'vakantieparken' not in themas and RONDREIS.search(tekst + ' ' + g['hotel']):
        themas.append('rondreizen')
    if not vlucht and (dagen_ruw or 0) <= 1 and land.lower() in ('nederland', 'belgie', 'belgië', 'duitsland', 'nl', 'be', 'de') and DAGJE.search(' '.join([g['type'], g['categorie'], g['titel']])):
        themas.append('dagjesuit')
    if 'wintersport' in themas and SKIPAS.search(' '.join([tekst, g['hotel'], g['omschrijving'][:4000]])):
        themas.append('skipas')  # skipas zit bij de prijs (Silke 21-12: skivakantie incl. skipas)
    if KERSTMARKT.search(' '.join([tekst, g['hotel'], g['omschrijving'][:3000], g['link']])):
        themas.append('kerstmarkt')
    if 'beerze' in aanbieder.lower():  # Beerze Bulten is een vakantiepark, geen luxe reis
        if 'vakantieparken' not in themas:
            themas.append('vakantieparken')
    elif sterren and sterren >= 5:
        themas.append('luxe')
    for _k in ('titel', 'hotel', 'park', 'plaats', 'regio'):
        if g.get(_k):
            g[_k] = html.unescape(html.unescape(g[_k]))
    titel = g['titel'] or g['hotel']
    if g['park'] and g['park'].lower() not in titel.lower():
        titel = f"{g['park']}: {titel}"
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


def hotel_sleutel(titel):
    import unicodedata
    t = unicodedata.normalize('NFD', titel.lower())
    t = ''.join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r'\b(hotel|resort|by|affiliated|the|appartementen|apartments)\b', '', t)
    return re.sub(r'[^a-z0-9]', '', t)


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


def rijen_csv(tekst):
    eerste_regel = tekst.readline()
    scheiding = max([';', ',', '\t', '|'], key=eerste_regel.count)
    kop = [k.strip().lower() for k in next(csv.reader([eerste_regel], delimiter=scheiding))]
    yield kop
    yield from csv.DictReader(tekst, fieldnames=kop, delimiter=scheiding)


def plat(rij):
    # Tradedoubler en andere feeds gebruiken 'genestelde' kolomnamen zoals offers.0.productUrl of productImage.url.
    # We voegen ook de korte naam (laatste deel) en de volledige naam zonder tekens toe, zodat VELDEN ze vindt.
    extra = {}
    for k, v in rij.items():
        if not k or not v:
            continue
        if re.search(r'[^a-z0-9]', k):
            extra.setdefault(re.sub(r'[^a-z0-9]', '', k), v)
        if '.' in k:
            extra.setdefault(k.rsplit('.', 1)[-1], v)
    for k, v in extra.items():
        rij.setdefault(k, v)
    return rij


def rijen_tradedoubler(url, maak_req):
    # De Tradedoubler-API geeft pagina's (page=1;pageSize=100). We halen pagina na pagina op tot hij leeg is.
    m = re.search(r'pageSize=(\d+)', url)
    grootte = int(m.group(1)) if m else 100
    kop_gegeven = False
    for pagina in range(1, int(os.environ.get('TD_MAX_PAGINAS', '200')) + 1):
        u = re.sub(r'page=\d+', f'page={pagina}', url) if 'page=' in url else url
        try:
            r = urllib.request.urlopen(maak_req(u), timeout=120)
        except urllib.error.HTTPError as e:
            if pagina > 1:
                print(f'  Tradedoubler stopt bij pagina {pagina} (HTTP {e.code}), de vorige pagina\'s zijn binnen.')
                break
            raise
        with r:
            bron = rijen_csv(io.TextIOWrapper(r, encoding='utf-8-sig', errors='replace', newline=''))
            kop = next(bron, [])
            if not kop_gegeven:
                yield kop
                kop_gegeven = True
            n = 0
            for rij in bron:
                n += 1
                yield rij
        if n < grootte or 'page=' not in url:
            break


def rijen_xml(bron):
    # Werkt voor TradeTracker xml-v2 en de meeste andere productfeeds: elk <product> wordt een platte rij.
    import xml.etree.ElementTree as ET
    kop = set()
    eerste = True
    for _, el in ET.iterparse(bron, events=('end',)):
        if el.tag.split('}')[-1].lower() not in ('product', 'item', 'offer'):
            continue
        rij = {}
        for k, v in el.attrib.items():
            rij.setdefault(k.lower(), v)
        for sub in el.iter():
            if sub is el:
                continue
            tag = sub.tag.split('}')[-1].lower()
            tekst = (sub.text or '').strip()
            if tag in ('property', 'field', 'additional') and sub.get('name'):
                waarde = tekst or ' '.join((w.text or '').strip() for w in sub).strip()
                rij.setdefault(sub.get('name').lower(), waarde)
            elif tekst and len(sub) == 0:
                rij.setdefault(tag, tekst)
        el.clear()
        if eerste:
            kop = sorted(rij)
            yield kop
            eerste = False
        yield rij


def lees_feed(naam, url):
    def maak_req(u):
        return urllib.request.Request(u, headers={'User-Agent': 'vakantiedeals-feed/1.0'})
    if 'tradedoubler.com' in url:
        return verwerk(naam, rijen_tradedoubler(url, maak_req))
    with urllib.request.urlopen(maak_req(url), timeout=300) as r:
        kopje = r.peek(64) if hasattr(r, 'peek') else b''
        is_xml = 'type=xml' in url or kopje.lstrip().startswith(b'<')
        bron = rijen_xml(r) if is_xml else rijen_csv(io.TextIOWrapper(r, encoding='utf-8-sig', errors='replace', newline=''))
        return verwerk(naam, bron)


def vlucht_zon(t):
    return bool(re.search(r'winterzon|strand|beach', t, re.I))


def verwerk(naam, bron):
    if True:
        kop = next(bron, [])
        lezer = (plat(r) for r in bron)
        voorbeeld = None
        algemeen, per_thema, gezien, n = [], {}, set(), 0
        proef = {k: {} for k in PROEF}
        for rij in lezer:
            n += 1
            if voorbeeld is None:
                voorbeeld = {k: (v or '')[:80] for k, v in rij.items() if k and v}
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
            sleutels = list(d['themas'])
            if d['vertrek'] and d['vertrek'][:7] in MAANDEN:
                sleutels.append('maand-' + d['vertrek'][:7])  # zodat er per vertrekmaand genoeg deals zijn
                sleutels += ['maand-' + d['vertrek'][:7] + '-' + t for t in d['themas']]
            for t in sleutels:
                h = per_thema.setdefault(t, [])
                heapq.heappush(h, item)
                if len(h) > (PER_THEMA_KERST if t == 'kerstmarkt' else PER_THEMA):
                    heapq.heappop(h)
        gekozen = {id(i[2]): i for i in algemeen}
        for h in per_thema.values():
            for i in h:
                gekozen[id(i[2])] = i
        deals = [i[2] for i in sorted(gekozen.values(), key=lambda i: -i[0])]
        return deals, {'naam': naam, 'rijen': n, 'deals': len(deals), 'kolommen': kop, 'voorbeeldrij': voorbeeld,
                       'voorbeelden': {k: sorted(v.items(), key=lambda x: -x[1])[:12] for k, v in proef.items() if v}}


def eigen_deals():
    """Eigen deals uit eigen-deals.json (in de hoofdmap van de repo). Die komen altijd vooraan in deals.json.
    Een deal zonder link of foto, of met een vertrekdatum in het verleden, wordt overgeslagen."""
    pad = os.path.join(HIER, '..', 'eigen-deals.json')
    if not os.path.exists(pad):
        return []
    try:
        lijst = json.load(open(pad, encoding='utf-8'))
    except Exception as e:
        print(f'eigen-deals.json: FOUT {e}', file=sys.stderr)
        return []
    vandaag = date.today().isoformat()
    uit = []
    for d in lijst:
        if not isinstance(d, dict) or not d.get('link') or not d.get('foto'):
            continue
        if d.get('vertrek') and str(d['vertrek']) < vandaag:
            continue
        d.setdefault('themas', [])
        d.setdefault('aanbieder', 'Vakantiedeals voor jou')
        if re.search(r'/dagjes?-(?:weg|uit)/', d['link']) and 'dagjesuit' not in d['themas']:
            d['themas'] = list(d['themas']) + ['dagjesuit']
        uit.append(d)
    return uit


def main():
    feeds = os.environ.get('FEEDS')
    feeds = json.loads(feeds) if feeds else json.load(open(os.path.join(HIER, '..', 'feeds.example.json')))
    # extra feeds uit een tweede secret (FEEDS_EXTRA, zelfde JSON-vorm), bijv. Sunweb winter (Silke 21-12)
    if os.environ.get('FEEDS_EXTRA'):
        try:
            feeds = feeds + json.loads(os.environ['FEEDS_EXTRA'])
        except Exception as e:
            print(f'FEEDS_EXTRA niet te lezen: {e}', file=sys.stderr)
    alle, rapport, fouten = [], [], 0
    for f in feeds:
        try:
            deals, info = lees_feed(f.get('naam', 'auto'), f['url'])
            alle += deals
            rapport.append(info)
            info['label'] = f.get('label') or f.get('naam')
            print(f"{info['label']}: {info['rijen']} regels gelezen, {info['deals']} deals gekozen")
        except Exception as e:  # een kapotte feed mag de rest niet tegenhouden
            fouten += 1
            rapport.append({'naam': f.get('label') or f.get('naam'), 'fout': str(e)[:300]})
            print(f"{f.get('label') or f.get('naam')}: FOUT {e}", file=sys.stderr)
    if not alle:
        print('Geen enkele deal gevonden; deals.json blijft zoals hij was.', file=sys.stderr)
        sys.exit(1)
    # beste deals eerst, maar aanbieders om en om zodat niet één aanbieder bovenaan alles vult
    per, uniek = {}, set()
    for d in sorted(alle, key=score, reverse=True):
        sleutel = hotel_sleutel(d['titel'])  # zelfde hotel bij twee aanbieders: alleen de beste houden
        if sleutel in uniek:
            continue
        uniek.add(sleutel)
        per.setdefault(d['aanbieder'], []).append(d)
    gemengd = []
    while any(per.values()):
        for k in list(per):
            if per[k]:
                gemengd.append(per[k].pop(0))
    gemengd = gemengd[:int(os.environ.get('MAX_DEALS', '3000'))]
    eigen = eigen_deals()
    if eigen:
        print(f'{len(eigen)} eigen deals vooraan toegevoegd (eigen-deals.json).')
    gemengd = eigen + gemengd
    os.makedirs(UIT, exist_ok=True)
    nu = datetime.now(timezone.utc).isoformat(timespec='minutes')
    with open(os.path.join(UIT, 'deals.json'), 'w', encoding='utf-8') as fh:
        json.dump({'bijgewerkt': nu, 'aantal': len(gemengd), 'deals': gemengd}, fh, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(UIT, 'rapport.json'), 'w', encoding='utf-8') as fh:
        json.dump({'bijgewerkt': nu, 'feeds': rapport}, fh, ensure_ascii=False, indent=1)
    print(f'{len(gemengd)} deals opgeslagen.')


if __name__ == '__main__':
    main()
