"""Maakt de plakblokken voor de stad-, eiland- en streekpagina's (<naam>-pagina.html in deze map).
Staat bewust niet in scripts/: een wijziging daar start de hele dagelijkse update opnieuw (Facebook, nieuwsbrief).

Eén keer draaien na een wijziging in deze lijst: python blok/bestemmingen/maak_blokken.py
De kop is een h2, want de JouwWeb-pagina heeft zelf al een h1. Rijen zonder deals verdwijnen vanzelf.
"""
import os

UIT = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://www.vakantiedealsvoorjou.nl/bestemmingen/'

# naam: (bestandsnaam, voorzetsel, namen in de feeds, land, pad van de landpagina, soort)
PLEKKEN = {
    'Hurghada': ('hurghada', 'in', 'Hurghada', 'Egypte', 'afrika/egypte', 'zon'),
    'Marrakech': ('marrakech', 'in', 'Marrakech, Marrakesh', 'Marokko', 'afrika/marokko', 'zon'),
    'Corfu': ('corfu', 'op', 'Corfu', 'Griekenland', 'europa/griekenland', 'zon'),
    'Kefalonia': ('kefalonia', 'op', 'Kefalonia', 'Griekenland', 'europa/griekenland', 'zon'),
    'Kos': ('kos', 'op', 'Kos', 'Griekenland', 'europa/griekenland', 'zon'),
    'Kreta': ('kreta', 'op', 'Kreta', 'Griekenland', 'europa/griekenland', 'zon'),
    'Lesbos': ('lesbos', 'op', 'Lesbos', 'Griekenland', 'europa/griekenland', 'zon'),
    'Rhodos': ('rhodos', 'op', 'Rhodos', 'Griekenland', 'europa/griekenland', 'zon'),
    'Santorini': ('santorini', 'op', 'Santorini', 'Griekenland', 'europa/griekenland', 'zon'),
    'Zakynthos': ('zakynthos', 'op', 'Zakynthos', 'Griekenland', 'europa/griekenland', 'zon'),
    'Boedapest': ('boedapest', 'in', 'Boedapest, Budapest', 'Hongarije', 'europa/hongarije', 'stad'),
    'Milaan': ('milaan', 'in', 'Milaan', 'Italië', 'europa/italie', 'stad'),
    'Rimini': ('rimini', 'in', 'Rimini', 'Italië', 'europa/italie', 'zon'),
    'Rome': ('rome', 'in', 'Rome', 'Italië', 'europa/italie', 'stad'),
    'Sardinië': ('sardinie', 'op', 'Sardinië', 'Italië', 'europa/italie', 'zon'),
    'Venetië': ('venetie', 'in', 'Venetië', 'Italië', 'europa/italie', 'stad'),
    'Barcelona': ('barcelona', 'in', 'Barcelona', 'Spanje', 'europa/spanje', 'stad'),
    'Gran Canaria': ('gran-canaria', 'op', 'Gran Canaria', 'Spanje', 'europa/spanje', 'zon'),
    'Ibiza': ('ibiza', 'op', 'Ibiza', 'Spanje', 'europa/spanje', 'zon'),
    "L'Estartit": ('l-estartit', 'in', "L'Estartit, Estartit", 'Spanje', 'europa/spanje', 'zon'),
    'La Palma': ('la-palma', 'op', 'La Palma', 'Spanje', 'europa/spanje', 'zon'),
    'Lloret de Mar': ('lloret-de-mar', 'in', 'Lloret de Mar', 'Spanje', 'europa/spanje', 'zon'),
    'Mallorca': ('mallorca', 'op', 'Mallorca', 'Spanje', 'europa/spanje', 'zon'),
    'Pineda de Mar': ('pineda-de-mar', 'in', 'Pineda de Mar', 'Spanje', 'europa/spanje', 'zon'),
    'Salou': ('salou', 'in', 'Salou', 'Spanje', 'europa/spanje', 'zon'),
    'Sevilla': ('sevilla', 'in', 'Sevilla', 'Spanje', 'europa/spanje', 'stad'),
    'Tenerife': ('tenerife', 'op', 'Tenerife', 'Spanje', 'europa/spanje', 'zon'),
    'Valencia': ('valencia', 'in', 'Valencia', 'Spanje', 'europa/spanje', 'stad'),
    'Albanië': ('albanie', 'in', '', 'Albanië', 'europa', 'zon'),   # heel land: geen plaatsfilter
}
LANDEN = {'Italië': 'Italië, Italie'}   # sommige feeds schrijven het zonder trema of anders
CANARISCH = ('Gran Canaria', 'La Palma', 'Tenerife')   # staan soms onder land "Canarische Eilanden"

