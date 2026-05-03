import { useState, useEffect, useRef } from 'react';

export default function useTrace(traces) {
  const [visibleTraces, setVisibleTraces] = useState([]);
  const prevLengthRef = useRef(0);

  useEffect(() => {
    if (!traces || traces.length === 0) {
      setVisibleTraces([]);
      prevLengthRef.current = 0;
      return;
    }

    // If new traces were added, stagger-reveal only the new ones
    const startIndex = prevLengthRef.current;
    const newTraces = traces.slice(startIndex);

    if (newTraces.length === 0) return;

    // Show existing traces immediately
    setVisibleTraces(traces.slice(0, startIndex));

    // Stagger new entries
    const timers = newTraces.map((_, i) =>
      setTimeout(() => {
        setVisibleTraces(traces.slice(0, startIndex + i + 1));
      }, (i + 1) * 100)
    );

    prevLengthRef.current = traces.length;

    return () => {
      timers.forEach(clearTimeout);
    };
  }, [traces]);

  return visibleTraces;
}
