import { queryOptions, useQuery } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";

import { unwrap } from "@/api/unwrap";
import { indicateursGetStatsZone } from "@/api/generated";

import { Courbe } from "@/components/courbe";

export const Route = createFileRoute("/_app/marche")({
  component: Marche,
});

function statsQueryOptions(lat: number, lon: number, rayon: number) {
  return queryOptions({
    queryKey: ["dvf-stats", lat, lon, rayon],
    queryFn: () =>
      unwrap(indicateursGetStatsZone({ query: { lat, lon, rayon_m: rayon, mois_historique: 24 } })),
  });
}

interface AdresseTrouvee {
  label: string;
  lat: number;
  lon: number;
  citycode: string;
}

async function chercherAdresse(query: string): Promise<AdresseTrouvee[]> {
  const response = await fetch(
    `https://api-adresse.data.gouv.fr/search/?q=${encodeURIComponent(query)}&limit=5`,
  );
  if (!response.ok) throw new Error("La recherche d'adresse a échoué.");
  const data = (await response.json()) as {
    features: Array<{ properties: { label: string; citycode: string }; geometry: { coordinates: [number, number] } }>;
  };
  return data.features.map((f) => ({
    label: f.properties.label,
    citycode: f.properties.citycode,
    lat: f.geometry.coordinates[1],
    lon: f.geometry.coordinates[0],
  }));
}

function Marche() {
  const [adresse, setAdresse] = useState("");
  const [rayon, setRayon] = useState(1000);
  const [choisie, setChoisie] = useState<AdresseTrouvee | null>(null);
  const [resultats, setResultats] = useState<AdresseTrouvee[]>([]);
  const [erreur, setErreur] = useState<string | null>(null);
  const [rechercheEnCours, setRechercheEnCours] = useState(false);

  const stats = useQuery(statsQueryOptions(choisie?.lat ?? 0, choisie?.lon ?? 0, rayon));

  const chercher = async () => {
    setErreur(null);
    setRechercheEnCours(true);
    try {
      const trouvees = await chercherAdresse(adresse);
      setResultats(trouvees);
      if (trouvees.length > 0) setChoisie(trouvees[0]);
    } catch (e) {
      setErreur(e instanceof Error ? e.message : String(e));
    } finally {
      setRechercheEnCours(false);
    }
  };

  return (
    <div className="space-y-6">
      <section className="rounded-lg border border-slate-200 bg-white p-4">
        <h2 className="mb-1 font-medium">Statistiques de zone (ventes réelles DVF)</h2>
        <p className="mb-3 text-sm text-slate-500">
          Adresse ou commune, puis un rayon en mètres : le marché réel du secteur.
        </p>
        <div className="flex flex-wrap items-center gap-3">
          <input
            value={adresse}
            onChange={(event) => setAdresse(event.target.value)}
            placeholder="12 rue_exemple, Angers"
            className="w-72 rounded border border-slate-300 px-3 py-1.5 text-sm"
          />
          <label className="text-sm text-slate-600">
            Rayon{" "}
            <select
              value={rayon}
              onChange={(event) => setRayon(Number(event.target.value))}
              className="rounded border border-slate-300 px-2 py-1 text-sm"
            >
              {[500, 1000, 2000, 3000, 5000].map((r) => (
                <option key={r} value={r}>{r} m</option>
              ))}
            </select>
          </label>
          <button
            type="button"
            onClick={() => void chercher()}
            disabled={rechercheEnCours || !adresse}
            className="rounded-md bg-slate-900 px-4 py-1.5 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-50"
          >
            {rechercheEnCours ? "Recherche…" : "Analyser"}
          </button>
        </div>
        {resultats.length > 1 ? (
          <ul className="mt-2 space-y-1 text-sm">
            {resultats.map((r) => (
              <li key={r.label}>
                <button
                  type="button"
                  onClick={() => setChoisie(r)}
                  className={choisie?.label === r.label ? "font-semibold underline" : "text-blue-600 hover:underline"}
                >
                  {r.label}
                </button>
              </li>
            ))}
          </ul>
        ) : null}
        {erreur ? <p className="mt-2 text-sm text-red-600">{erreur}</p> : null}

        {choisie ? (
          stats.isLoading ? (
            <p className="mt-4 text-sm text-slate-500">Calcul des statistiques…</p>
          ) : stats.data ? (
            <div className="mt-4 space-y-4">
              <p className="text-sm text-slate-600">
                {choisie.label} · {rayon} m
              </p>
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="rounded border border-slate-200 p-3">
                  <p className="text-xs text-slate-500">Ventes (24 mois)</p>
                  <p className="text-xl font-semibold">{stats.data.nb_ventes}</p>
                </div>
                <div className="rounded border border-slate-200 p-3">
                  <p className="text-xs text-slate-500">Prix médian au m²</p>
                  <p className="text-xl font-semibold">
                    {stats.data.prix_m2_median ? `${stats.data.prix_m2_median.toLocaleString("fr-FR")} €` : "—"}
                  </p>
                </div>
                <div className="rounded border border-slate-200 p-3">
                  <p className="text-xs text-slate-500">Surface médiane</p>
                  <p className="text-xl font-semibold">
                    {stats.data.surface_m2_mediane ? `${stats.data.surface_m2_mediane} m²` : "—"}
                  </p>
                </div>
              </div>
              <Courbe
                points={stats.data.par_mois.map((m) => ({ label: m.mois, value: m.prix_m2_median ?? 0 }))}
                unite=" €/m²"
              />
            </div>
          ) : (
            <p className="mt-4 text-sm text-red-600">
              {stats.error instanceof Error ? stats.error.message : "Statistiques indisponibles."}
            </p>
          )
        ) : null}
      </section>
    </div>
  );
}
