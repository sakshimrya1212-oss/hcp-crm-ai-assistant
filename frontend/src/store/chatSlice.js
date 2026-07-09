import { createSlice } from '@reduxjs/toolkit'

const initialState = {
  messages: [
    {
      role: 'assistant',
      content:
        'Log interaction details here (e.g., "Met Dr. Sharma, discussed Prodo-X efficacy, positive sentiment, shared brochure") or ask for help.',
    },
  ],
  missingFields: [],
  readyToSave: false,
  status: 'idle', // idle | thinking | error
}

const chatSlice = createSlice({
  name: 'chat',
  initialState,
  reducers: {
    userMessageSent(state, action) {
      state.messages.push({ role: 'user', content: action.payload })
      state.status = 'thinking'
    },
    assistantReplyReceived(state, action) {
      const { reply, missing_fields, ready_to_save } = action.payload
      state.messages.push({ role: 'assistant', content: reply })
      state.missingFields = missing_fields
      state.readyToSave = ready_to_save
      state.status = 'idle'
    },
    chatFailed(state) {
      state.messages.push({
        role: 'assistant',
        content: "Sorry, I couldn't process that. Please check the backend / Groq API key and try again.",
      })
      state.status = 'error'
    },
  },
})

export const { userMessageSent, assistantReplyReceived, chatFailed } = chatSlice.actions
export default chatSlice.reducer
