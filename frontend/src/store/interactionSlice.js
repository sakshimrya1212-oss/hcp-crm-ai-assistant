import { createSlice } from '@reduxjs/toolkit'

const initialState = {
  hcp_name: '',
  interaction_type: 'Meeting',
  interaction_date: '',
  interaction_time: '',
  attendees: '',
  topics_discussed: '',
  materials_shared: '',
  sentiment: '',
  source: 'form',
  saveStatus: 'idle', // idle | saving | saved | error
}

const interactionSlice = createSlice({
  name: 'interaction',
  initialState,
  reducers: {
    fieldChanged(state, action) {
      const { field, value } = action.payload
      state[field] = value
    },
    // Called when the AI agent extracts/merges fields from the chat.
    // Only overwrites fields that came back non-empty from the agent so we
    // never clobber something the rep already typed into the form.
    fieldsMergedFromAgent(state, action) {
      const extracted = action.payload || {}
      Object.entries(extracted).forEach(([key, value]) => {
        if (value && key in initialState) {
          state[key] = value
        }
      })
      state.source = 'chat'
    },
    saveStarted(state) {
      state.saveStatus = 'saving'
    },
    saveSucceeded(state) {
      state.saveStatus = 'saved'
    },
    saveFailed(state) {
      state.saveStatus = 'error'
    },
    formReset() {
      return initialState
    },
  },
})

export const {
  fieldChanged,
  fieldsMergedFromAgent,
  saveStarted,
  saveSucceeded,
  saveFailed,
  formReset,
} = interactionSlice.actions

export default interactionSlice.reducer
