import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";

import type { AnnonceLecture, VenteLecture, ZoneCreation } from "@/api/generated/types.gen";
import { CarteAnnonces } from "@/veille/carte-annonces";
import { FicheAnnonce, FicheVente } from "@/veille/fiches";
import { Legende, LineChart } from "@/veille/line-chart";
import { MarkdownSimple } from "@/veille/markdown-simple";
import {
  accesQuery,
  annoncesQuery,
  criteresQuery,
  creerZoneMutation,
  ecrireCriteresMutation,
  importerAnnoncesMutation,
  indicateursQuery,
  lancerCollecteMutation,
  ouvrirAccesMutation,
  sourcesQuery,
  supprimerZoneMutation,
  syntheseQuery,
  ventesQuery,
  zonesQuery,
  type FiltresAnnonces,
  type FiltresVentes,
} from "@/veille/queries";

const COULEURS = ["#2563eb", "#dc2626", "#059669", "#d97706", "#7c3aed"];
const COULEUR_PAR_DEFAUT = "#2563eb";

const Card = ({ titre, children }: { titre: string; children: React.ReactNode }) => (
  <section className="rounded-xl border border-neutral-200 bg-white p-5 shadow-sm">
    <h2 className="mb-3 text-lg font-semibold text-neutral-900">{titre}</h2>
    {children}
  </section>
);

const Synthese = () => {
  const { data, isError } = useQuery(syntheseQuery);
  if (isError || !data) {
    return (
      <p className="text-sm text-neutral-500">
        Pas encore de synthèse. Lancez la première collecte ci-dessus.
      </p>
    );
  }
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-4 text-sm text-neutral-600">
        <span>
          {data.nb_nouveautes} nouveauté{data.nb_nouveautes > 1 ? "s" : ""}
        </span>
        <span>{data.nb_baisses_prix} baisse(s) de prix</span>
        <span>
          sources actives: {data.sources_ok}/{data.sources_total}
        </span>
        <span className="ml-auto text-neutral-400">mise à jour: {data.date_synthese}</span>
      </div>
      <MarkdownSimple texte={data.resume_md} />
      {data.faits_marquants.length > 0 && (
        <ul className="ml-5 list-disc space-y-1 text-sm text-neutral-700">
          {data.faits_marquants.map((fait, index) => (
            <li key={index}>{fait}</li>
          ))}
        </ul>
      )}
    </div>
  );
};

