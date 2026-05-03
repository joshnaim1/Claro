import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import useApi from '../hooks/useApi';
import FileDropZone from '../components/FileDropZone';
import ProfileSelector from '../components/ProfileSelector';
import { addTraces, markUploadStart } from '../utils/traceStore';
import { addDocument } from '../utils/documentHistory';
import { useDocumentContext } from '../utils/documentContext';
import { COLORS, BRAND, AGENT_COLORS } from '../utils/constants';

/** Multi-agent live trace shown while processing */
function AgentTraceDisplay({ traces, loading }) {
  const [visible, setVisible] = useState([]);
  const prevLen = useRef(0);

  // Stagger-reveal trace entries as they arrive
  useEffect(() => {
    if (!traces || traces.length === 0) { setVisible([]); prevLen.current = 0; return; }
    const newEntries = traces.slice(prevLen.current);
    if (newEntries.length === 0) return;
    const start = prevLen.current;
    newEntries.forEach((_, i) => {
      setTimeout(() => setVisible(traces.slice(0, start + i + 1)), i * 120);
    });
    prevLen.current = traces.length;
  }, [traces]);

  // Simulated steps shown while waiting for the real response
  const [simStep, setSimStep] = useState(0);
  const simSteps = [
    { agent: 'ingestion', msg: 'Extracting document content…' },
    { agent: 'ingestion', msg: 'Detecting sections and structure…' },
    { agent: 'diagnosis', msg: 'Sending to Claude via Bedrock…' },
    { agent: 'diagnosis', msg: 'Analyzing WCAG 2.2 compliance…' },
    { agent: 'diagnosis', msg: 'Identifying accessibility barriers…' },
    { agent: 'profile', msg: 'Updating steering file preferences…' },
  ];

  useEffect(() => {
    if (!loading) return;
    const t = setInterval(() => setSimStep(s => Math.min(s + 1, simSteps.length - 1)), 4500);
    return () => clearInterval(t);
  }, [loading]);

  // Show real traces if available, otherwise show simulated steps
  const displayEntries = visible.length > 0 ? visible : (loading ? simSteps.slice(0, simStep + 1) : []);

  if (!loading && displayEntries.length === 0) return null;

  return (
    <div className="rounded-xl border mt-4 overflow-hidden"
      style={{ borderColor: COLORS.border, backgroundColor: '#0f0f0f' }}>
      <div className="px-3 py-2 border-b flex items-center gap-2"
        style={{ borderColor: COLORS.border, backgroundColor: '#0a0a0a' }}>
        <span className="w-2 h-2 rounded-full animate-pulse" style={{ backgroundColor: '#22c55e' }} />
        <span className="text-xs font-semibold" style={{ color: COLORS.textSecondary }}>
          Multi-Agent Pipeline
        </span>
        {loading && (
          <span className="ml-auto text-[10px] px-2 py-0.5 rounded-full"
            style={{ backgroundColor: '#7C5CFC22', color: '#7C5CFC' }}>
            Running…
          </span>
        )}
      </div>
      <div className="p-3 flex flex-col gap-1.5 max-h-52 overflow-y-auto"
        style={{ fontFamily: 'ui-monospace, monospace' }}>
        {displayEntries.map((entry, i) => {
          const color = AGENT_COLORS[entry.agent] || COLORS.textSecondary;
          const agentLabel = (entry.agent || '').charAt(0).toUpperCase() + (entry.agent || '').slice(1) + ' Agent';
          const isLast = i === displayEntries.length - 1 && loading;
          return (
            <div key={i} className="flex items-start gap-2 text-[12px] leading-relaxed"
              style={{ opacity: isLast ? 1 : 0.85 }}>
              <span className="font-semibold flex-shrink-0" style={{ color }}>
                [{agentLabel}]
              </span>
              <span style={{ color: isLast ? '#e2e8f0' : '#94a3b8' }}>
                {entry.msg || entry.action}
              </span>
              {isLast && (
                <span className="ml-1 animate-pulse" style={{ color }}>▋</span>
              )}
              {entry.elapsed && (
                <span className="ml-auto flex-shrink-0 text-[10px]" style={{ color: COLORS.textSecondary }}>
                  {entry.elapsed}
                </span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default function UploadScreen() {
  const navigate = useNavigate();
  const { loading, error, request } = useApi();
  const { setLastDocumentId, setLastDocumentData, setLastProcessingTime, addToScanHistory } = useDocumentContext();

  const [selectedProfile, setSelectedProfile] = useState('dyslexia');
  const [file, setFile] = useState(null);
  const [textInput, setTextInput] = useState('');
  const [urlInput, setUrlInput] = useState('');
  const [liveTraces, setLiveTraces] = useState([]);

  const hasInput = file || textInput.trim() || urlInput.trim();
  const canSubmit = hasInput && selectedProfile && !loading;

  async function handleSubmit() {
    const formData = new FormData();
    if (file) formData.append('file', file);
    else if (urlInput.trim()) formData.append('url', urlInput.trim());
    else if (textInput.trim()) formData.append('text', textInput.trim());
    formData.append('profile', selectedProfile);

    setLiveTraces([]);
    try {
      markUploadStart();
      const data = await request('/upload-and-process', { method: 'POST', body: formData });
      if (data.trace) { addTraces(data.trace); setLiveTraces(data.trace); }
      setLastDocumentId(data.document_id);
      setLastDocumentData(data);
      addDocument(data);
      addToScanHistory(data);
      if (data.processing_time_seconds) setLastProcessingTime(data.processing_time_seconds);
      // Go straight to Transform since user already selected a profile
      navigate(`/transform/${data.document_id}`, { state: { ...data, selectedProfile } });
    } catch { /* error set by useApi */ }
  }

  async function handleDemo(type) {
    const demoProfile = selectedProfile;
    const formData = new FormData();
    formData.append('demo', type === 'secondary' ? 'secondary' : 'true');
    formData.append('profile', demoProfile);

    setLiveTraces([]);
    try {
      markUploadStart();
      const data = await request('/upload-and-process', { method: 'POST', body: formData });
      if (data.trace) { addTraces(data.trace); setLiveTraces(data.trace); }
      setLastDocumentId(data.document_id);
      setLastDocumentData(data);
      addDocument(data);
      addToScanHistory(data);
      if (data.processing_time_seconds) setLastProcessingTime(data.processing_time_seconds);
      navigate(`/transform/${data.document_id}`, { state: { ...data, selectedProfile } });
    } catch { /* error set by useApi */ }
  }

  return (
    <div className="p-8 max-w-3xl mx-auto">
      <h1 className="text-2xl font-bold mb-6">Upload Document</h1>

      {/* File Drop Zone */}
      <div className="rounded-xl border p-6 mb-6"
        style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark }}>
        <FileDropZone onFile={(f) => setFile(f)} />
        {file && (
          <div className="mt-3 flex items-center gap-2 text-sm" style={{ color: COLORS.textSecondary }}>
            <span>📎</span>
            <span>{file.name}</span>
            <button onClick={() => setFile(null)}
              className="ml-auto text-xs px-2 py-1 rounded hover:bg-white/10 transition-colors"
              style={{ color: COLORS.error }}>Remove</button>
          </div>
        )}
      </div>

      {/* OR Divider */}
      <div className="flex items-center gap-4 mb-6">
        <div className="flex-1 h-px" style={{ backgroundColor: COLORS.border }} />
        <span className="text-sm font-medium" style={{ color: COLORS.textSecondary }}>OR</span>
        <div className="flex-1 h-px" style={{ backgroundColor: COLORS.border }} />
      </div>

      {/* Text Area */}
      <div className="rounded-xl border p-6 mb-4"
        style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark }}>
        <textarea value={textInput} onChange={(e) => setTextInput(e.target.value)}
          placeholder="Paste document text here..." rows={5}
          className="w-full bg-transparent resize-none outline-none text-sm placeholder-[#64748b]"
          style={{ color: COLORS.textPrimary }} />
      </div>

      {/* URL Input */}
      <div className="rounded-xl border p-4 mb-6"
        style={{ borderColor: COLORS.border, backgroundColor: COLORS.bgDark }}>
        <input type="url" value={urlInput} onChange={(e) => setUrlInput(e.target.value)}
          placeholder="Enter a webpage URL..."
          className="w-full bg-transparent outline-none text-sm placeholder-[#64748b]"
          style={{ color: COLORS.textPrimary }} />
      </div>

      {/* Profile Selector */}
      <div className="mb-6">
        <label className="block text-sm font-medium mb-3" style={{ color: COLORS.textSecondary }}>
          Disability Profile
        </label>
        <ProfileSelector selectedProfile={selectedProfile} onSelect={setSelectedProfile} />
      </div>

      {/* Demo Buttons */}
      <div className="flex gap-3 mb-6">
        <button onClick={() => handleDemo('primary')} disabled={loading}
          className="flex-1 px-4 py-3 rounded-xl border text-sm font-medium transition-all hover:bg-white/5 disabled:opacity-50 disabled:cursor-not-allowed"
          style={{ borderColor: BRAND.purple, color: BRAND.purple }}>
          🧪 Try Demo: CHEM 202
        </button>
        <button onClick={() => handleDemo('secondary')} disabled={loading}
          className="flex-1 px-4 py-3 rounded-xl border text-sm font-medium transition-all hover:bg-white/5 disabled:opacity-50 disabled:cursor-not-allowed"
          style={{ borderColor: BRAND.cyan, color: BRAND.cyan }}>
          📚 Try Demo: HIST 101
        </button>
      </div>

      {/* Error Display */}
      {error && (
        <div className="rounded-xl border p-4 mb-6 text-sm"
          style={{ borderColor: COLORS.error, color: COLORS.error, backgroundColor: `${COLORS.error}10` }}>
          {error}
        </div>
      )}

      {/* Submit Button */}
      <button onClick={handleSubmit} disabled={!canSubmit}
        className="w-full py-3 rounded-xl text-sm font-semibold text-white transition-all disabled:opacity-40 disabled:cursor-not-allowed"
        style={{ background: canSubmit ? BRAND.gradient : '#333' }}>
        {loading ? (
          <span className="flex items-center justify-center gap-2">
            <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
            Processing...
          </span>
        ) : 'Process Document'}
      </button>

      {/* Multi-agent trace — shows simulated steps while loading, real trace after */}
      <AgentTraceDisplay traces={liveTraces} loading={loading} />
    </div>
  );
}
