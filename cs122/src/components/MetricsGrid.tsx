import type { StockMetrics } from '../types'
import { NOT_AVAILABLE } from '../utils'

const percent = (fraction: number | null) =>
  fraction === null ? NOT_AVAILABLE : `${(fraction * 100).toFixed(1)}%`

const decimal = (value: number | null, digits: number) =>
  value === null ? NOT_AVAILABLE : value.toFixed(digits)

export default function MetricsGrid({ metrics }: { metrics: StockMetrics }) {
  const { valuation, profitability, revenueGrowth, risk } = metrics
  const groups: { title: string; rows: [string, string][] }[] = [
    {
      title: 'Valuation',
      rows: [
        ['P/E ratio', decimal(valuation.peRatio, 1)],
        ['Price / sales', decimal(valuation.priceToSales, 1)],
      ],
    },
    {
      title: 'Profitability',
      rows: [
        ['Gross margin', percent(profitability.grossMargin)],
        ['Net margin', percent(profitability.netMargin)],
      ],
    },
    {
      title: 'Revenue growth',
      rows: [['Year over year', percent(revenueGrowth.yearOverYear)]],
    },
    {
      title: 'Risk',
      rows: [
        ['Beta', decimal(risk.beta, 2)],
        ['Debt / equity', decimal(risk.debtToEquity, 2)],
      ],
    },
  ]

  return (
    <div className="grid">
      {groups.map((group) => (
        <section className="card" key={group.title}>
          <h3>{group.title}</h3>
          <dl className="metrics">
            {group.rows.map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
        </section>
      ))}
    </div>
  )
}
