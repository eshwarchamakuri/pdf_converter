import { useEffect, useRef, useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';
import axios from 'axios';
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  Download,
  Eye,
  EyeOff,
  Loader2,
  Play,
  RefreshCw,
} from 'lucide-react';
import FileDropzone from '../components/FileDropzone';
import ToolIcon from '../components/ToolIcon';
import { formatBytes, getToolById } from '../data/tools';

function extractFilenameFromHeaders(headers, fallbackName) {
  const custom = headers?.['x-output-filename'];
  if (custom) return custom;
  const disposition = headers?.['content-disposition'];
  if (disposition) {
    const match = disposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/i);
    if (match && match[1]) {
      return match[1].replace(/['"]/g, '');
    }
  }
  return fallbackName;
}

async function parseErrorMessage(err) {
  if (!err.response) {
    return 'Cannot connect to the Flask backend server. Make sure the backend is running on port 5000.';
  }
  const data = err.response.data;
  if (data instanceof Blob) {
    try {
      const text = await data.text();
      if (text) {
        const parsed = JSON.parse(text);
        if (parsed?.error) return parsed.error;
      }
    } catch {
      if (err.response.status >= 502) {
        return 'Cannot reach the Flask backend server on port 5000. Please check that the backend is running.';
      }
      return `Server returned error (${err.response.status}). Check the Flask backend terminal for details.`;
    }
  }
  if (data?.error) return data.error;
  if (err.response.status >= 502) {
    return 'Cannot reach the Flask backend server on port 5000. Please check that the backend is running.';
  }
  return `Processing failed with status ${err.response.status}.`;
}

export default function ToolWorkspacePage() {
  const { toolId } = useParams();
  const location = useLocation();
  const tool = getToolById(toolId);

  const [files, setFiles] = useState([]);
  const [detectedPages, setDetectedPages] = useState(null);

  // Tool-specific options
  const [compressionLevel, setCompressionLevel] = useState('medium');
  const [rotateAngle, setRotateAngle] = useState('90');
  const [pagesInput, setPagesInput] = useState('');
  const [splitMode, setSplitMode] = useState('range');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [imagePageSize, setImagePageSize] = useState('auto');
  const [imageDpi, setImageDpi] = useState('150');

  // Processing state
  const [isProcessing, setIsProcessing] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [stageText, setStageText] = useState('');
  const [errorMsg, setErrorMsg] = useState('');
  const [successResult, setSuccessResult] = useState(null);
  const [pdfInfoResult, setPdfInfoResult] = useState(null);

  const downloadUrlRef = useRef(null);

  const revokePreviousUrl = () => {
    if (downloadUrlRef.current) {
      URL.revokeObjectURL(downloadUrlRef.current);
      downloadUrlRef.current = null;
    }
  };

  useEffect(() => {
    return () => revokePreviousUrl();
  }, []);

  // Reset state whenever switching tools, and accept preloaded file if passed from Homepage
  useEffect(() => {
    revokePreviousUrl();
    setErrorMsg('');
    setSuccessResult(null);
    setPdfInfoResult(null);
    setDetectedPages(null);
    setUploadProgress(0);
    setStageText('');
    setPagesInput('');
    setPassword('');
    setConfirmPassword('');

    const preloaded = location.state?.preloadedFile;
    if (preloaded && tool) {
      const ext = preloaded.name.includes('.')
        ? preloaded.name.split('.').pop().toLowerCase()
        : '';
      if (tool.allowedExtensions.includes(ext)) {
        setFiles([preloaded]);
      } else {
        setFiles([]);
      }
    } else {
      setFiles([]);
    }
  }, [toolId, location.state, tool]);

  // Quietly inspect page count for single-PDF tools so users know the document length
  useEffect(() => {
    if (
      !tool ||
      !['split-pdf', 'rotate-pdf', 'delete-pages', 'compress-pdf'].includes(tool.id) ||
      files.length !== 1
    ) {
      setDetectedPages(null);
      return;
    }

    let cancelled = false;
    const formData = new FormData();
    formData.append('file', files[0]);

    axios
      .post('/api/pdf-info', formData)
      .then((res) => {
        if (!cancelled && typeof res.data?.page_count === 'number') {
          setDetectedPages(res.data.page_count);
        }
      })
      .catch(() => {
        if (!cancelled) setDetectedPages(null);
      });

    return () => {
      cancelled = true;
    };
  }, [files, tool]);

  if (!tool) {
    return (
      <div className="workspace-wrap">
        <div className="workspace-card" style={{ textAlign: 'center' }}>
          <h2>Tool Not Found</h2>
          <p style={{ color: 'var(--text-secondary)' }}>
            The requested PDF tool does not exist.
          </p>
          <Link to="/tools" className="btn btn-primary">
            Browse All Tools
          </Link>
        </div>
      </div>
    );
  }

  const resetOutputs = () => {
    revokePreviousUrl();
    setErrorMsg('');
    setSuccessResult(null);
    setPdfInfoResult(null);
  };

  const handleFilesSelected = (nextFiles) => {
    resetOutputs();
    setFiles(nextFiles);
  };

  const handleRemoveFile = (index) => {
    resetOutputs();
    setFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const handleClearAll = () => {
    resetOutputs();
    setFiles([]);
    setDetectedPages(null);
  };

  const handleMoveFile = (fromIdx, toIdx) => {
    if (toIdx < 0 || toIdx >= files.length) return;
    resetOutputs();
    setFiles((prev) => {
      const copy = [...prev];
      const [moved] = copy.splice(fromIdx, 1);
      copy.splice(toIdx, 0, moved);
      return copy;
    });
  };

  const validateBeforeSubmit = () => {
    if (files.length < tool.minFiles) {
      return tool.minFiles > 1
        ? `Please upload at least ${tool.minFiles} files for ${tool.name}.`
        : `Please upload a file first.`;
    }
    if (tool.id === 'split-pdf' && splitMode === 'range' && !pagesInput.trim()) {
      return 'Please enter the pages to extract (for example: 1-3, 5).';
    }
    if (tool.id === 'delete-pages' && !pagesInput.trim()) {
      return 'Please enter the page numbers to delete (for example: 2, 4-5).';
    }
    if (tool.id === 'protect-pdf') {
      if (password.length < 3) {
        return 'Password must be at least 3 characters long.';
      }
      if (password !== confirmPassword) {
        return 'Passwords do not match.';
      }
    }
    return '';
  };

  const handleProcess = async () => {
    const clientErr = validateBeforeSubmit();
    if (clientErr) {
      setErrorMsg(clientErr);
      return;
    }

    resetOutputs();
    setIsProcessing(true);
    setUploadProgress(0);
    setStageText('Uploading file...');

    const formData = new FormData();
    if (tool.multiple) {
      files.forEach((f) => formData.append('files', f));
    } else {
      formData.append('file', files[0]);
    }

    if (tool.id === 'compress-pdf') {
      formData.append('level', compressionLevel);
    } else if (tool.id === 'rotate-pdf') {
      formData.append('angle', rotateAngle);
      if (pagesInput.trim()) formData.append('pages', pagesInput.trim());
    } else if (tool.id === 'split-pdf') {
      formData.append('mode', splitMode);
      if (splitMode === 'range') formData.append('pages', pagesInput.trim());
    } else if (tool.id === 'delete-pages') {
      formData.append('pages', pagesInput.trim());
    } else if (tool.id === 'protect-pdf') {
      formData.append('password', password);
    } else if (tool.id === 'jpg-to-pdf') {
      formData.append('pageSize', imagePageSize);
    } else if (tool.id === 'pdf-to-jpg' || tool.id === 'pdf-to-png') {
      formData.append('dpi', imageDpi);
    }

    try {
      const response = await axios.post(tool.endpoint, formData, {
        responseType: tool.outputType === 'info' ? 'json' : 'blob',
        onUploadProgress: (progressEvent) => {
          if (progressEvent.total) {
            const pct = Math.round((progressEvent.loaded * 100) / progressEvent.total);
            setUploadProgress(pct);
            setStageText(pct < 100 ? `Uploading... ${pct}%` : 'Processing document...');
          }
        },
      });

      if (tool.outputType === 'info') {
        setPdfInfoResult(response.data);
      } else {
        const blob = response.data;
        if (!(blob instanceof Blob) || blob.size === 0) {
          throw new Error('Server returned an empty file.');
        }
        const url = URL.createObjectURL(blob);
        downloadUrlRef.current = url;

        const filename = extractFilenameFromHeaders(
          response.headers,
          `${tool.id}-output`
        );
        const origSizeHeader = Number(response.headers?.['x-original-size']);
        const totalInputSize =
          !Number.isNaN(origSizeHeader) && origSizeHeader > 0
            ? origSizeHeader
            : files.reduce((acc, f) => acc + f.size, 0);

        setSuccessResult({
          url,
          filename,
          outputSize: blob.size,
          originalSize: totalInputSize,
          pageCount: response.headers?.['x-page-count'],
          deletedPages: response.headers?.['x-deleted-pages'],
          remainingPages: response.headers?.['x-remaining-pages'],
        });
      }
    } catch (err) {
      const msg = await parseErrorMessage(err);
      setErrorMsg(msg);
    } finally {
      setIsProcessing(false);
    }
  };

  const renderToolOptions = () => {
    if (tool.id === 'compress-pdf') {
      const levels = [
        {
          id: 'low',
          title: 'Low Compression',
          sub: 'Best quality, gentle stream cleanup',
        },
        {
          id: 'medium',
          title: 'Medium Compression',
          sub: 'Balanced file size and clarity',
        },
        {
          id: 'high',
          title: 'High Compression',
          sub: 'Smallest file size, stronger reduction',
        },
      ];
      return (
        <div className="options-panel">
          <span className="options-label">Compression Level</span>
          <div className="option-cards">
            {levels.map((lvl) => (
              <button
                key={lvl.id}
                type="button"
                className={`option-card-btn${compressionLevel === lvl.id ? ' selected' : ''}`}
                onClick={() => setCompressionLevel(lvl.id)}
                disabled={isProcessing}
              >
                <div className="option-card-title">{lvl.title}</div>
                <div className="option-card-sub">{lvl.sub}</div>
              </button>
            ))}
          </div>
        </div>
      );
    }

    if (tool.id === 'rotate-pdf') {
      const angles = [
        { val: '90', label: '90° Clockwise' },
        { val: '180', label: '180° Upside Down' },
        { val: '270', label: '270° (90° Counter-CW)' },
      ];
      return (
        <div className="options-panel">
          <span className="options-label">Rotation Angle</span>
          <div className="option-cards" style={{ marginBottom: '14px' }}>
            {angles.map((a) => (
              <button
                key={a.val}
                type="button"
                className={`option-card-btn${rotateAngle === a.val ? ' selected' : ''}`}
                onClick={() => setRotateAngle(a.val)}
                disabled={isProcessing}
              >
                <div className="option-card-title">{a.label}</div>
              </button>
            ))}
          </div>
          <label className="form-label" htmlFor="rotate-pages">
            Specific Pages (optional — leave blank to rotate all pages
            {detectedPages ? `, 1-${detectedPages}` : ''})
          </label>
          <input
            id="rotate-pages"
            type="text"
            className="input-field"
            placeholder="e.g., 1, 3-5"
            value={pagesInput}
            onChange={(e) => setPagesInput(e.target.value)}
            disabled={isProcessing}
          />
        </div>
      );
    }

    if (tool.id === 'split-pdf') {
      return (
        <div className="options-panel">
          <span className="options-label">
            Split Options {detectedPages ? `(Document has ${detectedPages} pages)` : ''}
          </span>
          <div className="option-cards" style={{ marginBottom: '14px' }}>
            <button
              type="button"
              className={`option-card-btn${splitMode === 'range' ? ' selected' : ''}`}
              onClick={() => setSplitMode('range')}
              disabled={isProcessing}
            >
              <div className="option-card-title">Extract Selected Pages</div>
              <div className="option-card-sub">Combine chosen pages into one PDF</div>
            </button>
            <button
              type="button"
              className={`option-card-btn${splitMode === 'each' ? ' selected' : ''}`}
              onClick={() => setSplitMode('each')}
              disabled={isProcessing}
            >
              <div className="option-card-title">Split Every Page</div>
              <div className="option-card-sub">Download all pages as separate PDFs (ZIP)</div>
            </button>
          </div>

          {splitMode === 'range' && (
            <div>
              <label className="form-label" htmlFor="split-pages">
                Pages to Extract {detectedPages ? `(1 to ${detectedPages})` : ''}
              </label>
              <input
                id="split-pages"
                type="text"
                className="input-field"
                placeholder="e.g., 1-3, 5"
                value={pagesInput}
                onChange={(e) => setPagesInput(e.target.value)}
                disabled={isProcessing}
              />
            </div>
          )}
        </div>
      );
    }

    if (tool.id === 'delete-pages') {
      return (
        <div className="options-panel">
          <label className="form-label" htmlFor="delete-pages-input">
            Pages to Delete{' '}
            {detectedPages ? `(Document has ${detectedPages} pages)` : ''}
          </label>
          <input
            id="delete-pages-input"
            type="text"
            className="input-field"
            placeholder="Enter page numbers or ranges to remove, e.g., 2, 4-5"
            value={pagesInput}
            onChange={(e) => setPagesInput(e.target.value)}
            disabled={isProcessing}
          />
        </div>
      );
    }

    if (tool.id === 'protect-pdf') {
      return (
        <div className="options-panel">
          <span className="options-label">Set PDF Password</span>
          <div className="two-col-grid" style={{ gap: '12px' }}>
            <div>
              <label className="form-label" htmlFor="pdf-password">
                Password
              </label>
              <div style={{ position: 'relative' }}>
                <input
                  id="pdf-password"
                  type={showPassword ? 'text' : 'password'}
                  className="input-field"
                  placeholder="Enter password (min 3 chars)"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  disabled={isProcessing}
                  style={{ paddingRight: '42px' }}
                />
                <button
                  type="button"
                  className="icon-btn"
                  onClick={() => setShowPassword((prev) => !prev)}
                  style={{
                    position: 'absolute',
                    right: '5px',
                    top: '50%',
                    transform: 'translateY(-50%)',
                    border: 'none',
                    background: 'transparent',
                  }}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            <div>
              <label className="form-label" htmlFor="pdf-confirm-password">
                Confirm Password
              </label>
              <input
                id="pdf-confirm-password"
                type={showPassword ? 'text' : 'password'}
                className="input-field"
                placeholder="Re-enter password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                disabled={isProcessing}
              />
            </div>
          </div>
        </div>
      );
    }

    if (tool.id === 'jpg-to-pdf') {
      return (
        <div className="options-panel">
          <span className="options-label">Page Sizing</span>
          <div className="option-cards">
            <button
              type="button"
              className={`option-card-btn${imagePageSize === 'auto' ? ' selected' : ''}`}
              onClick={() => setImagePageSize('auto')}
              disabled={isProcessing}
            >
              <div className="option-card-title">Original Image Size</div>
              <div className="option-card-sub">Match each PDF page to its image</div>
            </button>
            <button
              type="button"
              className={`option-card-btn${imagePageSize === 'a4' ? ' selected' : ''}`}
              onClick={() => setImagePageSize('a4')}
              disabled={isProcessing}
            >
              <div className="option-card-title">Fit to A4 Page</div>
              <div className="option-card-sub">Centered on standard A4 sheets</div>
            </button>
          </div>
        </div>
      );
    }

    if (tool.id === 'pdf-to-jpg' || tool.id === 'pdf-to-png') {
      const dpis = [
        { val: '100', title: 'Standard (100 DPI)', sub: 'Smaller image size' },
        { val: '150', title: 'High Quality (150 DPI)', sub: 'Recommended for reading' },
        { val: '220', title: 'Print Quality (220 DPI)', sub: 'Crisp high-res output' },
      ];
      return (
        <div className="options-panel">
          <span className="options-label">Image Resolution</span>
          <div className="option-cards">
            {dpis.map((d) => (
              <button
                key={d.val}
                type="button"
                className={`option-card-btn${imageDpi === d.val ? ' selected' : ''}`}
                onClick={() => setImageDpi(d.val)}
                disabled={isProcessing}
              >
                <div className="option-card-title">{d.title}</div>
                <div className="option-card-sub">{d.sub}</div>
              </button>
            ))}
          </div>
        </div>
      );
    }

    return null;
  };

  const savedPct =
    successResult &&
    tool.id === 'compress-pdf' &&
    successResult.originalSize > 0
      ? Math.round(
          ((successResult.originalSize - successResult.outputSize) /
            successResult.originalSize) *
            100
        )
      : null;

  return (
    <div className="workspace-wrap">
      <Link to="/tools" className="back-link">
        <ArrowLeft size={16} /> Back to All Tools
      </Link>

      <div className="workspace-card">
        <div className="workspace-header">
          <div className="workspace-icon">
            <ToolIcon name={tool.iconName} size={26} />
          </div>
          <div>
            <h1 className="workspace-title">{tool.name}</h1>
            <p className="workspace-desc">{tool.shortDesc}</p>
          </div>
        </div>

        <FileDropzone
          files={files}
          onFilesSelected={handleFilesSelected}
          onRemoveFile={handleRemoveFile}
          onClearAll={handleClearAll}
          onMoveFile={handleMoveFile}
          accept={tool.accept}
          allowedExtensions={tool.allowedExtensions}
          acceptedLabel={tool.acceptedLabel}
          multiple={tool.multiple}
          onValidationError={(msg) => setErrorMsg(msg)}
          disabled={isProcessing}
        />

        {files.length > 0 && renderToolOptions()}

        <div
          style={{
            marginTop: '22px',
            display: 'flex',
            flexWrap: 'wrap',
            gap: '12px',
            alignItems: 'center',
          }}
        >
          <button
            type="button"
            className="btn btn-primary btn-lg"
            onClick={handleProcess}
            disabled={isProcessing || files.length < tool.minFiles}
          >
            {isProcessing ? (
              <Loader2 size={18} className="spin" />
            ) : (
              <Play size={18} />
            )}
            {isProcessing ? 'Processing...' : tool.buttonLabel}
          </button>

          {files.length > 0 && (
            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleClearAll}
              disabled={isProcessing}
            >
              <RefreshCw size={16} />
              Reset Workspace
            </button>
          )}
        </div>

        {isProcessing && (
          <div className="progress-box" aria-live="polite">
            <div className="progress-row">
              <span style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Loader2 size={16} className="spin" color="var(--primary)" />
                {stageText}
              </span>
              <span>{uploadProgress}%</span>
            </div>
            <div className="progress-track">
              <div className="progress-fill" style={{ width: `${uploadProgress}%` }} />
            </div>
          </div>
        )}

        {errorMsg && (
          <div className="alert alert-error" role="alert">
            <AlertCircle size={20} style={{ flexShrink: 0, marginTop: 2 }} />
            <span>{errorMsg}</span>
          </div>
        )}

        {successResult && (
          <div className="result-panel" role="status">
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '12px' }}>
              <CheckCircle2
                size={24}
                style={{ color: 'var(--success-text)', flexShrink: 0, marginTop: 2 }}
              />
              <div>
                <div style={{ fontWeight: 700, fontSize: '1.02rem', color: 'var(--success-text)' }}>
                  Processing Completed Successfully!
                </div>
                <div style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', marginTop: 4 }}>
                  Output file: <strong>{successResult.filename}</strong> ({formatBytes(successResult.outputSize)})
                  {savedPct !== null && (
                    <span>
                      {' '}
                      &middot; Original: {formatBytes(successResult.originalSize)} (
                      {savedPct > 0 ? `${savedPct}% smaller` : 'already optimal'})
                    </span>
                  )}
                  {successResult.deletedPages && (
                    <span>
                      {' '}
                      &middot; Deleted {successResult.deletedPages} page(s), {successResult.remainingPages} remaining
                    </span>
                  )}
                </div>
              </div>
            </div>

            <a
              href={successResult.url}
              download={successResult.filename}
              className="btn btn-primary"
            >
              <Download size={17} />
              Download File
            </a>
          </div>
        )}

        {pdfInfoResult && (
          <div style={{ marginTop: '24px' }}>
            <div className="alert alert-success" role="status" style={{ marginTop: 0 }}>
              <CheckCircle2 size={20} style={{ flexShrink: 0 }} />
              <span>PDF document inspected successfully.</span>
            </div>

            <div className="info-grid">
              <div className="info-stat-card">
                <div className="info-stat-label">File Name</div>
                <div className="info-stat-value">{pdfInfoResult.filename}</div>
              </div>
              <div className="info-stat-card">
                <div className="info-stat-label">File Size</div>
                <div className="info-stat-value">
                  {formatBytes(pdfInfoResult.file_size_bytes)}
                </div>
              </div>
              <div className="info-stat-card">
                <div className="info-stat-label">Total Pages</div>
                <div className="info-stat-value">{pdfInfoResult.page_count}</div>
              </div>
              <div className="info-stat-card">
                <div className="info-stat-label">Security</div>
                <div className="info-stat-value">
                  {pdfInfoResult.is_encrypted ? 'Password Protected' : 'Unencrypted'}
                </div>
              </div>
              {pdfInfoResult.first_page_dimensions && (
                <div className="info-stat-card">
                  <div className="info-stat-label">Page Size</div>
                  <div className="info-stat-value">
                    {pdfInfoResult.first_page_dimensions.width_in}&quot; &times;{' '}
                    {pdfInfoResult.first_page_dimensions.height_in}&quot;
                  </div>
                </div>
              )}
              {pdfInfoResult.metadata?.title && (
                <div className="info-stat-card">
                  <div className="info-stat-label">Title</div>
                  <div className="info-stat-value">{pdfInfoResult.metadata.title}</div>
                </div>
              )}
              {pdfInfoResult.metadata?.author && (
                <div className="info-stat-card">
                  <div className="info-stat-label">Author</div>
                  <div className="info-stat-value">{pdfInfoResult.metadata.author}</div>
                </div>
              )}
              {pdfInfoResult.metadata?.producer && (
                <div className="info-stat-card">
                  <div className="info-stat-label">PDF Producer</div>
                  <div className="info-stat-value">{pdfInfoResult.metadata.producer}</div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
