import axios, { AxiosError } from 'axios';
import { API_BASE } from './config';

/**
 * Centralized axios instance with base URL and error handling.
 * Use this for all API calls instead of raw axios.
 */
export const apiClient = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

/**
 * Normalize API errors into a user-friendly string.
 */
export function getApiErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    const axiosError = error as AxiosError<{ detail?: unknown }>;
    const detail = axiosError.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (detail !== undefined) return JSON.stringify(detail);
    return axiosError.message || fallback;
  }
  if (error instanceof Error) return error.message;
  return fallback;
}

/**
 * Response interceptor - can add global handling (e.g. 401 redirect).
 */
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    // Log in dev; could add toast/notification here
    if (import.meta.env.DEV && error.response?.status >= 400) {
      console.warn('[API]', error.response?.status, error.response?.data);
    }
    return Promise.reject(error);
  },
);
