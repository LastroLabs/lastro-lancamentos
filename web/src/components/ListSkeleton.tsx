import { copy } from "../copy";

/** Carregamento no formato da tela: blocos cinza com brilho, nunca um girador solto. */
const WIDTHS = [34, 63, 48, 57, 40, 66] as const;

export function ListSkeleton({ rows = 4 }: { rows?: number }) {
  return (
    <div className="card t" role="status" aria-busy="true">
      <span className="sr-only">{copy.general.loading}</span>
      {WIDTHS.slice(0, rows).map((width) => (
        <div className="skeleton-row" key={width} aria-hidden="true">
          <i className="sk" style={{ width: `${width}%` }} />
          <i className="sk" style={{ width: 24, marginLeft: "auto" }} />
        </div>
      ))}
    </div>
  );
}
