import { useEffect, useState } from 'react'
import { apiClient } from '../../services/api'
import { useAuthStore } from '../../stores/authStore'
import { useToastStore } from '../../stores/toastStore'
import { Skeleton } from '../shared/Skeleton'

interface Activity {
  id: string
  event_type: string
  event_data: Record<string, unknown>
  occurred_at: string
  source_id: string | null
}

const EVENT_ICONS: Record<string, string> = {
  push: '📤',
  pull_request: '🔀',
  issue: '🐛',
  issue_comment: '💬',
  create_branch_tag: '🌿',
  delete_branch_tag: '🗑️',
  star: '⭐',
  fork: '🍴',
  pr_review: '👀',
  pr_review_comment: '📝',
  release: '🚀',
  discord_guild_membership: '🎮',
  google_meeting: '📅',
  google_calendar_event: '🗓️',
}

export function ActivityFeed() {
  const { token } = useAuthStore()
  const { addToast } = useToastStore()
  const [activities, setActivities] = useState<Activity[]>([])
  const [loading, setLoading] = useState(false)
  const [syncing, setSyncing] = useState(false)
  const [initialLoad, setInitialLoad] = useState(true)

  const fetchActivities = async () => {
    if (!token) return
    setLoading(true)
    try {
      const res = await apiClient.get('/api/activities/', { params: { limit: 50 } })
      setActivities(res.data)
    } catch {
      // Error handled by global interceptor
    } finally {
      setLoading(false)
      setInitialLoad(false)
    }
  }

  const handleSync = async () => {
    setSyncing(true)
    try {
      const res = await apiClient.post('/api/activities/sync/all')
      addToast('success', res.data.message)
      await fetchActivities()
    } catch {
      // Error handled by global interceptor
    } finally {
      setSyncing(false)
    }
  }

  useEffect(() => {
    fetchActivities()
  }, [token])

  if (!token) {
    return (
      <div className="panel-activity">
        <h2>Activity Feed</h2>
        <div className="activity-empty">
          <p>Sign in to view your activity.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="panel-activity">
      <div className="panel-header">
        <h2>Activity Feed</h2>
        <div className="panel-header-actions">
          <button
          className="btn-sync"
          onClick={handleSync}
          disabled={syncing}
        >
          {syncing ? '⟳ Syncing...' : '⟳ Sync All'}
        </button>
          <button
            className="btn-sync"
            onClick={fetchActivities}
            disabled={loading}
            title="Refresh"
          >
            ↻
          </button>
        </div>
      </div>

      {initialLoad && loading && (
        <div className="activity-skeleton">
          <Skeleton height="48px" count={5} />
        </div>
      )}

      {!initialLoad && !loading && activities.length === 0 && (
        <div className="activity-empty">
          <p>No activity recorded yet.</p>
          <p className="hint">Click "Sync GitHub" to pull your recent activity.</p>
        </div>
      )}

      <div className="activity-list">
        {activities.map((activity) => (
          <ActivityItem key={activity.id} activity={activity} />
        ))}
      </div>

      {activities.length > 0 && (
        <div className="activity-footer">
          <span className="activity-count">{activities.length} events shown</span>
        </div>
      )}
    </div>
  )
}

function ActivityItem({ activity }: { activity: Activity }) {
  const icon = EVENT_ICONS[activity.event_type] || '📌'
  const data = activity.event_data
  const time = formatRelativeTime(activity.occurred_at)

  const getDescription = (): string => {
    switch (activity.event_type) {
      case 'push':
        return `Pushed ${data.commit_count || 0} commit(s) to ${data.repo_name}`
      case 'pull_request':
        return `${data.action} PR #${data.pr_number}: ${data.pr_title}`
      case 'issue':
        return `${data.action} issue #${data.issue_number}: ${data.issue_title}`
      case 'issue_comment':
        return `Commented on issue #${data.issue_number}`
      case 'create_branch_tag':
        return `Created ${data.ref_type} "${data.ref}" in ${data.repo_name}`
      case 'star':
        return `Starred ${data.repo_name}`
      case 'fork':
        return `Forked ${data.repo_name}`
      case 'pr_review':
        return `${data.review_state} review on PR #${data.pr_number}`
      case 'release':
        return `Published release in ${data.repo_name}`
      case 'discord_guild_membership':
        return `Member of Discord server: ${data.guild_name}`
      case 'google_meeting':
        return `Meeting: ${data.summary} (${data.attendee_count} attendees)`
      case 'google_calendar_event':
        return `Event: ${data.summary}`
      default:
        return `${activity.event_type} in ${data.repo_name || data.guild_name || 'unknown'}`
    }
  }

  return (
    <div className="activity-item">
      <span className="activity-icon">{icon}</span>
      <div className="activity-body">
        <p className="activity-desc">{getDescription()}</p>
        <span className="activity-time" title={new Date(activity.occurred_at).toLocaleString()}>
          {time}
        </span>
      </div>
    </div>
  )
}

function formatRelativeTime(dateStr: string): string {
  const date = new Date(dateStr)
  const now = new Date()
  const diffMs = now.getTime() - date.getTime()
  const diffMins = Math.floor(diffMs / 60000)
  const diffHours = Math.floor(diffMs / 3600000)
  const diffDays = Math.floor(diffMs / 86400000)

  if (diffMins < 1) return 'just now'
  if (diffMins < 60) return `${diffMins}m ago`
  if (diffHours < 24) return `${diffHours}h ago`
  if (diffDays < 7) return `${diffDays}d ago`
  return date.toLocaleDateString()
}
