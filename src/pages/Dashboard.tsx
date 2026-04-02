import { useEffect, useState } from 'react';
import { StatCard } from '@/components/dashboard/StatCard';
import { DashboardLeadCard } from '@/components/leads/DashboardLeadCard';
import { Lead, DashboardStats } from '@/types/leads';
import { Users, Mail, Target, Sparkles, Send } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { useNavigate } from 'react-router-dom';
import { fetchTopLeads, fetchLeadStats } from '@/api/leads';
import { WeeklyActivityChart } from '@/components/dashboard/WeeklyActivityChart';
import { IndustryPerformanceChart } from '@/components/dashboard/IndustryPerformanceChart';
import { PriorityDistributionChart } from '@/components/dashboard/PriorityDistributionChart';

const Dashboard = () => {
  const navigate = useNavigate();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [topLeads, setTopLeads] = useState<Lead[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    const load = async () => {
      try {
        setIsLoading(true);
        const [fetchedTopLeads, fetchedStats] = await Promise.all([
          fetchTopLeads(4),
          fetchLeadStats(),
        ]);

        setTopLeads(fetchedTopLeads);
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
    <div className="p-8 max-w-8xl mx-auto space-y-8 animate-fade-in">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        {isLoading && !stats ? (
          [...Array(4)].map((_, idx) => <Skeleton key={idx} className="h-32 w-full rounded-2xl" />)
        ) : (
          <>
            <StatCard
              title="Total Leads"
              value={stats?.totalLeads ?? 0}
              icon={Users}
              variant="default"
              iconColor="blue"
              trend={{ value: 12, positive: true }}
            />
            <StatCard
              title="High Priority"
              value={stats?.highPriority ?? 0}
              icon={Target}
              variant="default"
              iconColor="red"
              trend={{ value: 8, positive: true }}
            />
            <StatCard
              title="Active Outreach"
              value={stats?.activeOutreach ?? 0}
              icon={Send}
              variant="default"
              iconColor="purple"
              trend={{ value: 23, positive: true }}
            />
            <StatCard
              title="Qualified MQLs"
              value={stats?.qualifiedMqls ?? 0}
              icon={Sparkles}
              variant="default"
              iconColor="green"
              trend={{ value: 15, positive: true }}
            />
          </>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200/60 p-8 shadow-[0_8px_30px_rgb(0,0,0,0.04)]">
          <div className="flex flex-col mb-8">
            <h2 className="text-lg font-bold text-slate-900">Weekly Activity</h2>
            <p className="text-xs text-slate-400">Lead discovery and engagement trends</p>
          </div>
          <WeeklyActivityChart />
        </div>
        <div className="bg-white rounded-2xl border border-slate-200/60 p-8 shadow-[0_8px_30px_rgb(0,0,0,0.04)]">
          <div className="flex flex-col mb-8">
            <h2 className="text-lg font-bold text-slate-900">Industry Performance</h2>
            <p className="text-xs text-slate-400">Lead quality by sector</p>
          </div>
          <IndustryPerformanceChart />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200/60 p-8 shadow-[0_8px_30px_rgb(0,0,0,0.04)]">
          <div className="flex flex-col mb-8">
            <h2 className="text-lg font-bold text-slate-900">Priority Distribution</h2>
            <p className="text-xs text-slate-400">Lead categorization</p>
          </div>
          <PriorityDistributionChart />
        </div>
        <div className="lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex flex-col">
              <h2 className="text-lg font-bold text-slate-900">Top Priority Leads</h2>
              <p className="text-xs text-slate-400">AI-ranked opportunities</p>
            </div>
            <Button variant="ghost" size="sm" onClick={() => navigate('/leads')} className="text-red-500 hover:text-red-600 hover:bg-red-50 font-bold">
              View all →
            </Button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 max-w-4xl">
            {isLoading && topLeads.length === 0 ? (
              [...Array(2)].map((_, idx) => <Skeleton key={idx} className="h-40 w-full rounded-xl" />)
            ) : (
              topLeads.slice(0, 4).map((lead, i) => (
                <DashboardLeadCard key={lead.id} lead={lead} index={i} />
              ))
            )}
          </div>
        </div>
      </div>

      {/* AI Insights Ready Banner */}
      <div className="rounded-2xl gradient-brand p-6 flex items-center justify-between shadow-lg">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-white/20 flex items-center justify-center">
            <Sparkles className="w-6 h-6 text-white" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-white">AI Insights Ready</h3>
            <p className="text-sm text-white/90">
              {stats?.highPriority ?? 0} new opportunities detected in{' '}
              {Array.from(new Set(topLeads.map((l) => l.industry))).length > 0
                ? Array.from(new Set(topLeads.map((l) => l.industry)))
                  .slice(0, 2)
                  .join(' and ')
                : 'various'}{' '}
              sectors
            </p>
          </div>
        </div>
        <Button
          variant="secondary"
          size="lg"
          className="bg-white text-purple-600 hover:bg-white/90 font-semibold"
          onClick={() => navigate('/discover')}
        >
          View Insights
        </Button>
      </div>
    </div>
  );
};

export default Dashboard;
