import { useCallback } from 'react'
import { Link, useParams } from 'react-router'
import { getStock } from '../api/client'
import Card from '../components/Card'
import MetricsGrid from '../components/MetricsGrid'
import NewsList from '../components/NewsList'
import PriceChart from '../components/PriceChart'
import SentimentBadge from '../components/SentimentBadge'
import StatusMessage from '../components/StatusMessage'
import { DEMO_TICKERS, isDemoMode } from '../demo'
import { useAsync } from '../hooks/useAsync'
import { useWatchlist } from '../hooks/useWatchlist'
import {
  changeClass,
  formatChange,
  formatPrice,
  normalizeTicker,
} from '../utils'

export default function StockPage() {
  const ticker = normalizeTicker(useParams().ticker ?? '')
  const load = useCallback(() => getStock(ticker), [ticker])
  const { data: stock, error, loading } = useAsync(load)
  const watchlist = useWatchlist()

  if (loading) return <StatusMessage>Loading {ticker}…</StatusMessage>
  if (error) return <StatusMessage>Could not load {ticker}.</StatusMessage>
  if (!stock) {
    return (
      <StatusMessage>
        No stock found for "{ticker}".{' '}
        {isDemoMode() ? (
          <>
            Searching for other tickers is unavailable in demo mode, because
            it needs live API calls. Demo tickers:{' '}
            {DEMO_TICKERS.map((demoTicker, index) => (
              <span key={demoTicker}>
                {index > 0 && ', '}
                <Link to={`/stocks/${demoTicker}`}>{demoTicker}</Link>
              </span>
            ))}
            .
          </>
        ) : (
          'Only US-listed tickers are supported.'
        )}
      </StatusMessage>
    )
  }

  const watched = watchlist.tickers.includes(stock.ticker)

  return (
    <>
      <div className="row">
        <h1>
          {stock.name} ({stock.ticker})
        </h1>
        <button
          type="button"
          onClick={() =>
            watched
              ? watchlist.remove(stock.ticker)
              : watchlist.add(stock.ticker)
          }
        >
          {watched ? 'Remove from watchlist' : 'Add to watchlist'}
        </button>
      </div>
      <p className="price">
        {formatPrice(stock.price)}{' '}
        <span className={changeClass(stock.changePercent)}>
          {formatChange(stock.changePercent)}
        </span>
      </p>

      <Card title="Price history">
        <PriceChart ticker={stock.ticker} />
      </Card>

      <Card title="Our score">
        {stock.score === null ? (
          <StatusMessage>Not enough data to score this stock.</StatusMessage>
        ) : (
          <p>
            <strong>{stock.score}</strong> / 100{' '}
            <SentimentBadge value={stock.recommendation} />
          </p>
        )}
      </Card>

      <h2>Metrics</h2>
      <MetricsGrid metrics={stock.metrics} />

      <Card title="Related news">
        <NewsList items={stock.news} />
      </Card>
    </>
  )
}
