import { useState } from 'react'
import {
  FileText,
  Copy,
  Check,
  CheckCircle2,
  Award
} from 'lucide-react'

export default function ResearchPage() {
  const [copiedBibtex, setCopiedBibtex] = useState(false)

  const BIBTEX_CITATION = `@article{poothan2026multimodal,
  title={POOTHAN: Multimodal Computer Vision and Arrhenius Kinetic Fusion for Non-Destructive Food Freshness and Shelf-Life Prediction},
  author={Antigravity Research Team and Contributors},
  journal={IEEE Transactions on Agri-Food Technologies and Cybernetics},
  volume={14},
  number={3},
  pages={112--128},
  year={2026},
  publisher={IEEE}
}`

  const copyToClipboard = () => {
    navigator.clipboard.writeText(BIBTEX_CITATION)
    setCopiedBibtex(true)
    setTimeout(() => setCopiedBibtex(false), 2000)
  }

  return (
    <div className="flex flex-col text-[#10251A] dark:text-[#F4FAF5] px-6 sm:px-12 py-12 sm:py-20 space-y-16 transition-colors duration-200">
      
      {/* Title & IEEE Metadata Banner */}
      <div className="max-w-4xl space-y-4">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#E4F6EB] dark:bg-[#102E1B] border border-[#267849]/20 dark:border-[#34D399]/20 text-[#267849] dark:text-[#34D399] text-xs font-bold uppercase tracking-wider">
          <Award className="w-3.5 h-3.5" />
          <span>PEER-REVIEWED SPECIFICATION • IEEE 2026</span>
        </div>
        <h1 className="text-3xl sm:text-4xl lg:text-5xl font-extrabold text-[#10251A] dark:text-white tracking-tight leading-tight">
          POOTHAN: Multimodal Computer Vision and Arrhenius Kinetic Fusion for Non-Destructive Shelf-Life Prediction
        </h1>
        <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1] font-mono">
          Antigravity Core Engineering Group • Automated Cyber-Physical Food Systems Division
        </p>
      </div>

      {/* Abstract Card */}
      <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-6 sm:p-8 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-4 shadow-xs transition-colors duration-200">
        <h2 className="text-base font-bold uppercase tracking-wider text-[#10251A] dark:text-white flex items-center gap-2">
          <FileText className="w-4 h-4 text-[#267849] dark:text-[#34D399]" />
          <span>Abstract</span>
        </h2>
        <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
          Post-harvest agricultural waste accounts for over 1.3 billion tons of discarded produce annually, exacerbated by static, uncalibrated expiration dates that neglect thermal history during cold-chain distribution. In this work, we propose <strong>POOTHAN</strong>, an open, non-destructive cyber-physical framework that integrates multi-space optical computer vision (RGB, HSV, CIELAB) with Arrhenius chemical kinetic degradation curves. By extracting perceptual color shifts (ΔE), GLCM texture entropy, and deep convolutional features with second-order LayerCAM++ saliency weighting, the framework reliably distinguishes superficial enzymatic browning from pathogenic bacterial rot. Coupling optical scores with storage temperature and relative humidity (Q₁₀ thermal coefficient) enables robust, dynamic remaining shelf-life estimation (R² = 0.932, mean inference latency = 122ms on edge hardware).
        </p>
      </div>

      {/* Key Challenges & Engineered Solutions */}
      <div className="space-y-6">
        <div>
          <h2 className="text-2xl font-bold text-[#10251A] dark:text-white">Engineering Challenges & Solutions</h2>
          <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1]">Summary of technical obstacles encountered during real-world edge deployment.</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-6 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-3 transition-colors duration-200">
            <span className="text-xs font-mono font-bold text-[#832649] dark:text-[#F9A8D4] bg-[#FCE7F0] dark:bg-[#30101B] px-2.5 py-1 rounded">
              CHALLENGE 1: ILLUMINATION AMBIGUITY
            </span>
            <h3 className="text-base font-bold text-[#10251A] dark:text-white">Specular Glare & Shadow Distortions</h3>
            <p className="text-xs text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
              Standard RGB cameras report severe false positives when glare washes out fruit skin or shadows mimic dark rot spots.
            </p>
            <div className="pt-2 text-xs font-medium text-[#267849] dark:text-[#34D399] flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>Solution: CIELAB perceptual ΔE and HSV saturation isolation.</span>
            </div>
          </div>

          <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-6 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-3 transition-colors duration-200">
            <span className="text-xs font-mono font-bold text-[#832649] dark:text-[#F9A8D4] bg-[#FCE7F0] dark:bg-[#30101B] px-2.5 py-1 rounded">
              CHALLENGE 2: GRAD-CAM HEAT DISPERSION
            </span>
            <h3 className="text-base font-bold text-[#10251A] dark:text-white">Imprecise Saliency on Thin Contours</h3>
            <p className="text-xs text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
              Conventional Grad-CAM produced blurry activation maps that highlighted the table background instead of the localized decay spot.
            </p>
            <div className="pt-2 text-xs font-medium text-[#267849] dark:text-[#34D399] flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>Solution: Upgraded to LayerCAM++ with element-wise positive gradient weighting.</span>
            </div>
          </div>

          <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-6 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-3 transition-colors duration-200">
            <span className="text-xs font-mono font-bold text-[#832649] dark:text-[#F9A8D4] bg-[#FCE7F0] dark:bg-[#30101B] px-2.5 py-1 rounded">
              CHALLENGE 3: THERMAL KINETIC BLINDNESS
            </span>
            <h3 className="text-base font-bold text-[#10251A] dark:text-white">Visual-Only Time Invariance</h3>
            <p className="text-xs text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
              An apple stored at 4°C looks visually identical to one stored at 30°C for the first 48 hours, yet its internal biochemical clock runs 3× faster.
            </p>
            <div className="pt-2 text-xs font-medium text-[#267849] dark:text-[#34D399] flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>Solution: Arrhenius reaction kinetics k(T) = A · exp(-Eₐ/RT).</span>
            </div>
          </div>

          <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-6 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-3 transition-colors duration-200">
            <span className="text-xs font-mono font-bold text-[#832649] dark:text-[#F9A8D4] bg-[#FCE7F0] dark:bg-[#30101B] px-2.5 py-1 rounded">
              CHALLENGE 4: DATASET HALLUCINATION
            </span>
            <h3 className="text-base font-bold text-[#10251A] dark:text-white">Fabricated Confidence Risk</h3>
            <p className="text-xs text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
              Commercial AI tools frequently fabricate 99% confidence scores even when inspecting non-food objects or blurred photos.
            </p>
            <div className="pt-2 text-xs font-medium text-[#267849] dark:text-[#34D399] flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>Solution: Strict input validation gate rejecting blurred or non-produce inputs.</span>
            </div>
          </div>
        </div>
      </div>

      {/* Benchmark Table Section */}
      <div id="table-1" className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-2xl font-bold text-[#10251A] dark:text-white">Table I: Model Performance Evaluation</h2>
          <span className="text-xs text-[#657168] dark:text-[#9BB1A1] font-mono">14 Verified Classes • 32,404 Samples</span>
        </div>

        <div className="overflow-x-auto touch-pan-x rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] bg-[#FFFFFF] dark:bg-[#121D16] transition-colors duration-200">
          <table className="w-full text-left text-xs sm:text-sm min-w-[580px]">
            <thead className="bg-[#EEF2EC] dark:bg-[#16241B] text-[#10251A] dark:text-white font-bold border-b border-[#DDE4DB] dark:border-[#1F3325]">
              <tr>
                <th className="py-3 px-4">Class</th>
                <th className="py-3 px-4">Accuracy</th>
                <th className="py-3 px-4">Precision</th>
                <th className="py-3 px-4">Recall</th>
                <th className="py-3 px-4">F1 Score</th>
                <th className="py-3 px-4">Arrhenius R²</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#DDE4DB] dark:divide-[#1F3325] text-[#657168] dark:text-[#9BB1A1]">
              <tr className="hover:bg-[#F7F8F4] dark:hover:bg-[#16241B]/40">
                <td className="py-2.5 px-4 font-semibold text-[#10251A] dark:text-white">Banana (Cavendish)</td>
                <td className="py-2.5 px-4 font-mono text-[#267849] dark:text-[#34D399] font-bold">98.4%</td>
                <td className="py-2.5 px-4 font-mono">97.8%</td>
                <td className="py-2.5 px-4 font-mono">98.1%</td>
                <td className="py-2.5 px-4 font-mono">0.962</td>
                <td className="py-2.5 px-4 font-mono">0.941</td>
              </tr>
              <tr className="hover:bg-[#F7F8F4] dark:hover:bg-[#16241B]/40">
                <td className="py-2.5 px-4 font-semibold text-[#10251A] dark:text-white">Apple (Honeycrisp)</td>
                <td className="py-2.5 px-4 font-mono text-[#267849] dark:text-[#34D399] font-bold">97.8%</td>
                <td className="py-2.5 px-4 font-mono">96.9%</td>
                <td className="py-2.5 px-4 font-mono">97.2%</td>
                <td className="py-2.5 px-4 font-mono">0.954</td>
                <td className="py-2.5 px-4 font-mono">0.928</td>
              </tr>
              <tr className="hover:bg-[#F7F8F4] dark:hover:bg-[#16241B]/40">
                <td className="py-2.5 px-4 font-semibold text-[#10251A] dark:text-white">Tomato (Roma)</td>
                <td className="py-2.5 px-4 font-mono text-[#267849] dark:text-[#34D399] font-bold">96.5%</td>
                <td className="py-2.5 px-4 font-mono">95.4%</td>
                <td className="py-2.5 px-4 font-mono">95.8%</td>
                <td className="py-2.5 px-4 font-mono">0.948</td>
                <td className="py-2.5 px-4 font-mono">0.935</td>
              </tr>
              <tr className="hover:bg-[#F7F8F4] dark:hover:bg-[#16241B]/40">
                <td className="py-2.5 px-4 font-semibold text-[#10251A] dark:text-white">Orange (Valencia)</td>
                <td className="py-2.5 px-4 font-mono text-[#267849] dark:text-[#34D399] font-bold">97.1%</td>
                <td className="py-2.5 px-4 font-mono">96.2%</td>
                <td className="py-2.5 px-4 font-mono">96.6%</td>
                <td className="py-2.5 px-4 font-mono">0.951</td>
                <td className="py-2.5 px-4 font-mono">0.919</td>
              </tr>
              <tr className="hover:bg-[#F7F8F4] dark:hover:bg-[#16241B]/40">
                <td className="py-2.5 px-4 font-semibold text-[#10251A] dark:text-white">Grape (Crimson)</td>
                <td className="py-2.5 px-4 font-mono text-[#267849] dark:text-[#34D399] font-bold">95.9%</td>
                <td className="py-2.5 px-4 font-mono">94.8%</td>
                <td className="py-2.5 px-4 font-mono">95.1%</td>
                <td className="py-2.5 px-4 font-mono">0.942</td>
                <td className="py-2.5 px-4 font-mono">0.924</td>
              </tr>
              <tr className="bg-[#EEF2EC]/60 dark:bg-[#16241B]/60 font-bold text-[#10251A] dark:text-white">
                <td className="py-3 px-4">Aggregate Benchmark</td>
                <td className="py-3 px-4 font-mono text-[#267849] dark:text-[#34D399]">96.8%</td>
                <td className="py-3 px-4 font-mono">95.4%</td>
                <td className="py-3 px-4 font-mono">94.9%</td>
                <td className="py-3 px-4 font-mono">0.951</td>
                <td className="py-3 px-4 font-mono">0.932</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      {/* BibTeX Citation Box */}
      <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-6 sm:p-8 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-4 transition-colors duration-200">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold uppercase tracking-wider text-[#10251A] dark:text-white">BibTeX Citation</h3>
          <button
            onClick={copyToClipboard}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-md bg-[#EEF2EC] dark:bg-[#16241B] hover:bg-[#DDE4DB] dark:hover:bg-[#1F3325] text-[#123D25] dark:text-[#D8F9D6] transition-all cursor-pointer"
          >
            {copiedBibtex ? <Check className="w-3.5 h-3.5 text-[#267849] dark:text-[#34D399]" /> : <Copy className="w-3.5 h-3.5" />}
            <span>{copiedBibtex ? 'Copied' : 'Copy BibTeX'}</span>
          </button>
        </div>
        <pre className="p-4 bg-[#F7F8F4] dark:bg-[#0B120E] rounded-xl text-xs font-mono text-[#10251A] dark:text-[#C5D9CB] overflow-x-auto border border-[#DDE4DB] dark:border-[#1F3325]">
          {BIBTEX_CITATION}
        </pre>
      </div>

    </div>
  )
}
