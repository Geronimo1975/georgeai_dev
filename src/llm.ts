import fs from "node:fs";
import path from "node:path";

export interface ModelInfo {
  id: string;
  vendor: "anthropic" | "deepseek";
  name: string;
  description: string;
  default?: boolean;
}

export interface StreamResult {
  inputTokens: number;
  outputTokens: number;
  stopReason: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface LlmProvider {
  name: string;
  stream(
    model: string,
    system: string,
    messages: ChatMessage[],
    result: StreamResult,
    signal: AbortSignal
  ): AsyncGenerator<string>;
  title(firstUserMessage: string): Promise<string>;
}

export const MODELS: ModelInfo[] = [
  {
    id: "claude-sonnet-5-5",
    vendor: "anthropic",
    name: "Sonnet 5.5",
    description: "Smart, efficient model for everyday use",
    default: true,
  },
  {
    id: "claude-opus-5-5",
    vendor: "anthropic",
    name: "Opus 5.5",
    description: "Most capable for complex work",
  },
  {
    id: "claude-haiku-5-5",
    vendor: "anthropic",
    name: "Haiku 5.5",
    description: "Fastest for quick answers",
  },
  {
    id: "deepseek-chat",
    vendor: "deepseek",
    name: "DeepSeek Chat",
    description: "Fast general-purpose open model",
  },
  {
    id: "deepseek-reasoner",
    vendor: "deepseek",
    name: "DeepSeek Reasoner",
    description: "Thinks step by step before answering",
  },
];

const VENDORS: Record<string, string> = {
  anthropic: "Claude",
  deepseek: "DeepSeek",
};
const VENDOR_OF = new Map(MODELS.map((m) => [m.id, m.vendor]));
const DEFAULT_MODEL = MODELS.find((m) => m.default)?.id || MODELS[0].id;
const MAX_TOKENS = 8192;

const FALLBACK_SYSTEM_PROMPT = `You are GeorgeAI, the assistant inside GeorgeAI Console by georgeai.dev — a studio that builds Python/Django/PostgreSQL apps, n8n automations, CRM/ERP setups, SEO/GEO/AIO and AI consulting for businesses.

- Be direct, warm and precise. Lead with the answer, then the detail that matters.
- Format with Markdown: short paragraphs, lists when they help, fenced code blocks with a language tag.
- Answer in the language the user writes in (English, German and Romanian are common).
- When you are unsure, say so instead of guessing. Never invent facts, prices or legal advice.`;

let SYSTEM_PROMPT = FALLBACK_SYSTEM_PROMPT;
try {
  const promptPath = path.resolve(process.cwd(), "backend/console/prompts/base.md");
  if (fs.existsSync(promptPath)) {
    SYSTEM_PROMPT = fs.readFileSync(promptPath, "utf-8");
  }
} catch {
  // use fallback
}

export function buildSystem(personalInstructions = "", stylePrompt = ""): string {
  const parts = [SYSTEM_PROMPT.trimEnd()];
  if (personalInstructions.trim()) {
    parts.push(
      `<user_preferences>\nWhat the user wants you to know about them and how to respond:\n${personalInstructions.trim()}\n</user_preferences>`
    );
  }
  if (stylePrompt.trim()) {
    parts.push(`<response_style>\n${stylePrompt.trim()}\n</response_style>`);
  }
  return parts.join("\n\n");
}

function providerChoice(): string {
  return process.env.LLM_PROVIDER || "auto";
}

function deepseekHost(): string {
  try {
    const raw = process.env.DEEPSEEK_BASE_URL || "https://api.deepseek.com";
    return new URL(raw).hostname || "";
  } catch {
    return "";
  }
}

export function isDeepseekHost(host: string): boolean {
  return host === "deepseek.com" || host.endsWith(".deepseek.com");
}

export function vendorLive(vendor: string): boolean {
  const choice = providerChoice();
  if (choice === "fake" || (choice in VENDORS && choice !== vendor)) {
    return false;
  }
  if (vendor === "anthropic") return Boolean(process.env.ANTHROPIC_API_KEY);
  if (vendor === "deepseek") return Boolean(process.env.DEEPSEEK_API_KEY);
  return false;
}

export function catalog() {
  const choice = providerChoice();
  const out: Array<
    ModelInfo & { vendor_name: string; live: boolean; data_note?: string }
  > = [];
  for (const m of MODELS) {
    if (
      m.vendor === "deepseek" &&
      (!process.env.DEEPSEEK_API_KEY ||
        !["auto", "fake", "deepseek"].includes(choice))
    ) {
      continue;
    }
    const item: ModelInfo & {
      vendor_name: string;
      live: boolean;
      data_note?: string;
    } = {
      ...m,
      vendor_name: VENDORS[m.vendor],
      live: vendorLive(m.vendor),
    };
    if (m.vendor === "deepseek") {
      const host = deepseekHost();
      item.data_note = isDeepseekHost(host)
        ? "Processed by DeepSeek on servers in China"
        : `Processed via ${host}`;
    }
    out.push(item);
  }
  return out;
}

export function availableModelIds(): Set<string> {
  return new Set(catalog().map((m) => m.id));
}

export function defaultModel(): string {
  const wanted = process.env.CONSOLE_DEFAULT_MODEL || "";
  return wanted && availableModelIds().has(wanted) ? wanted : DEFAULT_MODEL;
}

function fallbackTitle(firstUserMessage: string): string {
  const text = firstUserMessage.split(/\s+/).join(" ").trim();
  if (!text) return "New chat";
  return text.length > 48 ? `${text.slice(0, 48)}…` : text;
}

class FakeProvider implements LlmProvider {
  name = "fake";

