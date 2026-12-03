import { useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  CheckCircle2,
  FileText,
  ShieldCheck,
  Sparkles,
  UploadCloud,
  X,
  Zap,
} from 'lucide-react';
import ToolIcon from '../components/ToolIcon';
import {
  MAX_FILE_SIZE_BYTES,
  MAX_FILE_SIZE_MB,
  TOOLS,
  formatBytes,
  getSuggestedToolsForExtension,
} from '../data/tools';

const SUPPORTED_ALL_EXTS = ['pdf', 'docx', 'xlsx', 'xlsm', 'jpg', 'jpeg', 'png'];

export default function HomePage() {
  const navigate = useNavigate();
  const fileInputRef = useRef(null);
  const [heroFile, setHeroFile] = useState(null);
  const [heroError, setHeroError] = useState('');
  const [isDragging, setIsDragging] = useState(false);

  const popularTools = TOOLS.filter((t) => t.popular);

  const handleHeroFile = (fileList) => {
    const file = fileList?.[0];
    if (!file) return;

    const ext = file.name.includes('.') ? file.name.split('.').pop().toLowerCase() : '';
    if (!SUPPORTED_ALL_EXTS.includes(ext)) {
      setHeroError(
        'Unsupported format. Supported formats: PDF, Word (.docx), Excel (.xlsx), JPG, and PNG.'
      );
      setHeroFile(null);
      return;
    }
    if (file.size === 0) {
      setHeroError('The selected file is empty.');
      setHeroFile(null);
      return;
    }
    if (file.size > MAX_FILE_SIZE_BYTES) {
      setHeroError(`File exceeds the maximum limit of ${MAX_FILE_SIZE_MB} MB.`);
      setHeroFile(null);
      return;
    }

    setHeroError('');
    setHeroFile(file);
  };

  const suggestedTools = heroFile
    ? getSuggestedToolsForExtension(heroFile.name.split('.').pop())
    : [];

  const openToolWithFile = (toolId) => {
    navigate(`/tool/${toolId}`, { state: { preloadedFile: heroFile } });
  };

  return (
    <div>
      {/* Hero Section */}
      <section className="hero-section">
        <div className="container hero-grid">
          <div>
            <div className="hero-badge">
              <Sparkles size={15} />
              Fast, Secure &amp; Easy Document Processing
            </div>
            <h1 className="hero-title">All Your PDF Tools in One Place</h1>
            <p className="hero-subtitle">
              Convert, compress, merge, and manage your PDF documents quickly and easily.
            </p>
            <div className="hero-cta-row">
              <Link to="/tools" className="btn btn-primary btn-lg">
                Explore PDF Tools
                <ArrowRight size={18} />
              </Link>
              <Link to="/about" className="btn btn-secondary btn-lg">
                Learn More
              </Link>
            </div>

            <div className="hero-meta-row">
              <span className="hero-meta-item">
                <Zap size={16} color="var(--primary)" /> 13 Working Tools
              </span>
              <span className="hero-meta-item">
                <ShieldCheck size={16} color="var(--primary)" /> Auto Temp-File Cleanup
              </span>
              <span className="hero-meta-item">
                <CheckCircle2 size={16} color="var(--primary)" /> Up to {MAX_FILE_SIZE_MB} MB
              </span>
            </div>
          </div>

          <div>
            {!heroFile ? (
              <div
                className={`dropzone-card${isDragging ? ' dragging' : ''}`}
                onDragOver={(e) => {
                  e.preventDefault();
                  setIsDragging(true);
                }}
                onDragLeave={(e) => {
                  e.preventDefault();
                  setIsDragging(false);
                }}
                onDrop={(e) => {
                  e.preventDefault();
                  setIsDragging(false);
                  handleHeroFile(e.dataTransfer.files);
                }}
                onClick={() => fileInputRef.current?.click()}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    fileInputRef.current?.click();
                  }
                }}
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,.docx,.xlsx,.xlsm,.jpg,.jpeg,.png"
                  style={{ display: 'none' }}
                  onChange={(e) => {
                    handleHeroFile(e.target.files);
                    e.target.value = '';
                  }}
                />
                <div className="dropzone-icon">
                  <UploadCloud size={30} />
                </div>
                <h2 className="dropzone-title">Quick Upload &amp; Convert</h2>
                <p className="dropzone-hint">
                  Drag and drop your file here, or click to select a document
                </p>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={(e) => {
                    e.stopPropagation();
                    fileInputRef.current?.click();
                  }}
                >
                  Select File
                </button>
                <div className="dropzone-specs">
                  <span className="spec-pill">Supported: PDF, DOCX, XLSX, JPG, PNG</span>
                  <span className="spec-pill">Max File Size: {MAX_FILE_SIZE_MB} MB</span>
                </div>
              </div>
            ) : (
              <div className="quick-match-box">
                <div className="quick-match-header">
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px', minWidth: 0 }}>
                    <FileText size={24} color="var(--primary)" style={{ flexShrink: 0 }} />
                    <div style={{ minWidth: 0 }}>
                      <div className="file-item-name">{heroFile.name}</div>
                      <div className="file-item-meta">{formatBytes(heroFile.size)} &middot; Ready</div>
                    </div>
                  </div>
                  <button
                    type="button"
                    className="icon-btn danger"
                    onClick={() => {
                      setHeroFile(null);
                      setHeroError('');
                    }}
                    title="Clear file"
                    aria-label="Clear uploaded file"
                  >
                    <X size={16} />
                  </button>
                </div>

                <p
                  style={{
                    margin: '0 0 12px',
                    fontSize: '0.88rem',
                    fontWeight: 600,
                    color: 'var(--text-secondary)',
                  }}
                >
                  Choose an action for this file:
                </p>
                <div className="quick-match-tools">
                  {suggestedTools.map((tool) => (
                    <button
                      key={tool.id}
                      type="button"
                      className="quick-tool-chip"
                      onClick={() => openToolWithFile(tool.id)}
                    >
                      <ToolIcon name={tool.iconName} size={15} />
                      {tool.name}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {heroError && (
              <div className="alert alert-error" role="alert">
                <span>{heroError}</span>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Popular Tools Section */}
      <section className="section">
        <div className="container">
          <div className="section-header">
            <div>
              <h2 className="section-title">Popular PDF Tools</h2>
              <p className="section-subtitle">
                Everything you need to convert, compress, organize, and secure your PDF files.
              </p>
            </div>
            <Link to="/tools" className="btn btn-secondary">
              View All {TOOLS.length} Tools
              <ArrowRight size={16} />
            </Link>
          </div>

          <div className="tools-grid">
            {popularTools.map((tool) => (
              <Link to={`/tool/${tool.id}`} className="tool-card" key={tool.id}>
                <div className="tool-card-top">
                  <div className="tool-icon-box">
                    <ToolIcon name={tool.iconName} size={23} />
                  </div>
                  <span className="tool-category-badge">
                    {tool.category === 'convert' ? 'Convert' : 'Manage'}
                  </span>
                </div>
                <h3 className="tool-card-title">{tool.name}</h3>
                <p className="tool-card-desc">{tool.shortDesc}</p>
                <span className="tool-card-action">
                  Open Tool <ArrowRight size={15} />
                </span>
              </Link>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
