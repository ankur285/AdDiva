"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError, Config, Example, Job, loadExample } from "./lib/api";
import { Header, Footer } from "./components/Chrome";
import { Landing } from "./components/Landing";
import { Progress } from "./components/Progress";
import { Results } from "./components/Results";

const IN_PROGRESS = ["queued", "scraping", "extracting_brand", "generating_scripts", "generating_video"];
const POLL_MS = 2500;

// What the results screen is showing: a bundled example, or a live job.
type Shown = { kind: "example"; example: Example } | { kind: "live"; job: Job };

export default function Home() {
  const [config, setConfig] = useState<Config | null>(null);
  const [apiAwake, setApiAwake] = useState<boolean | null>(null);
  const [job, setJob] = useState<Job | null>(null);
  const [shown, setShown] = useState<Shown | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [chosenIndex, setChosenIndex] = useState(0);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Render's free tier sleeps the API when idle. Ping it on load so it is
  // warm by the time someone pastes a URL, and say so if it's slow.
  useEffect(() => {
    let cancelled = false;
    const slow = setTimeout(() => !cancelled && setApiAwake((v) => (v === null ? false : v)), 2500);
    api
      .config()
      .then((c) => {
        if (cancelled) return;
        setConfig(c);
        setApiAwake(true);
      })
      .catch(() => !cancelled && setApiAwake(false));
    return () => {
      cancelled = true;
      clearTimeout(slow);
    };
  }, []);

  const inProgress = job ? IN_PROGRESS.includes(job.status) : false;

  useEffect(() => {
    if (!job || !inProgress) return;
    pollRef.current = setInterval(async () => {
      try {
        const next = await api.getJob(job.id);
        setJob(next);
        if (next.status === "ready_for_video" || next.status === "video_ready") {
          setShown({ kind: "live", job: next });
        } else if (next.status === "error" && next.scripts) {
          // The video step failed, but the scripts are fine: keep them on screen,
          // show why below them, and re-read config in case video got switched off.
          setShown({ kind: "live", job: next });
          setFormError(next.error);
          api.config().then(setConfig).catch(() => {});
        }
      } catch (e) {
        if (e instanceof ApiError && e.status === 404) {
          setJob({ ...job, status: "error", error: e.message });
        }
        // Other errors (network blips) just retry on the next tick.
      }
    }, POLL_MS);
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, [job?.id, job?.status, inProgress]); // eslint-disable-line react-hooks/exhaustive-deps

  async function handleSubmit(url: string) {
    setSubmitting(true);
    setFormError(null);
    try {
      const { job_id, url: normalized } = await api.createJob(url);
      setApiAwake(true);
      setShown(null);
      setJob({
        id: job_id,
        url: normalized,
        status: "queued",
        created_at: new Date().toISOString(),
        brand_context: null,
        scripts: null,
        video_url: null,
        error: null,
      });
      setConfig((c) => (c ? { ...c, runs_remaining: Math.max(0, c.runs_remaining - 1) } : c));
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (e) {
      setFormError(e instanceof Error ? e.message : "Something went wrong.");
    } finally {
      setSubmitting(false);
    }
  }

  const openExample = useCallback(async (slug: string) => {
    try {
      const example = await loadExample(slug);
      setJob(null);
      setShown({ kind: "example", example });
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch {
      setFormError("Couldn't open that example. Please refresh and try again.");
    }
  }, []);

  async function handleGenerateVideo(index: number) {
    if (!job) return;
    setChosenIndex(index);
    try {
      await api.createVideo(job.id, index);
      setShown(null);
      setJob({ ...job, status: "generating_video" });
    } catch (e) {
      setFormError(e instanceof Error ? e.message : "Couldn't start the video.");
    }
  }

  function reset(section?: string) {
    setJob(null);
    setShown(null);
    setFormError(null);
    setChosenIndex(0);
    // Wait a frame so the landing page is rendered before scrolling to a section.
    requestAnimationFrame(() => {
      const el = section ? document.getElementById(section) : null;
      if (el) el.scrollIntoView({ behavior: "smooth" });
      else window.scrollTo({ top: 0, behavior: "smooth" });
    });
  }

  let body;
  if (job && inProgress) {
    body = <Progress key={job.status === "generating_video" ? "video" : "text"} job={job} />;
  } else if (job && job.status === "error" && !job.scripts) {
    body = <ErrorState message={job.error} onReset={() => reset()} />;
  } else if (shown) {
    body = (
      <Results
        source={shown.kind}
        url={shown.kind === "example" ? shown.example.url : shown.job.url}
        brand={shown.kind === "example" ? shown.example.brand_context : shown.job.brand_context!}
        scripts={shown.kind === "example" ? shown.example.scripts : shown.job.scripts ?? []}
        videoUrl={shown.kind === "live" ? job?.video_url ?? null : shown.example.video?.src ?? null}
        videoScriptIndex={shown.kind === "live" ? chosenIndex : shown.example.video?.script_index ?? 0}
        config={config}
        actionError={formError}
        onGenerateVideo={shown.kind === "live" ? handleGenerateVideo : undefined}
        onReset={() => reset()}
      />
    );
  } else {
    body = (
      <Landing
        onSubmit={handleSubmit}
        onOpenExample={openExample}
        submitting={submitting}
        error={formError}
        config={config}
        apiAwake={apiAwake}
      />
    );
  }

  return (
    <div className="min-h-screen flex flex-col">
      <Header onNav={reset} />
      <main className="flex-1">{body}</main>
      <Footer />
    </div>
  );
}

function ErrorState({ message, onReset }: { message: string | null; onReset: () => void }) {
  return (
    <section className="max-w-xl mx-auto px-6 pt-28 pb-32 text-center">
      <div className="mx-auto mb-6 h-12 w-12 rounded-full bg-[var(--accent-tint)] text-[var(--accent)] grid place-items-center text-2xl font-bold">
        !
      </div>
      <h2 className="text-2xl font-extrabold tracking-tight mb-3">That one didn&apos;t work</h2>
      <p className="text-[var(--text-muted)] mb-8 leading-relaxed">{message}</p>
      <button onClick={onReset} className="btn-primary">
        Back to start
      </button>
    </section>
  );
}
