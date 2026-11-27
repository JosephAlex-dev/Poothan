import { useState, useEffect } from 'react'
import type { ReactNode } from 'react'
import { NavLink, Link, useLocation } from 'react-router-dom'
import {
  Apple,
  Scan,
  Settings as SettingsIcon,
  Plus,
  ArrowLeft,
  Cpu,
  Thermometer,
  Layers,
  ChevronRight,
  Menu,
  X,
  Download,
  MessageSquare,
  Compass
} from 'lucide-react'
import { useAppContext } from '../../context/AppContext'
import { InstallPrompt } from '../pwa/InstallPrompt'
import { ThemeToggle } from '../ui/ThemeToggle'
import { WelcomeBanner } from '../common/WelcomeBanner'
import { AutomatedAppTour } from '../tour/AutomatedAppTour'

interface AppWorkspaceLayoutProps {
  children: ReactNode
}

export function AppWorkspaceLayout({ children }: AppWorkspaceLayoutProps) {
  const { state } = useAppContext()
  const location = useLocation()
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false)
  const [tourOpen, setTourOpen] = useState(false)

  // Launch tour only when explicitly requested via ?tour=1 query param or global event
  useEffect(() => {
    const params = new URLSearchParams(location.search)
    if (params.get('tour') === '1') {
      setTourOpen(true)
    }
  }, [location.search])

  // Listen for global custom event to trigger the tour on demand
  useEffect(() => {
    const handleStartTour = () => setTourOpen(true)
    window.addEventListener('poothan:start-tour', handleStartTour)
    return () => window.removeEventListener('poothan:start-tour', handleStartTour)
  }, [])

  const NAV_ITEMS = [
    { to: '/app/food', label: 'My Food', icon: Apple, badge: state.history.length > 0 ? state.history.length : undefined },
    { to: '/app/analyze', label: 'Optical Scanner', icon: Scan },
    { to: '/app/results', label: 'Analysis Results', icon: Layers },
    { to: '/app/feedback', label: 'Suggestions & Feedback', icon: MessageSquare },
    { to: '/app/settings', label: 'Settings', icon: SettingsIcon },
  ]

  return (
    <div className="min-h-screen bg-[#F7F8F4] dark:bg-[#0B120E] text-[#10251A] dark:text-[#F4FAF5] flex flex-col font-sans selection:bg-[#123D25] dark:selection:bg-[#267849] selection:text-white transition-colors duration-200">
      {/* PWA Prompt */}
      <InstallPrompt />

      {/* Automated Live Interactive Walkthrough */}
      <AutomatedAppTour isActive={tourOpen} onClose={() => setTourOpen(false)} />

      <div className="flex-1 flex overflow-hidden">
        {/* Left Dark Forest-Green Sidebar (Matching Screenshot 5) */}
        <aside className="hidden lg:flex w-64 bg-[#0E281A] dark:bg-[#07130B] flex-col justify-between shrink-0 text-white z-40 border-r border-[#1C3E2A] dark:border-[#122218] transition-colors duration-200">
          {/* Top Brand & Navigation */}
          <div className="flex flex-col p-5">
            {/* Logo */}
            <Link to="/" className="flex items-center gap-3 mb-8 group">
              <div className="w-9 h-9 rounded-lg bg-[#D8F9D6] p-1 flex items-center justify-center shadow-sm group-hover:scale-105 transition-transform">
                <img src="/logo.png" alt="POOTHAN Logo" className="w-full h-full object-contain" />
              </div>
              <div className="flex flex-col">
                <span className="font-extrabold tracking-tight text-base text-white">
                  POOTHAN
                </span>
                <span className="text-[10px] uppercase font-semibold tracking-wider text-[#A3BFAB]">
                  Workspace v2.4
                </span>
              </div>
            </Link>

            {/* Nav Menu */}
            <p className="text-[11px] font-bold uppercase tracking-wider text-[#63836E] mb-3 px-3">
              Core Modules
            </p>
            <nav className="flex flex-col gap-1.5" aria-label="Main Navigation">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon
                const isActive = location.pathname === item.to || (item.to === '/app/food' && location.pathname === '/app')

                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={`flex items-center justify-between px-3.5 py-2.5 rounded-lg text-xs font-medium transition-all ${
                      isActive
                        ? 'bg-[#1C3E2A] text-[#D8F9D6] font-semibold shadow-inner'
                        : 'text-[#C5D9CB] hover:bg-[#143322] hover:text-white'
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <Icon className={`w-4 h-4 ${isActive ? 'text-[#D8F9D6]' : 'text-[#8EA897]'}`} />
                      <span>{item.label}</span>
                    </div>
                    {item.badge !== undefined && (
                      <span className={`text-[10px] px-2 py-0.5 rounded-full font-bold ${
                        isActive ? 'bg-[#D8F9D6] text-[#0E281A]' : 'bg-[#1C3E2A] text-[#A3BFAB]'
                      }`}>
                        {item.badge}
                      </span>
                    )}
                  </NavLink>
                )
              })}
            </nav>
          </div>

          {/* Bottom Sidebar Tools & Profile */}
          <div className="p-4 border-t border-[#1C3E2A] dark:border-[#122218] flex flex-col gap-2.5">
            {/* Edge GPU Status */}
            <div className="bg-[#143322] dark:bg-[#0E1A12] p-3 rounded-lg border border-[#1C3E2A] dark:border-[#122218] flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-2 h-2 rounded-full bg-[#34D399] animate-pulse" />
                <div className="flex flex-col">
                  <span className="text-[11px] font-semibold text-white">Edge CV Engine</span>
                  <span className="text-[9px] text-[#8EA897]">CUDA 12.1 • &lt;140ms</span>
                </div>
              </div>
              <Cpu className="w-4 h-4 text-[#8EA897]" />
            </div>

            {/* Guided Tour Trigger Button */}
            <button
              type="button"
              onClick={() => setTourOpen(true)}
              className="flex items-center justify-between text-xs text-[#D8F9D6] bg-[#143322] hover:bg-[#1C3E2A] dark:bg-[#0E1A12] dark:hover:bg-[#14281B] px-3 py-2 rounded-lg transition-colors border border-[#1C3E2A] cursor-pointer"
              title="Start automated app walkthrough"
            >
              <div className="flex items-center gap-2">
                <Compass className="w-3.5 h-3.5 text-[#34D399]" />
                <span className="font-medium">Guided App Tour</span>
              </div>
              <span className="text-[10px] text-[#34D399] font-mono">Auto</span>
            </button>

            {/* Install Web App Trigger */}
            <button
              id="tour-pwa-install"
              type="button"
              onClick={() => window.dispatchEvent(new CustomEvent('poothan:trigger-install'))}
              className="flex items-center justify-between text-xs text-[#C5D9CB] hover:text-white bg-[#143322]/60 hover:bg-[#1C3E2A] dark:bg-[#0E1A12]/60 dark:hover:bg-[#14281B] px-3 py-2 rounded-lg transition-colors border border-[#1C3E2A] cursor-pointer"
              title="Install POOTHAN Web App"
            >
              <div className="flex items-center gap-2">
                <Download className="w-3.5 h-3.5 text-[#8EA897]" />
                <span>Install Web App</span>
              </div>
              <span className="text-[10px] text-[#8EA897] font-mono">PWA</span>
            </button>

            {/* Back to Marketing Site */}
            <Link
              to="/"
              className="flex items-center justify-between text-xs text-[#A3BFAB] hover:text-white hover:bg-[#143322] dark:hover:bg-[#0E1A12] px-3 py-2 rounded-lg transition-colors"
            >
              <div className="flex items-center gap-2">
                <ArrowLeft className="w-3.5 h-3.5" />
                <span>Return to Overview</span>
              </div>
              <span className="text-[10px] text-[#63836E]">Home</span>
            </Link>
          </div>
        </aside>

        {/* Right Main Body */}
        <div className="flex-1 flex flex-col min-w-0 overflow-y-auto">
          {/* Top Workspace Bar */}
          <header className="sticky top-0 z-30 bg-[#FFFFFF] dark:bg-[#121D16] border-b border-[#DDE4DB] dark:border-[#1F3325] px-4 sm:px-8 py-3 flex items-center justify-between gap-4 transition-colors duration-200">
            
            {/* Mobile Sidebar Toggle & Page Label */}
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileSidebarOpen(!mobileSidebarOpen)}
                className="lg:hidden p-2 rounded-lg text-[#10251A] dark:text-white hover:bg-[#EEF2EC] dark:hover:bg-[#1C2E21] cursor-pointer"
                aria-label="Toggle Navigation"
              >
                {mobileSidebarOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
              </button>
              <div className="hidden sm:flex items-center gap-2 text-xs text-[#657168] dark:text-[#9BB1A1]">
                <span>POOTHAN</span>
                <ChevronRight className="w-3 h-3 text-[#A3BFAB]" />
                <span className="font-semibold text-[#10251A] dark:text-white capitalize">
                  {location.pathname.replace('/app/', '').replace('/', '') || 'Food Inventory'}
                </span>
              </div>
            </div>

            {/* Center / Right Controls & Theme Switcher */}
            <div className="flex items-center gap-2.5 sm:gap-3 flex-1 justify-end max-w-2xl">
              {/* Storage preset badge */}
              <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-full bg-[#EEF2EC] dark:bg-[#16241B] border border-[#DDE4DB] dark:border-[#1F3325] text-xs text-[#123D25] dark:text-[#D8F9D6] font-medium">
                <Thermometer className="w-3.5 h-3.5 text-[#267849] dark:text-[#34D399]" />
                <span>Ambient: 22°C (Arrhenius Active)</span>
              </div>

              {/* Interactive App Tour Pill Button */}
              <button
                type="button"
                onClick={() => setTourOpen(true)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-[#EBF9ED] dark:bg-[#143322] hover:bg-[#D8F9D6] dark:hover:bg-[#1A422C] border border-[#BDE7BB] dark:border-[#1C3E2A] text-xs font-bold text-[#123D25] dark:text-[#34D399] transition-all cursor-pointer shadow-2xs active:scale-95"
                title="Start automated app walkthrough"
              >
                <Compass className="w-3.5 h-3.5 text-[#267849] dark:text-[#34D399]" />
                <span>App Tour</span>
              </button>

              {/* Theme Toggle Button */}
              <ThemeToggle />

              {/* Quick Scan Action */}
              <Link
                to="/app/analyze"
                className="inline-flex items-center gap-2 px-3.5 py-2 bg-[#123D25] dark:bg-[#267849] hover:bg-[#1C5634] dark:hover:bg-[#318C58] text-white text-xs font-semibold rounded-lg shadow-sm transition-all active:scale-95 shrink-0"
              >
                <Plus className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">New Visual Scan</span>
                <span className="sm:hidden">Scan</span>
              </Link>
            </div>
          </header>

          {/* Mobile Sidebar Drawer */}
          {mobileSidebarOpen && (
            <div className="lg:hidden fixed inset-0 z-50 bg-black/60 flex">
              <div className="w-72 bg-[#0E281A] dark:bg-[#07130B] h-full p-5 flex flex-col justify-between text-white">
                <div>
                  <div className="flex items-center justify-between mb-6">
                    <div className="flex items-center gap-2.5">
                      <div className="w-8 h-8 rounded-lg bg-[#D8F9D6] p-1 flex items-center justify-center font-bold text-base">
                        <img src="/logo.png" alt="POOTHAN Logo" className="w-full h-full object-contain" />
                      </div>
                      <span className="font-extrabold text-white text-base">POOTHAN</span>
                    </div>
                    <button onClick={() => setMobileSidebarOpen(false)} className="p-1 text-white">
                      <X className="w-5 h-5" />
                    </button>
                  </div>

                  <nav className="flex flex-col gap-1.5">
                    {NAV_ITEMS.map((item) => {
                      const Icon = item.icon
                      const isActive = location.pathname === item.to || (item.to === '/app/food' && location.pathname === '/app')

                      return (
                        <NavLink
                          key={item.to}
                          to={item.to}
                          onClick={() => setMobileSidebarOpen(false)}
                          className={`flex items-center justify-between px-3.5 py-2.5 rounded-lg text-xs font-medium ${
                            isActive
                              ? 'bg-[#1C3E2A] text-[#D8F9D6] font-semibold'
                              : 'text-[#C5D9CB] hover:bg-[#143322]'
                          }`}
                        >
                          <div className="flex items-center gap-3">
                            <Icon className="w-4 h-4" />
                            <span>{item.label}</span>
                          </div>
                          {item.badge !== undefined && (
                            <span className="text-[10px] px-2 py-0.5 rounded-full font-bold bg-[#D8F9D6] text-[#0E281A]">
                              {item.badge}
                            </span>
                          )}
                        </NavLink>
                      )
                    })}
                  </nav>
                </div>

                <div className="pt-4 border-t border-[#1C3E2A] dark:border-[#122218] flex flex-col gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      setMobileSidebarOpen(false)
                      setTourOpen(true)
                    }}
                    className="flex items-center gap-2.5 text-xs text-[#D8F9D6] bg-[#143322] hover:bg-[#1C3E2A] p-2.5 rounded-lg border border-[#1C3E2A] cursor-pointer text-left font-semibold"
                  >
                    <Compass className="w-4 h-4 text-[#34D399]" />
                    <span>Open Guided App Tour</span>
                  </button>

                  <button
                    id="tour-pwa-install-mobile"
                    type="button"
                    onClick={() => {
                      setMobileSidebarOpen(false)
                      window.dispatchEvent(new CustomEvent('poothan:trigger-install'))
                    }}
                    className="flex items-center gap-2.5 text-xs text-[#C5D9CB] bg-[#143322]/70 hover:bg-[#1C3E2A] p-2.5 rounded-lg border border-[#1C3E2A] cursor-pointer text-left"
                  >
                    <Download className="w-4 h-4 text-[#34D399]" />
                    <span>Install POOTHAN Web App</span>
                  </button>
                  <Link
                    to="/"
                    onClick={() => setMobileSidebarOpen(false)}
                    className="flex items-center gap-2 text-xs text-[#A3BFAB] p-2 hover:text-white"
                  >
                    <ArrowLeft className="w-3.5 h-3.5" />
                    <span>Return to Overview</span>
                  </Link>
                </div>
              </div>
              <div className="flex-1" onClick={() => setMobileSidebarOpen(false)} />
            </div>
          )}

          {/* Welcome & Development Stage Banner */}
          <WelcomeBanner />

          {/* Main View Area */}
          <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto pb-24 lg:pb-8">
            {children}
          </main>
        </div>
      </div>

      {/* Mobile Bottom Dock (For PWA ease of use) */}
      <nav className="lg:hidden fixed bottom-0 left-0 right-0 z-40 bg-[#FFFFFF] dark:bg-[#121D16] border-t border-[#DDE4DB] dark:border-[#1F3325] px-3 py-2 flex items-center justify-around shadow-lg transition-colors duration-200">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon
          const isActive = location.pathname === item.to || (item.to === '/app/food' && location.pathname === '/app')

          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={`flex flex-col items-center gap-1 py-1 px-3 rounded-lg text-[10px] font-medium transition-colors ${
                isActive ? 'text-[#123D25] dark:text-[#34D399] font-bold' : 'text-[#657168] dark:text-[#9BB1A1]'
              }`}
            >
              <Icon className={`w-4 h-4 ${isActive ? 'text-[#123D25] dark:text-[#34D399]' : 'text-[#8D9B91] dark:text-[#687F6F]'}`} />
              <span>{item.label}</span>
            </NavLink>
          )
        })}
      </nav>
    </div>
  )
}
