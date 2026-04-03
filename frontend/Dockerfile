FROM node:20-alpine

WORKDIR /app

# Install dependencies
COPY package.json yarn.lock ./
RUN yarn install --frozen-lockfile

# Copy source
COPY . .

# Build
RUN yarn build

# Install serve
RUN yarn global add serve

# Expose port
EXPOSE 3000

# Run
CMD ["serve", "-s", "build", "-l", "3000"]
