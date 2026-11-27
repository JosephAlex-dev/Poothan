import { Sun, Moon } from 'lucide-react'
import { useAppContext } from '../../context/AppContext'

interface ThemeToggleProps {
  className?: string
  showLabel?: boolean
}

export function ThemeToggle({ className = '', showLabel = false }: ThemeToggleProps) {
  const { state, updateSettings } = useAppContext()
  const currentTheme = state.settings.theme
  
  // Determine if dark is currently applied
  const isDark = 
    currentTheme === 'dark' || 
    (currentTheme === 'system' && typeof window !== 'undefined' && window.matchMedia('(prefers-color-scheme: dark)').matches)

  const handleToggle = () => {
    updateSettings({ theme: isDark ? 'light' : 'dark' })
  }

  return (
    <button
      onClick={handleToggle}
      type="button"
      aria-label={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
      title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
      className={`inline-flex items-center gap-2 p-2 rounded-lg text-[#657168] dark:text-[#9BB1A1] hover:text-[#10251A] dark:hover:text-white hover:bg-[#EEF2EC] dark:hover:bg-[#1C2E21] border border-[#DDE4DB] dark:border-[#1F3325] transition-all cursor-pointer active:scale-95 ${className}`}
    >
      {isDark ? (
        <Sun className="w-4 h-4 text-amber-400 transition-transform hover:rotate-45" />
      ) : (
        <Moon className="w-4 h-4 text-[#123D25] transition-transform hover:-rotate-12" />
      )}
      {showLabel && (
        <span className="text-xs font-semibold">
          {isDark ? 'Light Mode' : 'Dark Mode'}
        </span>
      )}
    </button>
  )
}
