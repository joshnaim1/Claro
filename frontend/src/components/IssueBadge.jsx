import { SEVERITY_COLORS } from '../utils/constants';

export default function IssueBadge({ severity }) {
  const color = SEVERITY_COLORS[severity] || '#6b7280';

  return (
    <span
      className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold uppercase tracking-wide"
      style={{
        backgroundColor: `${color}22`,
        color,
      }}
    >
      {severity}
    </span>
  );
}
