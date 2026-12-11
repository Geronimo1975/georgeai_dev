import fs from "node:fs";
import path from "node:path";
import cookieParser from "cookie-parser";
import express from "express";
import { copyFor, languageForHost } from "./src/copy.js";
import { authRouter } from "./src/routes/auth.js";
import { consoleApiRouter, consolePageRouter } from "./src/routes/console.js";
import { ensureCsrfCookie } from "./src/store.js";

const ROOT_DIR = process.cwd();
const PORT = Number(process.env.PORT) || 3000;
const HOST = "0.0.0.0";

const app = express();
app.set("trust proxy", true);
app.set("view engine", "ejs");
app.set("views", path.join(ROOT_DIR, "views"));

app.use(express.json({ limit: "2mb" }));
app.use(express.urlencoded({ extended: false }));
app.use(cookieParser());

app.get("/healthz", (_req, res) => {
  res.type("text/plain").send("ok\n");
});

// Site root: GeorgeAI Console landing (English on georgeai.dev, German on georgeai.de)
app.get("/", (req, res) => {
  ensureCsrfCookie(req, res);
  const t = copyFor(req);
  res.setHeader("Content-Language", t.lang);
  return res.render("console/landing", { t });
});

// APIs
app.use("/api/auth", authRouter);
app.use("/api/console/v1", consoleApiRouter);

// Console SPA & passwordless sign-in pages
app.use("/console", consolePageRouter);

// Legacy export auth/audit/analytics scripts
app.get("/auth.js", (_req, res) => {
  const file = path.join(ROOT_DIR, "backend", "assets", "auth.js");
  if (!fs.existsSync(file)) return res.status(404).end();
  return res.type("application/javascript").sendFile(file);
});

app.get("/audit.js", (_req, res) => {
  const file = path.join(ROOT_DIR, "backend", "assets", "audit.js");
  if (!fs.existsSync(file)) return res.status(404).end();
  return res.type("application/javascript").sendFile(file);
});

app.get("/analytics.js", (_req, res) => {
  const file = path.join(ROOT_DIR, "backend", "assets", "analytics.js");
  if (!fs.existsSync(file)) return res.status(404).end();
  return res.type("application/javascript").sendFile(file);
});

// Host-aware SEO endpoints
app.get("/robots.txt", (req, res) => {
  const variant = languageForHost(req.get("host")) === "de" ? "-de" : "";
  const file = path.join(ROOT_DIR, "public", `robots${variant}.txt`);
  if (!fs.existsSync(file)) return res.status(404).end();
  return res.type("text/plain").sendFile(file);
});

app.get("/sitemap.xml", (req, res) => {
  const variant = languageForHost(req.get("host")) === "de" ? "-de" : "";
  const file = path.join(ROOT_DIR, "public", `sitemap${variant}.xml`);
  if (!fs.existsSync(file)) return res.status(404).end();
  return res.type("application/xml").sendFile(file);
});

// Classic static portfolio export
app.get("/index.html", (_req, res) => {
  const file = path.join(ROOT_DIR, "exports", "GeorgeAI - Portfolio.html");
  if (!fs.existsSync(file)) return res.status(404).send("Not found");
  return res.type("text/html").sendFile(file);
});

// Static assets
app.use("/static", express.static(path.join(ROOT_DIR, "backend", "console", "static")));
app.get("/assets/fonts.css", (_req, res) => {
  res.sendFile(path.join(ROOT_DIR, "seo", "vendor", "fonts.css"));
});
app.use("/assets/fonts", express.static(path.join(ROOT_DIR, "seo", "vendor", "fonts")));
app.use("/assets/icons", express.static(path.join(ROOT_DIR, "seo", "vendor", "icons")));
app.use("/assets/js", express.static(path.join(ROOT_DIR, "seo", "vendor", "js")));
app.use("/assets/mock", express.static(path.join(ROOT_DIR, "images", "mock")));
app.use("/assets", express.static(path.join(ROOT_DIR, "seo", "assets")));
app.use("/cinematic", express.static(path.join(ROOT_DIR, "pages", "cinematic")));
app.use("/pricing", express.static(path.join(ROOT_DIR, "pages", "pricing")));
app.use("/media", express.static(path.join(ROOT_DIR, "Media")));
app.use(express.static(path.join(ROOT_DIR, "public")));

app.listen(PORT, HOST, () => {
  console.log(`GeorgeAI server listening on http://${HOST}:${PORT}`);
});
