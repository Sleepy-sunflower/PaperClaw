export type PaperOption = { id: string; filename: string };
export type SkillDraft = { name: string; instructions: string };
export type Skill = SkillDraft & { id: string };
export type ScopeMode = "library" | "selected";
export type AgentDraft = {
  name: string;
  role_prompt: string;
  question_templates?: string[];
  scope_mode: ScopeMode;
  skill_ids: string[];
  paper_ids: string[];
};
export type Agent = AgentDraft & { id: string; is_default: boolean };

export class ReaderRequestError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function readerRequest<T>(
  token: string,
  resource: string,
  options: { method?: string; body?: object; signal?: AbortSignal } = {},
): Promise<T> {
  const controller = new AbortController();
  const abort = () => controller.abort();
  if (options.signal?.aborted) abort();
  options.signal?.addEventListener("abort", abort, { once: true });
  const timeout = window.setTimeout(abort, 10000);
  try {
    const response = await fetch(`/api/v1/${resource}`, {
      method: options.method ?? "GET",
      headers: {
        Authorization: `Bearer ${token}`,
        ...(options.body && { "Content-Type": "application/json" }),
      },
      body: options.body && JSON.stringify(options.body),
      signal: controller.signal,
    });
    if (response.status === 401) throw new ReaderRequestError(401, "未登录");
    const body = await response.json();
    if (!response.ok) {
      throw new ReaderRequestError(
        response.status,
        typeof body?.message === "string" ? body.message : "",
      );
    }
    if (body?.data === undefined) throw new Error("无效的服务响应");
    return body.data as T;
  } finally {
    window.clearTimeout(timeout);
    options.signal?.removeEventListener("abort", abort);
  }
}

export async function readerList<T>(
  token: string,
  resource: "agents" | "skills" | "papers",
  signal: AbortSignal,
): Promise<T[]> {
  const rows = await readerRequest<T[]>(token, resource, { signal });
  if (!Array.isArray(rows)) throw new Error("无效的列表响应");
  return rows;
}
