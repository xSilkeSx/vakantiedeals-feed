"""Kiest elke dag de deal van de dag uit docs/deals.json en schrijft docs/deal-van-de-dag.json.

Hoe de keuze werkt:
1. Alleen echte vakanties tellen mee: met vlucht, 4 tot 16 dagen, minimaal 3 sterren, met foto, prijs en link,
   en een vertrekdatum die nog niet voorbij is. Eigen deals (eigen-deals.json) doen niet mee.
2. Prijzen die veel te mooi zijn om waar te zijn (minder dan 40% van vergelijkbare reizen) zijn meestal een
   fout in de feed en vallen af.
3. Per deal kijken we wat een dag kost (prijs p.p. / dagen) en vergelijken dat met vergelijkbare reizen in de feed:
   zelfde land, sterren, reisduur en verzorging. Dat voordeel telt mee tot 40%, zodat niet altijd de goedkoopste wint.
4. Sterren (kwaliteit) tellen flink mee, plus kleine pluspunten voor korting, een Nederlandse luchthaven en 7+ dagen.
   All inclusive krijgt geen voorrang meer, en na twee dagen dezelfde verzorging is iets anders aan de beurt.
5. Hetzelfde hotel komt de komende 30 dagen niet terug, en de landen van de afgelopen 3 dagen slaan we over, zodat de pagina
   elke dag iets anders laat zien. Dat geldt ook voor de extra deals: hun hotel en plaats komen 30 / 14 dagen niet terug,
   en hun land niet de dag erna. Draait het script vaker op één dag, dan blijft de deal van die dag staan.
6. Prijscontrole: pas als de prijs echt op de website van de aanbieder staat, wordt een deal de deal van de dag.
   We openen de kandidaten op volgorde in een browser (scripts/prijscheck.py). Klopt de prijs niet of is de reis
   weg, dan gaan we door naar de volgende. Lukt het bij geen enkele, dan blijft de deal van gisteren staan.
   Vertrekdata binnen 3 dagen doen niet mee: daarvan loopt de feed het vaakst achter.
7. Het weer telt mee: een zonvakantie moet in de maand van vertrek ook echt warm zijn (gemiddelde maximumtemperatuur,
   zie KLIMAAT). Onder de 20 graden valt hij af, tot 23 graden telt hij minder zwaar. Wintersport en stedentrips
   tellen hier niet mee.
8. Elke deal blijft daarna online: docs/deal-van-de-dag/<datum>.json, met een lijst van alle dagen in archief.json.
9. Elke dag lichten we 3 deals uit: de beste (de deal van de dag, die ook in story, reel en Facebook-post komt) en
   daarna nog 2 topdeals ("extra"). Ook die moeten door de prijscontrole, en ze komen uit een ander land dan de deals
   die al gekozen zijn en het hotel niet in de afgelopen 30 dagen.
10. Prijsvrij en de VakantieDiscounter krijgen extra punten (VOORKEUR_AANBIEDERS).
"""
import json
import os
import re
import statistics
import sys
import unicodedata
from prijscheck import Controleur
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HIER = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HIER, '..', 'docs')
NL = ZoneInfo('Europe/Amsterdam')
NL_LUCHTHAVENS = {'Amsterdam', 'Eindhoven', 'Rotterdam', 'Groningen', 'Maastricht'}
MAANDEN = ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober',
           'november', 'december']
MAX_CONTROLES = int(os.environ.get('MAX_CONTROLES', '80'))  # zoveel prijscontroles doen we hooguit (ca. 10 sec. per stuk)
AANTAL = 3  # zoveel deals lichten we per dag uit
DAGNAMEN = ['maandag', 'dinsdag', 'woensdag', 'donderdag', 'vrijdag', 'zaterdag', 'zondag']

# schrijfwijzen in de feeds gelijktrekken
LAND_ALIAS = {
    'Italie': 'Italië', 'Tsjechie': 'Tsjechië', 'Tunesie': 'Tunesië', 'Indonesie': 'Indonesië', 'Curacao': 'Curaçao',
    'Albanie': 'Albanië', 'VS': 'Verenigde Staten', 'Amerika': 'Verenigde Staten', 'Groot-Brittannie': 'Verenigd Koninkrijk',
    'Engeland': 'Verenigd Koninkrijk', 'LV': 'Letland', 'MK': 'Noord-Macedonië', 'Macedonië': 'Noord-Macedonië',
    'Dubai / Emiraten': 'Verenigde Arabische Emiraten', 'Ijsland': 'IJsland', 'Canarische Eilanden': 'Spanje',
    'AN': 'Curaçao', 'SX': 'Sint Maarten', 'LT': 'Litouwen', 'Kaapverdie': 'Kaapverdië', 'Kroatie': 'Kroatië',
}

