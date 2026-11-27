import { useState, useEffect } from 'react'
import {
  MessageSquarePlus,
  Send,
  Clock,
  CheckCircle2,
  Eye,
  EyeOff,
  RefreshCw,
  Trash2,
  Sparkles,
  AlertCircle,
  Lightbulb,
  Search,
  MessageCircle,
  Check,
  Tag,
  Lock,
  X,
  Wifi,
  WifiOff
} from 'lucide-react'
import {
  fetchFeedbackComments,
  submitFeedbackComment,
  updateCommentStatus,
  deleteFeedbackComment,
  syncFeedbackComments,
  type FeedbackComment,
  type FeedbackStatus
} from '../../api/feedback'

const CATEGORIES = [
  'General Feedback',
  'Accuracy & Detection (Banana/Fruits)',
  'Camera & Image Upload',
  'Shelf Life Prediction',
  'UI & Performance',
  'Feature Request'
]

const TAG_OPTIONS: { label: string; icon: typeof Lightbulb; color: string }[] = [
  { label: 'Suggestion', icon: Lightbulb, color: 'text-amber-600 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/40 border-amber-200 dark:border-amber-800' },
  { label: 'Bug / False Positive', icon: AlertCircle, color: 'text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border-red-200 dark:border-red-800' },
  { label: 'Feature Idea', icon: Sparkles, color: 'text-purple-600 dark:text-purple-400 bg-purple-50 dark:bg-purple-950/40 border-purple-200 dark:border-purple-800' },
  { label: 'Observation', icon: Eye, color: 'text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-950/40 border-blue-200 dark:border-blue-800' }
]

const FEEDBACK_CACHE_KEY = 'poothan_cached_feedback'

