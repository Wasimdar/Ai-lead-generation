import { NavLink, useLocation } from 'react-router-dom';
import {
  Settings,
  LayoutGrid,
  Search,
  Mail,
  GitBranch,
  Users,
} from 'lucide-react';
import { cn } from '@/lib/utils';

const navItems = [
  { to: '/', label: 'Dashboard', icon: LayoutGrid },
  { to: '/discover', label: 'Lead Discovery', icon: Search },
  { to: '/outreach', label: 'Outreach Hub', icon: Mail },
  { to: '/leads', label: 'Lead Pipeline', icon: GitBranch },
  { to: '/crawler', label: 'Company Crawler', icon: Users },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export function AppTopNav() {
  const location = useLocation();

  return (
    <header className="fixed top-0 inset-x-0 z-40 bg-white/95 backdrop-blur-md border-b border-slate-200">
      <div className="max-w-8xl mx-auto px-6 h-16 flex items-center justify-between">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <img
            src="/logo.png"
            alt="LeadMiner AI"
            className="w-9 h-9 object-contain flex-shrink-0"
          />
          <div className="flex flex-col leading-tight">
            <span className="font-bold text-slate-900 text-lg">LeadMiner AI</span>
            <span className="text-[10px] text-slate-500 font-medium">AI-powered lead discovery & outreach</span>
          </div>
        </div>

        {/* Primary nav - Centered */}
        <nav className="hidden lg:flex items-center gap-2 flex-1 justify-center">
          {navItems.map((item) => {
            const isActive =
              location.pathname === item.to ||
              (item.to !== '/' && location.pathname.startsWith(item.to));
            const Icon = item.icon;

            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={cn(
                  'px-4 py-2.5 rounded-lg text-sm font-semibold transition-all flex items-center gap-2',
                  isActive
                    ? 'bg-gradient-to-r from-orange-500 via-orange-400 to-purple-600 text-white shadow-sm'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
                )}
              >
                <Icon className={cn('w-4 h-4', isActive ? 'text-white' : 'text-slate-500')} />
                {item.label}
              </NavLink>
            );
          })}
        </nav>

        {/* Spacer to balance layout (matches brand width) */}
        <div className="hidden lg:block w-[200px]" aria-hidden />
      </div>
    </header>
  );
}

