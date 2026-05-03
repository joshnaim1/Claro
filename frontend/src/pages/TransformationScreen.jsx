import { useState, useEffect } from 'react';
import { useLocation, useNavigate, useParams } from 'react-router-dom';
import ProfileSelector from '../components/ProfileSelector';
import ScoreGauge from '../components/ScoreGauge';
import useApi from '../hooks/useApi';
import { addTraces, markTransformEnd, getTraces } from '../utils/traceStore';
import { useDocumentContext } from '../utils/documentContext';
import { COLORS, PROFILES, AGENT_COLORS } from '../utils/constants';

/** Inline agent status shown in the right panel while loading */
function AgentStatus({ profile, wordCount }) {
  const [stepIdx, setStepIdx] = useState(0);
  const [elapsed, setElapsed] = useState(0);
  const steps = [
    { agent: 'transformation', msg: `Applying ${profile.replace(/_/g, ' ')} profile…` },
    { agent: 'transformation', msg: 'Simplifying sentences and structure…' },
    { agent: 'transformation', msg: 'Generating accessible content…' },
    { agent: 'transformation', msg: 'Finalizing transformed document…' },
  ];

  // Estimate time based on word count
  const estimatedSeconds = wordCount > 3000 ? 35 : wordCount > 1000 ? 25 : 15;

  useEffect(() => {
    const t = setInterval(() => setStepIdx(i => Math.min(i + 1, steps.length - 1)), 5000);
    const e = setInterval(() => setElapsed(s => s + 1), 1000);
    return () => { clearInterval(t); clearInterval(e); };
  }, []);

  const current = steps[stepIdx];
  const color = AGENT_COLORS[current.agent] || '#7C5CFC';

  return (
    <div className="flex flex-col gap-4 p-2">
      {/* Active agent pill */}
      <div className="flex items-center gap-3 rounded-lg px-3 py-2.5"
        style={{ backgroundColor: `${color}15`, border: `1px solid ${color}30` }}>
        <span className="w-2 h-2 rounded-full flex-shrink-0 animate-pulse" style={{ backgroundColor: color }} />
        <span className="text-xs font-semibold uppercase tracking-wide" style={{ color }}>[Transformation Agent]</span>
        <span className="text-xs" style={{ color: COLORS.textSecondary }}>{current.msg}</span>
      </div>
      {/* Estimated time */}
      <div className="flex items-center justify-between px-1">
        <span className="text-[11px]" style={{ color: COLORS.textSecondary }}>
          {elapsed}s elapsed
        </span>
        <span className="text-[11px]" style={{ color: COLORS.textSecondary }}>
          ~{estimatedSeconds}s estimated
        </span>
      </div>
      {/* Shimmer lines */}
      <div className="flex flex-col gap-2 px-1">
        {[100, 88, 95, 72, 90, 80, 85, 92].map((w, i) => (
          <div key={i} className="rounded skeleton-shimmer" style={{ height: 11, width: `${w}%` }} />
        ))}
      </div>
      <div className="flex flex-col gap-2 px-1 mt-2">
        {[95, 78, 85, 65, 90, 72].map((w, i) => (
          <div key={i} className="rounded skeleton-shimmer" style={{ height: 11, width: `${w}%` }} />
        ))}
      </div>
    </div>
  );
}

/** Render basic markdown: **bold** and newlines */
function renderContent(text) {
  if (!text) return null;
  return text.split('\n').map((line, i, arr) => {
    const parts = [];
    let remaining = line;
    let key = 0;
    while (remaining) {
      const boldStart = remaining.indexOf('**');
      if (boldStart === -1) { parts.push(remaining); break; }
      const boldEnd = remaining.indexOf('**', boldStart + 2);
      if (boldEnd === -1) { parts.push(remaining); break; }
      if (boldStart > 0) parts.push(remaining.slice(0, boldStart));
      parts.push(<strong key={key++}>{remaining.slice(boldStart + 2, boldEnd)}</strong>);
      remaining = remaining.slice(boldEnd + 2);
    }
    return <span key={i}>{parts}{i < arr.length - 1 && <br />}</span>;
  });
}

