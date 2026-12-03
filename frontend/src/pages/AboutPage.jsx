import { Award, Code2, Cpu, Layers, ShieldCheck, Zap } from 'lucide-react';

export default function AboutPage() {
  const technologies = [
    'React.js',
    'HTML5 & CSS3',
    'JavaScript (ES6+)',
    'Python 3',
    'Flask Framework',
    'pypdf',
    'PyMuPDF (fitz)',
    'pdf2docx',
    'Pillow (PIL)',
    'python-docx',
    'openpyxl',
    'ReportLab',
  ];

  const features = [
    'Convert between PDF, Word (.docx), Excel (.xlsx), JPG, and PNG formats.',
    'Merge multiple PDFs into one document and reorder files before merging.',
    'Split PDFs by extracting specific page ranges or exporting every page.',
    'Compress PDFs with Low, Medium, and High compression presets.',
    'Rotate pages by 90, 180, or 270 degrees and delete unwanted pages.',
    'Protect confidential PDFs using AES-256 password encryption.',
    'Inspect PDF file name, size, page count, dimensions, and metadata.',
    'Automatic temporary file cleanup and 150 MB upload protection.',
  ];

  return (
    <div>
      <section className="page-header-banner">
        <div className="container">
          <h1>About PDF Converter</h1>
          <p>
            PDF Converter is a simple document management platform developed as a college mini project. It helps users convert, organize, and manage PDF documents using an easy-to-use interface.
          </p>
        </div>
      </section>

      <section className="section">
        <div className="container" style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          <div className="two-col-grid">
            <div className="content-card">
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '12px' }}>
                <div className="tool-icon-box" style={{ width: 40, height: 40 }}>
                  <Award size={20} />
                </div>
                <h2 style={{ margin: 0, fontSize: '1.25rem' }}>Project Objective</h2>
              </div>
              <p style={{ margin: 0, color: 'var(--text-secondary)' }}>
                The objective of <strong>PDF Converter – All-in-One PDF Tools</strong> is to provide students, educators, and professionals with a fast, responsive, and reliable web application for everyday document tasks without needing bloated desktop software. Built as a B.Tech college mini project, it demonstrates full-stack integration between a modern React frontend and a modular Python Flask document-processing backend.
              </p>
            </div>

            <div className="content-card">
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '12px' }}>
                <div className="tool-icon-box" style={{ width: 40, height: 40 }}>
                  <Code2 size={20} />
                </div>
                <h2 style={{ margin: 0, fontSize: '1.25rem' }}>Technologies Used</h2>
              </div>
              <p style={{ margin: '0 0 12px', color: 'var(--text-secondary)' }}>
                Powered by modern web standards and specialized Python PDF processing libraries:
              </p>
              <div className="tech-pill-grid">
                {technologies.map((tech) => (
                  <span className="tech-pill" key={tech}>
                    {tech}
                  </span>
                ))}
              </div>
            </div>
          </div>

          <div className="content-card">
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '16px' }}>
              <div className="tool-icon-box" style={{ width: 40, height: 40 }}>
                <Layers size={20} />
              </div>
              <h2 style={{ margin: 0, fontSize: '1.25rem' }}>Main Features</h2>
            </div>

            <div className="two-col-grid" style={{ gap: '12px 24px' }}>
              {features.map((feat) => (
                <div key={feat} style={{ display: 'flex', alignItems: 'flex-start', gap: '10px' }}>
                  <Zap size={17} color="var(--primary)" style={{ marginTop: 4, flexShrink: 0 }} />
                  <span style={{ color: 'var(--text-secondary)', fontSize: '0.95rem' }}>{feat}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="two-col-grid">
            <div className="content-card" style={{ display: 'flex', gap: '14px', alignItems: 'flex-start' }}>
              <div className="tool-icon-box" style={{ width: 42, height: 42, flexShrink: 0 }}>
                <ShieldCheck size={20} />
              </div>
              <div>
                <h3 style={{ margin: '0 0 6px', fontSize: '1.08rem' }}>Privacy &amp; Temporary Storage</h3>
                <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.94rem' }}>
                  Uploaded documents are validated, processed in isolated temporary folders, and deleted automatically immediately after processing. No files are stored permanently.
                </p>
              </div>
            </div>

            <div className="content-card" style={{ display: 'flex', gap: '14px', alignItems: 'flex-start' }}>
              <div className="tool-icon-box" style={{ width: 42, height: 42, flexShrink: 0 }}>
                <Cpu size={20} />
              </div>
              <div>
                <h3 style={{ margin: '0 0 6px', fontSize: '1.08rem' }}>Modular REST Architecture</h3>
                <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.94rem' }}>
                  Each PDF conversion and management tool connects to its own dedicated Flask API endpoint with strict file-type validation, error handling, and 150 MB upload limits.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
