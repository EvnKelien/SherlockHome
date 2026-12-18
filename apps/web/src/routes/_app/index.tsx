import { queryOptions, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";

import { unwrap } from "@/api/unwrap";
import {
  annoncesGetCarte,
  collecteGetRuns,
  collectePostCollecte,
  criteresReadCritere,
  zonesGetZones,
} from "@/api/generated";

import { CarteAnnonces } from "@/components/carte-annonces";

export const Route = createFileRoute("/_app/")({
  component: Dashboard,
});

const runsQuery = queryOptions({
  queryKey: ["runs"],
  queryFn: () => unwrap(collecteGetRuns({ query: { limit: 5 } })),
});

const carteQuery = queryOptions({
  queryKey: ["carte"],
  queryFn: () => unwrap(annoncesGetCarte()),
});

const zonesQuery = queryOptions({
  queryKey: ["zones"],
  queryFn: () => unwrap(zonesGetZones()),
});

const criteresQuery = queryOptions({
  queryKey: ["criteres"],
  queryFn: () => unwrap(criteresReadCritere()),
});

function Dashboard() {
  const runs = useQuery(runsQuery);
  const carte = useQuery(carteQuery);
  const zones = useQuery(zonesQuery);
  const criteres = useQuery(criteresQuery);
  const queryClient = useQueryClient();
  const [dryRun, setDryRun] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const declencher = useMutation({
    mutationFn: (dry: boolean) =>
      unwrap(collectePostCollecte({ body: { dry_run: dry } })),
    onSuccess: (_data, dry) => {
      setMessage(dry
        ? "Test lancé : aucune écriture, regardez le résultat dans quelques minutes."
        : "Collecte lancée : le tableau de bord se mettra à jour à la fin du run.");
      void queryClient.invalidateQueries({ queryKey: ["runs"] });
    },
    onError: (error: Error) => setMessage(`Échec du lancement : ${error.message}`),
  });

  const dernierRun = runs.data?.[0];

  return (
    <div className="space-y-6">
      <section className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <p className="text-sm text-slate-500">Annonces suivies</p>
          <p className="text-2xl font-semibold">{carte.data?.length ?? "…"}</p>
        </div>
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <p className="text-sm text-slate-500">Zones surveillées</p>
          <p className="text-2xl font-semibold">{zones.data?.filter((z) => z.active).length ?? "…"}</p>
          <p className="text-xs text-slate-400">
            {criteres.data
              ? `maison · ≤ ${criteres.data.prix_max_eur.toLocaleString("fr-FR")} € · ≥ ${criteres.data.surface_min_m2} m²`
              : ""}
          </p>
        </div>
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <p className="text-sm text-slate-500">Dernière collecte</p>
          <p className="text-2xl font-semibold">{dernierRun ? dernierRun.statut : "—"}</p>
          <p className="text-xs text-slate-400">
            {dernierRun?.resume ?? "Aucun run pour l'instant"}
          </p>
        </div>
      </section>

      <section className="rounded-lg border border-slate-200 bg-white p-4">
        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() => declencher.mutate(dryRun)}
            disabled={declencher.isPending}
            className="rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-50"
          >
            {declencher.isPending ? "Lancement…" : "Collecter maintenant"}
          </button>
          <label className="flex items-center gap-2 text-sm text-slate-600">
            <input
              type="checkbox"
              checked={dryRun}
              onChange={(event) => setDryRun(event.target.checked)}
              className="size-4"
            />
            Test (aucune écriture)
          </label>
          {message ? <span className="text-sm text-slate-600">{message}</span> : null}
        </div>
        {runs.data?.length ? (
          <ul className="mt-4 space-y-1 text-sm text-slate-600">
            {runs.data.map((run) => (
              <li key={run.id ?? run.started_at} className="border-t border-slate-100 pt-1">
                <span className="font-medium text-slate-800">
                  {run.started_at ? new Date(run.started_at).toLocaleString("fr-FR") : ""}
                </span>{" "}
                · {run.dry_run ? "test" : "réel"} · {run.statut} · {run.resume || "—"}
              </li>
            ))}
          </ul>
        ) : null}
      </section>

      <section className="rounded-lg border border-slate-200 bg-white p-4">
        <h2 className="mb-3 font-medium">Carte des annonces</h2>
        <div className="h-[420px] overflow-hidden rounded-md">
          <CarteAnnonces points={carte.data ?? []} />
        </div>
      </section>
    </div>
  );
}
