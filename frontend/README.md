# AI Frontend (React + Vite + TypeScript + Material UI)

This is a simple chatbot UI with a login screen. It talks to the FastAPI backend.

## Features
- Login screen with hardcoded credentials (admin / password123)
- Chat UI with message bubbles and auto-scroll
- Material UI theming and components
- Axios-based API client, configurable base URL via `VITE_API_BASE`

## Prerequisites
- Node.js 18+

## Setup
```bash
cd frontend
npm install
```

## Run Dev Server
```bash
npm run dev
```
The app will run at http://localhost:5173

If your backend is on a different origin, set:
```bash
# frontend/.env.local
VITE_API_BASE=http://localhost:8000
```

Also set `FRONTEND_ORIGIN=http://localhost:5173` in the backend environment to allow CORS.

## Build
```bash
npm run build
npm run preview
```

## Structure
```
frontend/
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts
└── src/
    ├── App.tsx
    ├── api.ts
    ├── main.tsx
    ├── pages/
    │   ├── Chat.tsx
    │   └── Login.tsx
    └── theme.ts
```

## Credentials
- Username: `admin`
- Password: `password123`

These are for demo purposes only. Replace with a proper auth mechanism for production.
