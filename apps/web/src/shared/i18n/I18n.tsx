import { createContext, useContext, useEffect, type ReactNode } from 'react'

import en from '../../locales/en.json'
import fr from '../../locales/fr.json'
import type { Locale } from './locale'

type Texts = typeof en

const TEXTS: Record<Locale, Texts> = { en, fr }

const I18nContext = createContext<{ locale: Locale; texts: Texts }>({ locale: 'en', texts: en })

export function I18nProvider({ locale, children }: { locale: Locale; children: ReactNode }) {
  useEffect(() => {
    document.documentElement.lang = locale
  }, [locale])
  return <I18nContext value={{ locale, texts: TEXTS[locale] }}>{children}</I18nContext>
}

export const useI18n = () => useContext(I18nContext)
