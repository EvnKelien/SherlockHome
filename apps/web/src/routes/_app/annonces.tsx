import { queryOptions, useQuery } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";

import { unwrap } from "@/api/unwrap";
import { annoncesGetAnnonces, indicateursGetTaux } from "@/api/generated";

import { Courbe } from "@/components/courbe";

export const Route = createFileRoute("/_app/annonces")({
  component: Annonces,
});

const annoncesQuery = queryOptions({
  queryKey: ["annonces"],
  queryFn: () => unwrap(annoncesGetAnnonces({ query: { limit: 300 } })),
});

const tauxQuery = queryOptions({
  queryKey: ["taux"],
  queryFn: () => unwrap(indicateursGetTaux({ query: { limit: 180 } })),
});

function Annonces() {
  const annonces = useQuery(annoncesQuery);
  const taux = useQuery(tauxQuery);
  const [commune, setCommune] = useState("");
  const communes = [...new Set((annonces.data ?? []).map((a) => a.annonce.commune))].sort();
  const visibles = (annonces.data ?? []).filter(
    (a) => !commune || a.annonce.commune === commune,
  );

  return (
    <div className="space-y-6">
      <section className="rounded-lg border border-slate-200 bg-white p-4">
        <div className="mb-3 flex flex-wrap items-center gap-3">
          <h2 className="font-medium">Annonces suivies</h2>
          <label className="text-sm text-slate-600">
            Commune{" "}
            <select
              value={commune}
              onChange={(event) => setCommune(event.target.value)}
              className="rounded border border-slate-300 px-2 py-1 text-sm"
            >
              <option value="">Toutes</option>
              {communes.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </label>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-slate-500">
              <tr>
                <th className="py-1 pr-3">Titre</th>
                <th className="py-1 pr-3">Commune</th>
                <th className="py-1 pr-3">Prix</th>
                <th className="py-1 pr-3">Surface</th>
                <th className="py-1 pr-3">Terrain</th>
                <th className="py-1 pr-3">Pièces</th>
                <th className="py-1 pr-3">Vue depuis</th>
                <th className="py-1 pr-3">Source</th>
              </tr>
            </thead>
            <tbody>
              {visibles.map(({ annonce, source_nom }) => (
                <tr key={annonce.id} className="border-t border-slate-100">
                  <td className="py-1.5 pr-3">
                    <a href={annonce.url} target="_blank" rel="noreferrer" className="text-blue-600 hover:underline">
                      {annonce.titre || annonce.url}
                    </a>
                  </td>
                  <td className="py-1.5 pr-3">{annonce.commune}</td>
                  <td className="py-1.5 pr-3">{annonce.prix_eur?.toLocaleString("fr-FR")} €</td>
                  <td className="py-1.5 pr-3">{annonce.surface_m2 ?? "?"} m²</td>
                  <td className="py-1.5 pr-3">{annonce.terrain_m2 ?? "non précisé"}</td>
                  <td className="py-1.5 pr-3">{annonce.nb_pieces ?? "?"}</td>
                  <td className="py-1.5 pr-3">
                    {annonce.premiere_vue ? new Date(annonce.premiere_vue).toLocaleDateString("fr-FR") : ""}
                  </td>
                  <td className="py-1.5 pr-3">{source_nom}</td>
                </tr>
              ))}
              {visibles.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-3 text-slate-500">
                    Aucune annonce pour l'instant. Lancez une collecte depuis le tableau de bord.
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </section>

      <section className="rounded-lg border border-slate-200 bg-white p-4">
        <h2 className="mb-3 font-medium">Taux de prêt immobilier</h2>
        <Courbe
          points={(taux.data ?? []).map((t) => ({
            label: t.date_observation,
            value: t.taux_20_ans ?? t.taux_15_ans ?? 0,
          }))}
          unite=" %"
        />
        {taux.data?.length ? (
          <p className="mt-2 text-sm text-slate-600">
            Dernier relevé : 15 ans {taux.data[taux.data.length - 1].taux_15_ans ?? "?"} % · 20 ans{" "}
            {taux.data[taux.data.length - 1].taux_20_ans ?? "?"} % · 25 ans{" "}
            {taux.data[taux.data.length - 1].taux_25_ans ?? "?"} %
          </p>
        ) : null}
      </section>
    </div>
  );
}
