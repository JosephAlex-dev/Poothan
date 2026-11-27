import { useState, useEffect, useRef, useCallback } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import {
  Play,
  Pause,
  ArrowRight,
  ArrowLeft,
  X,
  Download,
  Scan,
  Layers,
  MessageSquare,
  Check
} from 'lucide-react'

interface TourStep {
  id: string
  route: string
  targetId: string
  shortTitle: string
  shortDesc: string
  icon: typeof Scan
}

const TOUR_STEPS: TourStep[] = [
  {
    id: 'scanner',
    route: '/app/analyze',
    targetId: 'tour-scanner-dropzone',
    shortTitle: 'Optical Produce Scanner',
    shortDesc: 'Drop produce photos or use camera. AI differentiates rot from ripening sugar spots.',
    icon: Scan
  },
  {
    id: 'results',
    route: '/app/food',
    targetId: 'tour-food-metrics',
    shortTitle: 'Freshness & Shelf Life',
    shortDesc: 'Tracks Freshness Score and remaining shelf-life days across scanned inventory.',
    icon: Layers
  },
  {
    id: 'feedback',
    route: '/app/feedback',
    targetId: 'tour-feedback-form',
    shortTitle: 'Suggestions & Feedback Hub',
    shortDesc: 'Drop observations or bug reports with shared persistent status updates.',
    icon: MessageSquare
  },
  {
    id: 'download',
    route: '/app/food',
    targetId: 'tour-pwa-install',
    shortTitle: 'Install as Web App',
    shortDesc: 'Install to Home Screen (PWA) for offline access and standalone launch.',
    icon: Download
  }
]

const AUTO_PLAY_SECONDS = 7

interface AutomatedAppTourProps {
  isActive: boolean
  onClose: () => void
}

