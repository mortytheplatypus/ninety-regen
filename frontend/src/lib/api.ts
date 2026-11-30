const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

/** GET /api{path} as `userId`. Throws ApiError carrying the server's `detail` on non-2xx. */
export async function apiGet<T>(path: string, userId: string | null): Promise<T> {
  // shortcut: identifies the user with X-User-Id; switch to a session cookie when real login lands.
  const res = await fetch(`${API_URL}/api${path}`, { headers: userId ? { "X-User-Id": userId } : {} });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new ApiError(res.status, body?.detail ?? res.statusText);
  }
  return res.json();
}
