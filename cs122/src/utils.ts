export function normalizeTicker(input: string): string {
  return input.trim().toUpperCase()
}

export function formatPrice(value: number): string {
  return value.toLocaleString('en-US', { style: 'currency', currency: 'USD' })
}

export function formatChange(percent: number): string {
  return `${percent > 0 ? '+' : ''}${percent.toFixed(2)}%`
}

export function changeClass(percent: number): string {
  if (percent > 0) return 'positive'
  if (percent < 0) return 'negative'
  return ''
}
