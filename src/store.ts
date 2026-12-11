import crypto from "node:crypto";
import bcrypt from "bcryptjs";
import type { Request, Response } from "express";

export interface User {
  id: string;
  email: string;
  name: string;
  passwordHash: string | null;
  isActive: boolean;
  isStaff: boolean;
  dateJoined: string;
}

export interface Style {
  id: string;
  ownerId: string | null;
  key: string;
  name: string;
  description: string;
  prompt: string;
  position: number;
  createdAt: string;
}

export interface UserPreference {
  userId: string;
  defaultModel: string;
  defaultStyleId: string | null;
  theme: "system" | "dark" | "light";
  language: string;
  personalInstructions: string;
  sendWithEnter: boolean;
  updatedAt: string;
}

export interface Conversation {
  id: string;
  ownerId: string;
  title: string;
  model: string;
  isStarred: boolean;
  currentLeafId: string | null;
  styleId: string | null;
  createdAt: string;
  updatedAt: string;
}

export interface Message {
  id: string;
  conversationId: string;
  parentId: string | null;
  role: "user" | "assistant";
  content: string;
  model: string;
  stopReason: string;
  inputTokens: number;
  outputTokens: number;
  createdAt: string;
}

export interface MessageFeedback {
  messageId: string;
  userId: string;
  rating: 1 | -1;
  comment: string;
  createdAt: string;
  updatedAt: string;
}

interface LoginCode {
  email: string;
  codeHash: string;
  ip: string | null;
  attempts: number;
  createdAt: number;
  expiresAt: number;
  usedAt: number | null;
}

interface Session {
  userId: string;
  expiresAt: number | null;
}

const SECRET =
  process.env.SESSION_SECRET ||
  process.env.SECRET_KEY ||
  crypto.randomBytes(32).toString("hex");

export const SESSION_COOKIE = "gai_session";
export const CSRF_COOKIE = "csrftoken";
export const LOGIN_CODE_TTL_MS = 10 * 60 * 1000;
export const LOGIN_CODE_MAX_ATTEMPTS = 5;
export const CODES_PER_EMAIL = 3;
export const CODES_PER_IP = 10;
export const ATTEMPT_MAX_AGE_MS = 30 * 60 * 1000;
export const MAX_STYLES = 50;

// In-memory store (mocking Django PostgreSQL persistence for AI Studio runtime)
const usersById = new Map<string, User>();
const usersByEmail = new Map<string, User>();
const sessions = new Map<string, Session>();
const loginCodes: LoginCode[] = [];
const stylesById = new Map<string, Style>();
const prefsByUserId = new Map<string, UserPreference>();
const conversationsById = new Map<string, Conversation>();
const messagesById = new Map<string, Message>();
const feedbackByKey = new Map<string, MessageFeedback>();
const demoCodeHints = new Map<string, string>();

const PRESETS: Array<[string, string, string, string]> = [
  ["normal", "Normal", "Default responses", ""],
  [
    "concise",
    "Concise",
    "Shorter, more direct answers",
    "Keep answers short and direct. Lead with the answer, skip preamble and recaps, use bullets only when they add clarity, and stop when the question is answered.",
  ],
  [
    "explanatory",
    "Explanatory",
    "Teaches the reasoning step by step",
    "Explain like a patient senior colleague: build from fundamentals, show the reasoning step by step, define jargon on first use, and end with a short summary of the key idea.",
  ],
  [
    "formal",
    "Formal",
    "Clear, professional business tone",
    "Write in a clear, professional business register suitable for clients and executives: well-structured, precise, no slang or emojis, and neutral in tone.",
  ],
];

PRESETS.forEach(([key, name, description, prompt], idx) => {
  const id = crypto.randomUUID();
  stylesById.set(id, {
    id,
    ownerId: null,
    key,
    name,
    description,
    prompt,
    position: idx,
    createdAt: new Date().toISOString(),
  });
});

