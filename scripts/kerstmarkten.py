"""Kiest elke ochtend de deals voor de kerstmarktenpagina (Silke 17-12: "een speciale pagina voor kerstmarkten").

Zelfde selectie als de kerstmarkt special van de nieuwsbrief (maak_nieuwsbrief.kandidaten_special):
- de kerstmarktreizen van Favotrip (met Silke's ref-link)
- hotels uit de feeds in steden met een bekende kerstmarkt (KERSTSTEDEN), aankomst uiterlijk 24 december
  of zonder vaste datum
Net als bij de deal van de dag en de nieuwsbrief komt een deal alleen op de pagina als de prijs op de site van de
aanbieder klopt (scripts/prijscheck.py). Dan tonen we de prijs en de hoofdfoto van die site.

Uitkomst: docs/kerstmarkten.json in hetzelfde formaat als deals.json, zodat deals-blok.js hem kan tonen
(blok/kerstmarkten-pagina.html, met data-bron=".../kerstmarkten.json").
Buiten het seizoen (15 november t/m 23 december) is de lijst leeg; de pagina laat dan een korte melding zien.

Testen zonder browser:  PRIJSCHECK=0 python scripts/kerstmarkten.py
"""
import json
import os
import sys
from datetime import date, datetime

os.environ.setdefault('NIEUWSBRIEF_CONTROLES', '45')  # voor deze pagina mogen er meer controles zijn

import maak_nieuwsbrief as nb
from deal_van_de_dag import DOCS

UIT = os.path.join(DOCS, 'kerstmarkten.json')
AANTAL = 24
VELDEN = ('titel', 'hotel', 'plaats', 'land', 'prijs', 'oud', 'korting', 'sterren', 'dagen', 'vertrek', 'verzorging',
          'vlucht', 'luchthaven', 'foto', 'link', 'aanbieder')


def seizoen(vandaag):
    return date(vandaag.year, 11, 15) <= vandaag <= date(vandaag.year, 12, 23)


def naar_kaart(d):
    k = {v: d.get(v) for v in VELDEN}
    k['themas'] = sorted(set(d.get('themas') or []) | {'kerstmarkt'})
    k['label'] = 'Kerstmarkt'
    if d.get('zonder_pp'):
        k['eenheid'] = ''  # hotel zonder vlucht: de feedprijs is niet altijd per persoon
    if d.get('vanaf'):
        k['vertrek'] = None  # datum kies je zelf bij de aanbieder
    return k


def main():
    vandaag = datetime.now(nb.NL).date()
    tot = f'{vandaag.year}-12-24'
    deals = []
    if seizoen(vandaag):
        with open(os.path.join(DOCS, 'deals.json'), encoding='utf-8') as f:
            feed = json.load(f)['deals']
        editie = {'naam': 'kerstmarkten', 'special': 'kerstmarkt', 'tot': tot, 'filter': lambda d, v: True}
        lijst = nb.kandidaten_special(feed, vandaag, editie, set())
        print(f'{len(lijst)} kerstmarktkandidaten', flush=True)
        nb.MAX_PER_AANBIEDER = 8  # afwisseling, maar een pagina mag meer deals per aanbieder hebben dan de mail
        gekozen, _ = nb.gecontroleerd(lijst, AANTAL, editie, vandaag)
        deals = [naar_kaart(d) for d in gekozen]

        # Klopt vandaag (bijna) niets, bijvoorbeeld omdat sites niet laadden? Dan blijven de deals van gisteren staan,
        # zolang hun aankomstdatum nog niet voorbij is.
        if len(deals) < 3 and os.path.exists(UIT):
            with open(UIT, encoding='utf-8') as f:
                oud = json.load(f).get('deals') or []
            oud = [d for d in oud if not d.get('vertrek') or vandaag.isoformat() < d['vertrek'][:10] <= tot]
            if len(oud) > len(deals):
                print(f'Maar {len(deals)} prijzen klopten; de {len(oud)} deals van gisteren blijven staan.', flush=True)
                deals = oud
    else:
        print('Geen kerstmarktseizoen: lege lijst.', flush=True)

    with open(UIT, 'w', encoding='utf-8') as f:
        json.dump({'bijgewerkt': datetime.now(nb.NL).isoformat(timespec='seconds'), 'tot': tot,
                   'aantal': len(deals), 'deals': deals}, f, ensure_ascii=False, indent=1)
    print(f'{len(deals)} kerstmarktdeals in {UIT}')


if __name__ == '__main__':
    sys.exit(main())
