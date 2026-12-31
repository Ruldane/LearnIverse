import type { ReactNode } from 'react'

import type { Paper } from './paper'

/** A sheet as it leaves the printer. The button and the page around it stay on the screen. */
export function Sheet(props: {
  paper: Paper
  title: string
  print: string
  foot: string
  children: ReactNode
}) {
  return (
    <>
      <button type="button" onClick={() => window.print()}>
        {props.print}
      </button>
      <article className={`printed ${props.paper}`}>
        <h1>{props.title}</h1>
        {props.children}
        <footer>{props.foot}</footer>
      </article>
    </>
  )
}
