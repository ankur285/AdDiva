"use client";

import { FormEvent, useEffect, useState } from "react";
import { Config, ExampleSummary, hostOf, loadExamples, shortCategory, textOn } from "../lib/api";

// Real hooks from the bundled example runs, shown as phone-style cards.
const HERO_CARDS = [
  { brand: "Poppi", archetype: "Before-and-After", color: "#5b2eff", hook: "This is what my 3pm used to look like. This is what it looks like now." },
  { brand: "boAt", archetype: "Skeptic Convert", color: "#E8001C", hook: "My friend said boAt was just a cheap knockoff brand. Then he borrowed my earbuds for a week and wouldn't give them back." },
  { brand: "Blue Tokai", archetype: "Cost Breakdown", color: "#1B3A6B", hook: "I spend under twelve rupees a cup on coffee that's better than most cafes. Here's the math." },
  { brand: "Nothing", archetype: "Skeptic Convert", color: "#141414", hook: "I thought the see-through back was just a marketing trick. I was wrong." },
];

const STEPS = [
  { n: "01", title: "Reads the site", text: "Firecrawl pulls the homepage into clean text. No forms, no brand kit upload." },
  { n: "02", title: "Writes a brand brief", text: "Claude extracts audience, pain point, benefits, proof and tone, the way a performance marketer would." },
  { n: "03", title: "Drafts 3 UGC scripts", text: "Each one uses a different proven format, like Skeptic Convert or Cost Breakdown, picked to fit the brand." },
  { n: "04", title: "Renders the video", text: "Hands the chosen script to an AI avatar. Paused in this public demo to keep costs at zero.", paused: true },
];

type Props = {
  onSubmit: (url: string) => void;
  onOpenExample: (slug: string) => void;
  submitting: boolean;
  error: string | null;
  config: Config | null;
  apiAwake: boolean | null;
};

export function Landing({ onSubmit, onOpenExample, submitting, error, config, apiAwake }: Props) {
  return (
    <>
      <Hero onSubmit={onSubmit} submitting={submitting} error={error} config={config} apiAwake={apiAwake} />
      <HowItWorks />
      <Examples onOpen={onOpenExample} />
    </>
  );
}

function Hero({ onSubmit, submitting, error, config, apiAwake }: Omit<Props, "onOpenExample">) {
  const [url, setUrl] = useState("");
  const noRunsLeft = config?.runs_remaining === 0;

  function submit(e: FormEvent) {
    e.preventDefault();
    if (url.trim()) onSubmit(url.trim());
  }

  return (
    <section className="relative overflow-hidden">
      <div className="hero-glow" aria-hidden />
      <div className="relative max-w-6xl mx-auto px-5 sm:px-6 pt-14 sm:pt-20 pb-20 grid lg:grid-cols-[1.15fr_1fr] gap-14 items-center">
        <div className="min-w-0">
          <span className="pill mb-6">AI UGC ad scripts</span>
          <h1 className="text-[2.2rem] leading-[1.05] sm:text-6xl font-extrabold tracking-tight">
            Paste a brand URL.
            <br />
            <span className="text-[var(--accent)]">Get ads that sound human.</span>
          </h1>
          <p className="text-lg text-[var(--text-muted)] mt-6 max-w-lg leading-relaxed">
            AdDiva reads any brand&apos;s website, writes the brief, and drafts three UGC talking-head scripts in
            formats that actually perform on Reels and TikTok.
          </p>

          <form onSubmit={submit} className="mt-9 max-w-xl">
            <label htmlFor="brand-url" className="sr-only">
              Brand website URL
            </label>
            <div className="url-bar">
              <input
                id="brand-url"
                type="text"
                inputMode="url"
                autoComplete="url"
                required
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="yourbrand.com"
                className="flex-1 min-w-0 bg-transparent outline-none text-lg px-4 py-3"
              />
              <button type="submit" disabled={submitting || noRunsLeft} className="btn-primary !px-4 sm:!px-6">
                {submitting ? "Starting…" : "Write my ads"}
              </button>
            </div>
          </form>

          <div className="mt-4 min-h-6 text-sm" aria-live="polite">
            {error ? (
              <p className="text-[var(--danger)] font-medium">{error}</p>
            ) : noRunsLeft ? (
              <p className="text-[var(--text-muted)]">
                You&apos;ve used today&apos;s live run. The examples below are free to browse.
              </p>
            ) : apiAwake === false ? (
              <p className="text-[var(--text-muted)]">
                <span className="dot dot-warn" /> Waking the server up (free hosting sleeps when idle). Give it up to a
                minute.
              </p>
            ) : (
              <p className="text-[var(--text-muted)]">
                <span className={`dot ${apiAwake ? "dot-ok" : "dot-idle"}`} />1 free live run per visitor · takes about a
                minute
              </p>
            )}
          </div>
        </div>

        <HeroCards />
      </div>
    </section>
  );
}

