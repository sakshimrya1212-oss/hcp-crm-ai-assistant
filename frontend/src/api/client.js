import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
})

export const searchHcps = (q) => api.get('/api/hcps', { params: { q } }).then((r) => r.data)

export const sendChatMessage = ({ message, history, current_form }) =>
  api.post('/api/chat', { message, history, current_form }).then((r) => r.data)

export const saveInteraction = (payload) =>
  api.post('/api/interactions', payload).then((r) => r.data)

export default api
