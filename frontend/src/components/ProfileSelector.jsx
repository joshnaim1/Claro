import { PROFILES } from '../utils/constants';

const profileKeys = ['dyslexia', 'low_vision', 'cognitive_adhd', 'screen_reader'];

export default function ProfileSelector({ selectedProfile, onSelect }) {
  return (
    <div className="flex gap-3">
      {profileKeys.map((key) => {
        const profile = PROFILES[key];
        const isSelected = selectedProfile === key;

        return (
          <button
            key={key}
            onClick={() => onSelect(key)}
            className="flex flex-col items-center gap-2 px-4 py-3 rounded-xl flex-1 min-w-[120px] relative overflow-hidden"
            style={{
              border: `2px solid ${isSelected ? profile.color : '#2a2a2a'}`,
              backgroundColor: isSelected ? `${profile.color}20` : 'transparent',
              boxShadow: isSelected ? `0 0 12px ${profile.color}40` : 'none',
              transition: 'all 0.2s ease',
              cursor: 'pointer',
            }}
            onMouseEnter={(e) => {
              if (!isSelected) {
                e.currentTarget.style.borderColor = `${profile.color}80`;
                e.currentTarget.style.backgroundColor = `${profile.color}0d`;
                e.currentTarget.style.boxShadow = `0 0 8px ${profile.color}30`;
              }
            }}
            onMouseLeave={(e) => {
              if (!isSelected) {
                e.currentTarget.style.borderColor = '#2a2a2a';
                e.currentTarget.style.backgroundColor = 'transparent';
                e.currentTarget.style.boxShadow = 'none';
              }
            }}
          >
            <span className="text-2xl">{profile.icon}</span>
            <span
              className="text-xs font-medium"
              style={{
                color: isSelected ? profile.color : '#94a3b8',
                transition: 'color 0.2s ease',
              }}
            >
              {profile.label}
            </span>
          </button>
        );
      })}
    </div>
  );
}
