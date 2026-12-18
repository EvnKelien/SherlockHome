# SherlockHome — veille immobilière quotidienne

Application personnelle : chaque matin à 7 h (Europe/Paris), collecte des annonces de maisons
sur les sites des agences choisies, filtrage selon les critères, cartographie, historique des
prix, suivi des taux de prêt et statistiques de marché par zone (communes ou rayon autour
d'une adresse) à partir des ventes réelles DVF. Un e-mail récapitulatif est envoyé chaque jour.

## Architecture

- **Workflow quotidien** (`apps/worker`, workflow `veille_immobiliere`) :
  1. collecte des annonces sur chaque source activée,
  2. enrichissement (détail de chaque annonce : surface terrain, DPE…),
  3. géocodage BAN (adresse → latitude/longitude),
  4. filtrage selon les critères + enregistrement (annonce, historique de prix,
     annonces absentes marquées inactives),
  5. collecte des taux de prêt (baromètre meilleurtaux),
  6. import des ventes réelles DVF (data.gouv) par commune,
  7. envoi de l'e-mail récapitulatif (Mailjet),
  8. trace du run dans `collecte_run`.
  Un mode `dry_run` (bouton « Test » du dashboard) fait tout sans rien écrire ni envoyer.
- **API** (`apps/api`) : zones, critères, sources, annonces (+ points carte, historique de
  prix par annonce), indicateurs (taux, stats DVF), déclenchement manuel et runs.
- **Dashboard** (`apps/web`) : tableau de bord (stats du jour, carte, lancement manuel),
  annonces (tableau + courbe des taux), marché (recherche d'adresse + rayon, stats DVF,
  prix au m² par mois), réglages (critères, zones, sources).
- **Postgres** : `zone`, `critere`, `source`, `annonce`, `historique_prix`, `vente_dvf`,
  `taux_pret`, `collecte_run`.

## Sources

| Source | Donnée | Ajout |
| --- | --- | --- |
| La Visite (lavisite.immo) | annonces | par défaut |
| l'Adresse Angers (ladresse.com) | annonces | par défaut |
| BAN (api-adresse.data.gouv.fr) | géocodage | automatique |
| DVF (files.data.gouv.fr) | ventes réelles | automatique |
| meilleurtaux.com (baromètre) | taux de crédit | automatique |

D'autres sites d'agences s'ajoutent depuis le dashboard, onglet **Réglages → Sources**
(un scraper correspondant doit exister dans `apps/worker/src/worker/scrapers/`).

## Configuration

Variables d'environnement (voir `.env.example`) :

- `EMAIL_RECIPIENT` / `EMAIL_FROM` : destinataire et expéditeur de l'e-mail quotidien.
- `MAILJET_API_KEY` / `MAILJET_SECRET_KEY` : secrets workspace Mailjet (e-mails).
- `TAUX_IMMOBILIER_URL` : page des taux (baromètre meilleurtaux par défaut).

Critères par défaut (modifiables dans l'app, onglet Réglages) : prix ≤ 330 000 €,
surface ≥ 100 m², terrain ≥ 200 m², maisons uniquement, neuf exclu.
Zones par défaut : Angers, Trélazé, Beaucouzé.

## Commandes

- `bun run install-all` après un clone ou un changement de dépendances.
- `bun run check` avant de livrer.
- `bunx nx run worker:test` : tests du worker (scrapers + filtrage).
- `bash tools/uv.sh run --all-packages python -m cli migrations` : applique le schéma.
- `mistral deploy` : déploie le commit poussé (API, web, worker managé, postgres).

## Planification

Le workflow `veille_immobiliere` est déclenchable à la main depuis le dashboard
(« Collecter maintenant », ou « Test » pour un dry run sans écriture), et une fois par jour via
une planification Workflows créée dans Mistral Studio (cron `0 7 * * *`, Europe/Paris).