  async *stream(
    model: string,
    _system: string,
    messages: ChatMessage[],
    result: StreamResult,
    signal: AbortSignal
  ): AsyncGenerator<string> {
    const last = messages.length ? messages[messages.length - 1].content : "";
    const reply =
      `**Demo mode** — this reply comes from the offline fake provider instead of ` +
      `\`${model}\` (no API key for that model's vendor, or \`LLM_PROVIDER=fake\`).\n\n` +
      `You wrote:\n\n> ${last.slice(0, 400)}\n\n` +
      `Everything else is real: the message was saved, streamed token by token, ` +
      `and supports branching, styles, and search.\n\n` +
      "```bash\n# .env\nANTHROPIC_API_KEY=sk-ant-...\nDEEPSEEK_API_KEY=sk-...\n```\n\n" +
      `Add a key with API credit and restart without \`LLM_PROVIDER=fake\` to get real replies.`;

    result.inputTokens = messages.reduce(
      (sum, m) => sum + Math.floor(m.content.length / 4),
      0
    );

    for (const word of reply.split(" ")) {
      if (signal.aborted) break;
      await new Promise((resolve) => setTimeout(resolve, 15));
      if (signal.aborted) break;
      result.outputTokens += 1;
      yield `${word} `;
    }
    if (!signal.aborted) {
      result.stopReason = "end_turn";
    }
  }

  async title(firstUserMessage: string): Promise<string> {
    return fallbackTitle(firstUserMessage);
  }
}

export class ProviderHTTPError extends Error {
  statusCode: number;
  host: string;
  constructor(statusCode: number, host: string) {
    super(`HTTP ${statusCode} from ${host}`);
    this.statusCode = statusCode;
    this.host = host;
  }
}

class AnthropicProvider implements LlmProvider {
  name = "anthropic";
  private apiKey: string;
  constructor(apiKey: string) {
    this.apiKey = apiKey;
  }

