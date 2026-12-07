import { useEffect, useState } from 'react'
import { DEMO_WATCHLIST, isDemoMode } from '../demo'

// Demo mode keeps its own list, so demo tickers never mix into the real one.
// The demo key is named after the snapshot, so a list saved with an older
// set of demo tickers is not reused.
const LIVE_KEY = 'wallstreet-brief:watchlist'
const DEMO_KEY = 'wallstreet-brief:watchlist:demo-2026-12-04'

function readWatchlist(key: string, fallback: string[]): string[] {
  try {
    const raw = localStorage.getItem(key)
    if (raw === null) return fallback
    const stored: unknown = JSON.parse(raw)
    return Array.isArray(stored)
      ? stored.filter((item): item is string => typeof item === 'string')
      : fallback
  } catch {
    return fallback
  }
}

/**
 * The mode is read once when the component mounts; the layout remounts the
 * pages when demo mode is switched.
 */
export function useWatchlist() {
  const [key] = useState(() => (isDemoMode() ? DEMO_KEY : LIVE_KEY))
  const [tickers, setTickers] = useState(() =>
    readWatchlist(key, key === DEMO_KEY ? DEMO_WATCHLIST : []),
  )

  useEffect(() => {
    try {
      localStorage.setItem(key, JSON.stringify(tickers))
    } catch {
      // Storage unavailable: the list lasts until the page is left.
    }
  }, [key, tickers])

  function add(ticker: string) {
    setTickers((list) => (list.includes(ticker) ? list : [...list, ticker]))
  }

  function remove(ticker: string) {
    setTickers((list) => list.filter((item) => item !== ticker))
  }

  return { tickers, add, remove }
}
