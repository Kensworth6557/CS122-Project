import { useCallback } from 'react'
import { Link } from 'react-router'
import { getStock } from '../api/client'
import { useAsync } from '../hooks/useAsync'
import { changeClass, formatChange, formatPrice } from '../utils'
import SentimentBadge from './SentimentBadge'
import StatusMessage from './StatusMessage'

interface WatchlistTableProps {
  tickers: string[]
  /** Shows a remove button on each row when provided. */
  onRemove?: (ticker: string) => void
}

export default function WatchlistTable({
  tickers,
  onRemove,
}: WatchlistTableProps) {
  const load = useCallback(
    () =>
      Promise.all(
        tickers.map(async (ticker) => ({
          ticker,
          stock: await getStock(ticker, false),
        })),
      ),
    [tickers],
  )
  const { data, error, loading } = useAsync(load)

  if (tickers.length === 0) {
    return <StatusMessage>Your watchlist is empty.</StatusMessage>
  }
  if (loading) return <StatusMessage>Loading watchlist…</StatusMessage>
  if (error || !data) {
    return <StatusMessage>Could not load your watchlist.</StatusMessage>
  }

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Ticker</th>
            <th>Price</th>
            <th>Today</th>
            <th>Rating</th>
            {onRemove && <th aria-label="Actions" />}
          </tr>
        </thead>
        <tbody>
          {data.map(({ ticker, stock }) => (
            <tr key={ticker}>
              <td>
                <Link to={`/stocks/${encodeURIComponent(ticker)}`}>
                  {ticker}
                </Link>
              </td>
              {stock ? (
                <>
                  <td>{formatPrice(stock.price)}</td>
                  <td className={changeClass(stock.changePercent)}>
                    {formatChange(stock.changePercent)}
                  </td>
                  <td>
                    <SentimentBadge value={stock.recommendation} />
                  </td>
                </>
              ) : (
                <td colSpan={3}>No data</td>
              )}
              {onRemove && (
                <td>
                  <button
                    type="button"
                    onClick={() => onRemove(ticker)}
                    aria-label={`Remove ${ticker}`}
                  >
                    Remove
                  </button>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
