import { useEffect, useState } from 'react'

const STORAGE_KEY = 'wallstreet-brief:watchlist'

function readWatchlist(): string[] {
  try {
    const stored: unknown = JSON.parse(
      localStorage.getItem(STORAGE_KEY) ?? '[]',
    )
    return Array.isArray(stored)
      ? stored.filter((item): item is string => typeof item === 'string')
      : []
  } catch {
    return []
  }
}

export function useWatchlist() {
  const [tickers, setTickers] = useState(readWatchlist)

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(tickers))
    } catch {
      // Storage unavailable: the list lasts until the page is left.
    }
  }, [tickers])

  function add(ticker: string) {
    setTickers((list) => (list.includes(ticker) ? list : [...list, ticker]))
  }

  function remove(ticker: string) {
    setTickers((list) => list.filter((item) => item !== ticker))
  }

  return { tickers, add, remove }
}
