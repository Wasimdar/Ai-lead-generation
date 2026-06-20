import { Toaster } from "@/components/ui/toaster";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AppLayout } from "@/components/layout/AppLayout";
import Dashboard from "./pages/Dashboard";
import LeadDiscovery from "./pages/LeadDiscovery";
import LeadPipeline from "./pages/LeadPipeline";
import LeadDetail from "./pages/LeadDetail";
import Outreach from "./pages/Outreach";
import CompanyCrawler from "./pages/CompanyCrawler";
import Settings from "./pages/Settings";
import Landing from "./pages/Landing";
import NotFound from "./pages/NotFound";

const queryClient = new QueryClient();

const App = () => (
  <QueryClientProvider client={queryClient}>
    <TooltipProvider>
      <Toaster />
      <Sonner />
      <BrowserRouter>
        <Routes>
          <Route element={<AppLayout />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/discover" element={<LeadDiscovery />} />
            <Route path="/leads" element={<LeadPipeline />} />
            <Route path="/leads/:id" element={<LeadDetail />} />
            <Route path="/outreach" element={<Outreach />} />
            <Route path="/crawler" element={<CompanyCrawler />} />
            <Route path="/settings" element={<Settings />} />
          </Route>
          <Route path="/landing" element={<Landing />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </BrowserRouter>
    </TooltipProvider>
  </QueryClientProvider>
);

export default App;
