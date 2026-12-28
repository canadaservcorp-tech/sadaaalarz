# AGENTS — sadaalarz.com

Voir `CLAUDE.md` pour les règles éditoriales (journal arabe, non-partisan,
laïque) et `TASK.md` pour l'état du projet.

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

## Opérations Devin

- Ajouter un article : `articles/<slug>.md` (front-matter YAML) →
  `python build.py` → commit + push. Pages republie `docs/` (build legacy).
- Ne jamais éditer `docs/` à la main — c'est généré.
- Pages : repo `canadaservcorp-tech/sadaaalarz`, source `main:/docs`,
  `build_type: legacy`, CNAME `sadaalarz.com` dans `docs/CNAME`.
- DNS (IONOS) : records à configurer par Hicham — voir TASK.md.
- Ligne éditoriale : ton neutre, aucun parti, aucune secte. Tout changement
  de ligne éditoriale passe par Hicham.
