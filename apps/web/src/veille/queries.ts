/** Typed API access for the veille dashboard: one query/mutation set over the generated client. */

import { mutationOptions, queryOptions } from "@tanstack/react-query";

import {
  creerZone,
  derniereSynthese,
  ecrireCriteres,
  importerAnnonces,
  lancerCollecte,
  lireCriteres,
  listerAnnonces,
  listerZones,
  seriesIndicateurs,
  supprimerZone,
} from "@/api/generated";
import {
  historiquePrixAnnonce,
  lireAcces,
  listerSources,
  listerVentes,
  ouvrirAcces,
} from "@/api/generated";
import { unwrap } from "@/api/unwrap";
import type {
  CriteresLecture,
  ZoneCreation,
} from "@/api/generated/types.gen";

export type FiltresAnnonces = {
  zone_id?: number;
  prix_max?: number;
  surface_min?: number;
  pieces_min?: number;
  depuis_jours?: number;
};

export const syntheseQuery = queryOptions({
  queryKey: ["veille", "synthese"],
  queryFn: () => derniereSynthese({ throwOnError: true }).then(unwrap),
  retry: false,
});

export const zonesQuery = queryOptions({
  queryKey: ["veille", "zones"],
  queryFn: () => listerZones({ throwOnError: true }).then(unwrap),
});

export const annoncesQuery = (filtres: FiltresAnnonces) =>
  queryOptions({
    queryKey: ["veille", "annonces", filtres],
    queryFn: () =>
      listerAnnonces({
        query: { ...filtres, limit: 300 },
        throwOnError: true,
      }).then(unwrap),
  });

export const indicateursQuery = queryOptions({
  queryKey: ["veille", "indicateurs"],
  queryFn: () => seriesIndicateurs({ query: { jours: 90 }, throwOnError: true }).then(unwrap),
});

export const criteresQuery = queryOptions({
  queryKey: ["veille", "criteres"],
  queryFn: () => lireCriteres({ throwOnError: true }).then(unwrap),
});

export const creerZoneMutation = () =>
  mutationOptions({
    mutationFn: (zone: ZoneCreation) =>
      creerZone({ body: zone, throwOnError: true }).then(unwrap),
  });

export const supprimerZoneMutation = () =>
  mutationOptions({
    mutationFn: (zoneId: number) =>
      supprimerZone({ path: { zone_id: zoneId }, throwOnError: true }).then(unwrap),
  });

export const ecrireCriteresMutation = () =>
  mutationOptions({
    mutationFn: (criteres: CriteresLecture) =>
      ecrireCriteres({ body: criteres, throwOnError: true }).then(unwrap),
  });

export const lancerCollecteMutation = () =>
  mutationOptions({
    mutationFn: (dryRun: boolean) =>
      lancerCollecte({ query: { dry_run: dryRun }, throwOnError: true }).then(unwrap),
  });

export const importerAnnoncesMutation = () =>
  mutationOptions({
    mutationFn: (urls: string[]) =>
      importerAnnonces({ body: { urls }, throwOnError: true }).then(unwrap),
  });

export const ventesQuery = (filtres: FiltresVentes) =>
  queryOptions({
    queryKey: ["veille", "ventes", filtres],
    queryFn: () =>
      listerVentes({
        query: { ...filtres, limit: 500 },
        throwOnError: true,
      }).then(unwrap),
  });

export type FiltresVentes = {
  zone_id?: number;
  depuis_annee?: number;
};

export const historiqueAnnonceQuery = (annonceId: number | null) =>
  queryOptions({
    queryKey: ["veille", "annonces", annonceId, "historique"],
    queryFn: () =>
      historiquePrixAnnonce({
        query: { annonce_id: annonceId as number },
        throwOnError: true,
      }).then(unwrap),
    enabled: annonceId !== null,
  });

export const accesQuery = queryOptions({
  queryKey: ["veille", "acces"],
  queryFn: () => lireAcces({ throwOnError: true }).then(unwrap),
  retry: false,
});

export const ouvrirAccesMutation = () =>
  mutationOptions({
    mutationFn: (code: string) =>
      ouvrirAcces({ body: { code }, throwOnError: true }).then(unwrap),
  });

export const sourcesQuery = queryOptions({
  queryKey: ["veille", "sources"],
  queryFn: () => listerSources({ throwOnError: true }).then(unwrap),
  refetchInterval: 5 * 60 * 1000,
});
