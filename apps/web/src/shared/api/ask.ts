/** The JSON of a successful answer, or null. A failure never looks like an empty answer. */
export async function ask(address: string, options: RequestInit): Promise<unknown> {
  try {
    const response = await fetch(address, options)
    return response.ok ? await response.json() : null
  } catch {
    return null
  }
}

export const has = <Key extends string>(value: unknown, key: Key): value is Record<Key, unknown> =>
  typeof value === 'object' && value !== null && key in value

export const isDay = (value: unknown) =>
  typeof value === 'string' && !Number.isNaN(Date.parse(value))