# zelfde blauwe kop en stijl als de landpagina's; docs/kop-foto.js legt er zelf de juiste foto achter
STIJL = '''<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Oxygen:wght@400;700&display=swap"><style>.vvj-maandkop{font-family:Oxygen,system-ui,sans-serif;max-width:1240px;margin:0 auto 28px;padding:36px 32px!important;border-radius:20px;background:radial-gradient(circle at 88% 20%,rgba(255,255,255,.35) 0 40px,rgba(255,255,255,.12) 41px 80px,transparent 81px),linear-gradient(135deg,#4caac9,#2b7f9c);color:#fff;box-sizing:border-box}.vvj-maandkop *{box-sizing:border-box}.vvj-maandkop .vvj-maandkop__titel{font-family:inherit!important;font-size:34px!important;line-height:1.1!important;font-weight:700!important;color:#fff!important;margin:0 0 8px!important;padding:0!important}.vvj-maandkop .vvj-maandkop__tekst{font-size:16px!important;line-height:1.5!important;color:#eaf6fa!important;margin:0 0 18px!important;padding:0!important;max-width:60ch}.vvj-maandkop .vvj-maandkop__links{display:flex!important;flex-wrap:wrap;gap:8px;margin:0!important;padding:0!important;list-style:none!important}.vvj-maandkop .vvj-maandkop__links li{margin:0!important;padding:0!important;list-style:none!important}.vvj-maandkop .vvj-maandkop__links li::before,.vvj-maandkop .vvj-maandkop__links li::marker{content:none!important;display:none!important}.vvj-maandkop .vvj-maandkop__links a{display:inline-flex!important;align-items:center;min-height:40px;padding:0 16px!important;border-radius:99px!important;background:#fff!important;color:#2b7f9c!important;font-size:15px!important;font-weight:700!important;text-decoration:none!important;border:0!important;box-shadow:none!important}.vvj-maandkop .vvj-maandkop__links a:hover{background:#eaf6fa!important}.vvj-maandsectie{max-width:1240px;margin:0 auto 36px;scroll-margin-top:90px}@media(max-width:640px){.vvj-maandkop{padding:24px 18px!important}.vvj-maandkop .vvj-maandkop__titel{font-size:26px!important}}.vvj-meer{max-width:1240px;margin:4px auto 0!important;padding:0!important;text-align:center;font-family:Oxygen,system-ui,sans-serif}.vvj-meer a{display:inline-flex!important;align-items:center;gap:8px;min-height:44px;padding:0 22px!important;border-radius:99px!important;background:#2b7f9c!important;color:#fff!important;font-size:16px!important;font-weight:700!important;text-decoration:none!important;border:0!important}.vvj-meer a:hover{background:#4caac9!important}</style>'''
VERBERG = ("<script>(function(){var t=0;function verberg(){document.querySelectorAll('.vvj-maandsectie').forEach(function(s){var l=s.querySelector('.vvj-deals__lijst');"
           "if(s.querySelector('.vvj-deals__leeg')||(l&&!l.hasAttribute('aria-busy')&&!l.querySelector('.vvj-kaart')))s.style.display='none'});"
           "if(++t<20)setTimeout(verberg,500)}setTimeout(verberg,500)})();</script>")


def rij(titel, aantal, land='', plaats='', thema=''):
    a = ''.join(f' data-{k}="{v}"' for k, v in (('land', land), ('plaats', plaats), ('thema', thema)) if v)
    return f'<div class="vvj-maandsectie"><div class="vvj-deals-plek"{a} data-aantal="{aantal}" data-titel="{titel}"></div></div>'


def blok(naam):
    _, vz, plaats, land, pad, soort = PLEKKEN[naam]
    landen = LANDEN.get(land, land) + (', Canarische Eilanden' if naam in CANARISCH else '')
    hier = f'{vz} {naam}'
    rijen = [rij(f'Deals {hier}', 12, landen, plaats)]
    themas = [('lastminute', f'Last minute naar {naam}')]
    if soort == 'stad':
        themas += [('stedentrip', f'Stedentrip {naam}'), ('luxe', f'Luxe hotels {hier}')]
    else:
        themas += [('allinclusive', f'All inclusive {hier}'), ('adultsonly', f'Adults only {hier}'), ('luxe', f'Luxe hotels {hier}')]
    rijen += [rij(t, 8, landen, plaats, th) for th, t in themas]
    if plaats:
        rijen.append(rij(f'Meer deals in {land}', 8, LANDEN.get(land, land)))
    meer = land if plaats else 'Europa'
    kop = (f'<section class="vvj-maandkop"><h2 class="vvj-maandkop__titel">{naam} deals</h2><p class="vvj-maandkop__tekst">De beste vakantiedeals naar {naam}. '
           f'Elke dag bijgewerkt.</p><ul class="vvj-maandkop__links"><li><a href="{SITE}{pad}" target="_top">← {meer}</a></li></ul></section>')
    return '\n'.join([
        f'<!-- Dealblok voor {naam}. Plak dit hele blok in een HTML-blok onder de tekst op {SITE}{pad}/{PLEKKEN[naam][0]}. Wordt elke dag vanzelf ververst. -->',
        STIJL + kop, *rijen,
        f'<p class="vvj-meer"><a href="{SITE}{pad}" target="_top">Bekijk alle deals in {meer} &rarr;</a></p>',
        '<script src="https://xsilkesx.github.io/vakantiedeals-feed/deals-blok.js?v=6"></script>' + VERBERG, ''])


if __name__ == '__main__':
    for naam, gegevens in PLEKKEN.items():
        with open(os.path.join(UIT, f'{gegevens[0]}-pagina.html'), 'w', encoding='utf-8') as fh:
            fh.write(blok(naam))
    print(f'{len(PLEKKEN)} blokken gemaakt in blok/bestemmingen/')
