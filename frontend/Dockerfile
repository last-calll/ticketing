# Use the latest LTS version of Node
FROM node:25.8-slim AS base

# 1. Setup environment variables
# Set the environment to development
ENV NODE_ENV=development

WORKDIR /app

# 2. Copy only package files first to leverage Docker layer caching
# This ensures 'npm install' only runs if dependencies change
COPY package.json package-lock.json ./

# 3. Install dependencies
# --frozen-lockfile is the npm equivalent of 'uv sync --frozen'
# We use 'npm ci' for faster, more reliable installs in CI/containers
RUN npm ci

# 4. Copy the rest of the application source code
COPY . .

# 5. Vite by default listens on 5173
EXPOSE 5173

# 6. Run the Vite dev server
# --host 0.0.0.0 is REQUIRED for Vite to be accessible from outside the container
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
