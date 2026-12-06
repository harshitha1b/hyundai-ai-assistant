import api from './api'

export const documentService = {
  async listDocuments() {
    const { data } = await api.get('/api/documents')
    return data
  },

  async getIndexedModels() {
    const { data } = await api.get('/api/documents/models')
    return data
  },

  async getDocumentDetail(documentId) {
    const { data } = await api.get(`/api/documents/${documentId}`)
    return data
  },

  async uploadDocument(file, vehicleModel, onUploadProgress) {
    const formData = new FormData()
    formData.append('file', file)
    if (vehicleModel && vehicleModel.trim()) {
      formData.append('vehicle_model', vehicleModel.trim())
    }
    const { data } = await api.post('/api/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress,
    })
    return data
  },

  async deleteDocument(documentId) {
    await api.delete(`/api/documents/${documentId}`)
  },
}