# Gemiddelde maximumtemperatuur per maand (jan t/m dec) op de bekende vakantieplekken, afgerond.
KLIMAAT = {
    'Griekenland': [15, 16, 17, 20, 24, 28, 30, 30, 27, 24, 20, 17],
    'Spanje': [16, 17, 19, 21, 24, 28, 31, 31, 28, 24, 19, 17],
    'Canarische Eilanden': [21, 21, 22, 23, 24, 25, 27, 28, 28, 26, 24, 22],
    'Egypte': [22, 23, 26, 30, 34, 36, 37, 37, 35, 31, 27, 23],
    'Turkije': [15, 16, 18, 21, 26, 31, 34, 34, 31, 26, 20, 16],
    'Portugal': [16, 17, 19, 21, 23, 27, 29, 29, 27, 23, 19, 17],
    'Italië': [13, 14, 17, 20, 24, 29, 32, 32, 28, 23, 18, 14],
    'Cyprus': [17, 17, 19, 23, 27, 31, 34, 34, 31, 28, 23, 19],
    'Malta': [16, 16, 18, 20, 24, 28, 31, 32, 28, 25, 21, 17],
    'Kroatië': [11, 12, 15, 19, 23, 27, 30, 30, 26, 21, 16, 12],
    'Montenegro': [13, 14, 16, 19, 23, 27, 30, 30, 27, 22, 17, 14],
    'Albanië': [14, 15, 17, 20, 24, 29, 32, 32, 28, 23, 18, 15],
    'Bulgarije': [6, 7, 11, 16, 21, 26, 29, 29, 25, 19, 13, 8],
    'Tunesië': [16, 17, 19, 22, 26, 30, 33, 33, 30, 26, 21, 17],
    'Marokko': [20, 21, 23, 24, 26, 28, 31, 31, 29, 27, 23, 20],
    'Kaapverdië': [25, 25, 26, 26, 27, 28, 29, 30, 30, 29, 28, 26],
    'Gambia': [31, 32, 33, 33, 32, 31, 30, 30, 31, 32, 32, 31],
    'Verenigde Arabische Emiraten': [24, 25, 29, 33, 38, 40, 41, 41, 39, 35, 30, 26],
    'Qatar': [22, 24, 27, 32, 38, 41, 42, 41, 39, 35, 29, 24],
    'Oman': [25, 26, 29, 34, 38, 39, 37, 35, 35, 34, 30, 27],
    'Thailand': [32, 33, 34, 35, 34, 33, 32, 32, 32, 32, 32, 31],
    'Indonesië': [30, 30, 31, 31, 31, 30, 30, 30, 31, 32, 32, 31],
    'Sri Lanka': [30, 31, 32, 32, 31, 30, 30, 30, 30, 30, 30, 30],
    'Malediven': [30, 31, 31, 32, 31, 31, 30, 30, 30, 30, 30, 30],
    'Tanzania': [32, 32, 31, 30, 29, 28, 28, 28, 29, 30, 31, 32],
    'Curaçao': [30, 30, 30, 31, 31, 32, 32, 32, 32, 31, 31, 30],
    'Bonaire': [30, 30, 30, 31, 31, 32, 32, 32, 32, 31, 31, 30],
    'Aruba': [30, 30, 30, 31, 31, 32, 32, 32, 32, 31, 31, 30],
    'Sint Maarten': [29, 29, 29, 30, 30, 31, 31, 31, 31, 31, 30, 29],
    'Dominicaanse Republiek': [29, 29, 30, 30, 31, 31, 32, 32, 32, 31, 30, 29],
    'Jamaica': [30, 30, 30, 31, 31, 32, 32, 32, 32, 31, 31, 30],
    'Mexico': [28, 29, 30, 31, 32, 33, 33, 33, 32, 31, 30, 28],
}
CANARISCH = re.compile(r'tenerife|gran canaria|lanzarote|fuerteventura|la palma|gomera|adeje|americas|cristianos|'
                       r'puerto de la cruz|maspalomas|playa del ingl|meloneras|puerto rico|san agust|amadores|mog[aá]n|'
                       r'playa blanca|puerto del carmen|costa teguise|yaiza|corralejo|caleta de fuste|costa calma|'
                       r'jand[ií]a|morro jable|los llanos|tazacorte|arguinegu', re.I)


def temperatuur(d, vandaag):
    """Gemiddelde maximumtemperatuur op de bestemming in de maand van vertrek, of None als we dat niet weten."""
    land = land_van(d)
    if land == 'Spanje' and CANARISCH.search(f"{d.get('plaats') or ''} {d.get('titel') or ''}"):
        land = 'Canarische Eilanden'
    if land not in KLIMAAT:
        return None
    maand = int(d['vertrek'][5:7]) if d.get('vertrek') else vandaag.month
    return KLIMAAT[land][maand - 1]


def zonvakantie(d):
    themas = set(d.get('themas') or [])
    return not themas & {'wintersport', 'stedentrip'} and (bool(themas & {'zonvakantie', 'verrereizen'})
                                                          or land_van(d) in KLIMAAT)


