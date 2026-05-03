import { NavLink } from 'react-router-dom';
import { useDocumentContext } from '../utils/documentContext';
import { BRAND, COLORS } from '../utils/constants';

export default function Sidebar() {
  const { lastDocumentId } = useDocumentContext();

  const navItems = [
    { label: 'Upload', icon: '📤', to: '/' },
    {
      label: 'Scan Results',
      icon: '🔍',
      to: lastDocumentId ? `/scan/${lastDocumentId}` : null,
    },
    {
      label: 'Transform',
      icon: '⚡',
      to: lastDocumentId ? `/transform/${lastDocumentId}` : null,
    },
    { label: 'Insights', icon: '📊', to: '/insights' },
  ];

  return (
    <aside
      className="fixed top-0 left-0 h-screen w-[200px] flex flex-col border-r z-10"
      style={{ backgroundColor: COLORS.bgSidebar, borderColor: COLORS.border }}
    >
      {/* Logo */}
      <div className="px-4 pt-6 pb-4">
        <img src="/claro-logo.png" alt="Claro" className="w-full max-w-[160px] h-auto mb-2" />
        <p
          className="text-xs leading-snug mt-1"
          style={{ color: COLORS.textSecondary }}
        >
          Making every document clear for every student
        </p>
      </div>

      {/* Navigation */}
      <nav className="flex-1 flex flex-col gap-1 px-2 mt-2">
        {navItems.map((item) => {
          // Disabled state for items that need a document_id but don't have one
          if (!item.to) {
            return (
              <div
                key={item.label}
                className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm cursor-not-allowed opacity-40"
                style={{ color: COLORS.textSecondary }}
                title="Process a document first"
              >
                <span className="text-base">{item.icon}</span>
                <span>{item.label}</span>
              </div>
            );
          }

          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition-colors ${
                  isActive ? 'font-medium' : 'hover:opacity-80'
                }`
              }
              style={({ isActive }) => ({
                backgroundColor: isActive ? `${BRAND.purple}22` : 'transparent',
                color: isActive ? BRAND.purple : COLORS.textSecondary,
              })}
            >
              <span className="text-base">{item.icon}</span>
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>
    </aside>
  );
}
