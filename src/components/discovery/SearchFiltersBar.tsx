import { useState } from 'react';
import { Industry, Geography, CompanySize, ServiceType, PriorityLevel } from '@/types/leads';
import { industries, geographies, companySizes, serviceTypes } from '@/data/constants';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Search, SlidersHorizontal, X } from 'lucide-react';
import { cn } from '@/lib/utils';

interface SearchFiltersBarProps {
  onFiltersChange: (filters: {
    industries: Industry[];
    geographies: Geography[];
    companySizes: CompanySize[];
    serviceTypes: ServiceType[];
    priorities: PriorityLevel[];
    query: string;
  }) => void;
}

export function SearchFiltersBar({ onFiltersChange }: SearchFiltersBarProps) {
  const [query, setQuery] = useState('');
  const [selectedIndustries, setSelectedIndustries] = useState<Industry[]>([]);
  const [selectedGeos, setSelectedGeos] = useState<Geography[]>([]);
  const [selectedSizes, setSelectedSizes] = useState<CompanySize[]>([]);
  const [selectedServices, setSelectedServices] = useState<ServiceType[]>([]);
  const [selectedPriorities, setSelectedPriorities] = useState<PriorityLevel[]>([]);
  const [showFilters, setShowFilters] = useState(false);

  const toggleFilter = (arr: string[], item: string, setter: React.Dispatch<React.SetStateAction<any[]>>) => {
    const next = arr.includes(item) ? arr.filter(x => x !== item) : [...arr, item];
    setter(next);
  };

  const triggerChange = (
    ind?: Industry[], geo?: Geography[], size?: CompanySize[], svc?: ServiceType[], pri?: PriorityLevel[]
  ) => {
    onFiltersChange({
      industries: ind ?? selectedIndustries,
      geographies: geo ?? selectedGeos,
      companySizes: size ?? selectedSizes,
      serviceTypes: svc ?? selectedServices,
      priorities: pri ?? selectedPriorities,
      query,
    });
  };

  const clearAll = () => {
    setSelectedIndustries([]);
    setSelectedGeos([]);
    setSelectedSizes([]);
    setSelectedServices([]);
    setSelectedPriorities([]);
    setQuery('');
    onFiltersChange({ industries: [], geographies: [], companySizes: [], serviceTypes: [], priorities: [], query: '' });
  };

  const hasFilters = selectedIndustries.length + selectedGeos.length + selectedSizes.length + selectedServices.length + selectedPriorities.length > 0;

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <Input
            placeholder="Search companies, industries, signals..."
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              onFiltersChange({
                industries: selectedIndustries, geographies: selectedGeos,
                companySizes: selectedSizes, serviceTypes: selectedServices,
                priorities: selectedPriorities, query: e.target.value,
              });
            }}
            className="pl-10 bg-card"
          />
        </div>
        <Button
          variant={showFilters ? "default" : "outline"}
          size="sm"
          onClick={() => setShowFilters(!showFilters)}
          className="gap-2"
        >
          <SlidersHorizontal className="w-4 h-4" /> Filters
          {hasFilters && (
            <span className="w-5 h-5 rounded-full bg-primary text-primary-foreground text-xs flex items-center justify-center">
              {selectedIndustries.length + selectedGeos.length + selectedSizes.length + selectedServices.length + selectedPriorities.length}
            </span>
          )}
        </Button>
        {hasFilters && (
          <Button variant="ghost" size="sm" onClick={clearAll} className="gap-1 text-muted-foreground">
            <X className="w-3 h-3" /> Clear
          </Button>
        )}
      </div>

      {showFilters && (
        <div className="bg-card border border-border rounded-xl p-4 space-y-4 animate-fade-in">
          <FilterGroup label="Industry" items={[...industries]} selected={selectedIndustries}
            onToggle={(i) => toggleFilter(selectedIndustries, i as Industry, setSelectedIndustries)} />
          <FilterGroup label="Countries" items={[...geographies]} selected={selectedGeos}
            onToggle={(g) => toggleFilter(selectedGeos, g as Geography, setSelectedGeos)} />
          <FilterGroup label="Company Size" items={[...companySizes]} selected={selectedSizes}
            onToggle={(s) => toggleFilter(selectedSizes, s as CompanySize, setSelectedSizes)} />
          <FilterGroup label="Priority" items={['High', 'Medium', 'Exploratory']} selected={selectedPriorities}
            onToggle={(p) => toggleFilter(selectedPriorities, p as PriorityLevel, setSelectedPriorities)} />
        </div>
      )}
    </div>
  );
}

function FilterGroup({ label, items, selected, onToggle }: {
  label: string; items: string[]; selected: string[]; onToggle: (item: string) => void;
}) {
  return (
    <div>
      <p className="text-xs font-medium text-muted-foreground mb-2">{label}</p>
      <div className="flex flex-wrap gap-1.5">
        {items.map(item => (
          <Badge
            key={item}
            variant={selected.includes(item) ? "default" : "outline"}
            className={cn(
              "cursor-pointer text-xs transition-colors",
              selected.includes(item) ? "bg-primary text-primary-foreground" : "hover:bg-muted"
            )}
            onClick={() => onToggle(item)}
          >
            {item}
          </Badge>
        ))}
      </div>
    </div>
  );
}
