import { useEffect, useState } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { AppHeader } from '@/components/layout/AppHeader';
import { MQLScoreGauge } from '@/components/outreach/MQLScoreGauge';
import { EmailGenerator } from '@/components/outreach/EmailGenerator';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';
import { Lead } from '@/types/leads';
import {
  Building2, MapPin, ChevronRight, BarChart3, Mail, Clock,
  Send, ArrowLeft, ExternalLink, ListOrdered, AlertTriangle,
  CheckCircle2, X, Loader2,
} from 'lucide-react';
import { RAGIndicator } from '@/components/agents/RAGIndicator';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { Textarea } from '@/components/ui/textarea';
import { apiClient, getApiErrorMessage } from '@/api/client';
import { fetchCompaniesAsLeads } from '@/api/leads';
import { fetchUserSettings } from '@/api/settings';
import { CompanyLogo } from '@/components/leads/CompanyLogo';

// ─── Types ──────────────────────────────────────────────────────────────────

interface CompanyFit {
  fit_summary: string;
  alignment_points: string[];
  suggested_use_cases: string[];
  email_opening: string;
  email_body_outline: string;
  decision_maker_roles: string[];
  decision_maker_rationale: string;
}

interface NurtureStep {
  step: number;
  day_offset: number;
  purpose: string;
  summary: string;
  suggested_cta: string;
}

interface AutoSendDraft {
  subject: string;
  body: string;
}

// ─── Component ──────────────────────────────────────────────────────────────

