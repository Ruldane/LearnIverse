import type { ReactNode } from 'react'

import type { Paper } from './paper'

/** A sheet as it leaves the printer. The tools and the page around it stay on the screen. */
export function Sheet(props: {
  paper: Paper
  title: string
  tools: ReactNode
  foot: string
  children: ReactNode
}) {
  return (
    <>
      <div className="tools">{props.tools}</div>
      <article className={`printed ${props.paper}`}>
        <h1>{props.title}</h1>
        {props.children}
        <footer>{props.foot}</footer>
      </article>
    </>
  )
}
