import type { Recommendation, Sentiment } from '../types'

interface SentimentBadgeProps {
  value: Sentiment | Recommendation
}

export default function SentimentBadge({ value }: SentimentBadgeProps) {
  return <span className={`badge badge-${value}`}>{value}</span>
}
