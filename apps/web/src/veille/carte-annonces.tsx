/** The offers map: a client-only Leaflet map, listings as markers, radius zones as circles. */

import { useEffect, useRef, useState } from "react";
import type { Map as LeafletMap } from "leaflet";

import type { AnnonceLecture, ZoneLecture } from "@/api/generated/types.gen";

type Props = { annonces: AnnonceLecture[]; zones: ZoneLecture[] };

export const CarteAnnonces = ({ annonces, zones }: Props) => {
  const conteneur = useRef<HTMLDivElement>(null);
  const carte = useRef<LeafletMap | null>(null);
  const [pret, setPret] = useState(false);

  useEffect(() => {
    let annule = false;
    const initialiser = async () => {
      const L = (await import("leaflet")).default;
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
      const L = (await import("leaflet")).default;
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
      if (bornes.length > 0) {
        map.fitBounds(L.latLngBounds(bornes).pad(0.15));
      }
    };
    void dessiner();
  }, [pret, annonces, zones]);

  return (
    <div
      ref={conteneur}
      className="h-[420px] w-full rounded-lg border border-neutral-200"
      aria-label="Carte des annonces"
    />
  );
};

export default CarteAnnonces;
