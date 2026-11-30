export const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request(
  method: string,
  path: string,
  body?: unknown,
): Promise<Response> {
  const res = await fetch(`${API_URL}/api${path}`, {
    method,
    credentials: "include", // sends the HttpOnly session cookie set by POST /api/auth/login
    headers:
      body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    // FastAPI validation errors put a list in `detail`; show its first message.
    const detail = Array.isArray(data?.detail)
      ? data.detail[0]?.msg
      : data?.detail;
    const message: string = detail ?? res.statusText;
    // The server's messages are lowercase ("wrong email or password"); show them as sentences.
    throw new ApiError(
      res.status,
      message.charAt(0).toUpperCase() + message.slice(1),
    );
  }
  return res;
}

/** GET /api{path} as the signed-in user. Throws ApiError carrying the server's `detail` on non-2xx. */
export async function apiGet<T>(path: string): Promise<T> {
  return (await request("GET", path)).json();
}

/** PUT/POST/PATCH/DELETE /api{path} as the signed-in user. Returns the parsed body, or undefined for 204. */
export async function apiSend<T = void>(
  method: "PUT" | "POST" | "PATCH" | "DELETE",
  path: string,
  body?: unknown,
): Promise<T> {
  const res = await request(method, path, body);
  return res.status === 204 ? (undefined as T) : res.json();
}
