# SYNTHETIC workshop sample app with planted security findings. Not a real product; never deploy it.
FROM node:20-alpine
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev --ignore-scripts
COPY src ./src
EXPOSE 8080
CMD ["node", "src/server.js"]
