import { Link } from 'react-router'
import { getBriefing } from '../api/client'
import Card from '../components/Card'
import NewsList from '../components/NewsList'
import PriceChart from '../components/PriceChart'
import SentimentBadge from '../components/SentimentBadge'
import StatusMessage from '../components/StatusMessage'
import { useAsync } from '../hooks/useAsync'

export default function BriefingPage() {
  const { data, error, loading } = useAsync(getBriefing)

  if (loading) return <StatusMessage>Loading briefing…</StatusMessage>
  if (error || !data) {
    return <StatusMessage>Could not load the briefing.</StatusMessage>
  }

  return (
    <>
      <h1>Daily Briefing</h1>
      <small>{data.date}</small>
      <p>{data.summary}</p>

      <Card title="S&P 500 today">
        <p className="chart-caption">
          Price of SPY, a fund that tracks the S&P 500.
        </p>
        <PriceChart ticker="SPY" />
        {data.sp500 ? (
          <>
            <p>
              Sentiment: <SentimentBadge value={data.sp500.sentiment} />
            </p>
            <NewsList items={data.sp500.news} />
          </>
        ) : (
          <StatusMessage>Could not load S&P 500 news.</StatusMessage>
        )}
      </Card>

      {data.takeaways.map((takeaway) => (
        <Card title={takeaway.headline} key={takeaway.id}>
          <SentimentBadge value={takeaway.sentiment} />
          <p>
            <strong>Why it matters:</strong> {takeaway.whyItMatters}
          </p>
          {takeaway.url && (
            <p>
              <a href={takeaway.url} target="_blank" rel="noreferrer">
                Read the full article
              </a>
            </p>
          )}
          {takeaway.tickers.length > 0 && (
            <p className="row tickers">
              {takeaway.tickers.map((ticker) => (
                <Link to={`/stocks/${encodeURIComponent(ticker)}`} key={ticker}>
                  {ticker}
                </Link>
              ))}
            </p>
          )}
        </Card>
      ))}
    </>
  )
}
