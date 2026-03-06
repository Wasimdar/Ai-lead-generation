import { AppHeader } from '@/components/layout/AppHeader';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Separator } from '@/components/ui/separator';
import { Shield, Bell, Database, Key } from 'lucide-react';

const Settings = () => {
  return (
    <div>
      <AppHeader title="Settings" subtitle="Configure your LeadMiner AI preferences" />
      <div className="p-6 max-w-3xl space-y-8">
        <section className="bg-card border border-border rounded-xl p-6 space-y-4">
          <div className="flex items-center gap-2">
            <Shield className="w-5 h-5 text-primary" />
            <h2 className="font-display font-semibold text-foreground">Ethical Data Usage</h2>
          </div>
          <p className="text-sm text-muted-foreground">
            LeadMiner AI uses only publicly available information. We avoid restricted, private, or login-based data,
            and are transparent about data sources and confidence levels.
          </p>
          <Separator />
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <Label className="text-sm">Only use verified public data sources</Label>
              <Switch defaultChecked />
            </div>
            <div className="flex items-center justify-between">
              <Label className="text-sm">Show confidence indicators on all data</Label>
              <Switch defaultChecked />
            </div>
            <div className="flex items-center justify-between">
              <Label className="text-sm">Respect platform rate limits</Label>
              <Switch defaultChecked />
            </div>
          </div>
        </section>

        <section className="bg-card border border-border rounded-xl p-6 space-y-4">
          <div className="flex items-center gap-2">
            <Bell className="w-5 h-5 text-primary" />
            <h2 className="font-display font-semibold text-foreground">Notifications</h2>
          </div>
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <Label className="text-sm">New high-priority leads</Label>
              <Switch defaultChecked />
            </div>
            <div className="flex items-center justify-between">
              <Label className="text-sm">Email reply notifications</Label>
              <Switch defaultChecked />
            </div>
            <div className="flex items-center justify-between">
              <Label className="text-sm">Weekly discovery digest</Label>
              <Switch />
            </div>
          </div>
        </section>

        <section className="bg-card border border-border rounded-xl p-6 space-y-4">
          <div className="flex items-center gap-2">
            <Database className="w-5 h-5 text-primary" />
            <h2 className="font-display font-semibold text-foreground">Integrations</h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label className="text-sm">CRM Integration</Label>
              <Input placeholder="CRM API endpoint" className="bg-muted" />
            </div>
            <div className="space-y-2">
              <Label className="text-sm">LinkedIn API Key</Label>
              <Input placeholder="Enter API key" type="password" className="bg-muted" />
            </div>
          </div>
          <Button className="gradient-primary text-primary-foreground">Save Settings</Button>
        </section>
      </div>
    </div>
  );
};

export default Settings;
