/**
 * Document history store — accumulates all scanned documents for the session.
 * Each entry stores the full upload-and-process response keyed by document_id.
 * The Scan Results page reads from this to show a dropdown of all scanned docs.
 */

let history = []; // Array of { document_id, title, source_type, timestamp, data }

export function addDocument(data) {
  if (!data?.document_id) return;
  // Don't duplicate
  if (history.find(d => d.document_id === data.document_id)) return;
  history.push({
    document_id: data.document_id,
    title: data.ingestion?.title || 'Untitled Document',
    source_type: data.ingestion?.source_type || 'unknown',
    word_count: data.ingestion?.word_count || 0,
    score: data.diagnosis?.overall_score ?? null,
    timestamp: new Date().toLocaleTimeString(),
    data, // full response cached here
  });
}

export function getHistory() {
  return [...history];
}

export function getDocument(document_id) {
  return history.find(d => d.document_id === document_id) || null;
}

export function clearHistory() {
  history = [];
}
