export interface ApiEnvelope<T> {
  success: boolean;
  data: T;
  message?: string | null;
  error?: { code: string; message: string; details?: unknown };
}

export class ApiClientError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details?: unknown;
  constructor(
    message: string,
    status: number,
    code = "HTTP_ERROR",
    details?: unknown,
  ) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export interface ApiClientOptions {
  baseUrl?: string;
  fetch?: typeof fetch;
}

function trimTrailingSlash(value: string) {
  return value.replace(/\/+$/, "");
}

function configuredBaseUrl() {
  if (typeof window !== "undefined") {
    const { hostname, port } = window.location;
    const isDesktopOrigin = hostname === "127.0.0.1" && !["3000", "3001"].includes(port);
    if (isDesktopOrigin) return "";
  }
  return process.env.NEXT_PUBLIC_API_BASE_URL ?? "";
}

export function createApiClient(options: ApiClientOptions = {}) {
  const baseUrl = trimTrailingSlash(options.baseUrl ?? configuredBaseUrl());
  const fetcher = options.fetch ?? globalThis.fetch;

  async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const headers = new Headers(init.headers);
    headers.set("Accept", "application/json");
    if (init.body !== undefined && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");

    let response: Response;
    try {
      response = await fetcher(`${baseUrl}${path.startsWith("/") ? path : `/${path}`}`, { ...init, headers });
    } catch (error) {
      throw new ApiClientError(error instanceof Error ? error.message : "无法连接到 API 服务", 0, "NETWORK_ERROR", error);
    }

    const body = await response.json().catch(() => null) as ApiEnvelope<T> | null;
    if (!response.ok || body?.success === false) {
      throw new ApiClientError(body?.error?.message ?? `API 请求失败 (${response.status})`, response.status, body?.error?.code, body?.error?.details);
    }
    if (!body || body.success !== true || !("data" in body)) {
      throw new ApiClientError("API 响应格式无效", response.status, "INVALID_RESPONSE");
    }
    return body.data;
  }

  return {
    request,
    get: <T>(path: string) => request<T>(path),
    post: <T>(path: string, data?: unknown) => request<T>(path, { method: "POST", body: data === undefined ? undefined : JSON.stringify(data) }),
    put: <T>(path: string, data: unknown) => request<T>(path, { method: "PUT", body: JSON.stringify(data) }),
    patch: <T>(path: string, data: unknown) => request<T>(path, { method: "PATCH", body: JSON.stringify(data) }),
    delete: <T>(path: string) => request<T>(path, { method: "DELETE" }),
  };
}

export const apiClient = createApiClient();
