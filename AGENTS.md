# AGENTS — sadaalarz.com

Voir `CLAUDE.md` pour les règles éditoriales (journal arabe, non-partisan,
laïque) et `TASK.md` pour l'état du projet.

## ⚠️ Règles de contenu — décision de Hicham, 2026-12-16 (à lire avant toute publication)

Source : `devin\documents\etudes\2026-12-16-evaluation-sadaalarz.md`.

1. **Édition auto EN PAUSE.** Le workflow GitHub `Daily Auto-Articles Edition`
   et la tâche Windows `sadaaalarz-auto-articles` sont désactivés. Ne pas les
   relancer (`gh workflow enable`, `schtasks /ENABLE`) sans l'OK de Hicham.
2. **Jamais d'article écrit à partir d'un titre seul.** `auto_articles.py`
   n'envoyait que titre + média + URL : l'IA inventait des détails attribués
   aux médias. Avant de relancer : soit **revue de presse** (titre + 1-2 phrases
   + lien, page /press/), soit **texte source complet** fourni à l'IA + résumé
   fidèle + **relecture humaine** avant publication.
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
9. **À faire, ouverts** : relire les ~20 articles auto déjà publiés et corriger/
   retirer les détails invérifiables (correction publique, charte) ; choisir UN
   nom latin (proposé : « Sada Al-Arz », comme le domaine) ; Search Console +
   statistiques (connexion Google de Hicham).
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
