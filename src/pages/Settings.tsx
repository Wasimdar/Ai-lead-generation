import { useEffect, useState } from 'react';
import { AppHeader } from '@/components/layout/AppHeader';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Separator } from '@/components/ui/separator';
import { 
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Shield, Bell, Database, Key, Loader2, CheckCircle2, XCircle } from 'lucide-react';
import { toast } from 'sonner';
import { fetchUserSettings, updateUserSettings, verifyCRM, disconnectCRM, UserSettings } from '@/api/settings';

const Settings = () => {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [verifying, setVerifying] = useState(false);
  const [disconnecting, setDisconnecting] = useState(false);

  // CRM Integration State
  const [selectedCRM, setSelectedCRM] = useState<string>('');
  const [crmApiKey, setCrmApiKey] = useState<string>('');

  // Settings State
  const [settings, setSettings] = useState<UserSettings>({
    only_verified_sources: true,
    show_confidence_indicators: true,
    respect_rate_limits: true,
    notify_high_priority_leads: true,
    notify_email_replies: true,
    weekly_discovery_digest: false,
    crm_type: null,
    crm_api_key: null,
    crm_connected: false,
    linkedin_api_key: '',
  });

  useEffect(() => {
    console.log('[Settings] Component mounted, fetching settings...');
    const load = async () => {
      try {
        setLoading(true);
        const data = await fetchUserSettings();
        console.log('[Settings] Fetched data:', data);
        setSettings({
          ...data,
          crm_type: data.crm_type || null,
          crm_api_key: data.crm_api_key || null,
          crm_connected: data.crm_connected || false,
          linkedin_api_key: data.linkedin_api_key || '',
        });
        // Set CRM selection and API key if connected
        if (data.crm_connected && data.crm_type) {
          setSelectedCRM(data.crm_type);
          // Don't show the actual API key for security, just indicate it's set
          setCrmApiKey('');
        }
      } catch (error: any) {
        console.error('[Settings] Failed to fetch settings:', error);
        toast.error('Failed to load settings. Please ensure backend is running.');
      } finally {
        setLoading(false);
      }
    };

    load();
  }, []);

  const handleSave = async (e: React.MouseEvent) => {
    e.preventDefault();
    console.log('[Settings] Save button clicked. Current state:', settings);

    try {
      setSaving(true);
      const updated = await updateUserSettings(settings);
      console.log('[Settings] Update successful:', updated);
      toast.success('Settings saved successfully');
    } catch (error: any) {
      console.error('[Settings] Failed to save settings:', error);
      const errorMsg = error.response?.data?.detail || error.message || 'Unknown error';
      toast.error(`Save failed: ${errorMsg}`);
    } finally {
      setSaving(false);
    }
  };

  const updateSetting = (key: keyof UserSettings, value: any) => {
    console.log(`[Settings] Updating ${key} to:`, value);
    setSettings(prev => ({ ...prev, [key]: value }));
  };

  const handleVerifyCRM = async () => {
    if (!selectedCRM || !crmApiKey.trim()) {
      toast.error('Please select a CRM platform and enter an API key');
      return;
    }

    try {
      setVerifying(true);
      const result = await verifyCRM({
        crm_type: selectedCRM,
        api_key: crmApiKey.trim(),
      });
      
      if (result.success) {
        toast.success(result.message);
        setSettings(result.settings);
        // Clear the API key input for security
        setCrmApiKey('');
      }
    } catch (error: any) {
      console.error('[Settings] Failed to verify CRM:', error);
      const errorMsg = error.response?.data?.detail || error.message || 'Failed to verify CRM';
      toast.error(errorMsg);
    } finally {
      setVerifying(false);
    }
  };

  const handleDisconnectCRM = async () => {
    try {
      setDisconnecting(true);
      const result = await disconnectCRM();
      
      if (result.success) {
        toast.success(result.message);
        setSettings(result.settings);
        setSelectedCRM('');
        setCrmApiKey('');
      }
    } catch (error: any) {
      console.error('[Settings] Failed to disconnect CRM:', error);
      const errorMsg = error.response?.data?.detail || error.message || 'Failed to disconnect CRM';
      toast.error(errorMsg);
    } finally {
      setDisconnecting(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-[60vh]">
        <div className="flex flex-col items-center gap-2">
          <Loader2 className="w-8 h-8 animate-spin text-primary" />
          <p className="text-sm text-muted-foreground transition-all animate-pulse">Loading preferences...</p>
        </div>
      </div>
    );
  }

  return (
    <div>
      <AppHeader title="Settings" subtitle="Configure your LeadMiner AI preferences" />
      <div className="p-6 max-w-3xl space-y-8">
        <section className="bg-card border border-border rounded-xl p-6 space-y-4 shadow-sm hover:shadow-md transition-shadow">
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
              <Label className="text-sm cursor-pointer" htmlFor="verified-sources">Only use verified public data sources</Label>
              <Switch
                id="verified-sources"
                checked={settings.only_verified_sources}
                onCheckedChange={(val) => updateSetting('only_verified_sources', val)}
              />
            </div>
            <div className="flex items-center justify-between">
              <Label className="text-sm cursor-pointer" htmlFor="conf-indicators">Show confidence indicators on all data</Label>
              <Switch
                id="conf-indicators"
                checked={settings.show_confidence_indicators}
                onCheckedChange={(val) => updateSetting('show_confidence_indicators', val)}
              />
            </div>
            <div className="flex items-center justify-between">
              <Label className="text-sm cursor-pointer" htmlFor="rate-limits">Respect platform rate limits</Label>
              <Switch
                id="rate-limits"
                checked={settings.respect_rate_limits}
                onCheckedChange={(val) => updateSetting('respect_rate_limits', val)}
              />
            </div>
          </div>
        </section>

        <section className="bg-card border border-border rounded-xl p-6 space-y-4 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center gap-2">
            <Bell className="w-5 h-5 text-primary" />
            <h2 className="font-display font-semibold text-foreground">Notifications</h2>
          </div>
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <Label className="text-sm cursor-pointer" htmlFor="notify-hp">New high-priority leads</Label>
              <Switch
                id="notify-hp"
                checked={settings.notify_high_priority_leads}
                onCheckedChange={(val) => updateSetting('notify_high_priority_leads', val)}
              />
            </div>
            <div className="flex items-center justify-between">
              <Label className="text-sm cursor-pointer" htmlFor="notify-replies">Email reply notifications</Label>
              <Switch
                id="notify-replies"
                checked={settings.notify_email_replies}
                onCheckedChange={(val) => updateSetting('notify_email_replies', val)}
              />
            </div>
            <div className="flex items-center justify-between">
              <Label className="text-sm cursor-pointer" htmlFor="notify-weekly">Weekly discovery digest</Label>
              <Switch
                id="notify-weekly"
                checked={settings.weekly_discovery_digest}
                onCheckedChange={(val) => updateSetting('weekly_discovery_digest', val)}
              />
            </div>
          </div>
        </section>

        <section className="bg-card border border-border rounded-xl p-6 space-y-4 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center gap-2">
            <Database className="w-5 h-5 text-primary" />
            <h2 className="font-display font-semibold text-foreground">Integrations</h2>
          </div>
          
          {/* CRM Integration */}
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <Label className="text-sm font-medium">CRM Integration</Label>
              {settings.crm_connected && settings.crm_type && (
                <div className="flex items-center gap-2 text-sm text-green-600 dark:text-green-400">
                  <CheckCircle2 className="w-4 h-4" />
                  <span>Connected to {settings.crm_type.charAt(0).toUpperCase() + settings.crm_type.slice(1)}</span>
                </div>
              )}
            </div>
            
            {!settings.crm_connected ? (
              <div className="space-y-3">
                <div className="space-y-2">
                  <Label className="text-sm">Select CRM Platform</Label>
                  <Select value={selectedCRM} onValueChange={setSelectedCRM}>
                    <SelectTrigger className="bg-muted">
                      <SelectValue placeholder="Choose a CRM platform" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="hubspot">HubSpot</SelectItem>
                      <SelectItem value="pipedrive">Pipedrive</SelectItem>
                      <SelectItem value="salesforce">Salesforce</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-2">
                  <Label className="text-sm">API Key</Label>
                  <Input
                    placeholder="Enter API key"
                    type="password"
                    className="bg-muted"
                    value={crmApiKey}
                    onChange={(e) => setCrmApiKey(e.target.value)}
                  />
                </div>
                <Button
                  className="gradient-primary text-primary-foreground min-w-[140px] shadow-lg hover:shadow-xl transition-all active:scale-95"
                  onClick={handleVerifyCRM}
                  disabled={verifying || !selectedCRM || !crmApiKey.trim()}
                >
                  {verifying ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Verifying...
                    </>
                  ) : (
                    <>
                      <Key className="mr-2 h-4 w-4" />
                      Verify & Connect
                    </>
                  )}
                </Button>
              </div>
            ) : (
              <div className="space-y-3">
                <div className="p-4 bg-muted rounded-lg border border-border">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm font-medium">
                        {settings.crm_type?.charAt(0).toUpperCase() + settings.crm_type?.slice(1)} CRM
                      </p>
                      <p className="text-xs text-muted-foreground mt-1">
                        API key is securely stored and verified
                      </p>
                    </div>
                    <Button
                      variant="destructive"
                      size="sm"
                      onClick={handleDisconnectCRM}
                      disabled={disconnecting}
                    >
                      {disconnecting ? (
                        <>
                          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                          Disconnecting...
                        </>
                      ) : (
                        <>
                          <XCircle className="mr-2 h-4 w-4" />
                          Disconnect
                        </>
                      )}
                    </Button>
                  </div>
                </div>
              </div>
            )}
          </div>

          <Separator />

          {/* LinkedIn Integration */}
          <div className="space-y-2">
            <Label className="text-sm">LinkedIn API Key</Label>
            <Input
              placeholder="Enter API key"
              type="password"
              className="bg-muted"
              value={settings.linkedin_api_key || ''}
              onChange={(e) => updateSetting('linkedin_api_key', e.target.value)}
            />
          </div>

          <div className="pt-4">
            <Button
              className="gradient-primary text-primary-foreground min-w-[140px] shadow-lg hover:shadow-xl transition-all active:scale-95"
              onClick={handleSave}
              disabled={saving}
            >
              {saving ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Saving...
                </>
              ) : (
                'Save Settings'
              )}
            </Button>
          </div>
        </section>
      </div>
    </div>
  );
};

export default Settings;
