"use client";

import { FormEvent, useEffect, useState } from "react";
import { Config, displayName, Example, ExampleSummary, hostOf, loadExample, loadExamples, shortCategory, textOn } from "../lib/api";
import { PhonePreview } from "./PhonePreview";

// One chip per script format, each pointing at a real bundled example run.
const DEMOS = [
  { format: "Skeptic Convert", slug: "www-boat-lifestyle-com", script: 0 },
  { format: "Cost Breakdown", slug: "www-snitch-co-in", script: 0 },
  { format: "Honest Try-On", slug: "bluetokaicoffee-com", script: 2 },
  { format: "Before-and-After", slug: "www-rhodeskin-com", script: 2 },
  { format: "Authority Pick", slug: "nothing-tech", script: 2 },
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
      <Demo onOpen={onOpenExample} videoEnabled={config?.video_enabled ?? false} />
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
      <div className="relative max-w-5xl mx-auto px-5 sm:px-6 pt-16 sm:pt-24 pb-14 text-center">
        <span className="pill-outline mb-8">
          <b>Free demo</b> 1 live run a day, no sign-up
        </span>
        <h1 className="text-[2.15rem] leading-[1.05] sm:text-7xl font-extrabold tracking-[-0.03em]">
          Paste a brand URL.
          <br />
          Get <span className="gradient-text">ads that sound human.</span>
        </h1>
        <p className="text-lg text-[var(--text-muted)] mt-6 max-w-2xl mx-auto leading-relaxed">
          AdDiva reads the website, writes the brand brief, and drafts three UGC scripts in formats that work on Reels
          and TikTok.
        </p>

        <form onSubmit={submit} className="mt-10 max-w-xl mx-auto">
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
              className="flex-1 min-w-0 bg-transparent outline-none text-lg px-4 py-3 text-[var(--text)]"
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
            <p className="text-[var(--text-muted)]">You&apos;ve used today&apos;s live run. The examples below are free to browse.</p>
          ) : apiAwake === false ? (
            <p className="text-[var(--text-muted)]">
              <span className="dot dot-warn" /> Waking the server up (free hosting sleeps when idle). Give it up to a minute.
            </p>
          ) : (
            <p className="text-[var(--text-muted)]">
              <span className={`dot ${apiAwake ? "dot-ok" : "dot-idle"}`} />
              Takes about a minute · or browse the examples below
            </p>
          )}
        </div>
      </div>
    </section>
  );
}

// Product mockup: pick a format, see a real run as steps plus a 9:16 preview.
function Demo({ onOpen, videoEnabled }: { onOpen: (slug: string) => void; videoEnabled: boolean }) {
  const [active, setActive] = useState(0);
  const [examples, setExamples] = useState<Record<string, Example>>({});
  const [failed, setFailed] = useState(false);
  const demo = DEMOS[active];
  const example = examples[demo.slug];

  useEffect(() => {
    if (examples[demo.slug]) return;
    loadExample(demo.slug)
      .then((ex) => setExamples((prev) => ({ ...prev, [demo.slug]: ex })))
      .catch(() => setFailed(true));
  }, [demo.slug, examples]);

  return (
    <section id="demo" className="max-w-6xl mx-auto px-5 sm:px-6 pb-20 scroll-mt-20">
      <div role="tablist" aria-label="Script formats" className="no-scrollbar flex gap-2 overflow-x-auto pb-1 mb-5 sm:justify-center">
        {DEMOS.map((d, i) => (
          <button
            key={d.format}
            role="tab"
            aria-selected={active === i}
            onClick={() => setActive(i)}
            className={`chip ${active === i ? "chip-active" : ""}`}
          >
            {d.format}
          </button>
        ))}
      </div>

      <div className="window">
        <div className="window-bar">
          <div className="window-dots" aria-hidden>
            <span />
            <span />
            <span />
          </div>
          <p className="flex-1 text-center text-sm font-semibold text-[var(--text-soft)] truncate">
            {demo.format}
            {example && <span className="text-[var(--text-muted)]"> · {displayName(example.brand_context.product_name, example.url)}</span>}
          </p>
          <span className="tag hidden sm:inline-block">9:16</span>
        </div>

        {failed && !example ? (
          <p className="p-10 text-center text-[var(--danger)]">Couldn&apos;t load this example. Refresh to try again.</p>
        ) : !example ? (
          <div className="h-[520px] skeleton" />
        ) : (
          <DemoBody key={demo.slug} example={example} scriptIndex={demo.script} videoEnabled={videoEnabled} onOpen={onOpen} />
        )}
      </div>
    </section>
  );
}

