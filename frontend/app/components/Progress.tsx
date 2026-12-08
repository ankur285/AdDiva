"use client";

import { useEffect, useState } from "react";
import { hostOf, Job } from "../lib/api";

const TEXT_STEPS = [
  { key: "scraping", label: "Reading the website" },
  { key: "extracting_brand", label: "Writing the brand brief" },
  { key: "generating_scripts", label: "Drafting 3 scripts" },
];

const VIDEO_STEPS = [
  { at: 0, label: "Matching a creator to the brand" },
  { at: 15, label: "Adding voiceover" },
  { at: 35, label: "Adding captions" },
  { at: 55, label: "Rendering the video" },
];

// Seconds since this screen mounted. The parent re-keys it when the job moves
// from the text phase to the video phase, so each phase gets its own timer.
function useElapsed() {
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    const start = Date.now();
    const t = setInterval(() => setElapsed(Math.floor((Date.now() - start) / 1000)), 1000);
    return () => clearInterval(t);
  }, []);
  return elapsed;
}

export function Progress({ job }: { job: Job }) {
  const elapsed = useElapsed();
  const isVideo = job.status === "generating_video";
  // "queued" counts as the first step being in flight.
  const current = Math.max(0, TEXT_STEPS.findIndex((s) => s.key === job.status));

  return (
    <section className="max-w-lg mx-auto px-5 sm:px-6 pt-20 pb-32">
      <p className="text-sm font-semibold text-[var(--text-muted)] mb-2 truncate">{hostOf(job.url)}</p>
      <h2 className="text-3xl font-extrabold tracking-tight mb-10">
        {isVideo ? "Your video is rendering." : "Your ads are taking shape."}
      </h2>

      <ol className="card p-2" aria-live="polite">
        {isVideo
          ? VIDEO_STEPS.map((s, i) => {
              const next = VIDEO_STEPS[i + 1];
              const state = next && elapsed >= next.at ? "done" : elapsed >= s.at ? "active" : "todo";
              return <Step key={s.label} label={s.label} state={state} />;
            })
          : TEXT_STEPS.map((s, i) => (
              <Step key={s.key} label={s.label} state={i < current ? "done" : i === current ? "active" : "todo"} />
            ))}
      </ol>

      <p className="text-sm text-[var(--text-muted)] mt-6 text-center">
        {elapsed}s elapsed · usually {isVideo ? "2–4 minutes" : "40–90 seconds"}
      </p>
    </section>
  );
}

function Step({ label, state }: { label: string; state: "done" | "active" | "todo" }) {
  return (
    <li className="flex items-center gap-4 px-4 py-4">
      <span
        className={`h-7 w-7 rounded-full grid place-items-center text-xs font-bold shrink-0 ${
          state === "done"
            ? "bg-[var(--text)] text-[var(--bg)]"
            : state === "active"
              ? "border-2 border-[var(--accent)] spinner"
              : "border-2 border-[var(--border-strong)]"
        }`}
      >
        {state === "done" ? "✓" : ""}
      </span>
      <span className={`font-semibold ${state === "todo" ? "text-[var(--text-muted)]" : ""}`}>{label}</span>
      {state === "active" && <span className="sr-only">in progress</span>}
    </li>
  );
}
