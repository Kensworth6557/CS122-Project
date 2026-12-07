import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type PointerEvent,
} from 'react'
import { getPriceHistory } from '../api/client'
import {
  RANGE_LABELS,
  RANGES,
  niceTicks,
  parseDay,
  rangeStart,
  sliceRange,
  type Range,
} from '../chartRanges'
import { useAsync } from '../hooks/useAsync'
import type { PricePoint } from '../types'
import { changeClass, formatChange, formatPrice } from '../utils'
import StatusMessage from './StatusMessage'

const HEIGHT = 260
const MARGIN = { top: 12, right: 64, bottom: 28, left: 8 }

const dayFormat = new Intl.DateTimeFormat('en-US', {
  month: 'short',
  day: 'numeric',
  year: 'numeric',
  timeZone: 'UTC',
})

function formatDay(day: string): string {
  return dayFormat.format(parseDay(day))
}

function axisDay(day: string, range: Range): string {
  const long = range === '1Y' || range === '5Y'
  return parseDay(day).toLocaleDateString('en-US', {
    month: 'short',
    ...(long ? { year: 'numeric' } : { day: 'numeric' }),
    timeZone: 'UTC',
  })
}

function useWidth() {
  const ref = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(0)

  useEffect(() => {
    const element = ref.current
    if (!element) return
    const observer = new ResizeObserver(([entry]) =>
      setWidth(entry.contentRect.width),
    )
    observer.observe(element)
    return () => observer.disconnect()
  }, [])

  return [ref, width] as const
}

export default function PriceChart({ ticker }: { ticker: string }) {
  const load = useCallback(() => getPriceHistory(ticker), [ticker])
  const { data, error, loading } = useAsync(load)
  const [range, setRange] = useState<Range>('1Y')

  if (loading) return <StatusMessage>Loading price history…</StatusMessage>
  if (error) {
    return <StatusMessage>Price history is unavailable right now.</StatusMessage>
  }
  if (!data || data.points.length < 2) {
    return <StatusMessage>No price history for {ticker}.</StatusMessage>
  }

  const points = sliceRange(data.points, range)

  return (
    <div className="chart">
      <div className="row">
        <RangeSummary points={points} range={range} allPoints={data.points} />
        <div className="segmented" role="group" aria-label="Chart range">
          {RANGES.map((option) => (
            <button
              key={option}
              type="button"
              aria-pressed={option === range}
              onClick={() => setRange(option)}
            >
              {option}
            </button>
          ))}
        </div>
      </div>
      <LineChart ticker={ticker} points={points} range={range} />
      <DataTable points={points} />
    </div>
  )
}

function RangeSummary({
  points,
  range,
  allPoints,
}: {
  points: PricePoint[]
  range: Range
  allPoints: PricePoint[]
}) {
  const first = points[0]
  const last = points[points.length - 1]
  const change = last.close - first.close
  const percent = (change / first.close) * 100
  // Data that starts after the range start (a recent listing) says so.
  const label =
    allPoints[0].date > rangeStart(range, last.date)
      ? `since ${formatDay(first.date)}`
      : RANGE_LABELS[range]

  return (
    <p>
      <span className={changeClass(change)}>
        {change >= 0 ? '+' : '−'}
        {formatPrice(Math.abs(change))} ({formatChange(percent)})
      </span>{' '}
      {label}
    </p>
  )
}

