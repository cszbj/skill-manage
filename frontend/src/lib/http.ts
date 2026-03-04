export class HttpError extends Error {
  status: number;
  body: any;
  constructor(message: string, status: number, body: any) {
    super(message);
    this.name = "HttpError";
    this.status = status;
    this.body = body;
  }
}

async function readBodySafe(res: Response): Promise<any> {
  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      return await res.json();
    } catch {
      return null;
    }
  }
  try {
    return await res.text();
  } catch {
    return null;
  }
}

export async function httpJson<T>(
  url: string,
  opts: RequestInit & { timeoutMs?: number } = {}
): Promise<T> {
  const { timeoutMs, ...init } = opts;
  const controller = new AbortController();
  const t = timeoutMs ? window.setTimeout(() => controller.abort(), timeoutMs) : undefined;
  try {
    const res = await fetch(url, {
      ...init,
      headers: {
        "content-type": "application/json",
        ...(init.headers || {})
      },
      signal: controller.signal
    });
    const body = await readBodySafe(res);
    if (!res.ok) {
      const detail =
        body && typeof body === "object" && "detail" in body ? (body as any).detail : body;
      throw new HttpError(`HTTP ${res.status}: ${detail ?? res.statusText}`, res.status, body);
    }
    return body as T;
  } finally {
    if (t) window.clearTimeout(t);
  }
}

