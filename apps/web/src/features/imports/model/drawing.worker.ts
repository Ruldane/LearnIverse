import { redrawn, type Work } from './drawing'

addEventListener('message', (event: MessageEvent<Work>) => {
  void redrawn(event.data).then((made) => postMessage(made))
})
