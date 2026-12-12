"""Maakt drie keer per week de nieuwsbrief uit de deals en zet die in een RSS-feed, die Mailchimp automatisch verstuurt.

Schema (onderzocht in december 2026, zie README):
  dinsdag 08:00  Deals van de week       deal van de dag + de beste zon- en all-inclusive-deals
  vrijdag 07:00  Last minute             vertrek binnen 4 weken, net voor het weekend (dan wordt het meest geboekt)
  zondag  19:30  Plan je volgende reis   verre reizen en vroegboekdeals, voor de zondagavond op de bank

Het script draait elke ochtend in de workflow. Op dinsdag, vrijdag en zondag maakt het de editie van die dag:
- docs/nieuwsbrief/<datum>.html         de nieuwsbrief als losse pagina (ook "bekijk in je browser")
- docs/nieuwsbrief/<editie>.xml         RSS-feed per editie (dinsdag.xml, vrijdag.xml, zondag.xml) voor Mailchimp
- docs/nieuwsbrief/archief.json         welke edities er zijn gemaakt en welke hotels erin stonden
Op andere dagen doet het niets. Mailchimp kijkt op het ingestelde tijdstip in de feed en verstuurt alleen
als er een nieuwe editie in staat.

Prijsregel: er komt alleen een deal in de nieuwsbrief als de prijs ook echt op de site van de aanbieder staat
(scripts/prijscheck.py), net als bij de deal van de dag. We tonen dan de prijs die op die site staat.

Testen zonder browser:  PRIJSCHECK=0 NIEUWSBRIEF_EDITIE=dinsdag python scripts/maak_nieuwsbrief.py
"""
import html
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
from zoneinfo import ZoneInfo

from deal_van_de_dag import DOCS, MAANDEN, PAGES, land_van, rangorde, sleutel
from prijscheck import Controleur

NL = ZoneInfo('Europe/Amsterdam')
MAP = os.path.join(DOCS, 'nieuwsbrief')
SITE = 'https://www.vakantiedealsvoorjou.nl'
AANTAL = 6                      # deals per nieuwsbrief (naast de deal van de dag op dinsdag)
MAX_CONTROLES = int(os.environ.get('NIEUWSBRIEF_CONTROLES', '30'))
# Bij deze aanbieders staat er geen datum in de link, dus ziet de bezoeker een andere prijs: niet proberen.
GEEN_DATUM = {'Prijsvrij', 'D-reizen', 'Reisknaller'}

BLAUW, DONKER, GEEL, LICHT = '#0a7ea4', '#0b3a5b', '#ffb703', '#f1f6f9'
FONT = "Nunito,'Segoe UI',Helvetica,Arial,sans-serif"


def in_dagen(d, vandaag):
    if not d.get('vertrek'):
        return None
    return (date.fromisoformat(d['vertrek'][:10]) - vandaag).days


# weekday(): maandag 0 ... zondag 6
EDITIES = {
    1: {
        'naam': 'dinsdag', 'kop': 'Deals van de week', 'tijd': '08:00',
        'intro': 'Dit zijn de scherpste vakantiedeals van deze week. Alle prijzen hebben we vanochtend nagekeken '
                 'op de site van de reisorganisatie.',
        'onderwerp': 'De beste vakantiedeals van deze week ☀️ vanaf {prijs}',
        'filter': lambda d, v: True,
    },
    4: {
        'naam': 'vrijdag', 'kop': 'Last minute: snel weg', 'tijd': '07:00',
        'intro': 'Zin om snel weg te gaan? Deze reizen vertrekken binnen vier weken. Prijs vanochtend gecheckt, '
                 'maar last minutes zijn vaak snel weg.',
        'onderwerp': 'Last minute: binnen 4 weken in de zon, vanaf {prijs}',
        'filter': lambda d, v: (in_dagen(d, v) or 999) <= 28,
    },
    6: {
        'naam': 'zondag', 'kop': 'Plan je volgende vakantie', 'tijd': '19:30',
        'intro': 'Lekker wegdromen op de bank? Deze verre reizen en vroegboekdeals zijn nu extra voordelig. '
                 'Vroeg boeken is vaak goedkoper, en je hebt nog volop keus.',
        'onderwerp': 'Plan je volgende vakantie: verre reizen en vroegboekdeals vanaf {prijs}',
        'filter': lambda d, v: 'verrereizen' in (d.get('themas') or []) or (in_dagen(d, v) or 0) >= 60,
    },
}


def euro(n):
    return f'€{round(n):,}'.replace(',', '.')


def datum_kort(iso):
    j, m, dg = (int(x) for x in iso[:10].split('-'))
    jaar = f' {j}' if j != datetime.now(NL).year else ''
    return f'{dg} {MAANDEN[m - 1][:3]}{jaar}'


def e(t):
    return html.escape(str(t or ''), quote=True)


# ---------------------------------------------------------------- deals kiezen

