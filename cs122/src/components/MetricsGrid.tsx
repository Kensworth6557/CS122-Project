import type { StockMetrics } from '../types'

const percent = (fraction: number) => `${(fraction * 100).toFixed(1)}%`

export default function MetricsGrid({ metrics }: { metrics: StockMetrics }) {
  const { valuation, profitability, revenueGrowth, risk } = metrics
  const groups: { title: string; rows: [string, string][] }[] = [
    {
      title: 'Valuation',
      rows: [
        ['P/E ratio', valuation.peRatio.toFixed(1)],
        ['Price / sales', valuation.priceToSales.toFixed(1)],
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
        ['Beta', risk.beta.toFixed(2)],
        ['Debt / equity', risk.debtToEquity.toFixed(2)],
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
