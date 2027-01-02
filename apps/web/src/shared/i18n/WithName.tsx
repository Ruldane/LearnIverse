/** A sentence with the nickname of a child in it. The nickname keeps its own direction. */
export function WithName({ text, name }: { text: string; name: string }) {
  const [before, after] = text.split('{name}')
  return (
    // One element: a button is a grid, and would put each part on its own line.
    <span>
      {before}
      <bdi>{name}</bdi>
      {after}
    </span>
  )
}
