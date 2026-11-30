// Se configura en frontend/.env (ver .env.example)
export const API_BASE_URL: string = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api/v1";

interface RequestOptions extends RequestInit {
  body?: any;
}

export const api = {
  getToken: (): string | null => {
    return localStorage.getItem("fittrack_token");
  },
  
  setToken: (token: string | null) => {
    if (token) {
      localStorage.setItem("fittrack_token", token);
    } else {
      localStorage.removeItem("fittrack_token");
    }
  },

  request: async <T>(endpoint: string, options: RequestOptions = {}): Promise<T> => {
    const token = api.getToken();
    
    const headers: Record<string, string> = {
      ...((options.headers as Record<string, string>) || {}),
    };

    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    // Si no es un FormData y hay body, lo convertimos a JSON
    let body = options.body;
    if (body && !(body instanceof FormData)) {
      headers["Content-Type"] = "application/json";
      body = JSON.stringify(body);
    }

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      headers,
      body,
    });

    if (response.status === 401) {
      api.setToken(null);
      // Sesión caducada o inválida: volver a la pantalla de login
      if (!endpoint.startsWith("/auth/")) {
        window.location.reload();
      }
      throw new Error("Sesión caducada. Vuelve a iniciar sesión.");
    }

    if (response.status === 204) {
      return null as any;
    }

    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      // FastAPI devuelve `detail` como texto o como lista de errores de validación
      const detail = Array.isArray(data.detail)
        ? data.detail.map((d: { msg?: string }) => d.msg).filter(Boolean).join(". ")
        : data.detail;
      throw new Error(detail || "Error en la petición");
    }

    return data as T;
  },

  get: <T>(endpoint: string, options: RequestOptions = {}): Promise<T> => {
    return api.request<T>(endpoint, { ...options, method: "GET" });
  },

  post: <T>(endpoint: string, body?: any, options: RequestOptions = {}): Promise<T> => {
    return api.request<T>(endpoint, { ...options, method: "POST", body });
  },

  delete: <T>(endpoint: string, options: RequestOptions = {}): Promise<T> => {
    return api.request<T>(endpoint, { ...options, method: "DELETE" });
  },
};
