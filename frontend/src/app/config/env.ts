const DEFAULT_API_BASE_URL = 'http://localhost:8000';

export const env = {
  apiBaseUrl: import.meta.env.VITE_API_BASE_URL?.trim() || DEFAULT_API_BASE_URL,
};
