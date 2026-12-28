# sadaalarz.com — صدى الأرز

> **GitHub & Agent Rules:** Follow `canadaservcorp-tech/projects` (`PROJECTS.md` + `GITHUB-RULES.md`).
> Start every session with `git pull --ff-only` and `git log --oneline -10`. Never commit `.env`, secrets, `data/`, or `output/`. Never send emails or rename/delete repos without Hicham's explicit OK.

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

## ⚠️ Règles de contenu — décision de Hicham, 2026-12-16 (à lire avant toute publication)

Source : `devin\documents\etudes\2026-12-16-evaluation-sadaalarz.md`.

0. **Depuis le 2026-12-26 (demande de Hicham) : l'édition auto est HEBDOMADAIRE, le dimanche**
   (nouvelles des 7 derniers jours), et non plus quotidienne.
1. **Édition auto hebdomadaire (dimanche 6 h) = robot v2 (réactivé le 2026-12-16 avec l'OK de Hicham).**
   `auto_articles.py` v2 : flux RSS directs d'outlets neutres (CBC, Radio-Canada,
   La Presse, Le Devoir filtrés « Liban » ; France 24, RFI, Le Monde, BBC, ONU Info,
   Libnanews, The961, NNA). Texte source COMPLET obligatoire (page ou description
   RSS ≥ 300 car.), 2e passe IA qui vérifie chaque phrase contre la source
   (sinon 1 réécriture puis rejet), rejet si 12 mots copiés d'affilée, max 5/semaine
   et 2 par média, sujets diaspora en premier, pas d'étiquette confessionnelle.
   Test : `python auto_articles.py --dry-run` (écrit dans auto/preview/, ignoré
   par git). Ne pas ajouter de média lié à un parti, un camp ou un État
   (Al Jazeera, The National, Ici Beyrouth… volontairement exclus) sans OK.
2. **Jamais d'article écrit à partir d'un titre seul** (le v1 le faisait :
   l'IA inventait des détails). Ne jamais retirer la vérification ni le
   contrôle de copie du v2.
3. **Ne rien inventer.** Chaque fait doit venir de la source citée. Pas de
   citation, chiffre, enquête ou réaction qui ne soit pas dans la source.
4. **Signatures honnêtes.** « Rédaction » / « هيئة التحرير ». Pas de faux
   bureaux (« — Ottawa / Toronto / Beyrouth / Montréal ») sans correspondant réel.
   Si l'IA aide : mention « Résumé préparé avec l'aide de l'IA à partir de
   [média], revu par la rédaction » — seulement si quelqu'un relit vraiment.
5. **Mission : Liban + Libanais du Canada.** Viser 70 % du contenu. Pas de
   faits divers québécois sans lien avec la communauté. Respecter les sections
   (« Activités » = activités communautaires, pas Hydro-Québec).
6. **المطرقة : pas de rumeur sur une personne identifiable** (clergé, élus,
   notables), même sans nom. Critiquer idées, politiques, institutions —
   conforme à la charte (« jamais les personnes »).
7. **Équilibre communautaire.** Événements, répertoire et couverture : toutes
   les communautés libanaises, sans surreprésenter un lieu de culte.
8. **Pubs des entreprises de Hicham** (Bouclier Radon, Atelier Sur Mesure) :
   ajouter « entreprise liée à l'éditeur » et corriger la phrase de la charte
   « aucune affiliation commerciale » (proposer le texte à Hicham).
9. **Revue des anciens articles — FAITE le 2026-12-16** : 20 articles du robot v1
   réduits aux faits du titre + note « Correction (16 décembre 2026) » ;
   4 textes d'exemple (faux témoignages, faux bureaux, dates avant le lancement :
   kanada-tawlif, lebanon-iqtisad, mujtamaa-madrasa-arabiyya, mujtamaa-tatawwu)
   **retirés** avec avis public à la même URL ; ne pas les republier.
   Reste ouvert : relecture humaine des 3 synthèses de Devin
   (lebanon-street-vs-gov, us-disarmament-lebanon, us-tps-lebanese-diaspora) ;
   (note المطرقة du 2026-12-14 sur « المطران » retirée le 2026-12-16, OK Hicham) ;
   UN nom latin (« Sada Al-Arz ») ; Search Console + statistiques.
10. **Repo local** : il peut diverger de GitHub. Toujours `git status -sb` puis
    `git pull --rebase --autostash` avant de travailler ; ne jamais résoudre
    à l'aveugle un conflit sur `docs/` (généré) — rebâtir avec `build.py`.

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

## Pour les agents Claude — flux complet autorisé

Tu peux exécuter tout le cycle de publication (allow dans `.claude/settings.json`) :

```bash
python matraqa_mail.py   # lit info@sadaalarz.com via IMAP -> matraqa.md (exit 42 si nouveau)
python build.py          # génère docs/ (ar / + fr/ + en/, sitemap, SEO)
git add -A && git commit -m "..." && git push   # GitHub Pages publie docs/ en ~5 min
```

- **Articles** : `articles/<slug>.md` (ar), `<slug>.fr.md`, `<slug>.en.md`
  (même slug = traductions liées). Front-matter : title, section, date,
  author, summary. Sections : politics | society | activities |
  lebanese-canada | lebanon | opinion.
- **المطرقة** : `matraqa.md`, sections `## AAAA-MM-JJ` (récent en haut).
  Signé « صدى الأرز » — jamais de nom de personne dans la colonne.
- **Pubs** : liste `ADS` dans `build.py` (rails gauche/droite de l'accueil).
- **Poll auto** : Task Scheduler `sadaaalarz-matraqa-poll` toutes les 15 min
  (matraqa-poll.bat). `matraqa-publish.bat` = instant manuel.
- Ne jamais éditer `docs/` à la main — généré par build.py.
- Éditorial : non-partisan, laïque, «نقدٌ بلا إهانة» — voir /ethics/.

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