# Een korte tekst per land voor het blok "Jouw bestemming". {plaats} wordt de plaats uit de deal.
BESTEMMING = {
    'Griekenland': 'Griekenland is een van de fijnste zonbestemmingen van Europa. Denk aan witte dorpjes, helderblauw water, '
                   'verse vis aan de haven en eeuwenoude tempels. In {plaats} kun je heerlijk aan het strand liggen, en '
                   's avonds eet je souvlaki of moussaka op een gezellig terras.',
    'Spanje': 'Spanje heeft voor iedereen iets: zonnige stranden, levendige boulevards, tapasbars en mooie oude stadjes. '
              'In {plaats} geniet je van veel zonuren en een relaxte sfeer. Overdag naar het strand of het zwembad, '
              "'s avonds lekker laat uit eten, zoals de Spanjaarden dat doen.",
    'Egypte': 'Egypte is in de winter een topbestemming: ook dan is het lekker warm. Langs de Rode Zee vind je prachtige '
              'koraalriffen om te snorkelen en te duiken. Vanuit {plaats} kun je ook een excursie maken naar de piramides '
              'of de tempels van Luxor.',
    'Turkije': 'Turkije is bekend om zijn gastvrijheid, goede hotels en uitstekende prijs-kwaliteitverhouding. In {plaats} '
               'liggen mooie stranden en is de zee heerlijk warm. Bezoek een bazaar, proef echte Turkse thee en ontdek de '
               'antieke ruïnes in de omgeving.',
    'Verenigde Arabische Emiraten': 'De Emiraten combineren luxe, zon en spectaculaire architectuur. In {plaats} vind je '
                                    'witte stranden, enorme malls en woestijnsafari\'s. Van oktober tot april is het er '
                                    'ideaal weer: warm, maar niet te heet.',
    'Italië': 'Italië staat voor lekker eten, mooie natuur en veel cultuur. In {plaats} proef je echte pasta, pizza en '
              'gelato, en ontdek je oude stadjes en mooie uitzichten. La dolce vita in optima forma!',
    'Thailand': 'Thailand is het land van de glimlach. Denk aan tropische stranden, kleurrijke tempels, drijvende markten '
                'en heerlijk straateten. In {plaats} kom je helemaal tot rust onder de palmbomen.',
    'Oostenrijk': 'Oostenrijk is in de winter een paradijs voor wintersporters, met goed onderhouden pistes en gezellige '
                  'après-ski. In de zomer kun je er prachtig wandelen. Vanuit {plaats} heb je de bergen letterlijk voor '
                  'de deur.',
    'Curaçao': 'Curaçao heeft het hele jaar door tropisch weer, kleurrijke huisjes in Willemstad en idyllische baaitjes. '
               'Rond {plaats} snorkel je tussen schildpadden en tropische vissen. En Nederlands spreken ze er ook nog!',
    'Portugal': 'Portugal is ontspannen, betaalbaar en zonnig. Rond {plaats} vind je goudgele stranden, indrukwekkende '
                'kliffen en gezellige visrestaurantjes. Vergeet niet een pastel de nata te proberen!',
    'Indonesië': 'Indonesië is een land vol afwisseling: rijstvelden, vulkanen, tempels en tropische stranden. In {plaats} '
                 'beleef je de warme gastvrijheid en de heerlijke Indonesische keuken.',
    'Oman': 'Oman is de rustige, authentieke parel van het Midden-Oosten. Denk aan woestijnen, bergen, wadi\'s en mooie '
            'stranden. In {plaats} geniet je van rust, zon en oosterse sfeer.',
    'Tunesië': 'Tunesië is een betaalbare zonbestemming met lange zandstranden en een rijke geschiedenis. Rond {plaats} '
               'bezoek je oude medina\'s en souks, en geniet je van de Noord-Afrikaanse keuken.',
    'Marokko': 'Marokko is kleurrijk en sfeervol: drukke souks, prachtige riads, de woestijn en het Atlasgebergte. In '
               '{plaats} proef je tajine en muntthee en dompel je je onder in een andere wereld, op maar een paar uur vliegen.',
    'Bulgarije': 'Bulgarije is een van de voordeligste zonbestemmingen van Europa. Aan de Zwarte Zee vind je brede '
                 'zandstranden en een levendige sfeer. In {plaats} krijg je veel vakantie voor weinig geld.',
    'Bonaire': 'Bonaire is een duikersparadijs met het hele jaar door zon. Het eiland is rustig en ongerept, met flamingo\'s, '
               'zoutpannen en kristalhelder water. In {plaats} kom je helemaal tot rust.',
    'Cyprus': 'Cyprus heeft de meeste zonuren van Europa. Rond {plaats} vind je mooie stranden, oude kloosters en '
              'Griekse en Romeinse ruïnes. Ook in het voor- en najaar is het er heerlijk warm.',
    'Dominicaanse Republiek': 'De Dominicaanse Republiek is pure Caribische vakantie: palmbomen, witte stranden en '
                              'turquoise zee. In {plaats} ga je all inclusive helemaal los, of je ontdekt watervallen en '
                              'tropische natuur.',
    'Albanië': 'Albanië is de verrassing van Europa: ongerepte stranden, helder water en nog lekker betaalbaar. Rond '
               '{plaats} ontdek je mooie baaien, bergen en historische stadjes.',
    'Montenegro': 'Montenegro is klein, maar wat een natuur! Denk aan de Baai van Kotor, hoge bergen en mooie stranden. In '
                  '{plaats} combineer je zon en zee met oude stadjes vol sfeer.',
    'Kroatië': 'Kroatië heeft een prachtige kust met honderden eilanden, helder water en historische steden. Rond {plaats} '
               'geniet je van de zon, verse vis en de mooie Adriatische Zee.',
    'Malta': 'Malta is klein, zonnig en vol geschiedenis. Rond {plaats} vind je mooie baaien, eeuwenoude vestingsteden en '
             'helder water om in te snorkelen.',
    'Duitsland': 'Duitsland ligt dichtbij en is verrassend veelzijdig: gezellige steden, mooie natuur en uitstekende '
                 'wellnesshotels. In {plaats} heb je alles voor een ontspannen trip.',
    'Tsjechië': 'Tsjechië is bekend om het sprookjesachtige Praag, goed bier en lage prijzen. In {plaats} wandel je door '
                'historische straatjes en geniet je van de Boheemse keuken.',
    'Verenigde Staten': 'De Verenigde Staten zijn groots in alles: wereldsteden, nationale parken en eindeloze stranden. '
                        'In {plaats} beleef je de echte American way of life.',
    'Sri Lanka': 'Sri Lanka is een tropisch eiland vol theeplantages, olifanten, tempels en mooie stranden. In {plaats} '
                 'beleef je de warme gastvrijheid van de Sri Lankanen.',
    'Tanzania': 'Tanzania is het land van de safari en van het paradijselijke Zanzibar. Rond {plaats} vind je witte '
                'stranden, turquoise water en een ontspannen eilandsfeer.',
    'Malediven': 'De Malediven zijn het ultieme tropische paradijs: witte stranden, palmbomen en het helderste water dat je '
                 'ooit hebt gezien. In {plaats} draait alles om rust en luxe.',
    'Mauritius': 'Mauritius is een tropisch eiland in de Indische Oceaan met witte stranden, lagunes en groene bergen. In '
                 '{plaats} geniet je van luxe, rust en een mix van culturen.',
    'Kaapverdië': 'Kaapverdië heeft het hele jaar door zon, op maar zes uur vliegen. Rond {plaats} vind je eindeloze '
                  'zandstranden en een relaxte, Afrikaanse sfeer.',
    'Gambia': 'Gambia is de vriendelijke kust van West-Afrika: brede stranden, kleurrijke markten en veel vogels. Rond '
              '{plaats} beleef je een vakantie met zon en een echt Afrikaans tintje.',
    'Aruba': 'Aruba is het zonnigste eiland van de Cariben, met witte stranden en altijd een verkoelende passaatwind. In '
             '{plaats} geniet je van zon, zee en Caribische sfeer.',
    'Jamaica': 'Jamaica staat voor reggae, relaxte vibes en prachtige stranden. Rond {plaats} vind je watervallen, '
               'tropische natuur en de heerlijke jerk-keuken.',
    'Mexico': 'Mexico heeft witte stranden, Maya-tempels en een kleurrijke cultuur. In {plaats} geniet je van de Caribische '
              'zee en echte Mexicaanse taco\'s.',
    'Zwitserland': 'Zwitserland is het land van indrukwekkende bergen, heldere meren en gezellige dorpjes. In {plaats} '
                   'geniet je van de frisse berglucht en de prachtige natuur.',
    'Georgië': 'Georgië is een verborgen parel tussen Europa en Azië: hoge bergen, oude kloosters, lekkere wijn en een '
               'bijzondere keuken. In {plaats} ontdek je een land dat nog lekker onbekend is.',
    'Frankrijk': 'Frankrijk staat voor goed eten, mooie wijnen en heel veel afwisseling. In {plaats} geniet je van het '
                 'savoir-vivre: een croissant bij het ontbijt en een goed glas wijn bij het diner.',
}
ALGEMEEN = ('{land} is een heerlijke bestemming om er even helemaal tussenuit te gaan. In {plaats} kun je genieten van de '
            'omgeving, de lokale keuken en natuurlijk van een welverdiende vakantie.')

