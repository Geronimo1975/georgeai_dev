import crypto from "node:crypto";
import { Router, type NextFunction, type Request, type Response } from "express";
import { copyFor } from "../copy.js";
import * as llm from "../llm.js";
import {
  clearSession,
  convJson,
  ConversationTree,
  countUserStyles,
  createAttemptToken,
  createConversation,
  createMessage,
  createSession,
  createUserStyle,
  deleteConversation,
  deleteStyle,
  ensureCsrfCookie,
  getAssistantMessageForUser,
  getAttemptDemoCode,
  getOwnConversation,
  getPrefsForUser,
  getSessionUser,
  getVisibleStyle,
  issueLoginCode,
  isValidEmail,
  listConversationsForUser,
  MAX_STYLES,
  msgJson,
  normalizeEmail,
  prefsJson,
  searchUserConversations,
  setMessageFeedback,
  styleJson,
  styleUsableBy,
  updateAttemptDemoCode,
  updateUserName,
  type User,
  verifyAttemptToken,
  verifyCsrf,
  verifyLoginCode,
  visibleStylesForUser,
} from "../store.js";

const MAX_MESSAGE_CHARS = 100_000;

function safeNext(value?: unknown): string {
  if (typeof value === "string" && value.startsWith("/") && !value.startsWith("//")) {
    return value;
  }
  return "/console/";
}

function clientIp(req: Request): string | null {
  return req.get("x-real-ip") || req.ip || null;
}

function apiError(res: Response, status: number, type: string, message: string) {
  return res.status(status).json({ error: { type, message } });
}

function requireApiUser(req: Request, res: Response, next: NextFunction) {
  const user = getSessionUser(req);
  if (!user) {
    return apiError(res, 401, "authentication_error", "Sign in to use the console.");
  }
  (req as Request & { user: User }).user = user;
  if (["POST", "PATCH", "PUT", "DELETE"].includes(req.method) && !verifyCsrf(req)) {
    return apiError(res, 403, "csrf_error", "CSRF verification failed.");
  }
  return next();
}

function authedUser(req: Request): User {
  return (req as Request & { user: User }).user;
}

// ---------------------------------------------------------------------------
// Console Page Router (/console/*)
// ---------------------------------------------------------------------------
export const consolePageRouter = Router();

consolePageRouter.get(["/login", "/login/"], (req, res) => {
  const user = getSessionUser(req);
  const nxt = safeNext(req.query.next);
  if (user) return res.redirect(nxt);
  const t = copyFor(req);
  const csrfToken = ensureCsrfCookie(req, res);
  return res.render("console/login", {
    t,
    email: "",
    error: "",
    nextUrl: nxt,
    csrfToken,
  });
});

consolePageRouter.post(["/login", "/login/"], (req, res) => {
  const t = copyFor(req);
  const csrfToken = ensureCsrfCookie(req, res);
  const nxt = safeNext(req.body?.next || req.query.next);
  const email = normalizeEmail(String(req.body?.email || ""));

  if (!isValidEmail(email)) {
    return res.status(400).render("console/login", {
      t,
      email,
      error: t.err_email,
      nextUrl: nxt,
      csrfToken,
    });
  }

  const issued = issueLoginCode(email, clientIp(req));
  if (!issued.ok) {
    return res.status(429).render("console/login", {
      t,
      email,
      error: t.err_rate,
      nextUrl: nxt,
      csrfToken,
    });
  }

  console.log(`[GeorgeAI Console] Login code for ${email}: ${issued.code}`);
  const token = createAttemptToken(email, nxt, issued.code);
  return res.redirect(`/console/login/code/?a=${encodeURIComponent(token)}`);
});

consolePageRouter.get(["/login/code", "/login/code/"], (req, res) => {
  const t = copyFor(req);
  const csrfToken = ensureCsrfCookie(req, res);
  const token = String(req.query.a || "");
  const attempt = verifyAttemptToken(token);
  if (!attempt) return res.redirect("/console/login/");
  return res.render("console/login_code", {
    t,
    email: attempt.email,
    token,
    lede: t.code_lede.replace("{email}", attempt.email),
    error: "",
    notice: "",
    demoCode: getAttemptDemoCode(token),
    csrfToken,
  });
});

