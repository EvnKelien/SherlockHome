/** A small SVG line chart, no chart library: series of dated points, one color per series. */

export type Point = { date: string; value: number | null };

export type Serie = { nom: string; couleur: string; points: Point[] };

const LARGEUR = 640;
const HAUTEUR = 220;
const MARGES = { haut: 12, droite: 8, bas: 24, gauche: 44 };

const formatJour = (date: string) => date.slice(5).replace("-", "/");

export const LineChart = ({ series, unite = "" }: { series: Serie[]; unite?: string }) => {
  const points = series.flatMap((serie) =>
    serie.points.filter((point): point is { date: string; value: number } => point.value !== null)
  );
  if (points.length === 0) {
    return <p className="text-sm text-neutral-500">Pas encore de données.</p>;
  }
  const dates = [...new Set(points.map((point) => point.date))].sort();
  const valeurs = points.map((point) => point.value);
  const max = Math.max(...valeurs);
  const min = Math.min(...valeurs);
  const amplitude = max - min || 1;
  const echelleX = (date: string) =>
    MARGES.gauche +
    (dates.indexOf(date) / Math.max(dates.length - 1, 1)) *
      (LARGEUR - MARGES.gauche - MARGES.droite);
  const echelleY = (valeur: number) =>
    MARGES.haut + (1 - (valeur - min) / amplitude) * (HAUTEUR - MARGES.haut - MARGES.bas);
  const graduationsY = [max, min + amplitude / 2, min];

  return (
    <svg
      viewBox={`0 0 ${LARGEUR} ${HAUTEUR}`}
      className="w-full"
      role="img"
      aria-label="Évolution dans le temps"
    >
      {graduationsY.map((valeur, index) => (
        <g key={index}>
          <line
            x1={MARGES.gauche}
            x2={LARGEUR - MARGES.droite}
            y1={echelleY(valeur)}
            y2={echelleY(valeur)}
            stroke="#e5e5e5"
            strokeWidth="1"
          />
          <text x={4} y={echelleY(valeur) + 4} fontSize="10" fill="#737373">
            {Math.round(valeur)}
            {unite}
          </text>
        </g>
      ))}
      {dates.length > 1 && (
        <>
          <text x={MARGES.gauche} y={HAUTEUR - 6} fontSize="10" fill="#737373">
            {formatJour(dates[0] ?? "")}
          </text>
          <text x={LARGEUR - MARGES.droite - 30} y={HAUTEUR - 6} fontSize="10" fill="#737373">
            {formatJour(dates[dates.length - 1] ?? "")}
          </text>
        </>
      )}
      {series.map((serie) => {
        const traces = serie.points
          .filter((point): point is { date: string; value: number } => point.value !== null)
          .sort((a, b) => a.date.localeCompare(b.date));
        const chemin = traces
          .map((point, index) => `${index === 0 ? "M" : "L"}${echelleX(point.date)},${echelleY(point.value)}`)
          .join(" ");
        return (
          <g key={serie.nom}>
            <path d={chemin} fill="none" stroke={serie.couleur} strokeWidth="2" />
            {traces.map((point) => (
              <circle key={point.date} cx={echelleX(point.date)} cy={echelleY(point.value)} r="2.5" fill={serie.couleur} />
            ))}
          </g>
        );
      })}
    </svg>
  );
};

export const Legende = ({ series }: { series: Serie[] }) => (
  <div className="flex flex-wrap gap-3 text-xs text-neutral-600">
    {series.map((serie) => (
      <span key={serie.nom} className="inline-flex items-center gap-1">
        <span className="inline-block h-2 w-2 rounded-full" style={{ backgroundColor: serie.couleur }} />
        {serie.nom}
      </span>
    ))}
  </div>
);
