import { Lead, PriorityLevel } from '@/types/leads';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Sparkles, TrendingUp, ArrowRight, Mail, Plus } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { toast } from 'sonner';
import { MQLScoreGauge } from '@/components/outreach/MQLScoreGauge';
import { CompanyLogo } from '@/components/leads/CompanyLogo';

interface DiscoveryLeadCardProps {
  lead: Lead;
  index?: number;
}

const priorityColors: Record<PriorityLevel, string> = {
  High: 'bg-red-500/90 text-white',
  Medium: 'bg-amber-500/90 text-white',
  Exploratory: 'bg-slate-400/90 text-white',
};

const companySizeLabel: Record<string, string> = {
  Startup: 'Startup',
  SMB: 'SMB',
  'Mid-Market': 'Mid-Market (200-500)',
  Enterprise: 'Enterprise (1000+)',
};

export function DiscoveryLeadCard({ lead, index = 0 }: DiscoveryLeadCardProps) {
  const navigate = useNavigate();

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05 }}
      className="rounded-2xl border border-slate-200 bg-white shadow-sm hover:shadow-md transition-shadow overflow-hidden"
    >
      <div className="p-6 space-y-5">
        {/* Company Header */}
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3 min-w-0">
            <CompanyLogo companyName={lead.companyName} website={lead.website} size="md" className="rounded-full" />
            <div className="min-w-0">
              <h3 className="font-display font-bold text-slate-900 text-lg truncate">
                {lead.companyName}
              </h3>
              <p className="text-sm text-slate-500 mt-1">
                {lead.industry} · {companySizeLabel[lead.companySize] || lead.companySize} · {lead.geography}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3 flex-shrink-0">
            <Badge className={cn("text-xs font-medium rounded-full px-2.5 py-0.5", priorityColors[lead.priority])}>
              {lead.priority} Priority
            </Badge>
            <div className="flex flex-col items-center">
              <MQLScoreGauge score={lead.mqlScore} tag={lead.mqlTag} size="sm" />
            </div>
          </div>
        </div>

        {/* AI-Detected Opportunity */}
        <div className="rounded-lg bg-amber-50/80 border border-amber-200/60 p-4">
          <div className="flex items-start gap-3">
            <Sparkles className="w-4 h-4 text-amber-600 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-xs font-semibold text-amber-800">AI-Detected Opportunity</p>
              <p className="text-sm text-slate-700 mt-1 leading-relaxed">{lead.outreachAngle || lead.description}</p>
            </div>
          </div>
        </div>

        {/* Key Signals - two columns per Figma */}
        {lead.signals.length > 0 && (
          <div>
            <p className="text-xs font-semibold text-slate-600 mb-3">Key Signals</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {lead.signals.slice(0, 4).map((signal) => (
                <span
                  key={signal.id}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-emerald-50 text-emerald-800 text-xs font-medium border border-emerald-200/60"
                >
                  <TrendingUp className="w-3 h-3 text-emerald-600 flex-shrink-0" />
                  {signal.title}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Action Buttons - consistent spacing */}
        <div className="flex flex-wrap items-center gap-3 pt-2">
          <Button
            size="sm"
            className="bg-[#FF9800] hover:bg-[#F57C00] text-white gap-1.5 rounded-lg"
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
            className="border-slate-200 text-slate-700 hover:bg-slate-50 gap-1.5 rounded-lg"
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
            className="border-slate-200 text-slate-700 hover:bg-slate-50 gap-1.5 rounded-lg"
            onClick={(e) => {
              e.stopPropagation();
              navigate('/leads');
              toast.success(`${lead.companyName} is in your pipeline`, {
                description: 'Open Lead Pipeline to manage stages (New → Contacted → Qualified).',
              });
            }}
          >
            <Plus className="w-3.5 h-3.5" /> Add to Pipeline
          </Button>
        </div>
      </div>
    </motion.div>
  );
}

