import { queryOptions, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import { unwrap } from "@/api/unwrap";
import {
  criteresReadCritere,
  criteresWriteCritere,
  sourcesGetSources,
  sourcesPatchSource,
  sourcesPostSource,
  sourcesRemoveSource,
  zonesGetZones,
  zonesPostZone,
  zonesPutZone,
  zonesRemoveZone,
} from "@/api/generated";

export const Route = createFileRoute("/_app/reglages")({
  component: Reglages,
});

const criteresQuery = queryOptions({
  queryKey: ["criteres"],
  queryFn: () => unwrap(criteresReadCritere()),
});

const zonesQuery = queryOptions({
  queryKey: ["zones"],
  queryFn: () => unwrap(zonesGetZones()),
});

const sourcesQuery = queryOptions({
  queryKey: ["sources"],
  queryFn: () => unwrap(sourcesGetSources()),
});

function Reglages() {
  const queryClient = useQueryClient();
  const criteres = useQuery(criteresQuery);
  const zones = useQuery(zonesQuery);
  const sources = useQuery(sourcesQuery);

  const invalider = () => {
    void queryClient.invalidateQueries({ queryKey: ["criteres"] });
    void queryClient.invalidateQueries({ queryKey: ["zones"] });
    void queryClient.invalidateQueries({ queryKey: ["sources"] });
  };

  const [prixMax, setPrixMax] = useState(330_000);
  const [surfaceMin, setSurfaceMin] = useState(100);
  const [terrainMin, setTerrainMin] = useState(200);
  const [neufAutorise, setNeufAutorise] = useState(false);

  useEffect(() => {
    if (criteres.data) {
      setPrixMax(criteres.data.prix_max_eur);
      setSurfaceMin(criteres.data.surface_min_m2);
      setTerrainMin(criteres.data.terrain_min_m2 ?? 0);
      setNeufAutorise(criteres.data.neuf_autorise);
    }
  }, [criteres.data]);

  const sauverCriteres = useMutation({
    mutationFn: () =>
      unwrap(
        criteresWriteCritere({
          body: {
            id: 1,
            type_bien: criteres.data?.type_bien ?? "maison",
            prix_max_eur: prixMax,
            surface_min_m2: surfaceMin,
            terrain_min_m2: terrainMin > 0 ? terrainMin : null,
            neuf_autorise: neufAutorise,
            date_modification: new Date().toISOString(),
          },
        }),
      ),
    onSuccess: () => {
      invalider();
      window.alert("Critères enregistrés : ils s'appliqueront à la collecte de demain.");
    },
  });

  const ajouterZone = useMutation({
    mutationFn: (body: { nom: string; type_zone: string; rayon_m?: number }) =>
      unwrap(zonesPostZone({ body })),
    onSuccess: () => invalider(),
  });

  const basculerZone = useMutation({
    mutationFn: (zone: { id: number; active: boolean } & Record<string, unknown>) =>
      unwrap(zonesPutZone({ path: { zone_id: zone.id }, body: zone as never })),
    onSuccess: () => invalider(),
  });

  const supprimerZone = useMutation({
    mutationFn: (zoneId: number) =>
      unwrap(zonesRemoveZone({ path: { zone_id: zoneId } })),
    onSuccess: () => invalider(),
  });

  const [nouvelleZone, setNouvelleZone] = useState("");
  const [nouvelleSource, setNouvelleSource] = useState({ nom: "", scraper: "lavisite", url: "" });

  const ajouterSource = useMutation({
    mutationFn: () =>
      unwrap(
        sourcesPostSource({
          body: {
            nom: nouvelleSource.nom,
            scraper: nouvelleSource.scraper,
            url_recherche: nouvelleSource.url,
            active: true,
          },
        }),
      ),
    onSuccess: () => {
      setNouvelleSource({ nom: "", scraper: "lavisite", url: "" });
      invalider();
    },
  });

  const basculerSource = useMutation({
    mutationFn: (source: { id: number; active: boolean; nom: string; url_recherche: string }) =>
      unwrap(sourcesPatchSource({ path: { source_id: source.id }, body: source })),
    onSuccess: () => invalider(),
  });

  const supprimerSource = useMutation({
    mutationFn: (sourceId: number) => unwrap(sourcesRemoveSource({ path: { source_id: sourceId } })),
    onSuccess: () => invalider(),
  });

  return (
    <div className="space-y-6">
      <section className="rounded-lg border border-slate-200 bg-white p-4">
        <h2 className="mb-3 font-medium">Critères de filtrage</h2>
        <div className="flex flex-wrap items-end gap-4 text-sm">
          <label>
            Budget max (€)
            <input
              type="number"
              value={prixMax}
              onChange={(e) => setPrixMax(Number(e.target.value))}
              className="ml-2 w-32 rounded border border-slate-300 px-2 py-1"
            />
          </label>
          <label>
            Surface min (m²)
            <input
              type="number"
              value={surfaceMin}
              onChange={(e) => setSurfaceMin(Number(e.target.value))}
              className="ml-2 w-20 rounded border border-slate-300 px-2 py-1"
            />
          </label>
          <label>
            Terrain min (m², 0 = indifférent)
            <input
              type="number"
              value={terrainMin}
              onChange={(e) => setTerrainMin(Number(e.target.value))}
              className="ml-2 w-20 rounded border border-slate-300 px-2 py-1"
            />
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={neufAutorise}
              onChange={(e) => setNeufAutorise(e.target.checked)}
              className="size-4"
            />
            Accepter le neuf
          </label>
          <button
            type="button"
            onClick={() => sauverCriteres.mutate()}
            disabled={sauverCriteres.isPending}
            className="rounded-md bg-slate-900 px-4 py-1.5 font-medium text-white hover:bg-slate-700 disabled:opacity-50"
          >
            Enregistrer
          </button>
        </div>
      </section>

      <section className="rounded-lg border border-slate-200 bg-white p-4">
        <h2 className="mb-3 font-medium">Zones surveillées</h2>
        <ul className="mb-3 divide-y divide-slate-100 text-sm">
          {(zones.data ?? []).map((zone) => (
            <li key={zone.id} className="flex flex-wrap items-center gap-3 py-1.5">
              <span className="font-medium">{zone.nom}</span>
              <span className="text-slate-500">
                {zone.type_zone === "rayon" ? `rayon ${zone.rayon_m} m` : "commune"}
              </span>
              <span className={zone.active ? "text-green-700" : "text-slate-400"}>
                {zone.active ? "active" : "en pause"}
              </span>
              <button
                type="button"
                className="text-blue-600 hover:underline"
                onClick={() => basculerZone.mutate({ ...zone, active: !zone.active })}
              >
                {zone.active ? "Mettre en pause" : "Réactiver"}
              </button>
              <button
                type="button"
                className="text-red-600 hover:underline"
                onClick={() => {
                  if (window.confirm(`Supprimer la zone « ${zone.nom} » ?`)) supprimerZone.mutate(zone.id ?? 0);
                }}
              >
                Supprimer
              </button>
            </li>
          ))}
        </ul>
        <div className="flex flex-wrap items-center gap-2 text-sm">
          <input
            value={nouvelleZone}
            onChange={(e) => setNouvelleZone(e.target.value)}
            placeholder="Nom de commune (ex. Avrillé)"
            className="w-64 rounded border border-slate-300 px-2 py-1"
          />
          <button
            type="button"
            onClick={() => {
              if (nouvelleZone.trim()) {
                ajouterZone.mutate({ nom: nouvelleZone.trim(), type_zone: "commune" });
                setNouvelleZone("");
              }
            }}
            className="rounded-md border border-slate-300 px-3 py-1 hover:bg-slate-100"
          >
            Ajouter la commune
          </button>
        </div>
      </section>

      <section className="rounded-lg border border-slate-200 bg-white p-4">
        <h2 className="mb-1 font-medium">Sources (sites d'agences)</h2>
        <p className="mb-3 text-xs text-slate-500">
          Exemples d'URL de recherche : La Visite « …/nos-biens-achat-vente-location-gestion-locative/?f_where=Angers »
          · l'Adresse « …/recherche/achat/maison/angers-49100 »
        </p>
        <ul className="mb-3 divide-y divide-slate-100 text-sm">
          {(sources.data ?? []).map((source) => (
            <li key={source.id} className="flex flex-wrap items-center gap-3 py-1.5">
              <span className="font-medium">{source.nom}</span>
              <span className="text-slate-500">{source.scraper}</span>
              <a href={source.url_recherche} target="_blank" rel="noreferrer" className="max-w-xs truncate text-blue-600 hover:underline">
                {source.url_recherche}
              </a>
              <span className={
                source.dernier_etat === "ok" ? "text-green-700"
                : source.dernier_etat === "erreur" ? "text-red-600"
                : "text-slate-400"}>
                {source.dernier_etat ?? "jamais collectée"}
              </span>
              <button
                type="button"
                className="text-blue-600 hover:underline"
                onClick={() =>
                  basculerSource.mutate({
                    id: source.id ?? 0,
                    active: !source.active,
                    nom: source.nom,
                    url_recherche: source.url_recherche,
                  })
                }
              >
                {source.active ? "Mettre en pause" : "Réactiver"}
              </button>
              <button
                type="button"
                className="text-red-600 hover:underline"
                onClick={() => {
                  if (window.confirm(`Supprimer la source « ${source.nom} » ?`)) supprimerSource.mutate(source.id ?? 0);
                }}
              >
                Supprimer
              </button>
            </li>
          ))}
        </ul>
        <div className="flex flex-wrap items-center gap-2 text-sm">
          <input
            value={nouvelleSource.nom}
            onChange={(e) => setNouvelleSource({ ...nouvelleSource, nom: e.target.value })}
            placeholder="Nom du site"
            className="w-40 rounded border border-slate-300 px-2 py-1"
          />
          <select
            value={nouvelleSource.scraper}
            onChange={(e) => setNouvelleSource({ ...nouvelleSource, scraper: e.target.value })}
            className="rounded border border-slate-300 px-2 py-1"
          >
            <option value="lavisite">La Visite</option>
            <option value="ladresse">l'Adresse</option>
          </select>
          <input
            value={nouvelleSource.url}
            onChange={(e) => setNouvelleSource({ ...nouvelleSource, url: e.target.value })}
            placeholder="URL de recherche des maisons"
            className="w-96 rounded border border-slate-300 px-2 py-1"
          />
          <button
            type="button"
            onClick={() => {
              if (nouvelleSource.nom.trim() && nouvelleSource.url.trim()) ajouterSource.mutate();
            }}
            className="rounded-md border border-slate-300 px-3 py-1 hover:bg-slate-100"
          >
            Ajouter
          </button>
        </div>
        {ajouterSource.error ? (
          <p className="mt-2 text-sm text-red-600">{(ajouterSource.error as Error).message}</p>
        ) : null}
      </section>
    </div>
  );
}
