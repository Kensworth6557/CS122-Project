import { useState, type SubmitEvent } from 'react'
import { useNavigate } from 'react-router'
import { normalizeTicker } from '../utils'

export default function SearchBar() {
  const [query, setQuery] = useState('')
  const navigate = useNavigate()

  function handleSubmit(event: SubmitEvent) {
    event.preventDefault()
    const ticker = normalizeTicker(query)
    if (!ticker) return
    setQuery('')
    navigate(`/stocks/${encodeURIComponent(ticker)}`)
  }

  return (
    <form className="inline-form" role="search" onSubmit={handleSubmit}>
      <input
        type="search"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder="Ticker, e.g. AAPL"
        aria-label="Search by ticker"
      />
      <button type="submit">Search</button>
    </form>
  )
}
