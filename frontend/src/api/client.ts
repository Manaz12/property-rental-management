import axios from 'axios';

export const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

export const api = axios.create({
  baseURL: API_URL,
  timeout: 25000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('rental_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const config = error.config;
    // Graceful retry for free-tier Render cold starts on network/502/503 errors
    if (
      config &&
      !config._retried &&
      (!error.response || error.response.status === 502 || error.response.status === 503)
    ) {
      config._retried = true;
      await new Promise((r) => setTimeout(r, 2500));
      return api(config);
    }
    if (error.response?.status === 401) {
      localStorage.removeItem('rental_token');
    }
    return Promise.reject(error);
  },
);

export function getErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as
      | { error?: { message?: string }; detail?: string }
      | undefined;
    return data?.error?.message || data?.detail || err.message || 'Request failed';
  }
  if (err instanceof Error) return err.message;
  return 'An unexpected error occurred';
}
