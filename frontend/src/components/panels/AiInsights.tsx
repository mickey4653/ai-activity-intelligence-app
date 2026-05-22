import { useEffect, useState, useRef } from 'react'
import { apiClient } from '../../services/api'
import { useAuthStore } from '../../stores/authStore'

interface Insight {
  id: string
  insight_type: string
  content: string
  metadata_: Record<string, unknown> | null
  period_start: string | null
  period_end: string | null
  created_at: string
}

interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
}

export function AiInsights() {
  const { token } = useAuthStore()
  const [activeTab, setActiveTab] = useState<'chat' | 'summaries' | 'anomalies'>('chat')
  const [insights, setInsights] = useState<Insight[]>([])
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([])
  const [inputValue, setInputValue] = useState('')
  const [loading, setLoading] = useState(false)
  const [generating, setGenerating] = useState(false)
  const chatEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (token && activeTab === 'summaries') {
      fetchInsights()
    }
  }, [token, activeTab])

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [chatMessages])

  const fetchInsights = async () => {
    try {
      const res = await apiClient.get('/api/insights/', { params: { limit: 20 } })
      setInsights(res.data)
    } catch {
      // silently fail
    }
  }

  const handleChat = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!inputValue.trim() || loading) return

    const userMsg: ChatMessage = { role: 'user', content: inputValue.trim(), timestamp: new Date() }
    setChatMessages((prev) => [...prev, userMsg])
    setInputValue('')
    setLoading(true)

    try {
      const res = await apiClient.post('/api/insights/chat', { message: userMsg.content })
      const assistantMsg: ChatMessage = {
        role: 'assistant',
        content: res.data.response,
        timestamp: new Date(),
      }
      setChatMessages((prev) => [...prev, assistantMsg])
    } catch {
      const errorMsg: ChatMessage = {
        role: 'assistant',
        content: 'Sorry, I encountered an error. Make sure the OpenAI API key is configured and you have synced activity data.',
        timestamp: new Date(),
      }
      setChatMessages((prev) => [...prev, errorMsg])
    } finally {
      setLoading(false)
    }
  }

  const handleGenerateSummary = async (type: 'daily' | 'weekly') => {
    setGenerating(true)
    try {
      await apiClient.post(`/api/insights/summary/${type}`)
      await fetchInsights()
    } catch {
      // handled by UI
    } finally {
      setGenerating(false)
    }
  }

  const handleCheckAnomalies = async () => {
    setGenerating(true)
    try {
      const res = await apiClient.post('/api/insights/anomalies')
      if (res.data) {
        await fetchInsights()
      }
    } catch {
      // handled by UI
    } finally {
      setGenerating(false)
    }
  }

  if (!token) {
    return (
      <div className="panel-insights">
        <h2>AI Insights</h2>
        <div className="insights-empty">
          <p>🤖 Sign in to access AI-powered insights.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="panel-insights">
      <div className="insights-tabs">
        <button
          className={`insights-tab ${activeTab === 'chat' ? 'active' : ''}`}
          onClick={() => setActiveTab('chat')}
        >
          💬 Chat
        </button>
        <button
          className={`insights-tab ${activeTab === 'summaries' ? 'active' : ''}`}
          onClick={() => setActiveTab('summaries')}
        >
          📝 Summaries
        </button>
        <button
          className={`insights-tab ${activeTab === 'anomalies' ? 'active' : ''}`}
          onClick={() => setActiveTab('anomalies')}
        >
          ⚠️ Anomalies
        </button>
      </div>

      {activeTab === 'chat' && (
        <div className="insights-chat-container">
          <div className="chat-messages">
            {chatMessages.length === 0 && (
              <div className="chat-welcome">
                <p className="chat-welcome-icon">🤖</p>
                <p className="chat-welcome-title">AI Activity Assistant</p>
                <p className="chat-welcome-hint">
                  Ask me anything about your activity. Try:
                </p>
                <div className="chat-suggestions">
                  <button onClick={() => setInputValue('What did I work on today?')}>
                    What did I work on today?
                  </button>
                  <button onClick={() => setInputValue('Which repos am I most active in?')}>
                    Which repos am I most active in?
                  </button>
                  <button onClick={() => setInputValue('How productive was I this week?')}>
                    How productive was I this week?
                  </button>
                </div>
              </div>
            )}
            {chatMessages.map((msg, i) => (
              <div key={i} className={`chat-message ${msg.role}`}>
                <div className="chat-message-avatar">
                  {msg.role === 'user' ? '👤' : '🤖'}
                </div>
                <div className="chat-message-content">
                  <p>{msg.content}</p>
                  <span className="chat-message-time">
                    {msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </span>
                </div>
              </div>
            ))}
            {loading && (
              <div className="chat-message assistant">
                <div className="chat-message-avatar">🤖</div>
                <div className="chat-message-content">
                  <p className="chat-typing">Thinking...</p>
                </div>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>
          <form className="chat-input-form" onSubmit={handleChat}>
            <input
              type="text"
              className="chat-input"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              placeholder="Ask about your activity..."
              disabled={loading}
              aria-label="Chat message input"
            />
            <button
              type="submit"
              className="chat-send-btn"
              disabled={loading || !inputValue.trim()}
              aria-label="Send message"
            >
              ➤
            </button>
          </form>
        </div>
      )}

      {activeTab === 'summaries' && (
        <div className="insights-summaries">
          <div className="summary-actions">
            <button
              className="btn-generate"
              onClick={() => handleGenerateSummary('daily')}
              disabled={generating}
            >
              {generating ? '⟳ Generating...' : '📊 Daily Summary'}
            </button>
            <button
              className="btn-generate"
              onClick={() => handleGenerateSummary('weekly')}
              disabled={generating}
            >
              {generating ? '⟳ Generating...' : '📅 Weekly Summary'}
            </button>
          </div>

          <div className="insights-list">
            {insights
              .filter((i) => i.insight_type.includes('summary'))
              .map((insight) => (
                <InsightCard key={insight.id} insight={insight} />
              ))}
            {insights.filter((i) => i.insight_type.includes('summary')).length === 0 && (
              <p className="placeholder">No summaries yet. Generate one above!</p>
            )}
          </div>
        </div>
      )}

      {activeTab === 'anomalies' && (
        <div className="insights-anomalies">
          <div className="summary-actions">
            <button
              className="btn-generate anomaly"
              onClick={handleCheckAnomalies}
              disabled={generating}
            >
              {generating ? '⟳ Scanning...' : '🔍 Scan for Anomalies'}
            </button>
          </div>

          <div className="insights-list">
            {insights
              .filter((i) => i.insight_type === 'anomaly')
              .map((insight) => (
                <InsightCard key={insight.id} insight={insight} />
              ))}
            {insights.filter((i) => i.insight_type === 'anomaly').length === 0 && (
              <div className="anomaly-clear">
                <p>✅ No anomalies detected</p>
                <p className="hint">Run a scan to check for unusual patterns in your activity.</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

function InsightCard({ insight }: { insight: Insight }) {
  const [expanded, setExpanded] = useState(false)
  const typeLabels: Record<string, string> = {
    daily_summary: '📊 Daily Summary',
    weekly_summary: '📅 Weekly Summary',
    anomaly: '⚠️ Anomaly Detected',
  }

  return (
    <div className={`insight-card ${insight.insight_type}`}>
      <div className="insight-card-header" onClick={() => setExpanded(!expanded)}>
        <span className="insight-type-badge">
          {typeLabels[insight.insight_type] || insight.insight_type}
        </span>
        <span className="insight-date">
          {new Date(insight.created_at).toLocaleDateString()}
        </span>
      </div>
      <div className={`insight-card-body ${expanded ? 'expanded' : ''}`}>
        <p className="insight-content">{insight.content}</p>
      </div>
    </div>
  )
}
