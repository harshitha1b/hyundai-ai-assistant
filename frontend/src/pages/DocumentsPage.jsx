import { useCallback, useEffect, useRef, useState } from 'react'
import {
  Eye,
  FileText,
  Loader2,
  RefreshCw,
  Trash2,
  UploadCloud,
  X,
} from 'lucide-react'
import StatusBadge from '../components/StatusBadge'
import { HYUNDAI_MODEL_OPTIONS } from '../constants/suggestedQuestions'
import { getErrorMessage } from '../services/api'
import { documentService } from '../services/documentService'

export default function DocumentsPage() {
  const fileInputRef = useRef(null)
  const [data, setData] = useState({
    documents: [],
    total_count: 0,
    completed_count: 0,
    processing_count: 0,
    failed_count: 0,
  })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [successMsg, setSuccessMsg] = useState('')

  const [selectedFile, setSelectedFile] = useState(null)
  const [vehicleModel, setVehicleModel] = useState('')
  const [dragActive, setDragActive] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)

  const [detailDoc, setDetailDoc] = useState(null)
  const [detailLoading, setDetailLoading] = useState(false)
  const [deletingId, setDeletingId] = useState(null)

  const fetchDocuments = useCallback(async () => {
    try {
      const result = await documentService.listDocuments()
      setData(result)
      setError('')
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to fetch documents.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchDocuments()
  }, [fetchDocuments])

  // Poll automatically while any uploaded brochure is Pending or Processing
  useEffect(() => {
    if (data.processing_count === 0) return undefined
    const timer = setInterval(fetchDocuments, 2000)
    return () => clearInterval(timer)
  }, [data.processing_count, fetchDocuments])

  const handleFileSelect = (file) => {
    setError('')
    setSuccessMsg('')
    if (!file) return
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Only PDF (.pdf) brochure files are allowed.')
      return
    }
    setSelectedFile(file)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    const dropped = e.dataTransfer.files?.[0]
    if (dropped) handleFileSelect(dropped)
  }

  const handleUpload = async (e) => {
    e.preventDefault()
    if (!selectedFile) return
    setUploading(true)
    setUploadProgress(0)
    setError('')
    setSuccessMsg('')

    try {
      await documentService.uploadDocument(
        selectedFile,
        vehicleModel,
        (progressEvent) => {
          if (progressEvent.total) {
            setUploadProgress(
              Math.round((progressEvent.loaded * 100) / progressEvent.total)
            )
          }
        }
      )
      setSuccessMsg(
        `"${selectedFile.name}" uploaded and queued for vector indexing.`
      )
      setSelectedFile(null)
      setVehicleModel('')
      if (fileInputRef.current) fileInputRef.current.value = ''
      await fetchDocuments()
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to upload PDF brochure.'))
    } finally {
      setUploading(false)
      setUploadProgress(0)
    }
  }

  const handleInspect = async (docId) => {
    setDetailLoading(true)
    setError('')
    try {
      const detail = await documentService.getDocumentDetail(docId)
      setDetailDoc(detail)
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to load document details.'))
    } finally {
      setDetailLoading(false)
    }
  }

  const handleDelete = async (doc) => {
    setDeletingId(doc.id)
    setError('')
    setSuccessMsg('')
    try {
      await documentService.deleteDocument(doc.id)
      if (detailDoc?.id === doc.id) setDetailDoc(null)
      setSuccessMsg(
        `Deleted "${doc.document_name}" and all associated vector embeddings.`
      )
      await fetchDocuments()
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to delete document.'))
    } finally {
      setDeletingId(null)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#002C5F]">
            Hyundai Brochure Management
          </h1>
          <p className="text-sm text-slate-600">
            Upload official Hyundai PDF brochures to extract text and index vector
            embeddings into local FAISS storage.
          </p>
        </div>
        <button
          type="button"
          onClick={fetchDocuments}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-700 self-start"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh Status
        </button>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-sm text-rose-700">
          {error}
        </div>
      )}
      {successMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-sm text-emerald-700">
          {successMsg}
        </div>
      )}

      {/* Upload Form */}
      <form
        onSubmit={handleUpload}
        className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 sm:p-6 space-y-4"
      >
        <div
          onDragEnter={(e) => {
            e.preventDefault()
            setDragActive(true)
          }}
          onDragOver={(e) => {
            e.preventDefault()
            setDragActive(true)
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          className={`cursor-pointer rounded-xl border-2 border-dashed p-8 text-center transition-colors ${
            dragActive
              ? 'border-[#00AAD2] bg-[#E6F4FA]'
              : 'border-slate-300 hover:border-[#00AAD2] hover:bg-slate-50'
          }`}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,application/pdf"
            className="hidden"
            onChange={(e) => handleFileSelect(e.target.files?.[0])}
          />
          <UploadCloud className="w-10 h-10 text-[#00AAD2] mx-auto mb-3" />
          {selectedFile ? (
            <div>
              <p className="text-sm font-semibold text-[#002C5F]">
                Selected: {selectedFile.name}
              </p>
              <p className="text-xs text-slate-500 mt-1">
                {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB · Click to
                choose a different file
              </p>
            </div>
          ) : (
            <div>
              <p className="text-sm font-semibold text-slate-700">
                Drag and drop a Hyundai PDF brochure here, or click to browse
              </p>
              <p className="text-xs text-slate-500 mt-1">
                Supports official PDF brochures up to 25 MB
              </p>
            </div>
          )}
        </div>

        <div className="flex flex-col sm:flex-row gap-3 items-stretch sm:items-end">
          <div className="flex-1">
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
              Vehicle Model (optional — auto-detected from filename if blank)
            </label>
            <input
              type="text"
              list="hyundai-models-list"
              value={vehicleModel}
              onChange={(e) => setVehicleModel(e.target.value)}
              placeholder="e.g., Hyundai Alcazar, Hyundai Creta, Hyundai i20"
              className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-[#00AAD2]"
            />
            <datalist id="hyundai-models-list">
              {HYUNDAI_MODEL_OPTIONS.map((model) => (
                <option key={model} value={model} />
              ))}
            </datalist>
          </div>

          <button
            type="submit"
            disabled={!selectedFile || uploading}
            className="px-5 py-2.5 rounded-lg bg-[#002C5F] hover:bg-[#00214a] disabled:opacity-50 text-white text-sm font-semibold inline-flex items-center justify-center gap-2 transition-colors"
          >
            {uploading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Uploading {uploadProgress}%
              </>
            ) : (
              <>
                <UploadCloud className="w-4 h-4" />
                Upload & Index Brochure
              </>
            )}
          </button>
        </div>

        {uploading && (
          <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
            <div
              className="bg-[#00AAD2] h-2 transition-all duration-200"
              style={{ width: `${uploadProgress}%` }}
            />
          </div>
        )}
      </form>

      {/* Documents Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <h2 className="text-base font-bold text-[#002C5F]">
            Uploaded Brochures ({data.total_count})
          </h2>
          <div className="flex items-center gap-3 text-xs text-slate-500">
            <span>Completed: {data.completed_count}</span>
            {data.processing_count > 0 && (
              <span className="text-[#00AAD2] font-medium">
                Processing: {data.processing_count}
              </span>
            )}
          </div>
        </div>

        {loading ? (
          <div className="p-10 text-center text-sm text-slate-500">
            Loading brochures...
          </div>
        ) : data.documents.length === 0 ? (
          <div className="p-10 text-center">
            <FileText className="w-10 h-10 text-slate-300 mx-auto mb-2" />
            <p className="text-sm font-medium text-slate-600">
              No brochures uploaded yet.
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Upload Hyundai PDF brochures above to power the AI consultant.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-5 py-3 text-left font-semibold">Document</th>
                  <th className="px-5 py-3 text-left font-semibold">Vehicle Model</th>
                  <th className="px-5 py-3 text-left font-semibold">Pages / Chunks</th>
                  <th className="px-5 py-3 text-left font-semibold">Upload Date</th>
                  <th className="px-5 py-3 text-left font-semibold">Status</th>
                  <th className="px-5 py-3 text-right font-semibold">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.documents.map((doc) => (
                  <tr key={doc.id} className="hover:bg-slate-50/70">
                    <td className="px-5 py-3.5">
                      <p className="font-semibold text-slate-800">
                        {doc.document_name}
                      </p>
                      {doc.error_message && (
                        <p className="text-xs text-rose-600 mt-0.5">
                          {doc.error_message}
                        </p>
                      )}
                    </td>
                    <td className="px-5 py-3.5 text-slate-700 font-medium">
                      {doc.vehicle_model}
                    </td>
                    <td className="px-5 py-3.5 text-slate-600 text-xs">
                      {doc.page_count} pages · {doc.chunk_count} chunks
                    </td>
                    <td className="px-5 py-3.5 text-slate-500 text-xs">
                      {new Date(doc.upload_date).toLocaleString()}
                    </td>
                    <td className="px-5 py-3.5">
                      <StatusBadge status={doc.processing_status} />
                    </td>
                    <td className="px-5 py-3.5 text-right whitespace-nowrap space-x-2">
                      <button
                        type="button"
                        onClick={() => handleInspect(doc.id)}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-100 text-xs font-medium text-slate-700"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        Details
                      </button>
                      <button
                        type="button"
                        disabled={deletingId === doc.id}
                        onClick={() => handleDelete(doc)}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-rose-200 text-rose-700 hover:bg-rose-50 disabled:opacity-50 text-xs font-medium"
                      >
                        {deletingId === doc.id ? (
                          <Loader2 className="w-3.5 h-3.5 animate-spin" />
                        ) : (
                          <Trash2 className="w-3.5 h-3.5" />
                        )}
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Document Details Modal */}
      {(detailDoc || detailLoading) && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="bg-white rounded-2xl max-w-2xl w-full max-h-[85vh] flex flex-col shadow-xl overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between">
              <h3 className="text-base font-bold text-[#002C5F]">
                {detailDoc ? detailDoc.document_name : 'Loading Brochure...'}
              </h3>
              <button
                type="button"
                onClick={() => setDetailDoc(null)}
                className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="p-6 overflow-y-auto space-y-4">
              {detailLoading ? (
                <div className="py-10 flex justify-center">
                  <Loader2 className="w-6 h-6 animate-spin text-[#00AAD2]" />
                </div>
              ) : (
                <>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                    <div className="p-3 rounded-lg bg-slate-50">
                      <p className="text-slate-500">Model</p>
                      <p className="font-semibold text-slate-800 mt-0.5">
                        {detailDoc.vehicle_model}
                      </p>
                    </div>
                    <div className="p-3 rounded-lg bg-slate-50">
                      <p className="text-slate-500">Status</p>
                      <div className="mt-1">
                        <StatusBadge status={detailDoc.processing_status} />
                      </div>
                    </div>
                    <div className="p-3 rounded-lg bg-slate-50">
                      <p className="text-slate-500">Pages</p>
                      <p className="font-semibold text-slate-800 mt-0.5">
                        {detailDoc.page_count}
                      </p>
                    </div>
                    <div className="p-3 rounded-lg bg-slate-50">
                      <p className="text-slate-500">Indexed Chunks</p>
                      <p className="font-semibold text-slate-800 mt-0.5">
                        {detailDoc.chunk_count}
                      </p>
                    </div>
                  </div>

                  <div>
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                      Indexed Content Previews
                    </h4>
                    {detailDoc.sample_pages?.length > 0 ? (
                      <div className="space-y-2.5">
                        {detailDoc.sample_pages.map((sample, idx) => (
                          <div
                            key={idx}
                            className="p-3 rounded-lg border border-slate-200 bg-slate-50/60 text-xs text-slate-700"
                          >
                            <span className="font-semibold text-[#002C5F]">
                              Page {sample.page_number}:
                            </span>{' '}
                            {sample.preview}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-slate-500">
                        No extracted text chunks available yet.
                      </p>
                    )}
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
