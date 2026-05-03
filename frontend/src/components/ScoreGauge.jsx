import { useEffect, useState } from 'react';

function getColor(score) {
  if (score <= 33) return '#ef4444';
  if (score <= 66) return '#f59e0b';
  return '#22c55e';
}

const RADIUS = 52;
const STROKE = 8;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;
const SIZE = (RADIUS + STROKE) * 2;

export default function ScoreGauge({ score, label, animateFrom = 0 }) {
  const [displayScore, setDisplayScore] = useState(animateFrom);

  useEffect(() => {
    // Small delay to trigger CSS transition on mount
    const timer = setTimeout(() => setDisplayScore(score), 50);
    return () => clearTimeout(timer);
  }, [score]);

  const progress = displayScore / 100;
  const offset = CIRCUMFERENCE * (1 - progress);
  const color = getColor(displayScore);

  return (
    <div className="flex flex-col items-center gap-2">
      <svg width={SIZE} height={SIZE} className="transform -rotate-90">
        {/* Background circle */}
        <circle
          cx={SIZE / 2}
          cy={SIZE / 2}
          r={RADIUS}
          fill="none"
          stroke="#2a2a2a"
          strokeWidth={STROKE}
        />
        {/* Progress circle */}
        <circle
          cx={SIZE / 2}
          cy={SIZE / 2}
          r={RADIUS}
          fill="none"
          stroke={color}
          strokeWidth={STROKE}
          strokeLinecap="round"
          strokeDasharray={CIRCUMFERENCE}
          strokeDashoffset={offset}
          style={{ transition: 'stroke-dashoffset 1.5s ease-out, stroke 0.5s ease' }}
        />
      </svg>
      {/* Score number centered over the SVG */}
      <div
        className="flex items-center justify-center"
        style={{ marginTop: -SIZE / 2 - 14, height: 0 }}
      >
        <span
          className="text-2xl font-bold"
          style={{ color }}
        >
          {Math.round(displayScore)}
        </span>
      </div>
      {/* Label below */}
      <p className="text-[11px] mt-4 text-center whitespace-nowrap" style={{ color: '#94a3b8' }}>
        {label}
      </p>
    </div>
  );
}
