import { Signal } from '@/types/leads';
import { cn } from '@/lib/utils';
import { Briefcase, Megaphone, BookOpen, Newspaper, Globe, DollarSign } from 'lucide-react';

const signalIcons = {
  hiring: Briefcase,
  announcement: Megaphone,
  blog: BookOpen,
  news: Newspaper,
  expansion: Globe,
  funding: DollarSign,
};

const strengthColors = {
  strong: 'border-l-success',
  moderate: 'border-l-warning',
  weak: 'border-l-muted-foreground',
};

interface SignalCardProps {
  signal: Signal;
}

export function SignalCard({ signal }: SignalCardProps) {
  const Icon = signalIcons[signal.type];
  
  return (
    <div className={cn(
      "bg-card border border-border rounded-lg p-4 border-l-4 transition-shadow hover:shadow-card",
      strengthColors[signal.strength]
    )}>
      <div className="flex items-start gap-3">
        <div className="w-8 h-8 rounded-md bg-muted flex items-center justify-center flex-shrink-0">
          <Icon className="w-4 h-4 text-muted-foreground" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between gap-2">
            <h4 className="font-medium text-sm text-foreground truncate">{signal.title}</h4>
            <span className="text-xs text-muted-foreground flex-shrink-0">{signal.date}</span>
          </div>
          <p className="text-xs text-muted-foreground mt-1">{signal.description}</p>
          <p className="text-xs text-muted-foreground mt-1">Source: {signal.source}</p>
        </div>
      </div>
    </div>
  );
}
