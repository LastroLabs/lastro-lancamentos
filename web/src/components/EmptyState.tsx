import type { ReactNode } from "react";

/** Estado vazio: ilustração de folha com selo, texto e, se houver, o próximo passo. */
export function EmptyState({ children }: { children: ReactNode }) {
  return (
    <div className="empty">
      <svg className="empty-art" width="96" height="76" viewBox="0 0 96 76" aria-hidden="true" focusable="false">
        <path d="M18 10h40l12 12v46H18z" fill="var(--surf)" stroke="var(--bds)" strokeWidth="1.5" />
        <path d="M58 10v12h12" fill="none" stroke="var(--bds)" strokeWidth="1.5" />
        <path d="M26 32h26M26 40h34M26 48h18" stroke="var(--bd)" strokeWidth="3.5" strokeLinecap="round" />
        <path d="M72 4l3-3h12v12l-3 3H72z" fill="var(--light)" />
        <circle cx="70" cy="58" r="15" fill="var(--surf2)" stroke="var(--bds)" strokeWidth="1.5" />
        <path d="M63 58h14M70 51v14" stroke="var(--ink2)" strokeWidth="2.2" strokeLinecap="square" fill="none" />
      </svg>
      <p>{children}</p>
    </div>
  );
}
