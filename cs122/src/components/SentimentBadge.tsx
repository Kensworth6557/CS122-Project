import type { Recommendation, Sentiment } from '../types'
import { NOT_AVAILABLE } from '../utils'

interface SentimentBadgeProps {
  /** null when there is no rating */
  value: Sentiment | Recommendation | null
}

export default function SentimentBadge({ value }: SentimentBadgeProps) {
  if (value === null) {
    return <span className="badge badge-neutral">{NOT_AVAILABLE}</span>
  }
  return <span className={`badge badge-${value}`}>{value}</span>
}
