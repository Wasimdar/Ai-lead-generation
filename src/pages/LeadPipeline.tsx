import { useEffect, useState } from 'react';
import { AppHeader } from '@/components/layout/AppHeader';
import { LeadCard } from '@/components/leads/LeadCard';
import { LeadStatus, Lead } from '@/types/leads';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';
import { fetchCompaniesAsLeads } from '@/api/leads';
import { Skeleton } from '@/components/ui/skeleton';

const statuses: LeadStatus[] = ['New', 'Validated', 'Contacted', 'Responded', 'Rejected'];

const statusColors: Record<LeadStatus, string> = {
  New: 'bg-info/10 text-info border-info/30',
  Validated: 'bg-success/10 text-success border-success/30',
  Contacted: 'bg-warning/10 text-warning border-warning/30',
  Responded: 'bg-accent/10 text-accent border-accent/30',
  Rejected: 'bg-destructive/10 text-destructive border-destructive/30',
};

const LeadPipeline = () => {
  const [activeStatus, setActiveStatus] = useState<LeadStatus | 'All'>('All');
  const [leads, setLeads] = useState<Lead[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    const load = async () => {
      try {
        setIsLoading(true);
        // Request a higher limit so the pipeline can show many leads at once
        const fetched = await fetchCompaniesAsLeads(100);
        setLeads(fetched);
      } catch (err) {
        console.error('Error loading leads for pipeline', err);
      } finally {
        setIsLoading(false);
      }
    };
    load();
  }, []);

  // Exclude rejected leads from "All" view, but allow viewing them when "Rejected" status is selected
  const filtered = activeStatus === 'All' 
    ? leads.filter(l => l.status !== 'Rejected')
    : leads.filter(l => l.status === activeStatus);

  return (
    <div>
      <AppHeader title="Lead Pipeline" subtitle="Track and manage your leads through the qualification funnel" />
      <div className="p-6 space-y-6">
        <div className="flex items-center gap-2 flex-wrap">
          <Badge
            variant={activeStatus === 'All' ? 'default' : 'outline'}
            className={cn("cursor-pointer text-xs", activeStatus === 'All' && "bg-primary text-primary-foreground")}
            onClick={() => setActiveStatus('All')}
          >
            All ({leads.filter(l => l.status !== 'Rejected').length})
          </Badge>
          {statuses.map(status => {
            const count = leads.filter(l => l.status === status).length;
            return (
              <Badge
                key={status}
                variant={activeStatus === status ? 'default' : 'outline'}
                className={cn(
                  "cursor-pointer text-xs border",
                  activeStatus === status ? statusColors[status] : ""
                )}
                onClick={() => setActiveStatus(status)}
              >
                {status} ({count})
              </Badge>
            );
          })}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {isLoading ? (
            [...Array(4)].map((_, idx) => <Skeleton key={idx} className="h-40 w-full" />)
          ) : (
            filtered.map((lead, i) => (
              <LeadCard key={lead.id} lead={lead} index={i} />
            ))
          )}
        </div>

        {!isLoading && filtered.length === 0 && (
          <div className="text-center py-16">
            <p className="text-muted-foreground">No leads with this status.</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default LeadPipeline;
