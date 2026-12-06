import api from './api'

export const chatService = {
  async sendMessage({ message, conversationId = null, vehicleModels = null }) {
    const { data } = await api.post('/api/chat', {
      message,
      conversation_id: conversationId,
      vehicle_models: vehicleModels,
    })
    return data
  },

  async compareVehicles({
    vehicleModels,
    focusAreas = null,
    conversationId = null,
  }) {
    const { data } = await api.post('/api/chat/compare', {
      vehicle_models: vehicleModels,
      focus_areas: focusAreas,
      conversation_id: conversationId,
    })
    return data
  },

  async recommendVehicles(payload) {
    const { data } = await api.post('/api/chat/recommend', payload)
    return data
  },

  async listConversations() {
    const { data } = await api.get('/api/conversations')
    return data
  },

  async getMessages(conversationId) {
    const { data } = await api.get(
      `/api/conversations/${conversationId}/messages`
    )
    return data
  },

  async deleteConversation(conversationId) {
    await api.delete(`/api/conversations/${conversationId}`)
  },
}
