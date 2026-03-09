import { Outlet, useLocation } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { AppTopNav } from './AppTopNav';
import { PageShimmer } from './PageShimmer';

export function AppLayout() {
  const location = useLocation();
  const [isTransitioning, setIsTransitioning] = useState(false);

  useEffect(() => {
    // Brief shimmer overlay on route changes to give a smooth transition.
    setIsTransitioning(true);
    const timeout = setTimeout(() => setIsTransitioning(false), 220);
    return () => clearTimeout(timeout);
  }, [location.pathname]);

  return (
    <div className="min-h-screen bg-background">
      <AppTopNav />
      <main className="pt-16 relative">
        {isTransitioning && <PageShimmer />}
        <Outlet />
      </main>
    </div>
  );
}
