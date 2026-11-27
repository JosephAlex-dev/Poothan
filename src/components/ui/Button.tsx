// ============================================================
// POOTHAN — Button Component
// ============================================================
import { clsx } from 'clsx'
import type { ButtonHTMLAttributes, ReactNode } from 'react'

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger'
type Size = 'sm' | 'md' | 'lg'

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant
  size?: Size
  loading?: boolean
  icon?: ReactNode
  iconPosition?: 'left' | 'right'
  fullWidth?: boolean
  children: ReactNode
}

export function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  icon,
  iconPosition = 'left',
  fullWidth = false,
  children,
  className,
  disabled,
  ...props
}: ButtonProps) {
  const isDisabled = disabled || loading

  return (
    <button
      {...props}
      disabled={isDisabled}
      className={clsx(
        // Base
        'inline-flex items-center justify-center gap-2 font-medium rounded-xl',
        'transition-all duration-200 select-none',
        'focus-visible:outline-2 focus-visible:outline-offset-2',

        // Size
        size === 'sm' && 'px-3.5 py-2 text-sm',
        size === 'md' && 'px-5 py-2.5 text-sm',
        size === 'lg' && 'px-6 py-3 text-base',

        // Variant
        variant === 'primary' && [
          'bg-[#123D25] dark:bg-[#267849] text-white',
          'hover:bg-[#1C5634] dark:hover:bg-[#318C58] active:scale-[0.98]',
          'focus-visible:outline-[var(--color-brand)]',
          'shadow-sm hover:shadow-md',
        ],
        variant === 'secondary' && [
          'bg-[var(--color-surface)] text-[var(--color-text)] border border-[var(--color-border)]',
          'hover:bg-[var(--color-bg)] hover:border-[var(--color-brand)] active:scale-[0.98]',
          'focus-visible:outline-[var(--color-brand)]',
          'shadow-xs',
        ],
        variant === 'ghost' && [
          'bg-transparent text-[var(--color-brand)]',
          'hover:bg-[var(--color-mint-subtle)] active:scale-[0.98]',
          'focus-visible:outline-[var(--color-brand)]',
        ],
        variant === 'danger' && [
          'bg-red-600 text-white',
          'hover:bg-red-700 active:scale-[0.98]',
          'focus-visible:outline-red-600',
        ],

        // Disabled
        isDisabled && 'opacity-50 cursor-not-allowed pointer-events-none',

        // Full width
        fullWidth && 'w-full',

        className,
      )}
    >
      {loading ? (
        <svg className="animate-spin h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
          <path className="opacity-75" fill="currentColor"
            d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
        </svg>
      ) : (
        icon && iconPosition === 'left' && <span className="shrink-0 flex">{icon}</span>
      )}
      <span>{children}</span>
      {!loading && icon && iconPosition === 'right' && (
        <span className="shrink-0 flex">{icon}</span>
      )}
    </button>
  )
}
