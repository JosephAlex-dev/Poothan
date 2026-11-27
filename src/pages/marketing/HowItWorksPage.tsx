import { Link } from 'react-router-dom'
import { 
  ArrowRight, 
  Flame
} from 'lucide-react'

export default function HowItWorksPage() {
  return (
    <div className="flex flex-col text-[#10251A] dark:text-[#F4FAF5] px-6 sm:px-12 py-12 sm:py-20 space-y-16 transition-colors duration-200">
      
      {/* Page Title */}
      <div className="max-w-3xl space-y-4">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#D8F9D6] dark:bg-[#102E1B] border border-[#267849]/20 dark:border-[#34D399]/20 text-[#123D25] dark:text-[#34D399] text-xs font-bold uppercase tracking-wider">
          <span>PIPELINE SPECIFICATION</span>
        </div>
        <h1 className="text-4xl sm:text-5xl font-extrabold text-[#10251A] dark:text-white tracking-tight leading-tight">
          How POOTHAN transforms light into chemical shelf-life predictions.
        </h1>
        <p className="text-base sm:text-lg text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
          Explore the modular multi-stage architecture: optical color decomposition, convolutional dual-path classification, and Arrhenius thermal kinetic coupling.
        </p>
      </div>

      {/* Stage 1: Optical Ingestion & Color Spaces */}
      <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-8 sm:p-10 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-6 transition-colors duration-200">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#EEF2EC] dark:bg-[#16241B] flex items-center justify-center text-[#123D25] dark:text-[#34D399] font-bold">
            01
          </div>
          <div>
            <span className="text-xs font-mono uppercase text-[#267849] dark:text-[#34D399] font-bold">Stage 1</span>
            <h2 className="text-xl sm:text-2xl font-bold text-[#10251A] dark:text-white">Multi-Color-Space Decomposition</h2>
          </div>
        </div>

        <p className="text-sm text-[#657168] dark:text-[#9BB1A1] leading-relaxed max-w-3xl">
          Standard RGB representation is heavily distorted by ambient illumination. POOTHAN translates the image array into three complementary spaces:
        </p>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-[#F7F8F4] dark:bg-[#0B120E] p-5 rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-2">
            <span className="text-xs font-mono font-bold text-[#123D25] dark:text-[#D8F9D6]">HSV Space</span>
            <p className="text-xs text-[#657168] dark:text-[#9BB1A1]">
              Decouples chromaticity (Hue) from luminance (Value). Enables lighting-invariant background masking and ripeness segmentation.
            </p>
          </div>
          <div className="bg-[#F7F8F4] dark:bg-[#0B120E] p-5 rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-2">
            <span className="text-xs font-mono font-bold text-[#123D25] dark:text-[#D8F9D6]">CIELAB Space</span>
            <p className="text-xs text-[#657168] dark:text-[#9BB1A1]">
              Perceptually uniform color representation. Computes Euclidean distance (ΔE) between healthy peel tissue and necrotic discoloration.
            </p>
          </div>
          <div className="bg-[#F7F8F4] dark:bg-[#0B120E] p-5 rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-2">
            <span className="text-xs font-mono font-bold text-[#123D25] dark:text-[#D8F9D6]">Grayscale & GLCM</span>
            <p className="text-xs text-[#657168] dark:text-[#9BB1A1]">
              Computes Gray-Level Co-occurrence Matrix (GLCM) contrast, energy, and entropy to identify microscopic peel wrinkles and fungal hyphae.
            </p>
          </div>
        </div>
      </div>

      {/* Stage 2: Dual-Path Neural Inference & Explainability */}
      <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-8 sm:p-10 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-6 transition-colors duration-200">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#EEF2EC] dark:bg-[#16241B] flex items-center justify-center text-[#123D25] dark:text-[#34D399] font-bold">
            02
          </div>
          <div>
            <span className="text-xs font-mono uppercase text-[#267849] dark:text-[#34D399] font-bold">Stage 2</span>
            <h2 className="text-xl sm:text-2xl font-bold text-[#10251A] dark:text-white">Neural Inference & Grad-CAM++ Explainability</h2>
          </div>
        </div>

        <p className="text-sm text-[#657168] dark:text-[#9BB1A1] leading-relaxed max-w-3xl">
          Two synchronized neural heads evaluate the normalized image. The classification head identifies produce variety, while the freshness head outputs a four-stage probability distribution.
        </p>

        <div className="p-6 bg-[#0E281A] dark:bg-[#07130B] border border-[#1C3E2A] dark:border-[#122218] rounded-xl text-white space-y-4">
          <div className="flex items-center justify-between border-b border-[#1C3E2A] pb-3">
            <div className="flex items-center gap-2 text-xs font-mono text-[#D8F9D6]">
              <Flame className="w-4 h-4 text-amber-400" />
              <span>LayerCAM++ Weighted Activation Map Formula</span>
            </div>
            <span className="text-[10px] text-[#A3BFAB]">IEEE Compliant</span>
          </div>
          <div className="font-mono text-xs sm:text-sm text-[#A3BFAB] bg-[#143322] dark:bg-[#0A1A10] p-4 rounded-lg overflow-x-auto">
            L^c_ij = ReLU( &Sigma;_k &alpha;^k_c · A^k_ij ) &nbsp;&nbsp;|&nbsp;&nbsp; where &alpha;^k_c = &Sigma;_i &Sigma;_j (&part;^2 Y^c / &part;(A^k_ij)^2)
          </div>
          <p className="text-xs text-[#C5D9CB] leading-relaxed">
            By weighting spatial gradients by second-order derivatives, LayerCAM++ prevents false-positive heatspots and isolates true necrotic fungal boundaries.
          </p>
        </div>
      </div>

      {/* Stage 3: Arrhenius Chemical Kinetic Coupling */}
      <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-8 sm:p-10 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-6 transition-colors duration-200">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#EEF2EC] dark:bg-[#16241B] flex items-center justify-center text-[#123D25] dark:text-[#34D399] font-bold">
            03
          </div>
          <div>
            <span className="text-xs font-mono uppercase text-[#267849] dark:text-[#34D399] font-bold">Stage 3</span>
            <h2 className="text-xl sm:text-2xl font-bold text-[#10251A] dark:text-white">Arrhenius Chemical Degradation Kinetics</h2>
          </div>
        </div>

        <p className="text-sm text-[#657168] dark:text-[#9BB1A1] leading-relaxed max-w-3xl">
          Visual inspection alone cannot predict future decay without knowing thermal history. POOTHAN couples optical scores with Arrhenius chemical reaction kinetics:
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="p-5 bg-[#F7F8F4] dark:bg-[#0B120E] rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-3">
            <h4 className="text-sm font-bold text-[#10251A] dark:text-white">Temperature-Dependent Reaction Rate</h4>
            <div className="font-mono text-sm bg-white dark:bg-[#16241B] p-3 rounded-lg border border-[#DDE4DB] dark:border-[#1F3325] text-[#123D25] dark:text-[#D8F9D6]">
              k(T) = A · exp( -E_a / (R · T) )
            </div>
            <p className="text-xs text-[#657168] dark:text-[#9BB1A1]">
              Where Eₐ is the activation energy of fruit respiration (35–65 kJ/mol), R is the universal gas constant, and T is storage temperature in Kelvin.
            </p>
          </div>

          <div className="p-5 bg-[#F7F8F4] dark:bg-[#0B120E] rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-3">
            <h4 className="text-sm font-bold text-[#10251A] dark:text-white">Dynamic Shelf Life Integration</h4>
            <div className="font-mono text-sm bg-white dark:bg-[#16241B] p-3 rounded-lg border border-[#DDE4DB] dark:border-[#1F3325] text-[#123D25] dark:text-[#D8F9D6]">
              t_remaining = (Q_critical - Q_current) / k(T, RH)
            </div>
            <p className="text-xs text-[#657168] dark:text-[#9BB1A1]">
              Calculates remaining days until the produce reaches critical threshold Q_critical under active ambient or refrigerated conditions.
            </p>
          </div>
        </div>
      </div>

      {/* CTA Bottom */}
      <div className="flex items-center justify-between bg-[#EEF2EC] dark:bg-[#16241B] p-6 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] transition-colors duration-200">
        <div>
          <h3 className="text-base font-bold text-[#10251A] dark:text-white">Experience the pipeline in real time</h3>
          <p className="text-xs text-[#657168] dark:text-[#9BB1A1]">Upload any produce image or use your device camera.</p>
        </div>
        <Link
          to="/app/analyze"
          className="px-5 py-2.5 bg-[#123D25] dark:bg-[#267849] text-white text-xs font-semibold rounded-lg hover:bg-[#1C5634] dark:hover:bg-[#318C58] transition-all flex items-center gap-2 active:scale-95"
        >
          <span>Open Scanner</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>

    </div>
  )
}