consolePageRouter.post(["/login/code", "/login/code/"], (req, res) => {
  const t = copyFor(req);
  const csrfToken = ensureCsrfCookie(req, res);
  const token = String(req.body?.a || req.query.a || "");
  const attempt = verifyAttemptToken(token);
  if (!attempt) return res.redirect("/console/login/");

  const ctx = {
    t,
    email: attempt.email,
    token,
    lede: t.code_lede.replace("{email}", attempt.email),
    error: "",
    notice: "",
    demoCode: getAttemptDemoCode(token),
    csrfToken,
  };

  if (req.body?.resend) {
    const issued = issueLoginCode(attempt.email, clientIp(req));
    if (!issued.ok) {
      ctx.error = t.err_rate;
      return res.status(429).render("console/login_code", ctx);
    }
    console.log(`[GeorgeAI Console] Resent login code for ${attempt.email}: ${issued.code}`);
    updateAttemptDemoCode(token, issued.code);
    ctx.demoCode = issued.code;
    ctx.notice = t.sent_again;
    return res.render("console/login_code", ctx);
  }

  const verified = verifyLoginCode(attempt.email, String(req.body?.code || ""));
  if (!verified.ok) {
    ctx.error = verified.reason === "attempts" ? t.err_attempts : t.err_code;
    return res.status(400).render("console/login_code", ctx);
  }

  createSession(req, res, verified.user, true);
  return res.redirect(attempt.nextUrl);
});

consolePageRouter.post(["/logout", "/logout/"], (req, res) => {
  clearSession(req, res);
  return res.redirect("/console/login/");
});

consolePageRouter.get("/{*rest}", (req, res) => {
  const user = getSessionUser(req);
  if (!user) {
    return res.redirect(`/console/login/?next=${encodeURIComponent(req.originalUrl)}`);
  }
  const csrfToken = ensureCsrfCookie(req, res);
  return res.render("console/index", { csrfToken });
});

consolePageRouter.get("/", (req, res) => {
  const user = getSessionUser(req);
  if (!user) {
    return res.redirect(`/console/login/?next=${encodeURIComponent(req.originalUrl)}`);
  }
  const csrfToken = ensureCsrfCookie(req, res);
  return res.render("console/index", { csrfToken });
});

// ---------------------------------------------------------------------------
// Console API Router (/api/console/v1/*)
// ---------------------------------------------------------------------------
export const consoleApiRouter = Router();
consoleApiRouter.use(requireApiUser);

consoleApiRouter.get("/bootstrap", (req, res) => {
  const u = authedUser(req);
  const convs = listConversationsForUser(u.id);
  const prefs = getPrefsForUser(u.id);
  const defModel = llm.defaultModel();
  return res.json({
    user: {
      email: u.email,
      name: u.name || u.email.split("@")[0],
      is_staff: u.isStaff,
    },
    models: llm.catalog(),
    default_model: defModel,
    provider: llm.getProvider(defModel).name,
    conversations: convs.map(convJson),
    preferences: prefsJson(prefs, u),
    styles: visibleStylesForUser(u.id).map(styleJson),
  });
});

consoleApiRouter.get("/conversations", (req, res) => {
  const u = authedUser(req);
  const q = typeof req.query.q === "string" ? req.query.q : "";
  return res.json({ data: listConversationsForUser(u.id, q).map(convJson) });
});

consoleApiRouter.post("/conversations", (req, res) => {
  const u = authedUser(req);
  const data = (req.body || {}) as Record<string, unknown>;
  const prefs = getPrefsForUser(u.id);
  const allowed = llm.availableModelIds();
  const candidates = [data.model, prefs.defaultModel].filter(
    (m): m is string => typeof m === "string" && allowed.has(m)
  );
  const model = candidates[0] || llm.defaultModel();

  let style =
    typeof data.style_id === "string" && data.style_id
      ? getVisibleStyle(u.id, data.style_id)
      : null;
  if (!style && prefs.defaultStyleId) {
    style = getVisibleStyle(u.id, prefs.defaultStyleId);
  }
  const c = createConversation(u.id, model, style ? style.id : null);
  return res.status(201).json(convJson(c));
});

consoleApiRouter.get("/conversations/:pk", (req, res) => {
  const u = authedUser(req);
  const c = getOwnConversation(u.id, req.params.pk);
  if (!c) return apiError(res, 404, "not_found_error", "Conversation not found.");
  return res.json({ ...convJson(c), messages: new ConversationTree(c).pathJson() });
});

