# Facebook automatisch posten: eenmalig instellen

Elke ochtend maakt de workflow de Facebook-post van de deal van de dag. Met deze stappen zet hij die post ook
zelf op je Facebook-pagina. Je doet dit één keer, het duurt ongeveer 20 minuten. Gebruik je computer, niet je
telefoon. Log in met het Facebook-account dat beheerder is van de pagina Vakantiedeals voor jou.

## 1. Word ontwikkelaar bij Meta (gratis)

1. Ga naar **developers.facebook.com** en klik rechtsboven op **Aan de slag** (of *Get Started*).
2. Volg de stappen: bevestig je account en kies als rol bijvoorbeeld *Ondernemer*.

## 2. Maak een app aan

1. Klik op **Mijn apps** → **App maken**.
2. Naam: bijvoorbeeld `Vakantiedeals autopost`. Vul je e-mailadres in.
3. Bij *Gebruiksscenario* kies je onderaan **Overige** (*Other*) → **Volgende**.
4. Kies als app-type **Zakelijk** (*Business*) → **Volgende** → **App maken**. Vul eventueel je wachtwoord in.

## 3. Zet de app op Live (anders ziet alleen jij de posts)

1. Ga in je app links naar **App-instellingen → Basis**.
2. Vul in:
   - **URL van privacybeleid**: de privacypagina van je website
     (bijvoorbeeld `https://www.vakantiedealsvoorjou.nl/privacy`, of welke pagina je daarvoor hebt).
   - **Categorie**: bijvoorbeeld *Bedrijf en pagina's*.
   - Een **app-pictogram** (je logo, 1024x1024) als Meta daarom vraagt.
3. Klik op **Wijzigingen opslaan**.
4. Zet bovenaan de schakelaar **App-modus** van *Ontwikkeling* op **Live**.

Je hebt geen app-beoordeling (*App Review*) nodig: de app post alleen op je eigen pagina.

## 4. Haal een toegangscode op

1. Ga naar **developers.facebook.com/tools/explorer** (de *Graph API Explorer*).
2. Kies rechts bij **Meta-app** jouw app `Vakantiedeals autopost`.
3. Kies bij **Gebruiker of pagina** de optie **Gebruikerstoegangstoken**.
4. Voeg bij **Machtigingen** deze drie toe:
   `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`
5. Klik op **Generate Access Token**. Er opent een Facebook-venster: kies je pagina **Vakantiedeals voor jou**
   en klik alles door op *Doorgaan* / *Opslaan*.

## 5. Maak de code langdurig

1. Klik in de Explorer op het blauwe **i**-rondje naast de code → **Openen in Toegangstokenfoutopsporing**
   (*Open in Access Token Tool*).
2. Klik onderaan op **Toegangstoken verlengen** (*Extend Access Token*) en voer je wachtwoord in als dat gevraagd
   wordt. Kopieer de nieuwe, lange code die verschijnt.
3. Ga terug naar de Explorer en plak die lange code in het vak **Toegangstoken** (bovenaan rechts).
4. Typ in de adresbalk van de Explorer `me/accounts` en klik op **Verzenden** (*Submit*).
5. In het antwoord staat je pagina met:
   - `"access_token": "EAA..."` → dat is je **pagina-code**, die verloopt niet;
   - `"id": "1234567890"` → dat is je **pagina-ID**.

Controle: plak de pagina-code in **developers.facebook.com/tools/debug/accesstoken**. Bij *Vervalt* (*Expires*)
moet **Nooit** (*Never*) staan.

## 6. Zet de code in GitHub

1. Ga naar **github.com/xSilkeSx/vakantiedeals-feed → Settings → Secrets and variables → Actions**.
2. Tabblad **Secrets** → **New repository secret**, twee keer:
   - Naam `FACEBOOK_PAGE_ID`, waarde: je pagina-ID
   - Naam `FACEBOOK_PAGE_TOKEN`, waarde: je pagina-code (`EAA...`)

Deel deze code met niemand: iedereen die hem heeft, kan op je pagina posten.

## Instellingen (optioneel)

In hetzelfde scherm, tabblad **Variables** → **New repository variable**:

| Naam | Waarde | Wat het doet |
|---|---|---|
| `FACEBOOK_MODUS` | `inplannen` (standaard) | Post wordt ingepland en gaat op de tijd hieronder live. Tot die tijd zie je hem in Meta Business Suite → Planner, en kun je hem aanpassen of verwijderen. |
| | `direct` | Post gaat meteen live (rond 05:30). |
| | `uit` | Niets posten. |
| `FACEBOOK_TIJDEN` | `09:00,13:00,19:00` (standaard) | Tijd van deal 1, 2 en 3 (Nederlandse tijd). |
| `FACEBOOK_AANTAL` | `1` (standaard) | `1` = alleen de deal van de dag, `3` = alle drie de deals. |

## Werkt het?

Ga naar **Actions → Deals bijwerken → Run workflow**. Kijk in de stap *Facebook-post op de pagina zetten*:
daar staat of de post geplaatst of ingepland is, of welke foutmelding Facebook gaf. Dezelfde deal wordt nooit
twee keer gepost; wat er gepost is staat in `docs/deal-van-de-dag/facebook-gepost.json`.

Geeft Facebook ooit de fout *Error validating access token* (bijvoorbeeld nadat je je Facebook-wachtwoord hebt
veranderd), herhaal dan stap 4 tot en met 6.
