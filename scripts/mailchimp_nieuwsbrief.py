"""Zet de nieuwsbrief van vandaag als concept klaar in Mailchimp. Silke keurt hem goed en plant hem zelf in.

Werkt via de Mailchimp Marketing API, dus zonder RSS-automation. Nodig: het GitHub-secret MAILCHIMP_KEY
(Mailchimp > profiel > Extras > API keys > Create A Key). De lijst en het datacenter staan hieronder;
die komen uit het aanmeldformulier op de site (…us21.list-manage.com/subscribe/post?u=…&id=6508f1d3de).

Afzendernaam is altijd "Vakantiedeals voor jou"; het e-mailadres komt uit de standaardinstellingen van de lijst.
"""
import base64
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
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
    """Maakt de campagne als concept en stuurt een testmail. Geeft (campagne-id, status) terug."""
    lijst = _api('GET', f'/lists/{LIJST}?fields=name,campaign_defaults')
    std = lijst.get('campaign_defaults') or {}
    campagne = _api('POST', '/campaigns', {
        'type': 'regular',
        'recipients': {'list_id': LIJST},
        'settings': {
            'subject_line': onderwerp[:150],
            'preview_text': voorvertoning[:150],
            'title': f"Nieuwsbrief {editie['naam']} {vandaag.isoformat()}" + (' (nieuwe versie)' if os.environ.get('NIEUWSBRIEF_OPNIEUW') == '1' else ''),
            'from_name': 'Vakantiedeals voor jou',  # Silke: afzender altijd deze naam
            'reply_to': std.get('from_email'),
            'auto_footer': False,
        },
        'tracking': {'opens': True, 'html_clicks': True, 'text_clicks': True},
    })
    cid = campagne['id']
    _api('PUT', f'/campaigns/{cid}/content', {'html': volledige_html(body)})
    # Silke keurt elke nieuwsbrief zelf goed: we plannen niets in, maar zetten hem als concept klaar
    # en sturen een testmail naar het afzenderadres van de lijst.
    try:
        if std.get('from_email'):
            _api('POST', f'/campaigns/{cid}/actions/test', {'test_emails': [std['from_email']], 'send_type': 'html'})
            return cid, 'als concept klaargezet, testmail verstuurd naar het afzenderadres'
    except MailchimpFout as fout:
        print(f'Testmail lukte niet: {fout}')
    return cid, 'als concept klaargezet'
