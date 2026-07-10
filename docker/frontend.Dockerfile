# Stage 1: Build Vite React project
FROM node:20-alpine AS build

WORKDIR /app

# Install dependencies first for caching
COPY frontend/package*.json ./
RUN npm install

# Copy source and config files
COPY frontend/ ./

# Build production bundle
RUN npm run build

# Stage 2: Serve using Nginx
FROM nginx:alpine

# Copy HTML bundle to Nginx serve directory
COPY --from=build /app/dist /usr/share/nginx/html

# Expose HTTP port
EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
