import { createContext, useContext, useState, useCallback } from 'react';

const DocumentContext = createContext({
  lastDocumentId: null,
  lastDocumentData: null,
  transformationCache: {},
  lastProcessingTime: 0,
  scanHistory: [],
  setLastDocumentId: () => {},
  setLastDocumentData: () => {},
  setTransformationCache: () => {},
  setLastProcessingTime: () => {},
  addToScanHistory: () => {},
  resetDocumentContext: () => {},
});

export function DocumentProvider({ children }) {
  const [lastDocumentId, setLastDocumentIdState] = useState(null);
  const [lastDocumentData, setLastDocumentDataState] = useState(null);
  const [transformationCache, setTransformationCacheState] = useState({});
  const [lastProcessingTime, setLastProcessingTimeState] = useState(0);
  const [scanHistory, setScanHistory] = useState([]);

  const setLastDocumentId = useCallback((id) => setLastDocumentIdState(id), []);

  const setLastDocumentData = useCallback((data) => {
    setLastDocumentDataState(data);
    setTransformationCacheState({});
  }, []);

  const setTransformationCache = useCallback((profile, result) => {
    setTransformationCacheState((prev) => ({ ...prev, [profile]: result }));
  }, []);

  const setLastProcessingTime = useCallback((t) => setLastProcessingTimeState(t), []);

  const addToScanHistory = useCallback((data) => {
    if (!data?.document_id) return;
    setScanHistory((prev) => {
      if (prev.find(d => d.document_id === data.document_id)) return prev;
      return [...prev, {
        document_id: data.document_id,
        title: data.ingestion?.title || 'Untitled Document',
        word_count: data.ingestion?.word_count || 0,
        score: data.diagnosis?.overall_score ?? null,
        issue_count: data.diagnosis?.total_issues || 0,
        severity: data.diagnosis?.severity_summary || { critical: 0, high: 0, medium: 0, low: 0 },
        timestamp: new Date().toLocaleTimeString(),
        transformedProfiles: [],  // Track which profiles have been applied
        data,
      }];
    });
  }, []);

  const markDocTransformed = useCallback((docId, profile) => {
    setScanHistory((prev) => prev.map(entry => {
      if (entry.document_id !== docId) return entry;
      const profiles = entry.transformedProfiles || [];
      if (profiles.includes(profile)) return entry;
      return { ...entry, transformedProfiles: [...profiles, profile] };
    }));
  }, []);

  const resetDocumentContext = useCallback(() => {
    setLastDocumentIdState(null);
    setLastDocumentDataState(null);
    setTransformationCacheState({});
    setLastProcessingTimeState(0);
    setScanHistory([]);
  }, []);

  return (
    <DocumentContext.Provider value={{
      lastDocumentId, lastDocumentData, transformationCache, lastProcessingTime, scanHistory,
      setLastDocumentId, setLastDocumentData, setTransformationCache, setLastProcessingTime,
      addToScanHistory, markDocTransformed, resetDocumentContext,
    }}>
      {children}
    </DocumentContext.Provider>
  );
}

export function useDocumentContext() {
  return useContext(DocumentContext);
}
