import { apiClient } from './client';

export interface DiscoveredLink {
  url: string;
  title?: string;
  description?: string;
}

export interface DiscoverLinksResponse {
  domain: string;
  links: DiscoveredLink[];
  total_found: number;
  source: string;
}

export interface CrawlResponse {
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

export interface VectorSearchResult {
  id: number;
  company_url: string;
  company_name: string;
  title: string;
  content_preview: string;
  similarity_score: number;
  crawled_at: string;
}

export interface VectorSearchResponse {
  results: VectorSearchResult[];
  total_found: number;
}

export async function discoverLinks(
  url: string,
  useSitemap = true,
  maxLinks = 100
): Promise<DiscoverLinksResponse> {
  const res = await apiClient.post<DiscoverLinksResponse>('/api/crawler/discover', {
    url: url.trim(),
    use_sitemap: useSitemap,
    max_links: maxLinks,
  });
  return res.data;
}

export async function crawlUrl(
  url: string,
  options?: {
    maxDepth?: number;
    selectedUrls?: string[];
    generateEmbeddings?: boolean;
  }
): Promise<CrawlResponse> {
  const res = await apiClient.post<CrawlResponse>('/api/crawler/crawl', {
    url: url.trim(),
    max_depth: options?.maxDepth ?? 1,
    selected_urls: options?.selectedUrls,
    generate_embeddings: options?.generateEmbeddings ?? true,
  });
  return res.data;
}

export async function vectorSearch(
  query: string,
  limit = 10,
  threshold = 0.5
): Promise<VectorSearchResponse> {
  const res = await apiClient.post<VectorSearchResponse>('/api/crawler/search', {
    query: query.trim(),
    limit,
    threshold,
  });
  return res.data;
}

export async function fetchCrawledCompanies(limit = 500): Promise<CrawlResponse[]> {
  const res = await apiClient.get<CrawlResponse[]>(`/api/crawler/companies?limit=${limit}`);
  return res.data;
}

export async function deleteCrawledCompany(id: number): Promise<void> {
  await apiClient.delete(`/api/crawler/companies/${id}`);
}
