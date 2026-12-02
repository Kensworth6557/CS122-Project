import { useState, type SubmitEvent } from 'react'
import { getStock } from '../api/client'
import StatusMessage from '../components/StatusMessage'
import WatchlistTable from '../components/WatchlistTable'
import { useWatchlist } from '../hooks/useWatchlist'
import { normalizeTicker } from '../utils'

export default function WatchlistPage() {
  const { tickers, add, remove } = useWatchlist()
  const [input, setInput] = useState('')
  const [message, setMessage] = useState('')

  async function handleSubmit(event: SubmitEvent) {
    event.preventDefault()
    const ticker = normalizeTicker(input)
    if (!ticker) return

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
          placeholder="Add a ticker"
          aria-label="Ticker to add"
        />
        <button type="submit">Add</button>
      </form>
      {message && <StatusMessage>{message}</StatusMessage>}
      <WatchlistTable tickers={tickers} onRemove={remove} />
    </>
  )
}
