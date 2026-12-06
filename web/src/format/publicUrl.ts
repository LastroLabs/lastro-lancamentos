/**
 * Builds an absolute public URL for links shared outside the app (client upload and invitations).
 * Uses `VITE_PUBLIC_APP_URL` when configured, falling back to `window.location.origin`.
 */
export function buildPublicUrl(path: string): string {
  const raw = import.meta.env.VITE_PUBLIC_APP_URL;
  const configured = typeof raw === "string" ? raw.trim().replace(/\/+$/, "") : "";
  const base = configured || window.location.origin.replace(/\/+$/, "");
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  return `${base}${normalizedPath}`;
}
