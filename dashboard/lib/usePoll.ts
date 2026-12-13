"use client";

import { useCallback, useEffect, useRef, useState } from "react";

export interface PollState<T> {
  data: T | null;
  error: Error | null;
  loading: boolean;
  refresh: () => Promise<void>;
}

/**
 * Poll an async fetcher on an interval. Calm by design: errors are surfaced but
 * the last good data is retained so the UI doesn't flicker on a transient blip.
 */
export function usePoll<T>(fetcher: () => Promise<T>, intervalMs = 2000): PollState<T> {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [loading, setLoading] = useState(true);
  const saved = useRef(fetcher);
  saved.current = fetcher;

  const tick = useCallback(async () => {
    try {
      const d = await saved.current();
      setData(d);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e : new Error(String(e)));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let alive = true;
    void tick();
    const id = setInterval(() => {
      if (alive) void tick();
    }, intervalMs);
    return () => {
      alive = false;
      clearInterval(id);
    };
  }, [tick, intervalMs]);

  return { data, error, loading, refresh: tick };
}
