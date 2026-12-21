#!/usr/bin/env python3
"""Build the static site into docs/ (served by GitHub Pages).

Usage: python3 build.py
Edit content/ (texts, prices, status) and photos/ (public photo copies), then rebuild.
"""
import json, shutil, html, re
from pathlib import Path
from urllib.parse import quote
from PIL import Image

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs"
CFG = json.loads((ROOT / "content/config.json").read_text())
LANGS = CFG["languages"]
DEFAULT = CFG["default_language"]
T = {l: json.loads((ROOT / f"content/i18n/{l}.json").read_text()) for l in LANGS}
SITE = CFG["site_url"].rstrip("/")
SEASON = CFG.get("season", "")
SEASON_CLASS = f"season-{SEASON}" if SEASON else ""
LANG_SHORT = {"en": "EN", "el": "ΕΛ", "ru": "RU", "es": "ES"}
OG_LOCALE = {"en": "en_GB", "el": "el_GR", "ru": "ru_RU", "es": "es_ES"}

esc = html.escape


def tr(v, lang):
    """Text that is either a plain string or a {lang: text} dict."""
    if isinstance(v, dict):
        return v.get(lang) or v[DEFAULT]
    return v


def load_items():
    items = []
    for d in sorted((ROOT / "content/items").iterdir()):
        if not (d / "item.json").exists():
            continue
        it = json.loads((d / "item.json").read_text())
        it["body"] = {l: (d / f"{l}.md").read_text() if (d / f"{l}.md").exists() else None for l in LANGS}
        it["photos"] = sorted((ROOT / "photos" / it["slug"]).glob("*.jpg"))
        items.append(it)
    return sorted(items, key=lambda i: i["order"])


def price(it, lang):
    p = it.get("price")
    if p is None:
        return T[lang]["price_on_request"]
    if lang == "en":
        return f"€{p:,}"
    sep = " " if lang == "ru" else "."
    s = f"{p:,}".replace(",", sep)
    return f"{s} €"


def lang_prefix(lang):
    return "" if lang == DEFAULT else f"{lang}/"


def page_url(lang, path):
    return f"{SITE}/{lang_prefix(lang)}{path}"


# ---------- markdown-ish body ----------
def render_body(text):
    out = []
    for block in re.split(r"\n\s*\n", text.strip()):
        b = block.strip()
        if b.startswith("## "):
            out.append(f"<h2>{esc(b[3:])}</h2>")
        elif b.startswith("> "):
            out.append(f'<p class="provenance">{esc(b[2:])}</p>')
        elif b.startswith("!! "):
            out.append(f'<p class="note warning">{esc(b[3:])}</p>')
        elif b.startswith("! "):
            out.append(f'<p class="note">{esc(b[2:])}</p>')
        else:
            out.append(f"<p>{esc(b)}</p>")
    return "\n".join(out)


