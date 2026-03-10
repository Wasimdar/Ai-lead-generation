import { useState, useMemo, useEffect } from 'react';
import { AppHeader } from '@/components/layout/AppHeader';
import { LeadCard } from '@/components/leads/LeadCard';
import { Industry, Geography, CompanySize, PriorityLevel, Lead, ServiceType, MQLTag, Signal } from '@/types/leads';
import { Sparkles, Target } from 'lucide-react';
import { AgentWorkflow } from '@/components/agents/AgentWorkflow';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { Badge } from '@/components/ui/badge';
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
import { industries, geographies, companySizes, serviceTypes } from '@/data/constants';
import axios from 'axios';

const LeadDiscovery = () => {
  const phaseOneIndustries = industries.filter((i) =>
    ['BFSI', 'Retail', 'Manufacturing', 'Healthcare', 'SaaS'].includes(i),
  );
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
  const [intentSignal, setIntentSignal] = useState<'Any' | 'Good' | 'Limited' | 'Research'>('Any');
  const [researcherName, setResearcherName] = useState('');
  const [cities, setCities] = useState<string[]>([]);
  const [additionalCities, setAdditionalCities] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [currentStep, setCurrentStep] = useState<string>('');
  const [completedSteps, setCompletedSteps] = useState<string[]>([]);

  const filteredLeads = useMemo(() => {
    return leads.filter(lead => {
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
  }, [filters, leads]);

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
          intentSignal: 'Any' | 'Good' | 'Limited' | 'Research';
          researcherName: string;
          cities: string[];
          additionalCities: string;
        };
        setFilters(session.filters);
        setNumLeads(session.numLeads);
        setStrictSourcesOnly(session.strictSourcesOnly);
        setIntentSignal(session.intentSignal);
        setResearcherName(session.researcherName);
        setCities(session.cities);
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
    if (!filters.industries[0]) {
      setError('Please select an industry before starting mining.');
      return;
    }
    if (!filters.geographies.length) {
      setError('Please select at least one country before starting mining.');
      return;
    }

    try {
      setIsLoading(true);
      setError(null);
      setCurrentStep('mining');
      setCompletedSteps([]);

      const response = await axios.post('http://localhost:8000/api/leads/discover', {
        industry: filters.industries[0] || 'BFSI',
        geography: filters.geographies.length ? filters.geographies.join(', ') : 'United States',
        size: filters.companySizes[0] || 'Mid-Market',
        service_types: filters.serviceTypes,
        limit: numLeads,
        cities,
        additional_cities: additionalCities,
        intent_signal: intentSignal,
        strict_sources_only: strictSourcesOnly,
        researcher_name: researcherName || undefined,
      });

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
        mqlScore: item.mql_score,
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
          cities,
          additionalCities,
        }),
      );
    } catch (error: unknown) {
      console.error('Error fetching leads:', error);
      const detail = axios.isAxiosError(error)
        ? ((error.response?.data as { detail?: unknown } | undefined)?.detail || error.message)
        : error instanceof Error
          ? error.message
          : 'Unknown error while contacting discovery API.';
      setError(typeof detail === 'string' ? detail : JSON.stringify(detail));
      setCurrentStep('');
      setCompletedSteps([]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div>
      <AppHeader title="Lead Discovery" subtitle="AI-powered opportunity search across industries" />
      <div className="p-6 space-y-6">
        <div className="bg-card border border-border rounded-xl p-5 flex items-center gap-4">
          <div className="w-10 h-10 rounded-lg gradient-primary flex items-center justify-center flex-shrink-0">
            <Sparkles className="w-5 h-5 text-primary-foreground" />
          </div>
          <div className="flex-1">
            <h3 className="font-display font-semibold text-foreground">AI Discovery Agent</h3>
            <p className="text-sm text-muted-foreground">
              Select industries and filters below. The AI agent analyzes public signals to identify companies
              ready for AI adoption.
            </p>
          </div>
          <Button onClick={handleSearch} className="flex-shrink-0" disabled={isLoading}>
            <Sparkles className="w-4 h-4 mr-2" />
            {isLoading ? 'Discovering...' : 'Discover Leads'}
          </Button>
        </div>
        {/* Configure search card – Streamlit-style */}
        <div className="bg-card border border-border rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Target className="w-4 h-4 text-primary" />
              <h3 className="font-display font-semibold text-foreground text-sm">Configure search</h3>
            </div>
          </div>

          {/* Row 1: Industry / Service Type / Company Size */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <p className="text-xs font-medium text-muted-foreground mb-1">Industry</p>
              <Select
                value={filters.industries[0] ?? ''}
                onValueChange={(value) =>
                  setFilters((prev) => ({ ...prev, industries: [value as Industry] }))
                }
              >
                <SelectTrigger>
                  <SelectValue placeholder="Choose industry" />
                </SelectTrigger>
                <SelectContent>
                  {phaseOneIndustries.map((ind) => (
                    <SelectItem key={ind} value={ind}>
                      {ind}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div>
              <p className="text-xs font-medium text-muted-foreground mb-1">Service types</p>
              <div className="flex flex-wrap gap-1.5">
                {serviceTypes.map((service) => {
                  const selected = filters.serviceTypes.includes(service as ServiceType);
                  return (
                    <Badge
                      key={service}
                      variant={selected ? 'default' : 'outline'}
                      className={`cursor-pointer text-xs ${
                        selected ? 'bg-primary text-primary-foreground' : ''
                      }`}
                      onClick={() =>
                        setFilters((prev) => {
                          const exists = prev.serviceTypes.includes(service as ServiceType);
                          const next = exists
                            ? prev.serviceTypes.filter((s) => s !== service)
                            : [...prev.serviceTypes, service as ServiceType];
                          return { ...prev, serviceTypes: next };
                        })
                      }
                    >
                      {service}
                    </Badge>
                  );
                })}
              </div>
            </div>

            <div>
              <p className="text-xs font-medium text-muted-foreground mb-1">Company size</p>
              <Select
                value={filters.companySizes[0] ?? 'Any size'}
                onValueChange={(value) =>
                  setFilters((prev) => ({
                    ...prev,
                    companySizes: value === 'Any size' ? [] : [value as CompanySize],
                  }))
                }
              >
                <SelectTrigger>
                  <SelectValue placeholder="Any size" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="Any size">Any size</SelectItem>
                  {companySizes.map((size) => (
                    <SelectItem key={size} value={size}>
                      {size}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          {/* Row 2: Countries / Cities / Additional cities */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <p className="text-xs font-medium text-muted-foreground mb-1">Cities (optional)</p>
              <Input
                placeholder="e.g. London, Toronto"
                value={cities.join(', ')}
                onChange={(e) => setCities(e.target.value.split(',').map((c) => c.trim()).filter(Boolean))}
              />
            </div>
            <div className="md:col-span-2">
              <p className="text-xs font-medium text-muted-foreground mb-1">Additional cities</p>
              <Input
                placeholder="e.g. Berlin, Dubai"
                value={additionalCities}
                onChange={(e) => setAdditionalCities(e.target.value)}
              />
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <p className="text-xs font-medium text-muted-foreground mb-1">Countries</p>
              <div className="flex flex-wrap gap-1.5">
                {geographies.map((country) => {
                  const selected = filters.geographies.includes(country as Geography);
                  return (
                    <Badge
                      key={country}
                      variant={selected ? 'default' : 'outline'}
                      className={`cursor-pointer text-xs ${
                        selected ? 'bg-primary text-primary-foreground' : ''
                      }`}
                      onClick={() =>
                        setFilters((prev) => {
                          const exists = prev.geographies.includes(country as Geography);
                          const geos = exists
                            ? prev.geographies.filter((g) => g !== country)
                            : [...prev.geographies, country as Geography];
                          return { ...prev, geographies: geos };
                        })
                      }
                    >
                      {country}
                    </Badge>
                  );
                })}
              </div>
            </div>

          </div>

          {/* Row 3: Intent signal / strict sources */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-center">
            <div>
              <p className="text-xs font-medium text-muted-foreground mb-1">Intent signal</p>
              <Select
                value={intentSignal}
                onValueChange={(value: 'Any' | 'Good' | 'Limited' | 'Research') => setIntentSignal(value)}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Any" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="Any">Any</SelectItem>
                  <SelectItem value="Good">Good</SelectItem>
                  <SelectItem value="Limited">Limited</SelectItem>
                  <SelectItem value="Research">Research</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="flex items-center gap-2 md:justify-end">
              <Switch
                checked={strictSourcesOnly}
                onCheckedChange={(val) => setStrictSourcesOnly(!!val)}
              />
              <span className="text-xs text-muted-foreground">Strict official sources only</span>
            </div>
          </div>

          {/* Row 4: Number of leads / Researcher name */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-center">
            <div>
              <div className="flex items-center justify-between mb-1">
                <p className="text-xs font-medium text-muted-foreground">Number of leads</p>
                <span className="text-xs text-muted-foreground">{numLeads}</span>
              </div>
              <Slider
                value={[numLeads]}
                min={2}
                max={200}
                step={5}
                onValueChange={(vals) => setNumLeads(vals[0] ?? 20)}
              />
            </div>
            <div>
              <p className="text-xs font-medium text-muted-foreground mb-1">
                Researcher name (optional)
              </p>
              <Input
                placeholder="e.g. John Doe"
                value={researcherName}
                onChange={(e) => setResearcherName(e.target.value)}
              />
            </div>
          </div>

          <p className="text-xs text-muted-foreground">
            Search: {filters.industries[0] ?? 'All industries'} ·{' '}
            {filters.geographies.length || 0} countries
          </p>

          {error && (
            <div className="mt-2 rounded-md border border-destructive/40 bg-destructive/10 px-3 py-2 text-xs text-destructive">
              {error}
            </div>
          )}

          <div className="pt-3 border-t border-border flex justify-center gap-3">
            <Button
              onClick={handleSearch}
              className="min-w-[220px] gap-2 gradient-primary text-primary-foreground"
              disabled={isLoading}
            >
              <Sparkles className="w-4 h-4" />
              {isLoading ? 'Starting mining...' : 'Start Mining'}
            </Button>
            <Button
              variant="outline"
              className="text-xs"
              disabled={isLoading}
              onClick={() => {
                setLeads([]);
                setFilters({
                  industries: [],
                  geographies: [],
                  companySizes: [],
                  serviceTypes: [],
                  priorities: [],
                  query: '',
                });
                setCities([]);
                setAdditionalCities('');
                setIntentSignal('Any');
                setStrictSourcesOnly(true);
                setNumLeads(20);
                setResearcherName('');
                setError(null);
                setCurrentStep('');
                setCompletedSteps([]);
                localStorage.removeItem('leadDiscoverySession');
                localStorage.removeItem('leadDiscoveryRecentLeads');
              }}
            >
              Clear session
            </Button>
          </div>
        </div>

        {isLoading ? (
          <div className="space-y-4">
            <AgentWorkflow currentStep={currentStep} completedSteps={completedSteps} />
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {[...Array(6)].map((_, idx) => (
                <Skeleton key={idx} className="h-48 w-full" />
              ))}
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {filteredLeads.map(lead => (
              <LeadCard key={lead.id} lead={lead} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default LeadDiscovery;