def kandidaten(deals, vandaag, editie, uitsluiten):
    """Geschikte deals voor deze editie, beste eerst, met hooguit 2 per land en elk hotel één keer."""
    uit, per_land = [], {}
    for d, _ in rangorde(deals, vandaag, []):
        if d['aanbieder'] in GEEN_DATUM or not editie['filter'](d, vandaag):
            continue
        if sleutel(d['titel']) in uitsluiten:
            continue
        land = land_van(d)
        if per_land.get(land, 0) >= 2:
            continue
        per_land[land] = per_land.get(land, 0) + 1
        uit.append(d)
    return uit


def gecontroleerd(lijst, aantal):
    """De eerste `aantal` deals waarvan de prijs op de site van de aanbieder klopt (met die prijs en de hoofdfoto)."""
    gekozen, logboek = [], []
    if os.environ.get('PRIJSCHECK') == '0':  # alleen lokaal testen
        return lijst[:aantal], logboek
    with Controleur() as c:
        for d in lijst[:MAX_CONTROLES]:
            r = c.controleer(d)
            logboek.append(dict(r, titel=d['titel'], aanbieder=d['aanbieder'], feedprijs=d['prijs']))
            print('Prijscheck nieuwsbrief:', json.dumps(logboek[-1], ensure_ascii=False), flush=True)
            if r['status'] != 'ok':
                continue
            d = dict(d, prijs=r['prijs_op_site'])
            if r.get('foto_site'):
                d['foto'] = r['foto_site']
            gekozen.append(d)
            if len(gekozen) >= aantal:
                break
    return gekozen, logboek


# ---------------------------------------------------------------- html

def details(d):
    delen = []
    if d.get('dagen'):
        delen.append(f"{d['dagen']} dagen")
    if d.get('verzorging'):
        delen.append(d['verzorging'].capitalize())
    if d.get('vertrek'):
        delen.append(f"vertrek {datum_kort(d['vertrek'])}")
    if d.get('vlucht'):
        delen.append(f"incl. vlucht{' vanaf ' + d['luchthaven'] if d.get('luchthaven') else ''}")
    return ' · '.join(delen)


def knop(tekst, url, kleur=GEEL, tekstkleur=DONKER):
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>'
            f'<td style="border-radius:10px;background:{kleur};">'
            f'<a href="{e(url)}" target="_blank" style="display:inline-block;padding:12px 22px;font-family:{FONT};'
            f'font-size:16px;font-weight:800;color:{tekstkleur};text-decoration:none;border-radius:10px;">{e(tekst)}</a>'
            f'</td></tr></table>')


def kaart(d, label=None, link=None):
    sterren = '★' * int(d.get('sterren') or 0)
    plek = ', '.join(x for x in (d.get('plaats'), land_van(d)) if x)
    oud = (f'<span style="color:#6b8191;text-decoration:line-through;font-size:15px;">{euro(d["oud"])}</span>&nbsp; '
           if d.get('oud') and d['oud'] > d['prijs'] else '')
    label_html = (f'<div style="display:inline-block;background:{GEEL};color:{DONKER};font-weight:900;font-size:13px;'
                  f'padding:5px 10px;border-radius:999px;margin-bottom:8px;">{e(label)}</div><br>' if label else '')
    return f'''
<tr><td style="padding:0 24px 24px;">
 <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#ffffff;border-radius:16px;overflow:hidden;border:1px solid #dde8ef;">
  <tr><td><a href="{e(link or d['link'])}" target="_blank"><img src="{e(d['foto'])}" width="550" alt="{e(d['titel'])}" style="display:block;width:100%;max-width:550px;height:auto;border:0;"></a></td></tr>
  <tr><td style="padding:16px 18px 18px;font-family:{FONT};color:{DONKER};">
   {label_html}<div style="font-size:20px;font-weight:900;line-height:1.25;">{e(d['titel'])} <span style="color:{GEEL};font-size:16px;">{sterren}</span></div>
   <div style="font-size:15px;color:#3d5566;margin-top:4px;">{e(plek)}</div>
   <div style="font-size:14px;color:#6b8191;margin-top:6px;">{e(details(d))}</div>
   <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-top:14px;"><tr>
    <td style="font-family:{FONT};color:{DONKER};vertical-align:middle;">{oud}<span style="font-size:13px;">v.a.</span> <span style="font-size:26px;font-weight:900;">{euro(d['prijs'])}</span> <span style="font-size:13px;">p.p.</span><br><span style="font-size:12px;color:#6b8191;">bij {e(d['aanbieder'])}</span></td>
    <td align="right" style="vertical-align:middle;">{knop('Bekijk deal', link or d['link'])}</td>
   </tr></table>
  </td></tr>
 </table>
</td></tr>'''