VERZORGING_UITLEG = {
    'all inclusive': 'Je verblijft op basis van all inclusive: ontbijt, lunch, diner, snacks en lokale drankjes zijn bij '
                     'de prijs inbegrepen. Zo weet je vooraf precies waar je aan toe bent.',
    'ultra all inclusive': 'Je verblijft op basis van ultra all inclusive: alle maaltijden, snacks en ook veel '
                           'internationale drankjes zijn inbegrepen.',
    'volpension': 'Je verblijft op basis van volpension: ontbijt, lunch en diner zijn bij de prijs inbegrepen.',
    'halfpension': 'Je verblijft op basis van halfpension: ontbijt en diner zijn bij de prijs inbegrepen. Overdag ben je '
                   'vrij om de omgeving te ontdekken en ergens een hapje te eten.',
    'logies en ontbijt': 'Je verblijft op basis van logies en ontbijt, zodat je elke dag goed begint. Lunch en diner kies '
                         'je zelf, in het hotel of in een van de restaurantjes in de buurt.',
    'logies': 'Je verblijft op basis van logies, dus zonder maaltijden. Zo ben je helemaal vrij om te eten waar en '
              'wanneer je wilt.',
}


def sleutel(titel):
    t = unicodedata.normalize('NFD', (titel or '').lower())
    t = ''.join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r'\b(hotel|resort|by|affiliated|the|appartementen|apartments|wellness|spa|en|and|amp)\b', '', t)
    return re.sub(r'[^a-z0-9]', '', t)


def land_van(d):
    land = (d.get('land') or '').strip()
    return LAND_ALIAS.get(land, land)


def duur_groep(dagen):
    return 'kort' if dagen <= 6 else ('week' if dagen <= 9 else 'lang')


def verzorging_van(d):
    v = (d.get('verzorging') or '').strip().lower()
    return 'logies en ontbijt' if v == 'logies ontbijt' else v


def vz_groep(d):
    v = verzorging_van(d)
    if 'all inclusive' in v:
        return 'ai'
    if v in ('halfpension', 'volpension'):
        return 'hp'
    return 'lo'


# Silke 18-12: Noord-Macedonië "trekt niet aan" -> nooit meer kiezen
UITGESLOTEN_LANDEN = {'Noord-Macedonië'}
# Silke 18-12: "Egypte ook al teveel gehad" -> na een Egypte-deal (ook als extra) zoveel dagen geen Egypte
LAND_PAUZE = {'Egypte': 10}
# Silke 18-12: "liever lekker Valencia ofzo": populaire bestemmingen krijgen voorrang
POPULAIRE_LANDEN = {'Spanje', 'Portugal', 'Italië', 'Griekenland', 'Frankrijk', 'Kroatië', 'Malta', 'Cyprus'}

# Silke 21-12: "graag meer focus op prijsvrij en vakantiediscounter deals": bij ongeveer gelijke deals gaan deze voor.
# Een duidelijk betere deal van een ander kan nog steeds winnen, en de prijscontrole geldt ook voor deze twee.
VOORKEUR_AANBIEDERS = {'Prijsvrij', 'de VakantieDiscounter'}
VOORKEUR_PUNTEN = 15


