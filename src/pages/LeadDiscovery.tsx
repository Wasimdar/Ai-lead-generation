import { useState, useMemo, useEffect } from 'react';
import { Industry, Geography, CompanySize, PriorityLevel, Lead, ServiceType, MQLTag, Signal } from '@/types/leads';
import { Sparkles, Filter, Zap, Search, ChevronDown } from 'lucide-react';
import { AgentWorkflow } from '@/components/agents/AgentWorkflow';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { Input } from '@/components/ui/input';
import { Slider } from '@/components/ui/slider';
import { Switch } from '@/components/ui/switch';
import {
  Select,
  SelectTrigger,
  SelectContent,
  SelectItem,
  SelectValue,
} from '@/components/ui/select';
import { Label } from '@/components/ui/label';
import { Checkbox } from '@/components/ui/checkbox';
import { industries, geographies, companySizes, serviceTypes, intentSignals } from '@/data/constants';
import { apiClient, getApiErrorMessage } from '@/api/client';
import { DiscoveryLeadCard } from '@/components/leads/DiscoveryLeadCard';

const LeadDiscovery = () => {
  const [filters, setFilters] = useState({
    industries: [] as Industry[],
    geographies: [] as Geography[],
    companySizes: [] as CompanySize[],
    serviceTypes: [] as string[],
    priorities: [] as PriorityLevel[],
    query: '',
  });

  const [leads, setLeads] = useState<Lead[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [numLeads, setNumLeads] = useState(20);
  const [strictSourcesOnly, setStrictSourcesOnly] = useState(true);
  const [intentSignal, setIntentSignal] = useState<string>('Any');
  const [researcherName, setResearcherName] = useState('');
  const [citiesText, setCitiesText] = useState('');
  const [additionalCities, setAdditionalCities] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [currentStep, setCurrentStep] = useState<string>('');
  const [completedSteps, setCompletedSteps] = useState<string[]>([]);
  const [filtersOpen, setFiltersOpen] = useState(true);
  const [sortBy, setSortBy] = useState<'mql' | 'priority' | 'date'>('mql');

  const filteredLeads = useMemo(() => {
    const filtered = leads.filter(lead => {
      if (filters.industries.length && !filters.industries.includes(lead.industry)) return false;
      if (filters.geographies.length && !filters.geographies.includes(lead.geography)) return false;
      if (filters.companySizes.length && !filters.companySizes.includes(lead.companySize)) return false;
      if (filters.priorities.length && !filters.priorities.includes(lead.priority)) return false;
      if (filters.query) {
        const q = filters.query.toLowerCase();
        return lead.companyName.toLowerCase().includes(q) ||
          lead.industry.toLowerCase().includes(q) ||
          lead.description.toLowerCase().includes(q);
      }
      return true;
    });
    const priorityOrder = { High: 0, Medium: 1, Exploratory: 2 };
    const sorted = [...filtered].sort((a, b) => {
      if (sortBy === 'mql') return (b.mqlScore ?? 0) - (a.mqlScore ?? 0);
      if (sortBy === 'priority') return (priorityOrder[a.priority] ?? 1) - (priorityOrder[b.priority] ?? 1);
      if (sortBy === 'date') return (b.createdAt || '').localeCompare(a.createdAt || '');
      return 0;
    });
    return sorted;
  }, [filters, leads, sortBy]);

  // Load previous session config + leads on first mount
  useEffect(() => {
    // Restore saved config if present
    const saved = localStorage.getItem('leadDiscoverySession');
    if (saved) {
      try {
        const session = JSON.parse(saved) as {
          filters: typeof filters;
          numLeads: number;
          strictSourcesOnly: boolean;
          intentSignal: string;
          researcherName: string;
          cities: string[];
          additionalCities: string;
        };
        setFilters(session.filters);
        setNumLeads(session.numLeads);
        setStrictSourcesOnly(session.strictSourcesOnly);
        setIntentSignal(session.intentSignal);
        setResearcherName(session.researcherName);
        setCitiesText(Array.isArray(session.cities) ? session.cities.join(', ') : '');
        setAdditionalCities(session.additionalCities);
      } catch (e) {
        console.error('Failed to restore lead discovery session', e);
      }
    }

    // Restore previously discovered leads so they persist across reloads
    const savedLeads = localStorage.getItem('leadDiscoveryRecentLeads');
    if (savedLeads) {
      try {
        const parsed = JSON.parse(savedLeads) as Lead[];
        if (Array.isArray(parsed) && parsed.length > 0) {
          setLeads(parsed);
        }
      } catch (e) {
        console.error('Failed to restore lead discovery leads', e);
      }
    }
  }, []);

  const handleSearch = async () => {
    // Basic client-side validation
    if (!filters.industries.length) {
      setError('Please select at least one industry before starting mining.');
      return;
    }

    try {
      setIsLoading(true);
      setError(null);
      setCurrentStep('mining');
      setCompletedSteps([]);

      const payload = {
        industry: filters.industries[0] ?? '',
        industries: filters.industries.length ? filters.industries : undefined,
        geography: filters.geographies[0] ?? '',
        geographies: filters.geographies.length ? filters.geographies : undefined,
        size: filters.companySizes[0] ?? '',
        sizes: filters.companySizes.length ? filters.companySizes : undefined,
        service_types: filters.serviceTypes.length ? filters.serviceTypes : undefined,
        limit: numLeads,
        cities: citiesText.trim() ? citiesText.split(',').map((s) => s.trim()).filter(Boolean) : undefined,
        additional_cities: additionalCities.trim() || undefined,
        intent_signal: intentSignal,
        strict_sources_only: strictSourcesOnly,
        researcher_name: researcherName.trim() || undefined,
      };
      const response = await apiClient.post('/api/leads/discover', payload);

      // Update step progression
      setCompletedSteps(['mining']);
      setCurrentStep('extraction');

      // Simulate extraction delay for UX feedback
      await new Promise(resolve => setTimeout(resolve, 500));

      setCompletedSteps(['mining', 'extraction']);
      setCurrentStep('qualification');

      // Simulate qualification delay for UX feedback
      await new Promise(resolve => setTimeout(resolve, 300));

      setCompletedSteps(['mining', 'extraction', 'qualification']);
      setCurrentStep('contacts');

      type BackendSignal = {
        id: string;
        type: Signal['type'];
        title: string;
        description: string;
        source: string;
        date: string;
        strength: 'strong' | 'moderate' | 'weak';
      };

      type BackendDecisionMaker = {
        id: string;
        role: string;
        department: string;
        relevance_reason: string;
        name?: string;
        email?: string;
        email_confidence?: 'verified' | 'inferred' | 'pattern-based';
        linkedin_url?: string;
      };

      type BackendUseCase = {
        id: string;
        title: string;
        description: string;
        relevance: number;
      };

      type BackendLeadIntelligence = {
        id: number;
        company_name: string;
        industry: string;
        geography: string;
        size: string;
        website?: string | null;
        description?: string | null;
        priority: string;
        status: string;
        mql_score: number;
        mql_tag: string;
        outreach_angle: string;
        signals: BackendSignal[];
        decision_makers: BackendDecisionMaker[];
        suggested_use_cases: BackendUseCase[];
      };

      const data = response.data as BackendLeadIntelligence[];

      const mapped: Lead[] = data.map((item) => ({
        id: String(item.id),
        companyName: item.company_name,
        industry: item.industry as Industry,
        geography: (item.geography || 'North America') as Geography,
        companySize: (item.size || 'Mid-Market') as CompanySize,
        website: item.website || '',
        description: item.description || '',
        priority: (item.priority as PriorityLevel) || 'Medium',
        status: 'New',
        signals: item.signals.map((s) => ({
          id: s.id,
          type: s.type,
          title: s.title,
          description: s.description,
          source: s.source,
          date: s.date,
          strength: s.strength,
        })),
        decisionMakers: item.decision_makers.map((d) => ({
          id: d.id,
          role: d.role,
          department: d.department,
          relevanceReason: d.relevance_reason,
          name: d.name,
          email: d.email,
          emailConfidence: d.email_confidence,
          linkedinUrl: d.linkedin_url,
        })),
        suggestedUseCases: item.suggested_use_cases.map((u) => ({
          id: u.id,
          title: u.title,
          description: u.description,
          relevance: u.relevance,
        })),
        outreachAngle: item.outreach_angle,
        mqlScore: Math.round(Number(item.mql_score) || 70),
        mqlTag: item.mql_tag as MQLTag,
        createdAt: new Date().toISOString(),
        lastUpdated: new Date().toISOString(),
      }));

      setLeads(mapped);
      setCompletedSteps(['mining', 'extraction', 'qualification', 'contacts']);
      setCurrentStep('');
      
      localStorage.setItem('leadDiscoveryRecentLeads', JSON.stringify(mapped));
      // Persist session config so refresh keeps it
      localStorage.setItem(
        'leadDiscoverySession',
        JSON.stringify({
          filters,
          numLeads,
          strictSourcesOnly,
          intentSignal,
          researcherName,
          cities: citiesText.trim() ? citiesText.split(',').map((s) => s.trim()).filter(Boolean) : [],
          additionalCities,
        }),
      );
    } catch (error: unknown) {
      console.error('Error fetching leads:', error);
      setError(getApiErrorMessage(error, 'Unknown error while contacting discovery API.'));
      setCurrentStep('');
      setCompletedSteps([]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen px-6 md:px-8">
      {/* Hero section - diagonal gradient (Figma: orange top-left → pink → purple bottom-right) */}
      <div className="relative -mx-6 md:-mx-8 pt-12 pb-16 px-6 md:px-8 gradient-brand">
        <div className="max-w-4xl mx-auto space-y-10">
          {/* Page Header - centered per Figma */}
          <div className="text-center">
            <h1 className="text-3xl md:text-4xl font-bold text-white tracking-tight">
              Lead Discovery
            </h1>
            <p className="text-white/90 mt-2 text-base">
              AI-powered opportunity search and qualification
            </p>
          </div>

          {/* Search Bar + Actions - centered, consistent spacing */}
          <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-4">
            <div className="relative flex-1 min-w-0">
              <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
              <Input
                placeholder="Search companies, industries, or signals..."
                value={filters.query}
                onChange={(e) => setFilters((prev) => ({ ...prev, query: e.target.value }))}
                className="pl-12 h-12 rounded-xl border-0 text-base bg-white shadow-md placeholder:text-slate-400"
              />
            </div>
            <div className="flex gap-3 flex-shrink-0">
              <Button
                variant="outline"
                size="lg"
                className="h-12 px-5 rounded-xl gap-2 bg-white border-slate-200 text-slate-700 hover:bg-slate-50"
                onClick={() => setFiltersOpen(!filtersOpen)}
              >
                <Filter className="w-4 h-4" />
                Filters
                <ChevronDown className="w-4 h-4" />
              </Button>
              <Button
                size="lg"
                className="h-12 px-5 rounded-xl gap-2 bg-[#FF9800] hover:bg-[#F57C00] text-white shadow-md"
                onClick={handleSearch}
                disabled={isLoading}
              >
                <Zap className="w-4 h-4" />
                AI Search
              </Button>
            </div>
          </div>
        </div>
      </div>

      {/* Content area - white background starts below gradient (no overlap) */}
      <div className="max-w-4xl mx-auto pt-8 space-y-8">
        {filtersOpen && (
          <div className="bg-white rounded-2xl border border-slate-200 p-6 md:p-8 shadow-md">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-8 md:gap-10">
            <div className="min-w-0">
              <p className="text-sm font-semibold text-slate-700 mb-3">Industries</p>
              <p className="text-xs text-slate-500 mb-2">Select one or more</p>
              <div className="space-y-2.5 max-h-48 overflow-y-auto rounded-xl border border-slate-200 bg-slate-50/50 p-3">
                {industries.map((ind) => {
                  const checked = filters.industries.includes(ind as Industry);
                  return (
                    <label key={ind} className="flex items-center gap-2.5 cursor-pointer">
                      <Checkbox
                        checked={checked}
                        onCheckedChange={() =>
                          setFilters((prev) => {
                            const exists = prev.industries.includes(ind as Industry);
                            const next = exists
                              ? prev.industries.filter((i) => i !== ind)
                              : [...prev.industries, ind as Industry];
                            return { ...prev, industries: next };
                          })
                        }
                      />
                      <span className="text-sm text-slate-700">{ind}</span>
                    </label>
                  );
                })}
              </div>
              {filters.industries.length > 0 && (
                <button
                  type="button"
                  onClick={() => setFilters((prev) => ({ ...prev, industries: [] }))}
                  className="mt-2 text-xs text-primary hover:underline"
                >
                  Clear industries
                </button>
              )}
            </div>
            <div className="min-w-0">
              <p className="text-sm font-semibold text-slate-700 mb-3">Geography</p>
              <p className="text-xs text-slate-500 mb-2">Select one or more locations</p>
              <div className="space-y-2.5 max-h-48 overflow-y-auto rounded-xl border border-slate-200 bg-slate-50/50 p-3">
                {geographies.map((g) => {
                  const checked = filters.geographies.includes(g as Geography);
                  return (
                    <label key={g} className="flex items-center gap-2.5 cursor-pointer">
                      <Checkbox
                        checked={checked}
                        onCheckedChange={() =>
                          setFilters((prev) => {
                            const exists = prev.geographies.includes(g as Geography);
                            const next = exists
                              ? prev.geographies.filter((geo) => geo !== g)
                              : [...prev.geographies, g as Geography];
                            return { ...prev, geographies: next };
                          })
                        }
                      />
                      <span className="text-sm text-slate-700">{g}</span>
                    </label>
                  );
                })}
              </div>
              {filters.geographies.length > 0 && (
                <button
                  type="button"
                  onClick={() => setFilters((prev) => ({ ...prev, geographies: [] }))}
                  className="mt-2 text-xs text-primary hover:underline"
                >
                  Clear locations
                </button>
              )}
            </div>
            <div className="min-w-0">
              <p className="text-sm font-semibold text-slate-700 mb-3">Company Size</p>
              <p className="text-xs text-slate-500 mb-2">Select one or more</p>
              <div className="space-y-2.5 rounded-xl border border-slate-200 bg-slate-50/50 p-3">
                {companySizes.map((s) => {
                  const checked = filters.companySizes.includes(s as CompanySize);
                  return (
                    <label key={s} className="flex items-center gap-2.5 cursor-pointer">
                      <Checkbox
                        checked={checked}
                        onCheckedChange={() =>
                          setFilters((prev) => {
                            const exists = prev.companySizes.includes(s as CompanySize);
                            const next = exists
                              ? prev.companySizes.filter((c) => c !== s)
                              : [...prev.companySizes, s as CompanySize];
                            return { ...prev, companySizes: next };
                          })
                        }
                      />
                      <span className="text-sm text-slate-700">
                        {s === 'Mid-Market' ? 'Mid-Market (200-500)' : s === 'Enterprise' ? 'Enterprise (1000+)' : s}
                      </span>
                    </label>
                  );
                })}
              </div>
              {filters.companySizes.length > 0 && (
                <button
                  type="button"
                  onClick={() => setFilters((prev) => ({ ...prev, companySizes: [] }))}
                  className="mt-2 text-xs text-primary hover:underline"
                >
                  Clear sizes
                </button>
              )}
            </div>
            </div>

            {/* Service Types */}
            <div className="mt-6 pt-6 border-t border-slate-200">
              <p className="text-sm font-semibold text-slate-700 mb-2">Type of services</p>
              <p className="text-xs text-slate-500 mb-3">Optional: AI consulting, development, automation, analytics</p>
              <div className="flex flex-wrap gap-x-6 gap-y-2">
                {serviceTypes.map((svc) => {
                  const checked = filters.serviceTypes.includes(svc);
                  return (
                    <label key={svc} className="flex items-center gap-2 cursor-pointer">
                      <Checkbox
                        checked={checked}
                        onCheckedChange={() =>
                          setFilters((prev) => {
                            const exists = prev.serviceTypes.includes(svc);
                            const next = exists
                              ? prev.serviceTypes.filter((s) => s !== svc)
                              : [...prev.serviceTypes, svc];
                            return { ...prev, serviceTypes: next };
                          })
                        }
                      />
                      <span className="text-sm text-slate-700">{svc}</span>
                    </label>
                  );
                })}
              </div>
              {filters.serviceTypes.length > 0 && (
                <button
                  type="button"
                  onClick={() => setFilters((prev) => ({ ...prev, serviceTypes: [] }))}
                  className="mt-2 text-xs text-primary hover:underline"
                >
                  Clear service types
                </button>
              )}
            </div>

            <div className="mt-6 pt-6 border-t border-slate-200">
              <p className="text-sm font-semibold text-slate-700 mb-2">Number of leads</p>
              <p className="text-xs text-slate-500 mb-3">How many companies to discover per search (more may take longer)</p>
              <Select
                value={String(numLeads)}
                onValueChange={(v) => setNumLeads(Number(v))}
              >
                <SelectTrigger className="w-full max-w-[200px] rounded-xl">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="5">5 leads</SelectItem>
                  <SelectItem value="7">7 leads</SelectItem>
                  <SelectItem value="10">10 leads</SelectItem>
                  <SelectItem value="20">20 leads</SelectItem>
                  <SelectItem value="50">50 leads</SelectItem>
                  <SelectItem value="100">100 leads</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Advanced options: intent, strict sources, researcher, cities */}
            <div className="mt-6 pt-6 border-t border-slate-200 space-y-4">
              <p className="text-sm font-semibold text-slate-700">Advanced options</p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="space-y-2">
                  <Label htmlFor="intent-signal" className="text-sm text-slate-700">Intent signal</Label>
                  <Select value={intentSignal} onValueChange={setIntentSignal}>
                    <SelectTrigger id="intent-signal" className="rounded-xl">
                      <SelectValue placeholder="Preferred signal strength" />
                    </SelectTrigger>
                    <SelectContent>
                      {intentSignals.map((opt) => (
                        <SelectItem key={opt} value={opt}>{opt}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <p className="text-xs text-slate-500">Preferred intent signal for qualification</p>
                </div>
                <div className="space-y-2 flex flex-col justify-end">
                  <div className="flex items-center gap-3">
                    <Switch
                      id="strict-sources"
                      checked={strictSourcesOnly}
                      onCheckedChange={setStrictSourcesOnly}
                    />
                    <Label htmlFor="strict-sources" className="text-sm text-slate-700 cursor-pointer">
                      Strict sources only (public data only)
                    </Label>
                  </div>
                  <p className="text-xs text-slate-500">Use only verified public data sources</p>
                </div>
                <div className="space-y-2 md:col-span-2">
                  <Label htmlFor="researcher-name" className="text-sm text-slate-700">Researcher name (optional)</Label>
                  <Input
                    id="researcher-name"
                    placeholder="e.g. Sales team, Research"
                    value={researcherName}
                    onChange={(e) => setResearcherName(e.target.value)}
                    className="rounded-xl max-w-md"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="cities" className="text-sm text-slate-700">Cities (optional)</Label>
                  <Input
                    id="cities"
                    placeholder="e.g. New York, Toronto, London"
                    value={citiesText}
                    onChange={(e) => setCitiesText(e.target.value)}
                    className="rounded-xl"
                  />
                  <p className="text-xs text-slate-500">Comma-separated city names to narrow geography</p>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="additional-cities" className="text-sm text-slate-700">Additional cities / notes (optional)</Label>
                  <Input
                    id="additional-cities"
                    placeholder="Extra city names or notes"
                    value={additionalCities}
                    onChange={(e) => setAdditionalCities(e.target.value)}
                    className="rounded-xl"
                  />
                </div>
              </div>
            </div>
          {error && (
            <div className="mt-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
              {error}
            </div>
          )}
          </div>
        )}

        {/* Results Header - significant vertical padding per Figma */}
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 pt-2">
          <p className="text-sm text-slate-600 font-medium">
            Found {filteredLeads.length} opportunities
          </p>
          <Select value={sortBy} onValueChange={(v) => setSortBy(v as 'mql' | 'priority' | 'date')}>
            <SelectTrigger className="w-full sm:w-[200px] rounded-xl border-slate-200">
              <SelectValue placeholder="Sort by" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="mql">Sort by: MQL Score</SelectItem>
              <SelectItem value="priority">Sort by: Priority</SelectItem>
              <SelectItem value="date">Sort by: Date</SelectItem>
            </SelectContent>
          </Select>
        </div>

        {/* Lead Cards */}
        {isLoading ? (
          <div className="space-y-4">
            <AgentWorkflow currentStep={currentStep} completedSteps={completedSteps} />
            <div className="space-y-4">
              {[...Array(4)].map((_, idx) => (
                <Skeleton key={idx} className="h-64 w-full rounded-2xl" />
              ))}
            </div>
          </div>
        ) : (
          <div className="space-y-4">
          {filteredLeads.map((lead, i) => (
            <DiscoveryLeadCard key={lead.id} lead={lead} index={i} />
          ))}
          {filteredLeads.length === 0 && (
            <div className="text-center py-16 bg-white rounded-2xl border border-slate-200 shadow-sm">
              <Search className="w-12 h-12 text-slate-300 mx-auto mb-4" />
              <p className="text-slate-600 font-medium">No opportunities found</p>
              <p className="text-sm text-slate-500 mt-1">Adjust filters or run AI Search to discover leads</p>
              <Button
                className="mt-4 bg-[#FF9800] hover:bg-[#F57C00] text-white"
                onClick={handleSearch}
              >
                <Zap className="w-4 h-4 mr-2" />
                AI Search
              </Button>
            </div>
          )}
          </div>
        )}
      </div>
    </div>
  );
};

export default LeadDiscovery;
