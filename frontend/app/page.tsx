"use client";

import { useState, useEffect, useRef } from "react";

const API_BASE = "http://localhost:8000";

type ScriptT = {
  archetype: string;
  angle: string;
  full_script: string;
  cta: string;
};

type Job = {
  id: string;
  url: string;
  status: string;
  created_at: string;
  brand_context: any;
  scripts: ScriptT[] | null;
  video_url: string | null;
  error: string | null;
};

const IN_PROGRESS = ["queued", "scraping", "extracting_brand", "generating_scripts", "generating_video"];

const FLAVOR_MESSAGES = [
  "Finding the most natural way to introduce the product…",
  "Building the opening hook…",
  "Creating product shots…",
  "Matching the creator to the brand…",
  "Adding captions and pacing…",
];

const FLOATING_CARDS = [
  {
    style: { top: "4%", left: "-4%" },
    rot: -8,
    delay: "0s",
    img: "https://files2.heygen.ai/talking_photo/925202cc941842928c8506a43b704a09/f70efbcfaec8434badebfaec07a8f1f8.WEBP?Expires=1787382704&Signature=DJmEqHM7RPUzbCYpyFmFVJz4PSJgseKdse3LG8Bjje11P07fzC1t5Pfv4scmqE3Sp6CUvOBngGqEZrzqFKbwWMUYx7qULoIZhX9749KXfGiZGiHkb0DQc7v-7LWTfda7DzqO7ul1daerdPpOGBjNG7y2TwAmIsH2Y06Kp5GVbzs2ZHIiJP2vl8qelv-YtzNyRwHy22YosRCuE18yA7SvSxBamoYP3mkOWBc5-thxL1rinWdf9kcPKU3cFThJJ492tV5MmW3pVfcWUxsm-NLcyTgDzlwhY34vSV3zslLJlPYkzJozBMHFpNRDh72Rhp2T2x5ltaCzvMsepAhBXOxRTQ__&Key-Pair-Id=K38HBHX5LX3X2H",
  },
  {
    style: { top: "58%", left: "-6%" },
    rot: 6,
    delay: "1.2s",
    img: "https://files2.heygen.ai/talking_photo/c787a6ec712647ea8f07afa4c55b9184/5a5c92fb20cb440d95ff57183a263d51.WEBP?Expires=1787383152&Signature=mDBLawtbrcar1uh6-MHTGu4xMQod4bPGyKlb-M6F4Zf3B7uliML1rDNvNN4g2nreZlDlYxIWgmNSqqbC28rwMNC9WCzHdGKJuXNiqCAX214dm7EoIqI7GfBwkQtZYV~MPYR9aeO7P0RwmYF48kipb5URSX5eNOfwlU65EuY1HdFVB1rirjt8w-Bj9XSOf8gyynjmEBHfOkxU-~ji7zLvKT7v6Pz2Jp9Wc0gk3PIg2HBCg7xH2JT4jI5ikWxpnyHBi9W2xRWzMCj4hB4-dtpKlix3yzFGovhWe9Lsdv4ieHRkgCfqlQ7pvh1Hl6uDKfrzOiRmsaKcdyute7dLLP75zA__&Key-Pair-Id=K38HBHX5LX3X2H",
  },
  {
    style: { top: "6%", right: "-4%" },
    rot: 7,
    delay: "0.6s",
    img: "https://files2.heygen.ai/talking_photo/718dce8f6f4946479ee5388462714179/b75e74ac43a248dea4f83d1b7e54e22a.WEBP?Expires=1787383582&Signature=Z5RUXj8bvmSyni2-s832XG0XR~X~V8aty~MyS700IWbF6Ob8d4Ez6aMobEaZgTs6R7MpogOcgtjF~ZmZlmQEuYXd0J~uwZzQqyN6YapiySA1Ia1L~CcGz2sLvn6JDcQzsTw1O53t6D27oYo1eT-BnTElFaEGNqCdCR8byM~iEETD5QlxRX5dGKJP~VrHcSEFyB3CLlIDbKrJPC3RCvM1R-3svFzTW1oQUcIZs4SJ7sTsiUrwtRsqHVaPuS0yJgY6j0Yh2xukPhRSRzdUxyjkbFLnBN9cHcOaCffN0JH262FQrBDSH0YwktQvV7lX6oCoHAWWzIo2fkMYsPIyat3ayQ__&Key-Pair-Id=K38HBHX5LX3X2H",
  },
  {
    style: { top: "56%", right: "-6%" },
    rot: -6,
    delay: "1.8s",
    img: "https://resource2.heygen.ai/public-avatars/Zofia/paos/angles/livingroom27_p3_a3.jpg",
  },
];

