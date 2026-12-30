/**
 * Calls to Collegentic's API server, which runs the AI steps with Claude.
 * The server never stores anything about the student: each call sends
 * exactly what that step needs.
 *
 * In development Vite proxies /api to the local server. In production set
 * VITE_API_URL to the server's address (e.g. https://collegentic.onrender.com).
 */
const BASE = ((import.meta.env.VITE_API_URL as string | undefined) ?? "").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number
  ) {
    super(message);
  }
}

export async function post<T>(path: string, body: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Couldn't reach Collegentic's server. Check your connection and try again.", 0);
  }
  if (!res.ok) {
    const detail = await res.json().catch(() => null);
    throw new ApiError(
      typeof detail?.detail === "string" ? detail.detail : `Server error (${res.status})`,
      res.status
    );
  }
  return res.json() as Promise<T>;
}

export interface Health {
  ok: boolean;
  ai: boolean;
  model: string;
}

let warm: Promise<Health | null> | null = null;

/** Pings the server once per page load. Free hosting puts idle servers to
 * sleep, so waking it early means it's ready by the time a student submits
 * their colleges. */
export function warmUp(): Promise<Health | null> {
  warm ??= fetch(`${BASE}/api/health`)
    .then((r) => (r.ok ? (r.json() as Promise<Health>) : null))
    .catch(() => null);
  return warm;
}
