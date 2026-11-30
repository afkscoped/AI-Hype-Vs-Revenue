FROM node:24-slim
WORKDIR /web
ENV NEXT_TELEMETRY_DISABLED=1
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build
CMD ["npm", "run", "start", "--", "--hostname", "0.0.0.0", "--port", "3000"]
