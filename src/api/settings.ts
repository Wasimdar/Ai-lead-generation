import axios from 'axios';

const API_BASE = 'http://localhost:8000';

export interface UserSettings {
    only_verified_sources: boolean;
    show_confidence_indicators: boolean;
    respect_rate_limits: boolean;
    notify_high_priority_leads: boolean;
    notify_email_replies: boolean;
    weekly_discovery_digest: boolean;
    crm_type: string | null;
    crm_api_key: string | null;
    crm_connected: boolean;
    linkedin_api_key: string | null;
    id?: number;
    updated_at?: string;
}

export interface CRMVerifyRequest {
    crm_type: string;
    api_key: string;
}

export interface CRMVerifyResponse {
    success: boolean;
    message: string;
    settings: UserSettings;
}

export async function fetchUserSettings(): Promise<UserSettings> {
    console.log('[SettingsAPI] Fetching settings from:', `${API_BASE}/api/settings`);
    const res = await axios.get<UserSettings>(`${API_BASE}/api/settings`);
    return res.data;
}

export async function updateUserSettings(payload: Partial<UserSettings>): Promise<UserSettings> {
    console.log('[SettingsAPI] Updating settings at:', `${API_BASE}/api/settings`, payload);
    const res = await axios.post<UserSettings>(`${API_BASE}/api/settings`, payload);
    return res.data;
}

export async function verifyCRM(request: CRMVerifyRequest): Promise<CRMVerifyResponse> {
    console.log('[SettingsAPI] Verifying CRM at:', `${API_BASE}/api/settings/crm/verify`, request);
    const res = await axios.post<CRMVerifyResponse>(`${API_BASE}/api/settings/crm/verify`, request);
    return res.data;
}

export async function disconnectCRM(): Promise<CRMVerifyResponse> {
    console.log('[SettingsAPI] Disconnecting CRM at:', `${API_BASE}/api/settings/crm/disconnect`);
    const res = await axios.post<CRMVerifyResponse>(`${API_BASE}/api/settings/crm/disconnect`);
    return res.data;
}
