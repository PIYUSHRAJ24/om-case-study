# Use official lightweight Node.js LTS Alpine base image
FROM node:18-alpine

# Set production environment
ENV NODE_ENV=production

# Set working directory
WORKDIR /app

# Copy dependency definition files first for efficient layer caching
COPY package.json ./

# Install production dependencies only with clean install
RUN npm install --omit=dev --no-audit --no-fund

# Copy application source code
COPY express.js ./

# Set proper non-root file ownership for security
RUN chown -R node:node /app

# Switch to non-root user
USER node

# Expose internal container port
EXPOSE 4567

# Start the application
CMD ["node", "express.js"]