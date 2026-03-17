import { Database, Sparkles, FileText } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';

interface RAGIndicatorProps {
  useCasesRetrieved?: number;
  caseStudiesRetrieved?: number;
  className?: string;
}

export function RAGIndicator({
  useCasesRetrieved = 0,
  caseStudiesRetrieved = 0,
  className,
}: RAGIndicatorProps) {
  const total = useCasesRetrieved + caseStudiesRetrieved;

  if (total === 0) return null;

  return (
    <div className={cn('flex items-center gap-2 flex-wrap', className)}>
      <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-purple-100 border border-purple-200">
        <Database className="w-3.5 h-3.5 text-purple-600" />
        <span className="text-xs font-medium text-purple-700">RAG</span>
      </div>
      <Badge variant="outline" className="text-xs gap-1 border-slate-200 text-slate-600">
        <FileText className="w-3 h-3" />
        {total} retrieved
      </Badge>
      {caseStudiesRetrieved > 0 && (
        <Badge variant="outline" className="text-xs gap-1 border-slate-200 text-slate-600">
          <Sparkles className="w-3 h-3" />
          {caseStudiesRetrieved} case studies
        </Badge>
      )}
    </div>
  );
}
