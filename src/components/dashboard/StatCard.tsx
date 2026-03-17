import { cn } from '@/lib/utils';
import { LucideIcon } from 'lucide-react';
import { motion } from 'framer-motion';

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: LucideIcon;
  trend?: { value: number; positive: boolean };
  variant?: 'default' | 'primary' | 'accent' | 'warning';
  iconColor?: 'blue' | 'red' | 'purple' | 'green';
}

const variantStyles = {
  default: 'bg-white',
  primary: 'bg-[#4F46E5] text-white',
  accent: 'bg-orange-500 text-white',
  warning: 'bg-yellow-500 text-white',
};

const iconBgStyles: Record<string, string> = {
  default: 'bg-slate-100 text-slate-600',
  primary: 'bg-white/20 text-white',
  accent: 'bg-white/20 text-white',
  warning: 'bg-white/20 text-white',
  blue: 'bg-blue-100 text-blue-600',
  red: 'bg-red-100 text-red-600',
  purple: 'bg-purple-100 text-purple-600',
  green: 'bg-emerald-100 text-emerald-600',
};

export function StatCard({ title, value, subtitle, icon: Icon, trend, variant = 'default', iconColor }: StatCardProps) {
  const isDark = variant !== 'default';
  const iconStyle = iconColor ? iconBgStyles[iconColor] : iconBgStyles[variant];

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className={cn(
        "rounded-2xl border border-slate-200/60 p-6 shadow-[0_8px_30px_rgb(0,0,0,0.04)] hover:shadow-[0_8px_30px_rgb(0,0,0,0.08)] transition-all duration-300",
        variantStyles[variant]
      )}
    >
      <div className="flex items-start justify-between">
        <div className="space-y-1">
          <p className={cn("text-xs font-semibold uppercase tracking-wider", isDark ? "text-white/80" : "text-slate-500")}>
            {title}
          </p>
          <div className="flex items-baseline gap-2">
            <p className="text-3xl font-bold">{value}</p>
            {trend && (
              <span className={cn("text-xs font-bold px-1.5 py-0.5 rounded flex items-center gap-0.5",
                isDark ? "bg-white/20 text-white" : "bg-emerald-100 text-emerald-700")}>
                <span>{trend.positive ? '↑' : '↓'}</span> {Math.abs(trend.value)}%
              </span>
            )}
          </div>
          {subtitle && <p className={cn("text-[10px]", isDark ? "text-white/60" : "text-slate-400")}>{subtitle}</p>}
        </div>
        <div className={cn("w-10 h-10 rounded-xl flex items-center justify-center", iconStyle)}>
          <Icon className="w-5 h-5" />
        </div>
      </div>
    </motion.div>
  );
}
