"use client";

import { useState } from "react";
import { BrandContext, Config, displayName, hostOf, Script, shortCategory, textOn } from "../lib/api";

type Props = {
  source: "example" | "live";
  url: string;
  brand: BrandContext;
  scripts: Script[];
  videoUrl: string | null;
  videoScriptIndex: number;
  config: Config | null;
  actionError: string | null;
  onGenerateVideo?: (index: number) => void; // only for live runs
  onReset: () => void;
};

// Talking-head pace is roughly 2.5 spoken words per second.
function estimateSeconds(text: string) {
  return Math.round(text.trim().split(/\s+/).length / 2.5);
}

export function Results(props: Props) {
  const { source, url, brand, scripts, videoUrl, videoScriptIndex, onReset } = props;
  const [active, setActive] = useState(videoUrl ? videoScriptIndex : 0);
  const color = brand.brand_primary_color_hex || "var(--surface-2)";
  const name = displayName(brand.product_name, url);

  return (
    <section className="max-w-6xl mx-auto px-5 sm:px-6 pt-8 pb-24">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-8">
        <button onClick={onReset} className="btn-ghost">
          ← Back
        </button>
        <span className={source === "example" ? "tag" : "pill"}>
          {source === "example" ? "Example run · unedited" : "Your live run"}
        </span>
      </div>

      <div className="flex items-start gap-4 mb-10">
        <span
          className="h-14 w-14 rounded-2xl grid place-items-center text-2xl font-extrabold shrink-0 ring-1 ring-white/15"
          style={{ background: color, color: textOn(brand.brand_primary_color_hex) }}
        >
          {name[0]}
        </span>
        <div className="min-w-0">
          <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight">{name}</h1>
          <a href={url} target="_blank" rel="noreferrer" className="text-sm text-[var(--text-muted)] hover:underline">
            {hostOf(url)} ↗
          </a>
        </div>
      </div>

      {videoUrl && (
        <div className="card p-4 mb-8 grid sm:grid-cols-[260px_1fr] gap-6 items-center">
          <video src={videoUrl} controls className="w-full rounded-xl bg-black aspect-[9/16]" />
          <div>
            <p className="pill mb-3">{source === "example" ? "Rendered video" : "Your video is ready"}</p>
            <p className="text-[var(--text-muted)]">
              Rendered from script {videoScriptIndex + 1}
              {scripts[videoScriptIndex] ? ` (${scripts[videoScriptIndex].archetype.replace(/^The\s+/i, "")})` : ""}.
              {source === "live" ? " Right-click to download." : " AI creator, voiceover and captions, unedited."}
            </p>
          </div>
        </div>
      )}

      <div className="grid lg:grid-cols-[340px_1fr] gap-6 items-start">
        <BrandBrief brand={brand} />
        {/* Scripts come first on mobile; the brief sits beside them on desktop. */}
        <div className="min-w-0 order-1 lg:order-2">
          <div className="flex items-baseline justify-between mb-4 gap-4">
            <h2 className="text-xl font-extrabold tracking-tight">3 scripts, 3 angles</h2>
            <span className="text-sm text-[var(--text-muted)] hidden sm:inline">Pick the one that fits your audience</span>
          </div>
          <div role="tablist" aria-label="Scripts" className="tabs mb-4">
            {scripts.map((s, i) => (
              <button
                key={i}
                role="tab"
                aria-selected={active === i}
                onClick={() => setActive(i)}
                className={`tab ${active === i ? "tab-active" : ""}`}
              >
                <span className="text-xs opacity-60 mr-1.5">{i + 1}</span>
                {s.archetype.replace(/^The\s+/i, "")}
              </button>
            ))}
          </div>
          {scripts[active] && <ScriptCard key={active} index={active} script={scripts[active]} {...props} />}
        </div>
      </div>
    </section>
  );
}