/** Profile-specific styles for the after panel */
function getAfterPanelStyle(profile, styleRecs) {
  const base = {
    fontFamily: styleRecs.font || 'system-ui, sans-serif',
    fontSize: styleRecs.font_size || '13px',
    lineHeight: styleRecs.line_spacing || '1.6',
  };
  switch (profile) {
    case 'dyslexia':
      return { ...base, fontFamily: 'OpenDyslexic, Comic Sans MS, sans-serif', fontSize: '15px', lineHeight: '1.9', letterSpacing: '0.03em', wordSpacing: '0.1em' };
    case 'low_vision':
      return { ...base, fontSize: '18px', lineHeight: '2.0', fontWeight: '500' };
    case 'cognitive_adhd':
      return { ...base, fontSize: '14px', lineHeight: '1.7' };
    case 'screen_reader':
      return { ...base, fontFamily: 'ui-monospace, monospace', fontSize: '13px', lineHeight: '1.8' };
    default:
      return base;
  }
}

/** Extra per-section spacing for cognitive/ADHD chunked layout */
function getSectionStyle(profile) {
  if (profile === 'cognitive_adhd') return { marginBottom: '20px', paddingBottom: '16px', borderBottom: '1px solid #2a2a2a' };
  if (profile === 'dyslexia') return { marginBottom: '18px' };
  return { marginBottom: '16px' };
}

