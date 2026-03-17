import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { AppHeader } from '@/components/layout/AppHeader';
import { SignalCard } from '@/components/leads/SignalCard';
import { ContactCard } from '@/components/leads/ContactCard';
import { MQLScoreGauge } from '@/components/outreach/MQLScoreGauge';
import { Lead, LeadStatus } from '@/types/leads';
import { fetchCompaniesAsLeads, updateLeadIntelligence } from '@/api/leads';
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
  Lightbulb, Target, Users, Save, Pencil, Mail
} from 'lucide-react';
import { IndustryResearch } from '@/components/research/IndustryResearch';
import { RAGIndicator } from '@/components/agents/RAGIndicator';
import { apiClient } from '@/api/client';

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

  useEffect(() => {
    const load = async () => {
      try {
        setIsLoading(true);
        const allLeads = await fetchCompaniesAsLeads();
        const found = allLeads.find((l) => l.id === id);
        setLead(found ?? null);
        if (found) {
          setEditedCompanyName(found.companyName);
          setEditedDescription(found.description);
          setEditedPriority(found.priority);
          setEditedStatus(found.status);
          setEditedOutreachAngle(found.outreachAngle);
          if (found.decisionMakers.length > 0) {
            setSelectedDecisionMakerId(found.decisionMakers[0].id);
          }
        }
      } catch (err) {
        console.error('Error loading lead detail', err);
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
    persistLeadUpdate({ status: 'Validated' });
  };

  const handleReject = () => {
    persistLeadUpdate({ status: 'Rejected' });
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
              <div className="w-14 h-14 rounded-xl gradient-primary flex items-center justify-center text-xl font-bold text-primary-foreground flex-shrink-0">
                {lead.companyName.charAt(0)}
              </div>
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
                  disabled={isSaving}
                >
                  <CheckCircle className="w-3 h-3" /> Validate
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  className="gap-1 text-destructive border-destructive/30"
                  onClick={handleReject}
                  disabled={isSaving}
                >
                  <XCircle className="w-3 h-3" /> Reject
                </Button>
                <Button
                  variant="default"
                  size="sm"
                  className="gap-1 bg-purple-600 hover:bg-purple-700"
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

        {/* Industry Research */}
        <IndustryResearch
          industry={lead.industry}
          companyName={lead.companyName}
          website={lead.website}
          description={lead.description}
          status={lead.status}
        />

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
          <TabsList className="bg-muted">
            <TabsTrigger value="signals" className="gap-1"><Target className="w-3 h-3" /> Signals ({lead.signals.length})</TabsTrigger>
            <TabsTrigger value="contacts" className="gap-1"><Users className="w-3 h-3" /> Decision Makers ({lead.decisionMakers.length})</TabsTrigger>
            <TabsTrigger value="usecases" className="gap-1"><Lightbulb className="w-3 h-3" /> Use Cases ({lead.suggestedUseCases.length})</TabsTrigger>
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
            <div className="space-y-2">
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
              {!isLoadingDm && !dmError && dmRoles && dmRoles.length > 0 && (
                <div className="rounded-md border border-border p-3 bg-muted/20 space-y-1">
                  <p className="text-[13px] font-medium text-muted-foreground">
                    Recommended senior roles to approach
                  </p>
                  <p className="text-[13px] text-foreground">
                    {dmRoles.join(' · ')}
                  </p>
                  {dmSummary && (
                    <p className="text-[12px] text-muted-foreground">
                      {dmSummary}
                    </p>
                  )}
                  {dmExplanations && dmExplanations.length > 0 && (
                    <ul className="list-disc list-inside text-[12px] text-foreground space-y-0.5 mt-1">
                      {dmExplanations.map((exp, idx) => (
                        <li key={idx}>{exp}</li>
                      ))}
                    </ul>
                  )}
                </div>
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
                    <ContactCard contact={dm} />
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

        </Tabs>
      </div>
    </div>
  );
};

export default LeadDetail;