export function isHttpsRequest(req: Request): boolean {
  const proto = req.get("x-forwarded-proto");
  return req.secure || (proto ? proto.split(",")[0].trim() === "https" : false);
}

export function ensureCsrfCookie(req: Request, res: Response): string {
  const existing = req.cookies?.[CSRF_COOKIE];
  if (typeof existing === "string" && existing.length >= 16) {
    return existing;
  }
  const token = crypto.randomBytes(24).toString("hex");
  const https = isHttpsRequest(req);
  res.cookie(CSRF_COOKIE, token, {
    httpOnly: false,
    sameSite: https ? "none" : "lax",
    secure: https,
    path: "/",
  });
  return token;
}

export function verifyCsrf(req: Request): boolean {
  const cookieToken = req.cookies?.[CSRF_COOKIE];
  if (!cookieToken) {
    // Allow when no csrftoken cookie exists yet (e.g., strict cookie-blocked clients or curl)
    return true;
  }
  const headerToken = req.get("x-csrftoken");
  const bodyToken =
    req.body && typeof req.body === "object"
      ? (req.body as Record<string, unknown>).csrfmiddlewaretoken
      : undefined;
  const provided =
    typeof headerToken === "string"
      ? headerToken
      : typeof bodyToken === "string"
        ? bodyToken
        : "";
  if (!provided || provided.length !== cookieToken.length) return false;
  return crypto.timingSafeEqual(Buffer.from(provided), Buffer.from(cookieToken));
}

export function createSession(
  req: Request,
  res: Response,
  user: User,
  remember = true
): string {
  const sid = crypto.randomBytes(24).toString("hex");
  const maxAge = remember ? 14 * 24 * 60 * 60 * 1000 : null;
  sessions.set(sid, {
    userId: user.id,
    expiresAt: maxAge ? Date.now() + maxAge : null,
  });
  const https = isHttpsRequest(req);
  res.cookie(SESSION_COOKIE, sid, {
    httpOnly: true,
    sameSite: https ? "none" : "lax",
    secure: https,
    path: "/",
    ...(maxAge ? { maxAge } : {}),
  });
  return sid;
}

export function clearSession(req: Request, res: Response): void {
  const sid = req.cookies?.[SESSION_COOKIE];
  if (typeof sid === "string") {
    sessions.delete(sid);
  }
  const https = isHttpsRequest(req);
  res.clearCookie(SESSION_COOKIE, {
    httpOnly: true,
    sameSite: https ? "none" : "lax",
    secure: https,
    path: "/",
  });
}

export function getSessionUser(req: Request): User | null {
  const sid = req.cookies?.[SESSION_COOKIE];
  if (typeof sid !== "string" || !sid) return null;
  const s = sessions.get(sid);
  if (!s) return null;
  if (s.expiresAt !== null && Date.now() > s.expiresAt) {
    sessions.delete(sid);
    return null;
  }
  const user = usersById.get(s.userId) || null;
  if (!user || !user.isActive) return null;
  return user;
}

export function normalizeEmail(email: string): string {
  return email.trim().toLowerCase();
}

export function isValidEmail(email: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email);
}

export function validatePassword(pw: string): string | null {
  if (pw.length < 8) return "This password is too short. It must contain at least 8 characters.";
  if (/^\d+$/.test(pw)) return "This password is entirely numeric.";
  return null;
}

export function signupUser(
  name: string,
  rawEmail: string,
  password: string
): { ok: true; user: User } | { ok: false; error: string; detail?: string[] } {
  const email = normalizeEmail(rawEmail);
  if (!email || !isValidEmail(email)) {
    return { ok: false, error: "email_and_password_required" };
  }
  if (usersByEmail.has(email)) {
    return { ok: false, error: "email_taken" };
  }
  const pwErr = validatePassword(password);
  if (pwErr) {
    return { ok: false, error: "weak_password", detail: [pwErr] };
  }
  const user: User = {
    id: crypto.randomUUID(),
    email,
    name: name.trim(),
    passwordHash: bcrypt.hashSync(password, 10),
    isActive: true,
    isStaff: false,
    dateJoined: new Date().toISOString(),
  };
  usersById.set(user.id, user);
  usersByEmail.set(email, user);
  return { ok: true, user };
}

