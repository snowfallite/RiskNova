# ── Stage 1: Build ──────────────────────────────────────────────────────────
# Context: project root (.dockerignore override: front/Dockerfile.dockerignore)
FROM node:20-alpine AS builder

WORKDIR /app

# Install deps (cache layer)
COPY front/package.json front/package-lock.json* ./front/
RUN cd front && (npm install --frozen-lockfile 2>/dev/null || npm install)

# Copy front sources and sibling pics/ (needed for vite publicDir: ../pics)
COPY front/ ./front/
COPY pics/ ./pics/

RUN cd front && npm run build

# ── Stage 2: Serve with nginx ────────────────────────────────────────────────
FROM nginx:alpine AS runner

# Remove default config
RUN rm /etc/nginx/conf.d/default.conf

# Copy nginx config from builder (avoids context dependency in runner stage)
COPY --from=builder /app/front/nginx.conf /etc/nginx/conf.d/default.conf

# Copy built assets (includes logo.png copied from pics/ by vite publicDir)
COPY --from=builder /app/front/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
