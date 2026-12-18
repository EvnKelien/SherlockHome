import { MapContainer, Marker, Popup, TileLayer } from "react-leaflet";
import L from "leaflet";

import "leaflet/dist/leaflet.css";

import type { PointCarte } from "./carte-annonces";

export function CarteLeaflet({ points }: { points: PointCarte[] }) {
  const centre: [number, number] = points.length
    ? [points[0].latitude ?? 47.47, points[0].longitude ?? -0.55]
    : [47.4736, -0.5542];

  return (
    <MapContainer center={centre} zoom={11} scrollWheelZoom className="h-full w-full">
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {points.map((point) => (
        <Marker
          key={point.id}
          position={[point.latitude ?? 0, point.longitude ?? 0]}
          icon={iconeAvecPrix(point)}
        >
          <Popup>
            <strong>{point.titre || point.commune}</strong>
            <br />
            {point.prix_eur ? `${point.prix_eur.toLocaleString("fr-FR")} €` : "prix inconnu"}
            {point.surface_m2 ? ` · ${point.surface_m2} m²` : ""}
            {point.terrain_m2 ? ` · terrain ${point.terrain_m2} m²` : " · terrain non précisé"}
            <br />
            <span className="text-xs text-slate-500">
              {point.source_nom} · {point.precision_geo === "adresse" ? "adresse précise" : "centre de commune"}
            </span>
            <br />
            <a href={point.url} target="_blank" rel="noreferrer" className="text-blue-600 underline">
              Voir l'annonce
            </a>
          </Popup>
        </Marker>
      ))}
    </MapContainer>
  );
}

function iconeAvecPrix(point: PointCarte): L.DivIcon {
  const texte = point.prix_eur ? `${Math.round(point.prix_eur / 1000)}k €` : "? €";
  return L.divIcon({
    className: "",
    html: `<div style="background:#0f172a;color:#fff;font-size:11px;padding:2px 6px;border-radius:8px;white-space:nowrap">${texte}</div>`,
    iconSize: [0, 0],
    iconAnchor: [0, 0],
  });
}
