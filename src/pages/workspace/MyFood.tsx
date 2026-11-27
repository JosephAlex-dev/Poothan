import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  Apple,
  Search,
  Plus,
  Download,
  Trash2,
  ChevronRight,
  Thermometer
} from 'lucide-react'
import { useAppContext } from '../../context/AppContext'
import apiClient from '../../api/client'
import type { AnalysisResult, HistoryEntry } from '../../types'
import Papa from 'papaparse'

export default function MyFood() {
  const { state, dispatch } = useAppContext()
  const navigate = useNavigate()
  const [searchFilter, setSearchFilter] = useState('')
  const [activeTab, setActiveTab] = useState<'all' | 'fresh' | 'semi-fresh' | 'deteriorating' | 'spoiled'>('all')

  const history = state.history

  // Filter items
  const filteredItems = history.filter((item) => {
    const matchesSearch = item.foodType?.toLowerCase().includes(searchFilter.toLowerCase()) || false
    const matchesTab = activeTab === 'all' || item.freshnessStage === activeTab
    return matchesSearch && matchesTab
  })

  // Metric summaries
  const totalCount = history.length
  const optimalCount = history.filter(i => i.freshnessStage === 'fresh').length
  const criticalCount = history.filter(i => i.freshnessStage === 'deteriorating' || i.freshnessStage === 'spoiled').length
  const wasteSavedDisplay = totalCount > 0 ? `${Math.round(((totalCount - criticalCount) / totalCount) * 100)}%` : '—'

  // Export CSV
  const handleExportCSV = () => {
    if (history.length === 0) return
    const csvData = history.map((entry) => ({
      ID: entry.id,
      Timestamp: entry.timestamp,
      Date: new Date(entry.timestamp).toLocaleDateString(),
      FoodType: entry.foodType ?? 'Unknown',
      FreshnessStage: entry.freshnessStage,
      MinShelfLifeDays: entry.estimatedShelfLife?.minDays ?? '',
      MaxShelfLifeDays: entry.estimatedShelfLife?.maxDays ?? '',
      InputMode: entry.inputMode
    }))
    const csv = Papa.unparse(csvData)
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `poothan_produce_inventory_${new Date().toISOString().slice(0, 10)}.csv`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  }

  // Clear all records
  const handleClear = () => {
    if (window.confirm("Are you sure you want to clear your produce inventory?")) {
      dispatch({ type: 'LOAD_HISTORY', payload: [] })
      localStorage.setItem('poothan_history', JSON.stringify([]))
    }
  }

  // Load sample produce records if inventory is empty
  const handleLoadSamples = () => {
    const sampleItems: HistoryEntry[] = [
      {
        id: 'sample-1',
        timestamp: new Date().toISOString(),
        foodType: 'Banana',
        freshnessStage: 'fresh' as const,
        estimatedShelfLife: { minDays: 4, maxDays: 6, unit: 'days' as const, isEstimate: true as const },
        inputMode: 'image-only' as const,
        isMockData: true
      },
      {
        id: 'sample-2',
        timestamp: new Date(Date.now() - 3600000 * 24).toISOString(),
        foodType: 'Apple',
        freshnessStage: 'fresh' as const,
        estimatedShelfLife: { minDays: 9, maxDays: 14, unit: 'days' as const, isEstimate: true as const },
        inputMode: 'image-only' as const,
        isMockData: true
      },
      {
        id: 'sample-3',
        timestamp: new Date(Date.now() - 3600000 * 48).toISOString(),
        foodType: 'Tomato',
        freshnessStage: 'semi-fresh' as const,
        estimatedShelfLife: { minDays: 2, maxDays: 4, unit: 'days' as const, isEstimate: true as const },
        inputMode: 'image-only' as const,
        isMockData: true
      },
      {
        id: 'sample-4',
        timestamp: new Date(Date.now() - 3600000 * 72).toISOString(),
        foodType: 'Orange',
        freshnessStage: 'deteriorating' as const,
        estimatedShelfLife: { minDays: 1, maxDays: 2, unit: 'days' as const, isEstimate: true as const },
        inputMode: 'image-only' as const,
        isMockData: true
      }
    ]
    dispatch({ type: 'LOAD_HISTORY', payload: sampleItems })
    localStorage.setItem('poothan_history', JSON.stringify(sampleItems))
  }

  const handleViewItem = async (item: HistoryEntry) => {
    if (item.fullResult) {
      dispatch({ type: 'SELECT_RESULT', payload: item.fullResult })
      navigate('/app/results')
      return
    }

    if (!item.id.startsWith('sample-')) {
      try {
        const res = await apiClient.get<AnalysisResult>(`/api/analyze/history/${item.id}`)
        if (res.data) {
          const normalized = {
            ...res.data,
            confidence: res.data.confidence <= 1 ? Math.round(res.data.confidence * 100) : res.data.confidence,
          }
          dispatch({ type: 'SELECT_RESULT', payload: normalized })
          navigate('/app/results')
          return
        }
      } catch {
        // Fallback to summary preview below if record is no longer in server DB
      }
    }

    const previewResult: AnalysisResult = {
      id: item.id,
      timestamp: item.timestamp,
      foodType: item.foodType || 'Produce',
      freshnessStage: item.freshnessStage,
      freshnessScore:
        item.freshnessStage === 'fresh' ? 0.9 :
        item.freshnessStage === 'semi-fresh' ? 0.62 :
        item.freshnessStage === 'deteriorating' ? 0.35 : 0.1,
      estimatedShelfLife: item.estimatedShelfLife,
      confidence: 85,
      confidenceLevel: 'high',
      inputSources: ['image'],
      analysisMode: item.inputMode,
      summaryExplanation: `${item.foodType || 'Produce'} (${item.freshnessStage}) — ${item.isMockData ? 'Sample demonstration record.' : 'Saved inventory summary.'}`,
      detailedExplanation: item.isMockData
        ? 'This is a sample inventory entry for exploring the POOTHAN interface. Scan a real image in Optical Scanner to generate live PyTorch + Gemini AI predictions.'
        : 'Loaded from your saved inspection summary.',
      whyThisResult: [
        `Recorded stage: ${item.freshnessStage}`,
        item.estimatedShelfLife ? `Estimated remaining window: ${item.estimatedShelfLife.minDays}–${item.estimatedShelfLife.maxDays} ${item.estimatedShelfLife.unit}` : 'No shelf-life range recorded',
      ],
      recommendation:
        item.freshnessStage === 'spoiled'
          ? 'Discard safely to prevent cross-contamination.'
          : 'Inspect visually before consumption and store at appropriate temperature.',
      isMockData: item.isMockData,
    }
    dispatch({ type: 'SELECT_RESULT', payload: previewResult })
    navigate('/app/results')
  }

  const getStageBadge = (stage: string) => {
    switch (stage) {
      case 'fresh':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-[#E4F6EB] dark:bg-[#102E1B] text-[#267849] dark:text-[#34D399] border border-[#267849]/20 dark:border-[#34D399]/20">
            <span className="w-1.5 h-1.5 rounded-full bg-[#267849] dark:bg-[#34D399]" />
            Optimal
          </span>
        )
      case 'semi-fresh':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-[#FEF7E6] dark:bg-[#2A1D06] text-[#9A6B17] dark:text-amber-400 border border-[#9A6B17]/20 dark:border-amber-400/20">
            <span className="w-1.5 h-1.5 rounded-full bg-[#9A6B17] dark:bg-amber-400" />
            Consumable
          </span>
        )
      case 'deteriorating':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-[#FCE7F0] dark:bg-[#30101B] text-[#832649] dark:text-[#F9A8D4] border border-[#832649]/20 dark:border-[#F9A8D4]/20">
            <span className="w-1.5 h-1.5 rounded-full bg-[#832649] dark:bg-[#F9A8D4]" />
            Rapid Decay
          </span>
        )
      case 'spoiled':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-[#FDEBEB] dark:bg-[#2D1111] text-[#B53A35] dark:text-red-400 border border-[#B53A35]/20 dark:border-red-400/20">
            <span className="w-1.5 h-1.5 rounded-full bg-[#B53A35] dark:bg-red-400" />
            Spoiled
          </span>
        )
      default:
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-[#EEF2EC] dark:bg-[#16241B] text-[#657168] dark:text-[#9BB1A1]">
            Unknown
          </span>
        )
    }
  }

  return (
    <div className="space-y-6">
      
      {/* Header Strip matching Screenshot 5 */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-[#10251A] dark:text-white tracking-tight">
            My Food Inventory
          </h1>
          <p className="text-xs sm:text-sm text-[#657168] dark:text-[#9BB1A1]">
            Track real-time freshness, storage conditions, and Arrhenius shelf life.
          </p>
        </div>

        <div className="flex items-center gap-3">
          {history.length > 0 && (
            <>
              <button
                onClick={handleExportCSV}
                className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold rounded-lg bg-white dark:bg-[#16241B] border border-[#DDE4DB] dark:border-[#1F3325] text-[#123D25] dark:text-[#D8F9D6] hover:bg-[#EEF2EC] dark:hover:bg-[#1F3325] transition-all cursor-pointer shadow-xs"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Export CSV</span>
              </button>
              <button
                onClick={handleClear}
                className="p-2 text-xs font-semibold rounded-lg text-[#657168] dark:text-[#9BB1A1] hover:text-[#B53A35] hover:bg-[#FDEBEB] dark:hover:bg-[#2D1111] transition-all cursor-pointer"
                title="Clear All Inventory"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </>
          )}
          <Link
            to="/app/analyze"
            className="inline-flex items-center gap-2 px-4 py-2 bg-[#123D25] dark:bg-[#267849] hover:bg-[#1C5634] dark:hover:bg-[#318C58] text-white text-xs font-semibold rounded-lg shadow-sm transition-all active:scale-95"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Scan Produce</span>
          </Link>
        </div>
      </div>

      {/* Metrics Row (Screenshot 5) */}
      <div id="tour-food-metrics" className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white dark:bg-[#121D16] p-4 sm:p-5 rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] shadow-xs space-y-1 transition-colors duration-200">
          <p className="text-[11px] font-semibold uppercase text-[#657168] dark:text-[#9BB1A1]">Total Tracked</p>
          <p className="text-2xl font-black text-[#10251A] dark:text-white">{totalCount}</p>
          <p className="text-[10px] text-[#267849] dark:text-[#34D399] font-medium">Active in database</p>
        </div>
        <div className="bg-white dark:bg-[#121D16] p-4 sm:p-5 rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] shadow-xs space-y-1 transition-colors duration-200">
          <p className="text-[11px] font-semibold uppercase text-[#657168] dark:text-[#9BB1A1]">Optimal Freshness</p>
          <p className="text-2xl font-black text-[#267849] dark:text-[#34D399]">{optimalCount}</p>
          <p className="text-[10px] text-[#657168] dark:text-[#9BB1A1]">In peak nutritional state</p>
        </div>
        <div className="bg-white dark:bg-[#121D16] p-4 sm:p-5 rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] shadow-xs space-y-1 transition-colors duration-200">
          <p className="text-[11px] font-semibold uppercase text-[#657168] dark:text-[#9BB1A1]">Attention Needed</p>
          <p className="text-2xl font-black text-[#832649] dark:text-[#F9A8D4]">{criticalCount}</p>
          <p className="text-[10px] text-[#832649] dark:text-[#F9A8D4] font-medium">Expiring within 48h</p>
        </div>
        <div className="bg-white dark:bg-[#121D16] p-4 sm:p-5 rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] shadow-xs space-y-1 transition-colors duration-200">
          <p className="text-[11px] font-semibold uppercase text-[#657168] dark:text-[#9BB1A1]">Est. Waste Prevented</p>
          <p className="text-2xl font-black text-[#10251A] dark:text-white">{wasteSavedDisplay}</p>
          <p className="text-[10px] text-[#657168] dark:text-[#9BB1A1]">{totalCount > 0 ? 'Calculated efficiency' : 'Scan produce to compute'}</p>
        </div>
      </div>

      {/* Table Card (Screenshot 5) */}
      <div className="bg-white dark:bg-[#121D16] rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] shadow-xs overflow-hidden transition-colors duration-200">
        
        {/* Search & Filter Bar */}
        <div className="p-4 sm:px-6 border-b border-[#DDE4DB] dark:border-[#1F3325] flex flex-col sm:flex-row items-center justify-between gap-4">
          
          {/* Filter Tabs */}
          <div className="flex items-center gap-1 sm:gap-2 overflow-x-auto w-full sm:w-auto pb-1 sm:pb-0">
            {[
              { id: 'all', label: 'All Items' },
              { id: 'fresh', label: 'Optimal' },
              { id: 'semi-fresh', label: 'Consumable' },
              { id: 'deteriorating', label: 'Rapid Decay' },
              { id: 'spoiled', label: 'Spoiled' },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all whitespace-nowrap cursor-pointer ${
                  activeTab === tab.id
                    ? 'bg-[#123D25] dark:bg-[#267849] text-white shadow-xs'
                    : 'text-[#657168] dark:text-[#9BB1A1] hover:bg-[#EEF2EC] dark:hover:bg-[#16241B] hover:text-[#10251A] dark:hover:text-white'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {/* Search Box */}
          <div className="relative w-full sm:w-64">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-[#8D9B91] dark:text-[#687F6F]" />
            <input
              type="text"
              placeholder="Search produce name..."
              value={searchFilter}
              onChange={(e) => setSearchFilter(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 text-xs bg-[#F7F8F4] dark:bg-[#0B120E] border border-[#DDE4DB] dark:border-[#1F3325] rounded-lg focus:outline-none focus:border-[#123D25] dark:focus:border-[#34D399] text-[#10251A] dark:text-white"
            />
          </div>
        </div>

        {/* Empty State vs Table Body */}
        {filteredItems.length === 0 ? (
          <div className="py-16 px-4 text-center flex flex-col items-center justify-center space-y-4">
            <div className="w-12 h-12 rounded-2xl bg-[#EEF2EC] dark:bg-[#16241B] flex items-center justify-center text-[#123D25] dark:text-[#D8F9D6]">
              <Apple className="w-6 h-6" />
            </div>
            <div className="space-y-1">
              <h3 className="text-base font-bold text-[#10251A] dark:text-white">No produce records found</h3>
              <p className="text-xs text-[#657168] dark:text-[#9BB1A1] max-w-sm">
                Scan your first fruit using the optical scanner, or load sample data to explore the interface.
              </p>
            </div>
            <div className="flex items-center gap-3 pt-2">
              <Link
                to="/app/analyze"
                className="px-4 py-2 bg-[#123D25] dark:bg-[#267849] text-white text-xs font-semibold rounded-lg hover:bg-[#1C5634] dark:hover:bg-[#318C58] transition-all"
              >
                Scan Now
              </Link>
              <button
                onClick={handleLoadSamples}
                className="px-4 py-2 bg-[#EEF2EC] dark:bg-[#16241B] text-[#123D25] dark:text-[#D8F9D6] text-xs font-semibold rounded-lg hover:bg-[#DDE4DB] dark:hover:bg-[#1F3325] transition-all cursor-pointer"
              >
                Load Sample Produce
              </button>
            </div>
          </div>
        ) : (
          <div className="overflow-x-auto touch-pan-x">
            <table className="w-full text-left text-xs sm:text-sm min-w-[600px]">
              <thead className="bg-[#F7F8F4] dark:bg-[#16241B] text-[#657168] dark:text-[#9BB1A1] font-semibold text-[11px] uppercase tracking-wider border-b border-[#DDE4DB] dark:border-[#1F3325]">
                <tr>
                  <th className="py-3 px-4 sm:px-6">Item / Variety</th>
                  <th className="py-3 px-4">Storage Condition</th>
                  <th className="py-3 px-4">Freshness Stage</th>
                  <th className="py-3 px-4">Predicted Shelf Life</th>
                  <th className="py-3 px-4">Scan Date</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#DDE4DB] dark:divide-[#1F3325] text-[#10251A] dark:text-[#F4FAF5]">
                {filteredItems.map((item) => (
                  <tr key={item.id} className="hover:bg-[#F7F8F4]/80 dark:hover:bg-[#16241B]/40 transition-colors">
                    
                    {/* Item */}
                    <td className="py-3.5 px-4 sm:px-6">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-lg bg-[#E4F6EB] dark:bg-[#102E1B] flex items-center justify-center text-lg shrink-0">
                          {item.foodType?.toLowerCase().includes('banana') ? '🍌' :
                           item.foodType?.toLowerCase().includes('apple') ? '🍎' :
                           item.foodType?.toLowerCase().includes('orange') ? '🍊' :
                           item.foodType?.toLowerCase().includes('tomato') ? '🍅' :
                           item.foodType?.toLowerCase().includes('grape') ? '🍇' : '🥬'}
                        </div>
                        <div>
                          <p className="font-bold text-[#10251A] dark:text-white">{item.foodType || 'Unidentified Food'}</p>
                          <p className="text-[10px] text-[#657168] dark:text-[#9BB1A1] font-mono">ID: #{item.id.slice(0, 8)}</p>
                        </div>
                      </div>
                    </td>

                    {/* Storage */}
                    <td className="py-3.5 px-4 text-xs text-[#657168] dark:text-[#9BB1A1]">
                      <span className="flex items-center gap-1.5">
                        <Thermometer className="w-3.5 h-3.5 text-[#267849] dark:text-[#34D399]" />
                        <span>
                          {item.fullResult?.environmentalFactors?.temperature
                            ? `${item.fullResult.environmentalFactors.temperature.value}°${item.fullResult.environmentalFactors.temperature.unit}`
                            : item.inputMode === 'image-only'
                            ? 'Optical Scan'
                            : 'Multimodal'}
                        </span>
                      </span>
                    </td>

                    {/* Stage Badge */}
                    <td className="py-3.5 px-4">
                      {getStageBadge(item.freshnessStage)}
                    </td>

                    {/* Predicted Shelf Life */}
                    <td className="py-3.5 px-4">
                      <div className="space-y-1">
                        <span className="font-bold text-xs text-[#10251A] dark:text-white">
                          {item.estimatedShelfLife ? `${item.estimatedShelfLife.minDays}–${item.estimatedShelfLife.maxDays} days` : 'N/A'}
                        </span>
                        <div className="w-24 h-1.5 rounded-full bg-[#EEF2EC] dark:bg-[#1F3325] overflow-hidden">
                          <div 
                            className={`h-full rounded-full ${
                              item.freshnessStage === 'fresh' ? 'bg-[#267849] w-3/4' :
                              item.freshnessStage === 'semi-fresh' ? 'bg-[#9A6B17] w-1/2' :
                              item.freshnessStage === 'deteriorating' ? 'bg-[#832649] w-1/4' : 'bg-[#B53A35] w-1/12'
                            }`}
                          />
                        </div>
                      </div>
                    </td>

                    {/* Date */}
                    <td className="py-3.5 px-4 text-xs text-[#657168] dark:text-[#9BB1A1]">
                      {new Date(item.timestamp).toLocaleDateString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })}
                    </td>

                    {/* Actions */}
                    <td className="py-3.5 px-4 text-right">
                      <button
                        type="button"
                        onClick={() => handleViewItem(item)}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-[#123D25] dark:text-[#34D399] hover:underline cursor-pointer"
                      >
                        <span>View</span>
                        <ChevronRight className="w-3.5 h-3.5" />
                      </button>
                    </td>

                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

      </div>

    </div>
  )
}