export function AutomatedAppTour({ isActive, onClose }: AutomatedAppTourProps) {
  const [currentStepIdx, setCurrentStepIdx] = useState(0)
  // Default to manual stepping so the tour never unexpectedly hijacks navigation
  const [isPlaying, setIsPlaying] = useState(false)
  const [progressPct, setProgressPct] = useState(0)
  const [targetRect, setTargetRect] = useState<DOMRect | null>(null)

  const navigate = useNavigate()
  const location = useLocation()
  const animFrameRef = useRef<number | null>(null)
  const startTimeRef = useRef<number | null>(null)

  const step = TOUR_STEPS[currentStepIdx]
  const isFirst = currentStepIdx === 0
  const isLast = currentStepIdx === TOUR_STEPS.length - 1

  // Read target bounding box ONLY (never call scrollIntoView inside scroll listeners!)
  const updateTargetRect = useCallback(() => {
    const el = document.getElementById(step.targetId)
    if (el) {
      setTargetRect(el.getBoundingClientRect())
    } else {
      setTargetRect(null)
    }
  }, [step.targetId])

  // Navigate to step route and scroll once when step changes
  useEffect(() => {
    if (!isActive) return

    if (location.pathname !== step.route) {
      navigate(step.route)
    }

    const scrollOnceAndMeasure = () => {
      const el = document.getElementById(step.targetId)
      if (el) {
        el.scrollIntoView({ behavior: 'auto', block: 'center' })
        setTargetRect(el.getBoundingClientRect())
      } else {
        setTargetRect(null)
      }
    }

    const t1 = setTimeout(scrollOnceAndMeasure, 120)
    const t2 = setTimeout(updateTargetRect, 350)

    startTimeRef.current = null
    setProgressPct(0)

    return () => {
      clearTimeout(t1)
      clearTimeout(t2)
    }
  }, [currentStepIdx, isActive, step.route, step.targetId, location.pathname, navigate, updateTargetRect])

  // Recalculate rect only on resize / scroll (no scrollIntoView!)
  useEffect(() => {
    if (!isActive) return

    window.addEventListener('resize', updateTargetRect)
    window.addEventListener('scroll', updateTargetRect, true)

    return () => {
      window.removeEventListener('resize', updateTargetRect)
      window.removeEventListener('scroll', updateTargetRect, true)
    }
  }, [isActive, updateTargetRect])

  // Optional auto-advance loop when user clicks Play
  useEffect(() => {
    if (!isActive || !isPlaying) {
      if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current)
      return
    }

    const durationMs = AUTO_PLAY_SECONDS * 1000

    const tick = (now: number) => {
      if (!startTimeRef.current) {
        startTimeRef.current = now
      }
      const elapsed = now - startTimeRef.current
      const pct = Math.min(100, (elapsed / durationMs) * 100)
      setProgressPct(pct)

      if (elapsed >= durationMs) {
        if (currentStepIdx < TOUR_STEPS.length - 1) {
          setCurrentStepIdx((prev) => prev + 1)
        } else {
          setIsPlaying(false)
        }
      } else {
        animFrameRef.current = requestAnimationFrame(tick)
      }
    }

    animFrameRef.current = requestAnimationFrame(tick)

    return () => {
      if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current)
    }
  }, [isActive, isPlaying, currentStepIdx])

  const handleNext = () => {
    if (currentStepIdx < TOUR_STEPS.length - 1) {
      setCurrentStepIdx((prev) => prev + 1)
    } else {
      handleFinish()
    }
  }

  const handlePrev = () => {
    if (currentStepIdx > 0) {
      setCurrentStepIdx((prev) => prev - 1)
    }
  }

  const handleFinish = () => {
    setIsPlaying(false)
    setCurrentStepIdx(0)
    try {
      localStorage.setItem('poothan_tour_completed', 'true')
    } catch {
      // ignore storage errors
    }
    onClose()
  }

  const handleTriggerInstall = () => {
    window.dispatchEvent(new CustomEvent('poothan:trigger-install'))
  }

  if (!isActive) return null

  const StepIcon = step.icon

  return (
    <div className="fixed inset-0 z-50 pointer-events-none select-none" role="dialog" aria-label="POOTHAN Guided Tour">
      {/* Subtle Target Focus Ring */}
      {targetRect && targetRect.width > 0 && targetRect.height > 0 && (
        <div
          className="fixed transition-all duration-200 ease-out rounded-2xl pointer-events-none"
          style={{
            top: Math.max(6, targetRect.top - 6),
            left: Math.max(6, targetRect.left - 6),
            width: targetRect.width + 12,
            height: targetRect.height + 12,
            boxShadow: '0 0 0 4px rgba(52, 211, 153, 0.9), 0 0 30px rgba(52, 211, 153, 0.45)',
            border: '2px dashed #34D399'
          }}
        >
          <span className="absolute -top-2.5 -right-2.5 flex h-5 w-5">
            <span className="relative inline-flex rounded-full h-5 w-5 bg-[#123D25] border border-[#34D399] text-[9px] font-bold text-white items-center justify-center">
              {currentStepIdx + 1}
            </span>
          </span>
        </div>
      )}

      {/* Floating Tour Controls Pill */}
      <div className="fixed bottom-20 lg:bottom-6 left-3 right-3 sm:left-1/2 sm:-translate-x-1/2 sm:w-full sm:max-w-xl z-50 pointer-events-auto">
        <div className="bg-[#10251A]/95 dark:bg-[#07130B]/95 backdrop-blur-md text-white rounded-2xl border border-[#267849]/80 shadow-[0_12px_40px_rgba(0,0,0,0.6)] p-3.5 sm:px-4 sm:py-3 space-y-2.5">
          {isPlaying && (
            <div className="w-full bg-[#1C3E2A] h-1 rounded-full overflow-hidden">
              <div
                className="bg-[#34D399] h-full transition-all duration-100 ease-linear rounded-full"
                style={{ width: `${progressPct}%` }}
              />
            </div>
          )}

          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-start gap-2.5 min-w-0 flex-1">
              <div className="w-8 h-8 rounded-lg bg-[#1C3E2A] text-[#34D399] flex items-center justify-center shrink-0 border border-[#267849]">
                <StepIcon className="w-4 h-4" />
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-1.5 flex-wrap">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-[#34D399] bg-[#143322] px-1.5 py-0.5 rounded border border-[#267849]/50 shrink-0">
                    Step {currentStepIdx + 1}/{TOUR_STEPS.length}
                  </span>
                  <h4 className="text-xs font-bold text-white">{step.shortTitle}</h4>
                </div>
                <p className="text-[11px] text-[#C5D9CB] mt-0.5 leading-snug">
                  {step.shortDesc}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-1.5 shrink-0 self-end sm:self-center">
              {step.id === 'download' && (
                <button
                  type="button"
                  onClick={handleTriggerInstall}
                  className="px-2.5 py-1.5 rounded-lg text-xs font-bold bg-[#267849] hover:bg-[#318C58] text-white flex items-center gap-1 shadow-xs cursor-pointer active:scale-95"
                  title="Trigger Install Prompt"
                >
                  <Download className="w-3 h-3" />
                  <span>Install</span>
                </button>
              )}

              <button
                type="button"
                onClick={() => setIsPlaying(!isPlaying)}
                className="p-1.5 rounded-lg bg-[#1C3E2A] hover:bg-[#267849] text-[#D8F9D6] transition-colors cursor-pointer"
                title={isPlaying ? 'Pause Auto-Advance' : 'Auto-Play Tour'}
                aria-label={isPlaying ? 'Pause Auto-Advance' : 'Auto-Play Tour'}
              >
                {isPlaying ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
              </button>

              <button
                type="button"
                onClick={handlePrev}
                disabled={isFirst}
                className="p-1.5 rounded-lg bg-[#1C3E2A] hover:bg-[#267849] text-[#D8F9D6] disabled:opacity-30 transition-colors cursor-pointer"
                title="Previous Step"
                aria-label="Previous Step"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
              </button>

              <button
                type="button"
                onClick={handleNext}
                className="px-3 py-1.5 rounded-lg text-xs font-bold bg-[#34D399] text-[#0A1A11] hover:bg-[#4EEDA9] flex items-center gap-1 cursor-pointer active:scale-95 transition-all shadow-xs"
                title={isLast ? 'Complete Tour' : 'Next Step'}
              >
                <span>{isLast ? 'Done' : 'Next'}</span>
                {isLast ? <Check className="w-3.5 h-3.5" /> : <ArrowRight className="w-3.5 h-3.5" />}
              </button>

              <button
                type="button"
                onClick={handleFinish}
                className="p-1.5 rounded-lg text-[#8EA897] hover:text-white hover:bg-white/10 cursor-pointer ml-0.5"
                title="Close Tour"
                aria-label="Close Tour"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
