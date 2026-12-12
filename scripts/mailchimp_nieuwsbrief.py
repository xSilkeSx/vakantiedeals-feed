"""Zet de nieuwsbrief van vandaag direct klaar in Mailchimp en plant hem in op de verzendtijd van de editie.

Werkt via de Mailchimp Marketing API, dus zonder RSS-automation. Nodig: het GitHub-secret MAILCHIMP_KEY
(Mailchimp > profiel > Extras > API keys > Create A Key). De lijst en het datacenter staan hieronder;
die komen uit het aanmeldformulier op de site (…us21.list-manage.com/subscribe/post?u=…&id=6508f1d3de).

De afzender (naam en e-mailadres) haalt het script uit de standaardinstellingen van de lijst in Mailchimp.
"""
import base64
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

LIJST = os.environ.get('MAILCHIMP_LIJST', '6508f1d3de')
NL = ZoneInfo('Europe/Amsterdam')
HIER = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HIER, '..', 'blok', 'nieuwsbrief-mailchimp-template.html')


class MailchimpFout(Exception):
    pass


def _api(methode, pad, data=None):
    sleutel = os.environ['MAILCHIMP_KEY'].strip()
    dc = sleutel.rsplit('-', 1)[-1] if '-' in sleutel else 'us21'
    req = urllib.request.Request(
        f'https://{dc}.api.mailchimp.com/3.0{pad}', method=methode,
        data=json.dumps(data).encode() if data is not None else None,
        headers={'Authorization': 'Basic ' + base64.b64encode(f'x:{sleutel}'.encode()).decode(),
                 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            tekst = r.read().decode() or '{}'
            return json.loads(tekst)
    except urllib.error.HTTPError as e:
        raise MailchimpFout(f'{methode} {pad}: {e.code} {e.read().decode()[:400]}') from None


def volledige_html(body):
    """De nieuwsbrief in de template met afmeldlink en adres (verplicht in Mailchimp)."""
    t = open(TEMPLATE, encoding='utf-8').read()
    begin, eind = t.index('*|RSSITEMS:'), t.index('*|END:RSSITEMS|*') + len('*|END:RSSITEMS|*')
    # persoonlijke begroeting met de voornaam uit het aanmeldformulier, anders de gewone begroeting
    body = body.replace('Hoi reiziger! 👋', '*|IF:FNAME|*Hoi *|FNAME|*! 👋*|ELSE:|*Hoi reiziger! 👋*|END:IF|*')
    return t[:begin] + body + t[eind:]


def verzendmoment(vandaag, tijd):
    """Vandaag om `tijd` (Nederlandse tijd) in UTC; Mailchimp wil hele kwartieren."""
    u, m = (int(x) for x in tijd.split(':'))
    nl = datetime(vandaag.year, vandaag.month, vandaag.day, u, m - m % 15, tzinfo=NL)
    return nl.astimezone(timezone.utc)


def inplannen(editie, vandaag, onderwerp, body, voorvertoning):
    """Maakt de campagne, zet de inhoud erin en plant hem in. Geeft (campagne-id, status) terug."""
    lijst = _api('GET', f'/lists/{LIJST}?fields=name,campaign_defaults')
    std = lijst.get('campaign_defaults') or {}
    campagne = _api('POST', '/campaigns', {
        'type': 'regular',
        'recipients': {'list_id': LIJST},
        'settings': {
            'subject_line': onderwerp[:150],
            'preview_text': voorvertoning[:150],
            'title': f"Nieuwsbrief {editie['naam']} {vandaag.isoformat()}",
            'from_name': std.get('from_name') or 'Vakantiedeals voor jou',
            'reply_to': std.get('from_email'),
            'auto_footer': False,
        },
        'tracking': {'opens': True, 'html_clicks': True, 'text_clicks': True},
    })
    cid = campagne['id']
    _api('PUT', f'/campaigns/{cid}/content', {'html': volledige_html(body)})
    moment = verzendmoment(vandaag, editie['tijd'])
    if moment - datetime.now(timezone.utc) < timedelta(minutes=20):
        return cid, 'klaargezet als concept (verzendtijd al voorbij, verstuur hem zelf)'
    _api('POST', f'/campaigns/{cid}/actions/schedule',
         {'schedule_time': moment.strftime('%Y-%m-%dT%H:%M:%S+00:00')})
    return cid, f"ingepland op {editie['naam']} {editie['tijd']}"