function HeroCards() {
  return (
    <div className="relative h-[420px] sm:h-[480px] hidden md:block" aria-hidden>
      {HERO_CARDS.map((c, i) => (
        <div key={c.brand} className={`phone-card phone-card-${i}`}>
          <div className="h-1.5 rounded-full mb-4" style={{ background: c.color }} />
          <div className="flex items-center gap-2 mb-3">
            <span className="h-6 w-6 rounded-full grid place-items-center text-[10px] font-bold text-white" style={{ background: c.color }}>
              {c.brand[0]}
            </span>
            <span className="text-xs font-bold">{c.brand}</span>
          </div>
          <p className="text-[15px] font-semibold leading-snug">&ldquo;{c.hook}&rdquo;</p>
          <span className="mt-4 inline-block text-[10px] font-bold uppercase tracking-wider text-[var(--text-muted)]">
            {c.archetype}
          </span>
        </div>
      ))}
    </div>
  );
}

function HowItWorks() {
  return (
    <section id="how" className="max-w-6xl mx-auto px-5 sm:px-6 pt-12 pb-10 scroll-mt-20">
      <h2 className="section-title">How it works</h2>
      <p className="section-sub">One URL in, a brief and three scripts out. No script writing, no creator, no editing.</p>
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 mt-10">
        {STEPS.map((s) => (
          <div key={s.n} className={`card p-6 ${s.paused ? "opacity-70 border-dashed" : ""}`}>
            <div className="flex items-center justify-between mb-5">
              <span className="text-sm font-extrabold text-[var(--accent)]">{s.n}</span>
              {s.paused && <span className="tag">Paused in demo</span>}
            </div>
            <h3 className="font-bold text-lg mb-2">{s.title}</h3>
            <p className="text-sm text-[var(--text-muted)] leading-relaxed">{s.text}</p>
          </div>
        ))}
      </div>
    </section>
  );
}

function Examples({ onOpen }: { onOpen: (slug: string) => void }) {
  const [items, setItems] = useState<ExampleSummary[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    loadExamples().then(setItems).catch(() => setFailed(true));
  }, []);

  return (
    <section id="examples" className="max-w-6xl mx-auto px-5 sm:px-6 pt-10 pb-20 scroll-mt-20">
      <h2 className="section-title">See real outputs</h2>
      <p className="section-sub">Unedited runs on real brand sites. Click one to see the full brief and scripts.</p>
      {failed && <p className="mt-8 text-[var(--danger)]">Couldn&apos;t load examples. Refresh to try again.</p>}
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 mt-10">
        {(items ?? []).map((ex) => (
          <button key={ex.slug} onClick={() => onOpen(ex.slug)} className="card card-hover p-6 text-left group flex flex-col min-w-0">
            <div className="flex items-center gap-3 mb-4">
              <span
                className="h-10 w-10 rounded-xl grid place-items-center font-extrabold shrink-0"
                style={{ background: ex.color ?? "var(--text)", color: textOn(ex.color) }}
              >
                {ex.name[0]}
              </span>
              <div className="min-w-0">
                <p className="font-bold truncate">{ex.name}</p>
                <p className="text-xs text-[var(--text-muted)] truncate">{hostOf(ex.url)}</p>
              </div>
            </div>
            <p className="text-sm text-[var(--text-muted)] leading-relaxed line-clamp-3 mb-5">{ex.pitch}</p>
            <div className="flex items-center justify-between gap-3 mt-auto">
              <span className="tag truncate">{shortCategory(ex.category)}</span>
              <span className="text-sm font-semibold whitespace-nowrap group-hover:text-[var(--accent)] transition-colors">
                View scripts →
              </span>
            </div>
          </button>
        ))}
        {!items && !failed && [0, 1, 2].map((i) => <div key={i} className="card h-52 skeleton" />)}
      </div>
    </section>
  );
}
