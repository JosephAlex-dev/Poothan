// ============================================================
// POOTHAN — Settings Page
// ============================================================
import { useAppContext } from '../context/AppContext'
import { clsx } from 'clsx'
import { Download } from 'lucide-react'

function SettingsSection({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div>
      <p className="text-xs font-semibold uppercase tracking-wider text-[var(--color-text-muted)] mb-3">
        {title}
      </p>
      <div className="rounded-2xl bg-[var(--color-surface)] border border-[var(--color-border)] divide-y divide-[var(--color-border-soft)] transition-colors duration-200">
        {children}
      </div>
    </div>
  )
}

function SettingsRow({
  label,
  description,
  children,
}: {
  label: string
  description?: string
  children?: React.ReactNode
}) {
  return (
    <div className="flex items-center justify-between gap-4 px-5 py-4">
      <div className="min-w-0">
        <p className="text-sm font-medium text-[var(--color-text)]">{label}</p>
        {description && (
          <p className="text-xs text-[var(--color-text-muted)] mt-0.5 leading-relaxed">{description}</p>
        )}
      </div>
      {children && <div className="shrink-0">{children}</div>}
    </div>
  )
}

function Toggle({
  checked,
  onChange,
  label,
}: {
  checked: boolean
  onChange: (v: boolean) => void
  label: string
}) {
  return (
    <button
      role="switch"
      aria-checked={checked}
      aria-label={label}
      onClick={() => onChange(!checked)}
      className={clsx(
        'relative inline-flex h-6 w-11 items-center rounded-full transition-colors duration-200 cursor-pointer',
        'focus-visible:outline-2 focus-visible:outline-[var(--color-brand)] focus-visible:outline-offset-2',
        checked ? 'bg-[var(--color-brand)]' : 'bg-slate-300 dark:bg-slate-700',
      )}
    >
      <span
        className={clsx(
          'inline-block h-4 w-4 rounded-full bg-white shadow transition-transform duration-200',
          checked ? 'translate-x-6' : 'translate-x-1',
        )}
      />
    </button>
  )
}

function Select<T extends string>({
  value,
  onChange,
  options,
  label,
}: {
  value: T
  onChange: (v: T) => void
  options: { value: T; label: string }[]
  label: string
}) {
  return (
    <select
      value={value}
      onChange={e => onChange(e.target.value as T)}
      aria-label={label}
      className="text-sm text-[var(--color-text)] dark:text-white bg-[var(--color-bg)] dark:bg-[#121D16] border border-[var(--color-border)] dark:border-[#1F3325]
        rounded-lg px-3 py-1.5 cursor-pointer
        focus-visible:outline-2 focus-visible:outline-[var(--color-brand)]"
    >
      {options.map(opt => (
        <option key={opt.value} value={opt.value} className="bg-white dark:bg-[#121D16] text-[#10251A] dark:text-white">{opt.label}</option>
      ))}
    </select>
  )
}

