import { makePdf } from './pdf.ts'
import { createRenderer } from './server.ts'
import { readSite } from './site.ts'

const site = await readSite('dist')
const server = createRenderer((request) => makePdf(request, site))
server.listen(8000, '0.0.0.0')
process.on('SIGTERM', () => server.close(() => process.exit()))
