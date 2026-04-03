import axios, {
  AxiosInstance,
  AxiosRequestConfig,
  InternalAxiosRequestConfig,
  AxiosResponse,
} from 'axios';

const BASE_URL = '/api/v1';

export const TOKEN_KEY = 'rn_access_token';
export const REFRESH_KEY = 'rn_refresh_token';

export class ApiClient {
  private static _instance: ApiClient | null = null;
  private readonly http: AxiosInstance;
  private isRefreshing = false;
  private refreshCallbacks: Array<(token: string | null) => void> = [];

  private constructor() {
    this.http = axios.create({
      baseURL: BASE_URL,
      headers: { 'Content-Type': 'application/json' },
    });

    this.http.interceptors.request.use(
      (config: InternalAxiosRequestConfig) => {
        const token = ApiClient.getAccessToken();
        if (token) {
          config.headers = config.headers ?? {};
          config.headers['Authorization'] = `Bearer ${token}`;
        }
        return config;
      },
      (err) => Promise.reject(err),
    );

    this.http.interceptors.response.use(
      (res: AxiosResponse) => res,
      async (error) => {
        const original = error.config as AxiosRequestConfig & { _retry?: boolean };
        // Don't intercept 401s from auth endpoints — propagate directly to caller
        const isAuthEndpoint = (original.url ?? '').includes('/auth/');
        if (error.response?.status === 401 && !original._retry && !isAuthEndpoint) {
          original._retry = true;

          if (this.isRefreshing) {
            return new Promise((resolve, reject) => {
              this.refreshCallbacks.push((token) => {
                if (!token) { reject(error); return; }
                if (original.headers) {
                  (original.headers as Record<string, string>)['Authorization'] = `Bearer ${token}`;
                }
                resolve(this.http(original));
              });
            });
          }

          this.isRefreshing = true;
          const refreshToken = ApiClient.getRefreshToken();

          if (!refreshToken) {
            this.clearAndRedirect();
            return Promise.reject(error);
          }

          try {
            const { data } = await axios.post(`${BASE_URL}/auth/refresh`, {
              refresh_token: refreshToken,
            });
            ApiClient.setTokens(data.access_token, data.refresh_token);
            this.refreshCallbacks.forEach((cb) => cb(data.access_token));
            this.refreshCallbacks = [];
            if (original.headers) {
              (original.headers as Record<string, string>)['Authorization'] = `Bearer ${data.access_token}`;
            }
            return this.http(original);
          } catch {
            this.refreshCallbacks.forEach((cb) => cb(null));
            this.refreshCallbacks = [];
            this.clearAndRedirect();
            return Promise.reject(error);
          } finally {
            this.isRefreshing = false;
          }
        }
        return Promise.reject(error);
      },
    );
  }

  static getInstance(): ApiClient {
    if (!ApiClient._instance) {
      ApiClient._instance = new ApiClient();
    }
    return ApiClient._instance;
  }

  private clearAndRedirect(): void {
    ApiClient.clearTokens();
    // Avoid full reload if already on /login
    if (!window.location.pathname.startsWith('/login')) {
      window.location.href = '/login';
    }
  }

  async get<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
    const res: AxiosResponse<T> = await this.http.get(url, config);
    return res.data;
  }

  async post<T>(url: string, body?: unknown, config?: AxiosRequestConfig): Promise<T> {
    const res: AxiosResponse<T> = await this.http.post(url, body, config);
    return res.data;
  }

  async put<T>(url: string, body?: unknown, config?: AxiosRequestConfig): Promise<T> {
    const res: AxiosResponse<T> = await this.http.put(url, body, config);
    return res.data;
  }

  async patch<T>(url: string, body?: unknown, config?: AxiosRequestConfig): Promise<T> {
    const res: AxiosResponse<T> = await this.http.patch(url, body, config);
    return res.data;
  }

  async delete<T = void>(url: string, config?: AxiosRequestConfig): Promise<T> {
    const res: AxiosResponse<T> = await this.http.delete(url, config);
    return res.data;
  }

  // Token management (static helpers for outside use)
  static setTokens(access: string, refresh: string): void {
    localStorage.setItem(TOKEN_KEY, access);
    localStorage.setItem(REFRESH_KEY, refresh);
  }

  static clearTokens(): void {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(REFRESH_KEY);
  }

  static getAccessToken(): string | null {
    return localStorage.getItem(TOKEN_KEY);
  }

  static getRefreshToken(): string | null {
    return localStorage.getItem(REFRESH_KEY);
  }

  static isAuthenticated(): boolean {
    return !!ApiClient.getAccessToken();
  }
}

export const apiClient = ApiClient.getInstance();
