interface SkeletonProps {
  width?: string
  height?: string
  borderRadius?: string
  count?: number
}

export function Skeleton({ width = '100%', height = '16px', borderRadius = '4px', count = 1 }: SkeletonProps) {
  return (
    <div className="skeleton-group">
      {Array.from({ length: count }).map((_, i) => (
        <div
          key={i}
          className="skeleton"
          style={{ width, height, borderRadius }}
          aria-hidden="true"
        />
      ))}
    </div>
  )
}
