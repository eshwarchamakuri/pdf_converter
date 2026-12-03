import { useRef, useState } from 'react';
import { ArrowDown, ArrowUp, FileText, Trash2, UploadCloud, X } from 'lucide-react';
import { MAX_FILE_SIZE_BYTES, MAX_FILE_SIZE_MB, formatBytes } from '../data/tools';

export default function FileDropzone({
  files,
  onFilesSelected,
  onRemoveFile,
  onClearAll,
  onMoveFile,
  accept,
  allowedExtensions,
  acceptedLabel,
  multiple = false,
  onValidationError,
  disabled = false,
}) {
  const inputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);

  const validateAndEmit = (incomingFileList) => {
    const incoming = Array.from(incomingFileList || []);
    if (incoming.length === 0) return;

    const validFiles = [];
    for (const f of incoming) {
      const ext = f.name.includes('.') ? f.name.split('.').pop().toLowerCase() : '';
      if (allowedExtensions && !allowedExtensions.includes(ext)) {
        onValidationError?.(
          `Unsupported file "${f.name}". Allowed format(s): ${acceptedLabel}.`
        );
        return;
      }
      if (f.size === 0) {
        onValidationError?.(`File "${f.name}" is empty.`);
        return;
      }
      if (f.size > MAX_FILE_SIZE_BYTES) {
        onValidationError?.(
          `File "${f.name}" exceeds the ${MAX_FILE_SIZE_MB} MB maximum size limit.`
        );
        return;
      }
      validFiles.push(f);
    }

    onValidationError?.('');
    onFilesSelected(multiple ? [...files, ...validFiles] : [validFiles[0]]);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    if (disabled) return;
    validateAndEmit(e.dataTransfer.files);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (!disabled) setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  return (
    <div>
      <div
        className={`dropzone-card${isDragging ? ' dragging' : ''}`}
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={() => !disabled && inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if ((e.key === 'Enter' || e.key === ' ') && !disabled) {
            e.preventDefault();
            inputRef.current?.click();
          }
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept={accept}
          multiple={multiple}
          style={{ display: 'none' }}
          disabled={disabled}
          onChange={(e) => {
            validateAndEmit(e.target.files);
            e.target.value = '';
          }}
        />

        <div className="dropzone-icon">
          <UploadCloud size={28} />
        </div>
        <h3 className="dropzone-title">
          {multiple ? 'Drag & drop files here' : 'Drag & drop your file here'}
        </h3>
        <p className="dropzone-hint">or click to browse from your device</p>

        <button
          type="button"
          className="btn btn-primary"
          disabled={disabled}
          onClick={(e) => {
            e.stopPropagation();
            inputRef.current?.click();
          }}
        >
          {multiple ? 'Select Files' : 'Select File'}
        </button>

        <div className="dropzone-specs">
          <span className="spec-pill">Supported: {acceptedLabel}</span>
          <span className="spec-pill">Max Size: {MAX_FILE_SIZE_MB} MB</span>
        </div>
      </div>

      {files.length > 0 && (
        <div>
          <div className="file-list-header">
            <span style={{ fontWeight: 700, fontSize: '0.92rem' }}>
              Uploaded {files.length === 1 ? 'File' : `Files (${files.length})`}
            </span>
            <button
              type="button"
              className="btn btn-danger-ghost"
              onClick={onClearAll}
              disabled={disabled}
            >
              <Trash2 size={15} />
              Clear All Files
            </button>
          </div>

          <div className="file-list">
            {files.map((file, idx) => (
              <div className="file-item" key={`${file.name}-${file.size}-${idx}`}>
                <div className="file-item-info">
                  <FileText size={20} style={{ color: 'var(--primary)', flexShrink: 0 }} />
                  <div style={{ minWidth: 0 }}>
                    <div className="file-item-name" title={file.name}>
                      {file.name}
                    </div>
                    <div className="file-item-meta">{formatBytes(file.size)}</div>
                  </div>
                </div>

                <div className="file-item-actions">
                  {multiple && onMoveFile && files.length > 1 && (
                    <>
                      <button
                        type="button"
                        className="icon-btn"
                        disabled={disabled || idx === 0}
                        onClick={() => onMoveFile(idx, idx - 1)}
                        title="Move up"
                        aria-label="Move file up"
                      >
                        <ArrowUp size={15} />
                      </button>
                      <button
                        type="button"
                        className="icon-btn"
                        disabled={disabled || idx === files.length - 1}
                        onClick={() => onMoveFile(idx, idx + 1)}
                        title="Move down"
                        aria-label="Move file down"
                      >
                        <ArrowDown size={15} />
                      </button>
                    </>
                  )}
                  <button
                    type="button"
                    className="icon-btn danger"
                    disabled={disabled}
                    onClick={() => onRemoveFile(idx)}
                    title="Remove file"
                    aria-label={`Remove ${file.name}`}
                  >
                    <X size={16} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
