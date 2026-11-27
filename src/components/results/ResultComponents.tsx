// ============================================================
// POOTHAN — Result Components
// All these components are designed to receive real model output.
// ============================================================

import { clsx } from 'clsx'
import type { AnalysisResult, FreshnessStage, PredictionFactor } from '../../types'
import { useAppContext } from '../../context/AppContext'
import { FreshnessBadge } from '../ui/Badge'
import { CheckCircle, AlertTriangle, XCircle, Info, Leaf, Clock, Target, AlertCircle, Database, Camera, Sparkles, Thermometer } from 'lucide-react'

// ------ Helpers ------
const STAGE_THEMES = {
  fresh: {
    bg: 'bg-green-50 dark:bg-emerald-950/40',
    border: 'border-green-200 dark:border-emerald-800/60',
    text: 'text-green-800 dark:text-emerald-200',
    accent: 'text-green-600 dark:text-emerald-400',
    gradient: 'from-green-500 to-green-600',
    shadow: 'shadow-green-100 dark:shadow-none'
  },
  'semi-fresh': {
    bg: 'bg-amber-50 dark:bg-amber-950/40',
    border: 'border-amber-200 dark:border-amber-800/60',
    text: 'text-amber-800 dark:text-amber-200',
    accent: 'text-amber-600 dark:text-amber-400',
    gradient: 'from-amber-500 to-amber-600',
    shadow: 'shadow-amber-100 dark:shadow-none'
  },
  deteriorating: {
    bg: 'bg-orange-50 dark:bg-orange-950/40',
    border: 'border-orange-200 dark:border-orange-800/60',
    text: 'text-orange-800 dark:text-orange-200',
    accent: 'text-orange-600 dark:text-orange-400',
    gradient: 'from-orange-500 to-orange-600',
    shadow: 'shadow-orange-100 dark:shadow-none'
  },
  spoiled: {
    bg: 'bg-red-50 dark:bg-red-950/40',
    border: 'border-red-200 dark:border-red-800/60',
    text: 'text-red-800 dark:text-red-200',
    accent: 'text-red-600 dark:text-red-400',
    gradient: 'from-red-500 to-red-600',
    shadow: 'shadow-red-100 dark:shadow-none'
  },
  unknown: {
    bg: 'bg-gray-50 dark:bg-slate-900',
    border: 'border-gray-200 dark:border-slate-800',
    text: 'text-gray-800 dark:text-slate-200',
    accent: 'text-gray-600 dark:text-slate-400',
    gradient: 'from-gray-500 to-gray-600',
    shadow: 'shadow-gray-100 dark:shadow-none'
  }
}

// ------ Freshness Condition Display ------

interface FreshnessConditionProps {
  stage: FreshnessStage
  score?: number
}

export function FreshnessConditionDisplay({ stage, score }: FreshnessConditionProps) {
  const theme = STAGE_THEMES[stage] || STAGE_THEMES.unknown
  const scorePercent = score !== undefined ? Math.round(score * 100) : null
  const barWidth = scorePercent ?? (stage === 'fresh' ? 85 : stage === 'semi-fresh' ? 55 : 15)

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Leaf className={clsx("w-5 h-5", theme.accent)} />
          <span className="text-sm font-semibold text-[var(--color-text-muted)] uppercase tracking-wide">Condition</span>
        </div>
        <FreshnessBadge stage={stage} />
      </div>
      
      {scorePercent !== null && (
        <div className="flex justify-between items-end mb-1">
          <span className="text-3xl font-bold tracking-tight text-[var(--color-text)]">{scorePercent}</span>
          <span className="text-sm font-medium text-[var(--color-text-faint)] pb-1">/ 100 freshness score</span>
        </div>
      )}

      <div className="h-3 bg-gray-100 rounded-full overflow-hidden shadow-inner">
        <div
          className={clsx('h-full rounded-full transition-all duration-1000 ease-out bg-gradient-to-r', theme.gradient)}
          style={{ width: `${barWidth}%` }}
        />
      </div>
    </div>
  )
}

// ------ Shelf Life Display ------

interface ShelfLifeDisplayProps {
  minDays: number
  maxDays: number
  unit?: string
  stage: FreshnessStage
}

