import { useEffect } from 'react'

/** Files dropped or pasted anywhere on the page. `arrive` stays the same function. */
export function useArrivals(arrive: (files: File[]) => void) {
  useEffect(() => {
    const over = (event: DragEvent) => {
      if (event.dataTransfer?.types.includes('Files')) event.preventDefault()
    }
    const drop = (event: DragEvent) => take(event, event.dataTransfer)
    const paste = (event: ClipboardEvent) => take(event, event.clipboardData)
    const take = (event: Event, carried: DataTransfer | null) => {
      if (!carried?.files.length) return
      // Otherwise the browser leaves the application and opens the file.
      event.preventDefault()
      arrive([...carried.files])
    }
    addEventListener('dragover', over)
    addEventListener('drop', drop)
    addEventListener('paste', paste)
    return () => {
      removeEventListener('dragover', over)
      removeEventListener('drop', drop)
      removeEventListener('paste', paste)
    }
  }, [arrive])
}
