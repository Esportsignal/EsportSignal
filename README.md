# Esport Signal

Veille esport professionnelle en français : résultats, mercato, business, merch et skins (LoL, CS2, Valorant, Rocket League, Rainbow Six, Dota 2).

Site : https://esportsignal.com

## Fonctionnement

- `data.json` contient tous les articles, les chiffres clés et l’agenda.
- `src/template.html` est le modèle de la page.
- `python3 build_site.py` régénère `index.html`, les pages `archives/`, `sitemap.xml`, `robots.txt` et `CNAME`.
- Le site est servi par GitHub Pages depuis la branche `main`, dossier racine.
