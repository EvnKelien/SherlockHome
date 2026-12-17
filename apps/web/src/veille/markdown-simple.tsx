/** A tiny Markdown subset renderer for the daily synthesis: paragraphs, bullets, bold. */

import type { ReactNode } from "react";

const gras = (texte: string): ReactNode[] => {
  const parties = texte.split(/(\*\*[^*]+\*\*)/g);
  return parties.map((partie, index) =>
    partie.startsWith("**") && partie.endsWith("**") ? (
      <strong key={index}>{partie.slice(2, -2)}</strong>
    ) : (
      partie
    )
  );
};

export const MarkdownSimple = ({ texte }: { texte: string }) => {
  const lignes = texte.split("\n").filter((ligne) => ligne.trim() !== "");
  return (
    <div className="space-y-2 text-sm leading-relaxed text-neutral-800">
      {lignes.map((ligne, index) =>
        ligne.trimStart().startsWith("- ") ? (
          <li key={index} className="ml-5 list-disc">
            {gras(ligne.trimStart().slice(2))}
          </li>
        ) : (
          <p key={index}>{gras(ligne.trim())}</p>
        )
      )}
    </div>
  );
};
