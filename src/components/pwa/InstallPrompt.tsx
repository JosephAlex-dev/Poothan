import { useState, useEffect } from 'react'
import { Download, Share2, PlusSquare, X, CheckCircle, Smartphone, Monitor } from 'lucide-react'

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed'; platform: string }>
}

export function InstallPrompt() {
  const [deferredPrompt, setDeferredPrompt] = useState<BeforeInstallPromptEvent | null>(null)
  const [isInstalled, setIsInstalled] = useState(false)
  const [showIOSModal, setShowIOSModal] = useState(false)
  const [showDesktopModal, setShowDesktopModal] = useState(false)
  const [isDismissed, setIsDismissed] = useState(false)

  // Detect iOS browser
  const isIOS = typeof navigator !== 'undefined' && /iPad|iPhone|iPod/.test(navigator.userAgent) && !(window as any).MSStream

  useEffect(() => {
    // Check if app is running in standalone mode (already installed)
    const isStandalone = window.matchMedia('(display-mode: standalone)').matches || (window.navigator as any).standalone === true
    if (isStandalone) {
      setIsInstalled(true)
    }

    // Check localStorage dismissal
    const dismissed = localStorage.getItem('poothan_pwa_dismissed')
    if (dismissed === 'true') {
      setIsDismissed(true)
    }

    const handleBeforeInstall = (e: Event) => {
      e.preventDefault()
      setDeferredPrompt(e as BeforeInstallPromptEvent)
    }

    const handleAppInstalled = () => {
      setIsInstalled(true)
      setDeferredPrompt(null)
      localStorage.removeItem('poothan_pwa_dismissed')
    }

    const handleManualTrigger = () => {
      if (deferredPrompt) {
        deferredPrompt.prompt()
      } else if (isIOS) {
        setShowIOSModal(true)
      } else {
        setShowDesktopModal(true)
      }
    }

    window.addEventListener('beforeinstallprompt', handleBeforeInstall)
    window.addEventListener('appinstalled', handleAppInstalled)
    window.addEventListener('poothan:trigger-install', handleManualTrigger)

    return () => {
      window.removeEventListener('beforeinstallprompt', handleBeforeInstall)
      window.removeEventListener('appinstalled', handleAppInstalled)
      window.removeEventListener('poothan:trigger-install', handleManualTrigger)
    }
  }, [deferredPrompt, isIOS])

  const handleInstallClick = async () => {
    if (deferredPrompt) {
      deferredPrompt.prompt()
      const { outcome } = await deferredPrompt.userChoice
      if (outcome === 'accepted') {
        setIsInstalled(true)
      }
      setDeferredPrompt(null)
    } else if (isIOS) {
      setShowIOSModal(true)
    } else {
      setShowDesktopModal(true)
    }
  }

  const handleDismiss = () => {
    setIsDismissed(true)
    localStorage.setItem('poothan_pwa_dismissed', 'true')
  }

  if (isInstalled) {
    return null
  }

  return (
    <>
      {/* Floating Install Pill Banner (Only when prompt is active or on iOS and not dismissed) */}
      {!isDismissed && (deferredPrompt || isIOS) && (
        <div className="fixed bottom-20 sm:bottom-6 left-3 right-3 sm:left-auto sm:right-6 z-50 max-w-sm bg-white dark:bg-[#121D16] rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] shadow-2xl p-3.5 sm:p-4 flex items-center justify-between gap-3 animate-in fade-in slide-in-from-bottom-3 duration-300">
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-10 h-10 rounded-xl bg-[#D8F9D6] dark:bg-[#102E1B] p-1 flex items-center justify-center shrink-0">
              <img src="/logo.png" alt="POOTHAN" className="w-full h-full object-contain" />
            </div>
            <div className="min-w-0">
              <h4 className="text-xs font-bold text-[#10251A] dark:text-white truncate">Install POOTHAN Web App</h4>
              <p className="text-[11px] text-[#657168] dark:text-[#9BB1A1] truncate">Offline access & full-screen camera</p>
            </div>
          </div>

          <div className="flex items-center gap-1.5 shrink-0">
            <button
              onClick={handleInstallClick}
              className="px-3 py-1.5 bg-[#123D25] dark:bg-[#267849] hover:bg-[#1C5634] dark:hover:bg-[#318C58] text-white text-xs font-bold rounded-lg shadow-sm transition-all flex items-center gap-1.5 cursor-pointer active:scale-95"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Install</span>
            </button>
            <button
              onClick={handleDismiss}
              className="p-1.5 rounded-lg text-gray-400 hover:text-gray-600 dark:hover:text-gray-200 transition-colors cursor-pointer"
              title="Dismiss"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* iOS Safari Modal Instructions */}
      {showIOSModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-xs p-4">
          <div className="bg-white dark:bg-[#121D16] rounded-3xl border border-[#DDE4DB] dark:border-[#1F3325] max-w-md w-full p-6 shadow-2xl relative">
            <button
              onClick={() => setShowIOSModal(false)}
              className="absolute top-4 right-4 p-2 text-gray-400 hover:text-gray-600 dark:hover:text-white cursor-pointer"
            >
              <X className="w-5 h-5" />
            </button>
            <div className="w-12 h-12 rounded-2xl bg-[#D8F9D6] dark:bg-[#102E1B] p-1.5 flex items-center justify-center mb-4 shadow-xs">
              <img src="/logo.png" alt="POOTHAN Logo" className="w-full h-full object-contain" />
            </div>
            <h3 className="text-lg font-bold text-[#10251A] dark:text-white">Install POOTHAN on iOS / iPhone</h3>
            <p className="text-xs text-[#657168] dark:text-[#9BB1A1] mt-1 mb-4">
              Add this web app to your Home Screen for full-screen camera and offline use:
            </p>
            <div className="space-y-3 text-xs text-[#10251A] dark:text-gray-200">
              <div className="flex items-start gap-3 p-3 rounded-xl bg-[#F7F8F4] dark:bg-[#0B120E] border border-[#DDE4DB] dark:border-[#1F3325]">
                <Share2 className="w-4 h-4 text-[#123D25] dark:text-[#34D399] shrink-0 mt-0.5" />
                <span>1. Tap the <strong>Share</strong> icon in Safari's toolbar at the bottom.</span>
              </div>
              <div className="flex items-start gap-3 p-3 rounded-xl bg-[#F7F8F4] dark:bg-[#0B120E] border border-[#DDE4DB] dark:border-[#1F3325]">
                <PlusSquare className="w-4 h-4 text-[#123D25] dark:text-[#34D399] shrink-0 mt-0.5" />
                <span>2. Scroll down in the share sheet and tap <strong>Add to Home Screen</strong>.</span>
              </div>
              <div className="flex items-start gap-3 p-3 rounded-xl bg-[#F7F8F4] dark:bg-[#0B120E] border border-[#DDE4DB] dark:border-[#1F3325]">
                <CheckCircle className="w-4 h-4 text-[#267849] dark:text-[#34D399] shrink-0 mt-0.5" />
                <span>3. Tap <strong>Add</strong> in the top-right corner to complete.</span>
              </div>
            </div>
            <button
              onClick={() => setShowIOSModal(false)}
              className="w-full mt-5 py-2.5 bg-[#123D25] dark:bg-[#267849] text-white text-xs font-bold rounded-lg shadow-sm hover:bg-[#1C5634] dark:hover:bg-[#318C58] transition-all cursor-pointer"
            >
              Got it
            </button>
          </div>
        </div>
      )}

      {/* Desktop / Android Fallback Modal Instructions */}
      {showDesktopModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-xs p-4">
          <div className="bg-white dark:bg-[#121D16] rounded-3xl border border-[#DDE4DB] dark:border-[#1F3325] max-w-md w-full p-6 shadow-2xl relative">
            <button
              onClick={() => setShowDesktopModal(false)}
              className="absolute top-4 right-4 p-2 text-gray-400 hover:text-gray-600 dark:hover:text-white cursor-pointer"
            >
              <X className="w-5 h-5" />
            </button>
            <div className="w-12 h-12 rounded-2xl bg-[#D8F9D6] dark:bg-[#102E1B] p-1.5 flex items-center justify-center mb-4 shadow-xs">
              <img src="/logo.png" alt="POOTHAN Logo" className="w-full h-full object-contain" />
            </div>
            <h3 className="text-lg font-bold text-[#10251A] dark:text-white">Install POOTHAN as a Web App</h3>
            <p className="text-xs text-[#657168] dark:text-[#9BB1A1] mt-1 mb-4">
              Install directly from your browser for a native desktop or mobile application experience:
            </p>
            <div className="space-y-3 text-xs text-[#10251A] dark:text-gray-200">
              <div className="flex items-start gap-3 p-3 rounded-xl bg-[#F7F8F4] dark:bg-[#0B120E] border border-[#DDE4DB] dark:border-[#1F3325]">
                <Monitor className="w-4 h-4 text-[#123D25] dark:text-[#34D399] shrink-0 mt-0.5" />
                <span><strong>On Chrome / Edge / Brave:</strong> Look for the <em>Install icon</em> (computer with a downward arrow) in the right side of the URL address bar, or click Browser Menu (⋮) &rarr; <em>Install POOTHAN</em>.</span>
              </div>
              <div className="flex items-start gap-3 p-3 rounded-xl bg-[#F7F8F4] dark:bg-[#0B120E] border border-[#DDE4DB] dark:border-[#1F3325]">
                <Smartphone className="w-4 h-4 text-[#123D25] dark:text-[#34D399] shrink-0 mt-0.5" />
                <span><strong>On Android:</strong> Tap the three dots (⋮) in the top-right corner of Chrome and select <em>Add to Home screen</em> or <em>Install app</em>.</span>
              </div>
            </div>
            <button
              onClick={() => setShowDesktopModal(false)}
              className="w-full mt-5 py-2.5 bg-[#123D25] dark:bg-[#267849] text-white text-xs font-bold rounded-lg shadow-sm hover:bg-[#1C5634] dark:hover:bg-[#318C58] transition-all cursor-pointer"
            >
              Understood
            </button>
          </div>
        </div>
      )}
    </>
  )
}
