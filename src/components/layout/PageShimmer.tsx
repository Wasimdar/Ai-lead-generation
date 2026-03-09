export function PageShimmer() {
  return (
    <div className="pointer-events-none fixed inset-0 z-30">
      <div className="absolute inset-0 bg-muted/70" />
      <div className="absolute inset-0 bg-gradient-to-r from-muted/0 via-muted/60 to-muted/0 opacity-70 animate-pulse" />
    </div>
  );
}

