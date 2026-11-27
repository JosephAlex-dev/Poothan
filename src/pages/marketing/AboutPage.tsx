import { Link } from 'react-router-dom'
import { Leaf, Heart, Award, ArrowRight, Code2 } from 'lucide-react'

export default function AboutPage() {
  return (
    <div className="flex flex-col text-[#10251A] dark:text-[#F4FAF5] px-6 sm:px-12 py-12 sm:py-20 space-y-16 transition-colors duration-200">
      
      {/* Title */}
      <div className="max-w-3xl space-y-4">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#D8F9D6] dark:bg-[#102E1B] border border-[#267849]/20 dark:border-[#34D399]/20 text-[#123D25] dark:text-[#34D399] text-xs font-bold uppercase tracking-wider">
          <span>ABOUT POOTHAN</span>
        </div>
        <h1 className="text-4xl sm:text-5xl font-extrabold text-[#10251A] dark:text-white tracking-tight leading-tight">
          Pioneering computational vision for zero food waste.
        </h1>
        <p className="text-base sm:text-lg text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
          POOTHAN is an academic and open-source project dedicated to making food freshness assessment accessible, accurate, and scientifically validated for consumers, retailers, and food distribution hubs worldwide.
        </p>
      </div>

      {/* Mission Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-6 sm:p-8 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-3 shadow-xs transition-colors duration-200">
          <div className="w-10 h-10 rounded-xl bg-[#E4F6EB] dark:bg-[#102E1B] flex items-center justify-center text-[#267849] dark:text-[#34D399]">
            <Leaf className="w-5 h-5" />
          </div>
          <h3 className="text-lg font-bold text-[#10251A] dark:text-white">Food Waste Reduction</h3>
          <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
            By giving consumers and grocers precise, non-destructive estimates of remaining days, produce is consumed before it spoils rather than discarded prematurely.
          </p>
        </div>

        <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-6 sm:p-8 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-3 shadow-xs transition-colors duration-200">
          <div className="w-10 h-10 rounded-xl bg-[#EEF2EC] dark:bg-[#16241B] flex items-center justify-center text-[#123D25] dark:text-[#D8F9D6]">
            <Award className="w-5 h-5" />
          </div>
          <h3 className="text-lg font-bold text-[#10251A] dark:text-white">Scientific Transparency</h3>
          <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
            Every prediction is supported by spatial explainability (LayerCAM++) and thermodynamic equations. We do not use &ldquo;black box&rdquo; marketing promises.
          </p>
        </div>

        <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-6 sm:p-8 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-3 shadow-xs transition-colors duration-200">
          <div className="w-10 h-10 rounded-xl bg-[#FCE7F0] dark:bg-[#30101B] flex items-center justify-center text-[#832649] dark:text-[#F9A8D4]">
            <Heart className="w-5 h-5" />
          </div>
          <h3 className="text-lg font-bold text-[#10251A] dark:text-white">Democratized Access</h3>
          <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
            Optimized as a lightweight Progressive Web App that works on entry-level mobile devices without requiring expensive spectrometer hardware.
          </p>
        </div>
      </div>

      {/* Ethics & Open Research Statement */}
      <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-8 sm:p-10 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-4 transition-colors duration-200">
        <h2 className="text-xl font-bold text-[#10251A] dark:text-white">Research & Open Collaboration</h2>
        <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1] leading-relaxed max-w-3xl">
          The models and computer vision pipelines developed in POOTHAN are formatted to IEEE standards. We actively welcome contributions from agricultural scientists, computer vision researchers, and food supply chain managers.
        </p>
        <div className="pt-2 flex items-center gap-4">
          <Link
            to="/app/analyze"
            className="px-5 py-2.5 bg-[#123D25] dark:bg-[#267849] text-white text-xs font-semibold rounded-lg hover:bg-[#1C5634] dark:hover:bg-[#318C58] transition-all flex items-center gap-2 active:scale-95"
          >
            <span>Launch Visual Scanner</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
          <a
            href="https://github.com"
            target="_blank"
            rel="noreferrer"
            className="px-5 py-2.5 bg-[#EEF2EC] dark:bg-[#16241B] text-[#123D25] dark:text-[#D8F9D6] text-xs font-semibold rounded-lg hover:bg-[#DDE4DB] dark:hover:bg-[#1F3325] border border-[#DDE4DB] dark:border-[#1F3325] transition-all flex items-center gap-2"
          >
            <Code2 className="w-4 h-4" />
            <span>GitHub Repository</span>
          </a>
        </div>
      </div>

    </div>
  )
}
