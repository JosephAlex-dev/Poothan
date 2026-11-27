// ============================================================
// POOTHAN — Analysis Progress Screen
// Staged progress without fake percentages.
// ============================================================
import { useEffect, useState } from 'react'
import { ANALYSIS_STAGES } from '../../api/mock/mockData'
import { clsx } from 'clsx'

interface AnalysisProgressProps {
  onComplete?: () => void
  // Pass the total real duration to sync stages
  totalDurationMs?: number
}

export function AnalysisProgress({ onComplete, totalDurationMs = 1500 }: AnalysisProgressProps) {
  const [stage, setStage] = useState(0)

  const stageCount = ANALYSIS_STAGES.length
  const stageInterval = totalDurationMs / stageCount

  useEffect(() => {
    const timers: ReturnType<typeof setTimeout>[] = []

    ANALYSIS_STAGES.forEach((_, i) => {
      if (i === 0) return  // starts at 0
      timers.push(
        setTimeout(() => setStage(i), stageInterval * i),
      )
    })

    return () => timers.forEach(clearTimeout)
  }, [stageInterval])

  // Notify parent when done (if needed for UI flow without awaiting API)
  useEffect(() => {
    if (stage === stageCount - 1 && onComplete) {
      const t = setTimeout(onComplete, stageInterval)
      return () => clearTimeout(t)
    }
  }, [stage, stageCount, stageInterval, onComplete])

  return (
    <div className="flex flex-col items-center gap-10 py-10 px-4 animate-fade-in">
      {/* Spinner */}
      <div className="relative w-20 h-20">
        <svg className="w-20 h-20 animate-spin-slow text-[var(--color-brand-light)]" viewBox="0 0 80 80" fill="none">
          <circle cx="40" cy="40" r="36" stroke="currentColor" strokeWidth="6" />
        </svg>
        <svg className="w-20 h-20 absolute inset-0" viewBox="0 0 80 80" fill="none">
          <circle
            cx="40" cy="40" r="36"
            stroke="var(--color-brand)"
            strokeWidth="6"
            strokeLinecap="round"
            strokeDasharray="226"
            strokeDashoffset={226 - (226 * (stage + 1)) / stageCount}
            className="transition-all duration-700 ease-out"
            style={{ transformOrigin: 'center', transform: 'rotate(-90deg)' }}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <svg className="w-8 h-8 text-[var(--color-brand)]" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
            <path strokeLinecap="round" strokeLinejoin="round"
              d="M15.75 10.5V6a3.75 3.75 0 10-7.5 0v4.5m11.356-1.993l1.263 12c.07.665-.45 1.243-1.119 1.243H4.25a1.125 1.125 0 01-1.12-1.243l1.264-12A1.125 1.125 0 015.513 7.5h12.974c.576 0 1.059.435 1.119 1.007ZM8.625 10.5a.375.375 0 11-.75 0 .375.375 0 01.75 0Zm5.625 0a.375.375 0 11-.75 0 .375.375 0 01.75 0Z" />
          </svg>
        </div>
      </div>

      {/* Heading */}
      <div className="text-center">
        <p className="text-sm font-medium text-[var(--color-text-muted)] mb-2">Preparing your analysis</p>
        <p className="text-xl font-semibold text-[var(--color-text)] transition-all duration-300">
          {ANALYSIS_STAGES[stage]?.label}…
        </p>
      </div>

      {/* Stage dots */}
      <div className="flex flex-col gap-3 w-full max-w-xs">
        {ANALYSIS_STAGES.map((s, i) => (
          <div key={s.id} className="flex items-center gap-3">
            <div className={clsx(
              'w-5 h-5 rounded-full flex items-center justify-center shrink-0 transition-all duration-300',
              i < stage
                ? 'bg-[var(--color-brand)] text-white'
                : i === stage
                  ? 'border-2 border-[var(--color-brand)] bg-[var(--color-brand-light)] animate-pulse-soft'
                  : 'border-2 border-[var(--color-border)] bg-[var(--color-surface)]',
            )}>
              {i < stage && (
                <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="m4.5 12.75 6 6 9-13.5" />
                </svg>
              )}
            </div>
            <span className={clsx(
              'text-sm transition-colors duration-300',
              i === stage ? 'font-semibold text-[var(--color-text)]' : 'text-[var(--color-text-muted)]',
            )}>
              {s.label}
            </span>
          </div>
        ))}
      </div>

      <p className="text-xs text-[var(--color-text-faint)] text-center max-w-xs">
        This may take a moment depending on the information provided.
      </p>
    </div>
  )
}
