import { QueryClient } from "@tanstack/react-query";

export function createAppQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 3_000,
        retry: 1,
        refetchOnWindowFocus: true,
      },
    },
  });
}

/** Singleton used by the router and imperative mutations in the API client. */
export const queryClient = createAppQueryClient();