const Outreach = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const leadIdFromUrl = searchParams.get('leadId');

  const [leads, setLeads] = useState<Lead[]>([]);
  const [selectedLead, setSelectedLead] = useState<Lead | null>(null);
  const [isLoadingLeads, setIsLoadingLeads] = useState(false);
  const [isListVisible, setIsListVisible] = useState(true);
  const [crmStatus, setCrmStatus] = useState<{ connected: boolean; platform: string | null }>({
    connected: false, platform: null,
  });

  // Company fit
  const [companyFit, setCompanyFit] = useState<CompanyFit | null>(null);
  const [isLoadingCompanyFit, setIsLoadingCompanyFit] = useState(false);
  const [companyFitError, setCompanyFitError] = useState<string | null>(null);

  // Automation shared state
  const [automationMessage, setAutomationMessage] = useState<string | null>(null);
  const [automationError, setAutomationError] = useState<string | null>(null);

  // Auto-send approval workflow
  const [autoSendDraft, setAutoSendDraft] = useState<AutoSendDraft | null>(null);
  const [isAutoSending, setIsAutoSending] = useState(false);
  const [isGeneratingDraft, setIsGeneratingDraft] = useState(false);
  const [showApprovalDialog, setShowApprovalDialog] = useState(false);

  // Follow-up AI
  const [isLoadingFollowUp, setIsLoadingFollowUp] = useState(false);
  const [followUpMessage, setFollowUpMessage] = useState<string | null>(null);
  const [followUpError, setFollowUpError] = useState<string | null>(null);

  // Sentiment analysis
  const [showSentimentDialog, setShowSentimentDialog] = useState(false);
  const [sentimentReplyText, setSentimentReplyText] = useState('');
  const [isAnalyzingSentiment, setIsAnalyzingSentiment] = useState(false);
  const [sentimentResult, setSentimentResult] = useState<{
    sentiment: string; confidence: number; rationale: string;
  } | null>(null);
  const [sentimentError, setSentimentError] = useState<string | null>(null);

  // Nurture sequence
  const [showNurtureDialog, setShowNurtureDialog] = useState(false);
  const [nurtureSequence, setNurtureSequence] = useState<NurtureStep[] | null>(null);
  const [isLoadingNurture, setIsLoadingNurture] = useState(false);
  const [nurtureError, setNurtureError] = useState<string | null>(null);

  const validLeads = leads.filter((l) => l.status === 'Validated' || l.status === 'New');

  const mqlTagColors: Record<string, string> = {
    'Cold Lead': 'bg-muted text-muted-foreground',
    'Warm Lead': 'bg-warning/10 text-warning',
    'High-Intent Prospect': 'bg-success/10 text-success',
  };

  const sentimentColors: Record<string, string> = {
    Positive: 'text-green-600',
    Neutral: 'text-amber-600',
    Negative: 'text-red-600',
  };

  // ─── Handlers ─────────────────────────────────────────────────────────────

  /** Step 1 of Auto-send: generate the draft and show approval dialog. */
  const handleAutoSendGenerateDraft = async () => {
    if (!selectedLead) return;
    try {
      setAutomationError(null);
      setAutomationMessage(null);
      setIsGeneratingDraft(true);

      const generateResponse = await apiClient.post('/api/outreach/generate', {
        company_name: selectedLead.companyName,
        contact_name:
          selectedLead.decisionMakers[0]?.name ||
          selectedLead.decisionMakers[0]?.role ||
          'Decision Maker',
        industry: selectedLead.industry,
        tone: 'Professional',
        length: 'Comprehensive',
        email_type: 'Standard Business',
        cta_style: 'Meeting Request',
        company_context: selectedLead.description,
        outreach_angle: selectedLead.outreachAngle,
        decision_maker_roles: selectedLead.decisionMakers.map((dm) => dm.role),
        company_size: selectedLead.companySize,
        buying_signal_count: selectedLead.signals.length,
        engagement_level:
          selectedLead.status === 'Responded'
            ? 'High'
            : selectedLead.status === 'Contacted'
            ? 'Medium'
            : 'Unknown',
      });

      setAutoSendDraft(generateResponse.data as AutoSendDraft);
      setShowApprovalDialog(true);
    } catch (error: unknown) {
      setAutomationError(getApiErrorMessage(error, 'Failed to generate email draft.'));
    } finally {
      setIsGeneratingDraft(false);
    }
  };

  /** Step 2 of Auto-send: user approved — actually send. */
  const handleAutoSendConfirm = async () => {
    if (!selectedLead || !autoSendDraft) return;
    try {
      setIsAutoSending(true);
      const sendResponse = await apiClient.post('/api/outreach/send', {
        lead_id: null,
        contact_email: selectedLead.decisionMakers[0]?.email || null,
        company_name: selectedLead.companyName,
        contact_name:
          selectedLead.decisionMakers[0]?.name ||
          selectedLead.decisionMakers[0]?.role ||
          'Decision Maker',
        subject: autoSendDraft.subject,
        body: autoSendDraft.body,
      });
      setShowApprovalDialog(false);
      setAutoSendDraft(null);
      setAutomationMessage(sendResponse.data.message || 'Email sent successfully.');
    } catch (error: unknown) {
      setAutomationError(getApiErrorMessage(error, 'Auto-send failed.'));
    } finally {
      setIsAutoSending(false);
    }
  };

  /** Follow-up AI: ask LLM for a personalized follow-up strategy. */
  const handleFollowUp = async () => {
    if (!selectedLead) return;
    try {
      setFollowUpError(null);
      setFollowUpMessage(null);
      setIsLoadingFollowUp(true);
      const response = await apiClient.post('/api/outreach/follow-up-strategy', {
        company_name: selectedLead.companyName,
        contact_name:
          selectedLead.decisionMakers[0]?.name ||
          selectedLead.decisionMakers[0]?.role ||
          'Decision Maker',
        subject: `Follow-up for ${selectedLead.companyName}`,
        body: selectedLead.outreachAngle,
      });
      setFollowUpMessage(response.data.message);
    } catch (error: unknown) {
      setFollowUpError(getApiErrorMessage(error, 'Follow-up generation failed.'));
    } finally {
      setIsLoadingFollowUp(false);
    }
  };

  /** Submit the pasted reply text for LLM sentiment analysis. */
  const handleSentimentAnalyze = async () => {
    if (!sentimentReplyText.trim()) return;
    try {
      setSentimentError(null);
      setSentimentResult(null);
      setIsAnalyzingSentiment(true);
      const response = await apiClient.post('/api/outreach/reply-sentiment', {
        reply_text: sentimentReplyText,
      });
      setSentimentResult(response.data);
    } catch (error: unknown) {
      setSentimentError(getApiErrorMessage(error, 'Sentiment analysis failed.'));
    } finally {
      setIsAnalyzingSentiment(false);
    }
  };

  /** Generate a 3–5 step lead nurturing email sequence. */
  const handleNurtureSequence = async () => {
    if (!selectedLead) return;
    try {
      setNurtureError(null);
      setNurtureSequence(null);
      setIsLoadingNurture(true);
      const response = await apiClient.post('/api/outreach/nurture-sequence', {
        company_name: selectedLead.companyName,
        contact_name:
          selectedLead.decisionMakers[0]?.name ||
          selectedLead.decisionMakers[0]?.role ||
          'Decision Maker',
        subject: `Nurture sequence for ${selectedLead.companyName}`,
        body: selectedLead.outreachAngle,
      });
      setNurtureSequence(response.data.sequence || []);
      setShowNurtureDialog(true);
    } catch (error: unknown) {
      setNurtureError(getApiErrorMessage(error, 'Nurture sequence generation failed.'));
    } finally {
      setIsLoadingNurture(false);
    }
  };

  const handleCRMExport = async () => {
    if (!selectedLead) return;
    try {
      setAutomationError(null);
      const response = await apiClient.post('/api/outreach/export-crm', {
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
      setAutomationError(getApiErrorMessage(error, 'CRM export failed.'));
    }
  };

  const handleCompanyFit = async () => {
    if (!selectedLead) return;
    try {
      setCompanyFitError(null);
      setIsLoadingCompanyFit(true);
      const response = await apiClient.post('/api/outreach/company-fit', {
        lead_company_name: selectedLead.companyName,
        lead_industry: selectedLead.industry,
        lead_description: selectedLead.description,
        lead_outreach_angle: selectedLead.outreachAngle,
      });
      setCompanyFit(response.data);
    } catch (error: unknown) {
      setCompanyFitError(getApiErrorMessage(error, 'Company-fit analysis failed.'));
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

  useEffect(() => {
    if (leadIdFromUrl && leads.length > 0) {
      const found = leads.find((l) => l.id === leadIdFromUrl);
      if (found) {
        setSelectedLead(found);
        setIsListVisible(false);
      }
    }
  }, [leadIdFromUrl, leads]);

  useEffect(() => {
    fetchUserSettings()
      .then((s) => {
        setCrmStatus({ connected: s.crm_connected ?? false, platform: s.crm_type ?? null });
      })
      .catch(() => {});
  }, []);

  // Reset automation state when switching leads
  useEffect(() => {
    setAutomationMessage(null);
    setAutomationError(null);
    setFollowUpMessage(null);
    setFollowUpError(null);
    setSentimentResult(null);
    setSentimentReplyText('');
    setNurtureSequence(null);
    setAutoSendDraft(null);
    setCompanyFit(null);
  }, [selectedLead?.id]);

  // ─── Render ───────────────────────────────────────────────────────────────

  return (
    <div>
      <AppHeader
        title="Outreach Hub"
        subtitle="AI-powered personalized email generation and MQL qualification"
      />
      <div className="p-8 max-w-8xl mx-auto">
        <div
          className={cn(
            'grid gap-6',
            isListVisible ? 'grid-cols-1 lg:grid-cols-3' : 'grid-cols-1',
          )}
        >
          {/* Lead list sidebar */}
          {isListVisible && (
            <div className="space-y-3">
              <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-md">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h3 className="font-semibold text-slate-900 text-sm">Select Contact</h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                      Choose a company to see AI intelligence & generate outreach.
                    </p>
                  </div>
                  <span className="text-xs px-2.5 py-1 rounded-lg bg-slate-100 text-slate-600 font-medium">
                    {validLeads.length} leads
                  </span>
                </div>
                <div className="space-y-2 max-h-[calc(100vh-280px)] overflow-y-auto pr-1">
                  {isLoadingLeads ? (
                    [...Array(6)].map((_, idx) => <Skeleton key={idx} className="h-20 w-full" />)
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
                            'w-full text-left bg-slate-50/80 border rounded-xl px-3 py-2.5 cursor-pointer transition-all flex items-center justify-between gap-3 hover:bg-slate-100 hover:border-slate-300',
                            isActive
                              ? 'border-purple-400 bg-purple-50/50 shadow-sm'
                              : 'border-slate-200',
                          )}
                        >
                          <div className="flex items-center gap-3 min-w-0">
                            <CompanyLogo
                              companyName={lead.companyName}
                              website={lead.website}
                              size="xs"
                            />
                            <div className="min-w-0">
                              <p className="text-sm font-medium text-slate-900 truncate">
                                {lead.companyName}
                              </p>
                              <div className="flex items-center gap-1 text-xs text-slate-500">
                                <Building2 className="w-3 h-3" />
                                <span className="truncate">{lead.industry}</span>
                              </div>
                            </div>
                          </div>
                          <div className="flex flex-col items-end gap-1 flex-shrink-0">
                            <span className="text-xs px-2 py-0.5 rounded-md bg-slate-200/80 text-slate-700 font-medium">
                              MQL {Math.round(lead.mqlScore)}
                            </span>
                            <ChevronRight className="w-4 h-4 text-slate-400" />
                          </div>
                        </button>
                      );
                    })
                  )}
                </div>
              </div>
            </div>
          )}

          {/* Detail panel */}
          <div className={cn('space-y-5', isListVisible && 'lg:col-span-2')}>
            {isLoadingLeads ? (
              <div className="space-y-4">
                <Skeleton className="h-40 w-full" />
                <Skeleton className="h-32 w-full" />
                <Skeleton className="h-24 w-full" />
              </div>
            ) : selectedLead ? (
              <>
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

                {/* Lead Overview */}
                <div className="space-y-2">
                  <div className="flex items-center justify-between gap-4 flex-wrap">
                    <h2 className="text-lg font-bold text-slate-900">{selectedLead.companyName}</h2>
                    <Button
                      variant="outline"
                      size="sm"
                      className="gap-1.5 text-xs"
                      onClick={() => navigate(`/leads/${selectedLead.id}`)}
                    >
                      <ExternalLink className="w-3 h-3" /> View full profile
                    </Button>
                  </div>
                  <div className="flex gap-2 flex-wrap">
                    <Badge className={cn('text-xs', mqlTagColors[selectedLead.mqlTag])}>
                      {selectedLead.mqlTag}
                    </Badge>
                    <Badge variant="outline" className="text-xs border-slate-200 text-slate-600">
                      {selectedLead.companySize}
                    </Badge>
                    <Badge
                      variant="outline"
                      className="text-xs border-slate-200 text-slate-600 gap-1"
                    >
                      <MapPin className="w-3 h-3" /> {selectedLead.geography}
                    </Badge>
                  </div>
                </div>

                {/* AI Profile Intelligence Panel */}
                <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-md space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="font-semibold text-slate-900 flex items-center gap-2">
                      <BarChart3 className="w-4 h-4 text-purple-600" /> AI Profile Intelligence
                    </h3>
                    <RAGIndicator useCasesRetrieved={selectedLead.suggestedUseCases.length} />
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    {/* Company Summary */}
                    <div className="space-y-2">
                      <p className="text-xs text-muted-foreground font-medium">Company Summary</p>
                      <p className="text-sm text-foreground">{selectedLead.description}</p>
                    </div>

                    {/* AI-generated Industry Insights */}
                    <div className="space-y-2">
                      <p className="text-xs text-muted-foreground font-medium">Industry Insights</p>
                      {selectedLead.industryInsight ? (
                        <p className="text-sm text-foreground">{selectedLead.industryInsight}</p>
                      ) : (
                        <p className="text-sm text-muted-foreground italic">
                          Industry insight will appear for newly discovered leads.
                        </p>
                      )}
                    </div>

                    {/* AI-extracted Top Pain Points */}
                    <div className="space-y-2">
                      <p className="text-xs text-muted-foreground font-medium">Top Pain Points</p>
                      {selectedLead.painPoints && selectedLead.painPoints.length > 0 ? (
                        <ul className="space-y-1">
                          {selectedLead.painPoints.map((pp, idx) => (
                            <li
                              key={idx}
                              className="text-xs text-foreground flex items-start gap-1"
                            >
                              <span className="text-destructive mt-0.5 font-bold">!</span> {pp}
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <ul className="space-y-1">
                          {selectedLead.suggestedUseCases.slice(0, 3).map((uc) => (
                            <li
                              key={uc.id}
                              className="text-xs text-foreground flex items-start gap-1"
                            >
                              <span className="text-primary mt-0.5">•</span> {uc.title}
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>

                    <div className="flex justify-center md:col-span-3">
                      <MQLScoreGauge
                        score={selectedLead.mqlScore}
                        tag={selectedLead.mqlTag}
                        size="lg"
                      />
                    </div>
                  </div>

                  {/* Follow-up Strategy (static guidance) */}
                  <div className="rounded-md border border-border p-3 bg-muted/10">
                    <p className="text-xs text-muted-foreground font-medium mb-1">
                      Suggested Follow-up Strategy
                    </p>
                    <p className="text-xs text-foreground">
                      {selectedLead.mqlTag === 'High-Intent Prospect' || selectedLead.mqlScore >= 80
                        ? 'High-intent: prioritize immediate outreach, propose a specific meeting slot or demo within 3 business days, and keep the sequence short and direct.'
                        : selectedLead.mqlTag === 'Warm Lead' || selectedLead.mqlScore >= 50
                        ? 'Warm lead: run a 2–3 touch sequence over 10–14 days with soft CTAs, each email anchored in a concrete use case or metric.'
                        : 'Cold lead: move to a light nurture track with occasional value-first emails and revisit when new intent signals appear.'}
                    </p>
                  </div>

                  {/* Use Case Mapping */}
                  <div className="rounded-md border border-border p-3 bg-muted/20">
                    <p className="text-xs text-muted-foreground font-medium mb-1">
                      Use Case Mapping
                    </p>
                    <p className="text-sm text-foreground">
                      {selectedLead.suggestedUseCases
                        .slice(0, 2)
                        .map((u) => u.title)
                        .join(' → ')}
                    </p>
                  </div>

                  <div className="flex items-center gap-2">
                    <Badge className={cn('text-xs', mqlTagColors[selectedLead.mqlTag])}>
                      {selectedLead.mqlTag}
                    </Badge>
                    <Badge variant="outline" className="text-xs">
                      {selectedLead.companySize}
                    </Badge>
                    <Badge variant="outline" className="text-xs flex items-center gap-1">
                      <MapPin className="w-3 h-3" /> {selectedLead.geography}
                    </Badge>
                  </div>
                </div>

                {/* Follow-up AI result panel */}
                {(followUpMessage || followUpError || isLoadingFollowUp) && (
                  <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-md space-y-2">
                    <div className="flex items-center justify-between">
                      <h3 className="font-semibold text-slate-900 text-sm flex items-center gap-2">
                        <Clock className="w-4 h-4 text-purple-600" /> AI Follow-up Strategy
                      </h3>
                      <Button
                        variant="ghost"
                        size="sm"
                        className="h-6 w-6 p-0"
                        onClick={() => {
                          setFollowUpMessage(null);
                          setFollowUpError(null);
                        }}
                      >
                        <X className="w-3 h-3" />
                      </Button>
                    </div>
                    {isLoadingFollowUp && (
                      <div className="flex items-center gap-2 text-sm text-muted-foreground">
                        <Loader2 className="w-4 h-4 animate-spin" /> Generating personalized strategy…
                      </div>
                    )}
                    {followUpMessage && (
                      <p className="text-sm text-foreground leading-relaxed">{followUpMessage}</p>
                    )}
                    {followUpError && (
                      <p className="text-sm text-destructive">{followUpError}</p>
                    )}
                  </div>
                )}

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
                      {(companyFit.decision_maker_roles?.length ?? 0) > 0 && (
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
                      {(companyFit.alignment_points?.length ?? 0) > 0 && (
                        <div className="space-y-1">
                          <p className="text-xs font-medium text-muted-foreground">
                            Key Alignment Points
                          </p>
                          <ul className="list-disc list-inside text-xs text-foreground space-y-0.5">
                            {companyFit.alignment_points.map((pt, idx) => (
                              <li key={idx}>{pt}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                      {(companyFit.suggested_use_cases?.length ?? 0) > 0 && (
                        <div className="space-y-1">
                          <p className="text-xs font-medium text-muted-foreground">
                            Suggested Use Cases
                          </p>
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
                      Use the crawler to ingest your own company website, then click "Analyze Fit"
                      to see how your capabilities align with this lead.
                    </p>
                  )}
                </div>

                {/* Outreach Angle */}
                <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-md border-l-4 border-l-amber-400">
                  <p className="text-xs font-semibold text-slate-600 mb-2">
                    AI-Detected Opportunity Angle
                  </p>
                  <p className="text-sm text-slate-700 leading-relaxed">
                    {selectedLead.outreachAngle}
                  </p>
                </div>

                {/* Email Generator */}
                <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-md space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="font-semibold text-slate-900 flex items-center gap-2">
                      <Mail className="w-4 h-4 text-purple-600" /> Email Generator
                    </h3>
                    <RAGIndicator
                      useCasesRetrieved={selectedLead.suggestedUseCases.length}
                      caseStudiesRetrieved={selectedLead.suggestedUseCases.filter((uc) =>
                        uc.id.includes('cs-'),
                      ).length}
                    />
                  </div>
                  {!isListVisible && (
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
                      useCasesRetrieved={selectedLead.suggestedUseCases.length}
                      caseStudiesRetrieved={selectedLead.suggestedUseCases.filter((uc) =>
                        uc.id.includes('cs-'),
                      ).length}
                      contacts={selectedLead.decisionMakers.map((dm) => ({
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
                      decisionMakerRoles={selectedLead.decisionMakers.map((dm) => dm.role)}
                    />
                  ) : (
                    <p className="text-xs text-muted-foreground">
                      No decision makers available for this lead yet. Run contact identification or
                      add contacts before generating outreach.
                    </p>
                  )}
                </div>

                {/* Automation Panel */}
                <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-md">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="font-semibold text-slate-900 text-sm">Automation</h3>
                    <Badge
                      variant={crmStatus.connected ? 'default' : 'secondary'}
                      className={
                        crmStatus.connected
                          ? 'text-xs font-normal bg-purple-500 hover:bg-purple-600 text-white'
                          : 'text-xs font-normal'
                      }
                    >
                      CRM:{' '}
                      {crmStatus.connected && crmStatus.platform
                        ? `Connected (${crmStatus.platform.charAt(0).toUpperCase() + crmStatus.platform.slice(1)})`
                        : 'Not connected'}
                    </Badge>
                  </div>

                  <div className="grid grid-cols-2 md:grid-cols-5 gap-2">
                    {/* Auto-send: now with approval workflow */}
                    <Button
                      variant="outline"
                      size="sm"
                      className="gap-1.5 text-xs border-slate-200 hover:bg-slate-50 text-slate-700"
                      disabled={isGeneratingDraft || !selectedLead}
                      onClick={handleAutoSendGenerateDraft}
                    >
                      {isGeneratingDraft ? (
                        <><Loader2 className="w-3 h-3 animate-spin" /> Generating…</>
                      ) : (
                        <><Send className="w-3 h-3" /> Auto-send</>
                      )}
                    </Button>

                    {/* Follow-up AI: real LLM */}
                    <Button
                      variant="outline"
                      size="sm"
                      className="gap-1.5 text-xs border-slate-200 hover:bg-slate-50 text-slate-700"
                      onClick={handleFollowUp}
                      disabled={isLoadingFollowUp || !selectedLead}
                    >
                      {isLoadingFollowUp ? (
                        <><Loader2 className="w-3 h-3 animate-spin" /> Loading…</>
                      ) : (
                        <><Clock className="w-3 h-3" /> Follow-up AI</>
                      )}
                    </Button>

                    {/* Sentiment: opens proper dialog */}
                    <Button
                      variant="outline"
                      size="sm"
                      className="gap-1.5 text-xs border-slate-200 hover:bg-slate-50 text-slate-700"
                      onClick={() => {
                        setSentimentResult(null);
                        setSentimentError(null);
                        setSentimentReplyText('');
                        setShowSentimentDialog(true);
                      }}
                      disabled={!selectedLead}
                    >
                      <BarChart3 className="w-3 h-3" /> Sentiment
                    </Button>

                    {/* Nurture Sequence: NEW */}
                    <Button
                      variant="outline"
                      size="sm"
                      className="gap-1.5 text-xs border-slate-200 hover:bg-slate-50 text-slate-700"
                      onClick={handleNurtureSequence}
                      disabled={isLoadingNurture || !selectedLead}
                    >
                      {isLoadingNurture ? (
                        <><Loader2 className="w-3 h-3 animate-spin" /> Loading…</>
                      ) : (
                        <><ListOrdered className="w-3 h-3" /> Nurture Seq.</>
                      )}
                    </Button>

                    {/* Add to CRM */}
                    <Button
                      variant="outline"
                      size="sm"
                      className="gap-1.5 text-xs border-slate-200 hover:bg-slate-50 text-slate-700"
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
                  {nurtureError && (
                    <p className="text-xs text-destructive mt-2">{nurtureError}</p>
                  )}
                </div>
              </>
            ) : (
              <div className="flex items-center justify-center h-96 bg-white border border-slate-200 rounded-2xl shadow-md">
                <div className="text-center space-y-3">
                  <Mail className="w-12 h-12 text-slate-300 mx-auto" />
                  <p className="text-slate-500 font-medium">
                    Select a contact to generate personalized outreach
                  </p>
                  <p className="text-sm text-slate-400">
                    Choose a contact from the list to see AI intelligence and generate emails
                  </p>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* ── Auto-send Approval Dialog ────────────────────────────────────── */}
      {showApprovalDialog && autoSendDraft && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto">
            <div className="p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                  <CheckCircle2 className="w-5 h-5 text-purple-600" /> Review & Approve Email
                </h2>
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-7 w-7 p-0"
                  onClick={() => {
                    setShowApprovalDialog(false);
                    setAutoSendDraft(null);
                  }}
                >
                  <X className="w-4 h-4" />
                </Button>
              </div>

              <p className="text-xs text-slate-500">
                Review the AI-generated email below. You can edit before approving.
              </p>

              <div className="space-y-3">
                <div>
                  <label className="text-xs font-medium text-slate-700 block mb-1">Subject</label>
                  <input
                    className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400"
                    value={autoSendDraft.subject}
                    onChange={(e) =>
                      setAutoSendDraft((d) => d ? { ...d, subject: e.target.value } : d)
                    }
                  />
                </div>
                <div>
                  <label className="text-xs font-medium text-slate-700 block mb-1">Body</label>
                  <Textarea
                    className="w-full border border-slate-200 rounded-lg px-3 py-2 text-sm min-h-[220px] focus:outline-none focus:ring-2 focus:ring-purple-400"
                    value={autoSendDraft.body}
                    onChange={(e) =>
                      setAutoSendDraft((d) => d ? { ...d, body: e.target.value } : d)
                    }
                  />
                </div>
              </div>

              {selectedLead?.decisionMakers[0]?.email ? (
                <p className="text-xs text-slate-500">
                  Sending to:{' '}
                  <span className="font-medium">{selectedLead.decisionMakers[0].email}</span>
                </p>
              ) : (
                <div className="flex items-center gap-2 text-xs text-amber-600 bg-amber-50 rounded-lg p-3">
                  <AlertTriangle className="w-4 h-4 flex-shrink-0" />
                  No email address found for this contact. The email will be recorded but not sent.
                </div>
              )}

              <div className="flex gap-3 justify-end pt-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => {
                    setShowApprovalDialog(false);
                    setAutoSendDraft(null);
                  }}
                >
                  Cancel
                </Button>
                <Button
                  size="sm"
                  className="bg-purple-600 hover:bg-purple-700 text-white gap-2"
                  disabled={isAutoSending}
                  onClick={handleAutoSendConfirm}
                >
                  {isAutoSending ? (
                    <><Loader2 className="w-4 h-4 animate-spin" /> Sending…</>
                  ) : (
                    <><Send className="w-4 h-4" /> Approve & Send</>
                  )}
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ── Sentiment Analysis Dialog ────────────────────────────────────── */}
      {showSentimentDialog && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-lg">
            <div className="p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                  <BarChart3 className="w-5 h-5 text-purple-600" /> Reply Sentiment Analysis
                </h2>
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-7 w-7 p-0"
                  onClick={() => setShowSentimentDialog(false)}
                >
                  <X className="w-4 h-4" />
                </Button>
              </div>

              <p className="text-xs text-slate-500">
                Paste the prospect's reply below. Our AI will analyze the sentiment and intent.
              </p>

              <Textarea
                placeholder="Paste the prospect reply here…"
                className="min-h-[140px] text-sm"
                value={sentimentReplyText}
                onChange={(e) => setSentimentReplyText(e.target.value)}
              />

              {sentimentResult && (
                <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 space-y-2">
                  <div className="flex items-center gap-3">
                    <span
                      className={cn(
                        'text-base font-bold',
                        sentimentColors[sentimentResult.sentiment] || 'text-slate-700',
                      )}
                    >
                      {sentimentResult.sentiment}
                    </span>
                    <span className="text-xs text-slate-500">
                      Confidence: {sentimentResult.confidence}%
                    </span>
                  </div>
                  <p className="text-sm text-slate-700">{sentimentResult.rationale}</p>
                </div>
              )}

              {sentimentError && (
                <p className="text-xs text-destructive">{sentimentError}</p>
              )}

              <div className="flex justify-end gap-3">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setShowSentimentDialog(false)}
                >
                  Close
                </Button>
                <Button
                  size="sm"
                  className="bg-purple-600 hover:bg-purple-700 text-white gap-2"
                  disabled={isAnalyzingSentiment || !sentimentReplyText.trim()}
                  onClick={handleSentimentAnalyze}
                >
                  {isAnalyzingSentiment ? (
                    <><Loader2 className="w-4 h-4 animate-spin" /> Analyzing…</>
                  ) : (
                    'Analyze Sentiment'
                  )}
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ── Nurture Sequence Dialog ──────────────────────────────────────── */}
      {showNurtureDialog && nurtureSequence && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto">
            <div className="p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                  <ListOrdered className="w-5 h-5 text-purple-600" /> Lead Nurturing Sequence
                </h2>
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-7 w-7 p-0"
                  onClick={() => setShowNurtureDialog(false)}
                >
                  <X className="w-4 h-4" />
                </Button>
              </div>

              <p className="text-xs text-slate-500">
                AI-generated {nurtureSequence.length}-step email sequence for{' '}
                <strong>{selectedLead?.companyName}</strong>
              </p>

              <div className="space-y-3">
                {nurtureSequence.map((step) => (
                  <div
                    key={step.step}
                    className="border border-slate-200 rounded-xl p-4 space-y-2"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-purple-700 bg-purple-50 px-2 py-0.5 rounded-md">
                        Step {step.step}
                      </span>
                      <span className="text-xs text-slate-500">
                        Day {step.day_offset === 0 ? '0 (now)' : `+${step.day_offset}`}
                      </span>
                    </div>
                    <p className="text-xs font-semibold text-slate-800">{step.purpose}</p>
                    <p className="text-sm text-slate-700">{step.summary}</p>
                    <div className="bg-amber-50 border border-amber-200 rounded-lg px-3 py-1.5">
                      <span className="text-xs text-amber-700 font-medium">CTA: </span>
                      <span className="text-xs text-amber-800">{step.suggested_cta}</span>
                    </div>
                  </div>
                ))}
              </div>

              <div className="flex justify-end">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setShowNurtureDialog(false)}
                >
                  Close
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Outreach;
