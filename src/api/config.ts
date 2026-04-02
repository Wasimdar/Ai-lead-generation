/**
 * Centralized API configuration.
 * Uses VITE_API_URL for production builds, falls back to localhost for dev.
 */
export const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';