# ---------- images ----------
def build_images(items):
    for it in items:
        dest = OUT / "img" / it["slug"]
        dest.mkdir(parents=True, exist_ok=True)
        sizes = []
        for p in it["photos"]:
            im = Image.open(p)
            shutil.copy(p, dest / p.name)
            th = im.copy()
            th.thumbnail((720, 720), Image.LANCZOS)
            th.save(dest / p.name.replace(".jpg", "-s.jpg"), "JPEG", quality=80, progressive=True)
            # Open Graph card: 1200x630, photo letterboxed on dark background (no cropping)
            if p == it["photos"][0]:
                og = Image.new("RGB", (1200, 630), (28, 25, 23))
                c = im.copy()
                c.thumbnail((1200, 630), Image.LANCZOS)
                og.paste(c, ((1200 - c.width) // 2, (630 - c.height) // 2))
                og.save(dest / "og.jpg", "JPEG", quality=82)
            sizes.append(im.size)
        it["sizes"] = sizes


# ---------- page shell ----------
def contact_buttons(lang, msg, cls=""):
    c = CFG["contact"]
    t = T[lang]
    wa, tg = c.get("whatsapp", "").strip(), c.get("telegram", "").strip().lstrip("@")
    if not wa and not tg:
        return (f'<div class="contact {cls}"><span class="btn btn-wa is-disabled" aria-disabled="true">{t["contact_whatsapp"]}</span>'
                f'<span class="btn btn-tg is-disabled" aria-disabled="true">{t["contact_telegram"]}</span>'
                f'<p class="contact-pending">{t["contact_pending"]}</p></div>')
    parts = [f'<div class="contact {cls}">']
    if wa:
        parts.append(f'<a class="btn btn-wa" href="https://wa.me/{esc(wa)}?text={quote(msg)}" target="_blank" rel="noopener">{t["contact_whatsapp"]}</a>')
    if tg:
        parts.append(f'<a class="btn btn-tg" href="https://t.me/{esc(tg)}" target="_blank" rel="noopener" data-copy="{esc(msg)}">{t["contact_telegram"]}</a>')
    parts.append("</div>")
    return "".join(parts)


def footer(lang, rel):
    t = T[lang]
    lines = "".join(f"<p>{esc(x)}</p>" for x in t["footer_lines"])
    return f"""
<footer class="site-footer">
  <div class="wrap">
    <h2 class="terms-title">{esc(t["footer_title"])}</h2>
    <div class="terms">{lines}</div>
    <p class="small">{esc(t["footer_photos"])}</p>
    <p class="small brand">{esc(CFG["site_name"])} · {esc(t["site_tagline"])}</p>
  </div>
</footer>"""


def nav(lang, rel, path, cats_html):
    t = T[lang]
    switch = " ".join(
        f'<a href="{rel}{lang_prefix(l)}{path}" hreflang="{l}" lang="{l}"' + (' aria-current="true"' if l == lang else "") + f'>{LANG_SHORT[l]}</a>'
        for l in LANGS)
    return f"""
<header class="site-header">
  <div class="wrap head-row">
    <a class="logo" href="{rel}{lang_prefix(lang)}">KonstantinAS <span>Collection</span></a>
    <nav class="langs" aria-label="Language">{switch}</nav>
  </div>
  <nav class="wrap cats" aria-label="Categories">{cats_html}</nav>
  {'<div class="xmas-lights" aria-hidden="true"><i></i><b></b></div>' if SEASON == "christmas" else ""}
</header>"""


def cats_nav(lang, rel, items, current=None):
    t = T[lang]
    out = []
    for c in CFG["categories"]:
        if "item" in c:
            target = next((i for i in items if i["slug"] == c["item"]), None)
            href = f'{rel}{lang_prefix(lang)}{c["item"]}/' if target and target["page"] else f'{rel}{lang_prefix(lang)}#{c["id"]}'
        else:
            href = f'{rel}{lang_prefix(lang)}{c["slug"]}/'
        cur = ' aria-current="page"' if current == c["id"] else ""
        out.append(f'<a href="{href}"{cur}>{esc(t["cat_" + c["id"]])}</a>')
    return "".join(out)


def page(lang, path, title, desc, body, items, og_image=None, current_cat=None, og_type="website"):
    depth = len(lang_prefix(lang).strip("/").split("/")) if lang_prefix(lang) else 0
    depth += len([p for p in path.split("/") if p])
    rel = "../" * depth
    t = T[lang]
    alts = "\n".join(f'<link rel="alternate" hreflang="{l}" href="{page_url(l, path)}">' for l in LANGS)
    alts += f'\n<link rel="alternate" hreflang="x-default" href="{page_url(DEFAULT, path)}">'
    og_image = og_image or f"{SITE}/img/{CFG['hero_photos'][0]}/og.jpg"
    return f"""<!DOCTYPE html>
<html lang="{t['html_lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{page_url(lang, path)}">
{alts}
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{esc(CFG['site_name'])}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{page_url(lang, path)}">
<meta property="og:image" content="{og_image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="{OG_LOCALE[lang]}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{rel}assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{rel}assets/style.css">
</head>
<body class="{SEASON_CLASS}">
{nav(lang, rel, path, cats_nav(lang, rel, items, current_cat))}
<main>
{body.replace("{rel}", rel)}
</main>
{footer(lang, rel)}
<script src="{rel}assets/site.js" defer></script>
</body>
</html>
"""


# ---------- components ----------
def card(it, lang):
    t = T[lang]
    title = tr(it["title"], lang)
    cover = f'{{rel}}img/{it["slug"]}/01-s.jpg' if it["photos"] else ""
    status = it.get("status", "available")
    badge = f'<span class="badge badge-{status}">{t["status_" + status]}</span>' if status != "available" else ""
    inner = f"""
  <div class="card-img"><img src="{cover}" alt="{esc(title)}" loading="lazy">{badge}</div>
  <div class="card-text">
    <p class="card-cat">{esc(t["cat_" + it["category"]])}</p>
    <h3>{esc(title)}</h3>
    <p class="card-sub">{esc(tr(it["subtitle"], lang))}</p>
    <p class="card-price">{esc(price(it, lang))}</p>
    <p class="card-more">{t["view_listing"] + " →" if it["page"] else t["listing_soon"]}</p>
  </div>"""
    cls = f"card status-{status}" + ("" if it["page"] else " is-soon")
    if it["page"]:
        return f'<a class="{cls}" href="{{rel}}{lang_prefix(lang)}{it["slug"]}/">{inner}</a>'
    return f'<div class="{cls}">{inner}</div>'


def catalog(items, lang, cats=None):
    """Home catalog: one grid, cards sorted by category; each category starts with an anchor."""
    t = T[lang]
    cards, seen = [], set()
    for c in CFG["categories"]:
        for i in items:
            if i["category"] == c["id"]:
                anchor = "" if c["id"] in seen else f' id="{c["id"]}"'
                seen.add(c["id"])
                cards.append(card(i, lang).replace(' class="card', f'{anchor} class="card', 1))
    return f'<div class="grid">{"".join(cards)}</div>'


def catalog_grouped(items, lang, cats=None):
    t = T[lang]
    out = []
    for c in CFG["categories"]:
        if cats and c["id"] not in cats:
            continue
        group = [i for i in items if i["category"] == c["id"]]
        if not group:
            continue
        out.append(f'<section class="cat-group" id="{c["id"]}"><h2 class="cat-title">{esc(t["cat_" + c["id"]])}</h2>'
                   f'<div class="grid">{"".join(card(i, lang) for i in group)}</div></section>')
    return "\n".join(out)


def home(items, lang):
    t = T[lang]
    hero_imgs = "".join(
        f'<img src="{{rel}}img/{s}/01-s.jpg" alt="" class="hero-img hero-img-{n}">'
        for n, s in enumerate(CFG["hero_photos"]))
    music = CFG["music"]
    xmas_hero = ""
    if SEASON == "christmas":
        xmas_hero = (f'<img class="xmas-branch xmas-branch-l" src="{{rel}}assets/xmas/branch-left.webp" alt="" aria-hidden="true">'
                     f'<img class="xmas-branch xmas-branch-r" src="{{rel}}assets/xmas/branch-right.webp" alt="" aria-hidden="true">'
                     f'<p class="xmas-greeting">{esc(t["season_greeting"])}</p>')
    body = f"""
<section class="hero">
  {xmas_hero}
  <div class="wrap hero-grid">
    <div class="hero-text">
      <p class="kicker">{esc(t["hero_kicker"])}</p>
      <h1>{esc(t["hero_title"])}</h1>
      <p class="lede">{esc(t["hero_sub"])}</p>
      <p>{esc(t["hero_p1"])}</p>
      <p>{esc(t["hero_p2"])}</p>
      <p class="actions"><a class="btn btn-primary" href="#collection">{esc(t["btn_browse"])}</a>
      <a class="btn btn-ghost" href="#viewing">{esc(t["btn_viewing"])}</a></p>
    </div>
    <div class="hero-pics">{hero_imgs}</div>
  </div>
</section>
<section class="story">
  <div class="wrap story-grid">
    <div>
      <h2>{esc(t["story_title"])}</h2>
      <p>{t["story"]}</p>
    </div>
    <div class="player" data-embed="{esc(music['apple_embed'])}">
      <h3>{esc(t["listen_title"])}</h3>
      <button type="button" class="btn btn-play"><span aria-hidden="true">▶</span> {esc(t["listen_btn"])}</button>
      <p class="small">{esc(t["listen_note"])}</p>
      <p class="small"><a href="{esc(music['apple_artist'])}" target="_blank" rel="noopener">{esc(t["listen_link"])} ↗</a></p>
    </div>
  </div>
</section>
<section class="collection" id="collection">
  <div class="wrap">
    <h2 class="section-title">{esc(t["catalog_title"])}</h2>
    {catalog(items, lang)}
  </div>
</section>
<section class="viewing" id="viewing">
  <div class="wrap narrow">
    <h2>{esc(t["viewing_title"])}</h2>
    <p>{esc(t["viewing_p"])}</p>
    {contact_buttons(lang, t["msg_general"].format(url=page_url(lang, "")))}
  </div>
</section>"""
    return page(lang, "", f'{CFG["site_name"]} · {t["hero_title"]}', t["hero_sub"], body, items)


def category_page(items, lang, cat):
    t = T[lang]
    group = [i for i in items if i["category"] == cat["id"]]
    name = t["cat_" + cat["id"]]
    body = f"""
<section class="collection">
  <div class="wrap">
    <p class="crumbs"><a href="{{rel}}{lang_prefix(lang)}">{esc(t["nav_home"])}</a> / {esc(name)}</p>
    <h1 class="section-title">{esc(name)}</h1>
    <p class="small">{esc(t["items_count"].format(n=len(group)))}</p>
    <div class="grid">{"".join(card(i, lang) for i in group)}</div>
  </div>
</section>"""
    og = f"{SITE}/img/{group[0]['slug']}/og.jpg" if group else None
    return page(lang, f'{cat["slug"]}/', f'{name} · {CFG["site_name"]}', t["hero_sub"], body, items, og, cat["id"])


def item_page(items, it, lang):
    t = T[lang]
    title = tr(it["title"], lang)
    pr = price(it, lang)
    status = it.get("status", "available")
    caps = it.get("captions", [])
    n = len(it["photos"])
    figs = []
    for i, p in enumerate(it["photos"]):
        cap = tr(caps[i], lang) if i < len(caps) else title
        w, h = it["sizes"][i]
        figs.append(
            f'<figure class="g-item{" g-cover" if i == 0 else ""}"><a href="{{rel}}img/{it["slug"]}/{p.name}" data-index="{i}" '
            f'data-caption="{esc(cap)}"><img src="{{rel}}img/{it["slug"]}/{p.name.replace(".jpg", "-s.jpg")}" '
            f'width="{w}" height="{h}" alt="{esc(cap)}" loading="{"eager" if i == 0 else "lazy"}"></a>'
            f'<figcaption>{esc(cap)}</figcaption></figure>')
    cat = next(c for c in CFG["categories"] if c["id"] == it["category"])
    cat_href = f'{{rel}}{lang_prefix(lang)}{cat.get("slug", "")}/' if "slug" in cat else f"{{rel}}{lang_prefix(lang)}"
    url = page_url(lang, f'{it["slug"]}/')
    msg = t["msg_item"].format(title=title, price=pr, url=url)
    badge = f'<span class="badge badge-{status}">{t["status_" + status]}</span>'
    btn_label = t["btn_ask_accessory"] if it["category"] == "accessories" else t["btn_viewing"]
    contact = "" if status == "sold" else f'<h2 class="contact-title">{esc(btn_label)}</h2>{contact_buttons(lang, msg)}'
    body = f"""
<article class="item status-{status}">
  <div class="wrap">
    <p class="crumbs"><a href="{{rel}}{lang_prefix(lang)}">{esc(t["nav_home"])}</a> / <a href="{cat_href}">{esc(t["cat_" + it["category"]])}</a></p>
    <header class="item-head">
      <h1>{esc(title)}</h1>
      <p class="item-sub">{esc(tr(it["subtitle"], lang))}</p>
      <p class="item-price"><strong>{esc(pr)}</strong> · {esc(t["private_sale_line"])} {badge}</p>
    </header>
    <div class="item-grid">
      <div class="gallery" data-total="{n}" data-label-of="{esc(t["photo_of"])}" data-label-close="{esc(t["close"])}" data-label-prev="{esc(t["prev"])}" data-label-next="{esc(t["next"])}">
        {"".join(figs)}
        <p class="small hint">{esc(t["gallery_hint"])}</p>
      </div>
      <div class="item-body">
        {render_body(it["body"][lang] or it["body"][DEFAULT])}
        <div class="item-contact" id="contact">{contact}</div>
        <p class="small"><a href="{{rel}}{lang_prefix(lang)}#collection">← {esc(t["back_to_collection"])}</a></p>
      </div>
    </div>
  </div>
</article>"""
    desc = f'{pr} · {tr(it["subtitle"], lang)} · {t["private_sale_line"]}'
    og_title = f"{title} · {pr}" + ("" if status == "available" else f' · {t["status_" + status]}')
    return page(lang, f'{it["slug"]}/', og_title, desc, body, items,
                f'{SITE}/img/{it["slug"]}/og.jpg', it["category"], "product")


def not_found(items):
    t = T[DEFAULT]
    # 404 is served at any depth, so use absolute links to the site root.
    body = f'<section class="wrap narrow"><h1>{esc(t["notfound_title"])}</h1><p>{esc(t["notfound_p"])}</p><p><a class="btn btn-primary" href="{SITE}/">{esc(t["back_to_collection"])}</a></p></section>'
    html_ = page(DEFAULT, "", t["notfound_title"], t["notfound_p"], body, items)
    return html_.replace('href="assets/', f'href="{SITE}/assets/').replace('src="assets/', f'src="{SITE}/assets/') \
        .replace('href="./', f'href="{SITE}/')


def write(path, text):
    f = OUT / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    items = load_items()
    build_images(items)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    (OUT / ".nojekyll").write_text("")
    if CFG.get("custom_domain"):
        (OUT / "CNAME").write_text(CFG["custom_domain"] + "\n")
    for lang in LANGS:
        p = lang_prefix(lang)
        write(f"{p}index.html", home(items, lang))
        for c in CFG["categories"]:
            if "slug" in c:
                write(f'{p}{c["slug"]}/index.html', category_page(items, lang, c))
        for it in items:
            if it["page"]:
                write(f'{p}{it["slug"]}/index.html', item_page(items, it, lang))
    write("404.html", not_found(items))
    urls = [page_url(l, "") for l in LANGS] + [page_url(l, f'{i["slug"]}/') for l in LANGS for i in items if i["page"]]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"<url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    print(f"Built {sum(1 for _ in OUT.rglob('*.html'))} pages into docs/")


if __name__ == "__main__":
    main()
