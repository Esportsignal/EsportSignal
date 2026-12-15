#!/usr/bin/env python3
"""Génère le site public esportsignal.com à partir de data.json.

Usage : python3 build_site.py   (depuis la racine du dépôt)
Entrées : data.json, src/template.html
Sorties : index.html, archives/, actu/, jeux/, equipes/, en/, ar/, pages À propos et légales,
          flux RSS, sitemap.xml, robots.txt, CNAME, .nojekyll (voir site_pages.py)
"""
import json, os, re
import site_pages
from html import escape

SITE = "https://esportsignal.com"
ROOT = os.path.dirname(os.path.abspath(__file__))

GAMES = {
    "CS2": ("Counter-Strike 2", "#F59E0B"), "LoL": ("League of Legends", "#C89B3C"),
    "Valorant": ("Valorant", "#FF4655"), "RL": ("Rocket League", "#3B82F6"),
    "R6": ("Rainbow Six Siege", "#94A3B8"), "Dota2": ("Dota 2", "#DC2626"),
    "CoD": ("Call of Duty", "#4D7C0F"), "OW": ("Overwatch", "#F97316"),
    "Rivals": ("Marvel Rivals", "#DB2777"), "Fortnite": ("Fortnite", "#0891B2"),
    "Apex": ("Apex Legends", "#9F1239"), "FC": ("EA Sports FC", "#0F766E"),
    "FGC": ("Jeux de combat", "#B45309"), "Mobile": ("Jeux mobiles", "#059669"),
    "Next": ("Nouveaux jeux", "#A16207"),
    "Eco": ("Écosystème & business", "#7C6EF5"),
}
CATS = {"business": "Business & deals", "transfers": "Transferts", "compet": "Compétitions",
        "regul": "Réglementation", "tech": "Plateformes & jeux", "merch": "Merch & skins"}
MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
          "septembre", "octobre", "novembre", "décembre"]


PERMALINK_JS = (r"<script>window.PERMALINK=function(a,l){var b=l==='fr'?'actu':(l+'/news');"
                r"var t=l==='fr'?a.title:(a.title_en||a.title);"
                r"var s=String(t).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'');"
                r"if(s.length>70){s=s.slice(0,70);var i=s.lastIndexOf('-');if(i>0)s=s.slice(0,i);}"
                r"return '/'+b+'/'+a.id+(s?'-'+s:'')+'.html';};</script>" "\n")


def e(s):
    return escape(str(s), quote=True)


def fmt_long(iso):
    y, m, d = map(int, iso.split("-"))
    return f"{d} {MONTHS[m-1]} {y}"


def month_name(key):
    y, m = map(int, key.split("-"))
    return f"{MONTHS[m-1].capitalize()} {y}"


def safe_url(u):
    return u if str(u).startswith("https://") else "#"


def card(a, show_game):
    g = GAMES[a["game"]]
    game = (f'<span class="card-game"><span class="dot" style="background:{g[1]}"></span>{e(g[0])}</span>'
            if show_game else "")
    sig = '<span class="signal">Signal fort</span>' if a.get("signal") else ""
    return (f'<article class="card" id="a{a["id"]}"><div class="card-meta">'
            f'<span class="tag tag-{a["cat"]}">{e(CATS[a["cat"]])}</span>'
            f'<time class="card-date" datetime="{a["date"]}">{fmt_long(a["date"])}</time>{game}{sig}</div>'
            f'<h3 class="card-title"><a href="/{site_pages.article_path(a, "fr")}">{e(a["title"])}</a></h3>'
            f'<p class="card-body">{e(a["body"])}</p>'
            f'<p class="card-source">Source : <a href="{e(safe_url(a["url"]))}" rel="noopener nofollow" target="_blank">{e(a["source"])}</a></p>'
            f'</article>')


