import { Lead, PriorityLevel } from '@/types/leads';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Building2, MapPin, TrendingUp, ExternalLink } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';

interface LeadCardProps {
  lead: Lead;
  index?: number;
}

const priorityColors: Record<PriorityLevel, string> = {
  High: 'bg-priority-high/10 text-priority-high border-priority-high/20',
  Medium: 'bg-priority-medium/10 text-priority-medium border-priority-medium/20',
  Exploratory: 'bg-priority-exploratory/10 text-priority-exploratory border-priority-exploratory/20',
};

const mqlTagColors: Record<string, string> = {
  'Cold Lead': 'bg-muted text-muted-foreground',
  'Warm Lead': 'bg-warning/10 text-warning',
  'High-Intent Prospect': 'bg-success/10 text-success',
};

export function LeadCard({ lead, index = 0 }: LeadCardProps) {
  const navigate = useNavigate();

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05 }}
      onClick={() => navigate(`/leads/${lead.id}`)}
      className="bg-card border border-border rounded-xl p-5 cursor-pointer hover:shadow-card-hover hover:border-primary/20 transition-all duration-200 group"
    >
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg gradient-primary flex items-center justify-center text-sm font-bold text-primary-foreground">
            {lead.companyName.charAt(0)}
          </div>
          <div>
            <h3 className="font-display font-semibold text-foreground group-hover:text-primary transition-colors">
              {lead.companyName}
            </h3>
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              <Building2 className="w-3 h-3" /> {lead.industry}
              <MapPin className="w-3 h-3 ml-1" /> {lead.geography}
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Badge className={cn("text-xs border", priorityColors[lead.priority])}>
            {lead.priority}
          </Badge>
          <ExternalLink className="w-4 h-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
        </div>
      </div>

      <p className="text-sm text-muted-foreground line-clamp-2 mb-3">{lead.description}</p>

      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Badge variant="outline" className={cn("text-xs", mqlTagColors[lead.mqlTag])}>
            {lead.mqlTag}
          </Badge>
          <span className="text-xs text-muted-foreground flex items-center gap-1">
            <TrendingUp className="w-3 h-3" /> MQL: {Math.round(lead.mqlScore)}
          </span>
        </div>
        <div className="flex items-center gap-1">
          <span className="text-xs text-muted-foreground">
            {lead.signals.length} signals · {lead.decisionMakers.length} contacts
          </span>
        </div>
      </div>
    </motion.div>
  );
}
