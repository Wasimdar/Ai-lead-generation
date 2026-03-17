export type Industry =
  | 'BFSI' | 'Retail' | 'Manufacturing' | 'Healthcare'
  | 'SaaS' | 'Logistics' | 'Education' | 'Energy';

export type Geography =
  | 'North America'
  | 'United States'
  | 'Canada'
  | 'Europe'
  | 'United Kingdom'
  | 'Germany'
  | 'France'
  | 'Asia Pacific'
  | 'India'
  | 'Singapore'
  | 'Australia';

export type CompanySize = 'Startup' | 'SMB' | 'Mid-Market' | 'Enterprise';

export type ServiceType = 'AI Consulting' | 'Development' | 'Automation' | 'Analytics';

export type PriorityLevel = 'High' | 'Medium' | 'Exploratory';

export type MQLTag = 'Cold Lead' | 'Warm Lead' | 'High-Intent Prospect';

export type EmailTone = 'Professional' | 'Consultative' | 'Conversational';

export type EmailLength = 'Summary' | 'Comprehensive' | 'Detailed';

export type CTAStyle = 'Meeting Request' | 'Demo Invite' | 'Value Discussion';

export type LeadStatus = 'New' | 'Validated' | 'Rejected' | 'Contacted' | 'Responded';

export interface Signal {
  id: string;
  type: 'hiring' | 'announcement' | 'blog' | 'news' | 'expansion' | 'funding';
  title: string;
  description: string;
  source: string;
  date: string;
  strength: 'strong' | 'moderate' | 'weak';
}

export interface DecisionMaker {
  id: string;
  role: string;
  department: string;
  relevanceReason: string;
  name?: string;
  email?: string;
  emailConfidence?: 'verified' | 'inferred' | 'pattern-based';
  emailPattern?: string;  // Pattern used to generate email (e.g., "first.last@company-domain")
  isEmailOriginal?: string;  // "true" for original, "false" for pattern-generated
  linkedinUrl?: string;
  phone?: string;
}

export interface AIUseCase {
  id: string;
  title: string;
  description: string;
  relevance: number;
}

export interface Lead {
  id: string;
  companyName: string;
  industry: Industry;
  geography: Geography;
  companySize: CompanySize;
  website: string;
  description: string;
  logo?: string;
  priority: PriorityLevel;
  status: LeadStatus;
  signals: Signal[];
  decisionMakers: DecisionMaker[];
  suggestedUseCases: AIUseCase[];
  outreachAngle: string;
  industryInsight?: string;   // AI-generated per-company industry insight
  painPoints?: string[];      // Top-3 AI-generated company pain points
  mqlScore: number;
  mqlTag: MQLTag;
  createdAt: string;
  lastUpdated: string;
}

export interface EmailDraft {
  id: string;
  leadId: string;
  contactId: string;
  subject: string;
  body: string;
  tone: EmailTone;
  length: EmailLength;
  ctaStyle: CTAStyle;
  status: 'draft' | 'approved' | 'sent' | 'scheduled';
  scheduledAt?: string;
  sentAt?: string;
}

export interface SearchFilters {
  industries: Industry[];
  geographies: Geography[];
  companySizes: CompanySize[];
  serviceTypes: ServiceType[];
  priorityLevels: PriorityLevel[];
  searchQuery: string;
}

export interface DashboardStats {
  totalLeads: number;
  highPriority: number;
  mediumPriority: number;
  exploratory: number;
  emailsSent: number;
  responseRate: number;
  avgMqlScore: number;
  validatedLeads: number;
  activeOutreach?: number;
  qualifiedMqls?: number;
}
