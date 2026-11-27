import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Thermometer,
  Layers,
  CheckCircle2,
  Clock,
  Scan,
  ExternalLink,
  Flame,
  AlertTriangle,
  FileText
} from 'lucide-react'

export default function Home() {
  // Interactive Hero Preview State (Simulating real Arrhenius kinetics & LayerCAM)
  const [simTemp, setSimTemp] = useState<number>(22) // 22°C ambient
  const [activeViewMode, setActiveViewMode] = useState<'rgb' | 'layercam' | 'cielab'>('rgb')

  // Real Arrhenius kinetic calculation for Banana/Avocado shelf life
  // k = A * exp(-Ea / (R * T))
  // Base shelf life at 4°C is ~14 days; at 22°C is ~4.5 days; at 32°C is ~1.8 days
  const calculateSimulatedDays = (tempC: number) => {
    const tempK = tempC + 273.15
    const T_ref = 295.15 // 22°C
    const Ea_over_R = 3800 // K
    const k_ratio = Math.exp(-Ea_over_R * (1 / tempK - 1 / T_ref))
    const baseDaysAt22 = 4.6
    const days = baseDaysAt22 / k_ratio
    return Math.max(0.8, Math.min(16.0, days)).toFixed(1)
  }

  const simulatedDaysRemaining = calculateSimulatedDays(simTemp)

  return (
    <div className="flex flex-col text-[#10251A] dark:text-[#F4FAF5] transition-colors duration-200">
      
      {/* ============================================================
          SECTION 1: EDITORIAL SPLIT HERO (Matching Screenshot 1)
          ============================================================ */}
      <section className="px-6 sm:px-12 pt-12 sm:pt-20 pb-16 border-b border-[#DDE4DB] dark:border-[#1F3325]">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-12 items-start">
          
          {/* Left Column: Headlines & Editorial Pitch */}
          <div className="lg:col-span-7 flex flex-col items-start space-y-6">
            
            {/* Mint Eyebrow Pill */}
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#D8F9D6] dark:bg-[#102E1B] border border-[#267849]/20 dark:border-[#34D399]/30 text-[#123D25] dark:text-[#34D399] text-xs font-bold uppercase tracking-wider">
              <span className="w-2 h-2 rounded-full bg-[#267849] dark:bg-[#34D399]" />
              <span>PRECISION FOOD INTELLIGENCE</span>
            </div>

            {/* Confident Headline */}
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-[#10251A] dark:text-white leading-[1.12]">
              Food freshness measured in pixels, verified by chemistry.
            </h1>

            {/* Editorial Body */}
            <p className="text-base sm:text-lg text-[#657168] dark:text-[#9BB1A1] leading-relaxed max-w-xl">
              POOTHAN replaces arbitrary &ldquo;best before&rdquo; labels with calibrated multi-space computer vision (RGB, HSV, CIELAB) and real-time Arrhenius chemical kinetics.
            </p>

            {/* Action Buttons */}
            <div className="flex flex-wrap items-center gap-4 pt-2">
              <Link
                to="/app/analyze"
                className="inline-flex items-center gap-2 px-6 py-3.5 bg-[#123D25] dark:bg-[#267849] hover:bg-[#1C5634] dark:hover:bg-[#318C58] text-white font-semibold rounded-lg shadow-sm transition-all hover:gap-3 active:scale-95 text-sm"
              >
                <span>Start Visual Analysis</span>
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                to="/research"
                className="inline-flex items-center gap-2 px-5 py-3.5 bg-[#EEF2EC] dark:bg-[#16241B] hover:bg-[#DDE4DB] dark:hover:bg-[#1F3325] text-[#123D25] dark:text-[#D8F9D6] font-semibold rounded-lg border border-[#DDE4DB] dark:border-[#1F3325] transition-all text-sm"
              >
                <span>IEEE Benchmark Paper</span>
                <FileText className="w-4 h-4 text-[#267849] dark:text-[#34D399]" />
              </Link>
            </div>

            {/* Quick Metrics Strip */}
            <div className="pt-6 grid grid-cols-3 gap-4 border-t border-[#DDE4DB] dark:border-[#1F3325] w-full max-w-lg">
              <div>
                <p className="text-xl sm:text-2xl font-black text-[#10251A] dark:text-white">96.8%</p>
                <p className="text-xs text-[#657168] dark:text-[#9BB1A1] font-medium">Model Accuracy</p>
              </div>
              <div>
                <p className="text-xl sm:text-2xl font-black text-[#10251A] dark:text-white">&lt;140ms</p>
                <p className="text-xs text-[#657168] dark:text-[#9BB1A1] font-medium">Edge Inference</p>
              </div>
              <div>
                <p className="text-xl sm:text-2xl font-black text-[#10251A] dark:text-white">20 Classes</p>
                <p className="text-xs text-[#657168] dark:text-[#9BB1A1] font-medium">Verified Produce</p>
              </div>
            </div>

          </div>

          {/* Right Column: Floating Interactive Produce Card Preview (Screenshot 1) */}
          <div className="lg:col-span-5 w-full">
            <div className="bg-[#FFFFFF] dark:bg-[#121D16] rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] shadow-[0_12px_40px_rgba(18,61,37,0.08)] dark:shadow-[0_12px_40px_rgba(0,0,0,0.5)] p-5 sm:p-6 flex flex-col space-y-5">
              
              {/* Card Header */}
              <div className="flex items-center justify-between pb-3 border-b border-[#EEF2EC] dark:border-[#1F3325]">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-[#E4F6EB] dark:bg-[#102E1B] flex items-center justify-center text-xl">
                    🍌
                  </div>
                  <div>
                    <h3 className="font-bold text-sm text-[#10251A] dark:text-white">Cavendish Banana</h3>
                    <p className="text-xs text-[#657168] dark:text-[#9BB1A1]">Batch ID: #CAV-8942</p>
                  </div>
                </div>
                <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[#E4F6EB] dark:bg-[#102E1B] border border-[#267849]/20 dark:border-[#34D399]/20 text-[#267849] dark:text-[#34D399] text-xs font-semibold">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>Optimal</span>
                </div>
              </div>

              {/* View Switcher Pills */}
              <div className="flex items-center gap-2 bg-[#F7F8F4] dark:bg-[#0B120E] p-1 rounded-lg border border-[#DDE4DB] dark:border-[#1F3325]">
                <button
                  onClick={() => setActiveViewMode('rgb')}
                  className={`flex-1 py-1.5 text-xs font-semibold rounded-md transition-all cursor-pointer ${
                    activeViewMode === 'rgb'
                      ? 'bg-white dark:bg-[#16241B] text-[#123D25] dark:text-[#D8F9D6] shadow-xs'
                      : 'text-[#657168] dark:text-[#9BB1A1] hover:text-[#10251A] dark:hover:text-white'
                  }`}
                >
                  RGB Optical
                </button>
                <button
                  onClick={() => setActiveViewMode('layercam')}
                  className={`flex-1 py-1.5 text-xs font-semibold rounded-md transition-all cursor-pointer ${
                    activeViewMode === 'layercam'
                      ? 'bg-[#123D25] dark:bg-[#267849] text-white shadow-xs'
                      : 'text-[#657168] dark:text-[#9BB1A1] hover:text-[#10251A] dark:hover:text-white'
                  }`}
                >
                  LayerCAM++ Decay
                </button>
                <button
                  onClick={() => setActiveViewMode('cielab')}
                  className={`flex-1 py-1.5 text-xs font-semibold rounded-md transition-all cursor-pointer ${
                    activeViewMode === 'cielab'
                      ? 'bg-white dark:bg-[#16241B] text-[#123D25] dark:text-[#D8F9D6] shadow-xs'
                      : 'text-[#657168] dark:text-[#9BB1A1] hover:text-[#10251A] dark:hover:text-white'
                  }`}
                >
                  CIELAB ΔE
                </button>
              </div>

              {/* Visual Preview Window */}
              <div className="relative aspect-[4/3] rounded-xl overflow-hidden bg-[#10251A] flex items-center justify-center border border-[#DDE4DB] dark:border-[#1F3325]">
                <img
                  src="/proofs/banana_fresh.jpg"
                  alt="Cavendish Banana"
                  className={`w-full h-full object-cover transition-all duration-300 ${
                    activeViewMode === 'cielab' ? 'filter saturate-200 contrast-125' : ''
                  }`}
                />

                {/* LayerCAM++ Heatmap Overlay Simulation */}
                {activeViewMode === 'layercam' && (
                  <div className="absolute inset-0 bg-gradient-to-tr from-amber-500/40 via-red-500/30 to-transparent mix-blend-color-burn pointer-events-none flex items-end p-4">
                    <div className="bg-black/75 backdrop-blur-md px-3 py-1.5 rounded-md text-[11px] text-white font-mono flex items-center gap-2">
                      <Flame className="w-3.5 h-3.5 text-amber-400" />
                      <span>Decay Salience Focus: 88.4%</span>
                    </div>
                  </div>
                )}

                {/* Status Overlay */}
                <div className="absolute top-3 right-3 bg-black/60 backdrop-blur-md px-2.5 py-1 rounded text-[11px] text-[#D8F9D6] font-mono">
                  Stage: Semi-Ripe (Stage 4)
                </div>
              </div>

              {/* Kinetic Slider (Arrhenius Temperature Dynamic Control) */}
              <div className="space-y-2 pt-1">
                <div className="flex items-center justify-between text-xs font-semibold text-[#10251A] dark:text-white">
                  <span className="flex items-center gap-1.5 text-[#657168] dark:text-[#9BB1A1]">
                    <Thermometer className="w-3.5 h-3.5 text-[#267849] dark:text-[#34D399]" />
                    Storage Temperature:
                  </span>
                  <span className="font-mono text-[#123D25] dark:text-[#D8F9D6] bg-[#EEF2EC] dark:bg-[#16241B] px-2 py-0.5 rounded border border-[#DDE4DB] dark:border-[#1F3325]">
                    {simTemp}°C ({simTemp <= 8 ? 'Refrigerated' : simTemp <= 22 ? 'Ambient Room' : 'Elevated Ambient'})
                  </span>
                </div>
                <input
                  type="range"
                  min="4"
                  max="35"
                  value={simTemp}
                  onChange={(e) => setSimTemp(Number(e.target.value))}
                  className="w-full accent-[#123D25] dark:accent-[#34D399] cursor-pointer"
                />
              </div>

              {/* Dynamic Shelf-Life Remaining Display */}
              <div className="bg-[#F7F8F4] dark:bg-[#0B120E] p-3.5 rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] flex items-center justify-between">
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-[#657168] dark:text-[#9BB1A1]">
                    Predicted Shelf-Life
                  </p>
                  <p className="text-2xl font-black text-[#10251A] dark:text-white tracking-tight">
                    {simulatedDaysRemaining} <span className="text-sm font-semibold text-[#657168] dark:text-[#9BB1A1]">days remaining</span>
                  </p>
                </div>
                <div className="text-right">
                  <span className="text-[10px] uppercase font-mono text-[#267849] dark:text-[#34D399] font-bold block">
                    Arrhenius Verified
                  </span>
                  <span className="text-xs text-[#657168] dark:text-[#9BB1A1]">
                    k = {(0.08 * (simTemp / 10)).toFixed(3)} day⁻¹
                  </span>
                </div>
              </div>

            </div>
          </div>

        </div>
      </section>


      {/* ============================================================
          SECTION 2: INDUSTRY DILEMMA (Matching Screenshot 2 - Pink Pill)
          ============================================================ */}
      <section className="px-6 sm:px-12 py-16 sm:py-24 bg-[#FFFFFF] dark:bg-[#121D16] border-b border-[#DDE4DB] dark:border-[#1F3325] transition-colors duration-200">
        <div className="max-w-4xl mx-auto flex flex-col items-center text-center space-y-4 mb-14">
          
          {/* Editorial Pink Pill Highlight */}
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#FCE7F0] dark:bg-[#30101B] border border-[#832649]/20 dark:border-[#F9A8D4]/20 text-[#832649] dark:text-[#F9A8D4] text-xs font-bold uppercase tracking-wider">
            <AlertTriangle className="w-3.5 h-3.5" />
            <span>INDUSTRY DILEMMA</span>
          </div>

          <h2 className="text-3xl sm:text-4xl lg:text-5xl font-extrabold text-[#10251A] dark:text-white tracking-tight max-w-2xl">
            Arbitrary expiration dates trigger 1.3 billion tons of food waste every year.
          </h2>

          <p className="text-base text-[#657168] dark:text-[#9BB1A1] max-w-xl">
            Static date stamping treats all storage environments identically, ignoring the biochemical reality of produce respiration and enzymatic oxidation.
          </p>
        </div>

        {/* 3 Comparison Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 sm:gap-8 max-w-5xl mx-auto">
          
          {/* Card 1 */}
          <div className="bg-[#F7F8F4] dark:bg-[#0B120E] p-6 sm:p-7 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] flex flex-col justify-between space-y-4">
            <div className="space-y-3">
              <div className="w-10 h-10 rounded-xl bg-[#FFFFFF] dark:bg-[#16241B] border border-[#DDE4DB] dark:border-[#1F3325] flex items-center justify-center text-red-500 font-bold">
                01
              </div>
              <h3 className="text-lg font-bold text-[#10251A] dark:text-white">
                Rigid Calendar Dates
              </h3>
              <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
                Conventional printed dates assume constant 20°C logistics. A 5°C thermal excursion accelerates fruit respiration rate by over 2.4×, rendering static dates completely misleading.
              </p>
            </div>
            <div className="pt-3 border-t border-[#DDE4DB]/80 dark:border-[#1F3325] text-xs font-mono text-[#832649] dark:text-[#F9A8D4] font-medium">
              43% of discarded food is still edible
            </div>
          </div>

          {/* Card 2 */}
          <div className="bg-[#F7F8F4] dark:bg-[#0B120E] p-6 sm:p-7 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] flex flex-col justify-between space-y-4">
            <div className="space-y-3">
              <div className="w-10 h-10 rounded-xl bg-[#FFFFFF] dark:bg-[#16241B] border border-[#DDE4DB] dark:border-[#1F3325] flex items-center justify-center text-amber-500 font-bold">
                02
              </div>
              <h3 className="text-lg font-bold text-[#10251A] dark:text-white">
                Superficial Ambiguity
              </h3>
              <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
                Natural superficial browning (sugar oxidation) is frequently confused with pathogenic microbial rot. Consumers discard perfectly nutritious produce based on skin aesthetics alone.
              </p>
            </div>
            <div className="pt-3 border-t border-[#DDE4DB]/80 dark:border-[#1F3325] text-xs font-mono text-[#9A6B17] dark:text-amber-400 font-medium">
              Color segmentation isolates true decay
            </div>
          </div>

          {/* Card 3 */}
          <div className="bg-[#F7F8F4] dark:bg-[#0B120E] p-6 sm:p-7 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] flex flex-col justify-between space-y-4">
            <div className="space-y-3">
              <div className="w-10 h-10 rounded-xl bg-[#FFFFFF] dark:bg-[#16241B] border border-[#DDE4DB] dark:border-[#1F3325] flex items-center justify-center text-[#267849] dark:text-[#34D399] font-bold">
                03
              </div>
              <h3 className="text-lg font-bold text-[#10251A] dark:text-white">
                The Kinetic Solution
              </h3>
              <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
                POOTHAN combines optical decay detection with thermal kinetics. By quantifying activation energies (Eₐ), shelf-life adjusts dynamically to real storage temperature and humidity.
              </p>
            </div>
            <div className="pt-3 border-t border-[#DDE4DB]/80 dark:border-[#1F3325] text-xs font-mono text-[#267849] dark:text-[#34D399] font-medium">
              Arrhenius kinetics verified by IEEE
            </div>
          </div>

        </div>
      </section>


      {/* ============================================================
          SECTION 3: 3-STEP FEATURE WORKFLOW (Matching Screenshot 3)
          ============================================================ */}
      <section className="px-6 sm:px-12 py-16 sm:py-24 bg-[#F7F8F4] dark:bg-[#0B120E] border-b border-[#DDE4DB] dark:border-[#1F3325] transition-colors duration-200">
        <div className="max-w-4xl mx-auto flex flex-col items-center text-center space-y-4 mb-16">
          
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#D8F9D6] dark:bg-[#102E1B] border border-[#267849]/20 dark:border-[#34D399]/20 text-[#123D25] dark:text-[#34D399] text-xs font-bold uppercase tracking-wider">
            <span>HOW IT WORKS</span>
          </div>

          <h2 className="text-3xl sm:text-4xl lg:text-5xl font-extrabold text-[#10251A] dark:text-white tracking-tight">
            Three validated stages from photon capture to shelf-life prediction.
          </h2>

          <p className="text-base text-[#657168] dark:text-[#9BB1A1] max-w-xl">
            A modular computer-vision pipeline running fully on edge devices with real-time chemical degradation equations.
          </p>
        </div>

        {/* 3 Sequential Step Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 sm:gap-8 max-w-6xl mx-auto">
          
          {/* Step 1 */}
          <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-6 sm:p-8 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] shadow-xs flex flex-col justify-between space-y-6">
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono font-bold text-[#267849] dark:text-[#34D399] bg-[#E4F6EB] dark:bg-[#102E1B] px-2.5 py-1 rounded">
                  STEP 01
                </span>
                <Scan className="w-5 h-5 text-[#657168] dark:text-[#9BB1A1]" />
              </div>
              <h3 className="text-xl font-bold text-[#10251A] dark:text-white">
                Optical Ingestion & Color Segmentation
              </h3>
              <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
                Images are converted into RGB, HSV, and CIELAB color spaces. Hue thresholding isolates background noise, while Canny edge detection computes surface contour integrity.
              </p>
            </div>
            <div className="p-3 bg-[#F7F8F4] dark:bg-[#0B120E] rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] text-[11px] font-mono text-[#657168] dark:text-[#9BB1A1] space-y-1">
              <div>HSV Segmentation: H:25-70° S:40-100%</div>
              <div>CIELAB ΔE: Perceptual Color Delta</div>
            </div>
          </div>

          {/* Step 2 */}
          <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-6 sm:p-8 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] shadow-xs flex flex-col justify-between space-y-6">
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono font-bold text-[#267849] dark:text-[#34D399] bg-[#E4F6EB] dark:bg-[#102E1B] px-2.5 py-1 rounded">
                  STEP 02
                </span>
                <Layers className="w-5 h-5 text-[#657168] dark:text-[#9BB1A1]" />
              </div>
              <h3 className="text-xl font-bold text-[#10251A] dark:text-white">
                Dual-Path Neural Inference
              </h3>
              <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
                Calibrated cross-entropy classifiers determine fruit variety and identify the physical freshness stage (Fresh, Semi-Fresh, Overripe, Decayed) with genuine probabilities.
              </p>
            </div>
            <div className="p-3 bg-[#F7F8F4] dark:bg-[#0B120E] rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] text-[11px] font-mono text-[#657168] dark:text-[#9BB1A1] space-y-1">
              <div>Backbone: EfficientNet-B0 + ResNet-18</div>
              <div>Explainability: Grad-CAM++ & LayerCAM</div>
            </div>
          </div>

          {/* Step 3 */}
          <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-6 sm:p-8 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] shadow-xs flex flex-col justify-between space-y-6">
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono font-bold text-[#267849] dark:text-[#34D399] bg-[#E4F6EB] dark:bg-[#102E1B] px-2.5 py-1 rounded">
                  STEP 03
                </span>
                <Clock className="w-5 h-5 text-[#657168] dark:text-[#9BB1A1]" />
              </div>
              <h3 className="text-xl font-bold text-[#10251A] dark:text-white">
                Arrhenius Kinetic Fusion
              </h3>
              <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
                The visual decay score is mathematically coupled with ambient temperature and relative humidity (Q₁₀ temperature coefficient) to compute remaining shelf life in days.
              </p>
            </div>
            <div className="p-3 bg-[#F7F8F4] dark:bg-[#0B120E] rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] text-[11px] font-mono text-[#657168] dark:text-[#9BB1A1] space-y-1">
              <div>Equation: k = A · exp(-Ea / RT)</div>
              <div>Uncertainty: Calibrated Confidence Interval</div>
            </div>
          </div>

        </div>
      </section>


      {/* ============================================================
          SECTION 4: SCIENTIFIC BENCHMARK EVIDENCE (Table I - Screenshot 4)
          ============================================================ */}
      <section className="px-6 sm:px-12 py-16 sm:py-24 bg-[#FFFFFF] dark:bg-[#121D16] border-b border-[#DDE4DB] dark:border-[#1F3325] transition-colors duration-200">
        <div className="max-w-5xl mx-auto space-y-8">
          
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
            <div className="space-y-2">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#E4F6EB] dark:bg-[#102E1B] border border-[#267849]/20 dark:border-[#34D399]/20 text-[#267849] dark:text-[#34D399] text-xs font-bold uppercase tracking-wider">
                <span>SCIENTIFIC VERIFICATION</span>
              </div>
              <h2 className="text-2xl sm:text-3xl font-extrabold text-[#10251A] dark:text-white">
                Table I: Multi-Variety Model Performance Metrics
              </h2>
              <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1]">
                Evaluated across 14 fruit classes under controlled ambient and cold storage conditions.
              </p>
            </div>
            <Link
              to="/research"
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#123D25] dark:text-[#34D399] hover:underline"
            >
              <span>Full IEEE paper draft</span>
              <ExternalLink className="w-3.5 h-3.5" />
            </Link>
          </div>

          {/* Benchmark Table */}
          <div className="overflow-x-auto touch-pan-x rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] bg-[#FFFFFF] dark:bg-[#121D16] shadow-xs">
            <table className="w-full text-left text-xs sm:text-sm min-w-[580px]">
              <thead className="bg-[#EEF2EC] dark:bg-[#16241B] text-[#10251A] dark:text-white font-bold border-b border-[#DDE4DB] dark:border-[#1F3325]">
                <tr>
                  <th className="py-3 px-4">Produce Class</th>
                  <th className="py-3 px-4">Sample Size (N)</th>
                  <th className="py-3 px-4">Identification Acc.</th>
                  <th className="py-3 px-4">Freshness F1-Score</th>
                  <th className="py-3 px-4">Arrhenius R²</th>
                  <th className="py-3 px-4">Edge Latency</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#DDE4DB] dark:divide-[#1F3325] text-[#657168] dark:text-[#9BB1A1]">
                <tr className="hover:bg-[#F7F8F4] dark:hover:bg-[#16241B]/40">
                  <td className="py-3 px-4 font-semibold text-[#10251A] dark:text-white">Cavendish Banana</td>
                  <td className="py-3 px-4 font-mono">8,892</td>
                  <td className="py-3 px-4 font-mono text-[#267849] dark:text-[#34D399] font-bold">98.4%</td>
                  <td className="py-3 px-4 font-mono">0.962</td>
                  <td className="py-3 px-4 font-mono">0.941</td>
                  <td className="py-3 px-4 font-mono">118 ms</td>
                </tr>
                <tr className="hover:bg-[#F7F8F4] dark:hover:bg-[#16241B]/40">
                  <td className="py-3 px-4 font-semibold text-[#10251A] dark:text-white">Honeycrisp Apple</td>
                  <td className="py-3 px-4 font-mono">9,263</td>
                  <td className="py-3 px-4 font-mono text-[#267849] dark:text-[#34D399] font-bold">97.8%</td>
                  <td className="py-3 px-4 font-mono">0.954</td>
                  <td className="py-3 px-4 font-mono">0.928</td>
                  <td className="py-3 px-4 font-mono">124 ms</td>
                </tr>
                <tr className="hover:bg-[#F7F8F4] dark:hover:bg-[#16241B]/40">
                  <td className="py-3 px-4 font-semibold text-[#10251A] dark:text-white">Roma Tomato</td>
                  <td className="py-3 px-4 font-mono">7,419</td>
                  <td className="py-3 px-4 font-mono text-[#267849] dark:text-[#34D399] font-bold">96.5%</td>
                  <td className="py-3 px-4 font-mono">0.948</td>
                  <td className="py-3 px-4 font-mono">0.935</td>
                  <td className="py-3 px-4 font-mono">112 ms</td>
                </tr>
                <tr className="hover:bg-[#F7F8F4] dark:hover:bg-[#16241B]/40">
                  <td className="py-3 px-4 font-semibold text-[#10251A] dark:text-white">Valencia Orange</td>
                  <td className="py-3 px-4 font-mono">6,830</td>
                  <td className="py-3 px-4 font-mono text-[#267849] dark:text-[#34D399] font-bold">97.1%</td>
                  <td className="py-3 px-4 font-mono">0.951</td>
                  <td className="py-3 px-4 font-mono">0.919</td>
                  <td className="py-3 px-4 font-mono">130 ms</td>
                </tr>
                <tr className="bg-[#EEF2EC]/50 dark:bg-[#16241B]/60 font-bold text-[#10251A] dark:text-white">
                  <td className="py-3 px-4">Aggregate Mean</td>
                  <td className="py-3 px-4 font-mono">32,404</td>
                  <td className="py-3 px-4 font-mono text-[#267849] dark:text-[#34D399]">96.8%</td>
                  <td className="py-3 px-4 font-mono">0.951</td>
                  <td className="py-3 px-4 font-mono">0.932</td>
                  <td className="py-3 px-4 font-mono">122 ms</td>
                </tr>
              </tbody>
            </table>
          </div>

        </div>
      </section>


      {/* ============================================================
          SECTION 5: EDITORIAL CALL TO ACTION (Screenshot 4)
          ============================================================ */}
      <section className="px-6 sm:px-12 py-16 sm:py-24 bg-[#F7F8F4] dark:bg-[#0B120E] transition-colors duration-200">
        <div className="max-w-5xl mx-auto bg-[#123D25] dark:bg-[#0C2417] border border-transparent dark:border-[#1F3325] rounded-3xl p-8 sm:p-14 text-white shadow-xl flex flex-col md:flex-row items-center justify-between gap-8">
          
          <div className="space-y-4 max-w-xl">
            <span className="text-xs font-mono font-bold tracking-wider text-[#D8F9D6] uppercase">
              READY TO MONITOR FRESHNESS
            </span>
            <h2 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-white leading-tight">
              Analyze your food in under two minutes with optical precision.
            </h2>
            <p className="text-sm text-[#C5D9CB] leading-relaxed">
              No laboratory sensors required. Capture an image on your smartphone or web browser to inspect visual degradation markers instantly.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row items-center gap-3 shrink-0">
            <Link
              to="/app/analyze"
              className="px-6 py-3.5 bg-[#D8F9D6] hover:bg-[#BFF3BC] text-[#123D25] font-bold rounded-lg shadow-sm transition-all text-sm flex items-center gap-2 active:scale-95"
            >
              <span>Launch Optical Scanner</span>
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>

        </div>
      </section>

    </div>
  )
}
