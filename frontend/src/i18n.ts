import { createContext, useContext } from 'react'

export type Lang = 'en' | 'hi'

const STRINGS = {
  ingredients: { en: 'Ingredients', hi: 'सामग्री' },
  steps: { en: 'Steps', hi: 'विधि' },
  beforeYouStart: { en: 'Before you start', hi: 'शुरू करने से पहले' },
  lookFor: { en: 'Look for', hi: 'ध्यान दें' },
  servings: { en: 'Servings', hi: 'कितने लोग' },
  meanwhile: { en: 'Meanwhile', hi: 'साथ-साथ' },
  timeUnknown: { en: 'Time unknown, go by look', hi: 'समय पता नहीं, देखकर पहचानें' },
  minutes: { en: 'min', hi: 'मिनट' },
  start: { en: 'Start', hi: 'शुरू' },
  done: { en: 'Done', hi: 'तैयार' },
  enjoy: { en: 'Enjoy!', hi: 'मज़े से खाइए!' },
  shouldLook: { en: 'It should look like this', hi: 'ऐसा दिखना चाहिए' },
  pauseBefore: { en: 'Pause before next step', hi: 'अगले स्टेप से पहले रुकें' },
  pausedBefore: { en: 'Paused. Press play for step', hi: 'रुका है। चलाने पर आएगा स्टेप' },
  follow: { en: 'Follow video', hi: 'वीडियो के साथ चलें' },
  step: { en: 'Step', hi: 'स्टेप' },
  askDadi: { en: 'Ask Dadi', hi: 'दादी से पूछें' },
  cookMode: { en: 'Cook mode', hi: 'पकाना शुरू करें' },
  safety: { en: 'Safety', hi: 'सावधानी' },
  heat: { en: 'Heat', hi: 'आंच' },
  scaleWarning: {
    en: 'Times and spices do not scale in a straight line. Add spices slowly and taste.',
    hi: 'समय और मसाले सीधे दुगने नहीं होते। मसाले धीरे-धीरे डालें और चखें।',
  },
} as const

export type Key = keyof typeof STRINGS

export const LangContext = createContext<Lang>('en')

export function useT(): (key: Key) => string {
  const lang = useContext(LangContext)
  return (key) => STRINGS[key][lang]
}