# Silke 22-12 / 25-12: verre reizen altijd minimaal 8 dagen (Curaçao 7 dagen kwam op 25-12 nog door als deal 2)
VER_WEG = {
    'Curaçao', 'Bonaire', 'Aruba', 'Sint Maarten', 'Dominicaanse Republiek', 'Jamaica', 'Mexico', 'Cuba',
    'Thailand', 'Indonesië', 'Sri Lanka', 'Malediven', 'Tanzania', 'Mauritius', 'Seychellen', 'Vietnam',
    'Maleisië', 'Japan', 'Verenigde Staten', 'Canada', 'Zuid-Afrika', 'Kenia', 'Filipijnen', 'Brazilië',
}
MIN_DAGEN_VER = 8


def ver_weg(d):
    return land_van(d) in VER_WEG or 'verrereizen' in (d.get('themas') or [])


def te_kort(d):
    """Verre reis korter dan MIN_DAGEN_VER dagen?"""
    return ver_weg(d) and (d.get('dagen') or 0) < MIN_DAGEN_VER


def toegestaan(d, geschiedenis):
    """Mag dit land nu (nog)? False bij een uitgesloten land of een land dat nog in zijn pauze zit.
    Wordt ook gebruikt om de al gekozen deals van vandaag na een regelwijziging opnieuw te keuren."""
    land = land_van(d)
    if land in UITGESLOTEN_LANDEN or te_kort(d):
        return False
    dagen = LAND_PAUZE.get(land)
    return not (dagen and any(land in [g.get('land')] + [e.get('land') for e in g.get('extra') or []]
                              for g in geschiedenis[:dagen]))


def geschikt(d, eerste_vertrek):
    if d.get('eigen') or not d.get('vlucht') or not d.get('foto') or not d.get('link'):
        return False
    dagen, sterren, prijs = d.get('dagen') or 0, d.get('sterren') or 0, d.get('prijs') or 0
    if not (4 <= dagen <= 16) or sterren < 3 or prijs < 99:
        return False
    land = land_van(d)
    if len(land) < 4 or land.lower() == 'hotel':  # rare landnamen uit de feed (codes, 'hotel') overslaan
        return False
    if land in UITGESLOTEN_LANDEN or te_kort(d):
        return False
    if d.get('vertrek') and d['vertrek'] < eerste_vertrek:
        return False
    return True


def rangorde(deals, vandaag, geschiedenis, voorkeur=VOORKEUR_AANBIEDERS):
    """Alle geschikte deals, de beste eerst, als lijst van (deal, vergelijking).
    Aanbieders in `voorkeur` krijgen VOORKEUR_PUNTEN extra."""
    eerste_vertrek = (vandaag + timedelta(days=3)).isoformat()
    kandidaten = [d for d in deals if geschikt(d, eerste_vertrek)]
    # te koud voor een zonvakantie? dan niet (bijv. Turkije in december: rond de 15 graden)
    kandidaten = [d for d in kandidaten if not (zonvakantie(d) and (temperatuur(d, vandaag) or 99) < 20)]
    if not kandidaten:
        return []

    # Gemiddelde dagprijs per groep vergelijkbare reizen (mediaan, zodat uitschieters niet meetellen).
    # Een reis wordt vergeleken met reizen met dezelfde verzorging: all inclusive met all inclusive,
    # logies met logies. Zo wint de beste prijs-kwaliteitverhouding, niet automatisch de goedkoopste of all inclusive.
    def sleutels(d):
        l, st, vz = land_van(d), d['sterren'], vz_groep(d)
        return ((l, st, duur_groep(d['dagen']), vz), (l, st, vz), (l, st), (l,))

    groepen = {}
    for d in kandidaten:
        for k in sleutels(d):
            groepen.setdefault(k, []).append(d['prijs'] / d['dagen'])
    alles = statistics.median(d['prijs'] / d['dagen'] for d in kandidaten)
    NIVEAU = {4: 3, 3: 2, 2: 2, 1: 1}  # voor de tekst: hoe precies de vergelijking was

    def vergelijk(d):
        for k in sleutels(d):
            if len(groepen.get(k, [])) >= 6:
                return statistics.median(groepen[k]), len(groepen[k]), NIVEAU[len(k)]
        return alles, len(kandidaten), 0

    recent = {g.get('sleutel') for g in geschiedenis[:30]}
    recent |= {e.get('sleutel') for g in geschiedenis[:30] for e in g.get('extra') or []}
    recente_landen = {g.get('land') for g in geschiedenis[:3]}
    recente_landen |= {e.get('land') for g in geschiedenis[:1] for e in g.get('extra') or []}  # extra deals van gisteren
    recente_plaatsen = {(g.get('land'), g.get('plaats')) for g in geschiedenis[:14] if g.get('plaats')}
    recente_plaatsen |= {(e.get('land'), e.get('plaats')) for g in geschiedenis[:14] for e in g.get('extra') or []
                         if e.get('plaats')}
    recente_vz = [g.get('vz') for g in geschiedenis[:2]]
    for land, dagen in LAND_PAUZE.items():  # langere pauze voor landen die al vaak langskwamen
        if any(land in [g.get('land')] + [e.get('land') for e in g.get('extra') or []] for g in geschiedenis[:dagen]):
            recente_landen.add(land)
    try:
        from maak_story import BEKEND
    except Exception:
        BEKEND = set()

    def te_mooi(d):
        # veel te goedkoop vergeleken met de rest is meestal een fout in de feed (verkeerde prijs of reisduur)
        ppd = d['prijs'] / d['dagen']
        return ppd < 18 or ppd < vergelijk(d)[0] * 0.45

    def score(d):
        ppd = d['prijs'] / d['dagen']
        mediaan, _, _ = vergelijk(d)
        s = max(-20, min((1 - ppd / mediaan) * 100, 40))  # voordeel t.o.v. vergelijkbaar, begrensd
        s += d['sterren'] * 6                               # kwaliteit telt flink mee
        s += (d.get('korting') or 0)
        if d.get('luchthaven') in NL_LUCHTHAVENS:
            s += 5
        if d['dagen'] >= 7:
            s += 5
        if zonvakantie(d) and (temperatuur(d, vandaag) or 99) < 23:
            s -= 15                                         # net warm genoeg: liever een warmere bestemming
        if zonvakantie(d) and (temperatuur(d, vandaag) or 0) >= 23:
            s += 20                                         # Silke 18-12: echte zon (bijv. Canarische Eilanden) voorrang
        if land_van(d) in POPULAIRE_LANDEN:
            s += 10                                         # bestemmingen waar mensen zin in hebben
        if (d.get('plaats') or '').lower().replace('-', ' ') in BEKEND:
            s += 8                                          # bekende plaats (Valencia, Rhodos, Tenerife, ...)
        if d.get('aanbieder') in voorkeur:
            s += VOORKEUR_PUNTEN
        if len(recente_vz) == 2 and all(v == vz_groep(d) for v in recente_vz):
            s -= 15                                         # afwisseling: niet drie dagen dezelfde verzorging
        return s

    volgorde = sorted((d for d in kandidaten if not te_mooi(d)), key=score, reverse=True) or kandidaten
    nieuw = [d for d in volgorde if not (sleutel(d['titel']) in recent or land_van(d) in recente_landen
                                         or (land_van(d), d.get('plaats')) in recente_plaatsen)]
    gezien, uit = set(), []
    for d in nieuw or volgorde:
        k = sleutel(d['titel'])
        if k in gezien:  # hetzelfde hotel maar één keer proberen
            continue
        gezien.add(k)
        uit.append((d, vergelijk(d)))
    return uit