def main():
    data = json.load(open(os.path.join(ROOT, "data.json"), encoding="utf-8"))
    tpl = open(os.path.join(ROOT, "src", "template.html"), encoding="utf-8").read()
    # Polices hébergées sur le site (pas d’appel à Google Fonts) + lien permanent dans la fenêtre d’une info
    local_fonts = '<link rel="stylesheet" href="/assets/fonts.css">'
    tpl = re.sub(r'<link rel="preconnect".*?rel="stylesheet">', lambda m: local_fonts, tpl, count=1, flags=re.S)
    tpl = tpl.replace("</head>", PERMALINK_JS + "</head>", 1)
    cfg = site_pages.load_config(ROOT)
    if cfg.get("contact_email"):
        tpl = tpl.replace("const CONTACT_EMAIL = '';", "const CONTACT_EMAIL = " + json.dumps(cfg["contact_email"]) + ";", 1)
    if cfg.get("plausible_domain"):
        tpl = tpl.replace("</head>", f'<script defer data-domain="{e(cfg["plausible_domain"])}" src="https://plausible.io/js/script.js"></script>\n</head>', 1)
    arts = sorted(data["articles"], key=lambda a: (a["date"], a["id"]), reverse=True)
    today = data["today"]
    months = sorted({a["date"][:7] for a in arts}, reverse=True)

    title = "Esport Signal — L’actualité esport pro : LoL, CS2, Valorant, Rocket League"
    desc = ("Veille esport en français mise à jour trois fois par jour : résultats, mercato, business, "
            "merch et skins. LEC, LFL, VCT, CS2, RLCS, Rainbow Six et Dota 2, avec les sources.")
    ld = {"@context": "https://schema.org", "@type": "WebSite", "name": "Esport Signal",
          "url": SITE + "/", "inLanguage": "fr-FR", "description": desc}
    head = (f"<title>{e(title)}</title>\n"
            f'<meta name="description" content="{e(desc)}">\n'
            f'<link rel="canonical" href="{SITE}/">\n'
            f'<meta property="og:type" content="website">\n<meta property="og:locale" content="fr_FR">\n'
            f'<meta property="og:site_name" content="Esport Signal">\n'
            f'<meta property="og:title" content="{e(title)}">\n<meta property="og:description" content="{e(desc)}">\n'
            f'<meta property="og:url" content="{SITE}/">\n<meta name="twitter:card" content="summary">\n'
            f'<link rel="alternate" hreflang="fr" href="{SITE}/">\n<link rel="alternate" hreflang="en" href="{SITE}/en/">\n'
            f'<link rel="alternate" hreflang="ar" href="{SITE}/ar/">\n<link rel="alternate" hreflang="zh-Hans" href="{SITE}/zh/">\n'
            f'<link rel="alternate" hreflang="x-default" href="{SITE}/">\n'
            f'<link rel="alternate" type="application/rss+xml" title="Esport Signal" href="{SITE}/feed.xml">\n'
            f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c")}</script>')

    # Flux pré-rendu : même vue par défaut que la page (tout l’historique, regroupé par jeu)
    feed = ""
    for k, (label, color) in GAMES.items():
        arr = [a for a in arts if a["game"] == k]
        if not arr:
            continue
        feed += (f'<section class="section"><div class="section-head"><span class="dot" style="background:{color};width:10px;height:10px"></span>'
                 f'<h2 class="section-name">{e(label)}</h2><span class="section-line"></span>'
                 f'<span class="section-count">{len(arr)} info{"s" if len(arr) > 1 else ""}</span></div>'
                 + "".join(card(a, False) for a in arr) + "</section>")
    arch_links = ('<a href="/jeux/">Actualité par jeu</a><a href="/equipes/">Par équipe</a>'
                  '<a href="/en/">English</a><a href="/ar/">العربية</a><a href="/zh/">中文</a><a href="/a-propos.html">À propos</a><a href="/contact.html">Contact & support</a>'
                  '<a href="/mentions-legales.html">Mentions légales</a><a href="/confidentialite.html">Confidentialité</a>'
                  '<a href="/transferts.html">Transferts</a><a href="/calendrier.ics">Calendrier (.ics)</a>'
                  '<a href="/feed.xml">Flux RSS</a><br>Archives : '
                  + "".join(f'<a href="/archives/{m}.html">{month_name(m)}</a>' for m in months))

    page = (tpl.replace("<!--SEO_HEAD-->", head).replace("<!--FEED-->", feed)
               .replace("<!--ARCHIVES-->", arch_links))
    open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(page)

    # Pages d’archives mensuelles
    css = re.search(r"<style>.*?</style>", tpl, re.S).group(0)
    fonts = local_fonts
    os.makedirs(os.path.join(ROOT, "archives"), exist_ok=True)
    for i, m in enumerate(months):
        ms = [a for a in arts if a["date"][:7] == m]
        name = month_name(m)
        t = f"Actualité esport — {name} | Esport Signal"
        d = (f"Les {len(ms)} informations esport importantes de {name.lower()} : résultats, mercato, "
             f"business et merch sur LoL, CS2, Valorant, Rocket League, Rainbow Six et Dota 2.")
        prev_l = f'<a href="{months[i+1]}.html">← {month_name(months[i+1])}</a>' if i + 1 < len(months) else ""
        next_l = f'<a href="{months[i-1]}.html">{month_name(months[i-1])} →</a>' if i > 0 else ""
        items = "".join(
            f'<article class="card" id="a{a["id"]}"><div class="card-meta">'
            f'<span class="tag tag-{a["cat"]}">{e(CATS[a["cat"]])}</span>'
            f'<time class="card-date" datetime="{a["date"]}">{fmt_long(a["date"])}</time>'
            f'<span class="card-game"><span class="dot" style="background:{GAMES[a["game"]][1]}"></span>{e(GAMES[a["game"]][0])}</span>'
            + ('<span class="signal">Signal fort</span>' if a.get("signal") else "") + "</div>"
            f'<h2 class="card-title"><a href="/{site_pages.article_path(a, "fr")}" style="text-decoration:none">{e(a["title"])}</a></h2><p class="card-body">{e(a["body"])}</p>'
            f'<p class="card-body"><strong>Notre lecture :</strong> {e(a["take"])}</p>'
            f'<p class="card-source">Source : <a href="{e(safe_url(a["url"]))}" rel="noopener nofollow" target="_blank">{e(a["source"])}</a></p></article>'
            for a in ms)
        html = (f'<!DOCTYPE html>\n<html lang="fr">\n<head>\n<meta charset="UTF-8">\n'
                f'<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
                f'<title>{e(t)}</title>\n<meta name="description" content="{e(d)}">\n'
                f'<link rel="canonical" href="{SITE}/archives/{m}.html">\n'
                f'<meta property="og:title" content="{e(t)}">\n<meta property="og:description" content="{e(d)}">\n'
                f'{fonts}\n{css}\n<style>.arch{{max-width:820px;margin:0 auto;padding:2rem 1.25rem 4rem}}'
                f'.arch-nav{{display:flex;justify-content:space-between;gap:1rem;margin:1.5rem 0;font-size:.85rem}}'
                f'.arch-nav a,.arch-home{{color:var(--muted)}}article.card{{display:block}}</style>\n</head>\n<body>\n'
                f'<header><a class="logo" href="../" style="text-decoration:none;color:inherit"><span class="logo-pip"></span>Esport Signal</a></header>\n'
                f'<main class="arch"><a class="arch-home" href="../">← Toute l’actualité en direct</a>'
                f'<h1 class="feed-heading" style="margin-top:1rem">Actualité esport — {e(name)}</h1>'
                f'<p class="feed-sub">{len(ms)} information{"s" if len(ms) > 1 else ""}, de la plus récente à la plus ancienne</p>'
                f'<div class="arch-nav"><span>{prev_l}</span><span>{next_l}</span></div>{items}'
                f'<div class="arch-nav"><span>{prev_l}</span><span>{next_l}</span></div></main>\n</body>\n</html>\n')
        open(os.path.join(ROOT, "archives", f"{m}.html"), "w", encoding="utf-8").write(html)

    # Pages par info, jeu, équipe, À propos, mentions légales, confidentialité, RSS
    extra_urls, n_teams = site_pages.build(ROOT, data)

    # sitemap, robots, CNAME
    urls = [(f"{SITE}/", today, "hourly", "1.0")]
    for m in months:
        last = max(a["date"] for a in arts if a["date"][:7] == m)
        urls.append((f"{SITE}/archives/{m}.html", last, "weekly", "0.6"))
    urls += extra_urls
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sm += "".join(f"  <url><loc>{u}</loc><lastmod>{lm}</lastmod><changefreq>{cf}</changefreq><priority>{p}</priority></url>\n"
                  for u, lm, cf, p in urls)
    sm += "</urlset>\n"
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(sm)
    open(os.path.join(ROOT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    open(os.path.join(ROOT, "CNAME"), "w").write("esportsignal.com\n")
    open(os.path.join(ROOT, ".nojekyll"), "w").write("")
    print(f"OK : {len(arts)} articles, {len(months)} pages d’archives, {n_teams} équipes, {len(urls)} URL dans le sitemap")


if __name__ == "__main__":
    main()
