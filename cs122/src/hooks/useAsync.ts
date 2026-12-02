import { useEffect, useState } from 'react'

interface Result<T> {
  source: () => Promise<T>
  data?: T
  error?: Error
}

/**
 * Runs an async loader and tracks its state. Wrap the loader in useCallback
 * (or define it outside the component) so it only reruns when its inputs change.
 */
export function useAsync<T>(load: () => Promise<T>) {
  const [result, setResult] = useState<Result<T>>()

  useEffect(() => {
    let cancelled = false
    load().then(
      (data) => {
        if (!cancelled) setResult({ source: load, data })
      },
      (error: unknown) => {
        if (cancelled) return
        setResult({
          source: load,
          error: error instanceof Error ? error : new Error(String(error)),
        })
      },
    )
    return () => {
      cancelled = true
    }
  }, [load])

  // A result from an earlier loader is stale, so treat it as still loading.
  const current = result?.source === load ? result : undefined

  return { data: current?.data, error: current?.error, loading: !current }
}
