import { useEffect, useState } from 'react';
import { AppHeader } from '@/components/layout/AppHeader';
import { MQLScoreGauge } from '@/components/outreach/MQLScoreGauge';
import { EmailGenerator } from '@/components/outreach/EmailGenerator';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';
import { Lead } from '@/types/leads';
import { Building2, MapPin, ChevronRight, BarChart3, Mail, Clock, Send, ArrowLeft } from 'lucide-react';
import { RAGIndicator } from '@/components/agents/RAGIndicator';
import { IndustryResearch } from '@/components/research/IndustryResearch';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import axios from 'axios';
import { fetchCompaniesAsLeads } from '@/api/leads';

function getErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    const detail = (error.response?.data as { detail?: unknown } | undefined)?.detail;
    if (typeof detail === 'string') return detail;
    if (detail !== undefined) return JSON.stringify(detail);
    return error.message || fallback;
  }
  if (error instanceof Error) return error.message;
  return fallback;
}

const Outreach = () => {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [selectedLead, setSelectedLead] = useState<Lead | null>(null);
  const [automationMessage, setAutomationMessage] = useState<string | null>(null);
  const [isLoadingLeads, setIsLoadingLeads] = useState(false);
  const [automationError, setAutomationError] = useState<string | null>(null);
  const [isAutoSending, setIsAutoSending] = useState(false);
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
  // Only show validated leads in Outreach Hub
  const validLeads = leads.filter(l => l.status === 'Validated');
  const [isListVisible, setIsListVisible] = useState(true);

  const mqlTagColors: Record<string, string> = {
    'Cold Lead': 'bg-muted text-muted-foreground',
    'Warm Lead': 'bg-warning/10 text-warning',
    'High-Intent Prospect': 'bg-success/10 text-success',
  };

  const getFollowUpStrategy = (score: number, tag: string): string => {
    if (tag === 'High-Intent Prospect' || score >= 80) {
      return 'High-intent: prioritize immediate outreach, propose a specific meeting slot or demo within 3 business days, and keep the sequence short and direct.';
    }
    if (tag === 'Warm Lead' || score >= 50) {
      return 'Warm lead: run a 2–3 touch sequence over 10–14 days with soft CTAs, each email anchored in a concrete use case or metric.';
    }
    return 'Cold lead: move to a light nurture track with occasional value-first emails and revisit when new intent signals (hiring, funding, product launches) appear.';
  };

  const handleFollowUp = async () => {
    if (!selectedLead) return;
    try {
      setAutomationError(null);
      const response = await axios.post('http://localhost:8000/api/outreach/follow-up-strategy', {
        company_name: selectedLead.companyName,
        contact_name: selectedLead.decisionMakers[0]?.name || 'Decision Maker',
        subject: `Follow-up for ${selectedLead.companyName}`,
        body: selectedLead.outreachAngle,
      });
      setAutomationMessage(response.data.message);
    } catch (error: unknown) {
      setAutomationError(getErrorMessage(error, 'Follow-up generation failed.'));
    }
  };

  const handleSentiment = async () => {
    const reply = window.prompt('Paste a prospect reply to analyze sentiment');
    if (!reply) return;
    try {
      setAutomationError(null);
      const response = await axios.post('http://localhost:8000/api/outreach/reply-sentiment', {
        reply_text: reply,
      });
      setAutomationMessage(
        `Sentiment: ${response.data.sentiment} (${response.data.confidence}%) - ${response.data.rationale}`,
      );
    } catch (error: unknown) {
      setAutomationError(getErrorMessage(error, 'Sentiment analysis failed.'));
    }
  };

  const handleCRMExport = async () => {
    if (!selectedLead) return;
    try {
      setAutomationError(null);
      const response = await axios.post('http://localhost:8000/api/outreach/export-crm', {
        company_name: selectedLead.companyName,
        contact_name: selectedLead.decisionMakers[0]?.name || 'Decision Maker',
        contact_email: selectedLead.decisionMakers[0]?.email || null,
        industry: selectedLead.industry,
        mql_score: selectedLead.mqlScore,
        qualification_tag: selectedLead.mqlTag,
        outreach_angle: selectedLead.outreachAngle,
      });
      setAutomationMessage(response.data.message);
    } catch (error: unknown) {
      setAutomationError(getErrorMessage(error, 'CRM export failed.'));
    }
  };

  const handleAutoSend = async () => {
    if (!selectedLead) return;
    try {
      setAutomationError(null);
      setAutomationMessage(null);
      setIsAutoSending(true);

      // 1) Generate a tailored email based on lead + our company data
      const generateResponse = await axios.post('http://localhost:8000/api/outreach/generate', {
        company_name: selectedLead.companyName,
        contact_name: selectedLead.decisionMakers[0]?.name || selectedLead.decisionMakers[0]?.role || 'Decision Maker',
        industry: selectedLead.industry,
        tone: 'Professional',
        length: 'Comprehensive',
        email_type: 'Standard Business',
        cta_style: 'Meeting Request',
        company_context: selectedLead.description,
        outreach_angle: selectedLead.outreachAngle,
        decision_maker_roles: selectedLead.decisionMakers.map(dm => dm.role),
        company_size: selectedLead.companySize,
        buying_signal_count: selectedLead.signals.length,
        engagement_level: 'Unknown',
      });

      const draft = generateResponse.data as { subject: string; body: string };

      // 2) Auto-send (mark as sent) via backend
      const sendResponse = await axios.post('http://localhost:8000/api/outreach/send', {
        // These Outreach Hub leads are company-level, not rows in backend `leads`,
        // so we omit `lead_id` to avoid foreign-key violations.
        lead_id: null,
        contact_email: selectedLead.decisionMakers[0]?.email || null,
        company_name: selectedLead.companyName,
        contact_name: selectedLead.decisionMakers[0]?.name || 'Decision Maker',
        subject: draft.subject,
        body: draft.body,
      });

      setAutomationMessage(sendResponse.data.message || 'Email generated and marked as sent.');
    } catch (error: unknown) {
      setAutomationError(getErrorMessage(error, 'Auto-send failed.'));
    } finally {
      setIsAutoSending(false);
    }
  };

  const handleCompanyFit = async () => {
    if (!selectedLead) return;
    try {
      setCompanyFitError(null);
      setIsLoadingCompanyFit(true);
      const response = await axios.post('http://localhost:8000/api/outreach/company-fit', {
        lead_company_name: selectedLead.companyName,
        lead_industry: selectedLead.industry,
        lead_description: selectedLead.description,
        lead_outreach_angle: selectedLead.outreachAngle,
      });
      setCompanyFit(response.data);
    } catch (error: unknown) {
      setCompanyFitError(getErrorMessage(error, 'Company-fit analysis failed.'));
    } finally {
      setIsLoadingCompanyFit(false);
    }
  };

  const loadLeads = async () => {
    try {
      setIsLoadingLeads(true);
      const mapped = await fetchCompaniesAsLeads(50);
      setLeads(mapped);
    } catch (error) {
      console.error('Error loading leads:', error);
    } finally {
      setIsLoadingLeads(false);
    }
  };

  useEffect(() => {
    loadLeads();
  }, []);

  return (
    <div>
      <AppHeader title="Outreach Hub" subtitle="AI-powered personalized email generation and MQL qualification" />
      <div className="p-6">
        <div
          className={cn(
            "grid gap-6",
            isListVisible ? "grid-cols-1 lg:grid-cols-3" : "grid-cols-1",
          )}
        >
          {/* Lead list */}
          {isListVisible && (
            <div className="space-y-3">
              {/* List header */}
              <div className="flex items-center justify-between px-1">
                <div>
                  <h3 className="font-display font-semibold text-foreground text-sm">
                    Select Contact
                  </h3>
                  <p className="text-[11px] text-muted-foreground">
                    Choose a company to see AI intelligence & generate outreach.
                  </p>
                </div>
                <span className="text-[11px] px-2 py-1 rounded-full bg-muted text-muted-foreground">
                  {validLeads.length} leads
                </span>
              </div>

              {/* List body */}
              <div className="space-y-2 max-h-[calc(100vh-200px)] overflow-y-auto pr-1">
                {isLoadingLeads ? (
                  [...Array(6)].map((_, idx) => (
                    <Skeleton key={idx} className="h-20 w-full" />
                  ))
                ) : (
                  validLeads.map((lead) => {
                    const isActive = selectedLead?.id === lead.id;
                    return (
                      <button
                        key={lead.id}
                        type="button"
                        onClick={() => {
                          setSelectedLead(lead);
                          setIsListVisible(false);
                        }}
                        className={cn(
                          'w-full text-left bg-card/90 border rounded-xl px-3 py-2.5 cursor-pointer transition-all flex items-center justify-between gap-3 hover:shadow-sm hover:border-primary/40',
                          isActive
                            ? 'border-primary shadow-glow'
                            : 'border-border'
                        )}
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          <div className="w-9 h-9 rounded-lg gradient-primary flex items-center justify-center text-xs font-bold text-primary-foreground flex-shrink-0">
                            {lead.companyName.charAt(0)}
                          </div>
                          <div className="min-w-0">
                            <p className="text-sm font-medium text-foreground truncate">
                              {lead.companyName}
                            </p>
                            <div className="flex items-center gap-1 text-[11px] text-muted-foreground">
                              <Building2 className="w-3 h-3" />
                              <span className="truncate">{lead.industry}</span>
                            </div>
                          </div>
                        </div>
                        <div className="flex flex-col items-end gap-1 flex-shrink-0">
                          <span className="text-[11px] px-2 py-0.5 rounded-full bg-muted text-muted-foreground">
                            MQL {lead.mqlScore}
                          </span>
                          <ChevronRight className="w-4 h-4 text-muted-foreground opacity-60" />
                        </div>
                      </button>
                    );
                  })
                )}
              </div>
            </div>
          )}

          {/* Detail panel */}
          <div className={cn("space-y-5", isListVisible && "lg:col-span-2")}>
            {isLoadingLeads ? (
              <div className="space-y-4">
                <Skeleton className="h-40 w-full" />
                <Skeleton className="h-32 w-full" />
                <Skeleton className="h-24 w-full" />
              </div>
            ) : selectedLead ? (
              <>
                {/* Back to list (mobile / full-width mode) */}
                {!isListVisible && (
                  <Button
                    variant="ghost"
                    size="sm"
                    className="gap-2 text-muted-foreground"
                    onClick={() => setIsListVisible(true)}
                  >
                    <ArrowLeft className="w-4 h-4" />
                    Back to contact list
                  </Button>
                )}
                {/* Industry Research */}
                <IndustryResearch industry={selectedLead.industry} />

                {/* AI Profile Intelligence Panel */}
                <div className="bg-card border border-border rounded-xl p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="font-display font-semibold text-foreground flex items-center gap-2">
                      <BarChart3 className="w-4 h-4 text-primary" /> AI Profile Intelligence
                    </h3>
                    <RAGIndicator useCasesRetrieved={selectedLead.suggestedUseCases.length} />
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div className="space-y-2">
                      <p className="text-xs text-muted-foreground font-medium">Company Summary</p>
                      <p className="text-sm text-foreground">{selectedLead.description}</p>
                    </div>
                    <div className="space-y-2">
                      <p className="text-xs text-muted-foreground font-medium">Industry Insights</p>
                      <p className="text-sm text-foreground">
                        {selectedLead.industry} buyers usually prioritize measurable ROI, automation efficiency,
                        and risk-managed AI rollout.
                      </p>
                    </div>
                    <div className="space-y-2">
                      <p className="text-xs text-muted-foreground font-medium">Top Pain Points</p>
                      <ul className="space-y-1">
                        {selectedLead.suggestedUseCases.slice(0, 3).map(uc => (
                          <li key={uc.id} className="text-xs text-foreground flex items-start gap-1">
                            <span className="text-primary mt-0.5">•</span> {uc.title}
                          </li>
                        ))}
                      </ul>
                    </div>
                    <div className="flex justify-center md:col-span-3">
                      <MQLScoreGauge score={selectedLead.mqlScore} tag={selectedLead.mqlTag} size="lg" />
                    </div>
                  </div>
                  <div className="rounded-md border border-border p-3 bg-muted/10">
                    <p className="text-xs text-muted-foreground font-medium mb-1">Suggested Follow-up Strategy</p>
                    <p className="text-xs text-foreground">
                      {getFollowUpStrategy(selectedLead.mqlScore, selectedLead.mqlTag)}
                    </p>
                  </div>
                  <div className="rounded-md border border-border p-3 bg-muted/20">
                    <p className="text-xs text-muted-foreground font-medium mb-1">Use Case Mapping</p>
                    <p className="text-sm text-foreground">
                      {selectedLead.suggestedUseCases.slice(0, 2).map((u) => u.title).join(' -> ')}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge className={cn("text-xs", mqlTagColors[selectedLead.mqlTag])}>{selectedLead.mqlTag}</Badge>
                    <Badge variant="outline" className="text-xs">{selectedLead.companySize}</Badge>
                    <Badge variant="outline" className="text-xs flex items-center gap-1">
                      <MapPin className="w-3 h-3" /> {selectedLead.geography}
                    </Badge>
                  </div>
                </div>

                {/* Company Fit Engine */}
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
                      {isLoadingCompanyFit ? (
                        'Analyzing...'
                      ) : (
                        <>
                          <BarChart3 className="w-3 h-3" /> Analyze Fit
                        </>
                      )}
                    </Button>
                  </div>
                  {companyFitError && (
                    <p className="text-xs text-destructive">{companyFitError}</p>
                  )}
                  {companyFit ? (
                    <div className="space-y-2 text-sm">
                      <p className="text-foreground">{companyFit.fit_summary}</p>
                      {companyFit.decision_maker_roles.length > 0 && (
                        <div className="space-y-1">
                          <p className="text-xs font-medium text-muted-foreground">
                            Recommended Decision-Maker Roles
                          </p>
                          <p className="text-xs text-foreground">
                            {companyFit.decision_maker_roles.join(' · ')}
                          </p>
                          {companyFit.decision_maker_rationale && (
                            <p className="text-[11px] text-muted-foreground">
                              {companyFit.decision_maker_rationale}
                            </p>
                          )}
                        </div>
                      )}
                      {companyFit.alignment_points.length > 0 && (
                        <div className="space-y-1">
                          <p className="text-xs font-medium text-muted-foreground">Key Alignment Points</p>
                          <ul className="list-disc list-inside text-xs text-foreground space-y-0.5">
                            {companyFit.alignment_points.map((pt, idx) => (
                              <li key={idx}>{pt}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                      {companyFit.suggested_use_cases.length > 0 && (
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
                      Use the crawler to ingest your own company website, then click &quot;Analyze Fit&quot;
                      to see how your capabilities align with this lead.
                    </p>
                  )}
                </div>

                {/* Outreach angle */}
                <div className="bg-card border border-border rounded-xl p-5 border-l-4 border-l-accent">
                  <p className="text-xs text-muted-foreground font-medium mb-1">AI-Detected Opportunity Angle</p>
                  <p className="text-sm text-foreground">{selectedLead.outreachAngle}</p>
                </div>

                {/* Email Generator */}
                <div className="bg-card border border-border rounded-xl p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="font-display font-semibold text-foreground flex items-center gap-2">
                      <Mail className="w-4 h-4 text-primary" /> Email Generator
                    </h3>
                    <RAGIndicator
                      useCasesRetrieved={selectedLead.suggestedUseCases.length}
                      caseStudiesRetrieved={selectedLead.suggestedUseCases.filter(
                        (uc) => uc.id.includes('cs-'),
                      ).length}
                    />
                  </div>
                  {isListVisible === false && (
                    <div className="flex justify-end">
                      <Button
                        variant="outline"
                        size="sm"
                        className="gap-1 text-xs"
                        onClick={() => setIsListVisible(true)}
                      >
                        Change lead
                      </Button>
                    </div>
                  )}
                  {selectedLead.decisionMakers.length > 0 ? (
                    <EmailGenerator
                      contacts={selectedLead.decisionMakers.map(dm => ({
                        id: dm.id,
                        name: dm.name || dm.role,
                        role: dm.role,
                        email: dm.email,
                        linkedinUrl: dm.linkedinUrl,
                      }))}
                      companyName={selectedLead.companyName}
                      industry={selectedLead.industry}
                      outreachAngle={selectedLead.outreachAngle}
                      companyContext={selectedLead.description}
                      companySize={selectedLead.companySize}
                      geography={selectedLead.geography}
                      signalsCount={selectedLead.signals.length}
                      engagementLevel={
                        selectedLead.status === 'Responded'
                          ? 'High'
                          : selectedLead.status === 'Contacted'
                          ? 'Medium'
                          : 'Unknown'
                      }
                      decisionMakerRoles={selectedLead.decisionMakers.map(dm => dm.role)}
                    />
                  ) : (
                    <p className="text-xs text-muted-foreground">
                      No decision makers available for this lead yet. Run contact identification or add contacts
                      before generating outreach.
                    </p>
                  )}
                </div>

                {/* Automation options */}
                <div className="bg-card border border-border rounded-xl p-5">
                  <h3 className="font-display font-semibold text-foreground text-sm mb-3">Automation</h3>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      className="gap-1 text-xs"
                      disabled={isAutoSending || !selectedLead}
                      onClick={handleAutoSend}
                    >
                      <Send className="w-3 h-3" />
                      {isAutoSending ? 'Auto-sending...' : 'Auto-send'}
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      className="gap-1 text-xs"
                      onClick={handleFollowUp}
                      disabled={!selectedLead}
                    >
                      <Clock className="w-3 h-3" /> Follow-up AI
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      className="gap-1 text-xs"
                      onClick={handleSentiment}
                      disabled={!selectedLead}
                    >
                      <BarChart3 className="w-3 h-3" /> Sentiment
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      className="gap-1 text-xs"
                      onClick={handleCRMExport}
                      disabled={!selectedLead}
                    >
                      <Building2 className="w-3 h-3" /> Add to CRM
                    </Button>
                  </div>
                  {automationMessage && (
                    <p className="text-xs text-success mt-3">{automationMessage}</p>
                  )}
                  {automationError && (
                    <p className="text-xs text-destructive mt-3">{automationError}</p>
                  )}
                </div>
              </>
            ) : (
              <div className="flex items-center justify-center h-96 bg-card border border-border rounded-xl">
                <div className="text-center space-y-2">
                  <Mail className="w-10 h-10 text-muted-foreground mx-auto" />
                  <p className="text-muted-foreground">Select a contact to generate personalized outreach</p>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Outreach;
