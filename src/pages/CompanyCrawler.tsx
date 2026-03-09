import { useState, useEffect } from 'react';
import { AppHeader } from '@/components/layout/AppHeader';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Textarea } from '@/components/ui/textarea';
import { 
  Globe, 
  Search, 
  Database, 
  Loader2, 
  CheckCircle, 
  XCircle, 
  ExternalLink,
  Trash2,
  Sparkles,
  List,
  CheckSquare,
  Square
} from 'lucide-react';
import axios from 'axios';
import { cn } from '@/lib/utils';

interface CrawledCompany {
  id: number;
  company_url: string;
  company_name: string;
  title: string;
  content: string;
  content_type: string;
  page_count: number;
  word_count: number;
  crawled_at: string;
  crawl_status: string;
  error_message?: string;
  embedding_generated: boolean;
}

interface SearchResult {
  id: number;
  company_url: string;
  company_name: string;
  title: string;
  content_preview: string;
  similarity_score: number;
  crawled_at: string;
}

interface DiscoveredLink {
  url: string;
  title?: string;
  description?: string;
}

interface DiscoverLinksResponse {
  domain: string;
  links: DiscoveredLink[];
  total_found: number;
  source: string;
}

const CompanyCrawler = () => {
  const [url, setUrl] = useState('');
  const [isCrawling, setIsCrawling] = useState(false);
  const [crawlResult, setCrawlResult] = useState<CrawledCompany | null>(null);
  const [crawlError, setCrawlError] = useState<string | null>(null);
  const [crawledCompanies, setCrawledCompanies] = useState<CrawledCompany[]>([]);
  const [isLoadingCompanies, setIsLoadingCompanies] = useState(false);
  
  // Link discovery
  const [discoveredLinks, setDiscoveredLinks] = useState<DiscoveredLink[]>([]);
  const [selectedUrls, setSelectedUrls] = useState<Set<string>>(new Set());
  const [isDiscovering, setIsDiscovering] = useState(false);
  const [discoverySource, setDiscoverySource] = useState<string>('');
  const [currentPage, setCurrentPage] = useState(1);
  const linksPerPage = 20;
  
  // Vector search
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<SearchResult[]>([]);
  const [isSearching, setIsSearching] = useState(false);

  useEffect(() => {
    loadCrawledCompanies();
  }, []);

  const loadCrawledCompanies = async () => {
    try {
      setIsLoadingCompanies(true);
      // Request a higher limit so we can show many crawled URLs at once
      const response = await axios.get('http://localhost:8000/api/crawler/companies?limit=500');
      setCrawledCompanies(response.data);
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

      const response = await axios.post<DiscoverLinksResponse>(
        'http://localhost:8000/api/crawler/discover',
        {
          url: url.trim(),
          use_sitemap: true,
          max_links: 100,
        }
      );

      setDiscoveredLinks(response.data.links);
      setDiscoverySource(response.data.source);
      setCurrentPage(1);
    } catch (error: unknown) {
      const errorMessage = axios.isAxiosError(error)
        ? error.response?.data?.detail || error.message
        : 'Failed to discover links';
      setCrawlError(errorMessage);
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

      const requestBody: any = {
        url: url.trim(),
        max_depth: 1,
        generate_embeddings: true,
      };

      // If URLs are selected, use them instead of max_depth
      if (selectedUrls.size > 0) {
        requestBody.selected_urls = Array.from(selectedUrls);
      }

      const response = await axios.post('http://localhost:8000/api/crawler/crawl', requestBody);

      setCrawlResult(response.data);
      // Reload companies list
      await loadCrawledCompanies();
      // Clear selections after successful crawl
      setSelectedUrls(new Set());
    } catch (error: unknown) {
      const errorMessage = axios.isAxiosError(error)
        ? error.response?.data?.detail || error.message
        : 'Failed to crawl URL';
      setCrawlError(errorMessage);
    } finally {
      setIsCrawling(false);
    }
  };

  const toggleUrlSelection = (url: string) => {
    const newSelected = new Set(selectedUrls);
    if (newSelected.has(url)) {
      newSelected.delete(url);
    } else {
      newSelected.add(url);
    }
    setSelectedUrls(newSelected);
  };

  const selectAll = () => {
    const startIdx = (currentPage - 1) * linksPerPage;
    const endIdx = startIdx + linksPerPage;
    const pageLinks = discoveredLinks.slice(startIdx, endIdx);
    const newSelected = new Set(selectedUrls);
    pageLinks.forEach(link => newSelected.add(link.url));
    setSelectedUrls(newSelected);
  };

  const deselectAll = () => {
    const startIdx = (currentPage - 1) * linksPerPage;
    const endIdx = startIdx + linksPerPage;
    const pageLinks = discoveredLinks.slice(startIdx, endIdx);
    const newSelected = new Set(selectedUrls);
    pageLinks.forEach(link => newSelected.delete(link.url));
    setSelectedUrls(newSelected);
  };

  const totalPages = Math.ceil(discoveredLinks.length / linksPerPage);
  const startIdx = (currentPage - 1) * linksPerPage;
  const endIdx = startIdx + linksPerPage;
  const currentPageLinks = discoveredLinks.slice(startIdx, endIdx);

  const handleVectorSearch = async () => {
    if (!searchQuery.trim()) {
      return;
    }

    try {
      setIsSearching(true);
      const response = await axios.post('http://localhost:8000/api/crawler/search', {
        query: searchQuery.trim(),
        limit: 10,
        threshold: 0.5,
      });

      setSearchResults(response.data.results);
    } catch (error) {
      console.error('Error performing vector search:', error);
    } finally {
      setIsSearching(false);
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await axios.delete(`http://localhost:8000/api/crawler/companies/${id}`);
      await loadCrawledCompanies();
    } catch (error) {
      console.error('Error deleting company:', error);
    }
  };

  return (
    <div>
      <AppHeader 
        title="Company Data Crawler" 
        subtitle="Crawl company websites and store in vector database for semantic search" 
      />
      <div className="p-6 space-y-6">
        {/* Crawl Input */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Globe className="w-5 h-5 text-primary" />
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
              />
              <Button 
                onClick={handleDiscoverLinks} 
                disabled={isDiscovering || isCrawling || !url.trim()}
                variant="outline"
                className="gap-2"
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
                className="gap-2"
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
              <div className="rounded-md border border-destructive/40 bg-destructive/10 px-3 py-2 text-sm text-destructive">
                {crawlError}
              </div>
            )}

            {discoveredLinks.length > 0 && (
              <div className="rounded-md border border-primary/40 bg-primary/5 p-4 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <List className="w-5 h-5 text-primary" />
                    <h4 className="font-semibold text-primary">
                      Found {discoveredLinks.length} links ({discoverySource})
                    </h4>
                  </div>
                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={selectAll}
                      className="text-xs"
                    >
                      Select All (Page)
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={deselectAll}
                      className="text-xs"
                    >
                      Deselect All
                    </Button>
                  </div>
                </div>
                <div className="space-y-2 max-h-96 overflow-y-auto">
                  {currentPageLinks.map((link, idx) => (
                    <div
                      key={idx}
                      className="flex items-start gap-2 p-2 rounded border hover:bg-accent cursor-pointer"
                      onClick={() => toggleUrlSelection(link.url)}
                    >
                      <div className="mt-1">
                        {selectedUrls.has(link.url) ? (
                          <CheckSquare className="w-4 h-4 text-primary" />
                        ) : (
                          <Square className="w-4 h-4 text-muted-foreground" />
                        )}
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium truncate">{link.title || link.url}</p>
                        <p className="text-xs text-muted-foreground truncate">{link.url}</p>
                      </div>
                    </div>
                  ))}
                </div>
                {totalPages > 1 && (
                  <div className="flex items-center justify-between">
                    <p className="text-xs text-muted-foreground">
                      Page {currentPage} of {totalPages}
                    </p>
                    <div className="flex gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                        disabled={currentPage === 1}
                      >
                        Previous
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                        disabled={currentPage === totalPages}
                      >
                        Next
                      </Button>
                    </div>
                  </div>
                )}
                {selectedUrls.size > 0 && (
                  <div className="pt-2 border-t">
                    <p className="text-sm text-muted-foreground">
                      {selectedUrls.size} URL{selectedUrls.size !== 1 ? 's' : ''} selected
                    </p>
                  </div>
                )}
              </div>
            )}

            {crawlResult && (
              <div className="rounded-md border border-success/40 bg-success/10 p-4 space-y-2">
                <div className="flex items-center gap-2">
                  <CheckCircle className="w-5 h-5 text-success" />
                  <h4 className="font-semibold text-success">Crawl Completed</h4>
                </div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                  <div>
                    <p className="text-muted-foreground">Company</p>
                    <p className="font-medium">{crawlResult.company_name || 'N/A'}</p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Pages</p>
                    <p className="font-medium">{crawlResult.page_count}</p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Words</p>
                    <p className="font-medium">{crawlResult.word_count.toLocaleString()}</p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Embedding</p>
                    <Badge variant={crawlResult.embedding_generated ? "default" : "outline"}>
                      {crawlResult.embedding_generated ? (
                        <><Database className="w-3 h-3 mr-1" /> Generated</>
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
          <TabsList>
            <TabsTrigger value="companies">
              <Database className="w-4 h-4 mr-2" />
              Crawled Companies ({crawledCompanies.length})
            </TabsTrigger>
            <TabsTrigger value="search">
              <Search className="w-4 h-4 mr-2" />
              Vector Search
            </TabsTrigger>
          </TabsList>

          <TabsContent value="companies" className="space-y-4">
            {isLoadingCompanies ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {[...Array(4)].map((_, idx) => (
                  <Skeleton key={idx} className="h-32 w-full" />
                ))}
              </div>
            ) : crawledCompanies.length === 0 ? (
              <div className="text-center py-12 text-muted-foreground">
                <Database className="w-12 h-12 mx-auto mb-4 opacity-50" />
                <p>No companies crawled yet. Start by crawling a company URL above.</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {crawledCompanies.map((company) => (
                  <Card key={company.id}>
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
                          className="text-destructive hover:text-destructive"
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
                        <p className="text-sm text-muted-foreground line-clamp-2">{company.title}</p>
                      )}
                      {company.content && (
                        <p className="text-xs text-muted-foreground line-clamp-3">
                          {company.content.substring(0, 200)}...
                        </p>
                      )}
                      <p className="text-xs text-muted-foreground">
                        Crawled: {new Date(company.crawled_at).toLocaleDateString()}
                      </p>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </TabsContent>

          <TabsContent value="search" className="space-y-4">
            <Card>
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
                  />
                  <Button onClick={handleVectorSearch} disabled={isSearching || !searchQuery.trim()}>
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
                    <p className="text-sm text-muted-foreground">
                      Found {searchResults.length} similar companies
                    </p>
                    {searchResults.map((result) => (
                      <Card key={result.id} className="border-l-4 border-l-primary">
                        <CardContent className="pt-4">
                          <div className="flex items-start justify-between mb-2">
                            <div>
                              <h4 className="font-semibold">{result.company_name}</h4>
                              <a
                                href={result.company_url}
                                target="_blank"
                                rel="noreferrer"
                                className="text-xs text-primary hover:underline flex items-center gap-1"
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
                          <p className="text-xs text-muted-foreground">{result.content_preview}</p>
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
