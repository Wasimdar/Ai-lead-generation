import { useState } from 'react';
import { cn } from '@/lib/utils';

/**
 * Extracts the bare domain from a website URL for logo APIs.
 * e.g. "https://www.hcahealthcare.in/path" -> "hcahealthcare.in"
 */
export function domainFromWebsite(website: string | null | undefined): string | null {
  if (!website || typeof website !== 'string') return null;
  const trimmed = website.trim();
  if (!trimmed) return null;
  try {
    let url = trimmed;
    if (!/^https?:\/\//i.test(url)) url = `https://${url}`;
    const host = new URL(url).hostname;
    return host ? host.replace(/^www\./, '') : null;
  } catch {
    return null;
  }
}

/** Clearbit Logo API: returns company logo for a domain. 404 if not found. */
export function clearbitLogoUrl(domain: string): string {
  return `https://logo.clearbit.com/${domain}`;
}

/** Google favicon as fallback when Clearbit has no logo (e.g. gehealthcare.in). */
export function googleFaviconUrl(domain: string, size: number = 128): string {
  return `https://www.google.com/s2/favicons?domain=${domain}&sz=${size}`;
}

interface CompanyLogoProps {
  companyName: string;
  website?: string | null;
  className?: string;
  size?: 'xs' | 'sm' | 'md' | 'lg';
}

const sizeClasses = {
  xs: 'w-9 h-9 text-xs',
  sm: 'w-10 h-10 text-sm',
  md: 'w-12 h-12 text-lg',
  lg: 'w-14 h-14 text-xl',
};

type LogoSource = 'clearbit' | 'favicon' | 'fallback';

export function CompanyLogo({ companyName, website, className, size = 'md' }: CompanyLogoProps) {
  const [source, setSource] = useState<LogoSource>('clearbit');
  const domain = domainFromWebsite(website);
  const initial = companyName ? companyName.charAt(0).toUpperCase() : '?';

  const logoSrc =
    domain && source !== 'fallback'
      ? source === 'clearbit'
        ? clearbitLogoUrl(domain)
        : googleFaviconUrl(domain, 128)
      : null;

  const handleLogoError = () => {
    if (source === 'clearbit') setSource('favicon');
    else setSource('fallback');
  };

  return (
    <div
      className={cn(
        'rounded-xl flex items-center justify-center font-bold text-white flex-shrink-0 overflow-hidden bg-gradient-to-br from-[#FF9800] to-[#1976D2]',
        sizeClasses[size],
        className
      )}
    >
      {logoSrc ? (
        <img
          src={logoSrc}
          alt=""
          className="w-full h-full object-cover"
          onError={handleLogoError}
        />
      ) : (
        <span>{initial}</span>
      )}
    </div>
  );
}
