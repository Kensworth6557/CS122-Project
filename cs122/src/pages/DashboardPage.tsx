import { Link } from 'react-router'
import { getBriefing, getMarketSentiment } from '../api/client'
import Card from '../components/Card'
import SentimentBadge from '../components/SentimentBadge'
import StatusMessage from '../components/StatusMessage'
import WatchlistTable from '../components/WatchlistTable'
import { useAsync } from '../hooks/useAsync'
import { useWatchlist } from '../hooks/useWatchlist'

export default function DashboardPage() {
  const briefing = useAsync(getBriefing)
  const sentiment = useAsync(getMarketSentiment)
  const { tickers } = useWatchlist()

  return (
    <>
      <h1>Dashboard</h1>
      <div className="grid">
        <Card title="Today's brief">
          {briefing.loading && <StatusMessage>Loading…</StatusMessage>}
          {briefing.error && (
            <StatusMessage>Could not load the briefing.</StatusMessage>
          )}
          {briefing.data && (
            <>
              <p>{briefing.data.summary}</p>
              <Link to="/briefing">Read the full briefing</Link>
            </>
          )}
        </Card>

        <Card title="Market sentiment">
          {sentiment.loading && <StatusMessage>Loading…</StatusMessage>}
          {sentiment.error && (
            <StatusMessage>Could not load market sentiment.</StatusMessage>
          )}
          {sentiment.data && (
            <>
              <p>
                Overall: <SentimentBadge value={sentiment.data.overall} />
              </p>
              <dl className="metrics">
                {Object.entries(sentiment.data.counts).map(([label, count]) => (
                  <div key={label}>
                    <dt className="capitalize">{label} stories</dt>
                    <dd>{count}</dd>
                  </div>
                ))}
              </dl>
            </>
          )}
        </Card>
      </div>

      <Card title="Watchlist">
        <WatchlistTable tickers={tickers} />
        <Link to="/watchlist">Manage watchlist</Link>
      </Card>
    </>
  )
}
