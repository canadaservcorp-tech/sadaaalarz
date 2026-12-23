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

## ▶ Édition auto RÉACTIVÉE — robot v2 (2026-12-16, OK de Hicham)

- v2 : sources réelles + texte complet + vérification phrase par phrase + anti-copie + « Rédaction » + mention IA. Détails : CLAUDE.md règle 1.

### Historique : pause du v1 (même jour)

- Workflow GitHub `Daily Auto-Articles Edition` **désactivé** (`gh workflow enable` pour relancer) ; tâche Windows aussi désactivée.
- Raison : `auto_articles.py` n'envoie à l'IA que le **titre** de la nouvelle → l'IA invente des détails attribués aux médias (ex. « miel érectile » : « les autorités enquêtent »). Voir `documents/etudes/2026-12-16-evaluation-sadaalarz.md`.
- Avant de relancer : revue de presse (titre + 1-2 phrases + lien) OU texte source complet + relecture humaine ; signatures « Rédaction » (pas de faux bureaux Ottawa/Toronto/Beyrouth) ; relire les ~20 articles auto déjà publiés.

## Édition auto quotidienne — UNE seule source (2026-12-16, Claude)

- L'édition de 6 h tourne **seulement dans GitHub Actions** (`auto-articles.yml`).
  La tâche Windows `sadaaalarz-auto-articles` est **désactivée** : les deux
  tournaient en même temps → clone local divergé (3 en avance / 9 en retard),
  push locaux refusés (auto-articles.log 2026-12-16 18:48).
- Clone local réaligné sur origin/main ; anciens commits PC gardés dans la
  branche locale `backup/pc-editions-2026-12-16` (non poussée).
- `matraqa-poll.bat`, `matraqa-publish.bat` et la partie sadaaalarz de
  `career-agent/run-scan.bat` font maintenant `git pull --rebase --autostash`
  avant de travailler.


## 2026-12-22 — Enregistrements officiels (Devin)

- **ISSN 3111-6183** attribué par Bibliothèque et Archives Canada (courriel du
  21 déc.) — affiché dans le masthead/header/footer. Réponse de validation
  envoyée à issn@bac-lac.gc.ca le 22 déc.
- **BAnQ dépôt légal** : compte extranet éditeur (numéro de client 21836424,
  mot de passe dans le courriel « Confirmation de votre inscription » du
  21 déc., extranetediteur@banq.qc.ca). **Licence LW signée le 22 déc.**
  (signatureLicence id 27112) → sadaalarz.com inscrit au programme de collecte
  des sites Web québécois : BAnQ archive le site automatiquement, rien à
  envoyer. Contact : pubelectro@banq.qc.ca, 514 873-1101 poste 6602.
  Note : les courriels BAnQ arrivent à info@sadaalarz.com mais tombent en
  Spam dans Gmail — vérifier le dossier Spam.
## Calendrier éditorial

- **Rythme : 2 numéros/mois** — préparation vendredi + samedi (Hicham envoie
  sujets/articles/nouvelles → Devin rédige/traduit ar-fr-en), **publication
  le dimanche**. Tout contenu livré avant dimanche matin paraît ce dimanche.
- المطرقة : quotidien, **Hicham envoie uniquement depuis
  canada.servcorp@gmail.com** → info@sadaalarz.com (allowlist
  `matraqa/senders.txt`). Chaque ligne du corps = une ligne publiée.
  Poll 15 min + job 7h05 + matraqa-publish.bat instant.
- **Historique** : rien n'est supprimé — /archive/ liste tous les articles
  par mois ; git + GitHub horodatent chaque publication (preuve pour CPF) ;
  BAnQ dépôt légal archivera officiellement une fois le compte extranet actif.
- **Revue de presse** : `press_scan.py` scanne quotidiennement Google News
  (Liban/diaspora libanaise, presse canadienne) → `press/inbox.md` (file de
  revue, sources 🇨🇦 en premier) + `press/seen.tsv` (historique complet).
  Choix → `press/items.tsv` → rendus sur /press/ avec attribution source —
  titre+lien seulement (droits réservés aux médias originaux).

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

## Feuille de route 6 mois — présence, crédibilité, trafic (déc 2026 → mai 2027)

- **Mois 1 (déc)** : Search Console + GA4 + Google News (login Google de
  Hicham) ; infolettre live ; page Facebook + canal WhatsApp créés ;
  REQ autre nom ; éditions du dimanche + المطرقة quotidien en continu.
- **Mois 2 (janv)** : routine FB/WhatsApp hebdo ; inscriptions annuaires
  (Mondo Times, w3newspapers, ABYZ) ; demande NEPMCC envoyée ; Google
  Business Profile « Journal Sadaa Alarz ».
- **Mois 3 (févr)** : backlinks (orgs libanaises, échanges réciproques) ;
  republications The Conversation (CC) pour combler les trous ;
  auto-évaluation JTI (badge confiance) ; premier bilan GA4 → orienter
  le contenu vers ce qui est lu.
- **Mois 4 (mars)** : ISSN dans le footer ; dépôts BAnQ dès l'extranet
  actif ; **Changing Narratives Fund avant le 31 mars** si l'entité est
  enregistrée ; adhésion FPJQ ; démarchage partenariats diaspora.
- **Mois 5 (avr)** : reportages communautaires locaux (preuve pour CPF) ;
  poussée abonnés infolettre (chiffre = preuve d'audience) ; contenus
  saisonniers (Pâques/Ramadan).
- **Mois 6 (mai)** : préparation appel QC aide numérique (~juin) + LJI ;
  bilan trafic 6 mois ; archive = preuve de régularité pour les demandes.

## auto_articles.py — DONE (2026-12-14)
- Built by DeepSeek from SPEC-auto-articles.md; Devin fixed: SLUG regex bug
  ([A-Z]{2} -> [A-Z]+), .env path (career-agent is sibling repo), title dedup
  (same story from 2 outlets), localized credit lines (المصدر/Source :/Source:).
- Anthropic API via curl.exe, model claude-haiku-4-5-20251001, key from
  career-agent/chatbot/.env (ANTHROPIC_API_KEY).
- VERIFIED LIVE: generated 7 articles x3 langs, pushed, site now 18 articles.
- Task: sadaaalarz-auto-articles daily 6:00AM via C:\hisha-dev junction
  (register: _regtask-auto.ps1). Log: auto-articles.log, audit: auto/morning.md.

## 2026-12-17 — robot v2.1 + sync PC (Claude)
- 6 h du 17 : 1 seul article sur 6 candidats (arabe coupé, séparateur strict, règle anti-copie trop stricte).
  Corrigé en v2.1 (commit 1bb681d) : 8000 tokens, 3 essais, anti-copie 20 mots hors citations,
  + 3 flux neutres (ONU Info arabe, RFI Moyen-Orient, France 24 arabe), groupes de sujets
  multilingues (max 2 par sujet/jour). Essai à blanc : 2 à 4 articles, vérification inchangée.
- Ce matin un rebase était bloqué dans le repo local (conflit docs/feed.xml) : annulé, aligné sur
  origin. Les .bat font maintenant `pull -X theirs || rebase --abort` — jamais de rebase bloqué.
- Ouvert : aucune statistique de visites (pas d'outil installé), 0 abonné, Search Console à faire.
- Compteur de visites GoatCounter ajouté (commit 6f7f302, `COUNTER_TAG` dans build.py ; note
  confidentialité sur /ethics/). Compte créé par Hicham le 2026-12-17 (code « sadaalarz »), comptage vérifié.
  Tableau de bord : https://sadaalarz.goatcounter.com
