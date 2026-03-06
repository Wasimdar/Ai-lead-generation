import { Database, Brain, Search, Mail, FileText, Linkedin, Newspaper } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';

interface SystemComponent {
  name: string;
  icon: typeof Database;
  description: string;
  status: 'active' | 'idle';
}

const components: SystemComponent[] = [
  {
    name: 'Vector Database',
    icon: Database,
    description: '15+ use cases & case studies stored',
    status: 'active',
  },
  {
    name: 'RAG Engine',
    icon: Brain,
    description: 'Retrieval-Augmented Generation active',
    status: 'active',
  },
  {
    name: 'Multi-Agent System',
    icon: Search,
    description: '4 agents: Discovery, Qualification, Contacts, Outreach',
    status: 'active',
  },
  {
    name: 'LinkedIn Enrichment',
    icon: Linkedin,
    description: 'Profile search & contact discovery',
    status: 'active',
  },
  {
    name: 'News API',
    icon: Newspaper,
    description: 'Industry research & signal detection',
    status: 'active',
  },
  {
    name: 'Email Generator',
    icon: Mail,
    description: 'RAG-enhanced personalized outreach',
    status: 'active',
  },
];

export function SystemArchitecture() {
  return (
    <div className="bg-card border border-border rounded-xl p-5">
      <h3 className="font-display font-semibold text-foreground mb-4 flex items-center gap-2">
        <Brain className="w-5 h-5 text-primary" />
        System Architecture
      </h3>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        {components.map((comp) => {
          const Icon = comp.icon;
          return (
            <Card key={comp.name} className="p-3 border-border">
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-md bg-primary/10 flex items-center justify-center flex-shrink-0">
                  <Icon className="w-4 h-4 text-primary" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <h4 className="text-xs font-medium text-foreground">{comp.name}</h4>
                    <Badge
                      variant="outline"
                      className={comp.status === 'active' ? 'bg-success/10 text-success border-success/20' : ''}
                    >
                      {comp.status}
                    </Badge>
                  </div>
                  <p className="text-xs text-muted-foreground">{comp.description}</p>
                </div>
              </div>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