function getCurrentStepLabel(job: Job, elapsed: number): string {
  if (!job.brand_context) return "Analyzing your website…";
  if (!job.scripts) return "Identifying audience and key benefits…";
  if (job.status === "generating_video") {
    if (elapsed < 8) return "Finalizing your script…";
    if (elapsed < 20) return "Creating scenes…";
    if (elapsed < 35) return "Adding voiceover…";
    if (elapsed < 50) return "Adding captions…";
    return "Rendering your video…";
  }
  return "Putting it together…";
}

export default function Home() {
  const [url, setUrl] = useState("");
  const [job, setJob] = useState<Job | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [limitMessage, setLimitMessage] = useState<string | null>(null);
  const [chosenIndex, setChosenIndex] = useState<number>(0);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const tickRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const inProgress = job ? IN_PROGRESS.includes(job.status) : false;

  useEffect(() => {
    if (!job || !inProgress) {
      if (pollRef.current) clearInterval(pollRef.current);
      return;
    }
    pollRef.current = setInterval(async () => {
      const res = await fetch(`${API_BASE}/api/jobs/${job.id}`);
      setJob(await res.json());
    }, 3000);
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, [job?.id, job?.status]);

  useEffect(() => {
    if (!job || !inProgress) {
      if (tickRef.current) clearInterval(tickRef.current);
      return;
    }
    const start = new Date(job.created_at).getTime();
    tickRef.current = setInterval(() => {
      setElapsed((Date.now() - start) / 1000);
    }, 1000);
    return () => {
      if (tickRef.current) clearInterval(tickRef.current);
    };
  }, [job?.id, inProgress]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setLimitMessage(null);
    try {
      const res = await fetch(`${API_BASE}/api/jobs`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
      if (res.status === 429) {
        const data = await res.json();
        setLimitMessage(data.detail);
        return;
      }
      const data = await res.json();
      setElapsed(0);
      setJob({
        id: data.job_id,
        url,
        status: "queued",
        created_at: new Date().toISOString(),
        brand_context: null,
        scripts: null,
        video_url: null,
        error: null,
      });
      window.scrollTo({ top: 0, behavior: "smooth" });
    } finally {
      setSubmitting(false);
    }
  }

  async function handleGenerateVideo(scriptIndex: number) {
    if (!job) return;
    setLimitMessage(null);
    setChosenIndex(scriptIndex);
    const res = await fetch(`${API_BASE}/api/jobs/${job.id}/video`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ script_index: scriptIndex }),
    });
    if (res.status === 429) {
      const data = await res.json();
      setLimitMessage(data.detail);
      return;
    }
    setElapsed(0);
    setJob({ ...job, status: "generating_video" });
  }

  function handleReset() {
    setJob(null);
    setUrl("");
    setLimitMessage(null);
    setChosenIndex(0);
  }

  return (
    <main>
      {/* Persistent header - shows a locked, greyed-out URL bar once a job exists */}
      <div className="sticky top-0 z-50 bg-[var(--bg)]/95 backdrop-blur border-b border-[var(--border)]">
        <div className="max-w-6xl mx-auto px-6 py-4 grid grid-cols-3 items-center">
          <span className="text-xl font-extrabold tracking-tight">AdDiva</span>
          <div className="flex justify-center">
            {job && <input value={job.url} disabled className="input-sticky w-full max-w-md" />}
          </div>
          <div />
        </div>
      </div>

      {!job && (
        <LandingScreen
          url={url}
          setUrl={setUrl}
          submitting={submitting}
          onSubmit={handleSubmit}
          limitMessage={limitMessage}
        />
      )}

      {job && inProgress && <ProgressScreen job={job} elapsed={elapsed} />}

      {job && job.status === "ready_for_video" && (
        <AngleScreen job={job} onChoose={handleGenerateVideo} limitMessage={limitMessage} />
      )}

      {job && job.status === "video_ready" && (
        <ResultScreen job={job} scriptIndex={chosenIndex} onReset={handleReset} />
      )}

      {job && job.status === "error" && <ErrorScreen message={job.error} onReset={handleReset} />}
    </main>
  );
}

