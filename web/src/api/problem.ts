import { copy } from "../copy";

/**
 * Message for an HTTP error answer. A network failure never gets here: callers catch it and
 * show `networkError`. `detail` is a text in our Problem answers and a list of `{msg}` in
 * FastAPI's own 422 validation answers (WEB-06 diagnosis, F8).
 */
export function problemMessage(error: unknown, response?: Response): string {
  if (error && typeof error === "object" && "detail" in error) {
    const detail = error.detail;
    if (typeof detail === "string" && detail.trim()) return detail;
    if (Array.isArray(detail)) {
      const messages = detail
        .map((item) => (item && typeof item === "object" && "msg" in item ? item.msg : undefined))
        .filter((msg): msg is string => typeof msg === "string" && msg.trim() !== "");
      if (messages.length > 0) return messages.join(" ");
    }
  }
  if (response?.status === 403) return copy.general.notAssigned;
  if (response?.status === 404) return copy.general.noClientAccess;
  return copy.general.networkError;
}
