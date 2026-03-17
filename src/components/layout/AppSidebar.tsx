import { NavLink, useLocation } from 'react-router-dom';
import { 
  LayoutDashboard, Search, Users, Mail, GitBranch, Settings, 
  Zap, ChevronLeft, ChevronRight, Globe
} from 'lucide-react';
import { useState } from 'react';
import { cn } from '@/lib/utils';

const navItems = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/discover', icon: Search, label: 'Lead Discovery' },
  { to: '/leads', icon: Users, label: 'Lead Pipeline' },
  { to: '/outreach', icon: Mail, label: 'Outreach' },
  { to: '/crawler', icon: Globe, label: 'Company Crawler' },
  { to: '/settings', icon: Settings, label: 'Settings' },
];

export function AppSidebar() {
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();

  return (
    <aside className={cn(
      "fixed left-0 top-0 h-screen flex flex-col bg-sidebar border-r border-sidebar-border transition-all duration-300 z-50",
      collapsed ? "w-16" : "w-64"
    )}>
      <div className="relative w-8 h-8 flex-shrink-0">
        <div className="absolute inset-0 rounded-lg bg-gradient-to-br from-orange-500 via-rose-500 to-orange-600 shadow-lg shadow-orange-500/30" />
        <div className="absolute inset-0 rounded-lg flex items-center justify-center">
          {/* Custom pick/mine icon feel using Zap */}
          <Zap className="w-4 h-4 text-white drop-shadow-sm" strokeWidth={2.5} />
        </div>
        {/* Subtle glow pulse */}
        <div className="absolute inset-0 rounded-lg bg-gradient-to-br from-orange-400 to-rose-500 opacity-0 animate-ping" 
            style={{ animationDuration: '3s' }} />
      </div>

      <nav className="flex-1 py-4 space-y-1 px-2">
        {navItems.map((item) => {
          const isActive = location.pathname === item.to || 
            (item.to !== '/' && location.pathname.startsWith(item.to));
          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={cn(
                "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200",
                isActive
                  ? "bg-sidebar-accent text-sidebar-primary shadow-glow"
                  : "text-sidebar-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground"
              )}
            >
              <item.icon className="w-5 h-5 flex-shrink-0" />
              {!collapsed && <span>{item.label}</span>}
            </NavLink>
          );
        })}
      </nav>

      <button
        onClick={() => setCollapsed(!collapsed)}
        className="flex items-center justify-center h-12 border-t border-sidebar-border text-sidebar-foreground hover:text-sidebar-accent-foreground transition-colors"
      >
        {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
      </button>
    </aside>
  );
}