function LandingScreen({
  url,
  setUrl,
  submitting,
  onSubmit,
  limitMessage,
}: {
  url: string;
  setUrl: (v: string) => void;
  submitting: boolean;
  onSubmit: (e: React.FormEvent) => void;
  limitMessage: string | null;
}) {
  return (
    <div>
      {/* Hero */}
      <section className="relative max-w-6xl mx-auto px-6 pt-16 pb-28 text-center">
        <div className="relative w-full">
          {FLOATING_CARDS.map((c, i) => (
            <div
              key={i}
              className="float-card absolute w-28 h-48 md:w-36 md:h-60 rounded-2xl overflow-hidden shadow-lg hidden sm:block"
              style={{ ...c.style, ["--rot" as any]: `${c.rot}deg`, animationDelay: c.delay }}
            >
              <div className="absolute inset-0 bg-contain bg-center bg-no-repeat" style={{ backgroundImage: `url(${c.img})` }} />
              <div className="absolute inset-0 bg-gradient-to-t from-black/55 via-black/0 to-black/10" />
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="w-9 h-9 rounded-full bg-white/85 flex items-center justify-center">
                  <div
                    style={{
                      width: 0,
                      height: 0,
                      borderTop: "6px solid transparent",
                      borderBottom: "6px solid transparent",
                      borderLeft: "9px solid var(--text)",
                      marginLeft: "2px",
                    }}
                  />
                </div>
              </div>
              <div className="absolute bottom-3 left-3 right-3 space-y-1">
                <div className="w-3/4 h-1.5 rounded-full bg-white/80 mx-auto" />
                <div className="w-1/2 h-1.5 rounded-full bg-white/80 mx-auto" />
              </div>
            </div>
          ))}

          <div className="relative z-10">
            <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight leading-[1.05]">
              AI UGC AD GENERATOR
            </h1>
            <p className="text-2xl md:text-3xl font-semibold mt-4 text-[var(--text)]">
              Turn any brand URL into a UGC Ad.
            </p>
            <p className="text-base md:text-lg text-[var(--text-muted)] mt-6 max-w-xl mx-auto leading-relaxed">
              Paste a brand website. Get 3 Ad concepts written for the brand, choose your favorite,
              and generate the video.
            </p>
          </div>
        </div>
      </section>

      {/* Input section */}
      <section className="max-w-3xl mx-auto px-6 pb-32">
        <form onSubmit={onSubmit} className="flex flex-col gap-4">
          <input
            type="url"
            required
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://yourbrand.com"
            className="input-hero"
          />
          <button type="submit" disabled={submitting} className="btn-primary self-center px-10 py-4 text-lg">
            {submitting ? "Starting…" : "Generate my Ad"}
          </button>
        </form>

        {limitMessage && (
          <p className="text-center text-sm mt-4" style={{ color: "var(--accent)" }}>
            {limitMessage}
          </p>
        )}

        <div className="text-center mt-10 space-y-1">
          <p className="text-[var(--text-muted)] font-medium">No script writing. No creator. No editing.</p>
          <p className="font-semibold">From website to Ad in minutes.</p>
        </div>
      </section>
    </div>
  );
}

