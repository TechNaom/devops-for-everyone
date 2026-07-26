# notification-worker -- a small Node.js queue-polling service that sends
# outbound notification emails. Builds and runs. Never security-reviewed.
# This is the Dockerfile the "notifications" team wants promoted to the
# production registry -- review it against your checklist.

FROM node:14

RUN apt-get update && apt-get install -y curl

RUN curl -fsSL https://get-notify-cli.example.com/install.sh | bash

WORKDIR /app

COPY . .

ENV API_KEY=REPLACE_ME_NOT_A_REAL_SECRET_5678

RUN npm install

CMD ["node", "worker.js"]
