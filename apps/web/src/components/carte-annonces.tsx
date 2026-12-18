import { useEffect, useState } from "react";

export interface PointCarte {
  id: number;
  titre: string;
  commune: string;
  prix_eur: number | null;
  surface_m2: number | null;
  terrain_m2: number | null;
  nb_pieces: number | null;
  latitude: number | null;
  longitude: number | null;
  precision_geo: string | null;
  url: string;
  source_nom: string;
}

type CarteLeaflet = (props: { points: PointCarte[] }) => React.ReactElement;

export function CarteAnnonces({ points }: { points: PointCarte[] }) {
  const [Carte, setCarte] = useState<CarteLeaflet | null>(null);

  useEffect(() => {
    let annule = false;
    import("./carte-leaflet").then((module) => {
      if (!annule) setCarte(() => module.CarteLeaflet);
    });
    return () => {
      annule = true;
    };
  }, []);

  if (!Carte) {
    return (
      <div className="flex h-full w-full items-center justify-center bg-slate-100 text-sm text-slate-500">
        Chargement de la carte…
      </div>
    );
  }

  return <Carte points={points} />;
}