function BrandBrief({ brand }: { brand: BrandContext }) {
  return (
    <aside className="card p-6 min-w-0 order-2 lg:order-1">
      <p className="eyebrow mb-4">Brand brief</p>
      {brand.one_line_pitch && <p className="font-semibold leading-snug mb-6">{brand.one_line_pitch}</p>}
      <dl className="space-y-5 text-sm">
        <BriefRow label="Audience" value={brand.target_audience} />
        <BriefRow label="Pain point" value={brand.primary_pain_point} />
        {brand.key_benefits?.length ? (
          <div>
            <dt className="eyebrow mb-1.5">Key benefits</dt>
            <dd>
              <ul className="space-y-1.5">
                {brand.key_benefits.map((b, i) => (
                  <li key={i} className="flex gap-2 text-[var(--text-muted)] leading-relaxed">
                    <span className="text-[var(--accent)] font-bold">·</span>
                    {b}
                  </li>
                ))}
              </ul>
            </dd>
          </div>
        ) : null}
        <BriefRow label="Tone" value={brand.tone_of_voice} />
        <div className="flex flex-wrap gap-2 pt-1">
          {brand.category && <span className="tag">{shortCategory(brand.category)}</span>}
          {brand.delivery_emotion && <span className="tag">Delivery: {brand.delivery_emotion}</span>}
          {brand.brand_primary_color_hex && (
            <span className="tag flex items-center gap-1.5">
              <span className="h-3 w-3 rounded-full border border-white/20" style={{ background: brand.brand_primary_color_hex }} />
              {brand.brand_primary_color_hex}
            </span>
          )}
        </div>
      </dl>
    </aside>
  );
}

function BriefRow({ label, value }: { label: string; value?: string }) {
  if (!value) return null;
  return (
    <div>
      <dt className="eyebrow mb-1.5">{label}</dt>
      <dd className="text-[var(--text-muted)] leading-relaxed">{value}</dd>
    </div>
  );
}

function ScriptCard({ index, script, source, config, actionError, onGenerateVideo }: Props & { index: number; script: Script }) {
  const [copied, setCopied] = useState(false);
  const seconds = estimateSeconds(script.full_script);
  const videoEnabled = source === "live" && config?.video_enabled && onGenerateVideo;
  const pausedMessage =
    config?.video_paused_message ??
    "AdDiva is an MVP project, so AI video generation is temporarily turned off by the creator. Your script is ready to drop into any avatar tool.";

  async function copy() {
    try {
      await navigator.clipboard.writeText(script.full_script);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard can be blocked (e.g. insecure context); the text is still selectable.
    }
  }

  return (
    <article role="tabpanel" className="card p-6 sm:p-8">
      <div className="flex flex-wrap items-start justify-between gap-3 mb-6">
        <div>
          <p className="pill mb-3">{script.archetype}</p>
          <h3 className="text-xl font-bold leading-snug">{script.angle}</h3>
        </div>
        <span className="tag">~{seconds}s spoken</span>
      </div>

      <div className="space-y-5">
        <Beat label="Hook" hint="first 3 seconds" text={script.hook} strong />
        <Beat label="Body" text={script.body} />
        <Beat label="CTA" text={script.cta} />
      </div>

      <div className="mt-8 pt-6 border-t border-[var(--border)] flex flex-col sm:flex-row sm:items-center gap-3">
        <button onClick={copy} className="btn-primary">
          {copied ? "Copied ✓" : "Copy full script"}
        </button>
        {videoEnabled ? (
          <button onClick={() => onGenerateVideo!(index)} className="btn-outline">
            Generate video
          </button>
        ) : (
          <div className="flex items-start gap-3 text-sm text-[var(--text-muted)]">
            <button disabled className="btn-outline shrink-0" aria-describedby={`paused-${index}`}>
              Generate video
            </button>
            <p id={`paused-${index}`} className="leading-snug pt-1">
              {pausedMessage}
            </p>
          </div>
        )}
      </div>
      {actionError && <p className="mt-4 text-sm text-[var(--danger)] font-medium">{actionError}</p>}
    </article>
  );
}

function Beat({ label, hint, text, strong }: { label: string; hint?: string; text: string; strong?: boolean }) {
  return (
    <div className="grid sm:grid-cols-[90px_1fr] gap-1 sm:gap-4">
      <p className="eyebrow pt-1">
        {label}
        {hint && <span className="block normal-case tracking-normal font-medium opacity-70">{hint}</span>}
      </p>
      <p className={strong ? "text-lg font-semibold leading-snug" : "leading-relaxed text-[var(--text-soft)]"}>{text}</p>
    </div>
  );
}