consoleApiRouter.patch("/conversations/:pk", (req, res) => {
  const u = authedUser(req);
  const c = getOwnConversation(u.id, req.params.pk);
  if (!c) return apiError(res, 404, "not_found_error", "Conversation not found.");
  const data = (req.body || {}) as Record<string, unknown>;

  if ("title" in data) {
    c.title = String(data.title || "").trim().slice(0, 200);
  }
  if ("is_starred" in data) {
    c.isStarred = Boolean(data.is_starred);
  }
  if (typeof data.model === "string" && llm.availableModelIds().has(data.model)) {
    c.model = data.model;
  }
  if ("style_id" in data) {
    if (data.style_id) {
      const st = getVisibleStyle(u.id, String(data.style_id));
      if (!st) return apiError(res, 404, "not_found_error", "Style not found.");
      c.styleId = st.id;
    } else {
      c.styleId = null;
    }
  }
  c.updatedAt = new Date().toISOString();
  return res.json(convJson(c));
});

consoleApiRouter.delete("/conversations/:pk", (req, res) => {
  const u = authedUser(req);
  const c = getOwnConversation(u.id, req.params.pk);
  if (!c) return apiError(res, 404, "not_found_error", "Conversation not found.");
  deleteConversation(c.id);
  return res.status(204).end();
});

consoleApiRouter.post("/conversations/:pk/branch", (req, res) => {
  const u = authedUser(req);
  const c = getOwnConversation(u.id, req.params.pk);
  if (!c) return apiError(res, 404, "not_found_error", "Conversation not found.");
  const tree = new ConversationTree(c);
  const mid = String((req.body as Record<string, unknown>)?.message_id || "");
  const target = tree.byId.get(mid);
  if (!target) {
    return apiError(res, 404, "not_found_error", "Message not found in this conversation.");
  }
  const leaf = tree.deepest(target);
  c.currentLeafId = leaf.id;
  return res.json({ ...convJson(c), messages: tree.pathJson(leaf) });
});

consoleApiRouter.post("/conversations/:pk/messages", async (req, res) => {
  const u = authedUser(req);
  const c = getOwnConversation(u.id, req.params.pk);
  if (!c) return apiError(res, 404, "not_found_error", "Conversation not found.");

  const data = (req.body || {}) as Record<string, unknown>;
  const regenerate = Boolean(data.regenerate);
  const allowed = llm.availableModelIds();
  const requested =
    typeof data.model === "string" && allowed.has(data.model) ? data.model : null;

  if (requested === null && c.model && !allowed.has(c.model)) {
    return apiError(
      res,
      409,
      "model_unavailable",
      `${c.model} is not available right now. Pick another model to continue this chat.`
    );
  }

  const model = requested || c.model || llm.defaultModel();
  const content = String(data.content || "").trim();
  const styleChange = "style_id" in data && data.style_id !== null;
  let newStyleId: string | null = null;
  if (styleChange) {
    if (data.style_id) {
      const st = getVisibleStyle(u.id, String(data.style_id));
      if (!st) return apiError(res, 404, "not_found_error", "Style not found.");
      newStyleId = st.id;
    }
  }

  const prefs = getPrefsForUser(u.id);
  const tree = new ConversationTree(c);
  let userMsg;
  let newUser = false;
  let history;

  if (regenerate) {
    let target =
      typeof data.message_id === "string" && data.message_id
        ? tree.byId.get(data.message_id) || null
        : null;
    if (!target) {
      const path = tree.path();
      target = path.length ? path[path.length - 1] : null;
    }
    if (target && target.role === "assistant") {
      target = target.parentId ? tree.byId.get(target.parentId) || null : null;
    }
    if (!target || target.role !== "user") {
      return apiError(res, 400, "invalid_request_error", "Nothing to regenerate.");
    }
    userMsg = target;
    history = tree.path(userMsg);
  } else {
    if (!content) {
      return apiError(res, 400, "invalid_request_error", "Message is empty.");
    }
    if (content.length > MAX_MESSAGE_CHARS) {
      return apiError(res, 400, "invalid_request_error", "Message is too long.");
    }
    let parent = null;
    if (data.edit_of) {
      const edited = tree.byId.get(String(data.edit_of));
      if (!edited || edited.role !== "user") {
        return apiError(res, 404, "not_found_error", "Message not found in this conversation.");
      }
      parent = edited.parentId ? tree.byId.get(edited.parentId) || null : null;
    } else {
      parent = tree.leaf();
    }
    history = parent ? tree.path(parent) : [];
    userMsg = createMessage({
      conversationId: c.id,
      parentId: parent ? parent.id : null,
      role: "user",
      content,
    });
    history.push(userMsg);
    newUser = true;
  }

  c.model = model;
  c.currentLeafId = userMsg.id;
  if (styleChange) c.styleId = newStyleId;
  c.updatedAt = new Date().toISOString();

  const activeStyle = c.styleId ? getVisibleStyle(u.id, c.styleId) : null;
  const stylePrompt =
    activeStyle && styleUsableBy(activeStyle, c.ownerId) ? activeStyle.prompt : "";
  const system = llm.buildSystem(prefs.personalInstructions, stylePrompt);
  const needsTitle = !c.title;
  const provider = llm.getProvider(model);
  const apiMessages = history
    .filter((m) => m.content)
    .map((m) => ({ role: m.role, content: m.content }));
  const assistantId = crypto.randomUUID();

  res.setHeader("Content-Type", "text/event-stream");
  res.setHeader("Cache-Control", "no-cache");
  res.setHeader("X-Accel-Buffering", "no");
  res.flushHeaders?.();

  const sendEvent = (event: string, payload: unknown) => {
    if (!res.writableEnded) {
      res.write(`event: ${event}\ndata: ${JSON.stringify(payload)}\n\n`);
    }
  };

  const controller = new AbortController();
  res.on("close", () => {
    if (!res.writableEnded) {
      controller.abort();
    }
  });

  if (newUser) {
    sendEvent("user_message", msgJson(userMsg));
  }
  sendEvent("message_start", { id: assistantId, model });

  const parts: string[] = [];
  const result: llm.StreamResult = { inputTokens: 0, outputTokens: 0, stopReason: "" };
  let status: "done" | "cancelled" | "error" = "cancelled";
  let streamError: { type: string; message: string } | null = null;

  try {
    for await (const chunk of provider.stream(
      model,
      system,
      apiMessages,
      result,
      controller.signal
    )) {
      if (controller.signal.aborted) break;
      parts.push(chunk);
      sendEvent("delta", { text: chunk });
    }
    if (!controller.signal.aborted) {
      status = "done";
    }
  } catch (err) {
    if (controller.signal.aborted) {
      status = "cancelled";
    } else {
      status = "error";
      streamError = {
        type: err instanceof Error ? err.name : "StreamError",
        message:
          err instanceof Error
            ? err.message
            : "Something went wrong while generating the reply.",
      };
    }
  } finally {
    const reply = createMessage({
      id: assistantId,
      conversationId: c.id,
      parentId: userMsg.id,
      role: "assistant",
      content: parts.join(""),
      model,
      stopReason:
        result.stopReason || (status === "cancelled" ? "user_cancelled" : status),
      inputTokens: result.inputTokens,
      outputTokens: result.outputTokens,
    });
    c.currentLeafId = reply.id;
    c.updatedAt = new Date().toISOString();
  }

  if (!controller.signal.aborted) {
    if (streamError) sendEvent("error", streamError);
    sendEvent("message_stop", { id: assistantId, stop_reason: result.stopReason });
    if (needsTitle && status === "done") {
      c.title = await provider.title(userMsg.content);
      sendEvent("conversation_title", { id: c.id, title: c.title });
    }
  }
  return res.end();
});

