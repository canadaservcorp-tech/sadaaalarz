# TASK — sadaalarz.com

**Statut : LIVE** — https://sadaalarz.com (GitHub Pages + HTTPS)。

**Fait par Devin :**
- build.py (générateur stdlib) + 8 placeholders arabes + design presse moderne
- **Site trilingue** : `/` arabe (RTL), `/fr/` et `/en/` (LTR) ; sélecteur
  AR/FR/EN en haut. Convention : `articles/<slug>.md` = ar, `<slug>.fr.md`,
  `<slug>.en.md` (même slug = traductions liées). المطرقة reste arabe seul.
- Mail `info@sadaalarz.com` : ImprovMX (→ gmail) + Resend vérifié ;
  publication المطرقة par courriel (matraqa_mail.py + matraqa-publish.bat)
- Page وظائف (depuis `career-agent/data/jobs.db`) + barre live (météo MTL,
  horloges MTL/Beyrouth). Rafraîchie chaque jour par `run-scan.bat` (7h05).
- DNS IONOS : A @ → 185.199.108.153 (+parking records désactivés), CNAME
  www → canadaservcorp-tech.github.io
- Logo : cèdre plat en SVG (masthead + favicon)
- Préview secondaire : repo `sadaaalarz-preview` →
  https://canadaservcorp-tech.github.io/sadaaalarz-preview/ (paths préfixés)
- **SEO** : sitemap.xml + robots.txt + hreflang ar/fr/en/x-default + canonicals
  + JSON-LD (Newspaper accueil, NewsArticle articles) + meta/OG/Twitter/geo.
  Reste à faire : Search Console + GA4 + Google News (login Google de Hicham).
- **Pubs** : liste `ADS` dans build.py — rails sticky gauche/droite sur
  l'accueil (Bouclier Radon + Atelier Sur Mesure actuellement), label
  إعلان/Publicité, rel="sponsored". Vendre un slot = ajouter une entrée.
- **المطرقة quasi-instant** : Task Scheduler `sadaaalarz-matraqa-poll` toutes
  les 15 min → matraqa-poll.bat (fetch IMAP ; build+push seulement si nouveau
  courriel — matraqa_mail.py exit 42). matraqa-publish.bat = instant manuel.
- **Prêt pour agents Claude** : .claude/settings.json autorise
  `python *`/`git *`/`pip *` (y compris push) ; deny garde `.env`, `gh`, `curl`.
  Playbook complet dans CLAUDE.md (« Pour les agents Claude »).

**Attention :** le domaine réel est `sadaalarz.com` (a×2 après d),
PAS `sadaaalarz.com`. Le repo GitHub garde le nom `sadaaalarz` (cosmétique).

**Reste :** HTTPS forcé déjà actif. AAAA IONOS supprimé — vieux cache
résolveur local peut montrer l'ancien parking jusqu'à ~1h.

## Calendrier éditorial

- **Rythme : bi-hebdomadaire** — nouveaux articles toutes les 2 semaines
- Hicham envoie des suggestions de sujets → Devin rédige des brouillons
  (ar/fr/en) → Hicham révise et/ou écrit les siens
- المطرقة : quotidien (matraqa.md ou e-mail → info@sadaalarz.com),
  signé «صدى الأرز» — Hicham nommé au /masthead/ comme éditeur
- Le 7:05 AM job republie automatiquement (build + push) + poll toutes les
  15 min pour les notes envoyées par courriel (voir « Fait par Devin »)

## Subventions presse — TODO (revoir ~juin 2026)

| Programme | Quand | Pré-requis |
|---|---|---|
| Canada Periodical Fund — Aid to Publishers (digital) | intake oct-nov 2027 | 12 mois de publication + revenus $10K/an (ou dépenses édit. $5K — ethnoculturel) + masthead nommé |
| Local Journalism Initiative (News Media Canada) | printemps 2026 | embauche d'un journaliste, journalisme civique, org. enregistrée |
| Changing Narratives Fund (via LJI) | AVANT 31 mars 2027 | même — fin du programme le 2027-03-31 |
| QC aide adaptation numérique presse | appel ~juin 2026 | entreprise de presse établie |
| Crédit d'impôt QC soutien presse écrite | annuel | journalistes salariés |

**Blocage actuel :** il faut une entité légale pour le journal — voir
« Entité légale » ci-dessous.

## Enregistrements officiels — statut

| Organisme | Statut | Détail |
|---|---|---|
| **ISSN Canada** | ✅ **Soumis 2026-12-13** | « Sadaa Alarz », serial en ligne, multilingue (ar/fr/en), quotidien, éditeur « Journal Sadaa Alarz », Laval QC. Confirmation → info@sadaalarz.com. Quand l'ISSN arrive : l'ajouter dans le footer du site (« ISSN XXXX-XXXX »). Opérations réduites 24 déc–4 janv. |
| **BAnQ dépôt légal** | ✅ **Inscription soumise 2026-12-13** | Éditeur « Journal Sadaa Alarz », publications numériques gratuites. Prochaines étapes : recevoir l'accès extranet → signer la licence d'autorisation (gratuites) → déposer les publications. |
| **REQ — autre nom** | ⏳ Hicham le fait | Ajouter « Journal Sadaa Alarz » comme autre nom sous NEQ 2280629637 (mise à jour courante, gratuite) — via Mon bureau / clicSÉQUR. |
| QCJO (ARC) | Plus tard | Désignation « organisme journalistique » pour le crédit d'impôt — quand il y aura des journalistes salariés. |

## Entité légale — à faire (manuel, REQ)

**CHOIX DE HICHAM (2026-12) : entreprise individuelle, il le fait seul.**
Pas d'OBNL (besoin de 3 requérants — écarté).

Enregistrer le journal au Registraire des entreprises (registraire-entreprises.gouv.qc.ca) :
- **Entreprise individuelle « Journal Sadaa Alarz » — $41, ~10 min, en ligne**
  → « Produire une déclaration d'immatriculation — personne physique
  exploitant une entreprise individuelle » (service en ligne REQ).
- Activité : presse/édition de périodique numérique (SCIAN 511120 ou 519290).
- Nom : vérifier « Sadaa Alarz » libre dans le registre avant de payer
  (Rechercher une entreprise — gratuit). NB : sadalarz.com (a×1) existe
  déjà — autre orthographe, pas un blocage légal, mais risque de confusion.
- Hicham est PUBLIC au /masthead/ (« Hicham Zein Eddine », éditeur +
  rédacteur en chef — requis CPF). MAIS المطرقة est signée «صدى الأرز»
  (décision de Hicham : la colonne s'attribue au journal, pas à lui).
- Page /ethics/ (charte éthique ar/fr/en) ajoutée — requis subventions.
