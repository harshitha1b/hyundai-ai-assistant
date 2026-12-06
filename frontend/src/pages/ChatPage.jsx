import { useCallback, useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'
import {
  Bot,
  Loader2,
  MessageSquarePlus,
  Send,
  Sparkles,
  Trash2,
  User,
} from 'lucide-react'
import CitationList from '../components/CitationList'
import MarkdownRenderer from '../components/MarkdownRenderer'
import { SUGGESTED_QUESTIONS } from '../constants/suggestedQuestions'
import { getErrorMessage } from '../services/api'
import { chatService } from '../services/chatService'

export default function ChatPage() {
  const location = useLocation()
  const messagesEndRef = useRef(null)
  const initialHandledRef = useRef(false)

  const [conversations, setConversations] = useState([])
  const [activeConversationId, setActiveConversationId] = useState(null)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [loadingHistory, setLoadingHistory] = useState(false)
  const [error, setError] = useState('')

  const loadConversations = useCallback(async () => {
    try {
      const list = await chatService.listConversations()
      setConversations(list)
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load conversations.'))
    }
  }, [])

  useEffect(() => {
    loadConversations()
  }, [loadConversations])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, sending])

  const selectConversation = async (convId) => {
    setActiveConversationId(convId)
    setError('')
    setLoadingHistory(true)
    try {
      const history = await chatService.getMessages(convId)
      setMessages(history)
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load conversation messages.'))
    } finally {
      setLoadingHistory(false)
    }
  }

  const startNewConversation = () => {
    setActiveConversationId(null)
    setMessages([])
    setError('')
  }

  const handleDeleteConversation = async (e, convId) => {
    e.stopPropagation()
    try {
      await chatService.deleteConversation(convId)
      setConversations((prev) => prev.filter((c) => c.id !== convId))
      if (activeConversationId === convId) {
        startNewConversation()
      }
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to delete conversation.'))
    }
  }

  const submitQuestion = useCallback(
    async (questionText) => {
      const trimmed = questionText.trim()
      if (!trimmed || sending) return

      setError('')
      setSending(true)
      setInput('')

      const tempUserMsg = {
        id: `temp-${Date.now()}`,
        role: 'user',
        message: trimmed,
        created_at: new Date().toISOString(),
      }
      setMessages((prev) => [...prev, tempUserMsg])

      try {
        const res = await chatService.sendMessage({
          message: trimmed,
          conversationId: activeConversationId,
        })
        setActiveConversationId(res.conversation_id)
        setMessages((prev) => [
          ...prev.filter((m) => m.id !== tempUserMsg.id),
          res.user_message,
          res.assistant_message,
        ])
        await loadConversations()
      } catch (err) {
        setMessages((prev) => prev.filter((m) => m.id !== tempUserMsg.id))
        setInput(trimmed)
        setError(getErrorMessage(err, 'Failed to generate AI response.'))
      } finally {
        setSending(false)
      }
    },
    [activeConversationId, loadConversations, sending]
  )

  useEffect(() => {
    const initialQuestion = location.state?.initialQuestion
    if (initialQuestion && !initialHandledRef.current) {
      initialHandledRef.current = true
      submitQuestion(initialQuestion)
    }
  }, [location.state, submitQuestion])

  const handleFormSubmit = (e) => {
    e.preventDefault()
    submitQuestion(input)
  }

  return (
    <div className="flex flex-col lg:flex-row gap-4 h-[calc(100vh-7rem)] min-h-[540px]">
      {/* Conversation History Sidebar */}
      <aside className="lg:w-72 shrink-0 bg-white rounded-2xl border border-slate-200 shadow-sm flex flex-col overflow-hidden max-h-56 lg:max-h-full">
        <div className="p-3.5 border-b border-slate-200 flex items-center justify-between">
          <h2 className="text-xs font-bold uppercase tracking-wider text-slate-600">
            Conversations
          </h2>
          <button
            type="button"
            onClick={startNewConversation}
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-[#002C5F] hover:bg-[#00214a] text-white text-xs font-semibold transition-colors"
          >
            <MessageSquarePlus className="w-3.5 h-3.5" />
            New Chat
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {conversations.length === 0 ? (
            <p className="text-xs text-slate-400 text-center py-6 px-3">
              No saved conversations yet. Ask a question to begin.
            </p>
          ) : (
            conversations.map((conv) => (
              <div
                key={conv.id}
                onClick={() => selectConversation(conv.id)}
                className={`group flex items-center justify-between gap-2 px-3 py-2.5 rounded-xl cursor-pointer text-xs transition-colors ${
                  activeConversationId === conv.id
                    ? 'bg-[#E6F4FA] text-[#002C5F] font-semibold'
                    : 'text-slate-700 hover:bg-slate-100'
                }`}
              >
                <span className="truncate">{conv.title}</span>
                <button
                  type="button"
                  onClick={(e) => handleDeleteConversation(e, conv.id)}
                  aria-label="Delete conversation"
                  className="opacity-60 group-hover:opacity-100 p-1 rounded hover:bg-rose-100 hover:text-rose-600 shrink-0"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))
          )}
        </div>
      </aside>

      {/* Main Chat Panel */}
      <section className="flex-1 bg-white rounded-2xl border border-slate-200 shadow-sm flex flex-col overflow-hidden min-w-0">
        <header className="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-[#002C5F] text-white flex items-center justify-center">
              <Bot className="w-4 h-4 text-[#00AAD2]" />
            </div>
            <div>
              <h1 className="text-sm font-bold text-[#002C5F]">
                Hyundai AI Automotive Consultant
              </h1>
              <p className="text-[11px] text-slate-500">
                Answers strictly grounded in your uploaded Hyundai brochures
              </p>
            </div>
          </div>

          {messages.length > 0 && (
            <button
              type="button"
              onClick={startNewConversation}
              className="text-xs font-semibold text-slate-500 hover:text-[#002C5F] px-2.5 py-1.5 rounded-lg hover:bg-slate-100"
            >
              Clear View
            </button>
          )}
        </header>

        {/* Messages Stream */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-5">
          {loadingHistory ? (
            <div className="h-full flex items-center justify-center text-slate-500 text-sm gap-2">
              <Loader2 className="w-4 h-4 animate-spin" />
              Loading conversation...
            </div>
          ) : messages.length === 0 ? (
            <div className="max-w-2xl mx-auto py-6 text-center space-y-5">
              <div className="w-12 h-12 rounded-2xl bg-[#E6F4FA] text-[#002C5F] flex items-center justify-center mx-auto">
                <Sparkles className="w-6 h-6 text-[#00AAD2]" />
              </div>
              <div>
                <h2 className="text-lg font-bold text-[#002C5F]">
                  Ask Anything About Your Hyundai Brochures
                </h2>
                <p className="mt-1 text-sm text-slate-500">
                  Compare models, explore Alcazar variants, or describe your family
                  and driving needs for a grounded recommendation.
                </p>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-left">
                {SUGGESTED_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => submitQuestion(q)}
                    className="p-3 rounded-xl border border-slate-200 hover:border-[#00AAD2] hover:bg-[#E6F4FA]/50 text-xs font-medium text-slate-700 transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => {
              const isUser = msg.role === 'user'
              return (
                <div
                  key={msg.id}
                  className={`flex gap-3 ${isUser ? 'justify-end' : 'justify-start'}`}
                >
                  {!isUser && (
                    <div className="w-8 h-8 rounded-lg bg-[#002C5F] text-white flex items-center justify-center shrink-0 mt-0.5">
                      <Bot className="w-4 h-4 text-[#00AAD2]" />
                    </div>
                  )}

                  <div
                    className={`max-w-[85%] rounded-2xl px-4 py-3 ${
                      isUser
                        ? 'bg-[#002C5F] text-white rounded-br-none'
                        : 'bg-slate-50 border border-slate-200 text-slate-800 rounded-bl-none'
                    }`}
                  >
                    {isUser ? (
                      <p className="text-sm whitespace-pre-wrap">{msg.message}</p>
                    ) : (
                      <>
                        <MarkdownRenderer content={msg.message} />
                        <CitationList sources={msg.sources} />
                      </>
                    )}
                  </div>

                  {isUser && (
                    <div className="w-8 h-8 rounded-lg bg-[#00AAD2] text-white flex items-center justify-center shrink-0 mt-0.5">
                      <User className="w-4 h-4" />
                    </div>
                  )}
                </div>
              )
            })
          )}

          {sending && (
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-[#002C5F] text-white flex items-center justify-center shrink-0">
                <Bot className="w-4 h-4 text-[#00AAD2]" />
              </div>
              <div className="px-4 py-3 rounded-2xl bg-slate-50 border border-slate-200 text-xs text-slate-600 flex items-center gap-2">
                <Loader2 className="w-4 h-4 animate-spin text-[#00AAD2]" />
                Searching Hyundai brochures and generating grounded answer...
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {error && (
          <div className="mx-4 mb-2 p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700">
            {error}
          </div>
        )}

        {/* Chat Input */}
        <form
          onSubmit={handleFormSubmit}
          className="p-3 sm:p-4 border-t border-slate-200 bg-slate-50/70 flex gap-2.5"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={sending}
            placeholder="Ask about Hyundai Alcazar features, Creta vs Alcazar, variants, or recommendations..."
            className="flex-1 px-4 py-2.5 rounded-xl border border-slate-300 bg-white text-sm focus:outline-none focus:ring-2 focus:ring-[#00AAD2]"
          />
          <button
            type="submit"
            disabled={!input.trim() || sending}
            className="px-4 py-2.5 rounded-xl bg-[#002C5F] hover:bg-[#00214a] disabled:opacity-50 text-white text-sm font-semibold inline-flex items-center gap-2 transition-colors"
          >
            <Send className="w-4 h-4" />
            <span className="hidden sm:inline">Send</span>
          </button>
        </form>
      </section>
    </div>
  )
}
