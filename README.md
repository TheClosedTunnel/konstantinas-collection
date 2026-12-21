# KonstantinAS Collection

Static website for the private sale of KonstantinAS's studio equipment and instruments in Limassol, Cyprus.
Languages: English (site root), Greek (`/el/`), Russian (`/ru/`), Spanish (`/es/`).
Each item has its own short link, e.g. `/stratocaster/`, `/ru/stratocaster/`.

## How it works

- `content/config.json` – site address, **WhatsApp / Telegram contacts**, music player, categories.
- `content/i18n/<lang>.json` – interface texts, home page texts, the footer terms block.
- `content/items/<slug>/item.json` – price, status, category, title, subtitle, photo captions.
  - `"status"`: `"available"`, `"reserved"` or `"sold"` (sold hides the contact buttons and greys out the card).
  - `"page": true` turns on the item's own page.
- `content/items/<slug>/<lang>.md` – listing text. `## ` heading, `> ` provenance line, `! ` note, `!! ` warning (red).
- `photos/<slug>/01.jpg …` – public photo copies, first = cover. Made by
  `python3 tools/prepare_photos.py "/path/to/Musical equipment"` from `tools/photos.json`
  (crop, blur of serial numbers/labels, rotation; all EXIF/GPS metadata removed).
- `python3 build.py` – regenerates the site into `docs/` (needs Python 3 + Pillow). GitHub Pages serves `docs/`.

Private material (valuations, owner memo, floor prices, viewing address) is never stored in this repository.

## Custom domain

When a domain is attached, set `site_url` (and add `"custom_domain": "example.com"`) in `content/config.json` and rebuild.
