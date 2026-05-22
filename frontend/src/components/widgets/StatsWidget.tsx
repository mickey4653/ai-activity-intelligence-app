import { useEffect, useState } from 'react'
import { apiClient } from '../../services/api'
import { useAuthStore } from '../../stores/authStore'

interface Activity {
  id: string
  event_type: string
  occurred_at: string
}

interface DayStat {
  day: string
  count: number
}

export function StatsWidget() {
  const { token } = useAuthStore()
  const [stats, setStats] = useState<DayStat[]>([])
  const [typeCounts, setTypeCounts] = useState<Record<string, number>>({})
  const [total, setTotal] = useState(0)

  useEffect(() => {
    if (!token) return

    apiClient
      .get('/api/activities/', { params: { limit: 200 } })
      .then((res) => {
        const activities: Activity[] = res.data
        setTotal(activities.length)

        // Group by day (last 7 days)
        const dayMap: Record<string, number> = {}
        const typeMap: Record<string, number> = {}

        const now = new Date()
        for (let i = 6; i >= 0; i--) {
          const d = new Date(now)
          d.setDate(d.getDate() - i)
          const key = d.toISOString().split('T')[0]
          dayMap[key] = 0
        }

        activities.forEach((a) => {
          const day = a.occurred_at.split('T')[0]
          if (day in dayMap) {
            dayMap[day]++
          }
          typeMap[a.event_type] = (typeMap[a.event_type] || 0) + 1
        })

        setStats(Object.entries(dayMap).map(([day, count]) => ({ day, count })))
        setTypeCounts(typeMap)
      })
      .catch(() => {})
  }, [token])

  if (!token) {
    return (
      <div className="widget-stats">
        <h2>Statistics</h2>
        <p className="placeholder">Sign in to view statistics.</p>
      </div>
    )
  }

  const maxCount = Math.max(...stats.map((s) => s.count), 1)

  return (
    <div className="widget-stats">
      <h2>Activity Statistics</h2>

      <div className="stats-summary">
        <div className="stat-card">
          <span className="stat-number">{total}</span>
          <span className="stat-label">Total Events</span>
        </div>
        <div className="stat-card">
          <span className="stat-number">{Object.keys(typeCounts).length}</span>
          <span className="stat-label">Event Types</span>
        </div>
        <div className="stat-card">
          <span className="stat-number">
            {stats.length > 0 ? Math.round(stats.reduce((a, b) => a + b.count, 0) / stats.length) : 0}
          </span>
          <span className="stat-label">Avg/Day</span>
        </div>
      </div>

      <h3>Last 7 Days</h3>
      <div className="stats-chart">
        {stats.map((s) => (
          <div key={s.day} className="chart-bar-container">
            <div
              className="chart-bar"
              style={{ height: `${(s.count / maxCount) * 100}%` }}
              title={`${s.day}: ${s.count} events`}
            />
            <span className="chart-label">
              {new Date(s.day + 'T00:00:00').toLocaleDateString(undefined, { weekday: 'short' })}
            </span>
          </div>
        ))}
      </div>

      <h3>By Type</h3>
      <div className="stats-type-list">
        {Object.entries(typeCounts)
          .sort(([, a], [, b]) => b - a)
          .slice(0, 6)
          .map(([type, count]) => (
            <div key={type} className="stats-type-row">
              <span className="stats-type-name">{type.replace(/_/g, ' ')}</span>
              <div className="stats-type-bar-bg">
                <div
                  className="stats-type-bar"
                  style={{ width: `${(count / total) * 100}%` }}
                />
              </div>
              <span className="stats-type-count">{count}</span>
            </div>
          ))}
      </div>
    </div>
  )
}
