import { useEffect, useState } from "react";
import type { ApiClient } from "./client";
import type { components } from "./schema";

export type SessionIdentity = components["schemas"]["SessionIdentity"];

/**
 * Who is signed in, from `GET /session`: `undefined` while it loads, `null` when it is unknown.
 * Failures are silent on purpose: the page's own request already shows errors and handles 401.
 */
export function useSessionIdentity(apiClient: ApiClient, enabled = true): SessionIdentity | null | undefined {
  const [identity, setIdentity] = useState<SessionIdentity | null | undefined>(undefined);

  useEffect(() => {
    if (!enabled) return;
    let active = true;
    apiClient
      .GET("/api/v1/session")
      .then(({ data }) => {
        if (active) setIdentity(data ?? null);
      })
      .catch(() => {
        if (active) setIdentity(null);
      });
    return () => {
      active = false;
    };
  }, [apiClient, enabled]);

  return identity;
}
