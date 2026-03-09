import { NavLink, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  Search,
  Users,
  Mail,
  Globe,
  Settings,
  Zap,
} from 'lucide-react';
import { cn } from '@/lib/utils';

const navItems = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/discover', icon: Search, label: 'Lead Discovery' },
  { to: '/leads', icon: Users, label: 'Lead Pipeline' },
  { to: '/outreach', icon: Mail, label: 'Outreach Hub' },
  { to: '/crawler', icon: Globe, label: 'Company Crawler' },
  { to: '/settings', icon: Settings, label: 'Settings' },
];

export function AppTopNav() {
  const location = useLocation();

  return (
    <header className="fixed top-0 inset-x-0 z-40 border-b border-border/80 bg-background/95 backdrop-blur-md shadow-sm">
      <div className="max-w-8xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-6">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl gradient-primary flex items-center justify-center shadow-md">
            <Zap className="w-4 h-4 text-primary-foreground" />
          </div>
          <div className="flex flex-col">
            <span className="font-display font-semibold text-sm tracking-wide">
              LeadMiner AI
            </span>
            <span className="text-[11px] text-muted-foreground">
              AI-powered lead discovery & outreach
            </span>
          </div>
        </div>

        {/* Primary nav */}
        <nav className="hidden md:flex items-center gap-1 rounded-full bg-muted px-2 py-1.5 border border-border/80 shadow-md">
          {navItems.map((item) => {
            const isActive =
              location.pathname === item.to ||
              (item.to !== '/' && location.pathname.startsWith(item.to));

            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={cn(
                  'flex items-center gap-2 px-4 py-1.5 rounded-full text-xs font-semibold tracking-wide transition-all',
                  isActive
                    ? 'bg-primary text-primary-foreground shadow-md'
                    : 'text-muted-foreground hover:text-foreground hover:bg-background'
                )}
              >
                <item.icon className="w-4 h-4" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        {/* Compact nav for mobile */}
        <nav className="flex md:hidden items-center gap-1">
          {navItems.map((item) => {
            const isActive =
              location.pathname === item.to ||
              (item.to !== '/' && location.pathname.startsWith(item.to));
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={cn(
                  'w-9 h-9 rounded-full flex items-center justify-center text-muted-foreground hover:text-primary transition-colors border border-transparent',
                  isActive && 'bg-primary/10 text-primary border-primary/40'
                )}
              >
                <item.icon className="w-4 h-4" />
              </NavLink>
            );
          })}
        </nav>
      </div>
    </header>
  );
}

