// ============================================================
// POOTHAN — Badge Component
// ============================================================
import { clsx } from 'clsx'
import type { FreshnessStage } from '../../types'

interface FreshnessBadgeProps {
  stage: FreshnessStage
  size?: 'sm' | 'md'
}

const STAGE_CONFIG: Record<FreshnessStage, { label: string; classes: string }> = {
  fresh: {
    label: 'Fresh',
    classes: 'bg-[var(--color-fresh-bg)] text-[var(--color-fresh)] ring-1 ring-[var(--color-fresh)]/20',
  },
  'semi-fresh': {
    label: 'Semi-fresh',
    classes: 'bg-[var(--color-semi-bg)] text-[var(--color-semi)] ring-1 ring-[var(--color-semi)]/20',
  },
  deteriorating: {
    label: 'Deteriorating',
    classes: 'bg-[var(--color-poor-bg)] text-[var(--color-poor)] ring-1 ring-[var(--color-poor)]/20',
  },
  spoiled: {
    label: 'Spoiled',
    classes: 'bg-[var(--color-poor-bg)] text-[var(--color-poor)] ring-1 ring-[var(--color-poor)]/30',
  },
  unknown: {
    label: 'Unknown',
    classes: 'bg-[var(--color-border)] text-[var(--color-text-muted)] ring-1 ring-[var(--color-border)]',
  },
}

export function FreshnessBadge({ stage, size = 'md' }: FreshnessBadgeProps) {
  const config = STAGE_CONFIG[stage] ?? STAGE_CONFIG.unknown
  return (
    <span
      className={clsx(
        'inline-flex items-center font-medium rounded-full',
        size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-3 py-1 text-sm',
        config.classes,
      )}
    >
      {config.label}
    </span>
  )
}

// Generic badge
interface BadgeProps {
  children: React.ReactNode
  variant?: 'default' | 'info' | 'warning' | 'success'
  size?: 'sm' | 'md'
  className?: string
}

export function Badge({ children, variant = 'default', size = 'md', className }: BadgeProps) {
  return (
    <span
      className={clsx(
        'inline-flex items-center font-medium rounded-full',
        size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-3 py-1 text-sm',
        variant === 'default' && 'bg-[var(--color-border)] text-[var(--color-text-muted)]',
        variant === 'info' && 'bg-blue-500/15 text-blue-600 dark:text-blue-400',
        variant === 'warning' && 'bg-amber-500/15 text-amber-600 dark:text-amber-400',
        variant === 'success' && 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400',
        className,
      )}
    >
      {children}
    </span>
  )
}
