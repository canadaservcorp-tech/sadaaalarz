# صدى الأرز — sadaaalarz.com

Journal en ligne arabe (RTL), non-partisan et laïque, pour la diaspora
libanaise (Canada) et le Liban. Site statique généré — hébergé sur GitHub
Pages, domaine chez IONOS.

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

## Structure

- `articles/` — sources Markdown
- `build.py` — générateur (→ `docs/`)
- `style.css` — copié dans `docs/assets/` par le build
- `docs/` — **sortie générée, ne pas éditer à la main** ; source Pages = `/docs`
- `docs/CNAME` — `sadaaalarz.com`
