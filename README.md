# KonstantinAS Collection

Static website for the private sale of KonstantinAS's studio equipment and instruments in Limassol, Cyprus.
Languages: English (site root), Greek (`/el/`), Russian (`/ru/`), Spanish (`/es/`).
Each item has its own short link, e.g. `/stratocaster/`, `/ru/stratocaster/`.

## How it works

- `content/config.json` – site address, **WhatsApp / Telegram contacts**, music player, categories.
- `content/i18n/<lang>.json` – interface texts, home page texts, the footer terms block.
- `content/items/<slug>/item.json` – price, status, category, title, subtitle, photo captions.
  - `"status"`: `"available"`, `"on_hold"`, `"reserved"` or `"sold"` (sold hides the contact buttons and greys out the card).
    `on_hold` keeps the price, photos and text, shows an "On hold" badge and replaces the viewing buttons with a
    **Register interest** form (see below).
  - `"page": true` turns on the item's own page.
- `content/items/<slug>/<lang>.md` – listing text. `## ` heading, `> ` provenance line, `! ` note, `!! ` warning (red).
- `photos/<slug>/01.jpg …` – public photo copies, first = cover. Made by
  `python3 tools/prepare_photos.py "/path/to/Musical equipment"` from `tools/photos.json`
  (crop, blur of serial numbers/labels, rotation; all EXIF/GPS metadata removed).
- `python3 build.py` – regenerates the site into `docs/` (needs Python 3 + Pillow). GitHub Pages serves `docs/`.

Private material (valuations, owner memo, floor prices, viewing address) is never stored in this repository.

## Register interest (on-hold items)

The form posts to a Google Apps Script web app that writes to a **private Google Sheet**
(`content/config.json` → `"interest_endpoint"`). Buyers' names and emails are never stored in this repository.
Setup: create a Google Sheet, open Extensions → Apps Script, paste `tools/interest-apps-script.gs`,
Deploy → New deployment → Web app (Execute as: Me, Who has access: Anyone), copy the URL into
`interest_endpoint`, rebuild. While `interest_endpoint` is empty the form sends the request through WhatsApp.

The Sheet gets a *Requests* tab (date, item, price at the time, offer, name, email, comment, language, page),
a *Summary* tab (unique requests per item) and a **Collection** menu. When an item comes off hold:
set its `"status"` to `"available"`, rebuild and publish, then in the Sheet choose
Collection → Notify registrants about an item… and type the item code (e.g. `hofner`).
Everyone who registered gets one email with the link to the item page, in their language.
The Sheet records the price shown on the page at the moment of each request. To put another item on hold, add its code to `ITEMS` in the script too.

## Custom domain

The site runs at https://konstantinas-collection.com (`site_url` and `custom_domain` in `content/config.json`;
the build writes `docs/CNAME`). Old `theclosedtunnel.github.io/konstantinas-collection/...` links are redirected by GitHub Pages.
DNS (Namecheap): A `@` → 185.199.108.153, 185.199.109.153, 185.199.110.153, 185.199.111.153;
AAAA `@` → 2606:50c0:8000::153, 2606:50c0:8001::153, 2606:50c0:8002::153, 2606:50c0:8003::153; CNAME `www` → theclosedtunnel.github.io.