export function ShelfLifeDisplay({ minDays, maxDays, unit = 'days', stage }: ShelfLifeDisplayProps) {
  const { state } = useAppContext()
  const theme = STAGE_THEMES[stage] || STAGE_THEMES.unknown
  const isZero = maxDays === 0
  const showHours = state.settings.shelfLifeUnit === 'hours' && unit === 'days'
  const displayMin = showHours ? Math.round(minDays * 24) : minDays
  const displayMax = showHours ? Math.round(maxDays * 24) : maxDays
  const displayUnit = showHours ? 'hours' : unit

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center gap-2 mb-2">
        <Clock className={clsx("w-5 h-5", theme.accent)} />
        <span className="text-sm font-semibold text-[var(--color-text-muted)] uppercase tracking-wide">Estimated Shelf Life</span>
      </div>

      <div className="flex items-baseline gap-2">
        <span className={clsx("font-serif text-6xl tracking-tight leading-none", theme.text)}>
          {isZero ? '0' : `${displayMin}–${displayMax}`}
        </span>
        <span className="text-xl font-medium text-[var(--color-text-muted)]">{displayUnit}</span>
      </div>
      
      <p className="text-xs font-medium text-[var(--color-text-faint)] bg-[var(--color-bg)] inline-block px-2.5 py-1.5 rounded-md mt-2 max-w-full border border-[var(--color-border)]">
        Estimate based on visual indicators. Not a guarantee.
      </p>
    </div>
  )
}

// ------ Confidence Display ------

interface ConfidenceDisplayProps {
  confidence: number
  confidenceLevel: string
  inputSources: string[]
  analysisMode: string
  classProbabilities?: Record<string, number>
}

