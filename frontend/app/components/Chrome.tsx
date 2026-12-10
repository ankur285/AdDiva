const REPO_URL = "https://github.com/ankur285/AdDiva";

export function Logo() {
  return (
    <span className="flex items-center gap-2">
      <span className="h-7 w-7 rounded-lg bg-[var(--text)] text-[var(--bg)] grid place-items-center text-sm font-extrabold">
        A
      </span>
      <span className="text-lg font-extrabold tracking-tight">AdDiva</span>
    </span>
  );
}

export function Header({ onNav }: { onNav: (section?: string) => void }) {
  return (
    <header className="sticky top-0 z-50 bg-[var(--bg)]/90 backdrop-blur border-b border-[var(--border)]">
      <div className="max-w-6xl mx-auto px-5 sm:px-6 h-16 flex items-center justify-between">
        <button onClick={() => onNav()} aria-label="AdDiva home" className="cursor-pointer">
          <Logo />
        </button>
        <nav className="flex items-center gap-1 sm:gap-2 text-sm font-semibold">
          <button onClick={() => onNav("demo")} className="nav-link hidden sm:inline-block">
            How it works
          </button>
          <button onClick={() => onNav("examples")} className="nav-link">
            Examples
          </button>
          <a href={REPO_URL} target="_blank" rel="noreferrer" className="nav-link">
            GitHub
          </a>
        </nav>
      </div>
    </header>
  );
}

export function Footer() {
  return (
    <footer className="border-t border-[var(--border)] mt-8">
      <div className="max-w-6xl mx-auto px-5 sm:px-6 py-8 flex flex-col sm:flex-row gap-3 sm:items-center sm:justify-between text-sm text-[var(--text-muted)]">
        <p>
          AdDiva is a portfolio project. Example brands are used for illustration only; no affiliation.
        </p>
        <a href={REPO_URL} target="_blank" rel="noreferrer" className="font-semibold text-[var(--text)] hover:underline">
          View source on GitHub
        </a>
      </div>
    </footer>
  );
}
