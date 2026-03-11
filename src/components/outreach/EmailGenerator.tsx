import { useState } from 'react';
import { EmailTone, EmailLength, CTAStyle } from '@/types/leads';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';
import { Wand2, Send, Clock, Edit3, Copy, Check, Linkedin, User } from 'lucide-react';
import { RAGIndicator } from '@/components/agents/RAGIndicator';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import axios from 'axios';

function getErrorDetail(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    const detail = (error.response?.data as { detail?: unknown } | undefined)?.detail;
    if (typeof detail === 'string') return detail;
    if (detail !== undefined) return JSON.stringify(detail);
    return error.message || fallback;
  }
  if (error instanceof Error) return error.message;
  return fallback;
}

interface EmailContact {
  id: string;
  name: string;
  role?: string;
  email?: string;
  linkedinUrl?: string;
}

interface EmailGeneratorProps {
  /**
   * Preferred: full list of decision makers with email/linkedin.
   */
  contacts?: EmailContact[];

  /**
   * Backwards-compat props used by older screens (e.g. Outreach Hub)
   * that only pass a single contact.
   */
  contactName?: string;
  contactEmail?: string;
  companyName: string;
  industry: string;
  outreachAngle: string;
  companyContext?: string;
  /**
   * Additional lead intelligence used for richer AI generation & MQL scoring
   */
  companySize?: string;
  geography?: string;
  signalsCount?: number;
  engagementLevel?: string;
  decisionMakerRoles?: string[];
}

const tones: EmailTone[] = ['Professional', 'Consultative', 'Conversational'];
const lengths: EmailLength[] = ['Summary', 'Comprehensive', 'Detailed'];
const ctaStyles: CTAStyle[] = ['Meeting Request', 'Demo Invite', 'Value Discussion'];
const emailTypes = ['Quick Touch', 'Standard Business', 'Consultative'] as const;

