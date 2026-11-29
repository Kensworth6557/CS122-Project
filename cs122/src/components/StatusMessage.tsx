import type { ReactNode } from 'react'

/** Loading, empty and error text. */
export default function StatusMessage({ children }: { children: ReactNode }) {
  return (
    <p className="status" role="status">
      {children}
    </p>
  )
}
