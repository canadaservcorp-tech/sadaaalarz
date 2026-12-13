# صدى الأرز — sadaalarz.com

Journal en ligne **trilingue** (arabe / français / anglais), non-partisan et
laïque, pour la diaspora libanaise (Canada) et le Liban. Site statique
généré — hébergé sur GitHub Pages, domaine chez IONOS.

- Arabe (RTL) : `/` — langue par défaut
- Français (LTR) : `/fr/`
- Anglais (LTR) : `/en/`
- Sélecteur de langue en haut de chaque page (ع | FR | EN)

## Ajouter un article

1. Créer `articles/mon-slug.md` avec le front-matter :

```markdown
---
title: العنوان بالعربية
section: lebanese-canada   # politics | society | activities | lebanese-canada | lebanon | opinion
date: 2026-12-15
author: اسم الكاتب
summary: ملخّص قصير يظهر في الصفحة الرئيسية
---

نص المقال بالماركداون...
```

2. Générer le site : `python build.py` (stdlib seule, aucune dépendance)
3. `git add -A && git commit -m "article: mon-slug" && git push`
   → GitHub Pages republie `docs/` automatiquement.

## Traductions

`articles/mon-slug.md` = version arabe. `articles/mon-slug.fr.md` et
`articles/mon-slug.en.md` = traductions (même slug → liées entre elles ;
les pages affichent « Version française / English version »). Un article
peut n'exister que dans une langue — les autres pages d'accueil ne
l'affichent pas. La colonne **المطرقة** (`matraqa.md`) reste en arabe
uniquement.

## Structure

- `articles/` — sources Markdown
- `build.py` — générateur (→ `docs/`)
- `style.css` — copié dans `docs/assets/` par le build
- `docs/` — **sortie générée, ne pas éditer à la main** ; source Pages = `/docs`
- `docs/CNAME` — `sadaalarz.com`
