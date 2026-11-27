import { Link } from 'react-router-dom'
import { 
  Layers, 
  Thermometer, 
  ShieldCheck, 
  ArrowRight, 
  Cpu, 
  Smartphone,
  Eye
} from 'lucide-react'

export default function ProductPage() {
  const CAPABILITIES = [
    {
      title: 'Multi-Space Color Segmentation',
      desc: 'Transforms incoming images into RGB, HSV, and CIELAB color spaces to separate genuine skin decay from natural surface freckling.',
      icon: Eye,
      tag: 'Computer Vision'
    },
    {
      title: 'Grad-CAM++ & LayerCAM Explainability',
      desc: 'Generates spatial heatmaps showing precisely which fruit contours and pixel regions triggered the degradation classification.',
      icon: Layers,
      tag: 'Interpretability'
    },
    {
      title: 'Arrhenius Degradation Kinetics',
      desc: 'Dynamically scales remaining shelf life using thermal activation energy equations (Ea) based on ambient storage temperature.',
      icon: Thermometer,
      tag: 'Chemical Physics'
    },
    {
      title: 'Edge-First Real-Time Latency',
      desc: 'Optimized neural inference (<140ms) designed for mobile browsers, pantry kiosks, and cold-storage warehouse terminals.',
      icon: Cpu,
      tag: 'Performance'
    },
    {
      title: 'Installable PWA Architecture',
      desc: 'Works offline as an installable progressive web app with responsive camera capture and local cache persistence.',
      icon: Smartphone,
      tag: 'PWA Standards'
    },
    {
      title: 'Calibrated Confidence Scores',
      desc: 'Guaranteed non-fabricated metrics. If image quality or confidence is insufficient, POOTHAN explicitly flags uncertain inputs.',
      icon: ShieldCheck,
      tag: 'Scientific Integrity'
    }
  ]

  return (
    <div className="flex flex-col text-[#10251A] dark:text-[#F4FAF5] px-6 sm:px-12 py-12 sm:py-20 space-y-16 transition-colors duration-200">
      
      {/* Editorial Header */}
      <div className="max-w-3xl space-y-4">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#D8F9D6] dark:bg-[#102E1B] border border-[#267849]/20 dark:border-[#34D399]/20 text-[#123D25] dark:text-[#34D399] text-xs font-bold uppercase tracking-wider">
          <span>PRODUCT OVERVIEW</span>
        </div>
        <h1 className="text-4xl sm:text-5xl font-extrabold text-[#10251A] dark:text-white tracking-tight leading-tight">
          An optical laboratory built directly into your web browser.
        </h1>
        <p className="text-base sm:text-lg text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
          POOTHAN turns standard smartphone cameras into precision food-freshness instruments. By unifying visual computer vision with biochemical kinetics, we eliminate food guessing.
        </p>
      </div>

      {/* Grid of Capabilities */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 sm:gap-8">
        {CAPABILITIES.map((cap, i) => {
          const Icon = cap.icon
          return (
            <div 
              key={i} 
              className="bg-[#FFFFFF] dark:bg-[#121D16] p-6 sm:p-8 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] shadow-xs flex flex-col justify-between space-y-4 hover:border-[#267849]/40 dark:hover:border-[#34D399]/40 transition-colors duration-200"
            >
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <div className="w-10 h-10 rounded-xl bg-[#EEF2EC] dark:bg-[#16241B] flex items-center justify-center text-[#123D25] dark:text-[#34D399]">
                    <Icon className="w-5 h-5" />
                  </div>
                  <span className="text-[10px] font-mono uppercase tracking-wider text-[#267849] dark:text-[#34D399] font-bold bg-[#E4F6EB] dark:bg-[#102E1B] px-2 py-0.5 rounded">
                    {cap.tag}
                  </span>
                </div>
                <h3 className="text-lg font-bold text-[#10251A] dark:text-white">
                  {cap.title}
                </h3>
                <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
                  {cap.desc}
                </p>
              </div>
            </div>
          )
        })}
      </div>

      {/* Produce Coverage Strip */}
      <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-8 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] space-y-6 transition-colors duration-200">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-bold text-[#10251A] dark:text-white">Supported Agricultural Classes</h2>
            <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1]">Pre-trained and validated with over 32,000 real fruit photographs.</p>
          </div>
          <Link
            to="/app/analyze"
            className="inline-flex items-center gap-2 px-4 py-2 bg-[#123D25] dark:bg-[#267849] text-white text-xs font-semibold rounded-lg hover:bg-[#1C5634] dark:hover:bg-[#318C58] transition-all"
          >
            <span>Test a Sample</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
          {[
            { name: 'Apple', icon: '🍎' },
            { name: 'Banana', icon: '🍌' },
            { name: 'Orange', icon: '🍊' },
            { name: 'Tomato', icon: '🍅' },
            { name: 'Grape', icon: '🍇' },
            { name: 'Mango', icon: '🥭' },
            { name: 'Strawberry', icon: '🍓' },
            { name: 'Cucumber', icon: '🥒' },
            { name: 'Lemon', icon: '🍋' },
            { name: 'Peach', icon: '🍑' },
            { name: 'Pear', icon: '🍐' },
            { name: 'Pomegranate', icon: '🫐' },
            { name: 'Carrot', icon: '🥕' },
            { name: 'Bell Pepper', icon: '🫑' },
          ].map((item, idx) => (
            <div key={idx} className="bg-[#F7F8F4] dark:bg-[#0B120E] p-3 rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] flex items-center gap-2.5">
              <span className="text-xl">{item.icon}</span>
              <span className="text-xs font-semibold text-[#10251A] dark:text-white">{item.name}</span>
            </div>
          ))}
        </div>
      </div>

    </div>
  )
}
