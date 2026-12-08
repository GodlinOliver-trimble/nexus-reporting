import { useCallback, useEffect, useState } from "react";

/** Fetch tickets for one source; refetches (debounced) when `days` changes. */
export function useTickets(source, days) {
  const [state, setState] = useState({ data: null, loading: true, error: null });
  const [nonce, setNonce] = useState(0);
  const reload = useCallback(() => setNonce((n) => n + 1), []);

  useEffect(() => {
    const ctrl = new AbortController();
    setState((s) => ({ ...s, loading: true, error: null }));
    const timer = setTimeout(async () => {
      try {
        const res = await fetch(`/api/tickets/${source}?days=${days}`, { signal: ctrl.signal });
        const body = await res.json();
        if (!res.ok) throw new Error(body.error || `HTTP ${res.status}`);
        setState({ data: body, loading: false, error: null });
      } catch (err) {
        if (err.name !== "AbortError") setState({ data: null, loading: false, error: err.message });
      }
    }, 300);
    return () => {
      clearTimeout(timer);
      ctrl.abort();
    };
  }, [source, days, nonce]);

  return { ...state, reload };
}
