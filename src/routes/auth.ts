import { Router } from "express";
import {
  authenticateUser,
  clearSession,
  createSession,
  ensureCsrfCookie,
  getSessionUser,
  signupUser,
  verifyCsrf,
} from "../store.js";

export const authRouter = Router();

function userState(user: { email: string; name: string }) {
  return { authenticated: true, email: user.email, name: user.name };
}

authRouter.get("/me", (req, res) => {
  ensureCsrfCookie(req, res);
  const user = getSessionUser(req);
  if (user) {
    return res.json(userState(user));
  }
  return res.json({ authenticated: false });
});

authRouter.post("/signup", (req, res) => {
  if (!verifyCsrf(req)) {
    return res.status(403).json({ detail: "CSRF Failed" });
  }
  const body = (req.body || {}) as Record<string, unknown>;
  const name = typeof body.name === "string" ? body.name : "";
  const email = typeof body.email === "string" ? body.email : "";
  const password = typeof body.password === "string" ? body.password : "";

  if (!email.trim() || !password) {
    return res.status(400).json({ error: "email_and_password_required" });
  }

  const result = signupUser(name, email, password);
  if (!result.ok) {
    const status = result.error === "email_taken" ? 409 : 400;
    return res.status(status).json({
      error: result.error,
      ...(result.detail ? { detail: result.detail } : {}),
    });
  }

  createSession(req, res, result.user, true);
  return res.status(201).json(userState(result.user));
});

authRouter.post("/login", (req, res) => {
  if (!verifyCsrf(req)) {
    return res.status(403).json({ detail: "CSRF Failed" });
  }
  const body = (req.body || {}) as Record<string, unknown>;
  const email = typeof body.email === "string" ? body.email : "";
  const password = typeof body.password === "string" ? body.password : "";
  const remember = Boolean(body.remember);

  if (!email.trim() || !password) {
    return res.status(400).json({ error: "email_and_password_required" });
  }

  const user = authenticateUser(email, password);
  if (!user) {
    return res.status(401).json({ error: "invalid_credentials" });
  }

  createSession(req, res, user, remember);
  return res.json(userState(user));
});

authRouter.post("/logout", (req, res) => {
  if (!verifyCsrf(req)) {
    return res.status(403).json({ detail: "CSRF Failed" });
  }
  clearSession(req, res);
  return res.json({ authenticated: false });
});
