"use client";

import type { ReactNode } from "react";
import { SWRConfig } from "swr";

/**
 * Shared client-side SWR cache providing automatic request deduplication,
 * instant route-transition cache hits, and background revalidation.
 */
export function SWRProvider({ children }: { children: ReactNode }) {
  return (
    <SWRConfig
      value={{
        revalidateOnFocus: false,
        revalidateOnReconnect: true,
        dedupingInterval: 10_000,
        shouldRetryOnError: false,
        keepPreviousData: true,
      }}
    >
      {children}
    </SWRConfig>
  );
}