export const MAX_FILE_SIZE_MB = 150;
export const MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024;

export const TOOLS = [
  // 6 PDF Conversion Tools
  {
    id: 'pdf-to-word',
    name: 'PDF to Word',
    category: 'convert',
    popular: true,
    shortDesc: 'Convert PDF documents into editable DOCX files with preserved formatting.',
    endpoint: '/api/pdf-to-word',
    accept: '.pdf,application/pdf',
    allowedExtensions: ['pdf'],
    acceptedLabel: 'PDF (.pdf)',
    multiple: false,
    minFiles: 1,
    iconName: 'FileText',
    buttonLabel: 'Convert to Word',
    outputType: 'file',
  },
  {
    id: 'word-to-pdf',
    name: 'Word to PDF',
    category: 'convert',
    popular: true,
    shortDesc: 'Convert Word (.docx) documents into clean, shareable PDF files.',
    endpoint: '/api/word-to-pdf',
    accept: '.docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    allowedExtensions: ['docx'],
    acceptedLabel: 'Word (.docx)',
    multiple: false,
    minFiles: 1,
    iconName: 'FileType2',
    buttonLabel: 'Convert to PDF',
    outputType: 'file',
  },
  {
    id: 'jpg-to-pdf',
    name: 'JPG to PDF',
    category: 'convert',
    popular: true,
    shortDesc: 'Convert one or multiple JPG and PNG images into a single PDF document.',
    endpoint: '/api/jpg-to-pdf',
    accept: '.jpg,.jpeg,.png,image/jpeg,image/png',
    allowedExtensions: ['jpg', 'jpeg', 'png'],
    acceptedLabel: 'Images (.jpg, .jpeg, .png)',
    multiple: true,
    minFiles: 1,
    iconName: 'ImagePlus',
    buttonLabel: 'Convert to PDF',
    outputType: 'file',
  },
  {
    id: 'pdf-to-jpg',
    name: 'PDF to JPG',
    category: 'convert',
    popular: false,
    shortDesc: 'Render each PDF page into a crisp, high-resolution JPG image.',
    endpoint: '/api/pdf-to-jpg',
    accept: '.pdf,application/pdf',
    allowedExtensions: ['pdf'],
    acceptedLabel: 'PDF (.pdf)',
    multiple: false,
    minFiles: 1,
    iconName: 'Image',
    buttonLabel: 'Convert to JPG',
    outputType: 'file',
  },
  {
    id: 'pdf-to-png',
    name: 'PDF to PNG',
    category: 'convert',
    popular: false,
    shortDesc: 'Export PDF pages as lossless PNG images (ZIP archive for multi-page PDFs).',
    endpoint: '/api/pdf-to-png',
    accept: '.pdf,application/pdf',
    allowedExtensions: ['pdf'],
    acceptedLabel: 'PDF (.pdf)',
    multiple: false,
    minFiles: 1,
    iconName: 'Images',
    buttonLabel: 'Convert to PNG',
    outputType: 'file',
  },
  {
    id: 'excel-to-pdf',
    name: 'Excel to PDF',
    category: 'convert',
    popular: false,
    shortDesc: 'Convert Excel spreadsheets (.xlsx) into neatly formatted PDF tables.',
    endpoint: '/api/excel-to-pdf',
    accept: '.xlsx,.xlsm,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    allowedExtensions: ['xlsx', 'xlsm'],
    acceptedLabel: 'Excel (.xlsx, .xlsm)',
    multiple: false,
    minFiles: 1,
    iconName: 'Table2',
    buttonLabel: 'Convert to PDF',
    outputType: 'file',
  },

  // 7 PDF Management Tools
  {
    id: 'merge-pdf',
    name: 'Merge PDF',
    category: 'manage',
    popular: true,
    shortDesc: 'Combine multiple PDF documents into a single unified PDF in your chosen order.',
    endpoint: '/api/merge-pdf',
    accept: '.pdf,application/pdf',
    allowedExtensions: ['pdf'],
    acceptedLabel: 'Multiple PDFs (.pdf)',
    multiple: true,
    minFiles: 2,
    iconName: 'Combine',
    buttonLabel: 'Merge PDFs',
    outputType: 'file',
  },
  {
    id: 'split-pdf',
    name: 'Split PDF',
    category: 'manage',
    popular: true,
    shortDesc: 'Extract specific page ranges or split every page into separate PDF files.',
    endpoint: '/api/split-pdf',
    accept: '.pdf,application/pdf',
    allowedExtensions: ['pdf'],
    acceptedLabel: 'PDF (.pdf)',
    multiple: false,
    minFiles: 1,
    iconName: 'Scissors',
    buttonLabel: 'Split PDF',
    outputType: 'file',
  },
  {
    id: 'compress-pdf',
    name: 'Compress PDF',
    category: 'manage',
    popular: true,
    shortDesc: 'Reduce PDF file size with Low, Medium, or High compression levels.',
    endpoint: '/api/compress-pdf',
    accept: '.pdf,application/pdf',
    allowedExtensions: ['pdf'],
    acceptedLabel: 'PDF (.pdf)',
    multiple: false,
    minFiles: 1,
    iconName: 'Minimize2',
    buttonLabel: 'Compress PDF',
    outputType: 'file',
  },
  {
    id: 'rotate-pdf',
    name: 'Rotate PDF',
    category: 'manage',
    popular: false,
    shortDesc: 'Rotate all or selected PDF pages by 90, 180, or 270 degrees clockwise.',
    endpoint: '/api/rotate-pdf',
    accept: '.pdf,application/pdf',
    allowedExtensions: ['pdf'],
    acceptedLabel: 'PDF (.pdf)',
    multiple: false,
    minFiles: 1,
    iconName: 'RotateCw',
    buttonLabel: 'Rotate PDF',
    outputType: 'file',
  },
  {
    id: 'delete-pages',
    name: 'Delete PDF Pages',
    category: 'manage',
    popular: false,
    shortDesc: 'Select and remove unwanted pages from your PDF document effortlessly.',
    endpoint: '/api/delete-pages',
    accept: '.pdf,application/pdf',
    allowedExtensions: ['pdf'],
    acceptedLabel: 'PDF (.pdf)',
    multiple: false,
    minFiles: 1,
    iconName: 'Trash2',
    buttonLabel: 'Delete Pages',
    outputType: 'file',
  },
  {
    id: 'protect-pdf',
    name: 'Protect PDF',
    category: 'manage',
    popular: true,
    shortDesc: 'Secure sensitive PDF documents with strong AES-256 password encryption.',
    endpoint: '/api/protect-pdf',
    accept: '.pdf,application/pdf',
    allowedExtensions: ['pdf'],
    acceptedLabel: 'PDF (.pdf)',
    multiple: false,
    minFiles: 1,
    iconName: 'Lock',
    buttonLabel: 'Protect PDF',
    outputType: 'file',
  },
  {
    id: 'pdf-info',
    name: 'PDF Information',
    category: 'manage',
    popular: true,
    shortDesc: 'Inspect file name, file size, total page count, dimensions, and metadata.',
    endpoint: '/api/pdf-info',
    accept: '.pdf,application/pdf',
    allowedExtensions: ['pdf'],
    acceptedLabel: 'PDF (.pdf)',
    multiple: false,
    minFiles: 1,
    iconName: 'Info',
    buttonLabel: 'Inspect PDF',
    outputType: 'info',
  },
];

export function getToolById(id) {
  return TOOLS.find((t) => t.id === id);
}

export function getSuggestedToolsForExtension(ext) {
  const cleanExt = (ext || '').toLowerCase();
  if (cleanExt === 'pdf') {
    return TOOLS.filter((t) => t.allowedExtensions.includes('pdf'));
  }
  if (cleanExt === 'docx') {
    return TOOLS.filter((t) => t.id === 'word-to-pdf');
  }
  if (cleanExt === 'xlsx' || cleanExt === 'xlsm') {
    return TOOLS.filter((t) => t.id === 'excel-to-pdf');
  }
  if (['jpg', 'jpeg', 'png'].includes(cleanExt)) {
    return TOOLS.filter((t) => t.id === 'jpg-to-pdf');
  }
  return [];
}

export function formatBytes(bytes) {
  if (bytes === 0) return '0 B';
  if (!bytes || Number.isNaN(bytes)) return '—';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(2))} ${sizes[i]}`;
}
