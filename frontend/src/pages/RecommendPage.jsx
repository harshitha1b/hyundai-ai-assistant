import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Compass, FileText, Loader2, Sparkles, UploadCloud } from 'lucide-react'
import CitationList from '../components/CitationList'
import MarkdownRenderer from '../components/MarkdownRenderer'
import { getErrorMessage } from '../services/api'
import { chatService } from '../services/chatService'
import { documentService } from '../services/documentService'

export default function RecommendPage() {
  const [models, setModels] = useState([])
  const [loadingModels, setLoadingModels] = useState(true)

  const [form, setForm] = useState({
    budget: '₹12L – ₹18L (or moderate/value-oriented)',
    family_size: 'Family of 5',
    daily_usage: 'Mostly city commuting with occasional highway trips',
    fuel_type: 'Petrol or Diesel',
    performance_priority: 'Smooth city drivability and reliable highway overtaking',
    safety_priority: '6 airbags, ESC, and ADAS if available',
    technology_preferences: 'Touchscreen infotainment, Apple CarPlay/Android Auto, connected car features',
    additional_notes: '',
  })

  const [submitting, setSubmitting] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    documentService
      .getIndexedModels()
      .then((list) => setModels(list))
      .catch((err) =>
        setError(getErrorMessage(err, 'Failed to load indexed Hyundai brochures.'))
      )
      .finally(() => setLoadingModels(false))
  }, [])

  const updateField = (key, value) => {
    setForm((prev) => ({ ...prev, [key]: value }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      const response = await chatService.recommendVehicles({
        ...form,
        additional_notes: form.additional_notes.trim() || null,
      })
      setResult(response)
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to generate vehicle recommendation.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#002C5F]">
          Hyundai Car Recommendations
        </h1>
        <p className="text-sm text-slate-600">
          Share your budget, family size, driving pattern, and priorities to
          receive a recommendation grounded strictly in your uploaded Hyundai
          brochures.
        </p>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-sm text-rose-700">
          {error}
        </div>
      )}

      {loadingModels ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center text-sm text-slate-500">
          Checking uploaded Hyundai brochures...
        </div>
      ) : models.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center space-y-3">
          <FileText className="w-10 h-10 text-slate-300 mx-auto" />
          <h2 className="text-base font-bold text-[#002C5F]">
            Upload Hyundai Brochures First
          </h2>
          <p className="text-sm text-slate-500 max-w-md mx-auto">
            Upload at least one Hyundai PDF brochure (such as Alcazar, Creta,
            i20, or Aura) so the consultant can match vehicles against your
            requirements.
          </p>
          <Link
            to="/documents"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#002C5F] text-white text-sm font-semibold"
          >
            <UploadCloud className="w-4 h-4" />
            Upload Brochures
          </Link>
        </div>
      ) : (
        <form
          onSubmit={handleSubmit}
          className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 sm:p-6 space-y-5"
        >
          <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
            <div className="flex items-center gap-2 text-sm font-bold text-[#002C5F]">
              <Compass className="w-4 h-4 text-[#00AAD2]" />
              Customer Requirements Profile
            </div>
            <span className="text-xs text-slate-500">
              Evaluating {models.length} indexed model{models.length === 1 ? '' : 's'}:{' '}
              {models.join(', ')}
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
                Budget Range
              </label>
              <input
                type="text"
                required
                value={form.budget}
                onChange={(e) => updateField('budget', e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-[#00AAD2]"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
                Family Size & Seating Needs
              </label>
              <input
                type="text"
                required
                value={form.family_size}
                onChange={(e) => updateField('family_size', e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-[#00AAD2]"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
                Daily Usage (City / Highway)
              </label>
              <input
                type="text"
                required
                value={form.daily_usage}
                onChange={(e) => updateField('daily_usage', e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-[#00AAD2]"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
                Preferred Fuel Type
              </label>
              <input
                type="text"
                required
                value={form.fuel_type}
                onChange={(e) => updateField('fuel_type', e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-[#00AAD2]"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
                Performance Requirements
              </label>
              <input
                type="text"
                required
                value={form.performance_priority}
                onChange={(e) =>
                  updateField('performance_priority', e.target.value)
                }
                className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-[#00AAD2]"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
                Safety Requirements
              </label>
              <input
                type="text"
                required
                value={form.safety_priority}
                onChange={(e) => updateField('safety_priority', e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-[#00AAD2]"
              />
            </div>

            <div className="md:col-span-2">
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
                Technology & Comfort Preferences
              </label>
              <input
                type="text"
                required
                value={form.technology_preferences}
                onChange={(e) =>
                  updateField('technology_preferences', e.target.value)
                }
                className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-[#00AAD2]"
              />
            </div>

            <div className="md:col-span-2">
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
                Additional Notes (Optional)
              </label>
              <textarea
                rows={2}
                value={form.additional_notes}
                onChange={(e) => updateField('additional_notes', e.target.value)}
                placeholder="e.g., Need large boot space for weekend luggage, prefer automatic transmission..."
                className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-[#00AAD2]"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#002C5F] hover:bg-[#00214a] disabled:opacity-50 text-white text-sm font-semibold transition-colors"
          >
            {submitting ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Analyzing Brochures...
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4 text-[#00AAD2]" />
                Get Grounded Recommendation
              </>
            )}
          </button>
        </form>
      )}

      {result && (
        <section className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 sm:p-6">
          <div className="mb-4 pb-3 border-b border-slate-200">
            <h2 className="text-base font-bold text-[#002C5F]">
              Consultant Recommendation
            </h2>
          </div>
          <MarkdownRenderer content={result.answer} />
          <CitationList sources={result.sources} />
        </section>
      )}
    </div>
  )
}
