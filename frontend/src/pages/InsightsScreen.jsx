import { useState, useEffect, useRef } from 'react';
import useApi from '../hooks/useApi';
import SteeringDisplay from '../components/SteeringDisplay';
import { getTraces, getLastProcessingTime, clearTraces } from '../utils/traceStore';
import { useDocumentContext } from '../utils/documentContext';
import { COLORS, AGENT_COLORS } from '../utils/constants';

/**
 * Insights Screen — displays wait time savings, steering file state,
 * learning history, and full agent activity log.
 *
 * Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 5.4
 */
export default function InsightsScreen() {
  const { request } = useApi();
  const { resetDocumentContext, lastProcessingTime } = useDocumentContext();

  const [steeringContent, setSteeringContent] = useState('');
  const [steeringParsed, setSteeringParsed] = useState(null);
  const [changedLines, setChangedLines] = useState([]);
  const [traces, setTraces] = useState([]);

  const prevContentRef = useRef('');

  // Fetch steering + traces on mount and every 3 seconds
  useEffect(() => {
    async function fetchSteering() {
      try {
        const res = await fetch('http://localhost:8000/steering');
        if (!res.ok) return;
        const data = await res.json();
        const newContent = data.content || '';

        if (prevContentRef.current && newContent !== prevContentRef.current) {
          const oldLines = prevContentRef.current.split('\n');
          const newLines = newContent.split('\n');
          const changed = [];
          for (let i = 0; i < Math.max(oldLines.length, newLines.length); i++) {
            if (oldLines[i] !== newLines[i]) changed.push(i + 1);
          }
          setChangedLines(changed);
        }

        prevContentRef.current = newContent;
        setSteeringContent(newContent);
        setSteeringParsed(data.parsed || null);
      } catch { /* backend not available */ }
    }

    fetchSteering();
    setTraces(getTraces());

    const interval = setInterval(() => {
      fetchSteering();
      setTraces(getTraces());
    }, 3000);
    return () => clearInterval(interval);
  }, []);

  const processingTimeSec = lastProcessingTime;
  const insights = extractInsights(steeringParsed);

  return (
    <div className="p-8 max-w-4xl mx-auto">
      <h1 className="text-2xl font-bold mb-6">Insights</h1>

      {/* Wait Time Eliminated Card */}
      <div
        className="rounded-xl border-l-4 p-6 mb-6"
        style={{
          borderColor: COLORS.success,
          backgroundColor: `${COLORS.success}08`,
          border: `1px solid ${COLORS.success}40`,
          borderLeft: `4px solid ${COLORS.success}`,
        }}
      >
        <h2 className="text-lg font-bold mb-4" style={{ color: COLORS.textPrimary }}>
          ⚡ Wait Time Eliminated
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="text-center">
            <p className="text-xs uppercase tracking-wide mb-1" style={{ color: COLORS.textSecondary }}>
              Manual disability office
            </p>
            <p className="text-2xl font-bold" style={{ color: COLORS.error }}>
              3–5 days
            </p>
            <p className="text-xs mt-1" style={{ color: COLORS.textSecondary }}>
              business days
            </p>
          </div>
          <div className="flex items-center justify-center">
            <span className="text-2xl" style={{ color: COLORS.textSecondary }}>→</span>
          </div>
          <div className="text-center">
            <p className="text-xs uppercase tracking-wide mb-1" style={{ color: COLORS.textSecondary }}>
              Claro transformation
            </p>
            <p className="text-2xl font-bold" style={{ color: COLORS.success }}>
              {processingTimeSec > 0 ? `${processingTimeSec}s` : '—'}
            </p>
            <p className="text-xs mt-1" style={{ color: COLORS.textSecondary }}>
              seconds
            </p>
          </div>
        </div>
        <p
          className="text-center text-sm font-medium mt-4 pt-4"
          style={{ color: COLORS.success, borderTop: `1px solid ${COLORS.success}20` }}
        >
          You didn't have to wait.
        </p>
      </div>

      {/* Steering File Display — show when docs have been scanned (not zero) */}
      {steeringContent && /Documents Scanned: [1-9]/.test(steeringContent) ? (
        <div className="mb-6">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold" style={{ color: COLORS.textSecondary }}>
              Current Steering File
            </h2>
            <button
              onClick={async () => {
                try {
                  const res = await request('/steering/reset', { method: 'POST' });
                  const newContent = res.content || '';
                  prevContentRef.current = '';
                  setChangedLines([]);
                  setSteeringContent(newContent);
                  setSteeringParsed(null);
                  clearTraces();
                  setTraces([]);
                  resetDocumentContext();
                } catch {}
              }}
              className="px-3 py-1 rounded-lg text-xs font-medium border transition-colors hover:bg-white/5"
              style={{ borderColor: COLORS.border, color: COLORS.textSecondary }}
            >
              Reset to Defaults
            </button>
          </div>
          <SteeringDisplay content={steeringContent} changedLines={changedLines} />
        </div>
      ) : (
        <div className="mb-6">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold" style={{ color: COLORS.textSecondary }}>
              Current Steering File
            </h2>
            <button
              onClick={async () => {
                try {
                  const res = await request('/steering/reset', { method: 'POST' });
                  const newContent = res.content || '';
                  prevContentRef.current = '';
                  setChangedLines([]);
                  setSteeringContent(newContent);
                  setSteeringParsed(null);
                  clearTraces();
                  setTraces([]);
                  resetDocumentContext();
                } catch {}
              }}
              className="px-3 py-1 rounded-lg text-xs font-medium border transition-colors hover:bg-white/5"
              style={{ borderColor: COLORS.border, color: COLORS.textSecondary }}
            >
              Reset to Defaults
            </button>
          </div>
          <div className="rounded-xl border p-6 text-center text-sm"
            style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark, color: COLORS.textSecondary }}>
            No documents processed yet. Upload a document to see the steering file update in real time.
          </div>
        </div>
      )}

      {/* Learning History Cards */}
      <div className="mb-6">
        <h2 className="text-sm font-semibold mb-3" style={{ color: COLORS.textSecondary }}>
          Behavioral Insights
        </h2>
        <div className="flex flex-col gap-3">
          {insights.length > 0 ? (
            insights.map((insight, i) => (
              <div
                key={i}
                className="rounded-xl border p-4 flex items-start gap-3"
                style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark }}
              >
                <span className="text-lg flex-shrink-0">{insight.icon}</span>
                <div>
                  <p className="text-sm" style={{ color: COLORS.textPrimary }}>
                    {insight.text}
                  </p>
                  <p className="text-xs mt-1" style={{ color: COLORS.textSecondary }}>
                    {insight.detail}
                  </p>
                </div>
              </div>
            ))
          ) : (
            <div
              className="rounded-xl border p-6 text-center text-sm"
              style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark, color: COLORS.textSecondary }}
            >
              Process documents to build behavioral insights.
            </div>
          )}
        </div>
      </div>

      {/* Agent Activity Log */}
      <div className="mb-6">
        <h2 className="text-sm font-semibold mb-3" style={{ color: COLORS.textSecondary }}>
          Agent Activity Log
        </h2>
        <div
          className="rounded-xl overflow-hidden"
          style={{ backgroundColor: '#1e1e1e', border: '1px solid #2a2a2a' }}
        >
          {/* Terminal header */}
          <div
            className="flex items-center gap-2 px-4 py-2"
            style={{ backgroundColor: '#181818', borderBottom: '1px solid #2a2a2a' }}
          >
            <span className="w-3 h-3 rounded-full" style={{ backgroundColor: '#ef4444' }} />
            <span className="w-3 h-3 rounded-full" style={{ backgroundColor: '#f59e0b' }} />
            <span className="w-3 h-3 rounded-full" style={{ backgroundColor: '#22c55e' }} />
            <span className="text-xs ml-2" style={{ color: COLORS.textSecondary }}>
              agent-trace.log
            </span>
          </div>

          {/* Log entries */}
          <div
            className="p-4 overflow-y-auto"
            style={{
              fontFamily: 'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace',
              maxHeight: '320px',
            }}
          >
            {traces.length > 0 ? (
              traces.map((trace, i) => {
                const agentName = (trace.agent || 'unknown').charAt(0).toUpperCase() + (trace.agent || 'unknown').slice(1) + ' Agent';
                const agentColor = AGENT_COLORS[trace.agent] || COLORS.textSecondary;

                return (
                  <div key={i} className="flex items-start gap-2 text-[13px] leading-relaxed mb-1">
                    <span className="flex-shrink-0 font-semibold" style={{ color: agentColor }}>
                      [{agentName}]
                    </span>
                    <span style={{ color: '#d4d4d4' }}>
                      {trace.action}
                    </span>
                    <span className="ml-auto flex-shrink-0 text-xs" style={{ color: COLORS.textSecondary }}>
                      {trace.elapsed || '—'}
                    </span>
                  </div>
                );
              })
            ) : (
              <p className="text-sm text-center py-4" style={{ color: COLORS.textSecondary }}>
                No agent activity yet. Process a document to see traces.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

/**
 * Compute processing time of the MOST RECENT scan only.
 * Finds the last ingestion trace entry as the start of the latest scan,
 * then measures to the last trace entry after it.
 */
function computeProcessingTime(traces) {
  if (!traces || traces.length < 2) return 0;

  // Find the index of the last ingestion trace (start of most recent scan)
  let lastIngestionIdx = -1;
  for (let i = traces.length - 1; i >= 0; i--) {
    if (traces[i].agent === 'ingestion') {
      lastIngestionIdx = i;
      break;
    }
  }

  if (lastIngestionIdx === -1) return 0;

  // Get timestamps from the last scan only
  const recentTraces = traces.slice(lastIngestionIdx);
  const timestamps = recentTraces
    .map((t) => t.timestamp)
    .filter(Boolean)
    .map((ts) => new Date(ts).getTime())
    .filter((t) => !isNaN(t));

  if (timestamps.length < 2) return 0;

  const earliest = Math.min(...timestamps);
  const latest = Math.max(...timestamps);
  const diffSec = (latest - earliest) / 1000;

  return Math.round(diffSec * 10) / 10;
}

/**
 * Extract behavioral insight cards from parsed steering data.
 */
function extractInsights(parsed) {
  if (!parsed) return [];

  const ai = parsed.accumulated_intelligence || {};
  const learning = parsed.learning_history || {};

  // Only show insights if at least one document has been scanned
  if (!ai.total_documents && (!learning.documents_scanned || learning.documents_scanned === 0)) return [];

  const insights = [];
  const total = ai.total_documents || learning.documents_scanned || 0;
  if (total === 0) return [];

  // Card 1 — Subject Expertise Profile
  const subjectDist = ai.subject_distribution || {};
  const subjects = Object.entries(subjectDist).sort((a, b) => b[1] - a[1]);
  if (subjects.length > 0) {
    const totalDocs = subjects.reduce((sum, [, c]) => sum + c, 0);
    const breakdown = subjects.slice(0, 3).map(([s, c]) => `${s} (${Math.round(c / totalDocs * 100)}%)`).join(', ');
    const primary = subjects[0][0];
    const pct = Math.round(subjects[0][1] / totalDocs * 100);
    insights.push({
      icon: '🎓',
      text: pct > 60 ? `Primary focus: ${primary} — optimizing for ${primary}-specific vocabulary` : `Subject mix: ${breakdown}`,
      detail: `Distribution across ${totalDocs} documents: ${breakdown}`,
    });
  }

  // Card 2 — Difficulty Trend
  if (ai.avg_document_readability > 0) {
    const level = ai.estimated_user_level || 'unknown';
    const recommended = 15; // recommended for dyslexia
    const ratio = ai.avg_document_readability > 0 ? (ai.avg_document_readability / recommended).toFixed(1) : '?';
    insights.push({
      icon: '📈',
      text: `Your documents average ${level}-level readability (${ai.avg_document_readability} words/sentence)`,
      detail: `This is ${ratio}x more complex than recommended for accessible text. Avg score before: ${ai.avg_score_before}/100`,
    });
  }

  // Card 3 — Profile Effectiveness
  const profileScores = ai.profile_scores || {};
  const profileAvgs = Object.entries(profileScores).map(([p, scores]) => {
    const arr = Array.isArray(scores) ? scores : [];
    return [p, arr.length > 0 ? Math.round(arr.reduce((a, b) => a + b, 0) / arr.length) : 0, arr.length];
  }).sort((a, b) => b[1] - a[1]);

  if (profileAvgs.length > 0) {
    const best = profileAvgs[0];
    const bestLabel = best[0].replace(/_/g, ' ');
    const detail = profileAvgs.map(([p, avg, n]) => `${p.replace(/_/g, ' ')}: +${avg}pts (${n} uses)`).join(' · ');
    insights.push({
      icon: '⚡',
      text: `${bestLabel} profile averages +${best[1]} points — most effective for your content`,
      detail: detail,
    });
  }

  // Card 4 — Most Persistent Issues
  const commonIssues = ai.most_common_issues || [];
  if (commonIssues.length > 0) {
    const top3 = commonIssues.slice(0, 3).map(i => i.replace(/_/g, ' '));
    insights.push({
      icon: '⚠️',
      text: `Persistent issues: ${top3.join(', ')}`,
      detail: `These appear across most of your documents — systemic issues in your course materials`,
    });
  }

  // Card 5 — Learning Progress
  if (total >= 2) {
    const successRate = ai.transformation_success_rate || 0;
    const avgBefore = ai.avg_score_before || 0;
    const avgAfter = ai.avg_score_after || 0;
    insights.push({
      icon: '🧠',
      text: `${total} documents processed — Claro is learning your patterns`,
      detail: `Average: ${avgBefore.toFixed(0)}/100 → ${avgAfter.toFixed(0)}/100 after transformation. Success rate: ${successRate}%`,
    });
  }

  return insights;
}
