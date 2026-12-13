# TASK — sadaalarz.com

**Statut : LIVE** — https://sadaalarz.com (GitHub Pages + HTTPS)。

**Fait par Devin :**
- build.py (générateur stdlib) + 8 placeholders arabes + design presse moderne
- Page وظائف (depuis `career-agent/data/jobs.db`) + barre live (météo MTL,
  horloges MTL/Beyrouth). Rafraîchie chaque jour par `run-scan.bat` (7h05).
- DNS IONOS : A @ → 185.199.108.153 (+parking records désactivés), CNAME
  www → canadaservcorp-tech.github.io
- Logo : cèdre plat en SVG (masthead + favicon)
- Préview secondaire : repo `sadaaalarz-preview` →
  https://canadaservcorp-tech.github.io/sadaaalarz-preview/ (paths préfixés)

**Attention :** le domaine réel est `sadaalarz.com` (a×2 après d),
PAS `sadaaalarz.com`. Le repo GitHub garde le nom `sadaaalarz` (cosmétique).

**Reste :** HTTPS forcé déjà actif. AAAA IONOS supprimé — vieux cache
résolveur local peut montrer l'ancien parking jusqu'à ~1h.