  async *stream(
    model: string,
    system: string,
    messages: ChatMessage[],
    result: StreamResult,
    signal: AbortSignal
  ): AsyncGenerator<string> {
    const res = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      signal,
      headers: {
        "Content-Type": "application/json",
        "x-api-key": this.apiKey,
        "anthropic-version": "2023-06-01",
      },
      body: JSON.stringify({
        model,
        max_tokens: MAX_TOKENS,
        system,
        messages,
        stream: true,
      }),
    });
    if (!res.ok || !res.body) {
      throw new ProviderHTTPError(res.status, "api.anthropic.com");
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";
      for (const line of lines) {
        if (!line.startsWith("data:")) continue;
        const raw = line.slice(5).trim();
        if (!raw || raw === "[DONE]") continue;
        try {
          const ev = JSON.parse(raw) as {
            type?: string;
            delta?: { text?: string; stop_reason?: string };
            message?: { usage?: { input_tokens?: number } };
            usage?: { output_tokens?: number };
          };
          if (ev.type === "message_start" && ev.message?.usage?.input_tokens) {
            result.inputTokens = ev.message.usage.input_tokens;
          } else if (ev.type === "content_block_delta" && ev.delta?.text) {
            yield ev.delta.text;
          } else if (ev.type === "message_delta") {
            if (ev.delta?.stop_reason) result.stopReason = ev.delta.stop_reason;
            if (ev.usage?.output_tokens) result.outputTokens = ev.usage.output_tokens;
          }
        } catch {
          // ignore malformed event chunks
        }
      }
    }
  }

  async title(firstUserMessage: string): Promise<string> {
    return fallbackTitle(firstUserMessage);
  }
}

class OpenAICompatibleProvider implements LlmProvider {
  name = "deepseek";
  private apiKey: string;
  private baseUrl: string;
  private host: string;

  constructor(apiKey: string, baseUrl: string) {
    this.apiKey = apiKey;
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    try {
      this.host = new URL(this.baseUrl).hostname || "";
    } catch {
      this.host = "";
    }
  }

  async *stream(
    model: string,
    system: string,
    messages: ChatMessage[],
    result: StreamResult,
    signal: AbortSignal
  ): AsyncGenerator<string> {
    const res = await fetch(`${this.baseUrl}/chat/completions`, {
      method: "POST",
      signal,
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${this.apiKey}`,
      },
      body: JSON.stringify({
        model,
        max_tokens: MAX_TOKENS,
        messages: [{ role: "system", content: system }, ...messages],
        stream: true,
        stream_options: { include_usage: true },
      }),
    });
    if (!res.ok || !res.body) {
      throw new ProviderHTTPError(res.status, this.host);
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";
      for (const line of lines) {
        if (!line.startsWith("data:")) continue;
        const raw = line.slice(5).trim();
        if (!raw || raw === "[DONE]") continue;
        try {
          const chunk = JSON.parse(raw) as {
            usage?: { prompt_tokens?: number; completion_tokens?: number };
            choices?: Array<{
              delta?: { content?: string };
              finish_reason?: string;
            }>;
          };
          if (chunk.usage) {
            result.inputTokens = chunk.usage.prompt_tokens || 0;
            result.outputTokens = chunk.usage.completion_tokens || 0;
          }
          for (const choice of chunk.choices || []) {
            if (choice.delta?.content) yield choice.delta.content;
            if (choice.finish_reason) {
              result.stopReason =
                choice.finish_reason === "stop"
                  ? "end_turn"
                  : choice.finish_reason === "length"
                    ? "max_tokens"
                    : choice.finish_reason;
            }
          }
        } catch {
          // ignore malformed chunk
        }
      }
    }
  }

  async title(firstUserMessage: string): Promise<string> {
    return fallbackTitle(firstUserMessage);
  }
}

export function getProvider(model?: string): LlmProvider {
  const picked = model || defaultModel();
  const vendor = VENDOR_OF.get(picked) || "anthropic";
  if (!vendorLive(vendor)) {
    return new FakeProvider();
  }
  if (vendor === "deepseek" && process.env.DEEPSEEK_API_KEY) {
    return new OpenAICompatibleProvider(
      process.env.DEEPSEEK_API_KEY,
      process.env.DEEPSEEK_BASE_URL || "https://api.deepseek.com"
    );
  }
  if (process.env.ANTHROPIC_API_KEY) {
    return new AnthropicProvider(process.env.ANTHROPIC_API_KEY);
  }
  return new FakeProvider();
}