export function authenticateUser(rawEmail: string, password: string): User | null {
  const email = normalizeEmail(rawEmail);
  const user = usersByEmail.get(email);
  if (!user || !user.isActive || !user.passwordHash) return null;
  return bcrypt.compareSync(password, user.passwordHash) ? user : null;
}

export function getOrCreatePasswordlessUser(rawEmail: string): User | null {
  const email = normalizeEmail(rawEmail);
  const existing = usersByEmail.get(email);
  if (existing) return existing;
  const user: User = {
    id: crypto.randomUUID(),
    email,
    name: "",
    passwordHash: null,
    isActive: true,
    isStaff: false,
    dateJoined: new Date().toISOString(),
  };
  usersById.set(user.id, user);
  usersByEmail.set(email, user);
  return user;
}

export function updateUserName(user: User, name: string): void {
  user.name = name;
}

function codeHash(email: string, code: string): string {
  return crypto
    .createHmac("sha256", SECRET)
    .update(`${email}:${code}`)
    .digest("hex");
}

export function issueLoginCode(
  rawEmail: string,
  ip: string | null
): { ok: true; code: string } | { ok: false; kind: "rate" } {
  const email = normalizeEmail(rawEmail);
  const now = Date.now();

  // Prune codes older than 24h
  for (let i = loginCodes.length - 1; i >= 0; i--) {
    if (now - loginCodes[i].createdAt > 24 * 60 * 60 * 1000) {
      loginCodes.splice(i, 1);
    }
  }

  const emailCount = loginCodes.filter(
    (lc) => lc.email === email && lc.createdAt >= now - 10 * 60 * 1000
  ).length;
  if (emailCount >= CODES_PER_EMAIL) {
    return { ok: false, kind: "rate" };
  }

  if (ip) {
    const ipCount = loginCodes.filter(
      (lc) => lc.ip === ip && lc.createdAt >= now - 60 * 60 * 1000
    ).length;
    if (ipCount >= CODES_PER_IP) {
      return { ok: false, kind: "rate" };
    }
  }

  // Invalidate older unused codes for this email
  for (const lc of loginCodes) {
    if (lc.email === email && lc.usedAt === null) {
      lc.usedAt = now;
    }
  }

  const code = String(crypto.randomInt(0, 1_000_000)).padStart(6, "0");
  loginCodes.unshift({
    email,
    codeHash: codeHash(email, code),
    ip,
    attempts: 0,
    createdAt: now,
    expiresAt: now + LOGIN_CODE_TTL_MS,
    usedAt: null,
  });

  return { ok: true, code };
}

export function verifyLoginCode(
  rawEmail: string,
  rawCode: string
):
  | { ok: true; user: User }
  | { ok: false; reason: "invalid" | "attempts" } {
  const email = normalizeEmail(rawEmail);
  const code = rawCode.replace(/\D/g, "");
  const now = Date.now();
  const lc = loginCodes.find(
    (item) => item.email === email && item.usedAt === null && item.expiresAt > now
  );
  if (!lc) {
    return { ok: false, reason: "invalid" };
  }
  if (lc.attempts >= LOGIN_CODE_MAX_ATTEMPTS) {
    return { ok: false, reason: "attempts" };
  }

  const expected = Buffer.from(lc.codeHash, "hex");
  const actual = Buffer.from(codeHash(email, code), "hex");
  if (
    code.length === 6 &&
    expected.length === actual.length &&
    crypto.timingSafeEqual(expected, actual)
  ) {
    lc.usedAt = now;
    const user = getOrCreatePasswordlessUser(email);
    if (!user || !user.isActive) return { ok: false, reason: "invalid" };
    return { ok: true, user };
  }

  lc.attempts += 1;
  return {
    ok: false,
    reason: lc.attempts >= LOGIN_CODE_MAX_ATTEMPTS ? "attempts" : "invalid",
  };
}