export function EmailGenerator({
  contacts,
  contactName,
  contactEmail,
  companyName,
  industry,
  outreachAngle,
  companyContext,
  companySize,
  geography,
  signalsCount,
  engagementLevel,
  decisionMakerRoles,
}: EmailGeneratorProps) {
  const [tone, setTone] = useState<EmailTone>('Professional');
  const [length, setLength] = useState<EmailLength>('Comprehensive');
  const [cta, setCta] = useState<CTAStyle>('Meeting Request');
  const [emailType, setEmailType] = useState<(typeof emailTypes)[number]>('Standard Business');
  const [generated, setGenerated] = useState(false);
  const [editing, setEditing] = useState(false);
  const [copied, setCopied] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isScheduling, setIsScheduling] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isApproving, setIsApproving] = useState(false);

  const [mqlScore, setMqlScore] = useState<number | null>(null);
  const [mqlTag, setMqlTag] = useState<string | null>(null);

  const [emailBody, setEmailBody] = useState('');
  const [emailSubject, setEmailSubject] = useState('');

  // Normalize contacts so we always have at least one entry when a single
  // contactName/contactEmail is provided (for legacy callers).
  const contactList: EmailContact[] =
    contacts && contacts.length > 0
      ? contacts
      : contactName || contactEmail
        ? [{
            id: 'primary',
            name: contactName || 'Decision Maker',
            role: contactName,
            email: contactEmail,
          }]
        : [];

  const initialContact = contactList[0];
  const [selectedContactId, setSelectedContactId] = useState<string>(initialContact?.id ?? '');
  const selectedContact =
    contactList.find((c) => c.id === selectedContactId) ?? initialContact ?? null;
  const [recipientEmail, setRecipientEmail] = useState<string>((selectedContact?.email || contactEmail || '').trim());

  const safeContactName = (() => {
    const raw = selectedContact?.name || selectedContact?.role || contactName || '';
    if (!raw || /john doe/i.test(raw)) return 'there';
    return raw;
  })();

  const handleGenerate = async () => {
    const safeEngagement = (engagementLevel || 'Unknown').toString();
    const roles = (decisionMakerRoles && decisionMakerRoles.length > 0)
      ? decisionMakerRoles
      : [safeContactName];
    const signals = typeof signalsCount === 'number' ? signalsCount : 0;

    try {
      setIsGenerating(true);
      setErrorMessage(null);
      setStatusMessage(null);
      const response = await axios.post('http://localhost:8000/api/outreach/generate', {
        company_name: companyName,
        contact_name: safeContactName,
        industry,
        tone,
        length,
        email_type: emailType,
        cta_style: cta,
        company_context: companyContext || '',
        outreach_angle: outreachAngle,
        decision_maker_roles: roles,
        company_size: companySize,
        buying_signal_count: signals,
        engagement_level: safeEngagement,
      });
      setEmailSubject(response.data.subject);
      setEmailBody(response.data.body);
      if (typeof response.data.mql_score === 'number') {
        setMqlScore(response.data.mql_score);
      } else {
        setMqlScore(null);
      }
      if (typeof response.data.qualification_tag === 'string') {
        setMqlTag(response.data.qualification_tag);
      } else {
        setMqlTag(null);
      }
      setGenerated(true);
      setEditing(false);
    } catch (error: unknown) {
      setErrorMessage(getErrorDetail(error, 'Failed to generate email.'));
    } finally {
      setIsGenerating(false);
    }
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(emailBody);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleSend = async () => {
    if (!recipientEmail) {
      setErrorMessage(
        'No contact email selected for this lead. Choose a contact or enter an email address before sending.'
      );
      return;
    }

    try {
      setErrorMessage(null);
      // Open Gmail compose in user's mailbox with prefilled recipient/subject/body
      const gmailComposeUrl =
        `https://mail.google.com/mail/?view=cm&fs=1` +
        `&to=${encodeURIComponent(recipientEmail)}` +
        `&su=${encodeURIComponent(emailSubject)}` +
        `&body=${encodeURIComponent(emailBody)}`;
      window.open(gmailComposeUrl, '_blank', 'noopener,noreferrer');
      setStatusMessage(`Opened Gmail compose for ${recipientEmail}.`);
    } catch (error: unknown) {
      setErrorMessage(getErrorDetail(error, 'Failed to open Gmail compose.'));
    }
  };

  const handleApprove = async () => {
    try {
      setIsApproving(true);
      setErrorMessage(null);
      const response = await axios.post('http://localhost:8000/api/outreach/send', {
        lead_id: undefined,
        contact_email: recipientEmail || contactEmail || null,
        company_name: companyName,
        contact_name: safeContactName,
        subject: emailSubject,
        body: emailBody,
      });
      setStatusMessage(response.data.message || 'Email approved successfully.');
    } catch (error: unknown) {
      setErrorMessage(getErrorDetail(error, 'Failed to approve email.'));
    } finally {
      setIsApproving(false);
    }
  };

  const handleSchedule = async () => {
    const scheduledAt = window.prompt('Enter schedule datetime (e.g. 2026-03-06 10:30)');
    if (!scheduledAt) return;

    try {
      setIsScheduling(true);
      setErrorMessage(null);
      const response = await axios.post('http://localhost:8000/api/outreach/schedule', {
        company_name: companyName,
        contact_name: safeContactName,
        subject: emailSubject,
        body: emailBody,
        scheduled_at: scheduledAt,
      });
      setStatusMessage(response.data.message || 'Email scheduled successfully.');
    } catch (error: unknown) {
      setErrorMessage(getErrorDetail(error, 'Failed to schedule email.'));
    } finally {
      setIsScheduling(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <p className="text-xs text-muted-foreground">
          Emails are generated using <strong>RAG</strong> - relevant use cases are retrieved from our vector database before generation.
        </p>
        <RAGIndicator useCasesRetrieved={3} caseStudiesRetrieved={1} />
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <OptionGroup label="Tone" options={tones} selected={tone} onSelect={(t) => setTone(t as EmailTone)} />
        <OptionGroup label="Length" options={lengths} selected={length} onSelect={(l) => setLength(l as EmailLength)} />
        <OptionGroup label="CTA Style" options={ctaStyles} selected={cta} onSelect={(c) => setCta(c as CTAStyle)} />
      </div>
      <OptionGroup
        label="Email Type"
        options={[...emailTypes]}
        selected={emailType}
        onSelect={(value) => setEmailType(value as (typeof emailTypes)[number])}
      />

      <Button
        onClick={handleGenerate}
        disabled={isGenerating}
        className="w-full gap-2 gradient-primary text-primary-foreground hover:opacity-90 transition-opacity"
      >
        <Wand2 className="w-4 h-4" /> {isGenerating ? 'Generating...' : 'Generate Email'}
      </Button>

      {generated && (
        <div className="space-y-3 animate-fade-in">
          {(mqlScore !== null || mqlTag) && (
            <div className="flex items-center justify-between rounded-md border border-border p-3 bg-muted/30">
              <div>
                <p className="text-xs text-muted-foreground font-medium">AI MQL Qualification (Outreach)</p>
                <p className="text-sm text-foreground">
                  {mqlScore !== null ? `Score: ${mqlScore}` : 'Score: n/a'}{mqlTag ? ` • ${mqlTag}` : ''}
                </p>
              </div>
              {geography && (
                <span className="text-[10px] text-muted-foreground">
                  {companySize ? `${companySize} • ` : ''}{geography}
                </span>
              )}
            </div>
          )}
          <div className="rounded-md border border-border p-3 bg-muted/20 space-y-2">
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex-1 min-w-0">
                <p className="text-xs text-muted-foreground mb-1">Recipient</p>
                <div className="flex flex-col sm:flex-row gap-2 sm:items-center">
                  {contactList.length > 0 && (
                    <div className="flex-1 min-w-[180px]">
                      <Select
                        value={selectedContact?.id}
                        onValueChange={(id) => {
                          setSelectedContactId(id);
                          const c = contactList.find((ct) => ct.id === id);
                          setRecipientEmail((c?.email || '').trim());
                        }}
                      >
                        <SelectTrigger className="h-8 text-xs">
                          <SelectValue placeholder="Select contact" />
                        </SelectTrigger>
                        <SelectContent>
                          {contactList.map((c) => (
                            <SelectItem key={c.id} value={c.id} className="text-xs">
                              <div className="flex items-center gap-2">
                                <User className="w-3 h-3" />
                                <span className="truncate">
                                  {c.name || c.role || 'Contact'}{c.role ? ` · ${c.role}` : ''}
                                </span>
                              </div>
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                  )}
                  <div className="flex-1">
                    <Input
                      value={recipientEmail}
                      onChange={(e) => setRecipientEmail(e.target.value)}
                      placeholder="name@company.com"
                      className="h-8 text-xs"
                    />
                  </div>
                </div>
              </div>
              {selectedContact?.linkedinUrl && (
                <a
                  href={
                    selectedContact.linkedinUrl.startsWith('http')
                      ? selectedContact.linkedinUrl
                      : `https://${selectedContact.linkedinUrl}`
                  }
                  target="_blank"
                  rel="noreferrer"
                  className="text-[11px] text-primary flex items-center gap-1 mt-1 sm:mt-0"
                >
                  <Linkedin className="w-3 h-3" /> LinkedIn profile
                </a>
              )}
            </div>
            {!recipientEmail && (
              <p className="text-xs text-warning mt-1">
                No email on file for this contact. Enter an email address above or pick a different contact.
              </p>
            )}
          </div>
          <div className="bg-card border border-border rounded-xl p-5">
            <div className="flex items-center justify-between mb-3">
              <p className="text-xs text-muted-foreground font-medium">Subject</p>
              <div className="flex gap-1">
                <Button variant="ghost" size="sm" onClick={() => setEditing(!editing)} className="h-7 gap-1 text-xs">
                  <Edit3 className="w-3 h-3" /> {editing ? 'Preview' : 'Edit'}
                </Button>
                <Button variant="ghost" size="sm" onClick={handleCopy} className="h-7 gap-1 text-xs">
                  {copied ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
                  {copied ? 'Copied' : 'Copy'}
                </Button>
              </div>
            </div>
            <p className="text-sm font-medium text-foreground mb-4">{emailSubject}</p>
            
            {editing ? (
              <Textarea
                value={emailBody}
                onChange={(e) => setEmailBody(e.target.value)}
                rows={12}
                className="text-sm"
              />
            ) : (
              <div className="text-sm text-foreground whitespace-pre-line leading-relaxed">
                {emailBody}
              </div>
            )}
          </div>

          <div className="flex gap-2">
            <Button onClick={handleApprove} disabled={isApproving} variant="secondary" className="gap-2">
              <Check className="w-4 h-4" /> {isApproving ? 'Approving...' : 'Approve'}
            </Button>
            <Button
              onClick={handleSend}
              disabled={!recipientEmail}
              className="flex-1 gap-2 bg-success text-success-foreground hover:bg-success/90"
            >
              <Send className="w-4 h-4" /> Open in Gmail
            </Button>
            <Button onClick={handleSchedule} disabled={isScheduling} variant="outline" className="gap-2">
              <Clock className="w-4 h-4" /> {isScheduling ? 'Scheduling...' : 'Schedule'}
            </Button>
          </div>
          {statusMessage && <p className="text-xs text-success">{statusMessage}</p>}
          {errorMessage && <p className="text-xs text-destructive">{errorMessage}</p>}
        </div>
      )}
    </div>
  );
}

function OptionGroup({ label, options, selected, onSelect }: {
  label: string; options: string[]; selected: string; onSelect: (v: string) => void;
}) {
  return (
    <div>
      <p className="text-xs font-medium text-muted-foreground mb-2">{label}</p>
      <div className="flex flex-wrap gap-1.5">
        {options.map(opt => (
          <Badge
            key={opt}
            variant={selected === opt ? "default" : "outline"}
            className={cn("cursor-pointer text-xs", selected === opt && "bg-primary text-primary-foreground")}
            onClick={() => onSelect(opt)}
          >
            {opt}
          </Badge>
        ))}
      </div>
    </div>
  );
}