function ProgressScreen({ job, elapsed }: { job: Job; elapsed: number }) {
  const label = getCurrentStepLabel(job, elapsed);
  const inVideoPhase = job.status === "generating_video";
  const flavorIndex = Math.floor(elapsed / 3.5) % FLAVOR_MESSAGES.length;

  return (
    <section className="max-w-xl mx-auto px-6 pt-28 pb-32 text-center">
      <h2 className="text-3xl font-extrabold tracking-tight mb-10">Your Ad is taking shape.</h2>

      <div key={label} className="step-line text-xl font-semibold mb-3">
        {label}
      </div>

      {inVideoPhase && (
        <p key={flavorIndex} className="step-line text-sm text-[var(--text-muted)]">
          {FLAVOR_MESSAGES[flavorIndex]}
        </p>
      )}
    </section>
  );
}

function AngleScreen({
  job,
  onChoose,
  limitMessage,
}: {
  job: Job;
  onChoose: (i: number) => void;
  limitMessage: string | null;
}) {
  return (
    <section className="max-w-3xl mx-auto px-6 pt-24 pb-32">
      <h2 className="text-4xl font-extrabold tracking-tight text-center mb-2">Pick your angle</h2>
      <p className="text-center text-[var(--text-muted)] mb-12">
        We found 3 different ways to sell this product.
      </p>

      {limitMessage && (
        <p className="text-center text-sm mb-6" style={{ color: "var(--accent)" }}>
          {limitMessage}
        </p>
      )}

      <div className="space-y-5">
        {job.scripts?.map((s, i) => (
          <div key={i} className="card p-6">
            <span className="pill mb-3 inline-block">{s.archetype}</span>
            <p className="font-semibold mb-2">{s.angle}</p>
            <p className="text-sm text-[var(--text-muted)] leading-relaxed mb-5">{s.full_script}</p>
            <button onClick={() => onChoose(i)} className="btn-primary">
              Choose this angle
            </button>
          </div>
        ))}
      </div>
    </section>
  );
}

function ResultScreen({ job, scriptIndex, onReset }: { job: Job; scriptIndex: number; onReset: () => void }) {
  const script = job.scripts?.[scriptIndex];
  return (
    <section className="max-w-5xl mx-auto px-6 pt-16 pb-32">
      <div className="flex items-center justify-between mb-10">
        <h2 className="text-3xl font-extrabold tracking-tight">Your Ad is ready</h2>
        <button onClick={onReset} className="btn-secondary">
          Start over
        </button>
      </div>

      <div className="grid md:grid-cols-2 gap-8">
        <div className="card p-3">
          <video src={job.video_url!} controls className="w-full rounded-[14px]" />
        </div>

        <div className="space-y-6">
          {script && (
            <>
              <div>
                <p className="pill mb-2">Creative angle</p>
                <p className="font-semibold">{script.archetype}</p>
                <p className="text-sm text-[var(--text-muted)]">{script.angle}</p>
              </div>
              <div>
                <p className="pill mb-2">Script</p>
                <p className="text-sm leading-relaxed">{script.full_script}</p>
              </div>
              <div>
                <p className="pill mb-2">CTA</p>
                <p className="text-sm">{script.cta}</p>
              </div>
            </>
          )}
          {job.brand_context?.key_benefits && (
            <div>
              <p className="pill mb-2">Key product claims</p>
              <ul className="text-sm text-[var(--text-muted)] list-disc pl-5 space-y-1">
                {job.brand_context.key_benefits.map((b: string, i: number) => (
                  <li key={i}>{b}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

function ErrorScreen({ message, onReset }: { message: string | null; onReset: () => void }) {
  return (
    <section className="max-w-xl mx-auto px-6 pt-32 pb-32 text-center">
      <p className="text-[var(--text-muted)] mb-8 text-lg">{message}</p>
      <button onClick={onReset} className="btn-primary">
        Start over
      </button>
    </section>
  );
}