export function createAttemptToken(email: string, nextUrl: string, demoCode?: string): string {
  const payload = Buffer.from(
    JSON.stringify({ e: email, n: nextUrl, ts: Date.now() })
  ).toString("base64url");
  const sig = crypto
    .createHmac("sha256", `${SECRET}:attempt`)
    .update(payload)
    .digest("base64url");
  const token = `${payload}.${sig}`;
  if (demoCode) demoCodeHints.set(token, demoCode);
  return token;
}

export function updateAttemptDemoCode(token: string, demoCode: string): void {
  demoCodeHints.set(token, demoCode);
}

export function getAttemptDemoCode(token: string): string {
  return demoCodeHints.get(token) || "";
}

export function verifyAttemptToken(
  token: string
): { email: string; nextUrl: string } | null {
  const parts = token.split(".");
  if (parts.length !== 2) return null;
  const [payload, sig] = parts;
  const expectedSig = crypto
    .createHmac("sha256", `${SECRET}:attempt`)
    .update(payload)
    .digest("base64url");
  if (sig.length !== expectedSig.length) return null;
  if (!crypto.timingSafeEqual(Buffer.from(sig), Buffer.from(expectedSig))) return null;
  try {
    const parsed = JSON.parse(Buffer.from(payload, "base64url").toString("utf-8")) as {
      e?: string;
      n?: string;
      ts?: number;
    };
    if (!parsed.e || !parsed.ts) return null;
    if (Date.now() - parsed.ts > ATTEMPT_MAX_AGE_MS) return null;
    return { email: parsed.e, nextUrl: parsed.n || "/console/" };
  } catch {
    return null;
  }
}

// ---------------------------------------------------------------------------
// Console domain helpers
// ---------------------------------------------------------------------------

export function styleUsableBy(style: Style | null | undefined, userId: string): boolean {
  return Boolean(style && (style.ownerId === null || style.ownerId === userId));
}

export function visibleStylesForUser(userId: string): Style[] {
  return Array.from(stylesById.values())
    .filter((s) => s.ownerId === null || s.ownerId === userId)
    .sort((a, b) => a.position - b.position || a.createdAt.localeCompare(b.createdAt));
}

export function getVisibleStyle(userId: string, styleId: string): Style | null {
  const s = stylesById.get(styleId);
  if (!s) return null;
  return styleUsableBy(s, userId) ? s : null;
}

export function createUserStyle(
  userId: string,
  data: { name: string; description: string; prompt: string }
): Style {
  const s: Style = {
    id: crypto.randomUUID(),
    ownerId: userId,
    key: "",
    name: data.name,
    description: data.description,
    prompt: data.prompt,
    position: 100,
    createdAt: new Date().toISOString(),
  };
  stylesById.set(s.id, s);
  return s;
}

export function countUserStyles(userId: string): number {
  let count = 0;
  for (const s of stylesById.values()) {
    if (s.ownerId === userId) count++;
  }
  return count;
}

export function deleteStyle(styleId: string): void {
  stylesById.delete(styleId);
  for (const c of conversationsById.values()) {
    if (c.styleId === styleId) c.styleId = null;
  }
  for (const p of prefsByUserId.values()) {
    if (p.defaultStyleId === styleId) p.defaultStyleId = null;
  }
}

export function getPrefsForUser(userId: string): UserPreference {
  let p = prefsByUserId.get(userId);
  if (!p) {
    p = {
      userId,
      defaultModel: "",
      defaultStyleId: null,
      theme: "dark",
      language: "",
      personalInstructions: "",
      sendWithEnter: true,
      updatedAt: new Date().toISOString(),
    };
    prefsByUserId.set(userId, p);
  }
  return p;
}

