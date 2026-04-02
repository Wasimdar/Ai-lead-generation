import { useEffect, useState } from 'react';
import { Lead, LeadStatus } from '@/types/leads';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { cn } from '@/lib/utils';
import { fetchCompaniesAsLeads } from '@/api/leads';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Clock,
  Mail,
  Phone,
  CheckCircle,
  XCircle,
  Search,
  Building2,
  ChevronDown,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import {
  Select,
  SelectTrigger,
  SelectContent,
  SelectItem,
  SelectValue,
} from '@/components/ui/select';

export type PipelineStage = 'New' | 'Contacted' | 'Engaged' | 'Qualified' | 'Lost';

const STAGES: { key: PipelineStage; label: string; icon: typeof Clock }[] = [
  { key: 'New', label: 'New', icon: Clock },
  { key: 'Contacted', label: 'Contacted', icon: Mail },
  { key: 'Engaged', label: 'Engaged', icon: Phone },
  { key: 'Qualified', label: 'Qualified', icon: CheckCircle },
  { key: 'Lost', label: 'Lost', icon: XCircle },
];

// Map backend status to pipeline stage
const statusToStage: Record<LeadStatus, PipelineStage> = {
  New: 'New',
  Validated: 'Qualified',
  Contacted: 'Contacted',
  Responded: 'Engaged',
  Rejected: 'Lost',
};

const priorityColors: Record<string, string> = {
  High: 'bg-red-500/90 text-white',
  Medium: 'bg-amber-500/90 text-white',
  Exploratory: 'bg-slate-400/90 text-white',
};

function PipelineLeadCard({
  lead,
  stage,
}: {
  lead: Lead;
  stage: PipelineStage;
}) {
  const navigate = useNavigate();
  const dateStr = lead.lastUpdated
    ? new Date(lead.lastUpdated).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
    : '—';

  return (
    <div
      onClick={() => navigate(`/leads/${lead.id}`)}
      className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm hover:shadow-md hover:border-slate-300 cursor-pointer transition-all"
    >
      <div className="flex items-start gap-2 mb-2">
        <Building2 className="w-4 h-4 text-slate-400 flex-shrink-0 mt-0.5" />
        <div className="min-w-0">
          <h4 className="font-semibold text-slate-900 truncate">{lead.companyName}</h4>
          <p className="text-xs text-slate-500">{lead.industry}</p>
        </div>
      </div>
      <div className="flex items-center justify-between gap-2 mb-2">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-1.5 mb-1">
            <span className="text-xs text-slate-500">MQL Score</span>
            <div className="flex-1 h-1.5 bg-slate-100 rounded-full overflow-hidden">
              <div
                className="h-full bg-purple-500 rounded-full"
                style={{ width: `${Math.min(100, Math.round(lead.mqlScore))}%` }}
              />
            </div>
            <span className="text-xs font-semibold text-slate-700">{Math.round(lead.mqlScore)}</span>
          </div>
        </div>
        <Badge className={cn('text-xs flex-shrink-0', priorityColors[lead.priority] || 'bg-slate-200 text-slate-700')}>
          {lead.priority}
        </Badge>
      </div>
      <div className="flex items-center gap-1 text-xs text-slate-500">
        <Clock className="w-3 h-3" />
        {dateStr}
      </div>
    </div>
  );
}

const LeadPipeline = () => {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [stageFilter, setStageFilter] = useState<string>('all');

  useEffect(() => {
    const load = async () => {
      try {
        setIsLoading(true);
        const fetched = await fetchCompaniesAsLeads(1000);
        setLeads(fetched);
      } catch (err) {
        console.error('Error loading leads for pipeline', err);
      } finally {
        setIsLoading(false);
      }
    };
    load();
  }, []);

  const leadsByStage = leads.reduce(
    (acc, lead) => {
      const stage = statusToStage[lead.status];
      if (!acc[stage]) acc[stage] = [];
      acc[stage].push(lead);
      return acc;
    },
    {} as Record<PipelineStage, Lead[]>,
  );

  const filteredLeadsByStage = Object.fromEntries(
    Object.entries(leadsByStage).map(([stage, stageLeads]) => {
      const filtered = stageLeads.filter(
        (l) =>
          !searchQuery ||
          l.companyName.toLowerCase().includes(searchQuery.toLowerCase()) ||
          l.industry.toLowerCase().includes(searchQuery.toLowerCase()),
      );
      return [stage, filtered];
    }),
  ) as Record<PipelineStage, Lead[]>;

  const stageCounts = STAGES.reduce(
    (acc, { key }) => {
      acc[key] = (filteredLeadsByStage[key] || []).length;
      return acc;
    },
    {} as Record<PipelineStage, number>,
  );

  return (
    <div className="p-8 max-w-8xl mx-auto space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-3xl font-bold text-slate-900">Sales Pipeline</h1>
        <p className="text-slate-500 mt-1">Track and manage your lead progression</p>
      </div>

      {/* Search + Filter */}
      <div className="flex items-center gap-4">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <Input
            placeholder="Search leads..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-10 rounded-xl border-slate-200"
          />
        </div>
        <Select value={stageFilter} onValueChange={setStageFilter}>
          <SelectTrigger className="w-[160px] rounded-xl border-slate-200">
            <SelectValue placeholder="All Stages" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Stages</SelectItem>
            {STAGES.map((s) => (
              <SelectItem key={s.key} value={s.key}>
                {s.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Stage Summary Cards */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        {STAGES.map(({ key, label, icon: Icon }) => (
          <div
            key={key}
            className="bg-white rounded-xl border border-slate-200 p-4 flex items-center gap-3 shadow-sm"
          >
            <div className="w-10 h-10 rounded-lg bg-slate-100 flex items-center justify-center">
              <Icon className="w-5 h-5 text-slate-600" />
            </div>
            <div>
              <p className="text-2xl font-bold text-slate-900">{stageCounts[key] ?? 0}</p>
              <p className="text-xs text-slate-500">{label}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Kanban Board */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
          {[...Array(5)].map((_, i) => (
            <Skeleton key={i} className="h-96 rounded-xl" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4 overflow-x-auto pb-4">
          {STAGES.map(({ key, label, icon: Icon }) => {
            const stageLeads = filteredLeadsByStage[key] || [];
            const showColumn =
              stageFilter === 'all' || stageFilter === key;

            if (!showColumn) return null;

            return (
              <div
                key={key}
                className="flex flex-col min-w-[260px] bg-slate-50/50 rounded-xl p-4 border border-slate-200"
              >
                <div className="flex items-center gap-2 mb-4">
                  <Icon className="w-4 h-4 text-slate-600" />
                  <h3 className="font-semibold text-slate-900">
                    {label} {stageCounts[key] ?? 0}
                  </h3>
                </div>
                <div className="space-y-3 flex-1 overflow-y-auto max-h-[calc(100vh-380px)]">
                  {stageLeads.length === 0 ? (
                    <div className="text-center py-8 text-slate-400 text-sm">
                      No leads in this stage.
                    </div>
                  ) : (
                    stageLeads.map((lead) => (
                      <PipelineLeadCard key={lead.id} lead={lead} stage={key} />
                    ))
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default LeadPipeline;
