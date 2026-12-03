import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Search } from 'lucide-react';
import ToolIcon from '../components/ToolIcon';
import { TOOLS } from '../data/tools';

export default function AllToolsPage() {
  const [category, setCategory] = useState('all');
  const [query, setQuery] = useState('');

  const filteredTools = useMemo(() => {
    const q = query.trim().toLowerCase();
    return TOOLS.filter((tool) => {
      const matchesCat = category === 'all' || tool.category === category;
      const matchesQuery =
        !q ||
        tool.name.toLowerCase().includes(q) ||
        tool.shortDesc.toLowerCase().includes(q);
      return matchesCat && matchesQuery;
    });
  }, [category, query]);

  return (
    <div>
      <section className="page-header-banner">
        <div className="container">
          <h1>All PDF Tools</h1>
          <p>
            Select any conversion or document management tool below to upload your file and process it securely.
          </p>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <div className="filter-bar">
            <div className="filter-tabs" role="tablist" aria-label="Filter tools by category">
              <button
                type="button"
                className={`filter-tab${category === 'all' ? ' active' : ''}`}
                onClick={() => setCategory('all')}
              >
                All Tools ({TOOLS.length})
              </button>
              <button
                type="button"
                className={`filter-tab${category === 'convert' ? ' active' : ''}`}
                onClick={() => setCategory('convert')}
              >
                PDF Conversion ({TOOLS.filter((t) => t.category === 'convert').length})
              </button>
              <button
                type="button"
                className={`filter-tab${category === 'manage' ? ' active' : ''}`}
                onClick={() => setCategory('manage')}
              >
                PDF Management ({TOOLS.filter((t) => t.category === 'manage').length})
              </button>
            </div>

            <div className="search-input-wrap">
              <Search size={17} />
              <input
                type="text"
                className="input-field search-input"
                placeholder="Search tools (e.g., merge, word, compress)..."
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                aria-label="Search PDF tools"
              />
            </div>
          </div>

          {filteredTools.length === 0 ? (
            <div className="content-card" style={{ textAlign: 'center', padding: '40px 20px' }}>
              <p style={{ margin: 0, color: 'var(--text-secondary)' }}>
                No tools match &ldquo;{query}&rdquo;. Try another keyword.
              </p>
            </div>
          ) : (
            <div className="tools-grid">
              {filteredTools.map((tool) => (
                <Link to={`/tool/${tool.id}`} className="tool-card" key={tool.id}>
                  <div className="tool-card-top">
                    <div className="tool-icon-box">
                      <ToolIcon name={tool.iconName} size={23} />
                    </div>
                    <span className="tool-category-badge">
                      {tool.category === 'convert' ? 'Convert' : 'Manage'}
                    </span>
                  </div>
                  <h2 className="tool-card-title">{tool.name}</h2>
                  <p className="tool-card-desc">{tool.shortDesc}</p>
                  <span className="tool-card-action">
                    Open Workspace <ArrowRight size={15} />
                  </span>
                </Link>
              ))}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
