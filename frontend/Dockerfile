FROM node:22-bookworm-slim
WORKDIR /app
RUN chown node:node /app
USER node
COPY --chown=node:node package*.json ./
RUN npm ci --no-audit --no-fund
COPY --chown=node:node . .
ENV NG_CLI_ANALYTICS=false
CMD ["npm","start","--","--host","0.0.0.0","--poll","1500"]
