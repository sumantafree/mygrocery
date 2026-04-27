const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const TOKEN_KEY = "grocery_ai_token";

export const tokenStore = {
  get: () =>
    typeof window === "undefined" ? null : window.localStorage.getItem(TOKEN_KEY),
  set: (t: string) => window.localStorage.setItem(TOKEN_KEY, t),
  clear: () => window.localStorage.removeItem(TOKEN_KEY),
};

async function request<T>(
  path: string,
  options: RequestInit = {},
  expectJson = true,
): Promise<T> {
  const token = tokenStore.get();
  const headers: Record<string, string> = {
    Accept: "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (
    !(options.body instanceof FormData) &&
    !headers["Content-Type"] &&
    options.body
  ) {
    headers["Content-Type"] = "application/json";
  }
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API_URL}${path}`, { ...options, headers });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(body || `${res.status} ${res.statusText}`);
  }
  return expectJson ? ((await res.json()) as T) : ((await res.text()) as unknown as T);
}

export const api = {
  register: (data: {
    email: string;
    password: string;
    full_name?: string;
    phone?: string;
  }) =>
    request<{ access_token: string; user: any }>("/auth/register", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  login: async (email: string, password: string) => {
    const form = new URLSearchParams();
    form.append("username", email);
    form.append("password", password);
    return request<{ access_token: string; user: any }>("/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: form.toString(),
    });
  },

  me: () => request<any>("/auth/me"),

  upload: (file: File, source: string) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("source", source);
    return request<{
      saved_filename: string;
      source: string;
      rows_ingested: number;
    }>("/upload", { method: "POST", body: fd });
  },

  parse: () =>
    request<{ products_normalized: number; aliases_added: number }>(
      "/parse",
      { method: "POST" },
    ),

  products: () => request<any[]>("/products"),

  predict: (month?: string) =>
    request<any[]>("/predict", {
      method: "POST",
      body: JSON.stringify(month ? { month } : {}),
    }),

  findDeals: (canonical_names?: string[], platforms?: string[]) =>
    request<any[]>("/find-deals", {
      method: "POST",
      body: JSON.stringify({ canonical_names, platforms }),
    }),

  sendWhatsapp: (
    to_number?: string,
    only_best_price = true,
    canonical_names?: string[],
  ) =>
    request<{ sent: boolean; message_sid?: string; body_preview: string }>(
      "/send-whatsapp",
      {
        method: "POST",
        body: JSON.stringify({ to_number, only_best_price, canonical_names }),
      },
    ),
};
