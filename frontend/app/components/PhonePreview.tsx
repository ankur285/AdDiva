"use client";

import { useEffect, useMemo, useState, useSyncExternalStore } from "react";
import { Script } from "../lib/api";

const WORDS_PER_CAPTION = 4;
// Talking-head pace is about 2.5 words a second.
const CAPTION_MS = (WORDS_PER_CAPTION / 2.5) * 1000;

const REDUCED_MOTION = "(prefers-reduced-motion: reduce)";

function subscribeReducedMotion(onChange: () => void) {
  const mq = window.matchMedia(REDUCED_MOTION);
  mq.addEventListener("change", onChange);
  return () => mq.removeEventListener("change", onChange);
}

function useReducedMotion() {
  return useSyncExternalStore(
    subscribeReducedMotion,
    () => window.matchMedia(REDUCED_MOTION).matches,
    () => false, // static export: assume motion is fine until the browser says otherwise
  );
}

// A 9:16 frame: the rendered video when there is one, otherwise the script
// played as timed captions (labelled as a preview, so it never passes for a video).
export function PhonePreview({
  script,
  brandName,
  color,
  videoSrc,
}: {
  script: Script;
  brandName: string;
  color?: string | null;
  videoSrc: string | null;
}) {
  const reduced = useReducedMotion();
  const captions = useMemo(() => {
    const words = `${script.hook} ${script.body} ${script.cta}`.split(/\s+/).filter(Boolean);
    const out: string[] = [];
    for (let i = 0; i < words.length; i += WORDS_PER_CAPTION) out.push(words.slice(i, i + WORDS_PER_CAPTION).join(" "));
    return out;
  }, [script]);
  const [index, setIndex] = useState(0);

  useEffect(() => {
    if (videoSrc || reduced) return;
    const t = setInterval(() => setIndex((i) => (i + 1) % captions.length), CAPTION_MS);
    return () => clearInterval(t);
  }, [videoSrc, reduced, captions.length]);

  if (videoSrc) {
    return (
      <div className="phone">
        <video src={videoSrc} className="h-full w-full object-cover" autoPlay muted loop playsInline controls preload="metadata" />
      </div>
    );
  }

  const tint = color && /^#[0-9a-f]{6}$/i.test(color) ? color : "#a78bfa";

  return (
    <div
      className="phone"
      style={{ background: `radial-gradient(120% 70% at 50% 30%, ${tint}55 0%, #0d0d12 70%)` }}
      role="img"
      aria-label={`Script preview for ${brandName}: ${script.hook}`}
    >
      <div className="absolute top-3 left-3 right-3 flex items-center gap-2 text-white">
        <span className="h-7 w-7 rounded-full grid place-items-center text-xs font-extrabold ring-2 ring-white/70" style={{ background: tint }}>
          {brandName[0]}
        </span>
        <span className="text-xs font-bold drop-shadow">@{brandName.toLowerCase().replace(/[^a-z0-9]+/g, "")}</span>
      </div>

      {/* Creator stand-in */}
      <svg viewBox="0 0 100 100" className="absolute left-1/2 top-[22%] w-[62%] -translate-x-1/2 opacity-25" aria-hidden>
        <circle cx="50" cy="34" r="18" fill="#fff" />
        <path d="M14 100c2-24 17-38 36-38s34 14 36 38z" fill="#fff" />
      </svg>

      <div className="absolute inset-x-4 bottom-16 text-center text-[17px]" aria-hidden>
        <span key={index} className="caption fade-in">
          {reduced ? script.hook : captions[index]}
        </span>
      </div>

      <div className="absolute inset-x-3 bottom-3 flex items-center justify-between gap-2">
        <span className="rounded-md bg-black/50 px-2 py-1 text-[10px] font-bold uppercase tracking-wider text-white/80">
          Script preview
        </span>
        {!reduced && (
          <span className="h-1 flex-1 rounded-full bg-white/20 overflow-hidden" aria-hidden>
            <span
              className="block h-full bg-white/80 transition-[width] duration-300"
              style={{ width: `${((index + 1) / captions.length) * 100}%` }}
            />
          </span>
        )}
      </div>
    </div>
  );
}
