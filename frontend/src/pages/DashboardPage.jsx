import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  ArrowRight,
  CheckCircle2,
  FileText,
  GitCompareArrows,
  MessageSquare,
  Sparkles,
  UploadCloud,
} from 'lucide-react'
import StatusBadge from '../components/StatusBadge'
import { SUGGESTED_QUESTIONS } from '../constants/suggestedQuestions'
import { useAuth } from '../hooks/useAuth'
import { getErrorMessage } from '../services/api'
import { documentService } from '../services/documentService'

export default function DashboardPage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [docSummary, setDocSummary] = useState({
    documents: [],
    total_count: 0,
    completed_count: 0,
    processing_count: 0,
    failed_count: 0,
  })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    documentService
      .listDocuments()
      .then((data) => {
        if (active) setDocSummary(data)
      })
      .catch((err) => {
        if (active) setError(getErrorMessage(err, 'Failed to load dashboard metrics.'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const askSuggested = (question) => {
    navigate('/chat', { state: { initialQuestion: question } })
  }

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <section className="rounded-2xl bg-gradient-to-r from-[#002C5F] to-[#00558c] text-white p-6 sm:p-8 shadow-sm">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-[#00AAD2]">
              Hyundai Automotive Consultant
            </p>
            <h1 className="mt-1 text-2xl sm:text-3xl font-bold">
              Welcome back, {user?.name || 'Consultant'}
            </h1>
            <p className="mt-2 text-sm text-sky-100/90 max-w-2xl">
              Upload official Hyundai brochures, verify semantic indexing, and ask
              grounded questions or generate side-by-side model comparisons.
            </p>
          </div>
          <div className="flex flex-wrap gap-3 shrink-0">
            <Link
              to="/documents"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 text-white text-sm font-semibold transition-colors"
            >
              <UploadCloud className="w-4 h-4" />
              Upload Brochure
            </Link>
            <Link
              to="/chat"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#00AAD2] hover:bg-[#0096ba] text-white text-sm font-semibold shadow-sm transition-colors"
            >
              <MessageSquare className="w-4 h-4" />
              Open AI Chat
            </Link>
          </div>
        </div>
      </section>

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-sm text-rose-700">
          {error}
        </div>
      )}

      {/* Metrics Cards */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <div className="bg-white rounded-xl p-5 border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Total Brochures
            </span>
            <div className="w-9 h-9 rounded-lg bg-[#E6F4FA] text-[#002C5F] flex items-center justify-center">
              <FileText className="w-5 h-5" />
            </div>
          </div>
          <p className="mt-3 text-3xl font-bold text-[#002C5F]">
            {loading ? '—' : docSummary.total_count}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Uploaded Hyundai PDF brochures
          </p>
        </div>

        <div className="bg-white rounded-xl p-5 border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Indexed & Ready
            </span>
            <div className="w-9 h-9 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center">
              <CheckCircle2 className="w-5 h-5" />
            </div>
          </div>
          <p className="mt-3 text-3xl font-bold text-emerald-700">
            {loading ? '—' : docSummary.completed_count}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Available for RAG similarity search
          </p>
        </div>

        <div className="bg-white rounded-xl p-5 border border-slate-200 shadow-sm sm:col-span-2 lg:col-span-1">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Model Comparison
            </span>
            <div className="w-9 h-9 rounded-lg bg-sky-50 text-[#00AAD2] flex items-center justify-center">
              <GitCompareArrows className="w-5 h-5" />
            </div>
          </div>
          <p className="mt-3 text-sm font-semibold text-slate-800">
            Compare Hyundai Models
          </p>
          <Link
            to="/compare"
            className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-[#00AAD2] hover:underline"
          >
            Launch Comparison Tool <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Uploads */}
        <section className="bg-white rounded-xl border border-slate-200 shadow-sm p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-[#002C5F]">Recent Uploads</h2>
            <Link
              to="/documents"
              className="text-xs font-semibold text-[#00AAD2] hover:underline"
            >
              Manage all
            </Link>
          </div>

          {loading ? (
            <p className="text-sm text-slate-500 py-6 text-center">
              Loading brochures...
            </p>
          ) : docSummary.documents.length === 0 ? (
            <div className="text-center py-8 border border-dashed border-slate-200 rounded-xl">
              <FileText className="w-8 h-8 text-slate-300 mx-auto mb-2" />
              <p className="text-sm font-medium text-slate-600">
                No Hyundai brochures uploaded yet
              </p>
              <Link
                to="/documents"
                className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-[#00AAD2] hover:underline"
              >
                Upload your first PDF brochure <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
          ) : (
            <div className="divide-y divide-slate-100">
              {docSummary.documents.slice(0, 5).map((doc) => (
                <div
                  key={doc.id}
                  className="py-3 flex items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-slate-800 truncate">
                      {doc.document_name}
                    </p>
                    <p className="text-xs text-slate-500">
                      {doc.vehicle_model} ·{' '}
                      {new Date(doc.upload_date).toLocaleDateString()}
                    </p>
                  </div>
                  <StatusBadge status={doc.processing_status} />
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Suggested Automotive Questions */}
        <section className="bg-white rounded-xl border border-slate-200 shadow-sm p-5">
          <div className="flex items-center gap-2 mb-4">
            <Sparkles className="w-4 h-4 text-[#00AAD2]" />
            <h2 className="text-base font-bold text-[#002C5F]">
              Suggested Automotive Questions
            </h2>
          </div>

          <div className="space-y-2">
            {SUGGESTED_QUESTIONS.map((question) => (
              <button
                key={question}
                type="button"
                onClick={() => askSuggested(question)}
                className="w-full text-left px-3.5 py-2.5 rounded-lg border border-slate-200 hover:border-[#00AAD2] hover:bg-[#E6F4FA]/50 text-sm text-slate-700 flex items-center justify-between gap-3 transition-colors group"
              >
                <span>{question}</span>
                <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-[#00AAD2] shrink-0" />
              </button>
            ))}
          </div>
        </section>
      </div>
    </div>
  )
}
