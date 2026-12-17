"""Maakt één overzicht van alle deals van de dag (3 per dag) en de TikTok-deal (social deal), met per deal naar
welke aanbieder en welke pagina op de site van die aanbieder de link leidt.

Draait in de dagelijkse workflow als laatste stap, en leest alleen wat er al is:
- docs/deal-van-de-dag/<datum>.json   (deal + 2 extra topdeals)
- docs/social-deal/<datum>.json        (de TikTok-deal)

Schrijft:
- docs/deal-overzicht.json   alle deals, nieuwste eerst, plus een telling per aanbieder
- docs/deal-overzicht.csv    hetzelfde als tabel, opent direct in Excel (puntkomma's, UTF-8)
De pagina docs/deal-overzicht.html laat het overzicht zien:
https://xsilkesx.github.io/vakantiedeals-feed/deal-overzicht.html
"""
import csv
import glob
import json
import os
import re
from collections import Counter
from datetime import datetime, timezone

from prijscheck import bestemming

HIER = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HIER, '..', 'docs')
SITE = 'https://www.vakantiedealsvoorjou.nl'
DATUM = re.compile(r'(\d{4}-\d{2}-\d{2})\.json$')


def lees(pad):
    try:
        return json.load(open(pad, encoding='utf-8'))
    except Exception:
        return {}


def dagbestanden(map_):
    for pad in sorted(glob.glob(os.path.join(DOCS, map_, '*.json'))):
        m = DATUM.search(pad)
        if m:
            yield m.group(1), lees(pad)


def regel(datum, soort, nr, deal, onze_link):
    return {
        'datum': datum,
        'soort': soort,
        'nr': nr,
        'hotel': (deal.get('hotel') or deal.get('titel') or '').strip(),
        'plaats': deal.get('plaats') or '',
        'land': deal.get('land') or '',
        'prijs': deal.get('prijs'),
        'dagen': deal.get('dagen'),
        'aanbieder': deal.get('aanbieder') or 'onbekend',
        'aanbieder_pagina': bestemming(deal.get('link')) or '',
        'affiliate_link': deal.get('link') or '',
        'onze_pagina': onze_link,
    }


def verzamel():
    deals = []
    for datum, d in dagbestanden('deal-van-de-dag'):
        topdeals = [d.get('deal')] + [e.get('deal') for e in d.get('extra') or []]
        for nr, deal in enumerate(topdeals, 1):
            if not deal:
                continue
            link = f'{SITE}/deal-van-de-dag?datum={datum}' + (f'#deal-{nr}' if nr > 1 else '')
            deals.append(regel(datum, 'Deal van de dag', nr, deal, link))
    for datum, d in dagbestanden('social-deal'):
        if d.get('deal'):
            deals.append(regel(datum, 'TikTok-deal', 1, d['deal'], f'{SITE}/gezien-op-de-socials?datum={datum}'))
    volgorde = {'Deal van de dag': 0, 'TikTok-deal': 1}
    deals.sort(key=lambda r: (r['datum'], -volgorde[r['soort']], -r['nr']), reverse=True)
    return deals


def main():
    deals = verzamel()
    per_aanbieder = Counter(r['aanbieder'] for r in deals)
    uit = {
        'bijgewerkt': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M+00:00'),
        'aantal': len(deals),
        'per_aanbieder': [{'aanbieder': a, 'aantal': n} for a, n in per_aanbieder.most_common()],
        'deals': deals,
    }
    with open(os.path.join(DOCS, 'deal-overzicht.json'), 'w', encoding='utf-8') as fh:
        json.dump(uit, fh, ensure_ascii=False, indent=1)
    kolommen = [('datum', 'Datum'), ('soort', 'Soort'), ('nr', 'Nr'), ('hotel', 'Hotel'), ('plaats', 'Plaats'),
                ('land', 'Land'), ('prijs', 'Prijs'), ('dagen', 'Dagen'), ('aanbieder', 'Aanbieder'),
                ('aanbieder_pagina', 'Pagina bij aanbieder'), ('onze_pagina', 'Onze pagina'),
                ('affiliate_link', 'Affiliate-link')]
    with open(os.path.join(DOCS, 'deal-overzicht.csv'), 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh, delimiter=';')
        w.writerow([k for _, k in kolommen])
        for r in deals:
            w.writerow([r[s] if r[s] is not None else '' for s, _ in kolommen])
    print(f'Deal-overzicht: {len(deals)} deals; ' + ', '.join(f'{a} {n}' for a, n in per_aanbieder.most_common()))


if __name__ == '__main__':
    main()
