import React, { useState } from 'react';
import { useChatStore } from '../../store/chatStore';
import { searchApi, type SearchHit } from '../../api/client';
import { Search, FileText, Layers, Sparkles, Loader2 } from 'lucide-react';
import './search.css';

export const SearchWindow: React.FC = () => {
  const activeWorkspace = useChatStore((state) => state.activeWorkspace);
  const [query, setQuery] = useState('');
  const [isSearching, setIsSearching] = useState(false);
  const [results, setResults] = useState<SearchHit[]>([]);
  const [queryVariants, setQueryVariants] = useState<string[]>([]);
  const [hasSearched, setHasSearched] = useState(false);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim() || !activeWorkspace) return;

    setIsSearching(true);
    setHasSearched(true);
    try {
      const res = await searchApi.search(activeWorkspace.id, query.trim(), 10);
      setResults(res.results);
      setQueryVariants(res.query_variants);
    } catch (err) {
      console.error('Search failed:', err);
    } finally {
      setIsSearching(false);
    }
  };

  return (
    <div className="search-container">
      <div className="search-header">
        <div>
          <h1>Smart Search</h1>
          <p className="subtitle">
            Hybrid semantic & keyword search across workspace: <strong>{activeWorkspace?.name || 'Select Workspace'}</strong>
          </p>
        </div>
      </div>

      <div className="search-content">
        <div className="search-box-card">
          <form onSubmit={handleSearch}>
            <div className="search-input-wrapper">
              <Search size={20} className="text-secondary" />
              <input
                type="text"
                className="search-input"
                placeholder="Ask a question or enter keywords to retrieve document chunks..."
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                disabled={!activeWorkspace || isSearching}
              />
              <button
                type="submit"
                className="btn btn-primary search-btn"
                disabled={!query.trim() || !activeWorkspace || isSearching}
              >
                {isSearching ? (
                  <>
                    <Loader2 size={18} className="animate-spin" />
                    Searching...
                  </>
                ) : (
                  <>
                    <Sparkles size={18} />
                    Search
                  </>
                )}
              </button>
            </div>
          </form>

          {queryVariants.length > 0 && (
            <div className="variants-container">
              <span className="variants-label">Query Expansion Variants:</span>
              {queryVariants.map((variant, idx) => (
                <span key={idx} className="variant-tag">
                  {variant}
                </span>
              ))}
            </div>
          )}
        </div>

        {hasSearched && (
          <div>
            <div className="results-header">
              <span>Results ({results.length})</span>
            </div>

            {results.length === 0 ? (
              <div className="search-empty">
                <FileText size={48} className="search-empty-icon" />
                <h3>No relevant content found</h3>
                <p>Try rephrasing your search query or uploading more documents.</p>
              </div>
            ) : (
              <div className="results-list">
                {results.map((hit, index) => (
                  <div key={index} className="result-card animate-fade-in">
                    <div className="result-meta">
                      {hit.metadata?.source && (
                        <span className="meta-badge">
                          <FileText size={14} />
                          {hit.metadata.source}
                        </span>
                      )}
                      {hit.metadata?.page && (
                        <span className="meta-badge">
                          <Layers size={14} />
                          Page {hit.metadata.page}
                        </span>
                      )}
                    </div>
                    <div className="result-content">{hit.content}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
