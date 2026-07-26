import express, { Request, Response } from "express";

const app = express();
const port = process.env.PORT ? Number(process.env.PORT) : 3000;

app.get("/status", (_req: Request, res: Response) => {
  res.json({
    status: "ok",
    service: "hello-status-service",
    uptimeSeconds: process.uptime(),
  });
});

app.listen(port, () => {
  console.log(`hello-status-service listening on port ${port}`);
});
