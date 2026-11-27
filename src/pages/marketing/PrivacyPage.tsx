import { ShieldCheck, Lock, EyeOff, AlertTriangle } from 'lucide-react'

export default function PrivacyPage() {
  return (
    <div className="flex flex-col text-[#10251A] dark:text-[#F4FAF5] px-6 sm:px-12 py-12 sm:py-20 space-y-12 max-w-4xl transition-colors duration-200">
      
      {/* Title */}
      <div className="space-y-4">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#D8F9D6] dark:bg-[#102E1B] border border-[#267849]/20 dark:border-[#34D399]/20 text-[#123D25] dark:text-[#34D399] text-xs font-bold uppercase tracking-wider">
          <ShieldCheck className="w-3.5 h-3.5 text-[#267849] dark:text-[#34D399]" />
          <span>GOVERNANCE & PRIVACY</span>
        </div>
        <h1 className="text-3xl sm:text-4xl font-extrabold text-[#10251A] dark:text-white tracking-tight">
          Privacy Policy, Data Retention & Food Safety Disclosures
        </h1>
        <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1]">
          Last revised: October 2026 • Compliance with IEEE and GDPR Edge Processing Guidelines
        </p>
      </div>

      {/* Disclosures */}
      <div className="space-y-8 text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
        
        {/* Section 1 */}
        <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-6 sm:p-8 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-3 transition-colors duration-200">
          <div className="flex items-center gap-2.5 text-[#10251A] dark:text-white font-bold text-base">
            <EyeOff className="w-5 h-5 text-[#267849] dark:text-[#34D399]" />
            <h3>Zero Personal Data Retention</h3>
          </div>
          <p>
            POOTHAN operates strictly as a computer vision food analysis tool. We do not require account registration, collect personal identifiers, track location GPS, or profile users. Uploaded produce images are processed in-memory for inference and are not sold or redistributed to third parties.
          </p>
        </div>

        {/* Section 2 */}
        <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-6 sm:p-8 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-3 transition-colors duration-200">
          <div className="flex items-center gap-2.5 text-[#10251A] dark:text-white font-bold text-base">
            <Lock className="w-5 h-5 text-[#267849] dark:text-[#34D399]" />
            <h3>Edge Processing & Local Storage</h3>
          </div>
          <p>
            Your food inventory and scan history are saved locally on your device via standard browser <code className="bg-[#EEF2EC] dark:bg-[#16241B] px-1.5 py-0.5 rounded text-[#123D25] dark:text-[#34D399]">localStorage</code>. You retain full control to export your records as CSV or purge all historical data at any time via the Settings panel.
          </p>
        </div>

        {/* Section 3: Safety Disclaimer */}
        <div id="safety" className="bg-[#FEF7E6] dark:bg-[#2A1D06] p-6 sm:p-8 rounded-2xl border border-[#9A6B17]/25 dark:border-amber-400/20 space-y-3 transition-colors duration-200">
          <div className="flex items-center gap-2.5 text-[#9A6B17] dark:text-amber-400 font-bold text-base">
            <AlertTriangle className="w-5 h-5" />
            <h3>Food Safety Disclaimer</h3>
          </div>
          <p className="text-[#9A6B17]/90 dark:text-amber-300/90">
            POOTHAN provides probabilistic freshness estimates and chemical kinetic projections based on optical markers. It is not an alternative to professional food microbiology laboratory testing. If any food item exhibits foul odor, unnatural texture, mold proliferation, or signs of cross-contamination, discard it immediately regardless of any algorithmic estimate. Never consume food suspected of unsafe microbial contamination.
          </p>
        </div>

      </div>

    </div>
  )
}
