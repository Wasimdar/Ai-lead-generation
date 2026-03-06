import { useEffect, useState } from 'react';
import { AppHeader } from '@/components/layout/AppHeader';
import { StatCard } from '@/components/dashboard/StatCard';
import { LeadCard } from '@/components/leads/LeadCard';
import { Lead, DashboardStats } from '@/types/leads';
import { Users, TrendingUp, Mail, Target, BarChart3, CheckCircle, Zap, ArrowUpRight } from 'lucide-react';
import { SystemArchitecture } from '@/components/system/SystemArchitecture';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { useNavigate } from 'react-router-dom';
import { fetchCompaniesAsLeads, fetchLeadStats } from '@/api/leads';

const Dashboard = () => {
  const navigate = useNavigate();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [topLeads, setTopLeads] = useState<Lead[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    const load = async () => {
      try {
        setIsLoading(true);
        const [fetchedLeads, fetchedStats] = await Promise.all([
          fetchCompaniesAsLeads(),
          fetchLeadStats(),
        ]);

        setTopLeads(
          fetchedLeads
            .filter((l) => l.priority === 'High')
            .slice(0, 3),
        );
        setStats(fetchedStats);
      } catch (err) {
        console.error('Error loading dashboard data', err);
      } finally {
        setIsLoading(false);
      }
    };

    load();
  }, []);

  return (
    <div>
      <AppHeader title="Dashboard" subtitle="AI-powered lead intelligence overview" />
      <div className="p-6 space-y-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {isLoading && !stats ? (
            [...Array(4)].map((_, idx) => <Skeleton key={idx} className="h-24 w-full" />)
          ) : (
            <>
              <StatCard
                title="Total Leads"
                value={stats?.totalLeads ?? 0}
                icon={Users}
                variant="primary"
                trend={{ value: 0, positive: true }}
              />
              <StatCard
                title="High Priority"
                value={stats?.highPriority ?? 0}
                icon={Target}
                variant="accent"
                trend={{ value: 0, positive: true }}
              />
              <StatCard
                title="Emails Sent"
                value={stats?.emailsSent ?? 0}
                icon={Mail}
                variant="default"
                trend={{ value: 0, positive: true }}
              />
              <StatCard
                title="Avg MQL Score"
                value={stats?.avgMqlScore ?? 0}
                icon={BarChart3}
                variant="warning"
                subtitle={`${stats?.responseRate?.toFixed(1) ?? 0}% response rate`}
              />
            </>
          )}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {isLoading && !stats ? (
            [...Array(3)].map((_, idx) => <Skeleton key={idx} className="h-24 w-full" />)
          ) : (
            <>
              <StatCard
                title="Validated Leads"
                value={stats?.validatedLeads ?? 0}
                icon={CheckCircle}
              />
              <StatCard
                title="Medium Priority"
                value={stats?.mediumPriority ?? 0}
                icon={TrendingUp}
              />
              <StatCard
                title="Exploratory"
                value={stats?.exploratory ?? 0}
                icon={Zap}
              />
            </>
          )}
        </div>

        <SystemArchitecture />

        <div className="flex items-center justify-between">
          <h2 className="text-lg font-display font-semibold text-foreground">High Priority Leads</h2>
          <Button variant="ghost" size="sm" onClick={() => navigate('/leads')} className="gap-1 text-primary">
            View all <ArrowUpRight className="w-3 h-3" />
          </Button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {isLoading && topLeads.length === 0 ? (
            [...Array(3)].map((_, idx) => <Skeleton key={idx} className="h-40 w-full" />)
          ) : (
            topLeads.map((lead, i) => (
              <LeadCard key={lead.id} lead={lead} index={i} />
            ))
          )}
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
