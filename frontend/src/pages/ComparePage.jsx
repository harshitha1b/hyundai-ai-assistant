import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Check,
  FileText,
  GitCompareArrows,
  Loader2,
  UploadCloud,
} from 'lucide-react'
import CitationList from '../components/CitationList'
import MarkdownRenderer from '../components/MarkdownRenderer'
import { getErrorMessage } from '../services/api'
import { chatService } from '../services/chatService'
import { documentService } from '../services/documentService'

const FOCUS_AREAS = [
  'Engine specifications',
  'Transmission',
  'Performance',
  'Safety',
  'Comfort',
  'Interior',
  'Infotainment',
  'Technology',
  'Dimensions',
]

export default function ComparePage() {
  const [models, setModels] = useState([])
  const [selectedModels, setSelectedModels] = useState([])
  const [selectedFocus, setSelectedFocus] = useState(FOCUS_AREAS)
  const [loadingModels, setLoadingModels] = useState(true)
  const [comparing, setComparing] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    documentService
      .getIndexedModels()
      .then((list) => {
        setModels(list)
        if (list.length >= 2) {
          setSelectedModels(list.slice(0, 2))
        }
      })
      .catch((err) =>
        setError(getErrorMessage(err, 'Failed to load indexed vehicle models.'))
      )
      .finally(() => setLoadingModels(false))
  }, [])

  const toggleModel = (model) => {
    setSelectedModels((prev) => {
      if (prev.includes(model)) {
        return prev.filter((item) => item !== model)
      }
      if (prev.length >= 4) return prev
      return [...prev, model]
    })
  }

  const toggleFocus = (area) => {
    setSelectedFocus((prev) =>
      prev.includes(area) ? prev.filter((a) => a !== area) : [...prev, area]
    )
  }

  const handleCompare = async () => {
    if (selectedModels.length < 2) return
    setComparing(true)
    setError('')
    try {
      const response = await chatService.compareVehicles({
        vehicleModels: selectedModels,
        focusAreas: selectedFocus.length > 0 ? selectedFocus : null,
      })
      setResult(response)
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to generate comparison.'))
    } finally {
      setComparing(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#002C5F]">
          Hyundai Vehicle Comparison
        </h1>
        <p className="text-sm text-slate-600">
          Select two or more indexed Hyundai brochures to generate a structured,
          citation-backed specification comparison.
        </p>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-sm text-rose-700">
          {error}
        </div>
      )}

      {loadingModels ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center text-sm text-slate-500">
          Loading indexed Hyundai models...
        </div>
      ) : models.length < 2 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center space-y-3">
          <FileText className="w-10 h-10 text-slate-300 mx-auto" />
          <h2 className="text-base font-bold text-[#002C5F]">
            At Least Two Indexed Brochures Required
          </h2>
          <p className="text-sm text-slate-500 max-w-md mx-auto">
            You currently have {models.length} completed brochure model
            {models.length === 1 ? '' : 's'}. Upload at least two Hyundai brochures
            (for example, Alcazar and Creta, or i20 and Aura) to run a grounded
            comparison.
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
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 sm:p-6 space-y-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2.5">
              1. Select Vehicles to Compare (2–4 models)
            </p>
            <div className="flex flex-wrap gap-2.5">
              {models.map((model) => {
                const selected = selectedModels.includes(model)
                return (
                  <button
                    key={model}
                    type="button"
                    onClick={() => toggleModel(model)}
                    className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-sm font-medium border transition-colors ${
                      selected
                        ? 'bg-[#002C5F] text-white border-[#002C5F]'
                        : 'bg-white text-slate-700 border-slate-300 hover:border-[#00AAD2]'
                    }`}
                  >
                    {selected && <Check className="w-4 h-4 text-[#00AAD2]" />}
                    {model}
                  </button>
                )
              })}
            </div>
          </div>

          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2.5">
              2. Comparison Categories
            </p>
            <div className="flex flex-wrap gap-2">
              {FOCUS_AREAS.map((area) => {
                const active = selectedFocus.includes(area)
                return (
                  <button
                    key={area}
                    type="button"
                    onClick={() => toggleFocus(area)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                      active
                        ? 'bg-[#E6F4FA] text-[#002C5F] border-[#00AAD2]'
                        : 'bg-slate-50 text-slate-500 border-slate-200'
                    }`}
                  >
                    {area}
                  </button>
                )
              })}
            </div>
          </div>

          <button
            type="button"
            disabled={selectedModels.length < 2 || comparing}
            onClick={handleCompare}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#002C5F] hover:bg-[#00214a] disabled:opacity-50 text-white text-sm font-semibold transition-colors"
          >
            {comparing ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Comparing Brochures...
              </>
            ) : (
              <>
                <GitCompareArrows className="w-4 h-4" />
                Compare {selectedModels.join(' vs ')}
              </>
            )}
          </button>
        </div>
      )}

      {result && (
        <section className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 sm:p-6">
          <div className="mb-4 pb-3 border-b border-slate-200 flex items-center justify-between">
            <h2 className="text-base font-bold text-[#002C5F]">
              Brochure-Grounded Comparison
            </h2>
            <span className="text-xs text-slate-500">
              {selectedModels.join(' · ')}
            </span>
          </div>
          <MarkdownRenderer content={result.answer} />
          <CitationList sources={result.sources} />
        </section>
      )}
    </div>
  )
}
