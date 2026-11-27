import { useState, useEffect } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { MessageSquarePlus, Sparkles, X, ChevronRight, Compass } from 'lucide-react'

export function WelcomeBanner() {
  const location = useLocation()
  const navigate = useNavigate()
  const isWorkspace = location.pathname.startsWith('/app')

  const [dismissed, setDismissed] = useState(() => {
    try {
      return sessionStorage.getItem('poothan_welcome_dismissed') === 'true'
    } catch {
      return false
    }
  })

  useEffect(() => {
    try {
      if (sessionStorage.getItem('poothan_welcome_dismissed') === 'true') {
        setDismissed(true)
      }
    } catch {
      // ignore storage errors
    }
  }, [])

  const handleDismiss = () => {
    setDismissed(true)
    try {
      sessionStorage.setItem('poothan_welcome_dismissed', 'true')
    } catch {
      // ignore storage errors
    }
  }

  const handleStartTour = () => {
    if (isWorkspace) {
      window.dispatchEvent(new CustomEvent('poothan:start-tour'))
    } else {
      navigate('/app/analyze?tour=1')
    }
  }

  if (dismissed) {
    return null
  }

  return (
    <div className="relative z-20 bg-gradient-to-r from-[#EBF9ED] via-[#F4FAF6] to-[#E9F8ED] dark:from-[#0E2016] dark:via-[#132A1E] dark:to-[#0D1F15] border-b border-[#C8E8CE] dark:border-[#1F3D2A] px-4 sm:px-8 py-2.5 sm:py-3 transition-all duration-300 overflow-hidden shadow-xs">
      {/* Radiant Emerald Aura Shimmer Line */}
      <div className="absolute bottom-0 left-0 right-0 h-[1.5px] bg-gradient-to-r from-transparent via-[#34D399]/70 to-transparent pointer-events-none" />

      <div className="max-w-7xl mx-auto flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 sm:gap-4 relative z-10">
        {/* Left: Welcome & Development Stage Message */}
        <div className="flex items-start sm:items-center gap-2.5 min-w-0">
          <div className="w-7 h-7 rounded-lg bg-[#D8F9D6] dark:bg-[#1A3826] text-[#123D25] dark:text-[#34D399] flex items-center justify-center shrink-0 mt-0.5 sm:mt-0 shadow-[0_0_12px_rgba(52,211,153,0.35)]">
            <Sparkles className="w-3.5 h-3.5 text-[#267849] dark:text-[#34D399]" />
          </div>

          <div className="text-xs text-[#10251A] dark:text-[#E8F3EB] leading-relaxed">
            <span className="font-bold text-[#123D25] dark:text-[#34D399] inline-flex items-center gap-1">
              <span>Welcome User!</span>
            </span>{' '}
            <span className="text-[#36493D] dark:text-[#BACDC0]">
              POOTHAN runs dual-model PyTorch vision + Gemini AI verification for produce freshness and shelf-life estimation.
            </span>
          </div>
        </div>

        {/* Right: CTA to Tour (only on marketing pages to avoid redundant buttons in workspace), Suggestion Box & Dismiss */}
        <div className="flex items-center gap-2 self-end sm:self-auto shrink-0 pl-9 sm:pl-0">
          {!isWorkspace && (
            <button
              type="button"
              onClick={handleStartTour}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-[#FFFFFF] dark:bg-[#1A3826] text-[#123D25] dark:text-[#D8F9D6] border border-[#C8E8CE] dark:border-[#2D5A3C] hover:bg-[#EEF7F0] dark:hover:bg-[#224430] transition-all shadow-xs active:scale-95 cursor-pointer"
              title="Take an interactive guide tour of POOTHAN"
            >
              <Compass className="w-3.5 h-3.5 text-[#267849] dark:text-[#34D399]" />
              <span>App Tour</span>
            </button>
          )}

          <Link
            to="/app/feedback"
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold bg-[#123D25] dark:bg-[#267849] hover:bg-[#1C5634] dark:hover:bg-[#318C58] text-white shadow-xs transition-all active:scale-95 group hover:shadow-[0_0_14px_rgba(52,211,153,0.3)]"
          >
            <MessageSquarePlus className="w-3.5 h-3.5 text-[#D8F9D6]" />
            <span>Suggestion Box</span>
            <ChevronRight className="w-3 h-3 group-hover:translate-x-0.5 transition-transform" />
          </Link>

          <button
            type="button"
            onClick={handleDismiss}
            className="p-1 rounded-md text-[#657168] hover:text-[#10251A] dark:text-[#8D9B91] dark:hover:text-white hover:bg-[#DDE4DB]/60 dark:hover:bg-[#1A3826]/60 transition-colors cursor-pointer"
            title="Dismiss message for this session"
            aria-label="Dismiss welcome message"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  )
}