export function ConfidenceDisplay({
  confidence,
  confidenceLevel,
  classProbabilities,
}: ConfidenceDisplayProps) {
  const levelColor: Record<string, string> = {
    high: 'text-green-600 bg-green-50 border-green-200 dark:bg-emerald-950/60 dark:border-emerald-800 dark:text-emerald-300',
    moderate: 'text-amber-600 bg-amber-50 border-amber-200 dark:bg-amber-950/60 dark:border-amber-800 dark:text-amber-300',
    low: 'text-red-600 bg-red-50 border-red-200 dark:bg-rose-950/60 dark:border-rose-800 dark:text-rose-300',
    insufficient: 'text-gray-500 bg-gray-50 border-gray-200 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-400',
  }

  const barGradient = 'from-emerald-500 to-teal-400'
  const confValue = confidence > 1 ? confidence : Math.min(confidence * 100, 100)

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center gap-2">
        <Target className="w-5 h-5 text-emerald-500" />
        <span className="text-sm font-semibold text-[var(--color-text-muted)] uppercase tracking-wide">AI Confidence</span>
      </div>
      
      <div className="flex items-center justify-between mt-1">
        <span className="text-3xl font-bold tracking-tight text-[var(--color-text)]">{confValue.toFixed(1)}%</span>
        <span className={clsx('text-xs font-bold uppercase tracking-wider px-3 py-1 rounded-full border', levelColor[confidenceLevel] ?? 'text-gray-500')}>
          {confidenceLevel} Certainty
        </span>
      </div>

      <div className="h-2 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden border border-slate-200 dark:border-slate-700">
        <div
          className={clsx('h-full rounded-full transition-all duration-1000 ease-out bg-gradient-to-r', barGradient)}
          style={{ width: `${confValue}%` }}
        />
      </div>

      {/* Probabilities Breakdown */}
      {classProbabilities && Object.keys(classProbabilities).length > 0 && (
        <div className="mt-4 pt-4 border-t border-[var(--color-border-soft)]">
          <p className="text-xs font-semibold text-[var(--color-text-faint)] uppercase tracking-wide mb-3">Model Probabilities</p>
          <div className="space-y-2">
            {Object.entries(classProbabilities).sort((a, b) => b[1] - a[1]).map(([cls, prob]) => (
              <div key={cls} className="flex items-center text-xs">
                <span className="w-24 text-[var(--color-text-muted)] truncate font-medium">{cls}</span>
                <div className="flex-1 h-1.5 bg-[var(--color-bg)] rounded-full mx-3 overflow-hidden border border-[var(--color-border)]">
                   <div className="h-full bg-[var(--color-brand)] rounded-full" style={{ width: `${prob * 100}%` }} />
                </div>
                <span className="w-12 text-right text-[var(--color-text-faint)] font-medium">{(prob * 100).toFixed(1)}%</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

// ------ Factor List ------

interface FactorListProps {
  factors: PredictionFactor[]
}

const STATUS_ICONS: Record<string, React.ReactNode> = {
  positive: <CheckCircle className="w-5 h-5 text-green-500" />,
  neutral:  <Info className="w-5 h-5 text-amber-500" />,
  negative: <XCircle className="w-5 h-5 text-red-500" />,
  unknown:  <Info className="w-5 h-5 text-gray-400" />,
}

const STATUS_BG: Record<string, string> = {
  positive: 'bg-green-50 dark:bg-emerald-950/30 border-green-100 dark:border-emerald-800/60',
  neutral:  'bg-amber-50 dark:bg-amber-950/30 border-amber-100 dark:border-amber-800/60',
  negative: 'bg-red-50 dark:bg-rose-950/30 border-red-100 dark:border-rose-800/60',
  unknown:  'bg-gray-50 dark:bg-slate-800/50 border-gray-100 dark:border-slate-700',
}

export function FactorList({ factors }: FactorListProps) {
  if (!factors.length) return null
  return (
    <div className="grid gap-3 mt-4">
      {factors.map((factor, idx) => {
        const icon = STATUS_ICONS[factor.status ?? 'unknown']
        const bg = STATUS_BG[factor.status ?? 'unknown']
        return (
          <div key={`${factor.name}-${idx}`} className={clsx("flex items-start gap-3 p-3 rounded-xl border", bg)}>
            <div className="shrink-0 mt-0.5">{icon}</div>
            <div className="flex-1 min-w-0">
              <div className="flex justify-between items-center gap-2 mb-1">
                <p className="font-semibold text-sm text-[var(--color-text)]">{factor.name}</p>
                {factor.value !== undefined && factor.value !== '' && (
                  <span className="text-xs font-bold text-[var(--color-text)] bg-white/70 dark:bg-black/30 px-2 py-0.5 rounded-md border border-black/5 dark:border-white/10">
                    {factor.value}
                  </span>
                )}
              </div>
              {factor.note && <p className="text-xs text-[var(--color-text-muted)]">{factor.note}</p>}
            </div>
          </div>
        )
      })}
    </div>
  )
}

// ------ Full Result Summary ------

interface ResultSummaryProps {
  result: AnalysisResult
}

export function ResultSummary({ result }: ResultSummaryProps) {
  const { state } = useAppContext()
  const { showConfidenceDetails, showTechnicalLabels, temperatureUnit } = state.settings
  const theme = STAGE_THEMES[result.freshnessStage] || STAGE_THEMES.unknown
  const isAdulterated = 
    result.summaryExplanation.toLowerCase().includes('formalin') ||
    result.summaryExplanation.toLowerCase().includes('chemical') ||
    (result.classProbabilities?.Adulterated && result.classProbabilities.Adulterated > 0.5)

  const formatTemp = (val: number, unit: 'C' | 'F') => {
    if (temperatureUnit === 'F' && unit === 'C') {
      return `${((val * 9) / 5 + 32).toFixed(1)} °F`
    }
    if (temperatureUnit === 'C' && unit === 'F') {
      return `${(((val - 32) * 5) / 9).toFixed(1)} °C`
    }
    return `${val} °${unit}`
  }

  return (
    <div className="flex flex-col gap-8 animate-fade-in-up pb-10">
      
      {/* Chemical Adulteration Urgent Alert Banner */}
      {isAdulterated && (
        <div className="rounded-3xl p-5 bg-rose-50 dark:bg-rose-950/60 border-2 border-rose-500 text-rose-950 dark:text-rose-100 flex items-start gap-4 shadow-lg animate-pulse-soft">
          <div className="w-11 h-11 rounded-2xl bg-rose-500 text-white flex items-center justify-center shrink-0 shadow-md">
            <AlertTriangle className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="px-2.5 py-0.5 rounded-full bg-rose-500 text-white font-bold text-[10px] tracking-wider uppercase">
                Hazard Warning
              </span>
              <h3 className="font-extrabold text-base sm:text-lg text-rose-600 dark:text-rose-400">
                Formalin Chemical Adulteration Detected
              </h3>
            </div>
            <p className="text-xs sm:text-sm text-rose-900/90 dark:text-rose-200/90 leading-relaxed font-medium">
              Artificial preservation profile identified. This produce has been treated with chemical fixatives (Formalin) and is unsafe for dietary consumption.
            </p>
          </div>
        </div>
      )}

      {/* Primary Summary Banner */}
      <div className={clsx("rounded-3xl p-6 sm:p-8 border shadow-lg overflow-hidden relative", theme.bg, theme.border, theme.shadow)}>
        <div className="absolute top-0 right-0 -mt-8 -mr-8 w-48 h-48 rounded-full opacity-10 bg-gradient-to-br from-black to-transparent blur-3xl pointer-events-none" />
        
        <div className="relative z-10">
          <p className={clsx("font-serif text-3xl sm:text-4xl leading-tight mb-4", theme.text)}>
            {result.summaryExplanation}
          </p>
          {result.detailedExplanation && (
            <p className={clsx("text-sm sm:text-base font-medium opacity-80 max-w-2xl leading-relaxed", theme.text)}>
              {result.detailedExplanation}
            </p>
          )}
        </div>
      </div>

      {/* Metrics Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Shelf Life Box */}
        {result.estimatedShelfLife && (
          <div className="rounded-3xl bg-[var(--color-surface)] border border-[var(--color-border)] p-6 sm:p-8 shadow-sm hover:shadow-md transition-all duration-200">
            <ShelfLifeDisplay
              minDays={result.estimatedShelfLife.minDays}
              maxDays={result.estimatedShelfLife.maxDays}
              unit={result.estimatedShelfLife.unit}
              stage={result.freshnessStage}
            />
          </div>
        )}

        {/* Condition Box */}
        <div className="rounded-3xl bg-[var(--color-surface)] border border-[var(--color-border)] p-6 sm:p-8 shadow-sm hover:shadow-md transition-all duration-200">
           <FreshnessConditionDisplay stage={result.freshnessStage} score={result.freshnessScore ?? undefined} />
        </div>
        
        {/* Confidence Box (controlled by Settings -> Show confidence details) */}
        {showConfidenceDetails && (
          <div className="rounded-3xl bg-[var(--color-surface)] border border-[var(--color-border)] p-6 sm:p-8 shadow-sm hover:shadow-md transition-all duration-200 lg:col-span-2">
            <ConfidenceDisplay
              confidence={result.confidence}
              confidenceLevel={result.confidenceLevel}
              inputSources={result.inputSources}
              analysisMode={result.analysisMode}
              classProbabilities={result.classProbabilities}
            />
          </div>
        )}
      </div>

      {/* Gemini Vision Optical Assessment */}
      {result.visualFactors && (
        <div className="rounded-3xl bg-[var(--color-surface)] border border-[var(--color-border)] p-6 sm:p-8 space-y-4">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-emerald-500" />
            <h3 className="font-bold text-sm uppercase tracking-wider text-[var(--color-text-muted)]">
              Optical & Surface Breakdown
            </h3>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
            {result.visualFactors.colorCondition && (
              <div className="p-3 rounded-xl bg-[var(--color-bg)] border border-[var(--color-border)]">
                <p className="font-bold text-[var(--color-text-muted)] uppercase text-[10px] mb-1">Color</p>
                <p className="text-[var(--color-text)]">{result.visualFactors.colorCondition}</p>
              </div>
            )}
            {result.visualFactors.textureCondition && (
              <div className="p-3 rounded-xl bg-[var(--color-bg)] border border-[var(--color-border)]">
                <p className="font-bold text-[var(--color-text-muted)] uppercase text-[10px] mb-1">Texture</p>
                <p className="text-[var(--color-text)]">{result.visualFactors.textureCondition}</p>
              </div>
            )}
            {result.visualFactors.surfaceCondition && (
              <div className="p-3 rounded-xl bg-[var(--color-bg)] border border-[var(--color-border)]">
                <p className="font-bold text-[var(--color-text-muted)] uppercase text-[10px] mb-1">Surface</p>
                <p className="text-[var(--color-text)]">{result.visualFactors.surfaceCondition}</p>
              </div>
            )}
          </div>
          {result.visualFactors.overallVisualNote && (
            <p className="text-xs text-[var(--color-text-muted)]">{result.visualFactors.overallVisualNote}</p>
          )}
        </div>
      )}

      {/* Environmental Telemetry Summary */}
      {result.environmentalFactors && (
        <div className="rounded-3xl bg-[var(--color-surface)] border border-[var(--color-border)] p-6 sm:p-8 space-y-4">
          <div className="flex items-center gap-2">
            <Thermometer className="w-4 h-4 text-emerald-500" />
            <h3 className="font-bold text-sm uppercase tracking-wider text-[var(--color-text-muted)]">
              Environmental Storage Telemetry
            </h3>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
            {result.environmentalFactors.temperature && (
              <div className="p-3 rounded-xl bg-[var(--color-bg)] border border-[var(--color-border)]">
                <p className="font-bold text-[var(--color-text-muted)] uppercase text-[10px] mb-1">Temperature</p>
                <p className="text-base font-bold text-[var(--color-text)]">
                  {formatTemp(result.environmentalFactors.temperature.value, result.environmentalFactors.temperature.unit)}
                </p>
              </div>
            )}
            {result.environmentalFactors.humidity && (
              <div className="p-3 rounded-xl bg-[var(--color-bg)] border border-[var(--color-border)]">
                <p className="font-bold text-[var(--color-text-muted)] uppercase text-[10px] mb-1">Humidity</p>
                <p className="text-base font-bold text-[var(--color-text)]">
                  {result.environmentalFactors.humidity.value}{result.environmentalFactors.humidity.unit}
                </p>
              </div>
            )}
            {result.environmentalFactors.storageDuration && (
              <div className="p-3 rounded-xl bg-[var(--color-bg)] border border-[var(--color-border)]">
                <p className="font-bold text-[var(--color-text-muted)] uppercase text-[10px] mb-1">Storage Duration</p>
                <p className="text-base font-bold text-[var(--color-text)]">
                  {result.environmentalFactors.storageDuration.value} {result.environmentalFactors.storageDuration.unit}
                </p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Technical Diagnostics (controlled by Settings -> Show technical labels) */}
      {showTechnicalLabels && (result.modelVersion || result.backendVersion) && (
        <div className="rounded-2xl bg-[var(--color-surface)] border border-[var(--color-border)] px-5 py-3 flex flex-wrap items-center gap-3 text-[11px] font-mono text-[var(--color-text-muted)]">
          {result.modelVersion && <span>Model: {result.modelVersion}</span>}
          {result.backendVersion && <span>Backend: v{result.backendVersion}</span>}
          <span>Mode: {result.analysisMode}</span>
          <span>ID: {result.id}</span>
        </div>
      )}

      {/* Ground-Truth Database Proof & Visual Alignment Card */}
      {result.databaseProof && (
        <div className="rounded-3xl bg-white dark:bg-[#111726] border border-slate-200/80 dark:border-slate-800 p-6 sm:p-8 shadow-xs space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 border-b border-slate-100 dark:border-slate-800 pb-5">
            <div>
              <div className="flex items-center gap-2 mb-1">
                <Database className="w-4 h-4 text-emerald-500" />
                <span className="text-xs font-bold uppercase tracking-wider text-emerald-600 dark:text-emerald-400">
                  Ground-Truth Empirical Evidence
                </span>
              </div>
              <h3 className="font-bold text-lg sm:text-xl text-slate-900 dark:text-white">
                Database Proof: Matched {result.databaseProof.exemplarCategory}
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Source: <span className="text-slate-600 dark:text-slate-300 font-medium">{result.databaseProof.datasetName}</span> · Exemplar: <code className="font-mono text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/60 px-1.5 py-0.5 rounded text-[11px]">{result.databaseProof.sampleId}</code>
              </p>
            </div>

            <div className="flex items-center gap-2 self-start sm:self-auto bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-200/60 dark:border-emerald-800 px-3 py-1.5 rounded-full text-xs font-bold shrink-0">
              <Sparkles className="w-3.5 h-3.5" />
              <span>{result.databaseProof.similarityScore}% Feature Alignment</span>
            </div>
          </div>

          {/* Side-by-Side Visual Proof & Grad-CAM Comparison Container */}
          <div className={clsx("grid gap-5 items-stretch", result.heatmapImageUrl ? "grid-cols-1 md:grid-cols-3" : "grid-cols-1 sm:grid-cols-2")}>
            
            {/* Box A: Scanned User Food */}
            <div className="rounded-2xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/70 dark:border-slate-800 p-4 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-400 flex items-center gap-1.5">
                    <Camera className="w-3.5 h-3.5 text-slate-500" /> Your Scanned Produce
                  </span>
                  <span className="text-[10px] font-semibold px-2 py-0.5 rounded-md bg-white dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700 shadow-2xs">
                    Live Input
                  </span>
                </div>
                <div className="relative aspect-square max-h-64 mx-auto rounded-xl overflow-hidden bg-slate-900 flex items-center justify-center border border-slate-200 dark:border-slate-700 shadow-inner group">
                  {result.inputImageUrl ? (
                    <img src={result.inputImageUrl} alt="Your scanned item" className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300" />
                  ) : (
                    <div className="text-center p-6 text-xs text-slate-400">
                      <Camera className="w-8 h-8 mx-auto mb-2 opacity-40 text-emerald-400" />
                      Live Ingested Tensor (224×224)
                    </div>
                  )}
                  <div className="absolute bottom-2 left-2 px-2.5 py-1 rounded-md bg-black/70 backdrop-blur-xs text-[10px] font-mono text-white">
                    Target: {result.foodType || 'Produce'}
                  </div>
                </div>
              </div>
              <p className="text-[11px] text-slate-400 mt-3 text-center">
                Analyzed via EfficientNet-B0 + MobileNetV3 dual cascade.
              </p>
            </div>

            {/* Box B: Grad-CAM Explainability Heatmap (XAI) */}
            {result.heatmapImageUrl && (
              <div className="rounded-2xl bg-amber-50/40 dark:bg-amber-950/20 border border-amber-200/80 dark:border-amber-800/60 p-4 flex flex-col justify-between">
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-xs font-bold uppercase tracking-wider text-amber-800 dark:text-amber-300 flex items-center gap-1.5">
                      <Sparkles className="w-3.5 h-3.5 text-amber-600" /> Grad-CAM Heatmap
                    </span>
                    <span className="text-[10px] font-bold px-2 py-0.5 rounded-md bg-amber-500 text-white shadow-xs">
                      XAI Attention
                    </span>
                  </div>
                  <div className="relative aspect-square max-h-64 mx-auto rounded-xl overflow-hidden bg-slate-900 flex items-center justify-center border border-amber-300 dark:border-amber-700 shadow-inner group">
                    <img
                      src={result.heatmapImageUrl}
                      alt="Grad-CAM Spoilage Heatmap"
                      className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                    />
                    <div className="absolute top-2 right-2 px-2 py-0.5 rounded bg-black/75 backdrop-blur-xs text-[10px] font-mono text-amber-300 border border-amber-500/30">
                      Grad-CAM++
                    </div>
                    {result.gradcamMetadata?.focus_region && (
                      <div className="absolute bottom-2 left-2 px-2.5 py-1 rounded-md bg-black/75 backdrop-blur-xs text-[10px] font-mono text-white/95 border border-white/10 max-w-[85%] truncate">
                        <span className="text-amber-400 font-semibold">{result.gradcamMetadata.focus_type || 'Hotspot'}:</span> {result.gradcamMetadata.focus_region}
                      </div>
                    )}
                  </div>
                </div>
                <p className="text-[11px] text-amber-800/80 dark:text-amber-300/80 mt-3 text-center font-medium">
                  {result.gradcamMetadata?.focus_type 
                    ? `${result.gradcamMetadata.focus_type} (Saliency-anchored LayerCAM).` 
                    : "Grad-CAM++ spatial decay attention overlay."}
                </p>
              </div>
            )}

            {/* Box C: Database Ground-Truth Proof Image */}
            <div className="rounded-2xl bg-emerald-50/40 dark:bg-emerald-950/20 border border-emerald-200/80 dark:border-emerald-800/60 p-4 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-bold uppercase tracking-wider text-emerald-800 dark:text-emerald-300 flex items-center gap-1.5">
                    <Database className="w-3.5 h-3.5 text-emerald-600" /> Database Ground-Truth Proof
                  </span>
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded-md bg-emerald-500 text-white shadow-xs">
                    Verified Proof
                  </span>
                </div>
                <div className="relative aspect-square max-h-64 mx-auto rounded-xl overflow-hidden bg-slate-900 flex items-center justify-center border border-emerald-300 dark:border-emerald-700 shadow-inner group">
                  <img
                    src={result.databaseProof.referenceImageUrl}
                    alt="Database proof exemplar"
                    className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                  />
                  <div className="absolute top-2 right-2 px-2 py-0.5 rounded bg-emerald-900/85 backdrop-blur-xs text-[10px] font-mono text-emerald-200 border border-emerald-500/30">
                    {result.databaseProof.conditionLabel}
                  </div>
                  <div className="absolute bottom-2 left-2 px-2.5 py-1 rounded-md bg-black/70 backdrop-blur-xs text-[10px] font-mono text-white/90">
                    {result.databaseProof.sampleId}
                  </div>
                </div>
              </div>
              <p className="text-[11px] text-emerald-800/80 dark:text-emerald-300/80 mt-3 text-center font-medium">
                Retrieved ground-truth exemplar from trained database.
              </p>
            </div>

          </div>

          {/* Morphological Analysis & Description */}
          <div className="pt-2 space-y-3">
            <p className="text-xs sm:text-sm text-slate-700 dark:text-slate-300 leading-relaxed bg-slate-50 dark:bg-slate-900/60 p-4 rounded-2xl border border-slate-200/60 dark:border-slate-800">
              <strong className="text-slate-900 dark:text-white font-semibold">Exemplar Morphological Alignment: </strong>
              {result.databaseProof.description}
            </p>

            {result.databaseProof.morphologicalMarkers && result.databaseProof.morphologicalMarkers.length > 0 && (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 pt-1">
                {result.databaseProof.morphologicalMarkers.map((marker, idx) => (
                  <div key={idx} className="flex items-center gap-2 p-2.5 rounded-xl bg-slate-100/80 dark:bg-slate-800/80 text-[11px] font-medium text-slate-700 dark:text-slate-300 border border-slate-200/60 dark:border-slate-700/60">
                    <CheckCircle className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                    <span>{marker}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

        </div>
      )}

      {/* Rationale & Factors Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Why this result */}
        {result.whyThisResult && result.whyThisResult.length > 0 && (
          <div className="rounded-3xl bg-[var(--color-surface)] border border-[var(--color-border)] p-6 sm:p-8 transition-colors duration-200">
            <h3 className="font-bold text-[var(--color-text)] mb-5 flex items-center gap-2">
              <svg className="w-5 h-5 text-[var(--color-brand)]" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                 <path strokeLinecap="round" strokeLinejoin="round" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
              </svg>
              Reasoning
            </h3>
            <ul className="flex flex-col gap-4">
              {result.whyThisResult.map((reason, i) => (
                <li key={i} className="flex items-start gap-3 text-sm text-[var(--color-text-muted)]">
                  <div className="w-1.5 h-1.5 rounded-full bg-[var(--color-brand)] mt-1.5 shrink-0" />
                  {reason}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Factors */}
        {result.predictedFactors && result.predictedFactors.length > 0 && (
          <div className="rounded-3xl bg-[var(--color-surface)] border border-[var(--color-border)] p-6 sm:p-8 transition-colors duration-200">
            <h3 className="font-bold text-[var(--color-text)] mb-2">Predicted Visual Factors</h3>
            <p className="text-sm text-[var(--color-text-muted)] mb-2">Key attributes identified by the model.</p>
            <FactorList factors={result.predictedFactors} />
          </div>
        )}
      </div>

      {/* Recommended action */}
      {result.recommendation && (
        <div className={clsx("rounded-3xl p-6 sm:p-8 border flex flex-col sm:flex-row gap-5 items-start", theme.bg, theme.border)}>
          <div className={clsx("p-3 rounded-2xl bg-[var(--color-surface)] shadow-sm shrink-0", theme.text)}>
            <AlertCircle className="w-8 h-8" />
          </div>
          <div>
            <h3 className={clsx("font-bold text-lg mb-2", theme.text)}>Recommendation</h3>
            <p className={clsx("text-base font-medium opacity-90 leading-relaxed", theme.text)}>
              {result.recommendation}
            </p>
          </div>
        </div>
      )}

      {/* Limitations */}
      {result.limitations && result.limitations.length > 0 && (
        <div className="rounded-2xl border border-[var(--color-border)] bg-[var(--color-surface)] p-6 opacity-80 hover:opacity-100 transition-opacity">
          <h3 className="font-bold text-[var(--color-text-muted)] text-sm mb-4 uppercase tracking-wide">
            Limitations of this estimate
          </h3>
          <ul className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-3">
            {result.limitations.map((lim, i) => (
              <li key={i} className="flex items-start gap-2.5 text-xs text-[var(--color-text-faint)]">
                <AlertTriangle className="w-3.5 h-3.5 text-[var(--color-text-faint)] shrink-0 mt-0.5" />
                <span>{lim}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}


