"""Zet de Facebook-post van de deal van de dag automatisch op de Facebook-pagina (via de Meta Graph API).

Draait in de dagelijkse workflow direct na maak_facebook.py en gebruikt wat dat script maakt:
docs/deal-van-de-dag/facebook-<datum>.jpg + facebook-tekst.txt (en -2 / -3 voor de extra deals).

Instellingen (GitHub > Settings > Secrets and variables > Actions):
- secret   FACEBOOK_PAGE_ID     het ID van de Facebook-pagina
- secret   FACEBOOK_PAGE_TOKEN  een pagina-toegangscode die niet verloopt (zie FACEBOOK-INSTELLEN.md)
- variable FACEBOOK_MODUS       'inplannen' (standaard): de post staat ingepland en gaat op FACEBOOK_TIJDEN live,
                                tot die tijd kun je hem in Meta Business Suite bekijken, aanpassen of verwijderen.
                                'direct': de post gaat meteen live.
                                'uit': niets posten.
- variable FACEBOOK_TIJDEN      tijden (Nederlandse tijd) per deal, standaard '09:00,13:00,19:00'
- variable FACEBOOK_AANTAL      hoeveel van de deals van de dag gepost worden, standaard 1 (alleen de deal van de dag)

Elke post komt in docs/deal-van-de-dag/facebook-gepost.json, zodat dezelfde deal nooit twee keer gepost wordt
(ook niet als de workflow op een dag vaker draait). Blijft de deal van gisteren staan omdat de prijscheck faalde,
dan wordt er niets gepost.

Proefdraaien zonder iets te posten: python scripts/post_facebook.py --proef
"""
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from zoneinfo import ZoneInfo

from maak_story import DOCS, MAP, achtervoegsel, varianten

API = 'https://graph.facebook.com/v25.0'
NL = ZoneInfo('Europe/Amsterdam')
LOG = os.path.join(MAP, 'facebook-gepost.json')


def instelling(naam, standaard):
    return (os.environ.get(naam) or '').strip() or standaard


def multipart(velden, bestand):
    grens = uuid.uuid4().hex
    delen = []
    for k, v in velden.items():
        delen.append(f'--{grens}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode('utf-8'))
    with open(bestand, 'rb') as fh:
        data = fh.read()
    delen.append(f'--{grens}\r\nContent-Disposition: form-data; name="source"; filename="{os.path.basename(bestand)}"'
                 f'\r\nContent-Type: image/jpeg\r\n\r\n'.encode('utf-8') + data + b'\r\n')
    delen.append(f'--{grens}--\r\n'.encode('utf-8'))
    return b''.join(delen), f'multipart/form-data; boundary={grens}'


def post_foto(pagina, token, foto, tekst, moment):
    velden = {'caption': tekst, 'access_token': token}
    if moment:
        velden.update(published='false', scheduled_publish_time=str(int(moment.timestamp())))
    body, soort = multipart(velden, foto)
    req = urllib.request.Request(f'{API}/{pagina}/photos', data=body, headers={'Content-Type': soort})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            fout = json.load(e).get('error', {})
            uitleg = f'{fout.get("message")} (code {fout.get("code")})'
        except Exception:
            uitleg = str(e)
        raise RuntimeError(uitleg) from None


def tijdstip(vandaag, tijd, nu):
    uur, minuut = (int(x) for x in tijd.split(':'))
    moment = dt.datetime.combine(vandaag, dt.time(uur, minuut), NL)
    # Facebook wil minstens 10 minuten vooruit; is de tijd al voorbij (handmatige run), dan over een kwartier
    return max(moment, nu + dt.timedelta(minutes=15))


def main():
    proef = '--proef' in sys.argv
    modus = instelling('FACEBOOK_MODUS', 'inplannen').lower()
    pagina, token = os.environ.get('FACEBOOK_PAGE_ID', '').strip(), os.environ.get('FACEBOOK_PAGE_TOKEN', '').strip()
    if modus == 'uit':
        print('Facebook posten staat uit (FACEBOOK_MODUS=uit).')
        return 0
    if not proef and not (pagina and token):
        print('Geen FACEBOOK_PAGE_ID / FACEBOOK_PAGE_TOKEN ingesteld: Facebook-post wordt niet geplaatst.')
        return 0

    j = json.load(open(os.path.join(DOCS, 'deal-van-de-dag.json'), encoding='utf-8'))
    nu = dt.datetime.now(NL)
    if j['datum'] != nu.date().isoformat():
        print(f'De deal van de dag is van {j["datum"]}, niet van vandaag: niets gepost.')
        return 0

    log = json.load(open(LOG, encoding='utf-8')) if os.path.exists(LOG) else {}
    vandaag = log.setdefault(j['datum'], {})
    tijden = [t.strip() for t in instelling('FACEBOOK_TIJDEN', '09:00,13:00,19:00').split(',') if t.strip()]
    aantal = int(instelling('FACEBOOK_AANTAL', '1'))
    fouten = 0
    for nr, jj in varianten(j)[:aantal]:
        if str(nr) in vandaag:
            print(f'Deal {nr} van {j["datum"]} staat al op Facebook.')
            continue
        n = achtervoegsel(nr)
        foto = os.path.join(MAP, f'facebook-{j["datum"]}{n}.jpg')
        tekstpad = os.path.join(MAP, f'facebook-tekst{n}.txt')
        if not (os.path.exists(foto) and os.path.exists(tekstpad)):
            print(f'Facebook-post {nr} ontbreekt ({foto}), overgeslagen.')
            continue
        tekst = open(tekstpad, encoding='utf-8').read().strip()
        moment = tijdstip(nu.date(), tijden[min(nr, len(tijden)) - 1], nu) if modus != 'direct' else None
        wanneer = f'ingepland voor {moment:%d-%m %H:%M}' if moment else 'direct live'
        if proef:
            print(f'[proef] deal {nr}: {os.path.basename(foto)}, {wanneer}\n{tekst}\n')
            continue
        try:
            antwoord = post_foto(pagina, token, foto, tekst, moment)
        except Exception as e:
            print(f'::error::Facebook-post {nr} mislukt: {e}')
            fouten += 1
            continue
        vandaag[str(nr)] = {'id': antwoord.get('post_id') or antwoord.get('id'), 'modus': modus,
                            'live': (moment or nu).isoformat(timespec='minutes')}
        print(f'Facebook-post {nr} geplaatst, {wanneer}: {antwoord}')

    if not proef:
        # alleen de laatste 60 dagen bewaren
        log = {d: v for d, v in sorted(log.items(), reverse=True)[:60] if v}
        with open(LOG, 'w', encoding='utf-8') as fh:
            json.dump(log, fh, ensure_ascii=False, indent=1)
    return 1 if fouten else 0


if __name__ == '__main__':
    sys.exit(main())
