import { useState } from 'react';
import useTrace from '../hooks/useTrace';
import { AGENT_COLORS, COLORS } from '../utils/constants';

export default function TraceSidebar({ traces = [] }) {
  const [collapsed, setCollapsed] = useState(false);
  const visibleTraces = useTrace(traces);

  return (
    <div
      className="fixed top-0 right-0 h-screen z-20 flex transition-all duration-300"
      style={{ width: collapsed ? 36 : 280 }}
    >
      {/* Toggle button */}
      <button
        onClick={() => setCollapsed((c) => !c)}
        className="flex items-center justify-center w-[36px] h-full border-l shrink-0 hover:opacity-80 transition-opacity"
        style={{
          backgroundColor: '#141414',
          borderColor: '#2a2a2a',
          color: COLORS.textSecondary,
        }}
        aria-label={collapsed ? 'Expand trace sidebar' : 'Collapse trace sidebar'}
      >
        <svg
          width="16"
          height="16"
          viewBox="0 0 16 16"
          fill="none"
          className="transition-transform duration-200"
          style={{ transform: collapsed ? 'rotate(180deg)' : 'rotate(0deg)' }}
        >
          <path
            d="M10 12L6 8L10 4"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </button>

      {/* Panel content */}
      {!collapsed && (
        <div
          className="flex-1 overflow-y-auto border-l"
          style={{
            backgroundColor: '#141414',
            borderColor: '#2a2a2a',
          }}
        >
          {/* Header */}
          <div
            className="sticky top-0 px-3 py-3 border-b"
            style={{
              backgroundColor: '#141414',
              borderColor: '#2a2a2a',
            }}
          >
            <h3
              className="text-xs font-semibold uppercase tracking-wide"
              style={{ color: COLORS.textSecondary }}
            >
              Agent Trace
            </h3>
          </div>

          {/* Trace entries */}
          <div className="px-3 py-2 flex flex-col gap-1.5">
            {visibleTraces.length === 0 ? (
              <p
                className="text-xs py-4 text-center"
                style={{ color: COLORS.textSecondary }}
              >
                No trace entries yet
              </p>
            ) : (
              visibleTraces.map((entry, i) => {
                const isError =
                  entry.action && entry.action.startsWith('Error:');
                const agentColor = isError
                  ? '#ef4444'
                  : AGENT_COLORS[entry.agent] || COLORS.textSecondary;

                return (
                  <div
                    key={i}
                    className="rounded-lg px-2.5 py-2 trace-entry-appear"
                    style={{
                      backgroundColor: isError
                        ? 'rgba(239, 68, 68, 0.08)'
                        : 'rgba(255, 255, 255, 0.03)',
                    }}
                  >
                    <div className="flex items-center justify-between mb-0.5">
                      <span
                        className="text-[10px] font-semibold uppercase tracking-wide"
                        style={{ color: agentColor }}
                      >
                        {entry.agent}
                      </span>
                      {entry.elapsed && (
                        <span
                          className="text-[10px]"
                          style={{ color: COLORS.textSecondary }}
                        >
                          {entry.elapsed}
                        </span>
                      )}
                    </div>
                    <p
                      className="text-[11px] leading-snug"
                      style={{
                        color: isError ? '#ef4444' : COLORS.textPrimary,
                      }}
                    >
                      {entry.action}
                    </p>
                  </div>
                );
              })
            )}
          </div>
        </div>
      )}

      {/* Staggered animation */}
      <style>{`
        .trace-entry-appear {
          opacity: 0;
          transform: translateX(8px);
          animation: traceSlideIn 0.25s ease forwards;
        }
        @keyframes traceSlideIn {
          to {
            opacity: 1;
            transform: translateX(0);
          }
        }
      `}</style>
    </div>
  );
}
