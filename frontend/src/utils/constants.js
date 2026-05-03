export const API_BASE_URL = 'http://localhost:8000';

export const SEVERITY_COLORS = {
  critical: '#ef4444',  // red
  high: '#f59e0b',      // amber/yellow
  medium: '#f59e0b',    // yellow/amber
  low: '#6b7280',       // gray
};

export const BRAND = {
  purple: '#7C5CFC',
  cyan: '#2ABDE8',
  gradient: 'linear-gradient(135deg, #7C5CFC, #2ABDE8)',
};

export const COLORS = {
  bg: '#0f172a',
  bgDark: '#1a1a1a',
  bgSidebar: '#141414',
  border: '#2a2a2a',
  success: '#22c55e',
  error: '#ef4444',
  warning: '#f59e0b',
  textPrimary: '#f8fafc',
  textSecondary: '#94a3b8',
};

export const PROFILES = {
  dyslexia: {
    label: 'Dyslexia',
    icon: 'Aa',
    color: '#7C5CFC',
    key: 'dyslexia',
  },
  low_vision: {
    label: 'Low Vision',
    icon: '👁',
    color: '#E8872A',
    key: 'low_vision',
  },
  cognitive_adhd: {
    label: 'Cognitive / ADHD',
    icon: '🧠',
    color: '#2ABDE8',
    key: 'cognitive_adhd',
  },
  screen_reader: {
    label: 'Screen Reader',
    icon: '🔊',
    color: '#44B86C',
    key: 'screen_reader',
  },
};

export const AGENT_COLORS = {
  ingestion: '#3b82f6',    // blue
  diagnosis: '#ef4444',     // red
  transformation: '#22c55e', // green
  profile: '#7C5CFC',       // purple
};