def inhoud(editie, vandaag, deals, dvdd=None):
    """De nieuwsbrief zelf (zonder afmeldlink: die zet Mailchimp eronder via de template)."""
    goedkoopst = min([d['prijs'] for d in deals] + ([dvdd['prijs']] if dvdd else []))
    voorvertoning = f"{editie['kop']}: {len(deals) + (1 if dvdd else 0)} deals, vanaf {euro(goedkoopst)} p.p."
    datum = f'{vandaag.day} {MAANDEN[vandaag.month - 1]} {vandaag.year}'
    webversie = f'{PAGES}nieuwsbrief/{vandaag.isoformat()}.html'
    rijen = []
    if dvdd:
        rijen.append(kaart(dvdd, 'Deal van de dag', f"{SITE}/deal-van-de-dag?datum={vandaag.isoformat()}"))
    rijen += [kaart(d) for d in deals]
    return f'''<div style="display:none;max-height:0;overflow:hidden;opacity:0;">{e(voorvertoning)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{LICHT};">
<tr><td align="center" style="padding:16px 8px;">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px;background:{LICHT};">
 <tr><td style="padding:0 24px 10px;font-family:{FONT};font-size:12px;color:#6b8191;text-align:right;"><a href="{e(webversie)}" style="color:#6b8191;">Bekijk in je browser</a></td></tr>
 <tr><td style="background:{DONKER};background-image:linear-gradient(135deg,{BLAUW},{DONKER});border-radius:20px 20px 0 0;padding:26px 24px 22px;text-align:center;">
  <a href="{SITE}" target="_blank"><img src="{PAGES}img/logo-wit.png" width="220" alt="Vakantiedeals voor jou" style="display:inline-block;width:220px;max-width:70%;height:auto;border:0;"></a>
 </td></tr>
 <tr><td style="background:#ffffff;padding:24px 24px 20px;font-family:{FONT};color:{DONKER};border-radius:0 0 20px 20px;">
  <div style="font-size:13px;font-weight:800;color:{BLAUW};text-transform:uppercase;letter-spacing:.5px;">{e(datum)}</div>
  <h1 style="margin:4px 0 8px;font-family:{FONT};font-size:28px;line-height:1.2;font-weight:900;color:{DONKER};">{e(editie['kop'])}</h1>
  <p style="margin:0;font-size:16px;line-height:1.5;color:#3d5566;">{e(editie['intro'])}</p>
 </td></tr>
 <tr><td style="height:20px;line-height:20px;font-size:0;">&nbsp;</td></tr>
 {''.join(rijen)}
 <tr><td align="center" style="padding:4px 24px 24px;font-family:{FONT};color:{DONKER};">
  <p style="margin:0 0 12px;font-size:16px;font-weight:800;">Nog niet gevonden wat je zoekt?</p>
  {knop('Bekijk alle deals', SITE, BLAUW, '#ffffff')}
  <p style="margin:18px 0 0;font-size:12px;line-height:1.5;color:#6b8191;">Prijzen zijn per persoon en nagekeken op {e(datum)} bij de reisorganisatie. Prijzen en beschikbaarheid kunnen daarna veranderen. Via de links in deze mail kunnen wij een kleine vergoeding krijgen; jij betaalt daar niets extra voor.</p>
 </td></tr>
</table>
</td></tr></table>'''


def pagina(titel, body):
    return (f'<!DOCTYPE html><html lang="nl"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1"><title>{e(titel)}</title></head>'
            f'<body style="margin:0;padding:0;background:{LICHT};">{body}</body></html>')


# ---------------------------------------------------------------- rss

def rss(naam, items):
    kanaal = {'dinsdag': 'dinsdag 08:00', 'vrijdag': 'vrijdag 07:00', 'zondag': 'zondag 19:30'}[naam]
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

def main():
    nu = datetime.now(NL)
    vandaag = nu.date()
    forceer = os.environ.get('NIEUWSBRIEF_EDITIE')
    if forceer:
        editie = next(v for v in EDITIES.values() if v['naam'] == forceer)
    elif vandaag.weekday() in EDITIES:
        editie = EDITIES[vandaag.weekday()]
    else:
        print('Vandaag geen nieuwsbrief (alleen dinsdag, vrijdag en zondag).')
        return
    os.makedirs(MAP, exist_ok=True)
    pad_archief = os.path.join(MAP, 'archief.json')
    archief = json.load(open(pad_archief, encoding='utf-8')) if os.path.exists(pad_archief) else []
    if any(a['datum'] == vandaag.isoformat() and a['editie'] == editie['naam'] for a in archief) and not forceer:
        print('De nieuwsbrief van vandaag staat er al; Mailchimp heeft hem misschien al opgehaald, dus niet opnieuw.')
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
    lijst = kandidaten(deals, vandaag, editie, uitsluiten)
    gekozen, logboek = gecontroleerd(lijst, AANTAL)
    if len(gekozen) < 3 and not dvdd:
        print(f'Maar {len(gekozen)} deals met een kloppende prijs; geen nieuwsbrief vandaag (Mailchimp verstuurt dan niets).',
              file=sys.stderr)
        return

    goedkoopst = min([d['prijs'] for d in gekozen] + ([dvdd['prijs']] if dvdd else []))
    onderwerp = editie['onderwerp'].format(prijs=euro(goedkoopst))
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
    })
    archief = archief[:60]
    with open(pad_archief, 'w', encoding='utf-8') as fh:
        json.dump(archief, fh, ensure_ascii=False, indent=1)

    # feeds: per editie de laatste 4
    for naam in ('dinsdag', 'vrijdag', 'zondag'):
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