consoleApiRouter.get("/search", (req, res) => {
  const u = authedUser(req);
  const q = typeof req.query.q === "string" ? req.query.q : "";
  return res.json(searchUserConversations(u.id, q));
});

consoleApiRouter.get("/me/preferences", (req, res) => {
  const u = authedUser(req);
  return res.json(prefsJson(getPrefsForUser(u.id), u));
});

consoleApiRouter.patch("/me/preferences", (req, res) => {
  const u = authedUser(req);
  const p = getPrefsForUser(u.id);
  const data = (req.body || {}) as Record<string, unknown>;
  const errors: Record<string, string> = {};

  if ("name" in data) {
    const name = String(data.name || "").trim();
    if (name.length > 150) errors.name = "Keep the name under 150 characters.";
    else updateUserName(u, name);
  }
  if ("default_model" in data) {
    const dm = data.default_model;
    if (dm === "" || dm === null || (typeof dm === "string" && llm.availableModelIds().has(dm))) {
      p.defaultModel = typeof dm === "string" ? dm : "";
    } else {
      errors.default_model = "That model is not available.";
    }
  }
  if ("default_style_id" in data) {
    const dsid = data.default_style_id;
    if (!dsid) {
      p.defaultStyleId = null;
    } else {
      const st = getVisibleStyle(u.id, String(dsid));
      if (!st) errors.default_style_id = "That style does not exist.";
      else p.defaultStyleId = st.id;
    }
  }
  if ("theme" in data) {
    if (data.theme === "system" || data.theme === "dark" || data.theme === "light") {
      p.theme = data.theme;
    } else {
      errors.theme = "Choose system, dark or light.";
    }
  }
  if ("language" in data) {
    if (data.language === "" || data.language === "en" || data.language === "de" || data.language === "ro") {
      p.language = String(data.language);
    } else {
      errors.language = "Choose English, Deutsch or Română.";
    }
  }
  if ("personal_instructions" in data) {
    const text = String(data.personal_instructions || "");
    if (text.length > 4000) errors.personal_instructions = "Keep it under 4,000 characters.";
    else p.personalInstructions = text;
  }
  if ("send_with_enter" in data) {
    if (typeof data.send_with_enter === "boolean") {
      p.sendWithEnter = data.send_with_enter;
    } else {
      errors.send_with_enter = "Must be true or false.";
    }
  }

  if (Object.keys(errors).length) {
    return res.status(400).json({
      error: {
        type: "invalid_request_error",
        message: "Some settings are invalid.",
        fields: errors,
      },
    });
  }

  p.updatedAt = new Date().toISOString();
  return res.json(prefsJson(p, u));
});

