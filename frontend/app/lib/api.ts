// Thin client for the FastAPI backend. Base URL comes from the build env so
// the same code works locally and on Render.
// On Render the value is a bare hostname, so add the scheme when it's missing.
const rawBase = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";
export const API_BASE = (/^https?:\/\//.test(rawBase) ? rawBase : `https://${rawBase}`).replace(/\/$/, "");

export type Script = {
  archetype: string;
  angle: string;
  hook: string;
  body: string;
  cta: string;
  full_script: string;
};

export type BrandContext = {
  product_name?: string;
  one_line_pitch?: string;
  target_audience?: string;
  primary_pain_point?: string;
  key_benefits?: string[];
  tone_of_voice?: string;
  proof_points?: string[];
  call_to_action?: string;
  category?: string;
  brand_primary_color_hex?: string | null;
  delivery_emotion?: string;
};

export type Job = {
  id: string;
  url: string;
  status: string;
  created_at: string;
  brand_context: BrandContext | null;
  scripts: Script[] | null;
  video_url: string | null;
  error: string | null;
};

export type Config = {
  video_enabled: boolean;
  video_paused_message: string | null;
  runs_remaining: number;
};

export type ExampleSummary = {
  slug: string;
  name: string;
  url: string;
  category: string;
  pitch: string;
  color: string | null;
  has_video?: boolean;
};

export type ExampleVideo = {
  src: string;
  script_index: number;
};

export type Example = {
  slug: string;
  url: string;
  brand_context: BrandContext;
  scripts: Script[];
  video?: ExampleVideo;
};

export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    });
  } catch {
    throw new ApiError("Can't reach the server right now. It may be waking up. Try again in a moment.", 0);
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = typeof data.detail === "string" ? data.detail : "Something went wrong. Please try again.";
    throw new ApiError(detail, res.status);
  }
  return data as T;
}

export const api = {
  health: () => request<{ ok: boolean }>("/api/health"),
  config: () => request<Config>("/api/config"),
  createJob: (url: string) =>
    request<{ job_id: string; url: string }>("/api/jobs", { method: "POST", body: JSON.stringify({ url }) }),
  getJob: (id: string) => request<Job>(`/api/jobs/${id}`),
  createVideo: (id: string, scriptIndex: number) =>
    request<{ status: string }>(`/api/jobs/${id}/video`, {
      method: "POST",
      body: JSON.stringify({ script_index: scriptIndex }),
    }),
};

// Examples are static files bundled with the site: free to view, and they
// load even while the API is asleep.
export async function loadExamples(): Promise<ExampleSummary[]> {
  const res = await fetch("/examples/index.json");
  if (!res.ok) throw new Error("Couldn't load examples");
  return res.json();
}

export async function loadExample(slug: string): Promise<Example> {
  const res = await fetch(`/examples/${slug}.json`);
  if (!res.ok) throw new Error("Couldn't load example");
  return res.json();
}

export function shortCategory(category?: string): string {
  if (!category) return "";
  return category.split(/\s[—–-]\s|\/|\(|,/)[0].trim();
}

// Model output sometimes appends domains, e.g. "Snitch (snitch.com / snitch.co.in)".
export function displayName(name: string | undefined, url: string): string {
  const clean = (name ?? "").replace(/\s*\([^)]*\)\s*$/, "").trim();
  return clean || hostOf(url);
}

export function hostOf(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

// White or ink text on a brand-colour swatch, whichever reads better.
export function textOn(hex?: string | null): string {
  const m = hex?.match(/^#?([0-9a-f]{6})$/i);
  if (!m) return "#ffffff";
  const n = parseInt(m[1], 16);
  const [r, g, b] = [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  return 0.299 * r + 0.587 * g + 0.114 * b > 170 ? "#141414" : "#ffffff";
}
