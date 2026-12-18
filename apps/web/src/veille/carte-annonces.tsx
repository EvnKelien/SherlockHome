/** The offers map: a client-only Leaflet map, listings as markers, radius zones as circles. */

import { useEffect, useRef, useState } from "react";
import type { Map as LeafletMap } from "leaflet";

// Without its stylesheet Leaflet renders in fragments — tiles scattered, panes and controls
// stacked on top of each other — and its bundled assets must be re-pointed through the bundler,
// or the default marker icons resolve against the page URL and 404.
import "leaflet/dist/leaflet.css";
import iconRetinaUrl from "leaflet/dist/images/marker-icon-2x.png";
import iconShadowUrl from "leaflet/dist/images/marker-shadow.png";
import iconUrl from "leaflet/dist/images/marker-icon.png";

import type { AnnonceLecture, VenteLecture, ZoneLecture } from "@/api/generated/types.gen";

type Props = { annonces: AnnonceLecture[]; ventes?: VenteLecture[]; zones: ZoneLecture[] };

const iconeParDefaut = async () => {
  const L = await import("leaflet");
  L.Icon.Default.mergeOptions({
    iconUrl,
    iconRetinaUrl,
    shadowUrl: iconShadowUrl,
  });
  return L;
};

export const CarteAnnonces = ({ annonces, ventes = [], zones }: Props) => {
  const conteneur = useRef<HTMLDivElement>(null);
  const carte = useRef<LeafletMap | null>(null);
  const [pret, setPret] = useState(false);

  useEffect(() => {
    let annule = false;
    const initialiser = async () => {
      const L = (await iconeParDefaut()).default;
      if (annule || !conteneur.current || carte.current) {
        return;
      }
      carte.current = L.map(conteneur.current, { scrollWheelZoom: true }).setView([46.6, 2.4], 6);
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "© OpenStreetMap",
        maxZoom: 19,
      }).addTo(carte.current);
      setPret(true);
    };
    void initialiser();
    return () => {
      annule = true;
      carte.current?.remove();
      carte.current = null;
    };
  }, []);

  useEffect(() => {
    if (!pret || !carte.current) {
      return;
    }
    const dessiner = async () => {
      const L = (await iconeParDefaut()).default;
      const map = carte.current;
      if (!map) {
        return;
      }
      map.eachLayer((layer) => {
        if (!(layer instanceof L.TileLayer)) {
          map.removeLayer(layer);
        }
      });
      const bornes: Array<[number, number]> = [];
      for (const zone of zones) {
        if (zone.type_zone === "rayon" && zone.lat !== null && zone.lon !== null && zone.rayon_km) {
          L.circle([zone.lat, zone.lon], {
            radius: zone.rayon_km * 1000,
            color: "#2563eb",
            fillOpacity: 0.06,
          })
            .addTo(map)
            .bindTooltip(zone.nom);
          bornes.push([zone.lat, zone.lon]);
        }
      }
      for (const annonce of annonces) {
        if (annonce.lat === null || annonce.lon === null) {
          continue;
        }
        const prixM2 = annonce.prix_m2 ? ` · ${annonce.prix_m2} €/m²` : "";
        L.marker([annonce.lat, annonce.lon])
          .addTo(map)
          .bindPopup(
            `<strong>${annonce.prix_eur.toLocaleString("fr-FR")} €</strong>${prixM2}<br>` +
              `${annonce.surface_m2 ?? "?"} m² · ${annonce.ville ?? "?"}<br>` +
              (annonce.url
                ? `<a href="${annonce.url}" target="_blank" rel="noreferrer">Voir l'annonce</a>`
                : "")
          );
        bornes.push([annonce.lat, annonce.lon]);
      }
      for (const vente of ventes) {
        if (vente.lat === null || vente.lon === null) {
          continue;
        }
        L.circleMarker([vente.lat, vente.lon], {
          radius: 6,
          color: "#6b7280",
          fillColor: "#10b981",
          fillOpacity: 0.55,
        })
          .addTo(map)
          .bindPopup(
            `<strong>${vente.prix_eur.toLocaleString("fr-FR")} €</strong>` +
              (vente.prix_m2 ? ` · ${vente.prix_m2} €/m²` : "") +
              `<br>Vente réelle (notaire) du ${vente.date_mutation}<br>` +
              `${vente.surface_batie_m2 ?? "?"} m² · ${vente.ville ?? "?"}`
          );
        bornes.push([vente.lat, vente.lon]);
      }
      if (bornes.length > 0) {
        map.fitBounds(L.latLngBounds(bornes).pad(0.15));
      }
    };
    void dessiner();
  }, [pret, annonces, ventes, zones]);

  return (
    <div className="relative">
      <div
        ref={conteneur}
        className="h-[420px] w-full rounded-lg border border-neutral-200"
        aria-label="Carte des annonces"
      />
      <div className="absolute bottom-3 left-3 z-[500] rounded-md bg-white/95 px-3 py-2 text-xs shadow">
        <p className="flex items-center gap-2">
          <span className="inline-block h-2.5 w-2.5 rounded-full bg-blue-600" />
          Annonce en cours (prix demandé)
        </p>
        <p className="flex items-center gap-2">
          <span className="inline-block h-2.5 w-2.5 rounded-full border border-neutral-500 bg-emerald-500/60" />
          Vente passée (prix réellement payé, notaire)
        </p>
      </div>
    </div>
  );
};

export default CarteAnnonces;