export default function TransformationScreen() {
  const { id } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const { loading, error, request } = useApi();
  const { setLastDocumentId, lastDocumentData, transformationCache, setTransformationCache, markDocTransformed } = useDocumentContext();

  // Use route state first, fall back to persisted context data
  const data = location.state || lastDocumentData || {};
  const ingestion = data.ingestion || {};
  const diagnosis = data.diagnosis || {};
  const documentId = data.document_id || id;

  const [selectedProfile, setSelectedProfile] = useState(data.selectedProfile || 'dyslexia');
  const [transformation, setTransformation] = useState(null);
  // Initialize from global trace store so sidebar shows all traces after navigation
  const [traces, setTraces] = useState(() => {
    const stored = getTraces();
    return stored.length > 0 ? stored : (data.trace || []);
  });

  useEffect(() => {
    if (documentId) setLastDocumentId(documentId);
  }, [documentId, setLastDocumentId]);

  useEffect(() => {
    if (documentId) fetchTransformation(selectedProfile);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function fetchTransformation(profile) {
    // Check context-level cache — survives navigation, instant on re-visit
    if (transformationCache[profile]) {
      setTransformation(transformationCache[profile]);
      return;
    }

    try {
      const result = await request('/transform', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ document_id: documentId, profile }),
      });
      setTransformation(result);
      setTransformationCache(profile, result);  // Persist in context
      if (documentId) markDocTransformed(documentId, profile);
      markTransformEnd();
      if (result.trace) {
        addTraces(result.trace);
        setTraces((prev) => [...prev, ...result.trace]);
      }
    } catch { /* error set by useApi */ }
  }

  function handleProfileSwitch(newProfile) {
    setSelectedProfile(newProfile);
    if (transformationCache[newProfile]) {
      // Cached — show instantly, update score from cache
      setTransformation(transformationCache[newProfile]);
      setLastKnownAfterScore(transformationCache[newProfile].accessibility_score_after);
    } else {
      // Not cached — clear everything so gauge goes blank while loading
      setTransformation(null);
      setLastKnownAfterScore(null);
    }
    fetchTransformation(newProfile);
  }

  if (!diagnosis.overall_score && diagnosis.overall_score !== 0) {
    return (
      <div className="p-8">
        <h1 className="text-2xl font-bold mb-2">Transform</h1>
        <p style={{ color: COLORS.textSecondary }}>No data available. Please upload a document first.</p>
        <button onClick={() => navigate('/')} className="mt-4 px-4 py-2 rounded-lg text-sm font-medium"
          style={{ backgroundColor: COLORS.border, color: COLORS.textPrimary }}>Go to Upload</button>
      </div>
    );
  }

  const beforeScore = diagnosis.overall_score;
  // Keep last known after score while loading — only null if no transformation ever completed
  const [lastKnownAfterScore, setLastKnownAfterScore] = useState(null);
  const afterScore = loading
    ? lastKnownAfterScore  // Show last known score while loading
    : (transformation?.accessibility_score_after ?? null);

  // Update last known score when transformation completes
  useEffect(() => {
    if (transformation?.accessibility_score_after != null) {
      setLastKnownAfterScore(transformation.accessibility_score_after);
    }
  }, [transformation]);
  const profileConfig = PROFILES[transformation?.profile_applied || selectedProfile] || PROFILES.dyslexia;
  const originalSections = ingestion.sections || [];
  // Always skip index 0 — Bedrock always puts the document title as the first section
  // Use displaySections everywhere to guarantee the title is never rendered
  const docTitle = ingestion.title || '';
  const transformedSections = transformation?.transformed_sections || [];
  // Always skip index 0 (title section), then also strip title from first line of content
  const rawDisplaySections = transformedSections.length > 0 ? transformedSections.slice(1) : [];
  const displaySections = rawDisplaySections.map((section, idx) => {
    // Strip title from first line of content if it matches the heading or doc title
    const lines = (section.content || '').split('\n');
    const firstLine = lines[0].replace(/\*\*/g, '').trim();
    const heading = (section.heading || '').replace(/\*\*/g, '').trim();
    const titleNorm = docTitle.replace(/\*\*/g, '').trim();

    const matchesHeading = heading && firstLine.toLowerCase() === heading.toLowerCase();
    const matchesTitle = titleNorm && (
      firstLine.toLowerCase().startsWith(titleNorm.toLowerCase().slice(0, 25)) ||
      titleNorm.toLowerCase().startsWith(firstLine.toLowerCase().slice(0, 25))
    );

    if (matchesHeading || (idx === 0 && matchesTitle)) {
      return { ...section, content: lines.slice(1).join('\n').trimStart() };
    }
    return section;
  });
  const transformationsApplied = transformation?.transformations_applied || [];
  const styleRecs = transformation?.style_recommendations || {};
  const issues = diagnosis.issues || [];
  const issueTypeSet = new Set(issues.map((i) => i.type));
  const afterPanelStyle = getAfterPanelStyle(selectedProfile, styleRecs);

  return (
    <div className="p-6 max-w-7xl mx-auto">

      {/* Profile Switcher — with brand accent line at top */}
      <div className="rounded-xl border mb-6 overflow-hidden"
        style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark }}>
        <div style={{ height: 2, background: 'linear-gradient(90deg, #7C5CFC, #2ABDE8)' }} />
        <div className="p-4">
          <h2 className="text-xs font-semibold uppercase tracking-wide mb-3" style={{ color: COLORS.textSecondary }}>
            Disability Profile
          </h2>
          <ProfileSelector selectedProfile={selectedProfile} onSelect={handleProfileSwitch} />
        </div>
      </div>

      {/* Score Gauges */}
      <div className="flex gap-6 mb-6 justify-center">
        <div className="rounded-xl border p-6 flex flex-col items-center overflow-hidden"
          style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark, minWidth: 180 }}>
          <ScoreGauge score={beforeScore} label="Before" animateFrom={0} />
        </div>
        <div className="flex items-center">
          <svg width="40" height="24" viewBox="0 0 40 24" fill="none">
            <path d="M0 12H32M32 12L24 4M32 12L24 20" stroke={COLORS.textSecondary} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </div>
        <div className="rounded-xl border p-6 flex flex-col items-center overflow-hidden"
          style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark, minWidth: 180 }}>
          {afterScore === null ? (
            <div className="flex flex-col items-center gap-2">
              <div className="w-[120px] h-[120px] rounded-full border-8 flex items-center justify-center"
                style={{ borderColor: '#2a2a2a' }}>
                <span className="text-lg" style={{ color: '#4a4a4a' }}>—</span>
              </div>
              <p className="text-[11px] mt-2 text-center" style={{ color: '#94a3b8' }}>After</p>
            </div>
          ) : (
            <ScoreGauge score={afterScore} label="After" animateFrom={beforeScore} />
          )}
        </div>
      </div>

      {/* Transformations Applied */}
      {transformationsApplied.length > 0 && (
        <div className="rounded-xl border mb-6 overflow-hidden"
          style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark }}>
          <div style={{ height: 2, background: 'linear-gradient(90deg, #7C5CFC, #2ABDE8)' }} />
          <div className="p-4">
            <h2 className="text-xs font-semibold uppercase tracking-wide mb-3" style={{ color: COLORS.textSecondary }}>
              Transformations Applied
            </h2>
            <div className="flex flex-wrap gap-2">
              {transformationsApplied.map((t, i) => (
                <span key={i} className="inline-flex items-center px-3 py-1 rounded-full text-xs font-medium"
                  style={{ backgroundColor: `${COLORS.success}18`, color: COLORS.success }}>
                  ✓ {t}
                </span>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Style Recommendations */}
      {styleRecs.font && (
        <div className="rounded-xl border p-4 mb-6"
          style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark }}>
          <h2 className="text-xs font-semibold uppercase tracking-wide mb-3" style={{ color: COLORS.textSecondary }}>
            Style Recommendations
          </h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {styleRecs.font && <div className="text-center"><p className="text-sm font-bold" style={{ color: COLORS.textPrimary }}>{styleRecs.font}</p><p className="text-[10px] mt-0.5" style={{ color: COLORS.textSecondary }}>Font</p></div>}
            {styleRecs.font_size && <div className="text-center"><p className="text-sm font-bold" style={{ color: COLORS.textPrimary }}>{styleRecs.font_size}</p><p className="text-[10px] mt-0.5" style={{ color: COLORS.textSecondary }}>Size</p></div>}
            {styleRecs.line_spacing && <div className="text-center"><p className="text-sm font-bold" style={{ color: COLORS.textPrimary }}>{styleRecs.line_spacing}</p><p className="text-[10px] mt-0.5" style={{ color: COLORS.textSecondary }}>Line Spacing</p></div>}
            {styleRecs.background && (
              <div className="text-center flex flex-col items-center">
                <div className="flex items-center gap-2">
                  <span className="w-4 h-4 rounded border" style={{ backgroundColor: styleRecs.background, borderColor: COLORS.border }} />
                  <p className="text-sm font-bold" style={{ color: COLORS.textPrimary }}>{styleRecs.background}</p>
                </div>
                <p className="text-[10px] mt-0.5" style={{ color: COLORS.textSecondary }}>Background</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="rounded-xl border p-4 mb-6"
          style={{ borderColor: COLORS.error, backgroundColor: `${COLORS.error}12` }}>
          <p className="text-sm" style={{ color: COLORS.error }}>{error}</p>
        </div>
      )}

      {/* Split Panel View */}
      <div className="flex gap-4">

        {/* LEFT — Before (reddish tint) */}
        <div className="flex-1 min-w-0">
          <div className="rounded-t-xl px-4 py-2 font-semibold text-sm"
            style={{ backgroundColor: '#ef4444', color: '#fff' }}>
            BEFORE — Score: {beforeScore}/100
          </div>
          <div className="rounded-b-xl border border-t-0 p-4 overflow-y-auto"
            style={{ borderColor: '#ef444444', backgroundColor: '#1a1215', maxHeight: '60vh' }}>
            {originalSections.length === 0 ? (
              <p className="text-sm" style={{ color: COLORS.textSecondary }}>No content available.</p>
            ) : (
              originalSections.map((section, idx) => (
                <div key={idx} className="mb-4">
                  {/* Heading or missing heading badge */}
                  <div className="flex items-center gap-2 mb-1 flex-wrap">
                    {section.heading
                      ? <h3 className="text-sm font-bold" style={{ color: COLORS.textPrimary }}>{section.heading}</h3>
                      : <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold uppercase tracking-wide"
                          style={{ backgroundColor: '#ef444422', color: '#ef4444' }}>⚠ Missing Heading</span>
                    }
                  </div>
                  {/* Content with inline issue badges */}
                  <div className="relative">
                    <p className="text-xs leading-relaxed" style={{ color: COLORS.textSecondary }}>
                      {renderContent(section.content)}
                    </p>
                    {/* Inline badges overlaid at bottom of content block */}
                    <div className="flex flex-wrap gap-1 mt-1.5">
                      {section.content?.toLowerCase().includes('figure') && (
                        <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold uppercase tracking-wide"
                          style={{ backgroundColor: '#ef444422', color: '#ef4444' }}>⚠ Missing Alt Text</span>
                      )}
                      {section.content?.length > 300 && (
                        <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold uppercase tracking-wide"
                          style={{ backgroundColor: '#f59e0b22', color: '#f59e0b' }}>⚠ Dense</span>
                      )}
                      {(section.content?.match(/\.\s+[A-Z]/g) || []).length > 3 && (
                        <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold uppercase tracking-wide"
                          style={{ backgroundColor: '#f59e0b22', color: '#f59e0b' }}>⚠ Long Sentences</span>
                      )}
                      {/\|/.test(section.content || '') && (
                        <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold uppercase tracking-wide"
                          style={{ backgroundColor: '#f59e0b22', color: '#f59e0b' }}>⚠ Unlabeled Table</span>
                      )}
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* RIGHT — After (greenish tint + profile styles) */}
        <div className="flex-1 min-w-0">
          <div className="rounded-t-xl px-4 py-2 font-semibold text-sm"
            style={{ backgroundColor: '#22c55e', color: '#fff' }}>
            AFTER {profileConfig.label} — Score: {afterScore !== null ? `${afterScore}/100` : '…'}
          </div>
          <div className="rounded-b-xl border border-t-0 p-4 overflow-y-auto"
            style={{ borderColor: '#22c55e44', backgroundColor: '#121a15', maxHeight: '60vh', ...afterPanelStyle }}>
            {!transformation && !loading ? (
              <p className="text-sm" style={{ color: COLORS.textSecondary }}>Transformation will appear here…</p>
            ) : !transformation && loading ? (
              <AgentStatus profile={selectedProfile} wordCount={ingestion.word_count || 500} />
            ) : displaySections.length === 0 && !loading ? (
              <p className="text-sm" style={{ color: COLORS.textSecondary }}>No transformed content.</p>
            ) : (
              displaySections.map((section, idx) => (
                <div key={idx} style={getSectionStyle(selectedProfile)}>
                  {section.heading && (
                    <h3 style={{ fontSize: selectedProfile === 'dyslexia' ? '15px' : '13px', fontWeight: 700, marginBottom: 6, color: COLORS.textPrimary }}>
                      {section.heading}
                    </h3>
                  )}
                  <p style={{ color: '#c8d8c8', margin: 0 }}>
                    {renderContent(section.content)}
                  </p>
                  {idx === 0 && issueTypeSet.size > 0 && (
                    <div className="flex flex-wrap gap-1 mt-2">
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold uppercase tracking-wide"
                        style={{ backgroundColor: '#22c55e22', color: '#22c55e' }}>✓ Resolved</span>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      </div>

    </div>
  );
}