consoleApiRouter.get("/styles", (req, res) => {
  const u = authedUser(req);
  return res.json({ data: visibleStylesForUser(u.id).map(styleJson) });
});

consoleApiRouter.post("/styles", (req, res) => {
  const u = authedUser(req);
  const data = (req.body || {}) as Record<string, unknown>;
  const errors: Record<string, string> = {};

  const name = String(data.name || "").trim();
  const description = String(data.description || "").trim().slice(0, 160);
  const prompt = String(data.prompt || "").trim();

  if (!name || name.length > 60) {
    errors.name = "Give the style a name of up to 60 characters.";
  }
  if (!prompt || prompt.length > 4000) {
    errors.prompt = "Describe the style in up to 4,000 characters.";
  }
  if (Object.keys(errors).length) {
    return res.status(400).json({
      error: {
        type: "invalid_request_error",
        message: "The style is incomplete.",
        fields: errors,
      },
    });
  }
  if (countUserStyles(u.id) >= MAX_STYLES) {
    return apiError(
      res,
      400,
      "invalid_request_error",
      `You can keep up to ${MAX_STYLES} custom styles.`
    );
  }
  const s = createUserStyle(u.id, { name, description, prompt });
  return res.status(201).json(styleJson(s));
});

consoleApiRouter.patch("/styles/:pk", (req, res) => {
  const u = authedUser(req);
  const s = getVisibleStyle(u.id, req.params.pk);
  if (!s) return apiError(res, 404, "not_found_error", "Style not found.");
  if (s.ownerId === null) {
    return apiError(
      res,
      403,
      "permission_error",
      "Preset styles can't be changed. Create your own instead."
    );
  }

  const data = (req.body || {}) as Record<string, unknown>;
  const errors: Record<string, string> = {};

  if ("name" in data) {
    const name = String(data.name || "").trim();
    if (!name || name.length > 60) {
      errors.name = "Give the style a name of up to 60 characters.";
    } else {
      s.name = name;
    }
  }
  if ("description" in data) {
    s.description = String(data.description || "").trim().slice(0, 160);
  }
  if ("prompt" in data) {
    const prompt = String(data.prompt || "").trim();
    if (!prompt || prompt.length > 4000) {
      errors.prompt = "Describe the style in up to 4,000 characters.";
    } else {
      s.prompt = prompt;
    }
  }

  if (Object.keys(errors).length) {
    return res.status(400).json({
      error: {
        type: "invalid_request_error",
        message: "The style is incomplete.",
        fields: errors,
      },
    });
  }
  return res.json(styleJson(s));
});

consoleApiRouter.delete("/styles/:pk", (req, res) => {
  const u = authedUser(req);
  const s = getVisibleStyle(u.id, req.params.pk);
  if (!s) return apiError(res, 404, "not_found_error", "Style not found.");
  if (s.ownerId === null) {
    return apiError(
      res,
      403,
      "permission_error",
      "Preset styles can't be changed. Create your own instead."
    );
  }
  deleteStyle(s.id);
  return res.status(204).end();
});

consoleApiRouter.post("/messages/:pk/feedback", (req, res) => {
  const u = authedUser(req);
  const m = getAssistantMessageForUser(u.id, req.params.pk);
  if (!m) return apiError(res, 404, "not_found_error", "Message not found.");
  const data = (req.body || {}) as Record<string, unknown>;
  const rating = data.rating;
  if (typeof rating !== "number" || (rating !== 1 && rating !== -1 && rating !== 0)) {
    return apiError(res, 400, "invalid_request_error", "rating must be 1, -1 or 0.");
  }
  const comment = String(data.comment || "").trim().slice(0, 2000);
  return res.json(setMessageFeedback(m.id, u.id, rating, comment));
});
