import { Lead, PriorityLevel } from '@/types/leads';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';

interface DashboardLeadCardProps {
  lead: Lead;
  index?: number;
}

const priorityColors: Record<PriorityLevel, string> = {
  High: 'bg-red-500/90 text-white',
  Medium: 'bg-amber-500/90 text-white',
  Exploratory: 'bg-slate-400/90 text-white',
};

const avatarGradients = [
  'from-purple-500 to-blue-600',
  'from-orange-500 to-pink-500',
  'from-purple-500 to-blue-600',
  'from-orange-500 to-pink-500',
];

export function DashboardLeadCard({ lead, index = 0 }: DashboardLeadCardProps) {
  const navigate = useNavigate();
  const gradient = avatarGradients[index % avatarGradients.length];
  const displayScore = Math.round(Number(lead.mqlScore) || 0);
  const clampedScore = Math.min(100, Math.max(0, displayScore));
  const circumference = 2 * Math.PI * 20;
  const offset = circumference - (clampedScore / 100) * circumference;

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05 }}
      onClick={() => navigate(`/leads/${lead.id}`)}
      className="bg-white rounded-xl border border-slate-200 p-4 flex items-center gap-4 cursor-pointer hover:shadow-md hover:border-slate-300 transition-all"
    >
      <div
        className={cn(
          'w-12 h-12 rounded-full flex items-center justify-center text-white text-lg font-bold flex-shrink-0 bg-gradient-to-br',
          gradient,
        )}
      >
        {lead.companyName.charAt(0)}
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 flex-wrap">
          <h3 className="font-semibold text-slate-900 truncate">{lead.companyName}</h3>
          <Badge className={cn('text-xs flex-shrink-0', priorityColors[lead.priority])}>
            {lead.priority}
          </Badge>
        </div>
        <p className="text-xs text-slate-500 mt-0.5">
          {lead.industry} • {lead.geography}
        </p>
      </div>
      <div className="flex flex-col items-center flex-shrink-0">
        <div className="relative w-14 h-14">
          <svg className="w-14 h-14 -rotate-90" viewBox="0 0 56 56">
            <circle
              cx="28"
              cy="28"
              r="20"
              fill="none"
              stroke="rgb(226 232 240)"
              strokeWidth="4"
            />
            <circle
              cx="28"
              cy="28"
              r="20"
              fill="none"
              stroke={`url(#scoreGradient-${lead.id})`}
              strokeWidth="4"
              strokeDasharray={circumference}
              strokeDashoffset={offset}
              strokeLinecap="round"
            />
            <defs>
              <linearGradient id={`scoreGradient-${lead.id}`} x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stopColor="#F59E0B" />
                <stop offset="100%" stopColor="#8B5CF6" />
              </linearGradient>
            </defs>
          </svg>
          <div className="absolute inset-0 flex items-center justify-center">
            <span className="text-sm font-bold text-slate-900">{displayScore}</span>
          </div>
        </div>
      </div>
    </motion.div>
  );
}
