import { useLayoutEffect, useRef, type ReactNode } from 'react'

/** What the child reads first. After a gesture, the keyboard and the screen reader continue here. */
export function Slip({ follow, children }: { follow: boolean; children: ReactNode }) {
  const slip = useRef<HTMLDivElement>(null)
  // Before the browser draws: a key that is pressed at once starts from here.
  useLayoutEffect(() => {
    if (follow) slip.current?.focus()
  }, [follow])
  return (
    <div className="slip" ref={slip} tabIndex={-1} data-aloud-each>
      {children}
    </div>
  )
}
