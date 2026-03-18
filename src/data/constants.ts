/**
 * Application constants for industries, geographies, company sizes, and service types.
 * These are used for filtering and dropdown options throughout the application.
 */

export const industries = [
  'BFSI',
  'Retail',
  'Manufacturing',
  'Healthcare',
  'SaaS',
  'Logistics',
  'Education',
  'Energy',
] as const;

export const geographies = [
  'North America',
  'United States',
  'Canada',
  'Europe',
  'United Kingdom',
  'Germany',
  'France',
  'Asia Pacific',
  'India',
  'Singapore',
  'Australia',
] as const;

export const companySizes = ['Startup', 'SMB', 'Mid-Market', 'Enterprise'] as const;

export const serviceTypes = ['AI Consulting', 'Development', 'Automation', 'Analytics'] as const;

/** Intent signal filter for discovery (preferred signal strength) */
export const intentSignals = ['Any', 'Good', 'Limited', 'Research'] as const;
export type IntentSignal = (typeof intentSignals)[number];
