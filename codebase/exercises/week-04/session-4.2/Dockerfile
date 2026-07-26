# NAIVE, BLOATED Dockerfile -- this is the "before" you're rewriting.
# It builds and runs correctly. That's exactly the trap: it "works,"
# and still has every problem this session's lesson described.
FROM node:20
WORKDIR /app
COPY app/ .
RUN npm install
RUN npm install -g typescript
RUN npm run build
EXPOSE 3000
CMD ["node", "dist/index.js"]
