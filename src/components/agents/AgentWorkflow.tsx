import { Brain, Search, Target, Users, Mail, CheckCircle } from 'lucide-react';
import { cn } from '@/lib/utils';

interface AgentStep {
  id: string;
  name: string;
  icon: typeof Brain;
  status: 'pending' | 'active' | 'completed';
  description: string;
}

interface AgentWorkflowProps {
  currentStep?: string;
  completedSteps?: string[];
}

const agentSteps: Omit<AgentStep, 'status'>[] = [
  {
    id: 'mining',
    name: 'Mining Sources',
    icon: Search,
    description: 'Searching news, web sources, and company signals',
  },
  {
    id: 'extraction',
    name: 'LLM Extraction',
    icon: Brain,
    description: 'Extracting company data and AI needs from sources',
  },
  {
    id: 'qualification',
    name: 'Signal Qualification',
    icon: Target,
    description: 'Analyzing AI readiness signals',
  },
  {
    id: 'contacts',
    name: 'Contact Enrichment',
    icon: Users,
    description: 'LinkedIn + web search for decision-makers',
  },
  {
    id: 'outreach',
    name: 'RAG-Enhanced Outreach',
    icon: Mail,
    description: 'Retrieving use cases & generating emails',
  },
];

export function AgentWorkflow({ currentStep, completedSteps = [] }: AgentWorkflowProps) {
  const steps: AgentStep[] = agentSteps.map((step) => ({
    ...step,
    status: completedSteps.includes(step.id)
      ? 'completed'
      : currentStep === step.id
        ? 'active'
        : 'pending',
  }));

  return (
    <div className="bg-card border border-border rounded-xl p-5">
      <div className="flex items-center gap-2 mb-4">
        <Brain className="w-5 h-5 text-primary" />
        <h3 className="font-display font-semibold text-foreground">AI Agent Workflow</h3>
      </div>
      <div className="space-y-3">
        {steps.map((step, idx) => {
          const Icon = step.icon;
          const isActive = step.status === 'active';
          const isCompleted = step.status === 'completed';

          return (
            <div key={step.id} className="flex items-start gap-3">
              <div
                className={cn(
                  'w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0 transition-all',
                  isCompleted && 'bg-success/10 text-success border border-success/20',
                  isActive && 'bg-primary/10 text-primary border border-primary/20 animate-pulse',
                  !isActive && !isCompleted && 'bg-muted text-muted-foreground',
                )}
              >
                {isCompleted ? (
                  <CheckCircle className="w-5 h-5" />
                ) : (
                  <Icon className="w-5 h-5" />
                )}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <h4
                    className={cn(
                      'font-medium text-sm',
                      isActive && 'text-primary',
                      isCompleted && 'text-success',
                      !isActive && !isCompleted && 'text-muted-foreground',
                    )}
                  >
                    {step.name}
                  </h4>
                  {isActive && (
                    <span className="text-xs text-primary animate-pulse">● Processing</span>
                  )}
                </div>
                <p className="text-xs text-muted-foreground mt-0.5">{step.description}</p>
              </div>
              {idx < steps.length - 1 && (
                <div
                  className={cn(
                    'w-0.5 h-8 ml-5 transition-colors',
                    isCompleted ? 'bg-success/30' : 'bg-muted',
                  )}
                />
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
