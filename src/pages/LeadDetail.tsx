import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { AppHeader } from '@/components/layout/AppHeader';
import { SignalCard } from '@/components/leads/SignalCard';
import { ContactCard } from '@/components/leads/ContactCard';
import { MQLScoreGauge } from '@/components/outreach/MQLScoreGauge';
import { Lead, LeadStatus } from '@/types/leads';
import { fetchCompaniesAsLeads, fetchLeadById, updateLeadIntelligence } from '@/api/leads';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { cn } from '@/lib/utils';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  ArrowLeft, Building2, MapPin, Globe, CheckCircle, XCircle,
  Lightbulb, Target, Users, Save, Pencil, Mail, BarChart3, Newspaper
} from 'lucide-react';
import { IndustryResearch } from '@/components/research/IndustryResearch';
import { RAGIndicator } from '@/components/agents/RAGIndicator';
import { apiClient, getApiErrorMessage } from '@/api/client';
import { CompanyLogo } from '@/components/leads/CompanyLogo';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { ExternalLink, Linkedin } from 'lucide-react';

const priorityColors = {
  High: 'bg-priority-high/10 text-priority-high border-priority-high/20',
  Medium: 'bg-priority-medium/10 text-priority-medium border-priority-medium/20',
  Exploratory: 'bg-priority-exploratory/10 text-priority-exploratory border-priority-exploratory/20',
};

const statusColors = {
  New: 'bg-info/10 text-info',
  Validated: 'bg-success/10 text-success',
  Rejected: 'bg-destructive/10 text-destructive',
  Contacted: 'bg-warning/10 text-warning',
  Responded: 'bg-accent/10 text-accent',
};

const LeadDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [lead, setLead] = useState<Lead | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [editedCompanyName, setEditedCompanyName] = useState('');
  const [editedDescription, setEditedDescription] = useState('');
  const [editedPriority, setEditedPriority] = useState<'High' | 'Medium' | 'Exploratory'>('Medium');
  const [editedStatus, setEditedStatus] = useState<LeadStatus>('New');
  const [editedOutreachAngle, setEditedOutreachAngle] = useState('');
  const [selectedDecisionMakerId, setSelectedDecisionMakerId] = useState<string | null>(null);
  const [dmRoles, setDmRoles] = useState<string[] | null>(null);
  const [dmExplanations, setDmExplanations] = useState<string[] | null>(null);
  const [dmSummary, setDmSummary] = useState<string | null>(null);
  const [isLoadingDm, setIsLoadingDm] = useState(false);
  const [dmError, setDmError] = useState<string | null>(null);

  // How Our Company Can Help This Lead (company-fit analysis)
  const [companyFit, setCompanyFit] = useState<{
    fit_summary: string;
    alignment_points: string[];
    suggested_use_cases: string[];
    email_opening: string;
    email_body_outline: string;
    decision_maker_roles: string[];
    decision_maker_rationale: string;
  } | null>(null);
  const [isLoadingCompanyFit, setIsLoadingCompanyFit] = useState(false);
  const [companyFitError, setCompanyFitError] = useState<string | null>(null);

  /** LinkedIn profile viewer: show profile in-app (iframe; fallback to open in new tab) */
  const [linkedInModal, setLinkedInModal] = useState<{ open: boolean; url: string | null; name: string }>({
    open: false,
    url: null,
    name: '',
  });

  useEffect(() => {
    const load = async () => {
      if (!id) {
        setLead(null);
        return;
      }

      try {
        setIsLoading(true);

        let found: Lead | null = null;
        try {
          found = await fetchLeadById(id);
        } catch (fetchErr) {
          // Fallback for cases where single-endpoint is unavailable or ID routes mismatch
          console.warn('LeadById endpoint failed; falling back to recent list:', fetchErr);
          const allLeads = await fetchCompaniesAsLeads(1000);
          found = allLeads.find((l) => l.id === id) ?? null;
        }

        if (!found) {
          throw new Error(`Lead not found by id ${id}`);
        }

        setLead(found);
        setEditedCompanyName(found.companyName);
        setEditedDescription(found.description);
        setEditedPriority(found.priority);
        setEditedStatus(found.status);
        setEditedOutreachAngle(found.outreachAngle);
        if (found.decisionMakers.length > 0) {
          setSelectedDecisionMakerId(found.decisionMakers[0].id);
        }
      } catch (err) {
        console.error('Error loading lead detail', err);
        setLead(null);
      } finally {
        setIsLoading(false);
      }
    };
    load();
  }, [id]);

  useEffect(() => {
    const loadDecisionMakers = async () => {
      if (!lead || !lead.decisionMakers.length) return;

      // Find the currently selected contact; fall back to first contact.
      const selected =
        lead.decisionMakers.find((dm) => dm.id === selectedDecisionMakerId) ??
        lead.decisionMakers[0];

      try {
        setIsLoadingDm(true);
        setDmError(null);
        const resp = await apiClient.post('/api/outreach/decision-makers', {
          lead_company_name: lead.companyName,
          lead_industry: lead.industry,
          lead_description: lead.description,
          lead_outreach_angle: lead.outreachAngle,
          company_size: lead.companySize,
          geography: lead.geography,
          // Pass rich, person-level context for the *selected* contact so the backend
          // can explain why this specific person is (or isn't) the right decision-maker.
          known_decision_makers: [
            [
              selected.name || '',
              selected.role || '',
              selected.department || '',
              selected.relevanceReason || '',
            ]
              .filter(Boolean)
              .join(' | '),
          ],
        });
        setDmRoles(resp.data.recommended_roles ?? []);
        setDmExplanations(resp.data.role_explanations ?? []);
        setDmSummary(resp.data.overall_summary ?? null);
      } catch (err) {
        console.error('Error loading decision-maker analysis', err);
        setDmError('Decision-maker analysis unavailable for this lead.');
      } finally {
        setIsLoadingDm(false);
      }
    };
    loadDecisionMakers();
  }, [lead, selectedDecisionMakerId]);

  if (isLoading && !lead) {
    return (
      <div className="p-6 space-y-4">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-32 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (!lead) {
    return (
      <div className="flex items-center justify-center h-screen">
        <p className="text-muted-foreground">Lead not found.</p>
      </div>
    );
  }

  const websiteHref = lead.website
    ? lead.website.startsWith('http')
      ? lead.website
      : `https://${lead.website}`
    : '#';

  const persistLeadUpdate = async (payload: {
    company_name?: string;
    description?: string;
    priority?: 'High' | 'Medium' | 'Exploratory';
    status?: LeadStatus;
    outreach_angle?: string;
  }) => {
    if (!lead) return;
    try {
      setIsSaving(true);
      const updated = await updateLeadIntelligence(lead.id, payload);
      setLead(updated);
      setEditedCompanyName(updated.companyName);
      setEditedDescription(updated.description);
      setEditedPriority(updated.priority);
      setEditedStatus(updated.status);
      setEditedOutreachAngle(updated.outreachAngle);
    } catch (err) {
      console.error('Failed to persist lead update', err);
    } finally {
      setIsSaving(false);
    }
  };

  const handleValidate = () => {
    if (!lead) return;
    if (lead.status === 'Validated') {
      return;
    }
    if (!window.confirm('Mark this lead as VALIDATED? This means the lead is qualified for outreach.')) {
      return;
    }
    persistLeadUpdate({ status: 'Validated' });
  };

  const handleReject = () => {
    if (!lead) return;
    if (lead.status === 'Rejected') {
      return;
    }
    if (!window.confirm('Permanently reject this lead? Rejected leads are moved to Lost and excluded from outreach.')) {
      return;
    }
    persistLeadUpdate({ status: 'Rejected' });
  };

  const handleCompanyFit = async () => {
    if (!lead) return;
    try {
      setCompanyFitError(null);
      setIsLoadingCompanyFit(true);
      const response = await apiClient.post('/api/outreach/company-fit', {
        lead_company_name: lead.companyName,
        lead_industry: lead.industry,
        lead_description: lead.description,
        lead_outreach_angle: lead.outreachAngle,
      });
      setCompanyFit(response.data);
    } catch (error: unknown) {
      setCompanyFitError(getApiErrorMessage(error, 'Company-fit analysis failed.'));
    } finally {
      setIsLoadingCompanyFit(false);
    }
  };

  const getFollowUpStrategy = (score: number, tag: string): string => {
    if (tag === 'High-Intent Prospect' || score >= 80) {
      return 'High-intent: prioritize immediate outreach, propose a specific meeting slot or demo within 3 business days, and keep the sequence short and direct.';
    }
    if (tag === 'Warm Lead' || score >= 50) {
      return 'Warm lead: run a 2–3 touch sequence over 10–14 days with soft CTAs, each email anchored in a concrete use case or metric.';
    }
    return 'Cold lead: move to a light nurture track with occasional value-first emails and revisit when new intent signals appear.';
  };

  return (
    <div>
      <AppHeader title={lead.companyName} subtitle={`${lead.industry} · ${lead.geography}`} />
      <div className="p-6 space-y-6">
        <Button variant="ghost" size="sm" onClick={() => navigate(-1)} className="gap-2 text-muted-foreground">
          <ArrowLeft className="w-4 h-4" /> Back
        </Button>

        {/* Company Overview */}
        <div className="bg-card border border-border rounded-xl p-6">
          <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-6">
            <div className="flex items-start gap-4 flex-1">
              <CompanyLogo companyName={lead.companyName} website={lead.website} size="lg" />
              <div className="space-y-2">
                <div className="flex items-center gap-2 flex-wrap">
                  <h2 className="text-2xl font-display font-bold text-foreground">{lead.companyName}</h2>
                  <Badge className={cn("border", priorityColors[lead.priority])}>{lead.priority} Priority</Badge>
                  <Badge className={cn(statusColors[lead.status])}>{lead.status}</Badge>
                </div>
                <p className="text-sm text-muted-foreground max-w-2xl">{lead.description}</p>
                <div className="flex items-center gap-4 text-sm text-muted-foreground">
                  <span className="flex items-center gap-1"><Building2 className="w-4 h-4" /> {lead.companySize}</span>
                  <span className="flex items-center gap-1"><MapPin className="w-4 h-4" /> {lead.geography}</span>
                  <a
                    className="flex items-center gap-1 hover:text-primary hover:underline"
                    href={websiteHref}
                    target="_blank"
                    rel="noreferrer"
                  >
                    <Globe className="w-4 h-4" /> {lead.website}
                  </a>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-6">
              <MQLScoreGauge score={lead.mqlScore} tag={lead.mqlTag} size="lg" />
              <div className="flex flex-col gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  className="gap-1 text-success border-success/30"
                  onClick={handleValidate}
                  disabled={isSaving || lead.status === 'Validated' || lead.status === 'Rejected'}
                >
                  <CheckCircle className="w-3 h-3" /> Validate
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  className="gap-1 text-destructive border-destructive/30"
                  onClick={handleReject}
                  disabled={isSaving || lead.status === 'Rejected'}
                >
                  <XCircle className="w-3 h-3" /> Reject
                </Button>
                <Button
                  variant="default"
                  size="sm"
                  className="gap-1 bg-[#FF9800] hover:bg-[#F57C00] text-white"
                  onClick={() => navigate(`/outreach?leadId=${lead.id}`)}
                >
                  <Mail className="w-3 h-3" /> Start Outreach
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  className="gap-1"
                  onClick={() => setIsEditing((prev) => !prev)}
                >
                  <Pencil className="w-3 h-3" /> {isEditing ? 'Cancel Edit' : 'Edit Lead'}
                </Button>
                {isEditing && (
                  <Button
                    variant="default"
                    size="sm"
                    className="gap-1"
                    onClick={() =>
                      persistLeadUpdate({
                        company_name: editedCompanyName,
                        description: editedDescription,
                        priority: editedPriority,
                        status: editedStatus,
                        outreach_angle: editedOutreachAngle,
                      })
                    }
                    disabled={isSaving}
                  >
                    <Save className="w-3 h-3" /> {isSaving ? 'Saving...' : 'Save'}
                  </Button>
                )}
              </div>
            </div>
          </div>
        </div>

        {isEditing && (
          <div className="bg-card border border-border rounded-xl p-5 space-y-4">
            <h3 className="font-display font-semibold text-foreground text-sm">Edit Lead Intelligence</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <p className="text-xs text-muted-foreground mb-1">Company Name</p>
                <Input value={editedCompanyName} onChange={(e) => setEditedCompanyName(e.target.value)} />
              </div>
              <div>
                <p className="text-xs text-muted-foreground mb-1">Priority</p>
                <Select
                  value={editedPriority}
                  onValueChange={(v: 'High' | 'Medium' | 'Exploratory') => setEditedPriority(v)}
                >
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="High">High</SelectItem>
                    <SelectItem value="Medium">Medium</SelectItem>
                    <SelectItem value="Exploratory">Exploratory</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <p className="text-xs text-muted-foreground mb-1">Status</p>
                <Select value={editedStatus} onValueChange={(v) => setEditedStatus(v as LeadStatus)}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="New">New</SelectItem>
                    <SelectItem value="Validated">Validated</SelectItem>
                    <SelectItem value="Contacted">Contacted</SelectItem>
                    <SelectItem value="Responded">Responded</SelectItem>
                    <SelectItem value="Rejected">Rejected</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="md:col-span-2">
                <p className="text-xs text-muted-foreground mb-1">Company Overview</p>
                <Textarea value={editedDescription} onChange={(e) => setEditedDescription(e.target.value)} rows={4} />
              </div>
              <div className="md:col-span-2">
                <p className="text-xs text-muted-foreground mb-1">Outreach Angle</p>
                <Textarea
                  value={editedOutreachAngle}
                  onChange={(e) => setEditedOutreachAngle(e.target.value)}
                  rows={4}
                />
              </div>
            </div>
          </div>
        )}

        {/* AI Profile Intelligence (replaces research panel on Lead Pipeline) */}
        <div className="bg-card border border-border rounded-xl p-6 shadow-md space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-display font-semibold text-foreground flex items-center gap-2">
              <BarChart3 className="w-5 h-5 text-purple-600" /> AI Profile Intelligence
            </h3>
            <RAGIndicator useCasesRetrieved={lead.suggestedUseCases.length} />
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="space-y-2">
              <p className="text-xs text-muted-foreground font-medium">Company Summary</p>
              <p className="text-sm text-foreground">{lead.description}</p>
            </div>
            <div className="space-y-2">
              <p className="text-xs text-muted-foreground font-medium">Industry Insights</p>
              {lead.industryInsight ? (
                <p className="text-sm text-foreground">{lead.industryInsight}</p>
              ) : (
                <p className="text-sm text-muted-foreground italic">
                  Industry insight will appear for newly discovered leads.
                </p>
              )}
            </div>
            <div className="space-y-2">
              <p className="text-xs text-muted-foreground font-medium">Top Pain Points</p>
              {lead.painPoints && lead.painPoints.length > 0 ? (
                <ul className="space-y-1">
                  {lead.painPoints.map((pp, idx) => (
                    <li key={idx} className="text-sm text-foreground flex items-start gap-1">
                      <span className="text-destructive mt-0.5 font-bold">!</span> {pp}
                    </li>
                  ))}
                </ul>
              ) : (
                <ul className="space-y-1">
                  {lead.suggestedUseCases.slice(0, 3).map((uc) => (
                    <li key={uc.id} className="text-sm text-foreground flex items-start gap-1">
                      <span className="text-primary mt-0.5">•</span> {uc.title}
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div className="flex justify-center md:col-span-3">
              <MQLScoreGauge score={lead.mqlScore} tag={lead.mqlTag} size="lg" />
            </div>
          </div>
          <div className="rounded-md border border-border p-3 bg-muted/10">
            <p className="text-xs text-muted-foreground font-medium mb-1">Suggested Follow-up Strategy</p>
            <p className="text-sm text-foreground">{getFollowUpStrategy(lead.mqlScore, lead.mqlTag)}</p>
          </div>
          <div className="rounded-md border border-border p-3 bg-muted/20">
            <p className="text-xs text-muted-foreground font-medium mb-1">Use Case Mapping</p>
            <p className="text-sm text-foreground">
              {lead.suggestedUseCases.slice(0, 2).map((u) => u.title).join(' → ')}
            </p>
          </div>
        </div>

        {/* How Our Company Can Help This Lead */}
        <div className="bg-card border border-border rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-display font-semibold text-foreground text-sm">
              How Our Company Can Help This Lead
            </h3>
            <Button
              variant="outline"
              size="sm"
              className="gap-1 text-xs"
              disabled={isLoadingCompanyFit}
              onClick={handleCompanyFit}
            >
              {isLoadingCompanyFit ? 'Analyzing…' : (
                <>
                  <BarChart3 className="w-3 h-3" /> Analyze Fit
                </>
              )}
            </Button>
          </div>
          {companyFitError && <p className="text-xs text-destructive">{companyFitError}</p>}
          {companyFit ? (
            <div className="space-y-2 text-sm">
              <p className="text-foreground">{companyFit.fit_summary}</p>
              {(companyFit.decision_maker_roles?.length ?? 0) > 0 && (
                <div className="space-y-1">
                  <p className="text-xs font-medium text-muted-foreground">Recommended Decision-Maker Roles</p>
                  <p className="text-xs text-foreground">{companyFit.decision_maker_roles.join(' · ')}</p>
                  {companyFit.decision_maker_rationale && (
                    <p className="text-[11px] text-muted-foreground">{companyFit.decision_maker_rationale}</p>
                  )}
                </div>
              )}
              {(companyFit.alignment_points?.length ?? 0) > 0 && (
                <div className="space-y-1">
                  <p className="text-xs font-medium text-muted-foreground">Key Alignment Points</p>
                  <ul className="list-disc list-inside text-xs text-foreground space-y-0.5">
                    {companyFit.alignment_points.map((pt, idx) => (
                      <li key={idx}>{pt}</li>
                    ))}
                  </ul>
                </div>
              )}
              {(companyFit.suggested_use_cases?.length ?? 0) > 0 && (
                <div className="space-y-1">
                  <p className="text-xs font-medium text-muted-foreground">Suggested Use Cases</p>
                  <ul className="list-disc list-inside text-xs text-foreground space-y-0.5">
                    {companyFit.suggested_use_cases.map((uc, idx) => (
                      <li key={idx}>{uc}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ) : (
            <p className="text-xs text-muted-foreground">
              Use the crawler to ingest your own company website, then click &quot;Analyze Fit&quot; to see how your
              capabilities align with this lead.
            </p>
          )}
        </div>

        {/* Outreach Angle */}
        <div className="bg-card border border-border rounded-xl p-5 border-l-4 border-l-primary">
          <div className="flex items-start gap-3">
            <Lightbulb className="w-5 h-5 text-primary flex-shrink-0 mt-0.5" />
            <div className="flex-1">
              <div className="flex items-center justify-between mb-1">
                <h3 className="font-display font-semibold text-foreground text-sm">Recommended Outreach Angle</h3>
                <RAGIndicator useCasesRetrieved={lead.suggestedUseCases.length} />
              </div>
              <p className="text-sm text-muted-foreground">{lead.outreachAngle}</p>
            </div>
          </div>
        </div>

        <Tabs defaultValue="signals" className="space-y-4">
          <TabsList className="bg-muted flex flex-wrap h-auto gap-1 p-1">
            <TabsTrigger value="signals" className="gap-1"><Target className="w-3 h-3" /> Signals ({lead.signals.length})</TabsTrigger>
            <TabsTrigger value="contacts" className="gap-1"><Users className="w-3 h-3" /> Decision Makers ({lead.decisionMakers.length})</TabsTrigger>
            <TabsTrigger value="usecases" className="gap-1"><Lightbulb className="w-3 h-3" /> Use Cases ({lead.suggestedUseCases.length})</TabsTrigger>
            <TabsTrigger value="industry-research" className="gap-1"><Newspaper className="w-3 h-3" /> Industry Research</TabsTrigger>
          </TabsList>

          <TabsContent value="signals" className="space-y-3">
            <h3 className="font-display font-semibold text-foreground">Detected Opportunity Signals</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {lead.signals.map(signal => (
                <SignalCard key={signal.id} signal={signal} />
              ))}
            </div>
          </TabsContent>

          <TabsContent value="contacts" className="space-y-3">
            <h3 className="font-display font-semibold text-foreground text-[15px]">Decision Makers</h3>
            <div className="space-y-4">
              {isLoadingDm && (
                <div className="space-y-2">
                  <Skeleton className="h-3 w-40" />
                  <Skeleton className="h-3 w-full" />
                  <Skeleton className="h-3 w-5/6" />
                </div>
              )}
              {dmError && (
                <p className="text-xs text-destructive">{dmError}</p>
              )}
              {!isLoadingDm && !dmError && (dmRoles?.length > 0 || dmSummary || (dmExplanations?.length ?? 0) > 0) && (
                <>
                  {dmRoles && dmRoles.length > 0 && (
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-semibold text-slate-700 dark:text-slate-300">Recommended senior roles:</span>
                      {dmRoles.map((role, idx) => (
                        <Badge key={idx} variant="secondary" className="text-xs font-medium px-2.5 py-1">
                          {role}
                        </Badge>
                      ))}
                    </div>
                  )}
                  {dmSummary && (
                    <div className="rounded-xl border-2 border-primary/25 bg-gradient-to-br from-primary/10 to-primary/5 p-5 shadow-sm">
                      <p className="text-xs font-bold text-primary uppercase tracking-wider mb-3">Who to approach first</p>
                      <p className="text-[15px] text-slate-800 dark:text-slate-200 leading-[1.65] font-normal">
                        {dmSummary}
                      </p>
                    </div>
                  )}
                  {dmExplanations && dmExplanations.length > 0 && (
                    <div className="space-y-4">
                      <p className="text-xs font-bold text-slate-600 dark:text-slate-400 uppercase tracking-wider">Why each role matters</p>
                      {dmExplanations.map((exp, idx) => {
                        const roleLabel = dmRoles && dmRoles[idx] ? dmRoles[idx] : `Key point ${idx + 1}`;
                        return (
                          <div
                            key={idx}
                            className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900/50 p-5 shadow-sm border-l-4 border-l-primary transition-all"
                          >
                            <p className="text-sm font-bold text-primary mb-3">{roleLabel}</p>
                            <p className="text-[14px] text-slate-700 dark:text-slate-300 leading-[1.7]">
                              {exp}
                            </p>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </>
              )}
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {lead.decisionMakers.map(dm => {
                const isSelected = dm.id === selectedDecisionMakerId;
                return (
                  <button
                    key={dm.id}
                    type="button"
                    onClick={() => setSelectedDecisionMakerId(dm.id)}
                    className={cn(
                      'text-left rounded-lg transition-all focus:outline-none focus:ring-2 focus:ring-primary/50',
                      isSelected ? 'ring-2 ring-primary/60 ring-offset-1 ring-offset-background' : ''
                    )}
                  >
                    <ContactCard
                      contact={dm}
                      onLinkedInClick={(url, name) =>
                        setLinkedInModal({ open: true, url, name })
                      }
                    />
                  </button>
                );
              })}
            </div>
          </TabsContent>

          <TabsContent value="usecases" className="space-y-3">
            <h3 className="font-display font-semibold text-foreground">Suggested AI Use Cases</h3>
            <div className="space-y-3">
              {lead.suggestedUseCases.map(uc => (
                <div key={uc.id} className="bg-card border border-border rounded-lg p-4 hover:shadow-card transition-shadow">
                  <div className="flex items-start justify-between">
                    <div>
                      <h4 className="font-medium text-sm text-foreground">{uc.title}</h4>
                      <p className="text-xs text-muted-foreground mt-1">{uc.description}</p>
                    </div>
                    <Badge variant="outline" className="text-xs flex-shrink-0">
                      {uc.relevance}% relevant
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          </TabsContent>

          <TabsContent value="industry-research" className="space-y-3">
            <IndustryResearch
              industry={lead.industry || 'General'}
              companyName={lead.companyName}
              website={lead.website}
              description={lead.description}
              status={lead.status}
            />
          </TabsContent>

        </Tabs>
      </div>

      {/* LinkedIn profile: open in-app modal with clear CTA (LinkedIn blocks iframes) */}
      <Dialog open={linkedInModal.open} onOpenChange={(open) => setLinkedInModal((prev) => ({ ...prev, open }))}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Linkedin className="w-5 h-5 text-[#0A66C2]" />
              {linkedInModal.name}
            </DialogTitle>
          </DialogHeader>
          {linkedInModal.url && (
            <div className="flex flex-col items-center gap-6 py-4">
              <p className="text-sm text-muted-foreground text-center">
                LinkedIn doesn’t allow profiles to be embedded on other sites. Open the profile on LinkedIn to view full details.
              </p>
              <Button
                variant="default"
                size="lg"
                className="gap-2 bg-[#0A66C2] hover:bg-[#004182] text-white w-full sm:w-auto"
                onClick={() => window.open(linkedInModal.url!, '_blank', 'noopener,noreferrer')}
              >
                <ExternalLink className="w-4 h-4" /> Open profile on LinkedIn
              </Button>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default LeadDetail;
