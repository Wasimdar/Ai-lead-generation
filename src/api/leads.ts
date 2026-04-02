import { apiClient } from './client';
import {
  Lead,
  PriorityLevel,
  MQLTag,
  Industry,
  Geography,
  CompanySize,
  LeadStatus,
  Signal,
  DashboardStats,
} from '@/types/leads';

// Shape returned by backend /api/leads/recent
export interface ApiLeadIntelligence {
  id: number;
  company_name: string;
  industry: string;
  geography: string;
  size: string;
  priority: string;
  status: string;
  mql_score: number;
  mql_tag: string;
  outreach_angle: string;
  signals: Array<{
    id: string;
    type: string;
    title: string;
    description: string;
    source: string;
    date: string;
    strength: 'strong' | 'moderate' | 'weak';
  }>;
  decision_makers: Array<{
    id: string;
    role: string;
    department: string;
    relevance_reason: string;
    name?: string;
    email?: string;
    email_confidence?: 'verified' | 'inferred' | 'pattern-based';
    email_pattern?: string;  // Pattern used to generate email
    is_email_original?: string;  // "true" for original, "false" for pattern-generated
    linkedin_url?: string;
    phone?: string;
  }>;
  suggested_use_cases: Array<{
    id: string;
    title: string;
    description: string;
    relevance: number;
  }>;
  website?: string | null;
  description?: string | null;
  industry_insight?: string | null;
  pain_points?: string[] | null;
  created_at?: string;
  updated_at?: string;
}

export interface ApiLeadStats {
  total_leads: number;
  high_priority: number;
  medium_priority: number;
  exploratory: number;
  emails_sent: number;
  response_rate: number;
  avg_mql_score: number;
  validated_leads: number;
  active_outreach: number;
  qualified_mqls: number;
}

const DEFAULT_PRIORITY: PriorityLevel = 'Medium';
const DEFAULT_MQL_TAG: MQLTag = 'Warm Lead';

export function companyToLead(company: ApiLeadIntelligence): Lead {
  const createdAt = company.created_at ?? new Date().toISOString();
  const lastUpdated = company.updated_at ?? createdAt;

  return {
    id: String(company.id),
    companyName: company.company_name,
    industry: company.industry as Industry,
    geography: (company.geography || 'North America') as Geography,
    companySize: (company.size || 'Mid-Market') as CompanySize,
    website: company.website || '',
    description: company.description || '',
    priority: (company.priority as PriorityLevel) || DEFAULT_PRIORITY,
    status: (company.status as LeadStatus) || 'New',
    signals: (company.signals || []).map((s) => ({
      id: s.id,
      type: s.type as Signal['type'],
      title: s.title,
      description: s.description,
      source: s.source,
      date: s.date,
      strength: s.strength,
    })),
    decisionMakers: (company.decision_makers || []).map((d) => ({
      id: d.id,
      role: d.role,
      department: d.department,
      relevanceReason: d.relevance_reason,
      name: d.name,
      email: d.email,
      emailConfidence: d.email_confidence,
      linkedinUrl: d.linkedin_url,
      phone: d.phone,
    })),
    suggestedUseCases: (company.suggested_use_cases || []).map((u) => ({
      id: u.id,
      title: u.title,
      description: u.description,
      relevance: u.relevance,
    })),
    outreachAngle:
      company.outreach_angle ||
      'AI-discovered opportunity lead. Use this lead as a starting point and refine with your own research.',
    industryInsight: company.industry_insight || undefined,
    painPoints: company.pain_points?.length ? company.pain_points : undefined,
    mqlScore: Math.round(Number(company.mql_score) || 70),
    mqlTag: (company.mql_tag as MQLTag) || DEFAULT_MQL_TAG,
    createdAt,
    lastUpdated,
  };
}

export async function fetchCompaniesAsLeads(limit = 20): Promise<Lead[]> {
  const res = await apiClient.get<ApiLeadIntelligence[]>(`/api/leads/recent?limit=${limit}`);
  return res.data.map(companyToLead);
}

export async function fetchTopLeads(limit = 4): Promise<Lead[]> {
  const res = await apiClient.get<ApiLeadIntelligence[]>(`/api/leads/top?limit=${limit}`);
  return res.data.map(companyToLead);
}

export async function fetchLeadById(leadId: string): Promise<Lead> {
  const res = await apiClient.get<ApiLeadIntelligence>(`/api/leads/${leadId}`);
  return companyToLead(res.data);
}

export async function fetchLeadStats(): Promise<DashboardStats> {
  const res = await apiClient.get<ApiLeadStats>(`/api/leads/stats`);
  const data = res.data;

  return {
    totalLeads: data.total_leads,
    highPriority: data.high_priority,
    mediumPriority: data.medium_priority,
    exploratory: data.exploratory,
    emailsSent: data.emails_sent,
    responseRate: data.response_rate,
    avgMqlScore: data.avg_mql_score,
    validatedLeads: data.validated_leads,
    activeOutreach: data.active_outreach,
    qualifiedMqls: data.qualified_mqls,
  };
}

export interface UpdateLeadIntelligencePayload {
  company_name?: string;
  description?: string;
  priority?: PriorityLevel;
  status?: LeadStatus;
  outreach_angle?: string;
}

/**
 * Update lead intelligence data (company info, priority, status, outreach angle).
 * Persists changes to backend and returns updated lead.
 */
export async function updateLeadIntelligence(
  leadId: string,
  payload: UpdateLeadIntelligencePayload,
): Promise<Lead> {
  const res = await apiClient.patch<ApiLeadIntelligence>(
    `/api/leads/${leadId}/intelligence`,
    payload,
  );
  return companyToLead(res.data);
}