PAGES = 'https://xsilkesx.github.io/vakantiedeals-feed/'


def zet_eigen_foto(uit):
    """Een zelf gekozen foto (docs/deal-van-de-dag/foto-<datum>.jpg) gaat voor alles, ook op de dealpagina."""
    naam = f'foto-{uit["datum"]}.jpg'
    if uit.get('deal') and os.path.exists(os.path.join(DOCS, 'deal-van-de-dag', naam)):
        uit['deal'].setdefault('feedfoto', uit['deal'].get('foto'))
        uit['deal']['foto'] = PAGES + 'deal-van-de-dag/' + naam


def kies_gecontroleerd(kandidaten, aantal=AANTAL, al_gekozen=()):
    """Loopt de kandidaten af tot er `aantal` zijn waarvan de prijs op de site van de aanbieder klopt.

    Elke volgende deal komt uit een ander land dan de deals die al gekozen zijn (ook die in al_gekozen),
    en hetzelfde hotel kiezen we niet twee keer. Geeft een lijst van (deal, vergelijking), de beste eerst."""
    logboek, gekozen = [], []
    landen = {land_van(d) for d in al_gekozen}
    hotels = {sleutel(d['titel']) for d in al_gekozen}

    def past(deal):
        return land_van(deal) not in landen and sleutel(deal['titel']) not in hotels

    def neem(deal, vergelijking):
        gekozen.append((deal, vergelijking))
        landen.add(land_van(deal))
        hotels.add(sleutel(deal['titel']))

    if os.environ.get('PRIJSCHECK') == '0':  # alleen voor lokaal testen zonder browser
        for deal, vergelijking in kandidaten:
            if len(gekozen) < aantal and past(deal):
                neem(deal, vergelijking)
        return gekozen, logboek
    with Controleur() as c:
        for deal, vergelijking in kandidaten:
            if len(gekozen) >= aantal or sum(r['status'] != 'overgeslagen' for r in logboek) >= MAX_CONTROLES:
                break
            if not past(deal):  # overgeslagen deals tellen niet mee als controle
                continue
            r = c.controleer(deal)
            r.update(titel=deal['titel'], aanbieder=deal['aanbieder'], feedprijs=deal['prijs'],
                     vertrek=deal.get('vertrek'), dagen=deal.get('dagen'))
            logboek.append(r)
            print('Prijscheck:', json.dumps(r, ensure_ascii=False), flush=True)
            if r['status'] == 'ok':
                d = dict(deal, prijs=r['prijs_op_site'],
                         prijs_gecontroleerd=datetime.now(timezone.utc).isoformat(timespec='minutes'))
                reis = r.get('reis_van_site')
                if reis:
                    # Prijsvrij: de bezoeker ziet een andere (goedkopere) reis dan in de feed; die laten wij ook zien
                    d.update(vertrek=reis['vertrek'], dagen=reis['dagen'], verzorging=reis['verzorging'],
                             luchthaven=reis.get('luchthaven') or d.get('luchthaven'))
                    vandaag = datetime.now(NL).date()
                    if (reis['vertrek'] < (vandaag + timedelta(days=3)).isoformat()
                            or (zonvakantie(d) and (temperatuur(d, vandaag) or 99) < 20) or te_kort(d)):
                        r['status'] = 'anders'
                        r['reden'] = 'reis op de site vertrekt te snel, in een te koude maand of is te kort'
                        continue
                if r.get('vanaf_site'):
                    # Prijsvrij zonder datum: "vanaf"-prijs, de vertrekdatum kiest de bezoeker zelf op de site
                    d.update(vertrek=None, vanaf=True)
                if r.get('foto_site'):
                    # de foto uit de feed is vaak een kamer; de hoofdfoto van de aanbieder is meestal sfeervoller
                    d.update(foto=r['foto_site'], feedfoto=deal['foto'])
                neem(d, vergelijking)
    return gekozen, logboek