function DemoBody({
  example,
  scriptIndex,
  videoEnabled,
  onOpen,
}: {
  example: Example;
  scriptIndex: number;
  videoEnabled: boolean;
  onOpen: (slug: string) => void;
}) {
  const brand = example.brand_context;
  const script = example.scripts[scriptIndex];
  const host = hostOf(example.url);
  const video = example.video?.script_index === scriptIndex ? example.video.src : null;
  const formats = example.scripts.map((s) => s.archetype.replace(/^The\s+/i, "")).join(", ");

  return (
    <div className="grid md:grid-cols-[1.1fr_1fr] fade-in">
      <div className="p-5 sm:p-7 flex flex-col gap-4 md:border-r border-[var(--border)] min-w-0">
        <div className="self-end max-w-[85%] rounded-2xl rounded-br-md bg-[var(--surface-2)] border border-[var(--border)] px-4 py-3 text-[15px]">
          Write UGC ads for <span className="font-bold">{host}</span>
        </div>

        <ol className="flex flex-col gap-2">
          <DemoStep title={`Read ${host}`} detail={shortCategory(brand.category) || "Homepage to clean text"} />
          <DemoStep title="Wrote the brand brief" detail={brand.one_line_pitch} />
          <DemoStep title="Drafted 3 scripts" detail={formats} />
          <DemoStep
            title={video ? "Rendered the video" : "Video"}
            detail={
              video
                ? "AI creator, voiceover and captions"
                : videoEnabled
                  ? "Render any script as a talking-head video on a live run"
                  : "Turned off for now in this MVP; the script works in any avatar tool"
            }
            done={!!video}
          />
        </ol>

        <div className="mt-1">
          <p className="eyebrow mb-2">Hook · first 3 seconds</p>
          <p className="text-xl font-bold leading-snug">&ldquo;{script.hook}&rdquo;</p>
        </div>

        <button onClick={() => onOpen(example.slug)} className="btn-outline self-start mt-auto">
          See the full brief and scripts →
        </button>
      </div>

      <div className="order-first md:order-none p-5 sm:p-7 grid place-items-center bg-[rgba(255,255,255,0.015)] border-b md:border-b-0 border-[var(--border)]">
        <PhonePreview
          key={scriptIndex}
          script={script}
          brandName={displayName(brand.product_name, example.url)}
          color={brand.brand_primary_color_hex}
          videoSrc={video}
        />
      </div>
    </div>
  );
}

function DemoStep({ title, detail, done = true }: { title: string; detail?: string; done?: boolean }) {
  return (
    <li className="flex gap-3 rounded-xl border border-[var(--border)] bg-[rgba(255,255,255,0.02)] px-3.5 py-2.5">
      <span
        className={`mt-0.5 h-5 w-5 shrink-0 rounded-full grid place-items-center text-[11px] font-bold ${
          done ? "bg-[var(--accent)] text-[#14141b]" : "border border-[var(--border-strong)] text-[var(--text-muted)]"
        }`}
        aria-hidden
      >
        {done ? "✓" : "·"}
      </span>
      <div className="min-w-0">
        <p className="text-sm font-semibold">{title}</p>
        {detail && <p className="text-xs text-[var(--text-muted)] leading-relaxed line-clamp-2">{detail}</p>}
      </div>
    </li>
  );
}

function Examples({ onOpen }: { onOpen: (slug: string) => void }) {
  const [items, setItems] = useState<ExampleSummary[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    loadExamples().then(setItems).catch(() => setFailed(true));
  }, []);

  return (
    <section id="examples" className="max-w-6xl mx-auto px-5 sm:px-6 pt-6 pb-20 scroll-mt-20">
      <h2 className="section-title">See real outputs</h2>
      <p className="section-sub">Unedited runs on real brand sites. Open one for the full brief and all three scripts.</p>
      {failed && <p className="mt-8 text-[var(--danger)]">Couldn&apos;t load examples. Refresh to try again.</p>}
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 mt-10">
        {(items ?? []).map((ex) => {
          const name = displayName(ex.name, ex.url);
          return (
            <button key={ex.slug} onClick={() => onOpen(ex.slug)} className="card card-hover p-6 text-left group flex flex-col min-w-0">
              <div className="flex items-center gap-3 mb-4">
                <span
                  className="h-10 w-10 rounded-xl grid place-items-center font-extrabold shrink-0 ring-1 ring-white/15"
                  style={{ background: ex.color ?? "var(--surface-2)", color: textOn(ex.color) }}
                >
                  {name[0]}
                </span>
                <div className="min-w-0">
                  <p className="font-bold truncate">{name}</p>
                  <p className="text-xs text-[var(--text-muted)] truncate">{hostOf(ex.url)}</p>
                </div>
              </div>
              <p className="text-sm text-[var(--text-muted)] leading-relaxed line-clamp-3 mb-5">{ex.pitch}</p>
              <div className="flex items-center justify-between gap-3 mt-auto">
                <span className="flex gap-2 min-w-0">
                  <span className="tag truncate">{shortCategory(ex.category)}</span>
                  {ex.has_video && <span className="pill">Video</span>}
                </span>
                <span className="text-sm font-semibold whitespace-nowrap group-hover:text-[var(--accent)] transition-colors">
                  View scripts →
                </span>
              </div>
            </button>
          );
        })}
        {!items && !failed && [0, 1, 2].map((i) => <div key={i} className="card h-52 skeleton" />)}
      </div>
    </section>
  );
}
