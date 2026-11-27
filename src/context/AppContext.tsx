// ============================================================
// POOTHAN — App Context & Global State
// ============================================================

import React, { createContext, useContext, useReducer, useCallback, useEffect } from 'react'
import type { ReactNode } from 'react'
import type {
  AnalysisResult,
  AnalysisInput,
  HistoryEntry,
  AppSettings,
} from '../types'

// ------ State Shape ------

interface AppState {
  currentInput: AnalysisInput | null
  currentResult: AnalysisResult | null
  history: HistoryEntry[]
  settings: AppSettings
  isAnalyzing: boolean
  analysisStage: number       // index into ANALYSIS_STAGES
  analysisError: string | null
}

// ------ Actions ------

type AppAction =
  | { type: 'SET_INPUT'; payload: AnalysisInput }
  | { type: 'START_ANALYSIS' }
  | { type: 'SET_STAGE'; payload: number }
  | { type: 'SET_RESULT'; payload: AnalysisResult }
  | { type: 'SELECT_RESULT'; payload: AnalysisResult }
  | { type: 'UPDATE_FOOD_TYPE'; payload: { id: string; foodType: string } }
  | { type: 'SET_ERROR'; payload: string }
  | { type: 'RESET_ANALYSIS' }
  | { type: 'UPDATE_SETTINGS'; payload: Partial<AppSettings> }
  | { type: 'LOAD_HISTORY'; payload: HistoryEntry[] }

// ------ Default Settings ------

const defaultSettings: AppSettings = {
  theme: 'light',
  temperatureUnit: 'C',
  shelfLifeUnit: 'days',
  showConfidenceDetails: true,
  showTechnicalLabels: false,
}

// ------ Initial State ------

const getInitialHistory = (): HistoryEntry[] => {
  try {
    const saved = localStorage.getItem('poothan_history')
    if (saved) return JSON.parse(saved)
  } catch (e) {
    console.error('Failed to parse history', e)
  }
  return []
}

const getInitialSettings = (): AppSettings => {
  try {
    const saved = localStorage.getItem('poothan_settings')
    if (saved) return { ...defaultSettings, ...JSON.parse(saved) }
  } catch (e) {
    console.error('Failed to parse settings', e)
  }
  return defaultSettings
}

const initialState: AppState = {
  currentInput: null,
  currentResult: null,
  history: getInitialHistory(),
  settings: getInitialSettings(),
  isAnalyzing: false,
  analysisStage: 0,
  analysisError: null,
}

// ------ Reducer ------

function appReducer(state: AppState, action: AppAction): AppState {
  switch (action.type) {
    case 'SET_INPUT':
      return { ...state, currentInput: action.payload, currentResult: null, analysisError: null }
    case 'START_ANALYSIS':
      return { ...state, isAnalyzing: true, analysisStage: 0, analysisError: null }
    case 'SET_STAGE':
      return { ...state, analysisStage: action.payload }
    case 'SET_RESULT': {
      // Strip large base64 data URLs before persisting history to stay inside localStorage limits
      const compactResult: AnalysisResult = {
        ...action.payload,
        inputImageUrl: action.payload.inputImageUrl?.startsWith('data:') ? undefined : action.payload.inputImageUrl,
        heatmapImageUrl: undefined,
      }
      const newEntry: HistoryEntry = {
        id: action.payload.id,
        timestamp: action.payload.timestamp,
        foodType: action.payload.foodType || 'Food',
        freshnessStage: action.payload.freshnessStage,
        estimatedShelfLife: action.payload.estimatedShelfLife,
        inputMode: action.payload.analysisMode,
        isMockData: action.payload.isMockData,
        fullResult: compactResult,
      }
      const newHistory = [newEntry, ...state.history.filter(h => h.id !== newEntry.id)].slice(0, 30)
      try {
        localStorage.setItem('poothan_history', JSON.stringify(newHistory))
      } catch (e) {
        console.error('Failed to save history', e)
      }
      return { ...state, isAnalyzing: false, currentResult: action.payload, analysisError: null, history: newHistory }
    }
    case 'SELECT_RESULT':
      return { ...state, currentResult: action.payload, analysisError: null }
    case 'UPDATE_FOOD_TYPE': {
      const { id, foodType } = action.payload
      const updatedCurrent =
        state.currentResult && state.currentResult.id === id
          ? { ...state.currentResult, foodType }
          : state.currentResult
      const updatedHistory = state.history.map((item) =>
        item.id === id
          ? {
              ...item,
              foodType,
              fullResult: item.fullResult ? { ...item.fullResult, foodType } : undefined,
            }
          : item
      )
      try {
        localStorage.setItem('poothan_history', JSON.stringify(updatedHistory))
      } catch (e) {
        console.error('Failed to update history', e)
      }
      return { ...state, currentResult: updatedCurrent, history: updatedHistory }
    }
    case 'SET_ERROR':
      return { ...state, isAnalyzing: false, analysisError: action.payload }
    case 'RESET_ANALYSIS':
      return { ...state, currentInput: null, currentResult: null, isAnalyzing: false, analysisStage: 0, analysisError: null }
    case 'UPDATE_SETTINGS':
      return { ...state, settings: { ...state.settings, ...action.payload } }
    case 'LOAD_HISTORY':
      return { ...state, history: action.payload }
    default:
      return state
  }
}

// ------ Context ------

interface AppContextValue {
  state: AppState
  dispatch: React.Dispatch<AppAction>
  setInput: (input: AnalysisInput) => void
  resetAnalysis: () => void
  updateSettings: (patch: Partial<AppSettings>) => void
}

const AppContext = createContext<AppContextValue | null>(null)

export function AppProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(appReducer, initialState)

  // Apply theme to documentElement
  useEffect(() => {
    const theme = state.settings.theme
    const root = document.documentElement

    const applyTheme = (isDark: boolean) => {
      if (isDark) {
        root.classList.add('dark')
        root.setAttribute('data-theme', 'dark')
      } else {
        root.classList.remove('dark')
        root.setAttribute('data-theme', 'light')
      }
    }

    if (theme === 'dark') {
      applyTheme(true)
    } else if (theme === 'light') {
      applyTheme(false)
    } else {
      // system default
      const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)')
      applyTheme(mediaQuery.matches)

      const handler = (e: MediaQueryListEvent) => applyTheme(e.matches)
      mediaQuery.addEventListener('change', handler)
      return () => mediaQuery.removeEventListener('change', handler)
    }
  }, [state.settings.theme])

  const setInput = useCallback((input: AnalysisInput) => {
    dispatch({ type: 'SET_INPUT', payload: input })
  }, [])

  const resetAnalysis = useCallback(() => {
    dispatch({ type: 'RESET_ANALYSIS' })
  }, [])

  const updateSettings = useCallback((patch: Partial<AppSettings>) => {
    dispatch({ type: 'UPDATE_SETTINGS', payload: patch })
    try {
      const current = localStorage.getItem('poothan_settings')
      const merged = { ...(current ? JSON.parse(current) : defaultSettings), ...patch }
      localStorage.setItem('poothan_settings', JSON.stringify(merged))
    } catch (e) {
      console.error('Failed to save settings', e)
    }
  }, [])

  return (
    <AppContext.Provider value={{ state, dispatch, setInput, resetAnalysis, updateSettings }}>
      {children}
    </AppContext.Provider>
  )
}

export function useAppContext() {
  const ctx = useContext(AppContext)
  if (!ctx) throw new Error('useAppContext must be used within AppProvider')
  return ctx
}

export type { AppState, AppAction, AppSettings }
