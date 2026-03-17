import { useState, useEffect } from 'react';
import { Newspaper, TrendingUp, Lightbulb, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { apiClient, getApiErrorMessage } from '@/api/client';

interface IndustryResearchProps {
  industry: string;
  companyName?: string;
  website?: string;
  description?: string;
  status?: string;
}

interface ResearchData {
  industry: string;
  research_summary: string;
  relevant_use_cases: Array<{
    id: string;
    title: string;
    description: string;
    use_case_type: string;
    metrics?: string;
  }>;
  generated_at: string;
}

export function IndustryResearch({ industry, companyName, website, description, status }: IndustryResearchProps) {
  const [research, setResearch] = useState<ResearchData | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadResearch = async () => {
    if (!industry) return;
    try {
      setIsLoading(true);
      setError(null);

      const params = new URLSearchParams();
      if (companyName) params.append('company_name', companyName);
      if (website) params.append('website', website);
      if (description) params.append('description', description);

      const url = `/api/leads/industry-research/${encodeURIComponent(industry)}${params.toString() ? `?${params.toString()}` : ''}`;

      const response = await apiClient.get<ResearchData>(url);
      setResearch(response.data);
    } catch (err) {
      const errorMessage = getApiErrorMessage(err, 'Failed to load research');
      setError(errorMessage);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (industry) {
      loadResearch();
    }
  }, [industry, status === 'Validated']); // Refresh when status becomes Validated

  if (!industry) return null;

  // Parse research summary into structured sections (industry research format)
  const parseResearchSections = (text: string): Array<{ header?: string; body: string }> => {
    if (!text?.trim()) return [{ body: text }];
    const sections: Array<{ header?: string; body: string }> = [];
    // Split by numbered items (1. 2. 3. 4.) or markdown bold headers (**Header**)
    const parts = text.split(/(?=\d+\.\s+[A-Za-z])|(?=\*\*[^*]+\*\*:?\s)/);
    for (const part of parts) {
      const trimmed = part.trim();
      if (!trimmed) continue;
      const numMatch = trimmed.match(/^(\d+)\.\s+([^:]+:?)\s*/);
      const boldMatch = trimmed.match(/^\*\*([^*]+)\*\*:?\s*/);
      if (numMatch) {
        const body = trimmed.slice(numMatch[0].length).trim();
        sections.push({ header: numMatch[2].trim(), body: body || trimmed });
      } else if (boldMatch) {
        const body = trimmed.slice(boldMatch[0].length).trim();
        sections.push({ header: boldMatch[1].trim(), body: body || trimmed });
      } else if (sections.length > 0) {
        sections[sections.length - 1].body += '\n\n' + trimmed;
      } else {
        sections.push({ body: trimmed });
      }
    }
    return sections.length > 0 ? sections : [{ body: text }];
  };

  const formattedSections = research ? parseResearchSections(research.research_summary) : [];

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-md space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Newspaper className="w-5 h-5 text-purple-600" />
          <h3 className="font-semibold text-slate-900">
            {companyName ? `${companyName} Research` : 'Industry Research'}
          </h3>
          <Badge variant="outline" className="text-xs border-slate-200 text-slate-600">{industry}</Badge>
        </div>
        <Button
          variant="outline"
          size="sm"
          className="border-slate-200 hover:bg-slate-50 text-slate-700"
          onClick={loadResearch}
          disabled={isLoading}
        >
          {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Refresh'}
        </Button>
      </div>

      {isLoading && !research ? (
        <div className="space-y-3">
          <Skeleton className="h-24 w-full rounded-xl" />
          <Skeleton className="h-16 w-full rounded-xl" />
        </div>
      ) : error ? (
        <div className="text-sm text-red-600">{error}</div>
      ) : research ? (
        <>
          <div className="space-y-4">
            {formattedSections.map((section, idx) => (
              <div key={idx} className="space-y-2">
                {section.header && (
                  <p className="text-sm font-bold text-slate-900">{section.header}</p>
                )}
                <p className="text-sm text-slate-700 leading-relaxed whitespace-pre-line">
                  {section.body}
                </p>
              </div>
            ))}
          </div>

          {research.relevant_use_cases.length > 0 && (
            <div className="space-y-2 pt-4 border-t border-slate-200">
              <div className="flex items-center gap-2">
                <Lightbulb className="w-4 h-4 text-purple-600" />
                <h4 className="text-xs font-semibold text-slate-600 uppercase tracking-wider">Relevant Use Cases</h4>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                {research.relevant_use_cases.slice(0, 4).map((uc) => (
                  <div
                    key={uc.id}
                    className="bg-slate-50/80 border border-slate-200 rounded-xl p-3 text-xs"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex-1 min-w-0">
                        <h5 className="font-medium text-slate-900 truncate">{uc.title}</h5>
                        <p className="text-slate-600 mt-1 line-clamp-2">{uc.description}</p>
                        {uc.metrics && (
                          <p className="text-purple-600 mt-1 font-medium">{uc.metrics}</p>
                        )}
                      </div>
                      {uc.use_case_type === 'case_study' && (
                        <Badge variant="outline" className="text-[10px] flex-shrink-0 border-slate-200">
                          Case Study
                        </Badge>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      ) : null}
    </div>
  );
}
