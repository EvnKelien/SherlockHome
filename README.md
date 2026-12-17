# SherlockHome — veille immobilière quotidienne

Application personnelle : synthèse journalière des offres de vente de maisons sur plusieurs zones
(communes ou rayon autour d'une adresse), historique des prix, spatialisation des offres et suivi
du marché (offres, prix, ventes réelles DVF, taux bancaires).

## Architecture

- **Workflow quotidien** (`apps/worker`) : collecte multi-sources → normalisation et
  déduplication (fingerprint adresse+surface) → géocodage BAN → historique des prix →
  indicateurs par zone → synthèse IA (chiffres uniquement, jamais générés).
- **API** (`apps/api`) : zones, annonces filtrées et dédupliquées, synthèses, séries
  d'indicateurs, critères, déclenchement manuel.
- **Dashboard** (`apps/web`) : synthèse du jour, carte des offres, filtres, courbes
  annonces/DVF/taux, gestion des zones et des critères.
- **Postgres** : `zone`, `critere`, `annonce`, `historique_prix`, `vente_dvf`,
  `indicateur_marche`, `synthese_journaliere`.

## Sources

| Source | Donnée | État attendu |
| --- | --- | --- |
| DVF (files.data.gouv.fr) | ventes réelles | fiable, CSV par département |
| BAN (api-adresse.data.gouv.fr) | géocodage | fiable |
| Taux (endpoint `TAUX_IMMOBILIER_URL`) | taux moyens crédit | optionnel, à configurer |
| SeLoger, Leboncoin, PAP, Bien'ici | annonces | best effort : anti-bot fréquent, chaque source est isolée et signalée dans la synthèse |

Une source en échec n'interrompt jamais le run : elle apparaît comme silencieuse dans la synthèse.

## Commandes

- `bun run install-all` après un clone ou un changement de dépendances.
- `bun run check` avant de livrer.
- `bash tools/uv.sh run --all-packages python -m cli migrations` : applique le schéma.
- `mistral deploy` : déploie le commit poussé (API, web, worker managé, postgres).

## Planification

Le workflow `veille_immobiliere` est déclenchable à la main depuis le dashboard
(« Collecter maintenant », ou « Test » pour un dry run sans écriture), et une fois par jour via
une planification Workflows créée dans Mistral Studio (cron `0 7 * * *`, Europe/Paris).
