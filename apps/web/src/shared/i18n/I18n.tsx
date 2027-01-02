import { createContext, useContext, useEffect, type ReactNode } from 'react'

import en from '../../locales/en.json'
import alertsEn from '../../locales/en/alerts.json'
import briefEn from '../../locales/en/brief.json'
import harbourEn from '../../locales/en/harbour.json'
import lessonsEn from '../../locales/en/lessons.json'
import microphoneEn from '../../locales/en/microphone.json'
import pagesEn from '../../locales/en/pages.json'
import permissionEn from '../../locales/en/permission.json'
import placesEn from '../../locales/en/places.json'
import programsEn from '../../locales/en/programs.json'
import questionEn from '../../locales/en/question.json'
import studioEn from '../../locales/en/studio.json'
import talkEn from '../../locales/en/talk.json'
import troubleEn from '../../locales/en/trouble.json'
import viewEn from '../../locales/en/view.json'
import voiceEn from '../../locales/en/voice.json'
import webEn from '../../locales/en/web.json'
import workshopEn from '../../locales/en/workshop.json'
import fr from '../../locales/fr.json'
import alertsFr from '../../locales/fr/alerts.json'
import briefFr from '../../locales/fr/brief.json'
import harbourFr from '../../locales/fr/harbour.json'
import lessonsFr from '../../locales/fr/lessons.json'
import microphoneFr from '../../locales/fr/microphone.json'
import pagesFr from '../../locales/fr/pages.json'
import permissionFr from '../../locales/fr/permission.json'
import placesFr from '../../locales/fr/places.json'
import programsFr from '../../locales/fr/programs.json'
import questionFr from '../../locales/fr/question.json'
import studioFr from '../../locales/fr/studio.json'
import talkFr from '../../locales/fr/talk.json'
import troubleFr from '../../locales/fr/trouble.json'
import viewFr from '../../locales/fr/view.json'
import voiceFr from '../../locales/fr/voice.json'
import webFr from '../../locales/fr/web.json'
import workshopFr from '../../locales/fr/workshop.json'
import type { Locale } from './locale'

const EN = {
  ...en,
  alerts: alertsEn,
  brief: briefEn,
  harbour: harbourEn,
  lessons: lessonsEn,
  microphone: microphoneEn,
  pages: pagesEn,
  permission: permissionEn,
  places: placesEn,
  programs: programsEn,
  question: questionEn,
  studio: studioEn,
  talk: talkEn,
  trouble: troubleEn,
  view: viewEn,
  voice: voiceEn,
  web: webEn,
  workshop: workshopEn,
}

type Texts = typeof EN

const TEXTS: Record<Locale, Texts> = {
  en: EN,
  fr: {
    ...fr,
    alerts: alertsFr,
    brief: briefFr,
    harbour: harbourFr,
    lessons: lessonsFr,
    microphone: microphoneFr,
    pages: pagesFr,
    permission: permissionFr,
    places: placesFr,
    programs: programsFr,
    question: questionFr,
    studio: studioFr,
    talk: talkFr,
    trouble: troubleFr,
    view: viewFr,
    voice: voiceFr,
    web: webFr,
    workshop: workshopFr,
  },
}

const I18nContext = createContext<{ locale: Locale; texts: Texts }>({ locale: 'en', texts: EN })

export function I18nProvider({ locale, children }: { locale: Locale; children: ReactNode }) {
  useEffect(() => {
    document.documentElement.lang = locale
  }, [locale])
  return <I18nContext value={{ locale, texts: TEXTS[locale] }}>{children}</I18nContext>
}

export const useI18n = () => useContext(I18nContext)
