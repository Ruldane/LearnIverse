/** What our own voice says for these words, or null. They go to our server, in a body, and to nobody else. */
export async function askOurs(
  text: string,
  language: string,
  signal: AbortSignal,
): Promise<Blob | null> {
  try {
    const answer = await fetch('/api/v1/speech', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, language }),
      signal,
    })
    return answer.ok ? await answer.blob() : null
  } catch {
    return null
  }
}
