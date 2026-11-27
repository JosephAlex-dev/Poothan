// ============================================================
// POOTHAN — Results Page
// ============================================================
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Sparkles, Send, CheckCircle2, AlertCircle } from 'lucide-react'
import { useAppContext } from '../context/AppContext'
import { ResultSummary } from '../components/results/ResultComponents'
import { Button } from '../components/ui/Button'
import { EmptyState } from '../components/ui/States'
import apiClient from '../api/client'

export default function Results() {
  const { state, dispatch } = useAppContext()
  const navigate = useNavigate()
  const result = state.currentResult

  const [editingFood, setEditingFood] = useState(false)
  const [foodInput, setFoodInput] = useState('')
  const [correctionStatus, setCorrectionStatus] = useState<{ type: 'success' | 'error'; text: string } | null>(null)
  const [savingCorrection, setSavingCorrection] = useState(false)

  const [geminiQuestion, setGeminiQuestion] = useState('')
  const [geminiAnswer, setGeminiAnswer] = useState<{ text: string; model?: string } | null>(null)
  const [geminiLoading, setGeminiLoading] = useState(false)
  const [geminiError, setGeminiError] = useState<string | null>(null)

  if (!result) {
    return (
      <div className="max-w-[var(--max-content)] mx-auto px-4 sm:px-6 py-12">
        <EmptyState
          icon={
            <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round"
                d="M7.5 3.75H6A2.25 2.25 0 0 0 3.75 6v1.5M16.5 3.75H18A2.25 2.25 0 0 1 20.25 6v1.5m0 9V18A2.25 2.25 0 0 1 18 20.25h-1.5m-9 0H6A2.25 2.25 0 0 1 3.75 18v-1.5M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z" />
            </svg>
          }
          title="No analysis yet"
          description="Analyze food first to see results here."
          action={
            <Button variant="primary" onClick={() => navigate('/app/analyze')}>
              Analyze Food
            </Button>
          }
        />
      </div>
    )
  }

  const handleSaveCorrection = async (e: React.FormEvent) => {
    e.preventDefault()
    const newFoodType = foodInput.trim()
    if (!newFoodType) return

    setSavingCorrection(true)
    setCorrectionStatus(null)
    try {
      if (!result.id.startsWith('sample-') && !result.isMockData) {
        await apiClient.post('/api/feedback/correction', {
          analysis_id: result.id,
          corrected_food_type: newFoodType,
        })
      }
      dispatch({ type: 'UPDATE_FOOD_TYPE', payload: { id: result.id, foodType: newFoodType } })
      setEditingFood(false)
      setCorrectionStatus({
        type: 'success',
        text: result.isMockData
          ? `Updated sample label to "${newFoodType}".`
          : `Correction saved! "${newFoodType}" has been added to the training dataset.`,
      })
    } catch {
      setCorrectionStatus({
        type: 'error',
        text: 'Could not save correction to the backend server.',
      })
    } finally {
      setSavingCorrection(false)
    }
  }

  const handleAskGemini = async (e: React.FormEvent) => {
    e.preventDefault()
    const q = geminiQuestion.trim()
    if (!q) return

    setGeminiLoading(true)
    setGeminiError(null)
    try {
      const res = await apiClient.post<{ answer: string; model?: string }>('/api/analyze/gemini-insights', {
        analysis_id: result.id,
        question: q,
      })
      setGeminiAnswer({ text: res.data.answer, model: res.data.model })
    } catch (err) {
      setGeminiError(err instanceof Error ? err.message : 'Unable to reach Gemini AI assistant.')
    } finally {
      setGeminiLoading(false)
    }
  }

  return (
    <div className="max-w-4xl py-2 space-y-6">
      {/* Back */}
      <button
        type="button"
        onClick={() => navigate('/app/analyze')}
        className="flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-slate-900 dark:hover:text-white px-3.5 py-1.5 rounded-full bg-slate-100 dark:bg-slate-800 transition-colors w-max cursor-pointer"
      >
        <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M10.5 19.5 3 12m0 0 7.5-7.5M3 12h18" />
        </svg>
        New analysis
      </button>

      {/* Page heading */}
      <div className="mb-6 space-y-3">
        <p className="text-xs font-semibold uppercase tracking-wider text-[var(--color-brand)]">
          Analysis result
        </p>
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-2xl sm:text-3xl font-semibold text-[var(--color-text)]">
            {result.foodType ? `Your ${result.foodType.toLowerCase()}` : 'Your food'}
          </h1>
          <button
            type="button"
            className="text-xs px-2.5 py-1 bg-[var(--color-bg)] hover:bg-[var(--color-border)] text-[var(--color-text-muted)] hover:text-[var(--color-text)] border border-[var(--color-border)] rounded-lg transition-colors cursor-pointer"
            onClick={() => {
              setFoodInput(result.foodType || '')
              setEditingFood(!editingFood)
              setCorrectionStatus(null)
            }}
          >
            Wrong food? Correct it
          </button>
        </div>

        {editingFood && (
          <form onSubmit={handleSaveCorrection} className="flex flex-wrap items-center gap-2 pt-1">
            <input
              type="text"
              value={foodInput}
              onChange={(e) => setFoodInput(e.target.value)}
              placeholder="Enter correct produce name..."
              maxLength={64}
              className="px-3 py-1.5 text-xs rounded-lg bg-[var(--color-surface)] border border-[var(--color-border)] text-[var(--color-text)] focus:outline-none focus:ring-2 focus:ring-[var(--color-brand)]"
            />
            <Button type="submit" variant="primary" size="sm" disabled={savingCorrection || !foodInput.trim()}>
              {savingCorrection ? 'Saving...' : 'Save Correction'}
            </Button>
            <Button type="button" variant="secondary" size="sm" onClick={() => setEditingFood(false)}>
              Cancel
            </Button>
          </form>
        )}

        {correctionStatus && (
          <div
            className={`flex items-center gap-2 text-xs px-3 py-2 rounded-lg border ${
              correctionStatus.type === 'success'
                ? 'bg-emerald-50 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-300'
                : 'bg-red-50 dark:bg-red-950/40 border-red-200 dark:border-red-800 text-red-700 dark:text-red-300'
            }`}
          >
            {correctionStatus.type === 'success' ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <AlertCircle className="w-4 h-4 shrink-0" />}
            <span>{correctionStatus.text}</span>
          </div>
        )}
      </div>

      {/* Result content */}
      <div className="max-w-2xl">
        <ResultSummary result={result} />
      </div>

      {/* Ask Gemini AI Assistant (for live backend analyses) */}
      {!result.isMockData && !result.id.startsWith('sample-') && (
        <div className="max-w-2xl rounded-2xl bg-[var(--color-surface)] border border-[var(--color-border)] p-5 space-y-3">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-emerald-500" />
            <h2 className="text-sm font-bold text-[var(--color-text)]">Ask POOTHAN Gemini AI</h2>
          </div>
          <p className="text-xs text-[var(--color-text-muted)]">
            Ask a follow-up question about storage temperature, culinary safety, or ripening for this scan.
          </p>
          <form onSubmit={handleAskGemini} className="flex flex-col sm:flex-row gap-2">
            <input
              type="text"
              value={geminiQuestion}
              onChange={(e) => setGeminiQuestion(e.target.value)}
              placeholder="e.g., Should I refrigerate this right now?"
              maxLength={500}
              className="flex-1 px-3 py-2 text-xs rounded-lg bg-[var(--color-bg)] border border-[var(--color-border)] text-[var(--color-text)] focus:outline-none focus:ring-2 focus:ring-[var(--color-brand)]"
            />
            <Button type="submit" variant="primary" size="sm" disabled={geminiLoading || !geminiQuestion.trim()} icon={<Send className="w-3.5 h-3.5" />}>
              {geminiLoading ? 'Asking...' : 'Ask Gemini'}
            </Button>
          </form>
          {geminiError && (
            <p className="text-xs text-red-600 dark:text-red-400">{geminiError}</p>
          )}
          {geminiAnswer && (
            <div className="p-3.5 rounded-xl bg-emerald-50/60 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800/60 text-xs text-[var(--color-text)] leading-relaxed space-y-1">
              <p className="whitespace-pre-wrap">{geminiAnswer.text.replace(/\*\*(.*?)\*\*/g, '$1').replace(/^\s*\*\s+/gm, '• ').replace(/\*([^*\n]+)\*/g, '$1')}</p>
              {geminiAnswer.model && (
                <p className="text-[10px] text-[var(--color-text-faint)] font-mono">
                  Answered by {geminiAnswer.model}
                </p>
              )}
            </div>
          )}
        </div>
      )}

      {/* Actions */}
      <div className="mt-10 flex flex-col sm:flex-row gap-3 max-w-sm">
        <Button
          variant="primary"
          fullWidth
          onClick={() => navigate('/app/analyze')}
        >
          Analyze Another
        </Button>
        <Button
          variant="secondary"
          fullWidth
          onClick={() => navigate('/app/food')}
        >
          View History
        </Button>
      </div>
    </div>
  )
}
