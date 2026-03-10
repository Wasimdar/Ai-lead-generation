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
  'United States',
  'Canada',
  'United Kingdom',
  'Germany',
  'France',
  'India',
  'Singapore',
  'Australia',
] as const;

export const companySizes = ['Startup', 'SMB', 'Mid-Market', 'Enterprise'] as const;

export const serviceTypes = ['AI Consulting', 'Development', 'Automation', 'Analytics'] as const;
