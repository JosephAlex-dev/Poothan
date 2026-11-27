import { useState } from 'react'
import type { ReactNode } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { 
  ArrowRight, 
  Menu, 
  X, 
  ExternalLink, 
  CheckCircle2,
  Download
} from 'lucide-react'
import { InstallPrompt } from '../pwa/InstallPrompt'
import { ThemeToggle } from '../ui/ThemeToggle'
import { WelcomeBanner } from '../common/WelcomeBanner'

interface MarketingLayoutProps {
  children: ReactNode
}

export function MarketingLayout({ children }: MarketingLayoutProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  return (
    <div className="min-h-screen bg-[#D8F9D6] dark:bg-[#08170F] text-[#10251A] dark:text-[#F4FAF5] selection:bg-[#123D25] dark:selection:bg-[#267849] selection:text-white flex flex-col font-sans transition-colors duration-200">
      {/* PWA Native Installation Bar */}
      <InstallPrompt />

      {/* Mint Outer Frame Padding Container */}
      <div className="w-full max-w-[1440px] mx-auto p-2 sm:p-4 md:p-6 lg:p-8 flex flex-col flex-1">
        
        {/* Elevated Floating Primary Canvas */}
        <div className="w-full bg-[#FFFFFF] dark:bg-[#121D16] rounded-2xl sm:rounded-3xl shadow-[0_8px_32px_rgba(18,61,37,0.06)] dark:shadow-[0_12px_40px_rgba(0,0,0,0.4)] border border-[#DDE4DB] dark:border-[#1F3325] overflow-hidden flex flex-col flex-1 transition-colors duration-200">
          
          {/* Top Editorial Navigation Bar */}
          <header className="sticky top-0 z-50 bg-[#FFFFFF]/95 dark:bg-[#121D16]/95 backdrop-blur-md border-b border-[#DDE4DB]/80 dark:border-[#1F3325]/80 px-4 sm:px-8 py-3 sm:py-4 transition-colors duration-200">
            <div className="flex items-center justify-between">
              
              {/* Brand Logo */}
              <Link to="/" className="flex items-center gap-3 group">
                <img
                  src="/logo.png"
                  alt="POOTHAN Logo"
                  className="w-8 h-8 sm:w-9 sm:h-9 object-contain group-hover:scale-105 transition-transform"
                />
                <div className="flex flex-col">
                  <span className="font-extrabold tracking-tight text-lg text-[#10251A] dark:text-white leading-tight">
                    POOTHAN
                  </span>
                  <span className="text-[10px] uppercase font-semibold tracking-wider text-[#657168] dark:text-[#9BB1A1]">
                    Food Freshness & Shelf Life
                  </span>
                </div>
              </Link>

              {/* Desktop Nav Links */}
              <nav className="hidden lg:flex items-center gap-5 xl:gap-7 text-sm font-medium text-[#657168] dark:text-[#9BB1A1] whitespace-nowrap">
                <NavLink 
                  to="/product" 
                  className={({ isActive }) => 
                    `transition-colors hover:text-[#10251A] dark:hover:text-white ${isActive ? 'text-[#123D25] dark:text-[#D8F9D6] font-semibold' : ''}`
                  }
                >
                  Product
                </NavLink>
                <NavLink 
                  to="/how-it-works" 
                  className={({ isActive }) => 
                    `transition-colors hover:text-[#10251A] dark:hover:text-white ${isActive ? 'text-[#123D25] dark:text-[#D8F9D6] font-semibold' : ''}`
                  }
                >
                  How It Works
                </NavLink>
                <NavLink 
                  to="/research" 
                  className={({ isActive }) => 
                    `transition-colors hover:text-[#10251A] dark:hover:text-white ${isActive ? 'text-[#123D25] dark:text-[#D8F9D6] font-semibold' : ''}`
                  }
                >
                  Research
                </NavLink>
                <NavLink 
                  to="/about" 
                  className={({ isActive }) => 
                    `transition-colors hover:text-[#10251A] dark:hover:text-white ${isActive ? 'text-[#123D25] dark:text-[#D8F9D6] font-semibold' : ''}`
                  }
                >
                  About
                </NavLink>
                <NavLink 
                  to="/app/feedback" 
                  className={({ isActive }) => 
                    `transition-colors hover:text-[#10251A] dark:hover:text-white ${isActive ? 'text-[#123D25] dark:text-[#D8F9D6] font-semibold' : ''}`
                  }
                >
                  Feedback
                </NavLink>
              </nav>

              {/* Action Buttons & Theme Switcher */}
              <div className="hidden lg:flex items-center gap-2.5 shrink-0 whitespace-nowrap">
                <ThemeToggle />
                <button
                  onClick={() => window.dispatchEvent(new CustomEvent('poothan:trigger-install'))}
                  className="hidden xl:inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold text-[#123D25] dark:text-[#D8F9D6] hover:bg-[#EEF2EC] dark:hover:bg-[#1C2E21] rounded-lg border border-[#DDE4DB] dark:border-[#1F3325] transition-all cursor-pointer"
                  title="Install POOTHAN Web App"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Install App</span>
                </button>
                <Link
                  to="/app/food"
                  className="px-3.5 py-2 text-xs font-semibold text-[#123D25] dark:text-[#D8F9D6] hover:bg-[#EEF2EC] dark:hover:bg-[#1C2E21] rounded-lg border border-[#DDE4DB] dark:border-[#1F3325] transition-all"
                >
                  My Food Inventory
                </Link>
                <Link
                  to="/app/analyze"
                  className="inline-flex items-center gap-2 px-4 py-2 bg-[#123D25] dark:bg-[#267849] hover:bg-[#1C5634] dark:hover:bg-[#318C58] text-white text-xs font-semibold rounded-lg shadow-sm transition-all hover:gap-2.5 active:scale-95"
                >
                  <span>Launch App</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>

              {/* Mobile Hamburger Button */}
              <div className="lg:hidden flex items-center gap-2">
                <ThemeToggle />
                <button
                  onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
                  className="p-2 rounded-lg text-[#10251A] dark:text-white hover:bg-[#EEF2EC] dark:hover:bg-[#1C2E21] transition-colors"
                  aria-label="Toggle Navigation Menu"
                >
                  {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
                </button>
              </div>
            </div>

            {/* Mobile Dropdown Menu */}
            {mobileMenuOpen && (
              <div className="lg:hidden pt-4 pb-3 border-t border-[#DDE4DB] dark:border-[#1F3325] mt-3 flex flex-col gap-3">
                <NavLink 
                  to="/product" 
                  onClick={() => setMobileMenuOpen(false)}
                  className="px-3 py-2 text-sm font-medium text-[#10251A] dark:text-white rounded-lg hover:bg-[#EEF2EC] dark:hover:bg-[#1C2E21]"
                >
                  Product
                </NavLink>
                <NavLink 
                  to="/how-it-works" 
                  onClick={() => setMobileMenuOpen(false)}
                  className="px-3 py-2 text-sm font-medium text-[#10251A] dark:text-white rounded-lg hover:bg-[#EEF2EC] dark:hover:bg-[#1C2E21]"
                >
                  How It Works
                </NavLink>
                <NavLink 
                  to="/research" 
                  onClick={() => setMobileMenuOpen(false)}
                  className="px-3 py-2 text-sm font-medium text-[#10251A] dark:text-white rounded-lg hover:bg-[#EEF2EC] dark:hover:bg-[#1C2E21]"
                >
                  Research & Benchmark
                </NavLink>
                <NavLink 
                  to="/about" 
                  onClick={() => setMobileMenuOpen(false)}
                  className="px-3 py-2 text-sm font-medium text-[#10251A] dark:text-white rounded-lg hover:bg-[#EEF2EC] dark:hover:bg-[#1C2E21]"
                >
                  About
                </NavLink>
                <NavLink 
                  to="/app/feedback" 
                  onClick={() => setMobileMenuOpen(false)}
                  className="px-3 py-2 text-sm font-medium text-[#10251A] dark:text-white rounded-lg hover:bg-[#EEF2EC] dark:hover:bg-[#1C2E21]"
                >
                  Suggestions & Feedback
                </NavLink>
                <div className="pt-2 border-t border-[#DDE4DB] dark:border-[#1F3325] flex flex-col gap-2">
                  <button
                    onClick={() => {
                      setMobileMenuOpen(false)
                      window.dispatchEvent(new CustomEvent('poothan:trigger-install'))
                    }}
                    className="w-full flex items-center justify-center gap-2 py-2.5 text-xs font-semibold text-[#123D25] dark:text-[#D8F9D6] bg-[#D8F9D6]/30 dark:bg-[#102E1B] border border-[#267849]/20 rounded-lg cursor-pointer transition-colors"
                  >
                    <Download className="w-3.5 h-3.5 text-[#267849] dark:text-[#34D399]" />
                    <span>Install App (iOS / Android / Desktop)</span>
                  </button>
                  <Link
                    to="/app/food"
                    onClick={() => setMobileMenuOpen(false)}
                    className="w-full text-center py-2.5 text-xs font-semibold text-[#123D25] dark:text-[#D8F9D6] bg-[#EEF2EC] dark:bg-[#1C2E21] rounded-lg"
                  >
                    My Food Inventory
                  </Link>
                  <Link
                    to="/app/analyze"
                    onClick={() => setMobileMenuOpen(false)}
                    className="w-full flex items-center justify-center gap-2 py-2.5 text-xs font-semibold text-white bg-[#123D25] dark:bg-[#267849] rounded-lg"
                  >
                    <span>Launch App</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>
              </div>
            )}
          </header>

          {/* Welcome & Development Stage Banner */}
          <WelcomeBanner />

          {/* Main Editorial Content Slot */}
          <main className="flex-1 bg-[#F7F8F4] dark:bg-[#0B120E] transition-colors duration-200">
            {children}
          </main>

          {/* Editorial Clean Multi-Column Footer */}
          <footer className="bg-[#FFFFFF] dark:bg-[#121D16] border-t border-[#DDE4DB] dark:border-[#1F3325] px-6 sm:px-12 py-12 sm:py-16 text-[#657168] dark:text-[#9BB1A1] transition-colors duration-200">
            <div className="grid grid-cols-1 md:grid-cols-5 gap-8 sm:gap-12 mb-12">
              
              {/* Brand Col */}
              <div className="md:col-span-2 space-y-4">
                <div className="flex items-center gap-2.5">
                  <img
                    src="/logo.png"
                    alt="POOTHAN Logo"
                    className="w-7 h-7 object-contain"
                  />
                  <span className="font-extrabold text-[#10251A] dark:text-white text-lg">POOTHAN</span>
                </div>
                <p className="text-sm leading-relaxed max-w-sm text-[#657168] dark:text-[#9BB1A1]">
                  Predictive produce freshness platform combining multi-space computer vision (RGB/HSV/CIELAB) with Arrhenius chemical kinetic degradation curves.
                </p>
                <div className="flex items-center gap-2 text-xs text-[#267849] dark:text-[#34D399] font-medium bg-[#E4F6EB] dark:bg-[#102E1B] px-3 py-1.5 rounded-md w-max border border-[#267849]/20 dark:border-[#34D399]/20">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>IEEE Standard 2026 Compliant Models</span>
                </div>
              </div>

              {/* Column 1: Platform */}
              <div>
                <h4 className="text-xs font-bold uppercase tracking-wider text-[#10251A] dark:text-white mb-4">
                  Platform
                </h4>
                <ul className="space-y-2.5 text-sm">
                  <li>
                    <Link to="/app/analyze" className="hover:text-[#123D25] dark:hover:text-[#D8F9D6] transition-colors">
                      Optical Scanner
                    </Link>
                  </li>
                  <li>
                    <Link to="/app/food" className="hover:text-[#123D25] dark:hover:text-[#D8F9D6] transition-colors">
                      My Food Inventory
                    </Link>
                  </li>
                  <li>
                    <Link to="/how-it-works" className="hover:text-[#123D25] dark:hover:text-[#D8F9D6] transition-colors">
                      Arrhenius Modeling
                    </Link>
                  </li>
                  <li>
                    <button
                      onClick={() => window.dispatchEvent(new CustomEvent('poothan:trigger-install'))}
                      className="hover:text-[#123D25] dark:hover:text-[#D8F9D6] transition-colors flex items-center gap-1.5 cursor-pointer text-left"
                    >
                      <Download className="w-3.5 h-3.5 text-[#267849] dark:text-[#34D399]" />
                      <span>Install Web App</span>
                    </button>
                  </li>
                </ul>
              </div>

              {/* Column 2: Research & Verification */}
              <div>
                <h4 className="text-xs font-bold uppercase tracking-wider text-[#10251A] dark:text-white mb-4">
                  Scientific Proof
                </h4>
                <ul className="space-y-2.5 text-sm">
                  <li>
                    <Link to="/research" className="hover:text-[#123D25] dark:hover:text-[#D8F9D6] transition-colors">
                      IEEE Paper Draft
                    </Link>
                  </li>
                  <li>
                    <Link to="/research#table-1" className="hover:text-[#123D25] dark:hover:text-[#D8F9D6] transition-colors">
                      Benchmark Table I
                    </Link>
                  </li>
                  <li>
                    <Link to="/research#layercam" className="hover:text-[#123D25] dark:hover:text-[#D8F9D6] transition-colors">
                      Grad-CAM++ Heatmaps
                    </Link>
                  </li>
                  <li>
                    <Link to="/research#metrics" className="hover:text-[#123D25] dark:hover:text-[#D8F9D6] transition-colors">
                      Validation Datasets
                    </Link>
                  </li>
                </ul>
              </div>

              {/* Column 3: Standards & Legal */}
              <div>
                <h4 className="text-xs font-bold uppercase tracking-wider text-[#10251A] dark:text-white mb-4">
                  Governance
                </h4>
                <ul className="space-y-2.5 text-sm">
                  <li>
                    <Link to="/privacy" className="hover:text-[#123D25] dark:hover:text-[#D8F9D6] transition-colors">
                      Zero Data Retention
                    </Link>
                  </li>
                  <li>
                    <Link to="/privacy#safety" className="hover:text-[#123D25] dark:hover:text-[#D8F9D6] transition-colors">
                      Food Safety Disclaimer
                    </Link>
                  </li>
                  <li>
                    <Link to="/about" className="hover:text-[#123D25] dark:hover:text-[#D8F9D6] transition-colors">
                      Open Source Initiative
                    </Link>
                  </li>
                  <li>
                    <a 
                      href="https://github.com" 
                      target="_blank" 
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 hover:text-[#123D25] dark:hover:text-[#D8F9D6] transition-colors"
                    >
                      <span>GitHub Repository</span>
                      <ExternalLink className="w-3 h-3" />
                    </a>
                  </li>
                </ul>
              </div>

            </div>

            {/* Bottom Row */}
            <div className="pt-8 border-t border-[#DDE4DB] dark:border-[#1F3325] flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-[#8D9B91] dark:text-[#687F6F]">
              <p>© 2026 POOTHAN Research Platform. Designed for food waste reduction & precision agriculture.</p>
              <div className="flex items-center gap-6">
                <span>PWA Version 2.4.0</span>
                <span>PyTorch CUDA 12.1</span>
                <span>FastAPI Microservice</span>
              </div>
            </div>
          </footer>

        </div>
      </div>
    </div>
  )
}
