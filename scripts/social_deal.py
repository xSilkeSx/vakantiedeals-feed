"""Kiest elke dag een extra deal om te delen op TikTok (en andere socials): de "social deal".

Draait in de dagelijkse workflow na deal_van_de_dag.py. Hoe het werkt:
- Dezelfde rangorde als de deal van de dag (beste prijs-kwaliteit, weer, afwisseling), maar het is een vierde,
  andere deal: niet een van de 3 deals van de dag, uit een ander land dan die 3, en een hotel dat de afgelopen
  30 dagen niet als social deal (of als deal van de dag) voorbijkwam.
- Ook deze deal moet door de prijscontrole op de site van de aanbieder (scripts/prijscheck.py). Lukt dat bij
  geen enkele, dan blijft de social deal van gisteren staan.
- Draait het script vaker op één dag, dan blijft de social deal van die dag staan (zolang hij in de feed staat).

Schrijft:
- docs/social-deal.json                     de social deal van vandaag (+ geschiedenis van 60 dagen)
- docs/social-deal/<datum>.json             elke dag blijft voor altijd online
- docs/social-deal/archief.json             lijst van alle dagen
- docs/social-deal/tiktok.jpg               TikTok-foto van vandaag (1080x1920), ook als tiktok-<datum>.jpg
- docs/social-deal/tiktok-tekst.txt         TikTok-tekst met hashtags, ook als tiktok-tekst-<datum>.txt

De pagina is https://www.vakantiedealsvoorjou.nl/gezien-op-de-socials (altijd de deal van vandaag) en elke dag
heeft een eigen pagina: /gezien-op-de-socials?datum=JJJJ-MM-DD.
"""
import glob
import json
import os
import re
import sys
from datetime import datetime, timezone

from deal_van_de_dag import (DAGNAMEN, MAANDEN, NL, datum_nl, euro, kies_gecontroleerd, land_van, rangorde,
                             sleutel, teksten, vz_groep)

HIER = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HIER, '..', 'docs')
MAP = os.path.join(DOCS, 'social-deal')
PAD = os.path.join(DOCS, 'social-deal.json')
SITE = 'https://www.vakantiedealsvoorjou.nl/gezien-op-de-socials'
BEWAAR_BEELDEN = 14  # zoveel dagen TikTok-foto's en -teksten bewaren we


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


def tiktok_tekst(j):
    """Korte TikTok-tekst. Links zijn op TikTok niet klikbaar, dus: link in bio of 'comment LINK'."""
    d = j['deal']
    plaats = (d.get('plaats') or d['land']).strip()
    naam = (d.get('hotel') or d['titel']).strip()
    v = (d.get('verzorging') or '').strip()
    s = int(d.get('sterren') or 0)
    regels = [f'☀️ {d["dagen"]} dagen {plaats} {"vanaf" if d.get("vanaf") else "voor"} {euro(d["prijs"])} p.p.!', '',
              f'🏨 {naam}' + (f' ({s} sterren)' if s else '') + (' ✨ Luxe!' if s >= 5 else '')]
    if d.get('vlucht'):
        regels.append('✈️ Inclusief vluchten' + (f' vanaf {d["luchthaven"]}' if d.get('luchthaven') else ''))
    if v:
        regels.append(f'🍽️ {v[0].upper() + v[1:]}')
    if d.get('vertrek'):
        regels.append(f'📅 Vertrek {datum_nl(d["vertrek"])}')
    elif d.get('vanaf'):
        regels.append('📅 Kies zelf je vertrekdatum')
    land = hashtag(d['land'])
    pl = hashtag(plaats)
    tags = ['#vakantiedeal', '#goedkopevakantie', f'#{land}'] + ([f'#{pl}'] if pl and pl != land else []) + \
           ['#vakantie', '#reizen', '#fyp']
    regels += ['', '🔗 Link in bio: kijk bij "Gezien op de socials"', '💬 Of comment LINK & wij sturen de link!', '',
               ' '.join(tags)]
    return '\n'.join(regels) + '\n'


def maak_beelden(j, opnieuw=False):
    """TikTok-foto (zelfde stijl als de Instagram story) + tekst. Bestaat die van vandaag al, dan niet opnieuw."""
    os.makedirs(MAP, exist_ok=True)
    pad_dag = os.path.join(MAP, f'tiktok-{j["datum"]}.jpg')
    tekst = tiktok_tekst(j)
    for naam in (f'tiktok-tekst-{j["datum"]}.txt', 'tiktok-tekst.txt'):
        with open(os.path.join(MAP, naam), 'w', encoding='utf-8') as fh:
            fh.write(tekst)
    if os.path.exists(pad_dag) and not opnieuw:
        print('TikTok-foto van vandaag bestaat al.')
    else:
        try:
            from maak_tiktok import maak
        except ImportError as e:  # Pillow ontbreekt (alleen lokaal)
            print(f'TikTok-foto niet gemaakt: {e}', file=sys.stderr)
            return
        img = maak(j)
        for pad in (pad_dag, os.path.join(MAP, 'tiktok.jpg')):
            img.save(pad, 'JPEG', quality=88, optimize=True, progressive=True)
        print(f'TikTok-foto gemaakt: {pad_dag}')
    # oude foto's en teksten opruimen (de json van elke dag blijft wel bewaard)
    for soort in ('tiktok-*.jpg', 'tiktok-tekst-*.txt'):
        bestanden = sorted(p for p in glob.glob(os.path.join(MAP, soort))
                           if re.search(r'\d{4}-\d{2}-\d{2}\.', os.path.basename(p)))
        for p in bestanden[:-BEWAAR_BEELDEN]:
            os.remove(p)


def main():
    vandaag = datetime.now(NL).date()
    deals = json.load(open(os.path.join(DOCS, 'deals.json'), encoding='utf-8'))['deals']
    dvdd = lees(os.path.join(DOCS, 'deal-van-de-dag.json'))
    oud = lees(PAD)
    links = {d['link'] for d in deals}

    if (oud.get('datum') == vandaag.isoformat() and oud.get('deal', {}).get('link') in links
            and oud['deal'].get('prijs_gecontroleerd')):
        print(f"Social deal stond al: {oud['deal']['titel']}")
        archiveer(oud)
        maak_beelden(oud, os.environ.get('OPNIEUW') == '1')
        return

    social_geschiedenis = [g for g in oud.get('geschiedenis') or [] if g.get('datum') != vandaag.isoformat()]
    al = deals_van_vandaag(dvdd, vandaag)
    # de deals van vandaag zelf horen niet in de geschiedenis (anders tellen ze dubbel als 'recent land')
    geschiedenis = [g for g in samen_geschiedenis(dvdd, {'geschiedenis': social_geschiedenis})
                    if g.get('datum') != vandaag.isoformat()]
    gekozen, logboek = kies_gecontroleerd(rangorde(deals, vandaag, geschiedenis), 1, al)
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
    t = teksten(deal, vergelijking)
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
    maak_beelden(uit, opnieuw=True)
    print(f"Social deal: {deal['titel']} ({deal['land']}) {euro(deal['prijs'])} bij {deal['aanbieder']} -> {link(uit)}")


if __name__ == '__main__':
    main()
