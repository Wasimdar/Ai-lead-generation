import { Lead, PriorityLevel } from '@/types/leads';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Building2, Briefcase, Globe, Sparkles, TrendingUp, ArrowRight, Mail, Plus } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { MQLScoreGauge } from '@/components/outreach/MQLScoreGauge';

interface DiscoveryLeadCardProps {
  lead: Lead;
  index?: number;
}

const priorityColors: Record<PriorityLevel, string> = {
  High: 'bg-red-500/90 text-white',
  Medium: 'bg-amber-500/90 text-white',
  Exploratory: 'bg-slate-400/90 text-white',
};

export function DiscoveryLeadCard({ lead, index = 0 }: DiscoveryLeadCardProps) {
  const navigate = useNavigate();

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05 }}
      className="rounded-2xl p-[1px] bg-gradient-to-b from-purple-500 via-purple-400 to-orange-500 shadow-[0_8px_30px_rgb(0,0,0,0.04)] hover:shadow-[0_8px_30px_rgb(0,0,0,0.08)] transition-all duration-200 overflow-hidden"
    >
      <div className="bg-white rounded-2xl p-6 space-y-4">
        {/* Company Header */}
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3 min-w-0">
            <div className="w-12 h-12 rounded-full bg-gradient-to-br from-purple-500 to-purple-600 flex items-center justify-center text-white text-lg font-bold flex-shrink-0">
              {lead.companyName.charAt(0)}
            </div>
            <div className="min-w-0">
              <h3 className="font-display font-bold text-slate-900 text-lg truncate">
                {lead.companyName}
              </h3>
              <div className="flex items-center gap-2 text-sm text-slate-500 mt-0.5 flex-wrap">
                <span className="flex items-center gap-1">
                  <Briefcase className="w-3.5 h-3.5" /> {lead.industry}
                </span>
                <span className="flex items-center gap-1">
                  <Building2 className="w-3.5 h-3.5" /> Enterprise (1000+)
                </span>
                <span className="flex items-center gap-1">
                  <Globe className="w-3.5 h-3.5" /> {lead.geography}
                </span>
              </div>
            </div>
          </div>
          <div className="flex items-center gap-3 flex-shrink-0">
            <Badge className={cn("text-xs font-medium", priorityColors[lead.priority])}>
              {lead.priority} Priority
            </Badge>
            <div className="flex flex-col items-center">
              <MQLScoreGauge score={lead.mqlScore} tag={lead.mqlTag} size="sm" />
            </div>
          </div>
        </div>

        {/* AI-Detected Opportunity */}
        <div className="rounded-lg bg-amber-50/80 border border-amber-200/60 p-3">
          <div className="flex items-start gap-2">
            <Sparkles className="w-4 h-4 text-amber-600 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-xs font-semibold text-amber-800">AI-Detected Opportunity</p>
              <p className="text-sm text-slate-700 mt-0.5">{lead.outreachAngle || lead.description}</p>
            </div>
          </div>
        </div>

        {/* Key Signals */}
        {lead.signals.length > 0 && (
          <div>
            <p className="text-xs font-semibold text-slate-600 mb-2">Key Signals</p>
            <div className="flex flex-wrap gap-2">
              {lead.signals.slice(0, 4).map((signal) => (
                <span
                  key={signal.id}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-emerald-50 text-emerald-800 text-xs font-medium border border-emerald-200/60"
                >
                  <TrendingUp className="w-3 h-3 text-emerald-600" />
                  {signal.title}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Action Buttons */}
        <div className="flex items-center gap-2 pt-2">
          <Button
            size="sm"
            className="bg-orange-500 hover:bg-orange-600 text-white gap-1.5"
            onClick={(e) => {
              e.stopPropagation();
              navigate(`/leads/${lead.id}`);
            }}
          >
            View Details <ArrowRight className="w-3.5 h-3.5" />
          </Button>
          <Button
            variant="outline"
            size="sm"
            className="border-slate-200 text-slate-700 hover:bg-slate-50 gap-1.5"
            onClick={(e) => {
              e.stopPropagation();
              navigate(`/outreach`);
            }}
          >
            <Mail className="w-3.5 h-3.5" /> Generate Outreach
          </Button>
          <Button
            variant="outline"
            size="sm"
            className="border-slate-200 text-slate-700 hover:bg-slate-50 gap-1.5"
            onClick={(e) => e.stopPropagation()}
          >
            <Plus className="w-3.5 h-3.5" /> Add to Pipeline
          </Button>
        </div>
      </div>
    </motion.div>
  );
}

