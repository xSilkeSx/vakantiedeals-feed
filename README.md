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
