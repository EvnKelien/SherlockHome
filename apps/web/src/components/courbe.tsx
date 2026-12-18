/** A tiny SVG line chart, enough for a price or rate curve without a charting library. */

export interface Point {
  label: string;
  value: number;
}

export function Courbe({ points, unite = "" }: { points: Point[]; unite?: string }) {
  if (points.length < 2) {
    return <p className="text-sm text-slate-500">Pas encore assez de données pour une courbe.</p>;
  }
  const width = 640;
  const height = 200;
  const marge = 36;
  const values = points.map((p) => p.value);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const x = (index: number) => marge + (index / (points.length - 1)) * (width - 2 * marge);
  const y = (value: number) => height - marge - ((value - min) / span) * (height - 2 * marge);
  const trait = points.map((p, index) => `${x(index)},${y(p.value)}`).join(" ");
  const dernier = points[points.length - 1];

  return (
    <figure>
      <svg viewBox={`0 0 ${width} ${height}`} className="w-full" role="img" aria-label="courbe">
        <polyline
          points={trait}
          fill="none"
          stroke="#0f172a"
          strokeWidth="2"
          strokeLinejoin="round"
        />
        {points.map((p, index) => (
          <circle key={p.label} cx={x(index)} cy={y(p.value)} r="2.5" fill="#0f172a" />
        ))}
        <text x={marge} y={marge - 8} fontSize="11" fill="#64748b">
          {max.toLocaleString("fr-FR")}{unite}
        </text>
        <text x={marge} y={height - marge + 14} fontSize="11" fill="#64748b">
          {min.toLocaleString("fr-FR")}{unite}
        </text>
        <text x={width - marge} y={y(dernier.value) - 8} fontSize="11" textAnchor="end" fill="#0f172a">
          {dernier.value.toLocaleString("fr-FR")}{unite}
        </text>
      </svg>
      <figcaption className="text-xs text-slate-500">
        {points[0].label} → {dernier.label}
      </figcaption>
    </figure>
  );
}
