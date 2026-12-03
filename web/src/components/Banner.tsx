import type { ReactNode } from "react";
import { Icon } from "./Icon";

export type BannerKind = "error" | "success" | "info" | "warning";
const ICONS = { error: "alert", warning: "alert", success: "check", info: "info" } as const;

export interface BannerProps {
  kind?: BannerKind;
  role?: "alert" | "status";
  id?: string;
  children: ReactNode;
}

/** Aviso na página: fundo suave da situação, ícone e texto (DESIGN.md, "Cartão e aviso"). */
export function Banner({ kind = "error", role, id, children }: BannerProps) {
  return (
    <div className={`ban ${kind}`} role={role ?? (kind === "error" ? "alert" : "status")}>
      <Icon name={ICONS[kind]} />
      <span id={id}>{children}</span>
    </div>
  );
}