const Annonces = () => {
  const { data: zones = [] } = useQuery(zonesQuery);
  const [filtres, setFiltres] = useState<FiltresAnnonces>({});
  const { data: annonces = [], isLoading } = useQuery(annoncesQuery(filtres));
  const { data: ventes = [] } = useQuery(ventesQuery({}));
  const [detail, setDetail] = useState<AnnonceLecture | null>(null);

  const champ =
    "rounded-md border border-neutral-300 px-2 py-1 text-sm focus:border-blue-500 focus:outline-none";
  const change = (cle: keyof FiltresAnnonces) => (valeur: string) =>
    setFiltres((actuels) => ({
      ...actuels,
      [cle]: valeur === "" ? undefined : Number(valeur),
    }));

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <select
          className={champ}
          value={filtres.zone_id ?? ""}
          onChange={(event) => change("zone_id")(event.target.value)}
          aria-label="Zone"
        >
          <option value="">Toutes les zones</option>
          {zones.map((zone) => (
            <option key={zone.id} value={zone.id}>
              {zone.nom}
            </option>
          ))}
        </select>
        <input
          className={champ}
          type="number"
          placeholder="Prix max €"
          value={filtres.prix_max ?? ""}
          onChange={(event) => change("prix_max")(event.target.value)}
        />
        <input
          className={champ}
          type="number"
          placeholder="Surface min m²"
          value={filtres.surface_min ?? ""}
          onChange={(event) => change("surface_min")(event.target.value)}
        />
        <input
          className={champ}
          type="number"
          placeholder="Pièces min"
          value={filtres.pieces_min ?? ""}
          onChange={(event) => change("pieces_min")(event.target.value)}
        />
        <select
          className={champ}
          value={filtres.depuis_jours ?? ""}
          onChange={(event) => change("depuis_jours")(event.target.value)}
          aria-label="Nouveautés depuis"
        >
          <option value="">Toutes les dates</option>
          <option value="1">24 h</option>
          <option value="7">7 jours</option>
          <option value="30">30 jours</option>
        </select>
      </div>
      {isLoading ? (
        <p className="text-sm text-neutral-500">Chargement…</p>
      ) : annonces.length === 0 ? (
        <p className="text-sm text-neutral-500">Aucune annonce pour ces filtres.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-neutral-200 text-left text-xs text-neutral-500">
                <th className="py-2 pr-3">Prix</th>
                <th className="py-2 pr-3">€/m²</th>
                <th className="py-2 pr-3">Surface</th>
                <th className="py-2 pr-3">Pièces</th>
                <th className="py-2 pr-3">Ville</th>
                <th className="py-2 pr-3">DPE</th>
                <th className="py-2 pr-3">Sources</th>
                <th className="py-2 pr-3">Lien</th>
              </tr>
            </thead>
            <tbody>
              {annonces.map((annonce) => (
                <tr
                  key={annonce.id}
                  className="cursor-pointer border-b border-neutral-100 hover:bg-neutral-50"
                  onClick={() => setDetail(annonce)}
                >
                  <td className="py-2 pr-3 font-medium">
                    {annonce.prix_eur.toLocaleString("fr-FR")} €
                  </td>
                  <td className="py-2 pr-3">{annonce.prix_m2 ?? "—"}</td>
                  <td className="py-2 pr-3">{annonce.surface_m2 ?? "—"} m²</td>
                  <td className="py-2 pr-3">{annonce.nb_pieces ?? "—"}</td>
                  <td className="py-2 pr-3">{annonce.ville ?? "—"}</td>
                  <td className="py-2 pr-3">{annonce.dpe ?? "—"}</td>
                  <td className="py-2 pr-3 text-neutral-500">{annonce.sources.join(", ")}</td>
                  <td className="py-2 pr-3">
                    {annonce.url && (
                      <a
                        className="text-blue-600 hover:underline"
                        href={annonce.url}
                        target="_blank"
                        rel="noreferrer"
                      >
                        Voir
                      </a>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="text-xs text-neutral-500">
        Cliquez sur une ligne pour la fiche détaillée (tous les champs, historique des prix,
        lien source). Marqueurs bleus : annonces · points verts : ventes réelles notaire.
      </p>
      <CarteAnnonces annonces={annonces} ventes={ventes} zones={zones} />
      {detail && <FicheAnnonce annonce={detail} onFermer={() => setDetail(null)} />}
    </div>
  );
};

const Ventes = () => {
  const { data: zones = [] } = useQuery(zonesQuery);
  const [filtres, setFiltres] = useState<FiltresVentes>({});
  const { data: ventes = [], isLoading } = useQuery(ventesQuery(filtres));
  const [detail, setDetail] = useState<VenteLecture | null>(null);

  const champ =
    "rounded-md border border-neutral-300 px-2 py-1 text-sm focus:border-blue-500 focus:outline-none";

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <select
          className={champ}
          value={filtres.zone_id ?? ""}
          onChange={(event) =>
            setFiltres((actuels) => ({
              ...actuels,
              zone_id: event.target.value === "" ? undefined : Number(event.target.value),
            }))
          }
          aria-label="Zone des ventes"
        >
          <option value="">Toutes les zones</option>
          {zones.map((zone) => (
            <option key={zone.id} value={zone.id}>
              {zone.nom}
            </option>
          ))}
        </select>
        <select
          className={champ}
          value={filtres.depuis_annee ?? ""}
          onChange={(event) =>
            setFiltres((actuels) => ({
              ...actuels,
              depuis_annee: event.target.value === "" ? undefined : Number(event.target.value),
            }))
          }
          aria-label="Année des ventes"
        >
          <option value="">Toutes les années</option>
          {[2026, 2025, 2024, 2023, 2022].map((annee) => (
            <option key={annee} value={annee}>
              depuis {annee}
            </option>
          ))}
        </select>
        <span className="text-xs text-neutral-500">{ventes.length} vente(s) réelle(s) DVF</span>
      </div>
      {isLoading ? (
        <p className="text-sm text-neutral-500">Chargement…</p>
      ) : ventes.length === 0 ? (
        <p className="text-sm text-neutral-500">Aucune vente notaire pour ces filtres.</p>
      ) : (
        <div className="max-h-72 overflow-y-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-neutral-200 text-left text-xs text-neutral-500">
                <th className="py-2 pr-3">Date</th>
                <th className="py-2 pr-3">Prix</th>
                <th className="py-2 pr-3">€/m²</th>
                <th className="py-2 pr-3">Surface</th>
                <th className="py-2 pr-3">Terrain</th>
                <th className="py-2 pr-3">Pièces</th>
                <th className="py-2 pr-3">Adresse</th>
              </tr>
            </thead>
            <tbody>
              {ventes.map((vente) => (
                <tr
                  key={vente.id}
                  className="cursor-pointer border-b border-neutral-100 hover:bg-neutral-50"
                  onClick={() => setDetail(vente)}
                >
                  <td className="py-2 pr-3">{vente.date_mutation}</td>
                  <td className="py-2 pr-3 font-medium">
                    {vente.prix_eur.toLocaleString("fr-FR")} €
                  </td>
                  <td className="py-2 pr-3">{vente.prix_m2 ?? "—"}</td>
                  <td className="py-2 pr-3">{vente.surface_batie_m2 ?? "—"} m²</td>
                  <td className="py-2 pr-3">{vente.surface_terrain_m2 ?? "—"} m²</td>
                  <td className="py-2 pr-3">{vente.nb_pieces ?? "—"}</td>
                  <td className="py-2 pr-3 text-neutral-500">
                    {[vente.rue, vente.ville].filter(Boolean).join(", ") || "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="text-xs text-neutral-500">
        Cliquez sur une ligne pour la fiche détaillée de la vente (prix réellement payé,
        surfaces, adresse).
      </p>
      {detail && <FicheVente vente={detail} onFermer={() => setDetail(null)} />}
    </div>
  );
};

const Historique = () => {
  const { data: series = [] } = useQuery(indicateursQuery);
  const seriesPrixM2 = series.map((serie, index) => ({
    nom: serie.zone_nom,
    couleur: COULEURS[index % COULEURS.length] ?? COULEUR_PAR_DEFAUT,
    points: serie.points.map((point) => ({
      date: point.date_snapshot,
      value: point.prix_m2_median_annonces,
    })),
  }));
  const seriesDvf = series.map((serie, index) => ({
    nom: serie.zone_nom,
    couleur: COULEURS[index % COULEURS.length] ?? COULEUR_PAR_DEFAUT,
    points: serie.points.map((point) => ({
      date: point.date_snapshot,
      value: point.prix_m2_median_dvf,
    })),
  }));
  const taux = series.flatMap((serie) => serie.points.map((point) => point.taux_20_ans));
  return (
    <div className="space-y-6">
      <div>
        <h3 className="mb-2 text-sm font-medium text-neutral-700">
          Prix médian des offres (€/m²)
        </h3>
        <LineChart series={seriesPrixM2} unite=" €" />
        <Legende series={seriesPrixM2} />
      </div>
      <div>
        <h3 className="mb-2 text-sm font-medium text-neutral-700">
          Prix médian des ventes réelles DVF (€/m²)
        </h3>
        <LineChart series={seriesDvf} unite=" €" />
        <Legende series={seriesDvf} />
      </div>
      {taux.some((valeur) => valeur !== null) && (
        <div>
          <h3 className="mb-2 text-sm font-medium text-neutral-700">
            Taux moyen du crédit 20 ans (%)
          </h3>
          <LineChart
            series={[
              {
                nom: "taux 20 ans",
                couleur: "#059669",
                points: series.flatMap((serie) =>
                  serie.points.map((point) => ({
                    date: point.date_snapshot,
                    value: point.taux_20_ans,
                  }))
                ),
              },
            ]}
            unite=" %"
          />
        </div>
      )}
    </div>
  );
};

const Zones = () => {
  const queryClient = useQueryClient();
  const { data: zones = [] } = useQuery(zonesQuery);
  const creer = useMutation(creerZoneMutation());
  const supprimer = useMutation(supprimerZoneMutation());
  const [nom, setNom] = useState("");
  const [typeZone, setTypeZone] = useState<"commune" | "rayon">("commune");
  const [codeInsee, setCodeInsee] = useState("");
  const [adresse, setAdresse] = useState("");
  const [rayonKm, setRayonKm] = useState("10");
  const [erreur, setErreur] = useState<string | null>(null);

  const soumettre = async (event: React.FormEvent) => {
    event.preventDefault();
    setErreur(null);
    const donnees: ZoneCreation =
      typeZone === "commune"
        ? { nom, type_zone: "commune", code_insee: codeInsee || null }
        : { nom, type_zone: "rayon", adresse, rayon_km: Number(rayonKm) };
    try {
      await creer.mutateAsync(donnees);
      setNom("");
      setCodeInsee("");
      setAdresse("");
      await queryClient.invalidateQueries({ queryKey: ["veille", "zones"] });
    } catch (error) {
      setErreur(error instanceof Error ? error.message : "création impossible");
    }
  };

  const champ =
    "rounded-md border border-neutral-300 px-2 py-1 text-sm focus:border-blue-500 focus:outline-none";

  return (
    <div className="space-y-4">
      <ul className="space-y-1 text-sm">
        {zones.map((zone) => (
          <li key={zone.id} className="flex items-center gap-2">
            <span className="font-medium">{zone.nom}</span>
            <span className="text-neutral-500">
              {zone.type_zone === "commune"
                ? `commune ${zone.code_insee ?? ""}`
                : `${zone.adresse ?? ""} · ${zone.rayon_km ?? "?"} km`}
            </span>
            <button
              type="button"
              className="ml-auto text-red-600 hover:underline"
              onClick={async () => {
                await supprimer.mutateAsync(zone.id);
                await queryClient.invalidateQueries({ queryKey: ["veille", "zones"] });
              }}
            >
              supprimer
            </button>
          </li>
        ))}
      </ul>
      <form className="flex flex-wrap items-center gap-2" onSubmit={soumettre}>
        <input
          className={champ}
          placeholder="Nom de la zone"
          value={nom}
          onChange={(event) => setNom(event.target.value)}
          required
        />
        <select
          className={champ}
          value={typeZone}
          onChange={(event) => setTypeZone(event.target.value as "commune" | "rayon")}
        >
          <option value="commune">Commune</option>
          <option value="rayon">Rayon</option>
        </select>
        {typeZone === "commune" ? (
          <input
            className={champ}
            placeholder="Code INSEE (facultatif)"
            value={codeInsee}
            onChange={(event) => setCodeInsee(event.target.value)}
          />
        ) : (
          <>
            <input
              className={champ}
              placeholder="Adresse du centre"
              value={adresse}
              onChange={(event) => setAdresse(event.target.value)}
              required
            />
            <input
              className={champ}
              type="number"
              min="1"
              max="100"
              placeholder="Rayon km"
              value={rayonKm}
              onChange={(event) => setRayonKm(event.target.value)}
            />
          </>
        )}
        <button
          type="submit"
          className="rounded-md bg-blue-600 px-3 py-1 text-sm font-medium text-white hover:bg-blue-700"
        >
          Ajouter
        </button>
      </form>
      {erreur && <p className="text-sm text-red-600">{erreur}</p>}
    </div>
  );
};

const ImportLiens = () => {
  const queryClient = useQueryClient();
  const importer = useMutation(importerAnnoncesMutation());
  const [texte, setTexte] = useState("");
  const [messages, setMessages] = useState<string[]>([]);

  const soumettre = async (event: React.FormEvent) => {
    event.preventDefault();
    const urls = texte
      .split(/\s+/)
      .map((url) => url.trim())
      .filter((url) => url.startsWith("http"));
    if (urls.length === 0) {
      return;
    }
    setMessages([]);
    try {
      const resultat = await importer.mutateAsync(urls);
      setMessages(
        resultat.resultats.map((r) =>
          r.ok ? `✓ ${r.url}` : `✗ ${r.url} — ${r.detail ?? "échec"}`
        )
      );
      setTexte("");
      await queryClient.invalidateQueries({ queryKey: ["veille"] });
    } catch (error) {
      setMessages([error instanceof Error ? error.message : "import impossible"]);
    }
  };

  const champ =
    "rounded-md border border-neutral-300 px-2 py-1 text-sm focus:border-blue-500 focus:outline-none";

  return (
    <form className="space-y-2" onSubmit={soumettre}>
      <textarea
        className={`${champ} w-full`}
        rows={3}
        placeholder="Collez un ou plusieurs liens d'annonce (SeLoger, Leboncoin, PAP, Bien'ici) — un par ligne"
        value={texte}
        onChange={(event) => setTexte(event.target.value)}
      />
      <div className="flex items-center gap-3">
        <button
          type="submit"
          className="rounded-md bg-blue-600 px-3 py-1 text-sm font-medium text-white hover:bg-blue-700"
          disabled={importer.isPending}
        >
          {importer.isPending ? "Import…" : "Importer"}
        </button>
        <span className="text-xs text-neutral-500">
          L'annonce est lue, géolocalisée et suivie comme les autres (prix, historique, carte).
        </span>
      </div>
      {messages.map((message, index) => (
        <p key={index} className="text-sm text-neutral-700">
          {message}
        </p>
      ))}
    </form>
  );
};

const Criteres = () => {
  const queryClient = useQueryClient();
  const { data } = useQuery(criteresQuery);
  const [valeurs, setValeurs] = useState<Record<string, string>>({});
  const enregistrer = useMutation(ecrireCriteresMutation());
  const actuels = { ...(data?.criteres ?? {}), ...valeurs };
  const CLEFS = [
    ["budget_max_eur", "Budget max (€)"],
    ["surface_min_m2", "Surface min (m²)"],
    ["terrain_min_m2", "Terrain min (m²)"],
    ["pieces_min", "Pièces min"],
    ["dpe_exclus", "DPE exclus (ex: F,G)"],
  ] as const;

  return (
    <form
      className="flex flex-wrap items-end gap-3"
      onSubmit={async (event) => {
        event.preventDefault();
        await enregistrer.mutateAsync({
          criteres: Object.fromEntries(
            CLEFS.map(([cle]) => [cle, actuels[cle] ?? ""])
          ),
        });
        await queryClient.invalidateQueries({ queryKey: ["veille", "criteres"] });
      }}
    >
      {CLEFS.map(([cle, libelle]) => (
        <label key={cle} className="flex flex-col gap-1 text-xs text-neutral-600">
          {libelle}
          <input
            className="w-36 rounded-md border border-neutral-300 px-2 py-1 text-sm focus:border-blue-500 focus:outline-none"
            value={actuels[cle] ?? ""}
            onChange={(event) => setValeurs((etat) => ({ ...etat, [cle]: event.target.value }))}
          />
        </label>
      ))}
      <button
        type="submit"
        className="rounded-md bg-blue-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-700"
      >
        Enregistrer
      </button>
    </form>
  );
};

const SOURCES_LIBELLES: Record<string, string> = {
  seloger: "SeLoger (portail)",
  leboncoin: "Leboncoin (portail)",
  pap: "PAP (portail)",
  bienici: "Bien'ici (portail)",
  orpi: "Orpi (réseau d'agences)",
  "la-reussite-immo": "La Réussite Immo (agence)",
  "cote-immobilier": "Côté Immobilier (agence)",
  "laurendeau-immobilier": "Laurendeau Immobilier (agence)",
  "la-maison-angevine": "La Maison Angevine (agence)",
  "etoile-immobiliere": "Etoile Immobilière (agence)",
  "la-visite": "La Visite (agence)",
  dvf: "Ventes réelles notaire (DVF)",
};

const Sources = () => {
  const { data: sources = [] } = useQuery(sourcesQuery);

  if (sources.length === 0) {
    return (
      <p className="text-sm text-neutral-500">
        Pas encore d'état des sources : lancez une collecte.
      </p>
    );
  }
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-neutral-200 text-left text-xs text-neutral-500">
            <th className="py-2 pr-3">Source</th>
            <th className="py-2 pr-3">État</th>
            <th className="py-2 pr-3">Collectées</th>
            <th className="py-2 pr-3">Actives</th>
            <th className="py-2 pr-3">Détail</th>
          </tr>
        </thead>
        <tbody>
          {sources.map((source) => (
            <tr key={source.source} className="border-b border-neutral-100">
              <td className="py-2 pr-3 font-medium">
                {SOURCES_LIBELLES[source.source] ?? source.source}
              </td>
              <td className="py-2 pr-3">
                {source.erreur ? (
                  <span className="rounded bg-red-100 px-2 py-0.5 text-xs font-medium text-red-700">
                    échec
                  </span>
                ) : source.nb_annonces > 0 ? (
                  <span className="rounded bg-emerald-100 px-2 py-0.5 text-xs font-medium text-emerald-700">
                    ok
                  </span>
                ) : (
                  <span className="rounded bg-neutral-100 px-2 py-0.5 text-xs font-medium text-neutral-600">
                    rien à signaler
                  </span>
                )}
              </td>
              <td className="py-2 pr-3">{source.nb_annonces}</td>
              <td className="py-2 pr-3">{source.nb_actives}</td>
              <td className="py-2 pr-3 text-xs text-neutral-500">
                {source.erreur ? source.erreur.slice(0, 120) : `collecte du ${source.date_collecte}`}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

const Collecte = () => {
  const queryClient = useQueryClient();
  const lancer = useMutation(lancerCollecteMutation());
  const [message, setMessage] = useState<string | null>(null);

  return (
    <div className="flex items-center gap-3">
      <button
        type="button"
        className="rounded-md bg-emerald-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-emerald-700"
        onClick={async () => {
          setMessage(null);
          try {
            const resultat = await lancer.mutateAsync(false);
            await queryClient.invalidateQueries({ queryKey: ["veille"] });
            setMessage(`Collecte lancée (${resultat.execution_id ?? "?"})`);
          } catch (error) {
            setMessage(error instanceof Error ? error.message : "échec du déclenchement");
          }
        }}
      >
        Collecter maintenant
      </button>
      <button
        type="button"
        className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm text-neutral-700 hover:bg-neutral-50"
        onClick={async () => {
          setMessage(null);
          try {
            const resultat = await lancer.mutateAsync(true);
            await queryClient.invalidateQueries({ queryKey: ["veille"] });
            setMessage(
              `Test collecté: ${resultat.message} — exécution ${resultat.execution_id ?? "?"}`
            );
          } catch (error) {
            setMessage(error instanceof Error ? error.message : "échec du déclenchement");
          }
        }}
      >
        Test (sans écriture)
      </button>
      {message && <span className="text-sm text-neutral-600">{message}</span>}
    </div>
  );
};

const Verrou = ({ children }: { children: React.ReactNode }) => {
  const queryClient = useQueryClient();
  const { data: acces } = useQuery(accesQuery);
  const ouvrir = useMutation(ouvrirAccesMutation());
  const [code, setCode] = useState("");
  const [erreur, setErreur] = useState<string | null>(null);

  if (!acces) {
    return <p className="p-6 text-sm text-neutral-500">Chargement…</p>;
  }
  if (!acces.protege || acces.actif) {
    return <>{children}</>;
  }
  return (
    <main className="mx-auto max-w-sm p-10">
      <form
        className="space-y-3"
        onSubmit={async (event) => {
          event.preventDefault();
          setErreur(null);
          try {
            await ouvrir.mutateAsync(code);
            await queryClient.invalidateQueries({ queryKey: ["veille", "acces"] });
          } catch (error) {
            setErreur(error instanceof Error ? error.message : "accès refusé");
          }
        }}
      >
        <h1 className="text-xl font-semibold text-neutral-900">SherlockHome</h1>
        <p className="text-sm text-neutral-600">
          Accès protégé : saisissez le code partagé par le propriétaire de la veille.
        </p>
        <input
          className="w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
          type="password"
          placeholder="Code d'accès"
          value={code}
          onChange={(event) => setCode(event.target.value)}
          required
          autoFocus
        />
        <button
          type="submit"
          className="w-full rounded-md bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700"
          disabled={ouvrir.isPending}
        >
          Entrer
        </button>
        {erreur && <p className="text-sm text-red-600">{erreur}</p>}
      </form>
    </main>
  );
};

const Dashboard = () => {
  return (
    <main className="mx-auto max-w-5xl space-y-6 p-6">
      <header className="flex flex-wrap items-center gap-4">
        <h1 className="text-2xl font-semibold text-neutral-900">
          SherlockHome — veille immobilière
        </h1>
        <div className="ml-auto">
          <Collecte />
        </div>
      </header>
      <Card titre="Synthèse du jour">
        <Synthese />
      </Card>
      <Card titre="Offres et carte">
        <Annonces />
      </Card>
      <Card titre="Ventes réelles (notaire / DVF)">
        <Ventes />
      </Card>
      <Card titre="Sources de veille">
        <Sources />
      </Card>
      <Card titre="Suivi du marché">
        <Historique />
      </Card>
      <Card titre="Zones de veille">
        <Zones />
      </Card>
      <Card titre="Import par lien">
        <ImportLiens />
      </Card>
      <Card titre="Critères d'achat">
        <Criteres />
      </Card>
    </main>
  );
};

export const Route = createFileRoute("/")({
  component: () => (
    <Verrou>
      <Dashboard />
    </Verrou>
  ),
});
