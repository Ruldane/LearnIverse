import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import '../design/fonts.css'
import '../design/base.css'
import '../design/sheet/sheet.css'
import '../design/sheet/problem.css'
import '../design/sheet/teachers.css'
import '../design/sheet/records.css'
import '../design/bench/bench.css'
import '../design/bench/places.css'
import '../design/bench/view.css'
import '../design/bench/trouble.css'
import '../design/bench/question.css'
import '../design/bench/listen.css'
import '../design/bench/say-it.css'
import '../design/harbour/harbour.css'
import '../design/workshop/workshop.css'
import '../design/studio/studio.css'
import '../design/paper/paper.css'
import '../design/paper/places.css'
import '../design/studio/role-cards.css'
import '../design/cards/cards.css'
import '../design/copy/copy.css'
import '../design/permission/permission.css'
import '../design/talk/talk.css'
import '../design/alerts/alerts.css'
import '../design/folder/mat.css'
import '../design/folder/folder.css'
import '../design/folder/text.css'
import '../design/folder/web.css'
import { chooseLocale } from '../shared/i18n/locale'
import { App } from './App'

const root = document.getElementById('root')
if (!root) throw new Error('Missing #root in index.html')

createRoot(root).render(
  <StrictMode>
    <App locale={chooseLocale(location.search, navigator.languages)} />
  </StrictMode>,
)
