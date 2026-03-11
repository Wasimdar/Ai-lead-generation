import { apiClient } from './client';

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
    const res = await apiClient.get<UserSettings>('/api/settings');
    return res.data;
}

export async function updateUserSettings(payload: Partial<UserSettings>): Promise<UserSettings> {
    const res = await apiClient.post<UserSettings>('/api/settings', payload);
    return res.data;
}

export async function verifyCRM(request: CRMVerifyRequest): Promise<CRMVerifyResponse> {
    const res = await apiClient.post<CRMVerifyResponse>('/api/settings/crm/verify', request);
    return res.data;
}

export async function disconnectCRM(): Promise<CRMVerifyResponse> {
    const res = await apiClient.post<CRMVerifyResponse>('/api/settings/crm/disconnect');
    return res.data;
}
