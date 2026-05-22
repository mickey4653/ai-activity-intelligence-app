interface LoadingSpinnerProps {
  size?: 'sm' | 'md' | 'lg'
  message?: string
}

export function LoadingSpinner({ size = 'md', message }: LoadingSpinnerProps) {
  return (
    <div className={`loading-spinner loading-spinner-${size}`} role="status">
      <div className="spinner" />
      {message && <p className="spinner-message">{message}</p>}
      <span className="sr-only">Loading...</span>
    </div>
  )
}