def extra_deals(gekozen):
    """De deals na de beste, klaar voor de pagina: [{'deal': ..., 'teksten': ...}]."""
    uit = []
    for deal, vergelijking in gekozen:
        deal = dict(deal, land=land_van(deal), verzorging=deal.get('verzorging') or '')
        uit.append({'deal': deal, 'teksten': teksten(deal, vergelijking, extra=True)})
    return uit


def schrijf_prijscheck(vandaag, gekozen, logboek):
    with open(os.path.join(DOCS, 'prijscheck.json'), 'w', encoding='utf-8') as fh:
        json.dump({'datum': vandaag.isoformat(), 'gekozen': gekozen[0][0]['titel'] if gekozen else None,
                   'extra': [d['titel'] for d, _ in gekozen[1:]], 'controles': logboek},
                  fh, ensure_ascii=False, indent=1)


def datum_nl(iso):
    j, m, dg = (int(x) for x in iso[:10].split('-'))
    return f'{dg} {MAANDEN[m - 1]} {j}'


def euro(n):
    return f'€{round(n):,}'.replace(',', '.') + ',-'


def afgerond(n):
    return f'{(n // 100) * 100:,}'.replace(',', '.')


def teksten(d, vergelijking, variant=0, totaal_deals=0, extra=False):
    land, plaats = land_van(d), (d.get('plaats') or '').strip() or land_van(d)
    naam = (d.get('hotel') or '').strip() or d['titel']
    sterren, dagen = d['sterren'], d['dagen']
    v = verzorging_van(d)

    acc = (f'{naam} is een {sterren}-sterrenaccommodatie in {plaats}' + (f', {land}' if plaats != land else '') +
           f'. Je verblijft hier {dagen} dagen' + (f' met vertrek op {datum_nl(d["vertrek"])}' if d.get('vertrek') else '') +
           '. ')
    acc += VERZORGING_UITLEG.get(v, 'Bekijk bij de aanbieder welke verzorging bij deze reis hoort.')

    if d.get('luchthaven'):
        vervoer = f'De vluchten zijn bij de prijs inbegrepen. Je vertrekt vanaf {d["luchthaven"]}. '
    else:
        vervoer = 'De vluchten zijn bij de prijs inbegrepen. Bij de aanbieder zie je vanaf welke luchthavens je kunt vertrekken. '
    vervoer += ('Of de transfer van het vliegveld naar je accommodatie erbij zit, verschilt per reis: dat zie je bij het '
                'boeken. Anders kun je die vaak als extra bijboeken, of een taxi of het openbaar vervoer nemen.')

    bestemming = BESTEMMING.get(land, ALGEMEEN).format(plaats=plaats, land=land)

    mediaan, aantal, niveau = vergelijking
    ppd = d['prijs'] / dagen
    kop = 'Ook een topdeal van vandaag' if extra else 'Dit is de beste deal van vandaag'
    if niveau and ppd < mediaan:
        waarom = f'{kop}: {round((1 - ppd / mediaan) * 100)}% goedkoper dan vergelijkbare reizen!'
    else:
        waarom = f'{kop}!'

    boeken = ('Wil je meer weten over deze aanbieding of ben je benieuwd naar de foto\'s van de accommodatie? Klik dan op '
              'de knop hieronder om naar de website van ' + d['aanbieder'] + ' te gaan. Let op: prijzen en '
              'beschikbaarheid kunnen snel veranderen.')
    return {'waarom': waarom, 'accommodatie': acc, 'vervoer': vervoer, 'bestemming': bestemming, 'boeken': boeken}


def archiveer(uit):
    """Elke deal van de dag blijft voor altijd online: een eigen bestand per dag plus een lijst van alle dagen."""
    if not uit.get('deal'):
        return
    map_ = os.path.join(DOCS, 'deal-van-de-dag')
    os.makedirs(map_, exist_ok=True)
    dag = {k: uit[k] for k in ('datum', 'datum_tekst', 'deal', 'teksten', 'extra') if k in uit}
    with open(os.path.join(map_, uit['datum'] + '.json'), 'w', encoding='utf-8') as fh:
        json.dump(dag, fh, ensure_ascii=False, indent=1)
    pad = os.path.join(map_, 'archief.json')
    try:
        archief = json.load(open(pad, encoding='utf-8'))['dagen']
    except Exception:
        archief = []
    d = uit['deal']
    regel = {'datum': uit['datum'], 'titel': d.get('hotel') or d['titel'], 'plaats': d.get('plaats') or d['land'],
             'land': d['land'], 'prijs': d['prijs'], 'dagen': d['dagen'], 'sterren': d['sterren'],
             'verzorging': d.get('verzorging') or '', 'vertrek': d.get('vertrek'), 'vanaf': bool(d.get('vanaf')), 'foto': d['foto'],
             'extra': len(uit.get('extra') or [])}
    archief = [regel] + [a for a in archief if a.get('datum') != uit['datum']]
    archief.sort(key=lambda a: a['datum'], reverse=True)
    with open(pad, 'w', encoding='utf-8') as fh:
        json.dump({'aantal': len(archief), 'dagen': archief}, fh, ensure_ascii=False, indent=1)


def wis_beelden(vandaag, nummers):
    """Haalt de story, reel en Facebook-post van vandaag weg, zodat de workflow ze opnieuw maakt."""
    for nr in nummers:
        n = '' if nr == 1 else f'-{nr}'
        for soort, ext in (('story', 'jpg'), ('reel', 'mp4'), ('facebook', 'jpg')):
            pad = os.path.join(DOCS, 'deal-van-de-dag', f'{soort}-{vandaag.isoformat()}{n}.{ext}')
            if os.path.exists(pad):
                os.remove(pad)


