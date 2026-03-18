import { DecisionMaker } from '@/types/leads';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { User, Mail, Linkedin, Shield, Sparkles, Zap } from 'lucide-react';

interface ContactCardProps {
  contact: DecisionMaker;
  /** When set, LinkedIn opens in-app (e.g. modal) instead of new tab */
  onLinkedInClick?: (url: string, name: string) => void;
}

const confidenceColors = {
  verified: 'bg-success/10 text-success',
  inferred: 'bg-warning/10 text-warning',
  'pattern-based': 'bg-muted text-muted-foreground',
};

export function ContactCard({ contact, onLinkedInClick }: ContactCardProps) {
  const linkedinHref = contact.linkedinUrl
    ? contact.linkedinUrl.startsWith('http')
      ? contact.linkedinUrl
      : `https://${contact.linkedinUrl}`
    : null;

  const isPatternGenerated = contact.isEmailOriginal === 'false';
  const showPatternBadge = isPatternGenerated && contact.email;

  return (
    <div className="bg-card border border-border rounded-lg p-4 hover:shadow-card transition-shadow">
      <div className="flex items-start gap-3">
        <div className="w-10 h-10 rounded-full bg-muted flex items-center justify-center flex-shrink-0">
          <User className="w-5 h-5 text-muted-foreground" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <h4 className="font-medium text-sm text-foreground">
              {contact.name || contact.role}
            </h4>
            {showPatternBadge && (
              <Badge className="text-[10px] px-1.5 py-0 bg-cyan-500/20 text-cyan-700 dark:text-cyan-400 dark:bg-cyan-500/30 font-semibold">
                <Zap className="w-2.5 h-2.5 mr-0.5" />
                P
              </Badge>
            )}
            {!isPatternGenerated && contact.email && (
              <Badge className="text-[10px] px-1.5 py-0 bg-emerald-500/20 text-emerald-700 dark:text-emerald-400 dark:bg-emerald-500/30 font-semibold">
                <Shield className="w-2.5 h-2.5 mr-0.5" />
                O
              </Badge>
            )}
            {contact.emailConfidence && !showPatternBadge && (
              <Badge className={cn("text-[10px] px-1.5 py-0", confidenceColors[contact.emailConfidence])}>
                <Shield className="w-2.5 h-2.5 mr-0.5" />
                {contact.emailConfidence}
              </Badge>
            )}
            {linkedinHref && (
              <Badge variant="outline" className="text-[10px] px-1.5 py-0 bg-primary/5 border-primary/20">
                <Sparkles className="w-2.5 h-2.5 mr-0.5 text-primary" />
                LinkedIn Enriched
              </Badge>
            )}
          </div>
          <p className="text-xs text-muted-foreground">{contact.role} · {contact.department}</p>
          <p className="text-xs text-muted-foreground mt-1 italic">{contact.relevanceReason}</p>
          {showPatternBadge && contact.emailPattern && (
            <p className="text-xs text-muted-foreground mt-1 opacity-75">Pattern: {contact.emailPattern}</p>
          )}
          <div className="flex items-center gap-3 mt-2">
            {contact.email && (
              <a
                className="text-xs text-primary flex items-center gap-1 hover:underline"
                href={`mailto:${contact.email}`}
              >
                <Mail className="w-3 h-3" /> {contact.email}
              </a>
            )}
            {linkedinHref && (
              onLinkedInClick ? (
                <button
                  type="button"
                  className="text-xs text-primary flex items-center gap-1 hover:underline font-medium"
                  onClick={(e) => {
                    e.preventDefault();
                    e.stopPropagation();
                    onLinkedInClick(linkedinHref, contact.name || contact.role || 'Profile');
                  }}
                >
                  <Linkedin className="w-3 h-3" /> LinkedIn
                </button>
              ) : (
                <a
                  className="text-xs text-primary flex items-center gap-1 hover:underline"
                  href={linkedinHref}
                  target="_blank"
                  rel="noreferrer"
                >
                  <Linkedin className="w-3 h-3" /> LinkedIn
                </a>
              )
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
