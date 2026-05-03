import { COLORS } from '../utils/constants';

/**
 * Renders steering file markdown content as a styled code block.
 * Displays line numbers on the left and highlights changed lines
 * with a yellow left-border to indicate recent updates.
 *
 * @param {string} content - The raw steering file markdown content
 * @param {number[]} changedLines - Array of 1-based line numbers that changed recently
 *
 * Requirements: 8.2, 8.5
 */
export default function SteeringDisplay({ content = '', changedLines = [] }) {
  const lines = content.split('\n');
  const changedSet = new Set(changedLines);

  return (
    <div
      className="rounded-xl overflow-hidden relative"
      style={{ backgroundColor: '#1e1e1e', border: '1px solid #2a2a2a' }}
    >
      {/* Header bar */}
      <div
        className="flex items-center justify-between px-4 py-2"
        style={{ backgroundColor: '#181818', borderBottom: '1px solid #2a2a2a' }}
      >
        <span className="text-xs font-medium" style={{ color: COLORS.textSecondary }}>
          .kiro/steering.md
        </span>
        {/* Live indicator */}
        <span className="flex items-center gap-1.5 text-xs" style={{ color: COLORS.success }}>
          <span
            className="w-2 h-2 rounded-full inline-block animate-pulse"
            style={{ backgroundColor: COLORS.success }}
          />
          Live
        </span>
      </div>

      {/* Code content */}
      <div className="overflow-x-auto p-0">
        <pre className="m-0 text-[13px] leading-[1.6]" style={{ fontFamily: 'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace' }}>
          {lines.map((line, index) => {
            const lineNum = index + 1;
            const isChanged = changedSet.has(lineNum);

            return (
              <div
                key={index}
                className="flex"
                style={{
                  borderLeft: isChanged ? '3px solid #f59e0b' : '3px solid transparent',
                  backgroundColor: isChanged ? 'rgba(245, 158, 11, 0.08)' : 'transparent',
                  transition: 'background-color 0.3s ease, border-color 0.3s ease',
                }}
              >
                {/* Line number */}
                <span
                  className="select-none text-right flex-shrink-0 px-3 py-0"
                  style={{
                    color: isChanged ? '#f59e0b' : '#4a4a4a',
                    minWidth: '3rem',
                    userSelect: 'none',
                  }}
                >
                  {lineNum}
                </span>
                {/* Line content */}
                <span
                  className="flex-1 px-2 py-0"
                  style={{ color: isChanged ? '#fbbf24' : '#d4d4d4' }}
                >
                  {line || '\u00A0'}
                </span>
              </div>
            );
          })}
        </pre>
      </div>
    </div>
  );
}
