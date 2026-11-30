export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request(method: string, path: string, userId: string | null, body?: unknown): Promise<Response> {
  const headers: Record<string, string> = {};
  if (userId) headers["X-User-Id"] = userId;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const res = await fetch(`${API_URL}/api${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    // FastAPI validation errors put a list in `detail`; show its first message.
    const detail = Array.isArray(data?.detail) ? data.detail[0]?.msg : data?.detail;
    throw new ApiError(res.status, detail ?? res.statusText);
  }
  return res;
}

/** GET /api{path} as `userId`. Throws ApiError carrying the server's `detail` on non-2xx. */
export async function apiGet<T>(path: string, userId: string | null): Promise<T> {
  return (await request("GET", path, userId)).json();
}

/** PUT/POST/PATCH/DELETE /api{path} as `userId`, for endpoints that answer 204. */
export async function apiSend(method: "PUT" | "POST" | "PATCH" | "DELETE", path: string, userId: string | null, body?: unknown) {
  await request(method, path, userId, body);
}
