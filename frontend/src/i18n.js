import { createContext, createElement, useContext, useState } from 'react'
export const translations = {
  en: { overview: 'Overview', land: 'My land', planner: 'Plantation planner', survival: 'Survival tracking', maintenance: 'Maintenance', projects: 'Projects & events', analyzer: 'Tree analyzer', reports: 'Reports', admin: 'Admin overview', signOut: 'Sign out', dashboard: 'Your restoration at a glance', welcome: 'Welcome back', totalLand: 'Total land area', saplings: 'Saplings planted', living: 'Living saplings', survivalRate: 'Survival rate', upcoming: 'Upcoming maintenance', activeProjects: 'Active projects', recentLand: 'Your registered land', quickActions: 'Quick actions', addLand: 'Register land', plan: 'Create a plan', monitor: 'Log monitoring', recentActivity: 'Recent monitoring', loading: 'Loading your data…', language: 'ಕನ್ನಡ' },
  kn: { overview: 'ಅವಲೋಕನ', land: 'ನನ್ನ ಭೂಮಿ', planner: 'ನೆಡುವ ಯೋಜನೆ', survival: 'ಬದುಕುಳಿದ ಸಸಿಗಳ ಟ್ರ್ಯಾಕಿಂಗ್', maintenance: 'ನಿರ್ವಹಣೆ', projects: 'ಯೋಜನೆಗಳು ಮತ್ತು ಕಾರ್ಯಕ್ರಮಗಳು', analyzer: 'ಮರ ವಿಶ್ಲೇಷಣೆ', reports: 'ವರದಿಗಳು', admin: 'ನಿರ್ವಾಹಕ ಅವಲೋಕನ', signOut: 'ನಿರ್ಗಮಿಸಿ', dashboard: 'ನಿಮ್ಮ ಪರಿಸರ ಪುನಃಸ್ಥಾಪನೆಯ ನೋಟ', welcome: 'ಮರಳಿ ಸ್ವಾಗತ', totalLand: 'ಒಟ್ಟು ಭೂಮಿ ವಿಸ್ತೀರ್ಣ', saplings: 'ನೆಟ್ಟ ಸಸಿಗಳು', living: 'ಬದುಕಿರುವ ಸಸಿಗಳು', survivalRate: 'ಬದುಕುಳಿದ ಪ್ರಮಾಣ', upcoming: 'ಮುಂಬರುವ ನಿರ್ವಹಣೆ', activeProjects: 'ಸಕ್ರಿಯ ಯೋಜನೆಗಳು', recentLand: 'ನೋಂದಾಯಿಸಿದ ಭೂಮಿ', quickActions: 'ತ್ವರಿತ ಕ್ರಮಗಳು', addLand: 'ಭೂಮಿ ನೋಂದಾಯಿಸಿ', plan: 'ಯೋಜನೆ ರಚಿಸಿ', monitor: 'ಮೇಲ್ವಿಚಾರಣೆ ದಾಖಲಿಸಿ', recentActivity: 'ಇತ್ತೀಚಿನ ಮೇಲ್ವಿಚಾರಣೆ', loading: 'ನಿಮ್ಮ ಮಾಹಿತಿ ಲೋಡ್ ಆಗುತ್ತಿದೆ…', language: 'English' },
}
const LanguageContext = createContext(null)

export function LanguageProvider({ children }) {
  const [language, setLanguage] = useState(() => localStorage.getItem('greentrack_language') === 'kn' ? 'kn' : 'en')
  const toggleLanguage = () => setLanguage((old) => {
    const next = old === 'en' ? 'kn' : 'en'
    localStorage.setItem('greentrack_language', next)
    return next
  })
  return createElement(LanguageContext.Provider, { value: { language, t: translations[language], toggleLanguage } }, children)
}

export function useLanguage() {
  const context = useContext(LanguageContext)
  if (!context) throw new Error('useLanguage must be used within LanguageProvider')
  return context
}