def main():
    nu = datetime.now(NL)
    vandaag = nu.date()
    pad_in, pad_uit = os.path.join(DOCS, 'deals.json'), os.path.join(DOCS, 'deal-van-de-dag.json')
    deals = json.load(open(pad_in, encoding='utf-8'))['deals']
    oud = {}
    if os.path.exists(pad_uit):
        try:
            oud = json.load(open(pad_uit, encoding='utf-8'))
        except Exception:
            oud = {}
    geschiedenis = oud.get('geschiedenis', [])

    # Al (gecontroleerde) deals gekozen vandaag? Dan blijven ze de hele dag staan, ook als ze bij een extra run
    # niet meer in deals.json zitten (die bewaart maar een deel van elke feed). Silke 17-12: na een extra run
    # waren deal 2 en 3 ineens anders, en ze wil de deals van de ochtend houden.
    eerder = geschiedenis[1:] if geschiedenis and geschiedenis[0].get('datum') == vandaag.isoformat() else geschiedenis
    if (oud.get('datum') == vandaag.isoformat() and oud.get('deal', {}).get('prijs_gecontroleerd')
            and not toegestaan(oud['deal'], eerder)):
        # Silke 18-12 ("graag vandaag al aanpassen"): past de deal van vandaag niet meer bij de regels
        # (uitgesloten land of land in pauze), dan kiezen we vandaag opnieuw
        print(f"Deal van vandaag past niet meer bij de regels: {oud['deal']['titel']} ({oud['deal']['land']})")
        oud = dict(oud, datum=None)
    if oud.get('datum') == vandaag.isoformat() and oud.get('deal', {}).get('prijs_gecontroleerd'):
        print(f"Deal van de dag stond al: {oud['deal']['titel']}")
        # alleen als er extra deals ontbreken, zoeken we ze erbij
        extra = [e for e in oud.get('extra') or [] if e.get('deal', {}).get('prijs_gecontroleerd')]
        if not all(toegestaan(e['deal'], eerder) for e in extra):
            # een extra deal past niet meer bij de regels: die eruit; de rest blijft op zijn plek
            extra = [e for e in extra if toegestaan(e['deal'], eerder)]
            wis_beelden(vandaag, (2, 3))
        if len(extra) < AANTAL - 1:
            al = [oud['deal']] + [e['deal'] for e in extra]
            gekozen, logboek = kies_gecontroleerd(rangorde(deals, vandaag, geschiedenis[1:]),
                                                  AANTAL - 1 - len(extra), al)
            extra += extra_deals(gekozen)
            if gekozen:  # de -2/-3 beelden horen nu misschien bij een andere deal
                wis_beelden(vandaag, (2, 3))
            if logboek:
                schrijf_prijscheck(vandaag, [(d, None) for d in al] + gekozen, logboek)
        oud['extra'] = extra
        if geschiedenis:
            geschiedenis[0]['extra'] = [{'sleutel': sleutel(e['deal']['titel']), 'land': e['deal']['land'],
                                         'plaats': e['deal'].get('plaats')}
                                        for e in extra]
        zet_eigen_foto(oud)
        with open(pad_uit, 'w', encoding='utf-8') as fh:
            json.dump(oud, fh, ensure_ascii=False, indent=1)
        archiveer(oud)
        return
    if geschiedenis and geschiedenis[0].get('datum') == vandaag.isoformat():
        geschiedenis = geschiedenis[1:]  # keuze van vandaag opnieuw maken (deal was uit de feed verdwenen)

    gekozen, logboek = kies_gecontroleerd(rangorde(deals, vandaag, geschiedenis))
    schrijf_prijscheck(vandaag, gekozen, logboek)
    if not gekozen:
        print('Geen deal gevonden waarvan de prijs op de site van de aanbieder klopt; '
              'deal-van-de-dag.json blijft zoals hij was.', file=sys.stderr)
        return
    deal, vergelijking = gekozen[0]
    deal = dict(deal, land=land_van(deal), verzorging=deal.get('verzorging') or '')
    extra = extra_deals(gekozen[1:])
    uit = {
        'datum': vandaag.isoformat(),
        'datum_tekst': f'{DAGNAMEN[vandaag.weekday()]} {vandaag.day} {MAANDEN[vandaag.month - 1]}',
        'bijgewerkt': datetime.now(timezone.utc).isoformat(timespec='minutes'),
        'deal': deal,
        'teksten': teksten(deal, vergelijking, vandaag.toordinal(), len(deals)),
        'extra': extra,
        'geschiedenis': ([{'datum': vandaag.isoformat(), 'titel': deal['titel'], 'land': deal['land'],
                           'sleutel': sleutel(deal['titel']), 'vz': vz_groep(deal), 'plaats': deal.get('plaats'), 'prijs': deal['prijs'], 'link': deal['link'],
                           'extra': [{'sleutel': sleutel(e['deal']['titel']), 'land': e['deal']['land'],
                                         'plaats': e['deal'].get('plaats')} for e in extra]}]
                         + geschiedenis)[:60],
    }
    zet_eigen_foto(uit)
    with open(pad_uit, 'w', encoding='utf-8') as fh:
        json.dump(uit, fh, ensure_ascii=False, indent=1)
    archiveer(uit)
    # nieuwe deals gekozen: story, reel en Facebook-posts van vandaag opnieuw laten maken
    wis_beelden(vandaag, (1, 2, 3))
    print(f"Deal van de dag: {deal['titel']} ({deal['land']}) {euro(deal['prijs'])} bij {deal['aanbieder']}")
    for e in extra:
        print(f"Extra deal: {e['deal']['titel']} ({e['deal']['land']}) {euro(e['deal']['prijs'])} bij {e['deal']['aanbieder']}")


if __name__ == '__main__':
    main()
