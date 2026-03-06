import { useState, useEffect } from 'react';
import { Newspaper, TrendingUp, Lightbulb, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import axios from 'axios';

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

      const url = `http://localhost:8000/api/leads/industry-research/${encodeURIComponent(industry)}${params.toString() ? `?${params.toString()}` : ''}`;

      const response = await axios.get<ResearchData>(url);
      setResearch(response.data);
    } catch (err) {
      const errorMessage = axios.isAxiosError(err)
        ? err.response?.data?.detail || err.message
        : 'Failed to load research';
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

  return (
    <div className="bg-card border border-border rounded-xl p-5 space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Newspaper className="w-5 h-5 text-primary" />
          <h3 className="font-display font-semibold text-foreground">
            {companyName ? `${companyName} Research` : 'Industry Research'}
          </h3>
          <Badge variant="outline" className="text-xs">{industry}</Badge>
        </div>
        <Button variant="ghost" size="sm" onClick={loadResearch} disabled={isLoading}>
          {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Refresh'}
        </Button>
      </div>

      {isLoading && !research ? (
        <div className="space-y-3">
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-16 w-full" />
        </div>
      ) : error ? (
        <div className="text-sm text-destructive">{error}</div>
      ) : research ? (
        <>
          <div className="prose prose-sm max-w-none">
            <p className="text-sm text-foreground whitespace-pre-line leading-relaxed">
              {research.research_summary}
            </p>
          </div>

          {research.relevant_use_cases.length > 0 && (
            <div className="space-y-2 pt-3 border-t border-border">
              <div className="flex items-center gap-2">
                <Lightbulb className="w-4 h-4 text-primary" />
                <h4 className="text-xs font-medium text-muted-foreground">Relevant Use Cases</h4>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                {research.relevant_use_cases.slice(0, 4).map((uc) => (
                  <div
                    key={uc.id}
                    className="bg-muted/30 border border-border rounded-lg p-3 text-xs"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex-1 min-w-0">
                        <h5 className="font-medium text-foreground truncate">{uc.title}</h5>
                        <p className="text-muted-foreground mt-1 line-clamp-2">{uc.description}</p>
                        {uc.metrics && (
                          <p className="text-primary mt-1 font-medium">{uc.metrics}</p>
                        )}
                      </div>
                      {uc.use_case_type === 'case_study' && (
                        <Badge variant="outline" className="text-[10px] flex-shrink-0">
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
