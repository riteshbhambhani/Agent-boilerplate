# Frontend Dockerfile
FROM node:22-alpine AS base
WORKDIR /app

# Install deps
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install --no-audit --no-fund

# Build
COPY frontend ./
RUN npm run build

# Serve static build with a small web server
FROM node:22-alpine AS runner
WORKDIR /app
RUN npm install -g serve
COPY --from=base /app/dist ./dist
# Default port for vite preview/serve
EXPOSE 5173
CMD ["serve", "-s", "dist", "-l", "5173"]