export function styleJson(s: Style) {
  return {
    id: s.id,
    name: s.name,
    description: s.description,
    prompt: s.prompt,
    key: s.key,
    is_preset: s.ownerId === null,
  };
}

export function prefsJson(p: UserPreference, u: User) {
  return {
    name: u.name,
    default_model: p.defaultModel,
    default_style_id: p.defaultStyleId,
    theme: p.theme,
    language: p.language,
    personal_instructions: p.personalInstructions,
    send_with_enter: p.sendWithEnter,
  };
}

export function convJson(c: Conversation) {
  return {
    id: c.id,
    title: c.title,
    model: c.model,
    is_starred: c.isStarred,
    style_id: c.styleId,
    updated_at: c.updatedAt,
  };
}

export function msgJson(m: Message, siblings?: string[], rating = 0) {
  return {
    rating,
    id: m.id,
    parent_id: m.parentId,
    siblings: siblings && siblings.length ? siblings : [m.id],
    role: m.role,
    content: m.content,
    model: m.model,
    stop_reason: m.stopReason,
    created_at: m.createdAt,
  };
}

export function listConversationsForUser(userId: string, q?: string): Conversation[] {
  const query = (q || "").trim().toLowerCase();
  return Array.from(conversationsById.values())
    .filter((c) => c.ownerId === userId)
    .filter((c) => !query || c.title.toLowerCase().includes(query))
    .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt))
    .slice(0, 300);
}

export function getOwnConversation(userId: string, pk: string): Conversation | null {
  const c = conversationsById.get(pk);
  if (!c || c.ownerId !== userId) return null;
  return c;
}

export function createConversation(
  ownerId: string,
  model: string,
  styleId: string | null
): Conversation {
  const now = new Date().toISOString();
  const c: Conversation = {
    id: crypto.randomUUID(),
    ownerId,
    title: "",
    model,
    isStarred: false,
    currentLeafId: null,
    styleId,
    createdAt: now,
    updatedAt: now,
  };
  conversationsById.set(c.id, c);
  return c;
}

export function deleteConversation(pk: string): void {
  conversationsById.delete(pk);
  for (const [mid, m] of messagesById.entries()) {
    if (m.conversationId === pk) {
      messagesById.delete(mid);
    }
  }
}

export function createMessage(params: {
  id?: string;
  conversationId: string;
  parentId: string | null;
  role: "user" | "assistant";
  content: string;
  model?: string;
  stopReason?: string;
  inputTokens?: number;
  outputTokens?: number;
}): Message {
  const m: Message = {
    id: params.id || crypto.randomUUID(),
    conversationId: params.conversationId,
    parentId: params.parentId,
    role: params.role,
    content: params.content,
    model: params.model || "",
    stopReason: params.stopReason || "",
    inputTokens: params.inputTokens || 0,
    outputTokens: params.outputTokens || 0,
    createdAt: new Date().toISOString(),
  };
  messagesById.set(m.id, m);
  return m;
}

export function getAssistantMessageForUser(userId: string, messageId: string): Message | null {
  const m = messagesById.get(messageId);
  if (!m || m.role !== "assistant") return null;
  const c = conversationsById.get(m.conversationId);
  if (!c || c.ownerId !== userId) return null;
  return m;
}

export function setMessageFeedback(
  messageId: string,
  userId: string,
  rating: 1 | -1 | 0,
  comment: string
): { message_id: string; rating: number; comment: string } {
  const key = `${messageId}:${userId}`;
  if (rating === 0) {
    feedbackByKey.delete(key);
    return { message_id: messageId, rating: 0, comment: "" };
  }
  const now = new Date().toISOString();
  const prev = feedbackByKey.get(key);
  const fb: MessageFeedback = {
    messageId,
    userId,
    rating,
    comment,
    createdAt: prev?.createdAt || now,
    updatedAt: now,
  };
  feedbackByKey.set(key, fb);
  return { message_id: messageId, rating: fb.rating, comment: fb.comment };
}

