/**
 * Skeleton shimmer components for loading states.
 * Use while waiting for Bedrock responses.
 */

/** Single shimmer line */
export function SkeletonLine({ width = '100%', height = 12, className = '' }) {
  return (
    <div
      className={`rounded skeleton-shimmer ${className}`}
      style={{ width, height, backgroundColor: '#2a2a2a' }}
    />
  );
}

/** Block of shimmer lines simulating a paragraph */
export function SkeletonParagraph({ lines = 4 }) {
  const widths = ['100%', '92%', '97%', '85%', '100%', '88%'];
  return (
    <div className="flex flex-col gap-2">
      {Array.from({ length: lines }).map((_, i) => (
        <SkeletonLine key={i} width={widths[i % widths.length]} />
      ))}
    </div>
  );
}

/** Full transformation panel skeleton */
export function TransformSkeleton() {
  return (
    <div className="flex flex-col gap-5 p-4">
      {/* Fake heading */}
      <SkeletonLine width="45%" height={14} />
      <SkeletonParagraph lines={3} />
      <SkeletonLine width="38%" height={14} />
      <SkeletonParagraph lines={4} />
      <SkeletonLine width="52%" height={14} />
      <SkeletonParagraph lines={3} />
    </div>
  );
}

/** Inline CSS for the shimmer animation — inject once in App */
export function SkeletonStyles() {
  return (
    <style>{`
      @keyframes shimmer {
        0% { background-position: -400px 0; }
        100% { background-position: 400px 0; }
      }
      .skeleton-shimmer {
        background: linear-gradient(
          90deg,
          #2a2a2a 25%,
          #3a3a3a 50%,
          #2a2a2a 75%
        );
        background-size: 800px 100%;
        animation: shimmer 1.4s ease-in-out infinite;
      }
    `}</style>
  );
}
