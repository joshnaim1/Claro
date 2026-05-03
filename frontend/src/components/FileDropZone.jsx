import { useRef, useState } from 'react';
import { BRAND } from '../utils/constants';

export default function FileDropZone({ onFile }) {
  const [dragOver, setDragOver] = useState(false);
  const [error, setError] = useState(null);
  const inputRef = useRef(null);

  function handleDragOver(e) {
    e.preventDefault();
    setDragOver(true);
    setError(null);
  }

  function handleDragLeave() {
    setDragOver(false);
  }

  function handleDrop(e) {
    e.preventDefault();
    setDragOver(false);

    const file = e.dataTransfer.files[0];
    if (!file) return;

    if (file.type !== 'application/pdf') {
      setError('Only PDF files are accepted');
      return;
    }

    setError(null);
    onFile(file);
  }

  function handleClick() {
    inputRef.current?.click();
  }

  function handleFileChange(e) {
    const file = e.target.files[0];
    if (!file) return;

    if (file.type !== 'application/pdf') {
      setError('Only PDF files are accepted');
      return;
    }

    setError(null);
    onFile(file);
    e.target.value = '';
  }

  const borderColor = error
    ? '#ef4444'
    : dragOver
      ? BRAND.purple
      : '#2a2a2a';

  return (
    <div
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      onClick={handleClick}
      className="flex flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed p-10 cursor-pointer transition-colors"
      style={{ borderColor }}
    >
      <span className="text-4xl opacity-60">📄</span>
      <p className="text-sm font-medium" style={{ color: '#f8fafc' }}>
        Drag &amp; drop a PDF here
      </p>
      <p className="text-xs" style={{ color: '#94a3b8' }}>
        or click to browse
      </p>
      {error && (
        <p className="text-xs mt-1" style={{ color: '#ef4444' }}>
          {error}
        </p>
      )}
      <input
        ref={inputRef}
        type="file"
        accept="application/pdf"
        onChange={handleFileChange}
        className="hidden"
      />
    </div>
  );
}
