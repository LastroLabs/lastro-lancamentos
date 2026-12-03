import { copy } from "../copy";

export function problemMessage(error: unknown, response?: Response): string {
  if (error && typeof error === "object" && "detail" in error) {
    const detail = error.detail;
    if (typeof detail === "string" && detail.trim()) return detail;
  }
  if (response?.status === 403) return copy.general.notAssigned;
  if (response?.status === 404) return copy.general.noClientAccess;
  return copy.general.networkError;
}