export default function Settings() {
  const { state, updateSettings } = useAppContext()
  const { settings } = state

  return (
    <div className="space-y-6 py-2">
      <h1 className="text-2xl sm:text-3xl font-semibold text-[var(--color-text)] mb-6">
        Settings
      </h1>

      <div className="flex flex-col gap-8 max-w-lg">

        {/* Appearance */}
        <SettingsSection title="Appearance">
          <SettingsRow label="Theme" description="Appearance of the interface">
            <Select
              value={settings.theme}
              onChange={v => updateSettings({ theme: v })}
              label="Theme"
              options={[
                { value: 'light', label: 'Light' },
                { value: 'dark', label: 'Dark' },
                { value: 'system', label: 'System default' },
              ]}
            />
          </SettingsRow>
        </SettingsSection>

        {/* PWA & Device Installation */}
        <SettingsSection title="Device & Web App Installation">
          <SettingsRow
            label="Install POOTHAN Web App"
            description="Install standalone native app on iPhone/iPad (Safari), Android (Chrome), or PC/Mac (Chrome/Edge)"
          >
            <button
              onClick={() => window.dispatchEvent(new CustomEvent('poothan:trigger-install'))}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg bg-[#123D25] dark:bg-[#267849] hover:bg-[#1C5634] dark:hover:bg-[#318C58] text-white shadow-sm transition-all cursor-pointer active:scale-95"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Install App</span>
            </button>
          </SettingsRow>
          <SettingsRow
            label="Offline Mode & Caching"
            description="Produce classification weights and visual guides cached for offline field usage"
          >
            <span className="text-xs font-semibold text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/50 border border-emerald-200 dark:border-emerald-800 px-2.5 py-1 rounded-lg">
              ServiceWorker Ready
            </span>
          </SettingsRow>
        </SettingsSection>

        {/* Units */}
        <SettingsSection title="Units">
          <SettingsRow label="Temperature" description="Unit for temperature readings">
            <Select
              value={settings.temperatureUnit}
              onChange={v => updateSettings({ temperatureUnit: v })}
              label="Temperature unit"
              options={[
                { value: 'C', label: '°C — Celsius' },
                { value: 'F', label: '°F — Fahrenheit' },
              ]}
            />
          </SettingsRow>
          <SettingsRow label="Shelf life" description="Unit for time estimates">
            <Select
              value={settings.shelfLifeUnit}
              onChange={v => updateSettings({ shelfLifeUnit: v })}
              label="Shelf life unit"
              options={[
                { value: 'days', label: 'Days' },
                { value: 'hours', label: 'Hours' },
              ]}
            />
          </SettingsRow>
        </SettingsSection>

        {/* Analysis display */}
        <SettingsSection title="Analysis display">
          <SettingsRow
            label="Show confidence details"
            description="Display uncertainty information alongside results"
          >
            <Toggle
              checked={settings.showConfidenceDetails}
              onChange={v => updateSettings({ showConfidenceDetails: v })}
              label="Show confidence details"
            />
          </SettingsRow>
          <SettingsRow
            label="Show technical labels"
            description="Display internal classification labels alongside human explanations"
          >
            <Toggle
              checked={settings.showTechnicalLabels}
              onChange={v => updateSettings({ showTechnicalLabels: v })}
              label="Show technical labels"
            />
          </SettingsRow>
        </SettingsSection>

        {/* Data & privacy */}
        <SettingsSection title="Data & privacy">
          <SettingsRow
            label="Image processing"
            description="Images are processed for freshness & Gemini Vision analysis and stored only when saved to the inspection history."
          />
          <SettingsRow
            label="Data files"
            description="Uploaded telemetry files are parsed in-memory for Arrhenius kinetic shelf-life estimation."
          />
          <SettingsRow
            label="History"
            description="Inspection history is saved locally in your browser and synchronized with the backend SQLite database."
          />
        </SettingsSection>

        {/* Model info */}
        <SettingsSection title="Hybrid AI Pipeline">
          <SettingsRow
            label="Food Detector (V4)"
            description="EfficientNet-B0 trained across 20 agricultural produce classes with OOD safeguards."
          >
            <span className="text-xs font-semibold text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/50 border border-emerald-200 dark:border-emerald-800 px-2.5 py-1 rounded-lg">
              V4 Active
            </span>
          </SettingsRow>
          <SettingsRow
            label="Freshness & Safety Model"
            description="MobileNetV3-Large detecting Fresh, Rotten, and Adulterated (Formalin) states + Gemini Vision verification."
          >
            <span className="text-xs font-semibold text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/50 border border-emerald-200 dark:border-emerald-800 px-2.5 py-1 rounded-lg">
              v2 + Gemini
            </span>
          </SettingsRow>
        </SettingsSection>

        {/* About */}
        <SettingsSection title="About">
          <SettingsRow
            label="POOTHAN"
            description='See Freshness. Predict Shelf Life.'
          >
            <span className="text-xs text-[var(--color-text-faint)]">v0.1.0</span>
          </SettingsRow>
          <SettingsRow
            label="Purpose"
            description="A research-oriented food freshness and shelf-life analysis application for fruits and vegetables."
          />
          <SettingsRow
            label="Important note"
            description="POOTHAN provides estimates, not guarantees. It is not a food safety assessment tool. Do not use it as a substitute for your own judgement or food safety guidance."
          />
        </SettingsSection>

      </div>
    </div>
  )
}
