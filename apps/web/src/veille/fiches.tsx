/** The detail sheets: one modal per result kind, every field the API exposes. */

import { useQuery } from "@tanstack/react-query";

import type { AnnonceLecture, VenteLecture } from "@/api/generated/types.gen";
import { historiqueAnnonceQuery } from "@/veille/queries";

const Modale = ({
  titre,
  onFermer,
  children,
}: {
  titre: string;
  onFermer: () => void;
  children: React.ReactNode;
}) => (
  <div
    className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
    role="dialog"
    aria-modal="true"
    aria-label={titre}
    onClick={onFermer}
  >
    <div
      className="max-h-[85vh] w-full max-w-lg overflow-y-auto rounded-xl bg-white p-5 shadow-xl"
      onClick={(event) => event.stopPropagation()}
    >
      <div className="mb-3 flex items-center gap-3">
        <h3 className="text-lg font-semibold text-neutral-900">{titre}</h3>
        <button
          type="button"
          className="ml-auto rounded-md px-2 py-1 text-sm text-neutral-500 hover:bg-neutral-100"
          onClick={onFermer}
        >
          Fermer
        </button>
      </div>
      {children}
    </div>
  </div>
);

const Ligne = ({ cle, valeur }: { cle: string; valeur: React.ReactNode }) => (
  <div className="flex justify-between gap-4 border-b border-neutral-100 py-1.5 text-sm">
    <span className="text-neutral-500">{cle}</span>
    <span className="text-right font-medium text-neutral-800">{valeur}</span>
  </div>
);

const eur = (valeur: number | null | undefined) =>
  valeur === null || valeur === undefined ? "—" : `${valeur.toLocaleString("fr-FR")} €`;

export const FicheAnnonce = ({
  annonce,
  onFermer,
}: {
  annonce: AnnonceLecture;
  onFermer: () => void;
}) => {
  const { data: historique = [] } = useQuery(historiqueAnnonceQuery(annonce.id));
  return (
    <Modale titre={annonce.titre ?? "Annonce"} onFermer={onFermer}>
      <div>
        <Ligne cle="Prix" valeur={eur(annonce.prix_eur)} />
        <Ligne cle="Prix / m²" valeur={annonce.prix_m2 ? `${annonce.prix_m2} €` : "—"} />
        <Ligne cle="Surface" valeur={annonce.surface_m2 ? `${annonce.surface_m2} m²` : "—"} />
        <Ligne cle="Terrain" valeur={annonce.terrain_m2 ? `${annonce.terrain_m2} m²` : "—"} />
        <Ligne cle="Pièces" valeur={annonce.nb_pieces ?? "—"} />
        <Ligne cle="DPE" valeur={annonce.dpe ?? "—"} />
        <Ligne cle="Ville" valeur={annonce.ville ?? "—"} />
        <Ligne cle="Rue" valeur={annonce.rue ?? "—"} />
        <Ligne cle="Sources" valeur={annonce.sources.join(", ")} />
        <Ligne cle="Statut" valeur={annonce.statut === "active" ? "active" : "retirée"} />
        <Ligne cle="Première observation" valeur={annonce.premiere_observation.slice(0, 10)} />
        <Ligne cle="Dernière observation" valeur={annonce.derniere_observation.slice(0, 10)} />
      </div>
      {historique.length > 1 && (
        <div className="mt-4">
          <h4 className="mb-1 text-sm font-medium text-neutral-700">Historique des prix</h4>
          <ul className="space-y-1 text-sm text-neutral-700">
            {historique.map((observation, index) => (
              <li key={index} className="flex justify-between">
                <span className="text-neutral-500">{observation.date_observation.slice(0, 10)}</span>
                <span>
                  {observation.prix_eur.toLocaleString("fr-FR")} €
                  {observation.variation_pct !== null && (
                    <span
                      className={
                        (observation.variation_pct ?? 0) < 0 ? "text-emerald-600" : "text-red-600"
                      }
                    >
                      {" "}
                      ({observation.variation_pct > 0 ? "+" : ""}
                      {observation.variation_pct} %)
                    </span>
                  )}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
      {annonce.url && (
        <a
          className="mt-4 inline-block rounded-md bg-blue-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-700"
          href={annonce.url}
          target="_blank"
          rel="noreferrer"
        >
          Voir l'annonce source
        </a>
      )}
    </Modale>
  );
};

export const FicheVente = ({
  vente,
  onFermer,
}: {
  vente: VenteLecture;
  onFermer: () => void;
}) => (
  <Modale titre={`Vente réelle du ${vente.date_mutation}`} onFermer={onFermer}>
    <div>
      <Ligne cle="Prix payé" valeur={eur(vente.prix_eur)} />
      <Ligne cle="Prix / m²" valeur={vente.prix_m2 ? `${vente.prix_m2} €` : "—"} />
      <Ligne
        cle="Surface bâtie"
        valeur={vente.surface_batie_m2 ? `${vente.surface_batie_m2} m²` : "—"}
      />
      <Ligne
        cle="Terrain"
        valeur={vente.surface_terrain_m2 ? `${vente.surface_terrain_m2} m²` : "—"}
      />
      <Ligne cle="Pièces" valeur={vente.nb_pieces ?? "—"} />
      <Ligne cle="Type" valeur={vente.type_bien} />
      <Ligne cle="Adresse" valeur={vente.rue ?? "—"} />
      <Ligne cle="Ville" valeur={vente.ville ?? "—"} />
      <Ligne cle="Code INSEE" valeur={vente.code_insee ?? "—"} />
      <Ligne cle="Référence mutation" valeur={vente.id_mutation ?? "—"} />
    </div>
    <p className="mt-3 text-xs text-neutral-500">
      Donnée publique DVF (demandes de valeurs foncières) : le prix réellement payé, sans
      lien annonce.
    </p>
  </Modale>
);
