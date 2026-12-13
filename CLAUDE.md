# sadaalarz.com — صدى الأرز

Journal en ligne **arabe (RTL)** de Hicham. Ligne éditoriale : **non-partisan,
laïque** — critique politique sans affiliation à aucun parti. Public cible :
diaspora libanaise (surtout au Canada) + lecteurs du Liban.

## Stack

- Site **statique** (HTML/CSS/JS vanilla, pas de framework lourd) — hébergé sur
  GitHub Pages (`canadaservcorp-tech/sadaaalarz`), domaine `sadaalarz.com`
  (DNS chez IONOS).
- `dir="rtl" lang="ar"` partout. Police arabe de qualité (Google Fonts :
  Amiri, Cairo, Noto Naskh Arabic ou équivalent).
- Articles : fichiers **Markdown** dans `articles/` avec front-matter YAML
  (title, section, date, author, image, summary). Un script Python `build.py`
  (stdlib seule, pas de dépendances externes) génère le site dans `docs/` :
  `index.html`, une page par section, une page par article.
- **Trilingue** : `articles/<slug>.md` = arabe (défaut), `<slug>.fr.md` =
  français, `<slug>.en.md` = anglais. Même slug = traductions liées.
  Arborescence : arabe à la racine `/`, français sous `/fr/`, anglais sous
  `/en/` (pages LTR). المطرقة reste en arabe seulement (`/matraqa/`).
- Les articles d'exemple actuels sont des **placeholders** — Hicham rédigera
  les vrais articles. Publication peu fréquente prévue : le générateur doit
  rester simple, `python build.py` suffit.

## Sections du journal

| Section (slug) | Nom arabe | Contenu |
|---|---|---|
| `politics` | سياسة | Critique politique, analyses |
| `society` | مجتمع | Société, faits sociaux |
| `activities` | أنشطة | Couverture d'activités communautaires |
| `lebanese-canada` | لبنانيون في كندا | Nouvelles des Libanais au Canada |
| `lebanon` | لبنان | Nouvelles du Liban (ton neutre) |
| `opinion` | رأي | (optionnel) Tribunes |

## Règles

- Jamais de contenu partisan / propagande de parti. Ton journalistique neutre.
- `.env`, secrets : jamais dans ce repo.
- Tout fichier généré partageable va aussi dans `devin\documents\` (voir
  règles globales).
- Registre : `devin\projects\PROJECTS.md` — mis à jour par Devin.

## المطرقة (daily notes by email — ghost-written)

- Hicham emails **info@sadaalarz.com** → ImprovMX → canada.servcorp Gmail →
  `matraqa_mail.py` (IMAP) appends the body to `matraqa.md` under `## DATE`.
- Publishing: `run-scan.bat` (7:05) fetches + rebuilds + pushes; instant =
  `matraqa-publish.bat`.
- **Ghost-written**: `matraqa_mail.py` strips signatures — never publish
  names, companies, phones, links, or signature blocks.
- Gmail label `info@sadaalarz.com` exists; mail matches `To: *@sadaalarz.com`.
- `info@sadaalarz.com` sends via Resend (domain verified) — same as other
  info@ domains.
