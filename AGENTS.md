# AGENTS — sadaaalarz.com

Voir `CLAUDE.md` pour les règles éditoriales (journal arabe, non-partisan,
laïque) et `TASK.md` pour l'état du projet.

## Opérations Devin

- Ajouter un article : `articles/<slug>.md` (front-matter YAML) →
  `python build.py` → commit + push. Pages republie `docs/` (build legacy).
- Ne jamais éditer `docs/` à la main — c'est généré.
- Pages : repo `canadaservcorp-tech/sadaaalarz`, source `main:/docs`,
  `build_type: legacy`, CNAME `sadaaalarz.com` dans `docs/CNAME`.
- DNS (IONOS) : records à configurer par Hicham — voir TASK.md.
- Ligne éditoriale : ton neutre, aucun parti, aucune secte. Tout changement
  de ligne éditoriale passe par Hicham.
