# NEXUS — Frontend Application

This directory contains the Single Page Application (SPA) for the **NEXUS Secure Enterprise Knowledge Retrieval System**.

## Tech Stack
- **Framework**: React 19
- **Bundler & Dev Server**: Vite 7
- **Styling**: Tailwind CSS 3
- **Icons**: Lucide React
- **HTTP Client**: Axios & Fetch API (with Server-Sent Events / streaming reader)

## Features
- **Neural Chat Interface**: Interactive AI conversation with real-time text streaming and clickable source citation chips.
- **Knowledge Base Management**: Multi-format document uploader (PDF, DOCX, TXT, PPTX, XLSX, XLS) with folder selection and deletion controls.
- **Role-Based Views**: Dynamic UI adaptation based on server-verified roles (`manager` vs `employee`).
- **Team Management**: User account creation and management for administrators.
- **Audit Log Viewer**: Real-time inspection of institutional AI query logs.
- **Session Export**: Export chat sessions to local text files.

## Available Scripts

In this directory, you can run:

```bash
# Install dependencies
npm install

# Start development server on http://localhost:5173/
npm run dev

# Run ESLint validation
npm run lint

# Build production bundle into dist/
npm run build

# Preview production build locally
npm run preview
```

## API Configuration
By default, the frontend dynamically targets the host:
- When running under Vite dev mode (`localhost:5173`), API calls target `http://127.0.0.1:5001`.
- When served directly by Flask from `dist/` on port 5001, API calls use relative paths.
- To configure an explicit API backend, set the environment variable:
  ```env
  VITE_API_BASE=http://your-backend-host:5001
  ```
