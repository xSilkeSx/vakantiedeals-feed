# Vakantiedeals feed

Haalt elke dag de Daisycon-productfeeds op en zet de beste deals in `docs/deals.json`.
Het blok `blok/dealkaarten-live.html` op de website leest dat bestand en toont verse dealkaarten.

## Hoe het werkt

1. Elke ochtend rond 05:15 start GitHub Actions het script `scripts/update_deals.py`.
2. Het script leest de feeds, gooit reizen zonder foto, prijs of met een vertrekdatum in het verleden weg,
   en kiest per aanbieder de beste deals (korting, sterren, prijs). Per thema worden er ook een paar bewaard,
   zodat elk thema-blok genoeg deals heeft.
3. Het resultaat komt in `docs/deals.json`. GitHub Pages zet dat online.
4. In `docs/rapport.json` staat per feed hoeveel regels er gelezen zijn en welke kolommen erin zitten.

## Deal van de dag

Na de update kiest `scripts/deal_van_de_dag.py` uit alle vakanties de beste deal en zet die in `docs/deal-van-de-dag.json`.
Alleen reizen met vlucht, 4 tot 16 dagen en minimaal 3 sterren doen mee. Elke deal wordt vergeleken met vergelijkbare reizen
(zelfde land, sterren en reisduur): hoe goedkoper per dag, hoe beter, met pluspunten voor korting, all inclusive en vertrek
vanaf een Nederlandse luchthaven. Prijzen die te mooi zijn om waar te zijn vallen af, en hetzelfde hotel komt 30 dagen niet terug.
Sinds 10 december: beste prijs-kwaliteitverhouding (vergelijking binnen dezelfde verzorging, voordeel telt tot 40%, sterren tellen zwaar),
geen voorrang meer voor all inclusive en afwisseling in verzorging en plaats.
Elke deal blijft daarna online: per dag een bestand in `docs/deal-van-de-dag/` plus `archief.json`. Op de pagina staan de eerdere
deals onder de deal van vandaag; met `?datum=JJJJ-MM-DD` achter de paginalink zie je de deal van die dag.
De pagina `blok/deal-van-de-dag-pagina.html` (plakken in een Embed code element) toont de deal in de layout van een dealpagina.

Elke ochtend maakt `scripts/maak_story.py` er ook een Instagram story van (1080x1920):
https://xsilkesx.github.io/vakantiedeals-feed/deal-van-de-dag/story.jpg (de laatste 14 dagen blijven als `story-<datum>.jpg` bewaard).
Lettertype: Outfit (SIL Open Font License, `docs/fonts/OFL.txt`).

## Feeds toevoegen of wijzigen

De feedlinks staan geheim in **Settings → Secrets and variables → Actions → FEEDS**, als JSON:

```json
[{"naam": "Prijsvrij", "url": "https://daisycon.io/datafeed/?..."}]
```

