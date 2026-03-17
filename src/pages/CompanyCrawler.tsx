import { useState, useEffect } from 'react';
import { AppHeader } from '@/components/layout/AppHeader';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Globe,
  Search,
  Database,
  Loader2,
  CheckCircle,
  Trash2,
  Sparkles,
  List,
  CheckSquare,
  Square,
  ExternalLink,
} from 'lucide-react';
import { apiClient, getApiErrorMessage } from '@/api/client';
import {
  discoverLinks as discoverLinksApi,
  crawlUrl,
  vectorSearch,
  fetchCrawledCompanies,
  deleteCrawledCompany,
} from '@/api/crawler';
import type { DiscoveredLink, CrawlResponse, VectorSearchResult } from '@/api/crawler';
import { cn } from '@/lib/utils';

const CompanyCrawler = () => {
  const [url, setUrl] = useState('');
  const [isCrawling, setIsCrawling] = useState(false);
  const [crawlResult, setCrawlResult] = useState<CrawlResponse | null>(null);
  const [crawlError, setCrawlError] = useState<string | null>(null);
  const [crawledCompanies, setCrawledCompanies] = useState<CrawlResponse[]>([]);
  const [isLoadingCompanies, setIsLoadingCompanies] = useState(false);

  const [discoveredLinks, setDiscoveredLinks] = useState<DiscoveredLink[]>([]);
  const [selectedUrls, setSelectedUrls] = useState<Set<string>>(new Set());
  const [isDiscovering, setIsDiscovering] = useState(false);
  const [discoverySource, setDiscoverySource] = useState<string>('');
  const [currentPage, setCurrentPage] = useState(1);
  const linksPerPage = 20;

  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<VectorSearchResult[]>([]);
  const [isSearching, setIsSearching] = useState(false);

  useEffect(() => {
    loadCrawledCompanies();
  }, []);

  const loadCrawledCompanies = async () => {
    try {
      setIsLoadingCompanies(true);
      const data = await fetchCrawledCompanies(500);
      setCrawledCompanies(data);
    } catch (error) {
      console.error('Error loading crawled companies:', error);
    } finally {
      setIsLoadingCompanies(false);
    }
  };

  const handleDiscoverLinks = async () => {
    if (!url.trim()) {
      setCrawlError('Please enter a company URL');
      return;
    }
    try {
      setIsDiscovering(true);
      setCrawlError(null);
      setDiscoveredLinks([]);
      setSelectedUrls(new Set());
      const response = await discoverLinksApi(url.trim(), true, 100);
      setDiscoveredLinks(response.links);
      setDiscoverySource(response.source);
      setCurrentPage(1);
    } catch (error: unknown) {
      setCrawlError(getApiErrorMessage(error, 'Failed to discover links'));
    } finally {
      setIsDiscovering(false);
    }
  };

  const handleCrawl = async () => {
    if (!url.trim()) {
      setCrawlError('Please enter a company URL');
      return;
    }
    try {
      setIsCrawling(true);
      setCrawlError(null);
      setCrawlResult(null);
      const requestBody: {
        url: string;
        max_depth: number;
        generate_embeddings: boolean;
        selected_urls?: string[];
      } = {
        url: url.trim(),
        max_depth: 1,
        generate_embeddings: true,
      };
      if (selectedUrls.size > 0) {
        requestBody.selected_urls = Array.from(selectedUrls);
      }
      const result = await crawlUrl(url.trim(), {
        maxDepth: 1,
        selectedUrls: selectedUrls.size > 0 ? Array.from(selectedUrls) : undefined,
        generateEmbeddings: true,
      });
      setCrawlResult(result);
      await loadCrawledCompanies();
      setSelectedUrls(new Set());
    } catch (error: unknown) {
      setCrawlError(getApiErrorMessage(error, 'Failed to crawl URL'));
    } finally {
      setIsCrawling(false);
    }
  };

  const toggleUrlSelection = (linkUrl: string) => {
    const newSelected = new Set(selectedUrls);
    if (newSelected.has(linkUrl)) {
      newSelected.delete(linkUrl);
    } else {
      newSelected.add(linkUrl);
    }
    setSelectedUrls(newSelected);
  };

  const selectAll = () => {
    const startIdx = (currentPage - 1) * linksPerPage;
    const endIdx = startIdx + linksPerPage;
    const pageLinks = discoveredLinks.slice(startIdx, endIdx);
    const newSelected = new Set(selectedUrls);
    pageLinks.forEach((link) => newSelected.add(link.url));
    setSelectedUrls(newSelected);
  };

  const deselectAll = () => {
    const startIdx = (currentPage - 1) * linksPerPage;
    const endIdx = startIdx + linksPerPage;
    const pageLinks = discoveredLinks.slice(startIdx, endIdx);
    const newSelected = new Set(selectedUrls);
    pageLinks.forEach((link) => newSelected.delete(link.url));
    setSelectedUrls(newSelected);
  };

  const totalPages = Math.ceil(discoveredLinks.length / linksPerPage);
  const startIdx = (currentPage - 1) * linksPerPage;
  const endIdx = startIdx + linksPerPage;
  const currentPageLinks = discoveredLinks.slice(startIdx, endIdx);

  const handleVectorSearch = async () => {
    if (!searchQuery.trim()) return;
    try {
      setIsSearching(true);
      const response = await vectorSearch(searchQuery.trim(), 10, 0.5);
      setSearchResults(response.results);
    } catch (error) {
      console.error('Error performing vector search:', error);
    } finally {
      setIsSearching(false);
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await deleteCrawledCompany(id);
      await loadCrawledCompanies();
    } catch (error) {
      console.error('Error deleting company:', error);
    }
  };

  return (
    <div>
      <AppHeader
        title="Company Crawler"
        subtitle="Crawl company websites and store in vector database for semantic search"
      />
      <div className="p-8 max-w-8xl mx-auto space-y-6">
        <Card className="bg-white rounded-2xl border border-slate-200 shadow-md">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Globe className="w-5 h-5 text-purple-600" />
              Crawl Company Website
            </CardTitle>
            <CardDescription>
              Enter a company URL to crawl and extract content. Data will be stored in vector database with embeddings.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex gap-2">
              <Input
                placeholder="https://example.com or example.com"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && !isDiscovering && handleDiscoverLinks()}
                disabled={isDiscovering || isCrawling}
                className="rounded-xl"
              />
              <Button
                onClick={handleDiscoverLinks}
                disabled={isDiscovering || isCrawling || !url.trim()}
                variant="outline"
                className="gap-2 rounded-xl"
              >
                {isDiscovering ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Discovering...
                  </>
                ) : (
                  <>
                    <List className="w-4 h-4" />
                    Discover Links
                  </>
                )}
              </Button>
              <Button
                onClick={handleCrawl}
                disabled={isCrawling || !url.trim() || (discoveredLinks.length > 0 && selectedUrls.size === 0)}
                className="gap-2 rounded-xl bg-gradient-to-r from-purple-500 to-purple-600 hover:from-purple-600 hover:to-purple-700 text-white"
              >
                {isCrawling ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Crawling...
                  </>
                ) : (
                  <>
                    <Globe className="w-4 h-4" />
                    Crawl {selectedUrls.size > 0 ? `(${selectedUrls.size})` : ''}
                  </>
                )}
              </Button>
            </div>

            {crawlError && (
              <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
                {crawlError}
              </div>
            )}

            {discoveredLinks.length > 0 && (
              <div className="rounded-xl border border-purple-200 bg-purple-50/30 p-4 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <List className="w-5 h-5 text-purple-600" />
                    <h4 className="font-semibold text-purple-800">
                      Found {discoveredLinks.length} links ({discoverySource})
                    </h4>
                  </div>
                  <div className="flex gap-2">
                    <Button variant="outline" size="sm" onClick={selectAll} className="text-xs rounded-lg">
                      Select All (Page)
                    </Button>
                    <Button variant="outline" size="sm" onClick={deselectAll} className="text-xs rounded-lg">
                      Deselect All
                    </Button>
                  </div>
                </div>
                <div className="space-y-2 max-h-96 overflow-y-auto">
                  {currentPageLinks.map((link, idx) => (
                    <div
                      key={idx}
                      className="flex items-start gap-2 p-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 cursor-pointer"
                      onClick={() => toggleUrlSelection(link.url)}
                    >
                      <div className="mt-1">
                        {selectedUrls.has(link.url) ? (
                          <CheckSquare className="w-4 h-4 text-purple-600" />
                        ) : (
                          <Square className="w-4 h-4 text-slate-400" />
                        )}
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium truncate">{link.title || link.url}</p>
                        <p className="text-xs text-slate-500 truncate">{link.url}</p>
                      </div>
                    </div>
                  ))}
                </div>
                {totalPages > 1 && (
                  <div className="flex items-center justify-between">
                    <p className="text-xs text-slate-500">
                      Page {currentPage} of {totalPages}
                    </p>
                    <div className="flex gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                        disabled={currentPage === 1}
                      >
                        Previous
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                        disabled={currentPage === totalPages}
                      >
                        Next
                      </Button>
                    </div>
                  </div>
                )}
                {selectedUrls.size > 0 && (
                  <div className="pt-2 border-t border-slate-200">
                    <p className="text-sm text-slate-600">
                      {selectedUrls.size} URL{selectedUrls.size !== 1 ? 's' : ''} selected
                    </p>
                  </div>
                )}
              </div>
            )}

            {crawlResult && (
              <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4 space-y-2">
                <div className="flex items-center gap-2">
                  <CheckCircle className="w-5 h-5 text-emerald-600" />
                  <h4 className="font-semibold text-emerald-800">Crawl Completed</h4>
                </div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                  <div>
                    <p className="text-slate-500">Company</p>
                    <p className="font-medium">{crawlResult.company_name || 'N/A'}</p>
                  </div>
                  <div>
                    <p className="text-slate-500">Pages</p>
                    <p className="font-medium">{crawlResult.page_count}</p>
                  </div>
                  <div>
                    <p className="text-slate-500">Words</p>
                    <p className="font-medium">{crawlResult.word_count.toLocaleString()}</p>
                  </div>
                  <div>
                    <p className="text-slate-500">Embedding</p>
                    <Badge variant={crawlResult.embedding_generated ? 'default' : 'outline'}>
                      {crawlResult.embedding_generated ? (
                        <>
                          <Database className="w-3 h-3 mr-1" /> Generated
                        </>
                      ) : (
                        'Not Generated'
                      )}
                    </Badge>
                  </div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        <Tabs defaultValue="companies" className="space-y-4">
          <TabsList className="rounded-xl">
            <TabsTrigger value="companies" className="rounded-lg gap-2">
              <Database className="w-4 h-4" />
              Crawled Companies ({crawledCompanies.length})
            </TabsTrigger>
            <TabsTrigger value="search" className="rounded-lg gap-2">
              <Search className="w-4 h-4" />
              Vector Search
            </TabsTrigger>
          </TabsList>

          <TabsContent value="companies" className="space-y-4">
            {isLoadingCompanies ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {[...Array(4)].map((_, idx) => (
                  <Skeleton key={idx} className="h-32 w-full rounded-xl" />
                ))}
              </div>
            ) : crawledCompanies.length === 0 ? (
              <div className="text-center py-12 bg-white rounded-2xl border border-slate-200">
                <Database className="w-12 h-12 mx-auto mb-4 text-slate-300" />
                <p className="text-slate-500">No companies crawled yet. Start by crawling a company URL above.</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {crawledCompanies.map((company) => (
                  <Card key={company.id} className="rounded-2xl border border-slate-200 shadow-md">
                    <CardHeader>
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <CardTitle className="text-base">{company.company_name || 'Unknown'}</CardTitle>
                          <CardDescription className="flex items-center gap-1 mt-1">
                            <Globe className="w-3 h-3" />
                            <a
                              href={company.company_url}
                              target="_blank"
                              rel="noreferrer"
                              className="hover:underline"
                            >
                              {company.company_url}
                            </a>
                          </CardDescription>
                        </div>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleDelete(company.id)}
                          className="text-red-600 hover:text-red-700 hover:bg-red-50"
                        >
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </div>
                    </CardHeader>
                    <CardContent className="space-y-3">
                      <div className="flex items-center gap-2 flex-wrap">
                        <Badge variant={company.crawl_status === 'completed' ? 'default' : 'destructive'}>
                          {company.crawl_status}
                        </Badge>
                        {company.embedding_generated && (
                          <Badge variant="outline" className="gap-1">
                            <Sparkles className="w-3 h-3" />
                            Vectorized
                          </Badge>
                        )}
                        <Badge variant="outline">{company.page_count} pages</Badge>
                        <Badge variant="outline">{company.word_count.toLocaleString()} words</Badge>
                      </div>
                      {company.title && (
                        <p className="text-sm text-slate-600 line-clamp-2">{company.title}</p>
                      )}
                      {company.content && (
                        <p className="text-xs text-slate-500 line-clamp-3">
                          {company.content.substring(0, 200)}...
                        </p>
                      )}
                      <p className="text-xs text-slate-500">
                        Crawled: {new Date(company.crawled_at).toLocaleDateString()}
                      </p>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </TabsContent>

          <TabsContent value="search" className="space-y-4">
            <Card className="rounded-2xl border border-slate-200 shadow-md">
              <CardHeader>
                <CardTitle>Semantic Search</CardTitle>
                <CardDescription>
                  Search crawled company data using natural language. Powered by vector embeddings.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex gap-2">
                  <Input
                    placeholder="e.g., 'AI consulting services' or 'healthcare technology solutions'"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && !isSearching && handleVectorSearch()}
                    disabled={isSearching}
                    className="rounded-xl"
                  />
                  <Button
                    onClick={handleVectorSearch}
                    disabled={isSearching || !searchQuery.trim()}
                    className="rounded-xl bg-gradient-to-r from-purple-500 to-purple-600 hover:from-purple-600 hover:to-purple-700 text-white"
                  >
                    {isSearching ? (
                      <>
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                        Searching...
                      </>
                    ) : (
                      <>
                        <Search className="w-4 h-4 mr-2" />
                        Search
                      </>
                    )}
                  </Button>
                </div>

                {searchResults.length > 0 && (
                  <div className="space-y-3">
                    <p className="text-sm text-slate-600">
                      Found {searchResults.length} similar companies
                    </p>
                    {searchResults.map((result) => (
                      <Card key={result.id} className="border-l-4 border-l-purple-500 rounded-xl">
                        <CardContent className="pt-4">
                          <div className="flex items-start justify-between mb-2">
                            <div>
                              <h4 className="font-semibold">{result.company_name}</h4>
                              <a
                                href={result.company_url}
                                target="_blank"
                                rel="noreferrer"
                                className="text-xs text-purple-600 hover:underline flex items-center gap-1"
                              >
                                {result.company_url}
                                <ExternalLink className="w-3 h-3" />
                              </a>
                            </div>
                            <Badge variant="outline" className="gap-1">
                              <Database className="w-3 h-3" />
                              {Math.round(result.similarity_score * 100)}% match
                            </Badge>
                          </div>
                          {result.title && (
                            <p className="text-sm font-medium mb-1">{result.title}</p>
                          )}
                          <p className="text-xs text-slate-600">{result.content_preview}</p>
                        </CardContent>
                      </Card>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
};

export default CompanyCrawler;
