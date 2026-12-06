import { useState } from 'react'
import { ChevronDown, ChevronUp, FileText } from 'lucide-react'

export default function CitationList({ sources }) {
  const [expandedIdx, setExpandedIdx] = useState(null)

  if (!sources || sources.length === 0) return null

  return (
    <div className="mt-3 pt-3 border-t border-slate-200/80">
      <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
        Brochure Sources ({sources.length})
      </p>
      <div className="flex flex-wrap gap-2">
        {sources.map((src, idx) => {
          const isOpen = expandedIdx === idx
          return (
            <div key={`${src.document_id}-${src.page_number}-${idx}`} className="w-full sm:w-auto">
              <button
                type="button"
                onClick={() => setExpandedIdx(isOpen ? null : idx)}
                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-[#E6F4FA] hover:bg-[#d3ecf7] text-[#002C5F] text-xs font-medium transition-colors border border-[#00AAD2]/30"
              >
                <FileText className="w-3.5 h-3.5 text-[#00AAD2] shrink-0" />
                <span className="truncate max-w-[180px]">{src.document_name}</span>
                <span className="text-slate-500">·</span>
                <span>Page {src.page_number}</span>
                {typeof src.similarity === 'number' && (
                  <span className="ml-1 px-1.5 py-0.5 rounded bg-white/80 text-[10px] text-slate-600">
                    {Math.round(src.similarity * 100)}%
                  </span>
                )}
                {isOpen ? (
                  <ChevronUp className="w-3.5 h-3.5 ml-0.5" />
                ) : (
                  <ChevronDown className="w-3.5 h-3.5 ml-0.5" />
                )}
              </button>
              {isOpen && src.excerpt && (
                <div className="mt-1.5 p-2.5 rounded-lg bg-slate-50 border border-slate-200 text-xs text-slate-600 max-w-xl">
                  <span className="font-semibold text-[#002C5F]">
                    {src.vehicle_model}:
                  </span>{' '}
                  {src.excerpt}
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
