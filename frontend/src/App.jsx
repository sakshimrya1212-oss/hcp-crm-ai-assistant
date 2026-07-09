import { useDispatch, useSelector } from 'react-redux'
import LogInteractionForm from './components/LogInteractionForm'
import AIChatPanel from './components/AIChatPanel'
import { saveStarted, saveSucceeded, saveFailed, formReset } from './store/interactionSlice'
import { saveInteraction } from './api/client'

export default function App() {
  const dispatch = useDispatch()
  const form = useSelector((s) => s.interaction)

  const handleSave = async () => {
    dispatch(saveStarted())
    try {
      await saveInteraction(form)
      dispatch(saveSucceeded())
    } catch {
      dispatch(saveFailed())
    }
  }

  return (
    <div className="app-shell">
      <div>
        <LogInteractionForm />
        <div className="footer-actions">
          <button className="btn-secondary" onClick={() => dispatch(formReset())}>
            Cancel
          </button>
          <button className="btn-primary" onClick={handleSave}>
            {form.saveStatus === 'saving'
              ? 'Saving...'
              : form.saveStatus === 'saved'
              ? 'Saved ✓'
              : 'Save Interaction'}
          </button>
        </div>
      </div>
      <AIChatPanel />
    </div>
  )
}
