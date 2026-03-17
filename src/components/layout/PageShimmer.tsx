export function PageShimmer() {
  return (
    <div
      className="pointer-events-none fixed inset-0 z-30 pt-16 opacity-0 animate-[fadeIn_0.2s_ease-out_forwards]"
      aria-hidden
    >
      <style>{`
        @keyframes fadeIn {
          from { opacity: 0; }
          to { opacity: 1; }
        }
      `}</style>
      <div className="absolute inset-0 bg-white/90 backdrop-blur-sm" />
      <div className="absolute inset-0 pt-16 px-8 max-w-8xl mx-auto">
        <div className="space-y-6">
          <div className="h-8 w-48 rounded-lg bg-slate-200/70 shimmer" />
          <div className="h-4 w-72 rounded bg-slate-200/60 shimmer" />
          <div className="grid gap-4 pt-6">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="flex gap-4">
                <div className="h-28 flex-1 rounded-xl bg-slate-200/60 shimmer" />
                <div className="h-28 flex-1 rounded-xl bg-slate-200/60 shimmer" />
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