Werkt voor Daisycon, TradeTracker (CSV en XML) en Tradedoubler (alle pagina's worden opgehaald). Zet `"naam": "auto"` om de naam van de aanbieder
uit de link van elke deal te halen, handig voor TradeTracker.

Pas je de lijst aan, start dan de update handmatig: **Actions → Deals bijwerken → Run workflow**.

## Thema's

Elke deal krijgt thema's waarop het blok kan filteren: `zonvakantie`, `lastminute` (vertrek binnen 3 weken),
`allinclusive`, `wintersport`, `stedentrip`, `vakantieparken`, `weekendjeweg` en `luxe` (5 sterren).

## Afbeeldingen
`docs/img/kop-strand.jpg`: foto van Sean Oulashin via Unsplash (Unsplash-licentie, vrij te gebruiken, ook commercieel).
`docs/img/vakanties/*.jpg`: kopfoto's per soort vakantie, via Unsplash (Unsplash-licentie, vrij te gebruiken, ook commercieel).
`docs/img/koppen/*.jpg`: foto's in de banner van de bestemmings- en vertrekmaandpagina's, via Unsplash (Unsplash-licentie, vrij te gebruiken, ook commercieel, geen naamsvermelding nodig). `docs/kop-foto.js` kiest de foto op het laatste deel van het adres (`/bestemmingen/europa/spanje` -> `spanje.jpg`, `/vertrekmaand/maart-2027` -> `maart.jpg`). Andere foto of nieuwe pagina: liggende jpg van 1600x800 met die naam erin zetten; zonder foto blijft de banner blauw. Hetzelfde script maakt ook de kopfoto's op `/vakanties/...` en `/dagje-uit` zichtbaar (die bleven blauw door een tikfout in de geplakte code).
`docs/img/bestemmingen/*.jpg`: foto's voor het blok populaire bestemmingen, via Unsplash (Unsplash-licentie, vrij te gebruiken, ook commercieel).

## Blok populaire bestemmingen
`docs/bestemmingen-blok.js` toont in elk `<div class="vvj-populair">` de kop "Deze bestemmingen zijn nu populair" met 5 fotokaarten die doorlinken naar de bestemmingspagina's. Zonder opties wisselt de keuze vanzelf per seizoen (lijst `SEIZOEN` in het script); met `data-bestemmingen="egypte,spanje,..."` kies je zelf. Een nieuwe bestemming: foto in `docs/img/bestemmingen/` en een regel in `BESTEMMINGEN`.


## TikTok-video / Instagram reel van de deal van de dag

`scripts/maak_reel.py` maakt elke ochtend (na de story) een video van ca. 14 seconden (1080x1920, MP4):
echte videobeelden van de bestemming (gratis stockvideo's van Pexels), met blauwe tekstblokjes zoals in de eigen reels
(dagen + sterren + plaats, verzorging + vlucht, prijs, "Comment LINK"). Er zit een stil geluidsspoor onder;
voeg zelf muziek toe in TikTok of Instagram.

- Video van vandaag: https://xsilkesx.github.io/vakantiedeals-feed/deal-van-de-dag/reel.mp4
- Bijschrift met hashtags: https://xsilkesx.github.io/vakantiedeals-feed/deal-van-de-dag/reel-tekst.txt
- Voor de videobeelden is een gratis Pexels API-sleutel nodig (https://www.pexels.com/api/), opgeslagen als
  repository secret `PEXELS_KEY`. Zonder sleutel gebruikt het script de foto van de deal.
- De laatste 7 dagen blijven bewaard als `reel-<datum>.mp4`. Opnieuw maken: `OPNIEUW=1 python scripts/maak_reel.py`.

## Social deal: elke dag een extra deal voor TikTok ("Gezien op de socials")

`scripts/social_deal.py` kiest elke ochtend (na de deal van de dag) nog een vierde deal om op TikTok te delen. Zelfde
regels als de deal van de dag (prijs-kwaliteit, weer, prijscontrole bij de aanbieder), maar niet een van de 3 deals van
de dag, uit een ander land, en geen hotel dat de afgelopen 30 dagen al voorbijkwam.

- Pagina: https://www.vakantiedealsvoorjou.nl/gezien-op-de-socials (blok `blok/gezien-op-de-socials-pagina.html`, het
  element heeft `data-soort="social"`). Elke dag heeft een eigen pagina: `/gezien-op-de-socials?datum=JJJJ-MM-DD`.
- TikTok-tekst (openingszin, "Benieuwd naar deze deal? Laat een comment achter...", details, hashtags):
  https://xsilkesx.github.io/vakantiedeals-feed/social-deal/tiktok-tekst.txt (geen foto, die maakt Silke zelf)
- Data: `docs/social-deal.json`, archief per dag in `docs/social-deal/<datum>.json` + `archief.json` (blijft altijd
  online); teksten van de laatste 14 dagen als `tiktok-tekst-<datum>.txt`. Prijscontrole-log: `docs/prijscheck-social.json`.

## Nieuwsbrief (3x per week)

`scripts/maak_nieuwsbrief.py` maakt op dinsdag, donderdag en zaterdag 's ochtends een nieuwsbrief met 6 deals
(op dinsdag plus de deal van de dag). Net als bij de deal van de dag komt een deal er alleen in als de prijs ook echt
op de site van de aanbieder staat; aanbieders zonder datum in de link (Prijsvrij, D-reizen, Reisknaller) slaan we over.
Hotels uit de vorige twee nieuwsbrieven komen niet meteen terug, en er staan hooguit twee deals per land in.

| Editie | Verzenden | Inhoud | Feed voor Mailchimp |
|---|---|---|---|
| Deals van de week | dinsdag 09:00 | deal van de dag + beste deals | https://xsilkesx.github.io/vakantiedeals-feed/nieuwsbrief/dinsdag.xml |
| Last minute | donderdag 12:00 | vertrek binnen 4 weken | https://xsilkesx.github.io/vakantiedeals-feed/nieuwsbrief/donderdag.xml |
| Plan je volgende vakantie | zaterdag 10:00 | verre reizen en vroegboek (vertrek over 2+ maanden) | https://xsilkesx.github.io/vakantiedeals-feed/nieuwsbrief/zaterdag.xml |

Dagen gekozen door Silke (dinsdag, donderdag, zaterdag). Dinsdag en donderdag hebben de meeste opens (Omnisend; Brevo);
donderdag 12:00 valt in de lunchpauze vlak voor het weekend (last minute), en zaterdagochtend hebben mensen tijd om
rustig hun volgende vakantie te plannen, met weinig andere mails in de inbox. Mailchimp neemt een editie alleen mee als die minstens 3 uur voor het verzendtijdstip in de feed staat; de editie komt rond 05:15-06:00 klaar, dus niet eerder dan 09:00 versturen. Kijk na 4 tot 6 weken in Mailchimp welke editie het best scoort en schuif zo nodig met de tijden.

**Naar Mailchimp:** het script zet elke editie meteen als **concept** in Mailchimp (lijst `6508f1d3de`, afzender uit de
standaardinstellingen van de lijst) en stuurt een testmail naar het afzenderadres. Er wordt niets verstuurd zonder goedkeuring:
open het concept onder Campaigns en klik op Schedule (dinsdag 09:00, donderdag 12:00, zaterdag 10:00) of Send.
Daarvoor is het secret **MAILCHIMP_KEY** nodig (Mailchimp > profiel > Extras > API keys > Create A Key, en dan in GitHub:
Settings > Secrets and variables > Actions > New repository secret).
De RSS-feeds blijven ook bestaan, voor wie liever een RSS-automation in Mailchimp gebruikt.

**Tussenpagina:** de mail linkt nooit direct naar een reisorganisatie. Elke deal krijgt een eigen, blijvende pagina:
`https://www.vakantiedealsvoorjou.nl/nieuwsbrief-deal?deal=<datum>-<n>` (blok `blok/nieuwsbrief-deal-pagina.html`, data in
`docs/nieuwsbrief/deals/`). Oude deals blijven bewaard en staan onder "Eerdere deals uit de nieuwsbrief".

Testen zonder browser: `PRIJSCHECK=0 NIEUWSBRIEF_EDITIE=donderdag python scripts/maak_nieuwsbrief.py`

## Alleen echte klikken (uitlink.js)

Corendon / By June willen geen clicks van crawlers, prefetch of link-previews (21-12-2026). Daarom staat bij een deal
nooit de affiliate-link als `href` in de pagina: `href` is de gewone link naar de aanbieder en de affiliate-link staat in
`data-vvj-uit`. `docs/uitlink.js` zet die pas bij een echte klik van een bezoeker (isTrusted, geen bot of headless
browser) heel even in de link. `deals-blok.js` en `deal-van-de-dag.js` laden uitlink.js zelf. Losse affiliate-links
(zoekbalk, JouwWeb-blokken) worden omgezet zodra ze in de pagina komen, en gewone links naar Corendon, By June,
Stip Reizen en GoFun, en naar de homepage van de footer-aanbieders (`THUIS`), gaan bij een echte klik via de affiliate-link (voor de footer). Nieuwe Daisycon- of
TradeTracker-programma's zonder doel-URL in de link: domein toevoegen aan `DAISYCON` / `TRADETRACKER` in uitlink.js.

### Affiliate-links ook niet leesbaar in docs/ (23-12-2026)

De bestanden in `docs/` zijn openbaar (GitHub Pages en de openbare repo). Bots lazen daar de affiliate-links uit.
Daarom draait de workflow `scripts/links_verbergen.py open` voor de scripts en `... dicht` voor het opslaan: in de
opgeslagen JSON staat bij een deal `link` = gewone link van de aanbieder en `uit` = de affiliate-link versleuteld
(achterstevoren + base64). `uitlink.js` ontsleutelt pas bij een echte klik. Ook `data-vvj-uit` en de lijsten in
uitlink.js en balk-aanbieders.js zijn versleuteld. De zoekbalk (in JouwWeb geplakt) hoeft niet opnieuw: uitlink.js
haalt deals.json zelf op als `#vdj-zoek` op de pagina staat en zoekt bij een klik de affiliate-link op.
Lokaal testen met de echte bestanden: eerst `python scripts/links_verbergen.py open`, daarna weer `dicht`.
