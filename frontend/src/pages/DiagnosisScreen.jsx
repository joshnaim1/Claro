import { useState, useMemo, useEffect } from 'react';
import { useLocation, useNavigate, useParams } from 'react-router-dom';
import ScoreGauge from '../components/ScoreGauge';
import IssueBadge from '../components/IssueBadge';
import ProfileSelector from '../components/ProfileSelector';
import { useDocumentContext } from '../utils/documentContext';
import { COLORS, SEVERITY_COLORS, PROFILES, BRAND } from '../utils/constants';

const SEVERITY_ORDER = ['critical', 'high', 'medium', 'low'];

/** Score color helper */
function scoreColor(score) {
  if (score <= 33) return '#ef4444';
  if (score <= 66) return '#f59e0b';
  return '#22c55e';
}

export default function DiagnosisScreen() {
  const { id } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const { setLastDocumentId, lastDocumentData, scanHistory } = useDocumentContext();

  // Active document — start with route state, fall back to context
  const [activeData, setActiveData] = useState(location.state || lastDocumentData || {});

  useEffect(() => {
    if (id) setLastDocumentId(id);
  }, [id, setLastDocumentId]);

  const ingestion = activeData.ingestion || {};
  const diagnosis = activeData.diagnosis || {};

  const [selectedProfile, setSelectedProfile] = useState(
    activeData.selectedProfile || ingestion.profile || 'dyslexia'
  );

  const issues = diagnosis.issues || [];
  const severitySummary = diagnosis.severity_summary || { critical: 0, high: 0, medium: 0, low: 0 };
  const readability = diagnosis.readability || { reading_level: '—', avg_sentence_length: 0, avg_word_length: 0 };
  const profileConfig = PROFILES[selectedProfile] || PROFILES.dyslexia;

  const sortedIssues = useMemo(() => {
    return [...issues].sort(
      (a, b) => SEVERITY_ORDER.indexOf(a.severity) - SEVERITY_ORDER.indexOf(b.severity)
    );
  }, [issues]);

  function handleTransform() {
    navigate(`/transform/${activeData.document_id || id}`, {
      state: { ...activeData, selectedProfile },
    });
  }

  if (!diagnosis.overall_score && diagnosis.overall_score !== 0) {
    return (
      <div className="p-8">
        <h1 className="text-2xl font-bold mb-2">Scan Results</h1>
        <p style={{ color: COLORS.textSecondary }}>
          No diagnosis data available. Please upload a document first.
        </p>
      </div>
    );
  }

  return (
    <div className="p-8 max-w-4xl mx-auto">

      {/* Document history — horizontal scrollable cards */}
      {scanHistory.length > 1 && (
        <div className="mb-5">
          <div className="flex gap-3 overflow-x-auto pb-2" style={{ scrollbarWidth: 'thin' }}>
            {scanHistory.map((entry) => {
              const isActive = entry.document_id === (activeData.document_id || id);
              const profiles = entry.transformedProfiles || [];
              return (
                <button
                  key={entry.document_id}
                  onClick={() => setActiveData(entry.data)}
                  className="flex-shrink-0 rounded-xl border p-3 text-left transition-all hover:bg-white/5"
                  style={{
                    width: 170,
                    borderColor: isActive ? '#A78BFA' : COLORS.border,
                    borderLeft: isActive ? '3px solid #A78BFA' : `1px solid ${COLORS.border}`,
                    backgroundColor: isActive ? '#A78BFA10' : COLORS.bgDark,
                  }}
                >
                  <p className="text-xs font-medium truncate mb-1" style={{ color: isActive ? '#A78BFA' : COLORS.textPrimary }}>
                    {entry.title}
                  </p>
                  <div className="flex items-center justify-between">
                    <span className="text-lg font-bold" style={{ color: scoreColor(entry.score) }}>
                      {entry.score}
                    </span>
                    <span className="text-[10px]" style={{ color: COLORS.textSecondary }}>
                      {entry.issue_count} issues
                    </span>
                  </div>
                  {profiles.length > 0 && (
                    <div className="flex flex-wrap gap-1 mt-1.5">
                      {profiles.map(p => (
                        <span key={p} className="text-[9px] px-1.5 py-0.5 rounded"
                          style={{ backgroundColor: '#22c55e18', color: '#22c55e' }}>
                          ✓ {p.replace(/_/g, ' ')}
                        </span>
                      ))}
                    </div>
                  )}
                </button>
              );
            })}
          </div>
        </div>
      )}

      {/* File info bar */}
      <div className="rounded-xl border p-4 mb-6 flex items-center gap-6 flex-wrap"
        style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark }}>
        <div className="flex-1 min-w-[200px]">
          <h1 className="text-lg font-bold truncate" style={{ color: COLORS.textPrimary }}>
            {ingestion.title || 'Untitled Document'}
          </h1>
          <div className="flex items-center gap-4 mt-1 text-xs" style={{ color: COLORS.textSecondary }}>
            <span className="uppercase tracking-wide">{ingestion.source_type || '—'}</span>
            <span>{ingestion.word_count ? `${ingestion.word_count.toLocaleString()} words` : '—'}</span>
            {ingestion.page_count > 0 && (
              <span>{ingestion.page_count} {ingestion.page_count === 1 ? 'page' : 'pages'}</span>
            )}
          </div>
        </div>
      </div>

      {/* Score + Severity Summary row */}
      <div className="flex gap-6 mb-6 flex-wrap">
        <div className="rounded-xl border flex flex-col items-center justify-center overflow-hidden"
          style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark, minWidth: 180 }}>
          <div style={{ height: 2, width: '100%', background: 'linear-gradient(90deg, #7C5CFC, #2ABDE8)' }} />
          <div className="p-6">
            <ScoreGauge score={diagnosis.overall_score} label="Before" animateFrom={0} />
          </div>
        </div>

        <div className="rounded-xl border p-6 flex-1"
          style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark }}>
          <h2 className="text-sm font-semibold mb-4" style={{ color: COLORS.textSecondary }}>
            Severity Breakdown
          </h2>
          <div className="grid grid-cols-2 gap-3">
            {SEVERITY_ORDER.map((severity) => (
              <div key={severity} className="flex items-center gap-3 rounded-lg px-3 py-2"
                style={{ backgroundColor: `${SEVERITY_COLORS[severity]}12` }}>
                <span className="w-3 h-3 rounded-full flex-shrink-0"
                  style={{ backgroundColor: SEVERITY_COLORS[severity] }} />
                <span className="text-sm capitalize" style={{ color: COLORS.textPrimary }}>{severity}</span>
                <span className="ml-auto text-lg font-bold" style={{ color: SEVERITY_COLORS[severity] }}>
                  {severitySummary[severity] || 0}
                </span>
              </div>
            ))}
          </div>
          <div className="mt-3 pt-3 border-t" style={{ borderColor: COLORS.border }}>
            <span className="text-xs" style={{ color: COLORS.textSecondary }}>
              Total issues: <span className="font-semibold" style={{ color: COLORS.textPrimary }}>{diagnosis.total_issues || 0}</span>
            </span>
          </div>
        </div>
      </div>

      {/* Readability Statistics */}
      <div className="rounded-xl border p-6 mb-6"
        style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark }}>
        <h2 className="text-sm font-semibold mb-4" style={{ color: COLORS.textSecondary }}>
          Readability Statistics
        </h2>
        <div className="grid grid-cols-3 gap-4">
          <div className="text-center">
            <p className="text-xl font-bold" style={{ color: COLORS.textPrimary }}>{readability.reading_level}</p>
            <p className="text-xs mt-1" style={{ color: COLORS.textSecondary }}>Reading Level</p>
          </div>
          <div className="text-center">
            <p className="text-xl font-bold" style={{ color: COLORS.textPrimary }}>{readability.avg_sentence_length}</p>
            <p className="text-xs mt-1" style={{ color: COLORS.textSecondary }}>Avg Sentence Length</p>
          </div>
          <div className="text-center">
            <p className="text-xl font-bold" style={{ color: COLORS.textPrimary }}>{readability.avg_word_length}</p>
            <p className="text-xs mt-1" style={{ color: COLORS.textSecondary }}>Avg Word Length</p>
          </div>
        </div>
      </div>

      {/* Issues List */}
      <div className="mb-6">
        <h2 className="text-sm font-semibold mb-4" style={{ color: COLORS.textSecondary }}>
          Identified Issues ({issues.length})
        </h2>
        <div className="flex flex-col gap-3">
          {sortedIssues.map((issue, index) => (
            <div key={issue.id || index} className="rounded-xl border p-4 issue-card-enter"
              style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark, animationDelay: `${index * 150}ms` }}>
              <div className="flex items-start gap-3">
                <IssueBadge severity={issue.severity} />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-sm font-medium" style={{ color: COLORS.textPrimary }}>
                      {issue.type?.replace(/_/g, ' ')}
                    </span>
                    {issue.count > 1 && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded-full"
                        style={{ backgroundColor: '#ffffff12', color: COLORS.textSecondary }}>
                        ×{issue.count}
                      </span>
                    )}
                  </div>
                  <p className="text-xs mb-2" style={{ color: COLORS.textSecondary }}>{issue.description}</p>
                  {issue.affected_disabilities?.length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      {issue.affected_disabilities.map((disability) => {
                        const profile = PROFILES[disability];
                        return (
                          <span key={disability} className="text-[10px] px-2 py-0.5 rounded-full"
                            style={{ backgroundColor: profile ? `${profile.color}18` : '#ffffff12', color: profile ? profile.color : COLORS.textSecondary }}>
                            {profile ? profile.label : disability}
                          </span>
                        );
                      })}
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Profile selector + Transform CTA */}
      <div className="rounded-xl border p-4 mb-4"
        style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark }}>
        <p className="text-xs font-semibold uppercase tracking-wide mb-3" style={{ color: COLORS.textSecondary }}>
          Choose Profile to Transform
        </p>
        <ProfileSelector selectedProfile={selectedProfile} onSelect={setSelectedProfile} />
      </div>
      <button onClick={handleTransform}
        className="w-full py-3 rounded-xl text-sm font-semibold text-white transition-all hover:opacity-90"
        style={{ background: BRAND.gradient }}>
        Transform for {profileConfig.label}
      </button>

      <style>{`
        .issue-card-enter {
          opacity: 0;
          transform: translateY(8px);
          animation: issueCardFadeIn 0.4s ease forwards;
        }
        @keyframes issueCardFadeIn { to { opacity: 1; transform: translateY(0); } }
      `}</style>
    </div>
  );
}
