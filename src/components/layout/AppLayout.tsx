import { Outlet, useLocation } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { AppTopNav } from './AppTopNav';
import { PageShimmer } from './PageShimmer';

export function AppLayout() {
  const location = useLocation();
  const [isTransitioning, setIsTransitioning] = useState(false);

  useEffect(() => {
    setIsTransitioning(true);
    const t = setTimeout(() => setIsTransitioning(false), 280);
    return () => clearTimeout(t);
  }, [location.pathname]);

  return (
    <div className="min-h-screen bg-background">
      <AppTopNav />
      <main className="pt-16 relative min-h-[calc(100vh-4rem)]">
        {isTransitioning && <PageShimmer />}
        <div
          key={location.pathname}
          className="animate-in fade-in-0 duration-300"
        >
          <Outlet />
        </div>
      </main>
    </div>
  );
}
