FROM node:22-alpine AS build

WORKDIR /app

# Evita o download dos navegadores do Playwright na imagem de runtime.
ENV PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1

# Build determinista: usa o lockfile (npm ci) em vez de npm install.
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

ARG NEXT_PUBLIC_API_URL=http://localhost:8000
ARG NEXT_PUBLIC_API_V1_PREFIX=/api/v1
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL NEXT_PUBLIC_API_V1_PREFIX=$NEXT_PUBLIC_API_V1_PREFIX NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM node:22-alpine AS runtime
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
COPY --from=build --chown=node:node /app/public ./public
USER node

EXPOSE 3000

CMD ["node", "server.js"]