export default function FeedbackHub() {
  // Initialize comments instantly from localStorage (0ms cold start)
  const [comments, setComments] = useState<FeedbackComment[]>(() => {
    try {
      const cached = localStorage.getItem(FEEDBACK_CACHE_KEY)
      if (cached) {
        const parsed = JSON.parse(cached)
        if (Array.isArray(parsed) && parsed.length > 0) {
          return parsed
        }
      }
    } catch (e) {
      console.warn('Failed to parse cached feedback:', e)
    }
    return []
  })

  // If cached comments exist, don't show full-page loading spinner
  const [loading, setLoading] = useState<boolean>(() => {
    try {
      const cached = localStorage.getItem(FEEDBACK_CACHE_KEY)
      if (cached) {
        const parsed = JSON.parse(cached)
        if (Array.isArray(parsed) && parsed.length > 0) return false
      }
    } catch {}
    return true
  })

  const [refreshing, setRefreshing] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)
  const [isCachedMode, setIsCachedMode] = useState(false)

  // Form State
  const [authorName, setAuthorName] = useState(() => localStorage.getItem('poothan_tester_name') || '')
  const [category, setCategory] = useState(CATEGORIES[0])
  const [selectedTag, setSelectedTag] = useState(TAG_OPTIONS[0].label)
  const [commentText, setCommentText] = useState('')

  // Filter State
  const [activeTab, setActiveTab] = useState<'all' | 'pending' | 'read' | 'resolved'>('all')
  const [searchQuery, setSearchQuery] = useState('')

  // Admin Passcode Security Modal State
  const [adminModalOpen, setAdminModalOpen] = useState(false)
  const [adminCodeInput, setAdminCodeInput] = useState('')
  const [adminError, setAdminError] = useState<string | null>(null)
  const [showAdminCode, setShowAdminCode] = useState(false)
  const [verifyingAdmin, setVerifyingAdmin] = useState(false)
  const [pendingAction, setPendingAction] = useState<
    | { type: 'status'; commentId: string; newStatus: FeedbackStatus }
    | { type: 'delete'; commentId: string }
    | null
  >(null)

  // Persist helper to update state & localStorage in lockstep
  const updateCommentsAndCache = (newComments: FeedbackComment[]) => {
    setComments(newComments)
    try {
      localStorage.setItem(FEEDBACK_CACHE_KEY, JSON.stringify(newComments))
    } catch (err) {
      console.warn('Failed to save feedback to localStorage:', err)
    }
  }

  // Load comments from backend with bidirectional synchronization
  const loadComments = async (silent = false) => {
    try {
      if (comments.length === 0 && !silent) {
        setLoading(true)
      } else {
        setRefreshing(true)
      }
      setError(null)

      const serverComments = await fetchFeedbackComments()
      setIsCachedMode(false)

      // Retrieve local cache to check for any items the server might be missing (e.g. Render container wipe)
      const cachedList: FeedbackComment[] = (() => {
        try {
          const raw = localStorage.getItem(FEEDBACK_CACHE_KEY)
          return raw ? JSON.parse(raw) : []
        } catch {
          return []
        }
      })()

      const serverIds = new Set(serverComments.map((c) => c.id))
      const unsyncedFromLocal = cachedList.filter((c) => !serverIds.has(c.id))

      let consolidated = serverComments
      if (unsyncedFromLocal.length > 0) {
        try {
          // Sync missing records back to server so Render container saves them
          consolidated = await syncFeedbackComments(cachedList)
        } catch (syncErr) {
          console.warn('Sync attempt failed, merging locally in client:', syncErr)
          const merged = [...serverComments]
          for (const item of unsyncedFromLocal) {
            merged.push(item)
          }
          consolidated = merged.sort(
            (a, b) => new Date(b.created_at || 0).getTime() - new Date(a.created_at || 0).getTime()
          )
        }
      }

      updateCommentsAndCache(consolidated)
    } catch (err: any) {
      console.warn('Failed to load feedback from server, falling back to cache:', err)
      setIsCachedMode(true)
      if (comments.length > 0) {
        setError('Server is warming up. Showing cached suggestions — all comments remain safe.')
      } else {
        setError('Unable to reach the backend server. Please verify your connection or wait for the server to wake up.')
      }
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }

  useEffect(() => {
    loadComments()
  }, [])

  // Handle Submit
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!commentText.trim()) return

    const savedName = authorName.trim() || 'Anonymous Tester'
    localStorage.setItem('poothan_tester_name', savedName)
    const textToSubmit = commentText.trim()

    try {
      setSubmitting(true)
      setError(null)

      const newRecord = await submitFeedbackComment({
        author_name: savedName,
        category,
        comment: textToSubmit,
        tag: selectedTag
      })

      const updated = [newRecord, ...comments.filter((c) => c.id !== newRecord.id)]
      updateCommentsAndCache(updated)
      setCommentText('')
      setSuccessMessage('Thank you! Your feedback has been saved and is shared across all testers.')
      setTimeout(() => setSuccessMessage(null), 4500)
    } catch (err: any) {
      console.warn('Server submit failed, saving optimistically to local cache:', err)
      // Optimistic save so user work is NEVER lost
      const fallbackRecord: FeedbackComment = {
        id: 'local_' + Math.random().toString(36).substring(2, 10),
        created_at: new Date().toISOString(),
        author_name: savedName,
        category,
        comment: textToSubmit,
        status: 'pending',
        tag: selectedTag
      }
      const updated = [fallbackRecord, ...comments]
      updateCommentsAndCache(updated)
      setCommentText('')
      setSuccessMessage('Feedback saved locally! It will automatically sync to the server once online.')
      setTimeout(() => setSuccessMessage(null), 5000)
    } finally {
      setSubmitting(false)
    }
  }

  // Request Status Change (Prompts for Admin Passcode)
  const requestStatusChange = (commentId: string, newStatus: FeedbackStatus) => {
    const current = comments.find((c) => c.id === commentId)
    if (current && current.status === newStatus) return

    setPendingAction({ type: 'status', commentId, newStatus })
    setAdminCodeInput('')
    setAdminError(null)
    setAdminModalOpen(true)
  }

  // Request Delete (Prompts for Admin Passcode)
  const requestDelete = (commentId: string) => {
    setPendingAction({ type: 'delete', commentId })
    setAdminCodeInput('')
    setAdminError(null)
    setAdminModalOpen(true)
  }

  // Authorize Admin Action
  const handleAdminConfirm = async (e?: React.FormEvent) => {
    if (e) e.preventDefault()
    if (!pendingAction) return

    const enteredCode = adminCodeInput.trim()
    if (!enteredCode) {
      setAdminError('Please enter the admin passcode.')
      return
    }

    try {
      setVerifyingAdmin(true)
      setAdminError(null)

      if (pendingAction.type === 'status') {
        const updated = await updateCommentStatus(
          pendingAction.commentId,
          pendingAction.newStatus,
          enteredCode
        )
        const updatedList = comments.map((c) => (c.id === pendingAction.commentId ? updated : c))
        updateCommentsAndCache(updatedList)
        setSuccessMessage(`Status updated to "${pendingAction.newStatus}".`)
        setTimeout(() => setSuccessMessage(null), 3500)
      } else if (pendingAction.type === 'delete') {
        await deleteFeedbackComment(pendingAction.commentId, enteredCode)
        const updatedList = comments.filter((c) => c.id !== pendingAction.commentId)
        updateCommentsAndCache(updatedList)
        setSuccessMessage('Suggestion removed successfully.')
        setTimeout(() => setSuccessMessage(null), 3500)
      }

      setAdminModalOpen(false)
      setPendingAction(null)
      setAdminCodeInput('')
    } catch (err: any) {
      console.error('Admin verification error:', err)
      const detail = err?.response?.data?.detail || 'Incorrect admin passcode. Access denied.'
      setAdminError(detail)
    } finally {
      setVerifyingAdmin(false)
    }
  }

  // Filter calculations with defensive fallbacks
  const pendingCount = comments.filter((c) => (c.status || '').toLowerCase() === 'pending').length
  const readCount = comments.filter((c) => (c.status || '').toLowerCase() === 'read').length
  const resolvedCount = comments.filter((c) => (c.status || '').toLowerCase() === 'resolved').length

  const filteredComments = comments.filter((item) => {
    const itemStatus = (item.status || 'pending').toLowerCase()
    const matchesTab = activeTab === 'all' || itemStatus === activeTab
    const q = searchQuery.toLowerCase()
    const matchesSearch =
      (item.comment || '').toLowerCase().includes(q) ||
      (item.author_name || '').toLowerCase().includes(q) ||
      (item.category || '').toLowerCase().includes(q)
    return matchesTab && matchesSearch
  })

  const formatDate = (isoString?: string) => {
    if (!isoString) return 'Recently'
    const date = new Date(isoString)
    if (isNaN(date.getTime())) return 'Recently'
    return date.toLocaleDateString(undefined, {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-[#DDE4DB] dark:border-[#1F3325]">
        <div>
          <div className="flex items-center gap-2 mb-1.5 flex-wrap">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-[#D8F9D6] dark:bg-[#143322] text-[#0E281A] dark:text-[#34D399] border border-[#BDE7BB] dark:border-[#1C3E2A]">
              <MessageCircle className="w-3 h-3 text-[#267849] dark:text-[#34D399]" />
              Shared Community Hub
            </span>
            <span className="inline-flex items-center gap-1 text-xs text-[#657168] dark:text-[#9BB1A1]">
              {isCachedMode ? (
                <>
                  <WifiOff className="w-3 h-3 text-amber-500" />
                  Cached Mode (Auto-reconnecting)
                </>
              ) : (
                <>
                  <Wifi className="w-3 h-3 text-emerald-500" />
                  Synchronized Across All Devices
                </>
              )}
            </span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-[#10251A] dark:text-white">
            Tester Suggestions & Comments
          </h1>
          <p className="text-sm text-[#657168] dark:text-[#9BB1A1] mt-1 max-w-2xl">
            Leave suggestions, report observations (like banana sugar spots vs rot), and collaborate with testers. 
            All comments are preserved in persistent cloud storage and shared across all devices.
          </p>
        </div>

        {/* Sync / Refresh Button */}
        <div className="flex items-center gap-3">
          <button
            onClick={() => loadComments(true)}
            disabled={refreshing || loading}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-semibold bg-[#FFFFFF] dark:bg-[#121D16] border border-[#DDE4DB] dark:border-[#1F3325] text-[#10251A] dark:text-[#D8F9D6] hover:bg-[#EEF2EC] dark:hover:bg-[#16241B] transition-all shadow-sm active:scale-95 cursor-pointer disabled:opacity-50"
            title="Refresh comments and synchronize local cache with server"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? 'animate-spin text-[#267849]' : ''}`} />
            <span>{refreshing ? 'Syncing...' : 'Sync Feed'}</span>
          </button>
        </div>
      </div>

      {/* Stats Summary Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 sm:gap-4">
        <div
          onClick={() => {
            setActiveTab('all')
            setSearchQuery('')
          }}
          className={`p-4 rounded-xl border transition-all cursor-pointer ${
            activeTab === 'all'
              ? 'bg-[#123D25] text-white border-transparent shadow-md'
              : 'bg-[#FFFFFF] dark:bg-[#121D16] border-[#DDE4DB] dark:border-[#1F3325] shadow-sm hover:border-[#267849]'
          }`}
        >
          <span className={`text-[11px] font-bold uppercase tracking-wider ${
            activeTab === 'all' ? 'text-[#D8F9D6]' : 'text-[#657168] dark:text-[#9BB1A1]'
          }`}>
            Total Suggestions
          </span>
          <div className={`text-2xl font-black mt-1 ${
            activeTab === 'all' ? 'text-white' : 'text-[#10251A] dark:text-white'
          }`}>
            {comments.length}
          </div>
        </div>

        <div
          onClick={() => {
            setActiveTab('pending')
            setSearchQuery('')
          }}
          className={`p-4 rounded-xl border transition-all cursor-pointer ${
            activeTab === 'pending'
              ? 'bg-amber-600 text-white border-transparent shadow-md'
              : 'bg-[#FFFFFF] dark:bg-[#121D16] border-amber-200 dark:border-amber-900/40 shadow-sm hover:border-amber-400 bg-gradient-to-br from-transparent to-amber-50/30 dark:to-amber-950/10'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className={`text-[11px] font-bold uppercase tracking-wider ${
              activeTab === 'pending' ? 'text-amber-100' : 'text-amber-700 dark:text-amber-400'
            }`}>
              Pending Review
            </span>
            <Clock className={`w-3.5 h-3.5 ${activeTab === 'pending' ? 'text-white' : 'text-amber-500'}`} />
          </div>
          <div className={`text-2xl font-black mt-1 ${
            activeTab === 'pending' ? 'text-white' : 'text-amber-700 dark:text-amber-300'
          }`}>
            {pendingCount}
          </div>
        </div>

        <div
          onClick={() => {
            setActiveTab('read')
            setSearchQuery('')
          }}
          className={`p-4 rounded-xl border transition-all cursor-pointer ${
            activeTab === 'read'
              ? 'bg-blue-600 text-white border-transparent shadow-md'
              : 'bg-[#FFFFFF] dark:bg-[#121D16] border-blue-200 dark:border-blue-900/40 shadow-sm hover:border-blue-400 bg-gradient-to-br from-transparent to-blue-50/30 dark:to-blue-950/10'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className={`text-[11px] font-bold uppercase tracking-wider ${
              activeTab === 'read' ? 'text-blue-100' : 'text-blue-700 dark:text-blue-400'
            }`}>
              Marked As Read
            </span>
            <Eye className={`w-3.5 h-3.5 ${activeTab === 'read' ? 'text-white' : 'text-blue-500'}`} />
          </div>
          <div className={`text-2xl font-black mt-1 ${
            activeTab === 'read' ? 'text-white' : 'text-blue-700 dark:text-blue-300'
          }`}>
            {readCount}
          </div>
        </div>

        <div
          onClick={() => {
            setActiveTab('resolved')
            setSearchQuery('')
          }}
          className={`p-4 rounded-xl border transition-all cursor-pointer ${
            activeTab === 'resolved'
              ? 'bg-emerald-600 text-white border-transparent shadow-md'
              : 'bg-[#FFFFFF] dark:bg-[#121D16] border-emerald-200 dark:border-emerald-900/40 shadow-sm hover:border-emerald-400 bg-gradient-to-br from-transparent to-emerald-50/30 dark:to-emerald-950/10'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className={`text-[11px] font-bold uppercase tracking-wider ${
              activeTab === 'resolved' ? 'text-emerald-100' : 'text-emerald-700 dark:text-emerald-400'
            }`}>
              Implemented
            </span>
            <CheckCircle2 className={`w-3.5 h-3.5 ${activeTab === 'resolved' ? 'text-white' : 'text-emerald-500'}`} />
          </div>
          <div className={`text-2xl font-black mt-1 ${
            activeTab === 'resolved' ? 'text-white' : 'text-emerald-700 dark:text-emerald-300'
          }`}>
            {resolvedCount}
          </div>
        </div>
      </div>

      {/* Submit Comment Card */}
      <div id="tour-feedback-form" className="bg-[#FFFFFF] dark:bg-[#121D16] rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] shadow-sm overflow-hidden transition-all">
        <div className="p-4 sm:p-6 bg-gradient-to-r from-[#F7FAF7] dark:from-[#0E1A12] to-transparent border-b border-[#DDE4DB] dark:border-[#1F3325] flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-[#D8F9D6] dark:bg-[#143322] flex items-center justify-center text-[#123D25] dark:text-[#34D399]">
              <MessageSquarePlus className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-base font-bold text-[#10251A] dark:text-white">Write a Comment or Suggestion</h2>
              <p className="text-xs text-[#657168] dark:text-[#9BB1A1]">Every tester sharing this backend will see your message</p>
            </div>
          </div>
          <span className="hidden sm:inline-block text-[11px] text-[#267849] dark:text-[#34D399] font-medium bg-[#EEF2EC] dark:bg-[#14261B] px-2.5 py-1 rounded-full border border-[#DDE4DB] dark:border-[#1F3325]">
            Instant Dual-Layer Sync
          </span>
        </div>

        <form onSubmit={handleSubmit} className="p-4 sm:p-6 space-y-4">
          {error && (
            <div className="p-3 rounded-lg bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-xs text-amber-800 dark:text-amber-300 flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0 text-amber-600 dark:text-amber-400" />
              <span>{error}</span>
            </div>
          )}

          {successMessage && (
            <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-xs text-emerald-700 dark:text-emerald-300 flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
              <span>{successMessage}</span>
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {/* Author Name */}
            <div>
              <label className="block text-xs font-semibold text-[#10251A] dark:text-[#D8F9D6] mb-1.5">
                Your Name / Tester Alias
              </label>
              <input
                type="text"
                value={authorName}
                onChange={(e) => setAuthorName(e.target.value)}
                placeholder=""
                className="w-full px-3.5 py-2 rounded-lg text-xs bg-[#F7F8F4] dark:bg-[#0E1A12] border border-[#DDE4DB] dark:border-[#1F3325] text-[#10251A] dark:text-white focus:outline-none focus:ring-2 focus:ring-[#267849] transition-all"
                maxLength={60}
              />
            </div>

            {/* Category Dropdown */}
            <div>
              <label className="block text-xs font-semibold text-[#10251A] dark:text-[#D8F9D6] mb-1.5">
                Category
              </label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full px-3.5 py-2 rounded-lg text-xs bg-[#F7F8F4] dark:bg-[#0E1A12] border border-[#DDE4DB] dark:border-[#1F3325] text-[#10251A] dark:text-white focus:outline-none focus:ring-2 focus:ring-[#267849] transition-all"
              >
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>
          </div>

          {/* Type / Tag Chips */}
          <div>
            <label className="block text-xs font-semibold text-[#10251A] dark:text-[#D8F9D6] mb-1.5">
              Feedback Type
            </label>
            <div className="flex flex-wrap gap-2">
              {TAG_OPTIONS.map((tag) => {
                const Icon = tag.icon
                const isSelected = selectedTag === tag.label
                return (
                  <button
                    type="button"
                    key={tag.label}
                    onClick={() => setSelectedTag(tag.label)}
                    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border transition-all cursor-pointer ${
                      isSelected
                        ? 'bg-[#123D25] dark:bg-[#267849] text-white border-transparent shadow-sm scale-102'
                        : `${tag.color} hover:opacity-90`
                    }`}
                  >
                    <Icon className="w-3.5 h-3.5" />
                    <span>{tag.label}</span>
                  </button>
                )
              })}
            </div>
          </div>

          {/* Comment Body */}
          <div>
            <label className="block text-xs font-semibold text-[#10251A] dark:text-[#D8F9D6] mb-1.5">
              Your Comment / Suggestion <span className="text-red-500">*</span>
            </label>
            <textarea
              required
              rows={4}
              value={commentText}
              onChange={(e) => setCommentText(e.target.value)}
              placeholder="Describe your testing feedback. For instance: observations on fruit detections, shelf life predictions, or ideas for improvement."
              className="w-full p-3.5 rounded-xl text-xs sm:text-sm bg-[#F7F8F4] dark:bg-[#0E1A12] border border-[#DDE4DB] dark:border-[#1F3325] text-[#10251A] dark:text-white focus:outline-none focus:ring-2 focus:ring-[#267849] transition-all resize-y"
              maxLength={2000}
            />
            <div className="flex items-center justify-between text-[11px] text-[#657168] dark:text-[#9BB1A1] mt-1">
              <span>Status starts as <strong className="text-amber-600 dark:text-amber-400">Pending</strong> until reviewed.</span>
              <span>{commentText.length} / 2000</span>
            </div>
          </div>

          {/* Submit Action */}
          <div className="flex justify-end pt-2">
            <button
              type="submit"
              disabled={submitting || !commentText.trim()}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-xs sm:text-sm font-bold bg-[#123D25] dark:bg-[#267849] hover:bg-[#1C5634] dark:hover:bg-[#318C58] text-white transition-all shadow-md active:scale-95 disabled:opacity-50 cursor-pointer"
            >
              {submitting ? (
                <RefreshCw className="w-4 h-4 animate-spin" />
              ) : (
                <Send className="w-4 h-4" />
              )}
              <span>{submitting ? 'Saving Suggestion...' : 'Post Suggestion'}</span>
            </button>
          </div>
        </form>
      </div>

      {/* Comments List Section */}
      <div className="space-y-4">
        {/* Filter Controls Bar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-[#FFFFFF] dark:bg-[#121D16] p-3 rounded-xl border border-[#DDE4DB] dark:border-[#1F3325] shadow-sm">
          {/* Tabs */}
          <div className="flex items-center gap-1.5 overflow-x-auto pb-1 sm:pb-0">
            <button
              onClick={() => setActiveTab('all')}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all shrink-0 cursor-pointer ${
                activeTab === 'all'
                  ? 'bg-[#123D25] dark:bg-[#267849] text-white shadow-sm'
                  : 'text-[#657168] dark:text-[#9BB1A1] hover:bg-[#EEF2EC] dark:hover:bg-[#16241B]'
              }`}
            >
              All ({comments.length})
            </button>

            <button
              onClick={() => setActiveTab('pending')}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all shrink-0 cursor-pointer ${
                activeTab === 'pending'
                  ? 'bg-amber-600 text-white shadow-sm'
                  : 'text-amber-700 dark:text-amber-400 hover:bg-amber-50 dark:hover:bg-amber-950/30'
              }`}
            >
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400" />
              Pending ({pendingCount})
            </button>

            <button
              onClick={() => setActiveTab('read')}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all shrink-0 cursor-pointer ${
                activeTab === 'read'
                  ? 'bg-blue-600 text-white shadow-sm'
                  : 'text-blue-700 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-950/30'
              }`}
            >
              <span className="w-1.5 h-1.5 rounded-full bg-blue-400" />
              Read ({readCount})
            </button>

            <button
              onClick={() => setActiveTab('resolved')}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all shrink-0 cursor-pointer ${
                activeTab === 'resolved'
                  ? 'bg-emerald-600 text-white shadow-sm'
                  : 'text-emerald-700 dark:text-emerald-400 hover:bg-emerald-50 dark:hover:bg-emerald-950/30'
              }`}
            >
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
              Resolved ({resolvedCount})
            </button>
          </div>

          {/* Search Box */}
          <div className="relative min-w-[200px]">
            <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-[#8D9B91]" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search comments..."
              className="w-full pl-8 pr-3 py-1.5 rounded-lg text-xs bg-[#F7F8F4] dark:bg-[#0E1A12] border border-[#DDE4DB] dark:border-[#1F3325] text-[#10251A] dark:text-white focus:outline-none focus:ring-1 focus:ring-[#267849]"
            />
          </div>
        </div>

        {/* Comment Cards Stream */}
        {loading ? (
          <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-12 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] flex flex-col items-center justify-center gap-3 text-center">
            <RefreshCw className="w-6 h-6 animate-spin text-[#267849]" />
            <p className="text-xs text-[#657168] dark:text-[#9BB1A1]">Loading suggestions from database...</p>
          </div>
        ) : filteredComments.length === 0 ? (
          <div className="bg-[#FFFFFF] dark:bg-[#121D16] p-12 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] flex flex-col items-center justify-center gap-3 text-center">
            <div className="w-12 h-12 rounded-full bg-[#D8F9D6] dark:bg-[#143322] flex items-center justify-center text-[#123D25] dark:text-[#34D399]">
              <MessageCircle className="w-6 h-6" />
            </div>
            <h3 className="text-sm font-bold text-[#10251A] dark:text-white">
              {searchQuery
                ? 'No matching suggestions found'
                : activeTab !== 'all'
                ? `No suggestions in "${activeTab.toUpperCase()}" section`
                : 'No comments in this section yet'}
            </h3>
            <p className="text-xs text-[#657168] dark:text-[#9BB1A1] max-w-sm">
              {searchQuery
                ? 'Try adjusting your search query or switching to the "All" tab.'
                : activeTab !== 'all' && comments.length > 0
                ? `You have ${comments.length} total suggestion${comments.length === 1 ? '' : 's'} across other sections.`
                : 'Be the first tester to drop a thought or suggestion in the box above!'}
            </p>
            {activeTab !== 'all' && comments.length > 0 && (
              <button
                type="button"
                onClick={() => {
                  setActiveTab('all')
                  setSearchQuery('')
                }}
                className="mt-2 inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-bold bg-[#123D25] dark:bg-[#267849] hover:bg-[#1C5634] text-white shadow-sm transition-all cursor-pointer"
              >
                <span>View All Suggestions ({comments.length})</span>
              </button>
            )}
          </div>
        ) : (
          <div className="space-y-3.5">
            {filteredComments.map((item) => {
              const currentStatus = (item.status || 'pending').toLowerCase()
              const statusConfig = {
                pending: {
                  label: 'Pending Review',
                  badge: 'bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300 border-amber-300 dark:border-amber-800',
                  icon: Clock
                },
                read: {
                  label: 'Read / In Review',
                  badge: 'bg-blue-100 dark:bg-blue-950/60 text-blue-800 dark:text-blue-300 border-blue-300 dark:border-blue-800',
                  icon: Eye
                },
                resolved: {
                  label: 'Implemented',
                  badge: 'bg-emerald-100 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-300 border-emerald-300 dark:border-emerald-800',
                  icon: CheckCircle2
                }
              }[currentStatus] || {
                label: item.status || 'Pending',
                badge: 'bg-gray-100 text-gray-700',
                icon: Clock
              }

              const StatusIcon = statusConfig.icon
              const author = item.author_name || 'Anonymous Tester'

              return (
                <div
                  key={item.id}
                  className="bg-[#FFFFFF] dark:bg-[#121D16] p-4 sm:p-5 rounded-2xl border border-[#DDE4DB] dark:border-[#1F3325] shadow-sm hover:shadow-md transition-all flex flex-col gap-3 group"
                >
                  {/* Top Row: Author, Date, Status Badge, Quick Status Changer */}
                  <div className="flex flex-wrap items-center justify-between gap-2.5">
                    <div className="flex items-center gap-2.5">
                      {/* Avatar initial */}
                      <div className="w-8 h-8 rounded-full bg-[#123D25] dark:bg-[#267849] text-white flex items-center justify-center text-xs font-bold shrink-0">
                        {author.charAt(0).toUpperCase()}
                      </div>
                      <div className="flex flex-col">
                        <span className="text-xs font-bold text-[#10251A] dark:text-white">
                          {author}
                        </span>
                        <span className="text-[10px] text-[#657168] dark:text-[#9BB1A1]">
                          {formatDate(item.created_at)}
                        </span>
                      </div>
                    </div>

                    {/* Status & Action Controls */}
                    <div className="flex items-center gap-2">
                      {/* Current Status Pill */}
                      <div
                        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-bold border shadow-xs ${statusConfig.badge}`}
                      >
                        <StatusIcon className="w-3.5 h-3.5" />
                        <span>{statusConfig.label}</span>
                      </div>

                      {/* Admin-Protected Status Changer */}
                      <div className="inline-flex rounded-lg border border-[#DDE4DB] dark:border-[#1F3325] p-0.5 bg-[#F7F8F4] dark:bg-[#0E1A12]">
                        <button
                          onClick={() => requestStatusChange(item.id, 'pending')}
                          className={`px-2 py-1 rounded text-[10px] font-semibold transition-all cursor-pointer ${
                            currentStatus === 'pending'
                              ? 'bg-amber-600 text-white shadow-xs'
                              : 'text-[#657168] dark:text-[#9BB1A1] hover:text-[#10251A] dark:hover:text-white'
                          }`}
                          title="Requires Admin Passcode"
                        >
                          Pending
                        </button>
                        <button
                          onClick={() => requestStatusChange(item.id, 'read')}
                          className={`px-2 py-1 rounded text-[10px] font-semibold transition-all cursor-pointer ${
                            currentStatus === 'read'
                              ? 'bg-blue-600 text-white shadow-xs'
                              : 'text-[#657168] dark:text-[#9BB1A1] hover:text-[#10251A] dark:hover:text-white'
                          }`}
                          title="Requires Admin Passcode"
                        >
                          Read
                        </button>
                        <button
                          onClick={() => requestStatusChange(item.id, 'resolved')}
                          className={`px-2 py-1 rounded text-[10px] font-semibold transition-all cursor-pointer ${
                            currentStatus === 'resolved'
                              ? 'bg-emerald-600 text-white shadow-xs'
                              : 'text-[#657168] dark:text-[#9BB1A1] hover:text-[#10251A] dark:hover:text-white'
                          }`}
                          title="Requires Admin Passcode"
                        >
                          Resolved
                        </button>
                      </div>

                      {/* Admin-Protected Delete Action */}
                      <button
                        onClick={() => requestDelete(item.id)}
                        className="p-1.5 text-[#8D9B91] hover:text-red-600 dark:hover:text-red-400 rounded-lg hover:bg-red-50 dark:hover:bg-red-950/30 transition-colors cursor-pointer"
                        title="Delete suggestion (Admin Only)"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>

                  {/* Category & Tags */}
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="inline-flex items-center gap-1 text-[11px] font-medium text-[#267849] dark:text-[#34D399] bg-[#EEF2EC] dark:bg-[#14261B] px-2.5 py-0.5 rounded-md border border-[#DDE4DB] dark:border-[#1F3325]">
                      <Tag className="w-3 h-3" />
                      {item.category || 'General'}
                    </span>
                    {item.tag && (
                      <span className="text-[11px] font-semibold px-2 py-0.5 rounded-md bg-[#F4FAF5] dark:bg-[#07130B] border border-[#DDE4DB] dark:border-[#1F3325] text-[#10251A] dark:text-white">
                        {item.tag}
                      </span>
                    )}
                  </div>

                  {/* Comment Body */}
                  <div className="text-xs sm:text-sm text-[#10251A] dark:text-[#E8F3EB] whitespace-pre-wrap leading-relaxed bg-[#F7F8F4]/50 dark:bg-[#0E1A12]/50 p-3.5 rounded-xl border border-[#DDE4DB]/60 dark:border-[#1F3325]/60 font-sans">
                    {item.comment}
                  </div>

                  {/* Admin Notes / Review Note (if present) */}
                  {item.admin_notes && (
                    <div className="text-xs text-[#123D25] dark:text-[#34D399] bg-[#D8F9D6]/30 dark:bg-[#143322]/40 p-2.5 rounded-lg border border-[#BDE7BB]/60 dark:border-[#1C3E2A] flex items-start gap-2">
                      <Check className="w-3.5 h-3.5 shrink-0 mt-0.5 text-[#267849]" />
                      <div>
                        <strong className="font-semibold">Reviewer Note:</strong> {item.admin_notes}
                      </div>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        )}
      </div>

      {/* Admin Passcode Authorization Modal */}
      {adminModalOpen && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4 animate-fade-in">
          <div className="bg-[#FFFFFF] dark:bg-[#121D16] border border-[#DDE4DB] dark:border-[#1F3325] rounded-2xl shadow-2xl max-w-md w-full p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-9 h-9 rounded-xl bg-amber-100 dark:bg-amber-950/60 text-amber-700 dark:text-amber-400 flex items-center justify-center">
                  <Lock className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-[#10251A] dark:text-white">Admin Authorization Required</h3>
                  <p className="text-[11px] text-[#657168] dark:text-[#9BB1A1]">Enter passcode to change review status</p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => {
                  setAdminModalOpen(false)
                  setPendingAction(null)
                  setAdminCodeInput('')
                  setAdminError(null)
                }}
                className="p-1 rounded-lg text-[#657168] hover:text-[#10251A] dark:hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-xs text-[#657168] dark:text-[#9BB1A1] leading-relaxed">
              Modifying suggestion review status requires your private administrator code:
            </p>

            {pendingAction && (
              <div className="p-2.5 rounded-lg bg-[#F7F8F4] dark:bg-[#0E1A12] border border-[#DDE4DB] dark:border-[#1F3325] text-xs">
                {pendingAction.type === 'status' ? (
                  <span className="text-[#10251A] dark:text-white">
                    Action: Changing status to <strong className="capitalize text-[#267849] dark:text-[#34D399]">{pendingAction.newStatus}</strong>
                  </span>
                ) : (
                  <span className="text-red-600 dark:text-red-400 font-semibold">
                    Action: Permanently delete suggestion
                  </span>
                )}
              </div>
            )}

            {adminError && (
              <div className="p-3 rounded-lg bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-xs text-red-700 dark:text-red-300 flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{adminError}</span>
              </div>
            )}

            <form onSubmit={handleAdminConfirm} className="space-y-4">
              <div className="relative">
                <input
                  type={showAdminCode ? 'text' : 'password'}
                  autoFocus
                  value={adminCodeInput}
                  onChange={(e) => setAdminCodeInput(e.target.value)}
                  placeholder="Enter admin passcode"
                  className="w-full pl-3.5 pr-10 py-2.5 rounded-xl text-sm bg-[#F7F8F4] dark:bg-[#0E1A12] border border-[#DDE4DB] dark:border-[#1F3325] text-[#10251A] dark:text-white tracking-widest font-mono focus:outline-none focus:ring-2 focus:ring-[#267849]"
                />
                <button
                  type="button"
                  onClick={() => setShowAdminCode(!showAdminCode)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-[#8D9B91] hover:text-[#10251A] dark:hover:text-white p-1"
                >
                  {showAdminCode ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>

              <div className="flex items-center justify-end gap-2.5 pt-2">
                <button
                  type="button"
                  onClick={() => {
                    setAdminModalOpen(false)
                    setPendingAction(null)
                    setAdminCodeInput('')
                    setAdminError(null)
                  }}
                  className="px-3.5 py-2 rounded-lg text-xs font-semibold text-[#657168] dark:text-[#9BB1A1] hover:bg-[#EEF2EC] dark:hover:bg-[#16241B]"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={verifyingAdmin || !adminCodeInput.trim()}
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-bold bg-[#123D25] dark:bg-[#267849] hover:bg-[#1C5634] dark:hover:bg-[#318C58] text-white shadow-sm disabled:opacity-50 cursor-pointer"
                >
                  {verifyingAdmin && <RefreshCw className="w-3.5 h-3.5 animate-spin" />}
                  <span>Authorize & Update</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
