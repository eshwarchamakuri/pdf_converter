# PDF Converter – All-in-One PDF Tools

A full-stack, modern, responsive **PDF Converter & Management** web application built for a B.Tech college mini project using **React.js** (Vite) on the frontend and **Python + Flask** on the backend.

---

## Features

### PDF Conversion Tools
1. **PDF to Word** – Convert `.pdf` documents into editable `.docx` files (`pdf2docx`).
2. **Word to PDF** – Convert `.docx` documents into `.pdf` files (`python-docx` + `ReportLab`, or LibreOffice if installed).
3. **JPG to PDF** – Convert single or multiple `.jpg` / `.jpeg` / `.png` images into a `.pdf` (`Pillow`).
4. **PDF to JPG** – Render PDF pages into high-resolution `.jpg` images (`PyMuPDF` + `Pillow`).
5. **PDF to PNG** – Export PDF pages as lossless `.png` images (`PyMuPDF` + `Pillow`).
6. **Excel to PDF** – Convert `.xlsx` / `.xlsm` spreadsheets into formatted `.pdf` tables (`openpyxl` + `ReportLab`, or LibreOffice if installed).

### PDF Management Tools
1. **Merge PDF** – Combine multiple PDF files into one document with file reordering (`pypdf`).
2. **Split PDF** – Extract specific page ranges or split every page into separate PDFs (`pypdf`).
3. **Compress PDF** – Reduce PDF file size with Low, Medium, and High compression presets (`PyMuPDF`).
4. **Rotate PDF** – Rotate all or selected pages by 90°, 180°, or 270° (`pypdf`).
5. **Delete PDF Pages** – Remove unwanted pages from a PDF (`pypdf`).
6. **Protect PDF** – Encrypt PDF documents with an AES-256 password (`pypdf`).
7. **PDF Information** – Inspect file name, size, page count, dimensions, and metadata (`pypdf` / `PyMuPDF`).

### Additional Highlights
- Clean white and light-blue dashboard UI with **Light Mode & Dark Mode** toggle.
- Drag-and-drop uploads with client & server validation (150 MB max limit, magic-byte & content checks).
- Upload progress indicator and processing status feedback.
- Temporary storage (`backend/uploads/` and `backend/outputs/`) with automatic file cleanup immediately after processing/download.
- Responsive layout across desktop, laptop, tablet, and mobile screens.

---

## Project Folder Structure

```text
pdf converter project/
├── backend/
│   ├── app.py
│   ├── requirements.txt
│   ├── routes/
│   │   ├── conversion_routes.py
│   │   └── management_routes.py
│   ├── services/
│   │   ├── conversion_service.py
│   │   ├── management_service.py
│   │   └── file_utils.py
│   ├── uploads/
│   └── outputs/
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── components/
│       ├── data/
│       ├── pages/
│       ├── styles/
│       ├── App.jsx
│       └── main.jsx
└── README.md
```

---

## Prerequisites

- **Python 3.10+**
- **Node.js 18+** & **npm**
- *(Optional)* **LibreOffice**: Word to PDF and Excel to PDF work out-of-the-box using pure-Python (`python-docx`, `openpyxl`, `reportlab`). If you install [LibreOffice](https://www.libreoffice.org/) (`soffice` in PATH or default `Program Files`), the backend automatically uses it for even higher layout fidelity on complex Office documents.

---

## How to Run Locally

### 1. Start the Flask Backend

Open a terminal in the project root:

```powershell
cd backend
.\.venv\Scripts\python.exe app.py
```

*(If creating a fresh virtual environment on another machine:)*
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

The backend runs at **http://127.0.0.1:5000**.

### 2. Start the React Frontend

Open a second terminal in the project root:

```powershell
cd frontend
npm.cmd install   # only needed the first time
npm.cmd run dev
```

*(If PowerShell allows scripts on your system, `npm install` and `npm run dev` also work.)*

Open **http://localhost:5173** in your browser. Vite proxies `/api/*` requests directly to the Flask backend on port `5000`.
