import type { NewsItem } from '../types'
import SentimentBadge from './SentimentBadge'
import StatusMessage from './StatusMessage'

export default function NewsList({ items }: { items: NewsItem[] }) {
  if (items.length === 0) {
    return <StatusMessage>No related news today.</StatusMessage>
  }

  return (
    <ul className="list">
      {items.map((item) => (
        <li key={item.id}>
          <div className="row">
            {item.url ? (
              <a href={item.url} target="_blank" rel="noreferrer">
                {item.title}
              </a>
            ) : (
              <span>{item.title}</span>
            )}
            <SentimentBadge value={item.sentiment} />
          </div>
          <small>
            {item.source} · {item.publishedAt}
          </small>
        </li>
      ))}
    </ul>
  )
}
