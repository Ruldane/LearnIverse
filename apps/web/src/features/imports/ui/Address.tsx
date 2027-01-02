/** The name of the site is what a person checks first. Never a link: a stranger may have written the rest. */
export function Address({ of }: { of: string }) {
  const [, before = '', site = of, after = ''] = /^(https?:\/\/)([^/?#]+)(.*)$/i.exec(of) ?? []
  return (
    <bdi className="address" dir="ltr">
      {before}
      <strong>{site}</strong>
      {after}
    </bdi>
  )
}