export class ConversationTree {
  conversation: Conversation;
  msgs: Message[];
  byId: Map<string, Message>;
  children: Map<string | null, Message[]>;
  ratings: Map<string, number>;

  constructor(conversation: Conversation) {
    this.conversation = conversation;
    this.msgs = Array.from(messagesById.values())
      .filter((m) => m.conversationId === conversation.id)
      .sort((a, b) => a.createdAt.localeCompare(b.createdAt));
    this.byId = new Map(this.msgs.map((m) => [m.id, m]));
    this.children = new Map();
    this.ratings = new Map();
    for (const m of this.msgs) {
      const list = this.children.get(m.parentId) || [];
      list.push(m);
      this.children.set(m.parentId, list);
      const fb = feedbackByKey.get(`${m.id}:${conversation.ownerId}`);
      if (fb) this.ratings.set(m.id, fb.rating);
    }
  }

  leaf(): Message | null {
    if (this.conversation.currentLeafId) {
      const found = this.byId.get(this.conversation.currentLeafId);
      if (found) return found;
    }
    return this.msgs.length ? this.msgs[this.msgs.length - 1] : null;
  }

  path(leaf?: Message | null): Message[] {
    let node: Message | null = leaf !== undefined ? leaf : this.leaf();
    const out: Message[] = [];
    while (node !== null) {
      out.push(node);
      node = node.parentId ? this.byId.get(node.parentId) || null : null;
    }
    return out.reverse();
  }

  siblings(m: Message): string[] {
    return (this.children.get(m.parentId) || []).map((x) => x.id);
  }

  deepest(m: Message): Message {
    let cur = m;
    while (true) {
      const kids = this.children.get(cur.id);
      if (!kids || !kids.length) break;
      cur = kids[kids.length - 1];
    }
    return cur;
  }

  pathJson(leaf?: Message | null) {
    return this.path(leaf).map((m) =>
      msgJson(m, this.siblings(m), this.ratings.get(m.id) || 0)
    );
  }
}

export function searchUserConversations(userId: string, query: string) {
  const q = query.trim().slice(0, 200);
  if (q.length < 2) return { query: q, results: [] };
  const ql = q.toLowerCase();
  const seen = new Set<string>();
  const results: Array<{
    conversation: ReturnType<typeof convJson>;
    message_id: string | null;
    snippet: string;
  }> = [];

  for (const c of listConversationsForUser(userId)) {
    if (c.title.toLowerCase().includes(ql)) {
      seen.add(c.id);
      results.push({ conversation: convJson(c), message_id: null, snippet: "" });
      if (results.length >= 10) break;
    }
  }

  const userMsgs = Array.from(messagesById.values())
    .filter((m) => {
      const c = conversationsById.get(m.conversationId);
      return c && c.ownerId === userId && m.content.toLowerCase().includes(ql);
    })
    .sort((a, b) => b.createdAt.localeCompare(a.createdAt));

  for (const m of userMsgs) {
    if (seen.has(m.conversationId)) continue;
    const c = conversationsById.get(m.conversationId);
    if (!c) continue;
    seen.add(m.conversationId);
    results.push({
      conversation: convJson(c),
      message_id: m.id,
      snippet: buildSnippet(m.content, q),
    });
    if (results.length >= 30) break;
  }

  return { query: q, results };
}

function buildSnippet(text: string, q: string, width = 90): string {
  const normalized = text.split(/\s+/).join(" ");
  const i = normalized.toLowerCase().indexOf(q.toLowerCase());
  if (i < 0) return normalized.slice(0, width * 2);
  const start = Math.max(0, i - width);
  const end = Math.min(normalized.length, i + q.length + width);
  return (
    (start ? "…" : "") +
    normalized.slice(start, i) +
    "\x02" +
    normalized.slice(i, i + q.length) +
    "\x03" +
    normalized.slice(i + q.length, end) +
    (end < normalized.length ? "…" : "")
  );
}