function LineChart({
  ticker,
  points,
  range,
}: {
  ticker: string
  points: PricePoint[]
  range: Range
}) {
  const [ref, width] = useWidth()
  const [active, setActive] = useState<number | null>(null)

  const closes = points.map((point) => point.close)
  const low = Math.min(...closes)
  const high = Math.max(...closes)
  const ticks = niceTicks(low, high)
  const yMin = ticks[0]
  const yMax = ticks[ticks.length - 1]

  const plotWidth = Math.max(0, width - MARGIN.left - MARGIN.right)
  const plotHeight = HEIGHT - MARGIN.top - MARGIN.bottom
  const last = points.length - 1
  const x = (i: number) => MARGIN.left + (last ? (i / last) * plotWidth : 0)
  const y = (value: number) =>
    MARGIN.top + (1 - (value - yMin) / (yMax - yMin || 1)) * plotHeight

  const path = points
    .map((point, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(point.close).toFixed(1)}`)
    .join('')

  // Date labels need room: three on narrow screens, four otherwise.
  const xTicks =
    plotWidth < 420
      ? [0, Math.round(last / 2), last]
      : [0, Math.round(last / 3), Math.round((2 * last) / 3), last]
  // Whole dollars on the axis unless the ticks need cents.
  const tickLabel = ticks.every(Number.isInteger)
    ? (value: number) => `$${value.toLocaleString('en-US')}`
    : formatPrice

  function indexAt(event: PointerEvent<SVGSVGElement>) {
    const box = event.currentTarget.getBoundingClientRect()
    const fraction = (event.clientX - box.left - MARGIN.left) / (plotWidth || 1)
    return Math.min(last, Math.max(0, Math.round(fraction * last)))
  }

  function handleKey(event: KeyboardEvent) {
    const steps: Record<string, number> = {
      ArrowLeft: -1,
      ArrowRight: 1,
      PageDown: -20,
      PageUp: 20,
    }
    if (event.key in steps) {
      setActive((i) =>
        Math.min(last, Math.max(0, (i ?? last) + steps[event.key])),
      )
    } else if (event.key === 'Home') setActive(0)
    else if (event.key === 'End') setActive(last)
    else if (event.key === 'Escape') setActive(null)
    else return
    event.preventDefault()
  }

  const shown = active === null ? null : points[Math.min(active, last)]
  const shownIndex = active === null ? 0 : Math.min(active, last)
  const description =
    `${ticker} daily closing price, ${RANGE_LABELS[range]}: ` +
    `${formatPrice(points[0].close)} on ${formatDay(points[0].date)} to ` +
    `${formatPrice(points[last].close)} on ${formatDay(points[last].date)}; ` +
    `low ${formatPrice(low)}, high ${formatPrice(high)}. ` +
    'Use the arrow keys to read values.'

  return (
    <div
      className="chart-frame"
      ref={ref}
      tabIndex={0}
      role="group"
      aria-label={description}
      onKeyDown={handleKey}
      onFocus={() => setActive((i) => i ?? last)}
      onBlur={() => setActive(null)}
    >
      {width > 0 && (
        <svg
          width={width}
          height={HEIGHT}
          aria-hidden="true"
          onPointerMove={(event) => setActive(indexAt(event))}
          onPointerLeave={() => setActive(null)}
        >
          {ticks.map((tick) => (
            <g key={tick}>
              <line
                className="chart-grid"
                x1={MARGIN.left}
                x2={MARGIN.left + plotWidth}
                y1={y(tick)}
                y2={y(tick)}
              />
              <text
                className="chart-axis"
                x={MARGIN.left + plotWidth + 8}
                y={y(tick)}
                dominantBaseline="middle"
              >
                {tickLabel(tick)}
              </text>
            </g>
          ))}
          {xTicks.map((i, n) => (
            <text
              key={n}
              className="chart-axis"
              x={x(i)}
              y={HEIGHT - 8}
              textAnchor={n === 0 ? 'start' : n === xTicks.length - 1 ? 'end' : 'middle'}
            >
              {axisDay(points[i].date, range)}
            </text>
          ))}
          <path className="chart-line" d={path} />
          {shown && (
            <>
              <line
                className="chart-crosshair"
                x1={x(shownIndex)}
                x2={x(shownIndex)}
                y1={MARGIN.top}
                y2={MARGIN.top + plotHeight}
              />
              <circle
                className="chart-marker"
                cx={x(shownIndex)}
                cy={y(shown.close)}
                r={4}
              />
            </>
          )}
        </svg>
      )}
      {shown && (
        <div
          className="chart-tooltip"
          style={{
            left: Math.min(Math.max(x(shownIndex), 70), Math.max(70, width - 70)),
          }}
        >
          <span>{formatDay(shown.date)}</span>
          <strong>{formatPrice(shown.close)}</strong>
        </div>
      )}
    </div>
  )
}

function DataTable({ points }: { points: PricePoint[] }) {
  const [open, setOpen] = useState(false)

  return (
    <details onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary>Show data table</summary>
      {open && (
        <div className="table-wrap chart-table">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Close</th>
              </tr>
            </thead>
            <tbody>
              {[...points].reverse().map((point) => (
                <tr key={point.date}>
                  <td>{formatDay(point.date)}</td>
                  <td>{formatPrice(point.close)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </details>
  )
}
