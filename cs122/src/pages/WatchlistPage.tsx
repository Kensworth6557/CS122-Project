import { useState, type SubmitEvent } from 'react'
import { getStock } from '../api/client'
import StatusMessage from '../components/StatusMessage'
import WatchlistTable from '../components/WatchlistTable'
import { DEMO_TICKERS, isDemoMode } from '../demo'
import { useWatchlist } from '../hooks/useWatchlist'
import { normalizeTicker } from '../utils'

export default function WatchlistPage() {
  const { tickers, add, remove } = useWatchlist()
  const [input, setInput] = useState('')
  const [message, setMessage] = useState('')
  const demo = isDemoMode()

  async function handleSubmit(event: SubmitEvent) {
    event.preventDefault()
    const ticker = normalizeTicker(input)
    if (!ticker) return

    // Looking up any other ticker needs the live APIs, which demo mode never calls.
    if (demo && !DEMO_TICKERS.includes(ticker)) {
      setMessage(
        `"${ticker}" isn't in the demo data. Switch off Demo data to search all tickers.`,
      )
      return
    }

    try {
      if (!(await getStock(ticker, false))) {
        setMessage(`No stock found for "${ticker}".`)
        return
      }
    } catch {
      setMessage(`Could not look up ${ticker}. Try again.`)
      return
    }

    add(ticker)
    setInput('')
    setMessage('')
  }

  return (
    <>
      <h1>Watchlist</h1>
      <form className="inline-form" onSubmit={handleSubmit}>
        <input
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder={demo ? 'Add a demo ticker' : 'Add a ticker'}
          aria-label="Ticker to add"
          aria-describedby={demo ? 'demo-search-hint' : undefined}
        />
        <button type="submit">Add</button>
      </form>
      {demo && (
        <p className="form-hint" id="demo-search-hint">
          Searching for tickers is unavailable in demo mode, because it needs
          live API calls. You can add the demo tickers: {DEMO_TICKERS.join(', ')}.
        </p>
      )}
      {message && <StatusMessage>{message}</StatusMessage>}
      <WatchlistTable tickers={tickers} onRemove={remove} />
    </>
  )
}
