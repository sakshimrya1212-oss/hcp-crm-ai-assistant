import { useRef, useState, useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { userMessageSent, assistantReplyReceived, chatFailed } from '../store/chatSlice'
import { fieldsMergedFromAgent } from '../store/interactionSlice'
import { sendChatMessage } from '../api/client'

export default function AIChatPanel() {
  const dispatch = useDispatch()
  const { messages, status, missingFields, readyToSave } = useSelector((s) => s.chat)
  const currentForm = useSelector((s) => s.interaction)
  const [input, setInput] = useState('')
  const scrollRef = useRef(null)

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages])

  const handleSend = async () => {
    const text = input.trim()
    if (!text || status === 'thinking') return

    const history = messages.map((m) => ({ role: m.role, content: m.content }))
    dispatch(userMessageSent(text))
    setInput('')

    try {
      const data = await sendChatMessage({
        message: text,
        history,
        current_form: currentForm,
      })
      dispatch(fieldsMergedFromAgent(data.extracted))
      dispatch(assistantReplyReceived(data))
    } catch (err) {
      dispatch(chatFailed())
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="panel chat-panel">
      <div className="chat-header">
        <div className="chat-avatar">🤖</div>
        <div>
          <div className="title">AI Assistant</div>
          <div className="subtitle">Log interaction details here via chat</div>
        </div>
      </div>

      <div className="chat-messages" ref={scrollRef}>
        {messages.map((m, i) => (
          <div key={i} className={`bubble ${m.role}`}>
            {m.content}
          </div>
        ))}
        {status === 'thinking' && <div className="bubble assistant">Thinking…</div>}
        {readyToSave && (
          <div className="bubble system">✓ All required fields captured — ready to save</div>
        )}
        {!readyToSave && missingFields.length > 0 && (
          <div className="bubble system">Still need: {missingFields.join(', ')}</div>
        )}
      </div>

      <div className="chat-input-row">
        <input
          placeholder="Describe interaction..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
        />
        <button className="send-btn" onClick={handleSend} disabled={status === 'thinking'}>
          ↑ Log
        </button>
      </div>
    </div>
  )
}
