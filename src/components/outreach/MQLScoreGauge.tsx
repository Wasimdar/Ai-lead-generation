import { cn } from '@/lib/utils';

interface MQLScoreGaugeProps {
  score: number;
  tag: string;
  size?: 'sm' | 'lg';
}

export function MQLScoreGauge({ score, tag, size = 'sm' }: MQLScoreGaugeProps) {
  const displayScore = Math.round(Number(score) || 0);
  const clampedScore = Math.min(100, Math.max(0, displayScore));

  const getColor = () => {
    if (clampedScore >= 75) return 'text-success';
    if (clampedScore >= 50) return 'text-warning';
    return 'text-muted-foreground';
  };

  const getTrackColor = () => {
    if (clampedScore >= 75) return 'stroke-success';
    if (clampedScore >= 50) return 'stroke-warning';
    return 'stroke-muted';
  };

  const radius = size === 'lg' ? 54 : 36;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clampedScore / 100) * circumference;
  const svgSize = size === 'lg' ? 128 : 88;
  const strokeWidth = size === 'lg' ? 8 : 6;

  return (
    <div className="flex flex-col items-center gap-2">
      <div className="relative">
        <svg width={svgSize} height={svgSize} className="-rotate-90">
          <circle cx={svgSize / 2} cy={svgSize / 2} r={radius}
            fill="none" stroke="hsl(var(--muted))" strokeWidth={strokeWidth} />
          <circle cx={svgSize / 2} cy={svgSize / 2} r={radius}
            fill="none" className={getTrackColor()} strokeWidth={strokeWidth}
            strokeDasharray={circumference} strokeDashoffset={offset}
            strokeLinecap="round" style={{ transition: 'stroke-dashoffset 1s ease-out' }} />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className={cn("font-display font-bold", getColor(), size === 'lg' ? 'text-2xl' : 'text-lg')}>
            {displayScore}
          </span>
        </div>
      </div>
      <span className={cn("text-xs font-medium text-muted-foreground", size === 'lg' && 'text-sm')}>
        {tag}
      </span>
    </div>
  );
}
