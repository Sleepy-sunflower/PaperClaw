import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { clearToken, readToken } from "../auth";
import { DeleteConfirmation } from "../components/DeleteConfirmation";
import { Feedback } from "../components/Presentation";
import {
  readerList,
  readerRequest,
  ReaderRequestError,
  type Agent,
  type AgentDraft,
  type PaperOption,
  type Skill,
  type SkillDraft,
} from "../readerConfig";

type Collection = { agents: Agent[]; skills: Skill[]; papers: PaperOption[] };
type Editor =
  { kind: "agents"; record?: Agent } | { kind: "skills"; record?: Skill };
type Deletion = {
  kind: Editor["kind"];
  record: Agent | Skill;
  trigger: HTMLButtonElement;
};

const EMPTY_AGENT: AgentDraft = {
  name: "",
  role_prompt: "",
  scope_mode: "library",
  skill_ids: [],
  paper_ids: [],
};
const LABEL = { agents: "Agent", skills: "Skill" };

export function ReaderManagementPage(): JSX.Element {
  const token = readToken();
  const navigate = useNavigate();
  const [collection, setCollection] = useState<Collection | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [reload, setReload] = useState(0);
  const [editor, setEditor] = useState<Editor | null>(null);
  const [deletion, setDeletion] = useState<Deletion | null>(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const active = useRef<AbortController | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const editorTrigger = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    if (!token) return;
    const controller = new AbortController();
    setLoadError(false);
    void Promise.all([
      readerList<Agent>(token, "agents", controller.signal),
      readerList<Skill>(token, "skills", controller.signal),
      readerList<PaperOption>(token, "papers", controller.signal),
    ])
      .then(([agents, skills, papers]) => {
        if (!controller.signal.aborted)
          setCollection({ agents, skills, papers });
      })
      .catch((failure: unknown) => {
        if (controller.signal.aborted) return;
        if (failure instanceof ReaderRequestError && failure.status === 401) {
          clearToken();
          navigate("/login");
        } else setLoadError(true);
      });
    return () => controller.abort();
  }, [navigate, reload, token]);

  useEffect(
    () => () => {
      active.current?.abort();
      active.current = null;
    },
    [token],
  );

  function startEditing(next: Editor, trigger: HTMLButtonElement) {
    setError("");
    setNotice("");
    editorTrigger.current = trigger;
    setEditor(next);
  }

  function focusAfterEditing(trigger: HTMLButtonElement | null) {
    window.requestAnimationFrame(() => {
      const target =
        trigger?.isConnected && !trigger.disabled ? trigger : heading.current;
      target?.focus();
    });
  }

  function cancelDeletion() {
    const trigger = deletion?.trigger;
    setDeletion(null);
    setError("");
    window.requestAnimationFrame(() => trigger?.focus());
  }

  async function mutate(kind: Editor["kind"], id?: string, changes?: object) {
    if (!token || active.current) return;
    const controller = new AbortController();
    active.current = controller;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const resource = id ? `${kind}/${id}` : kind;
      const method = changes ? (id ? "PATCH" : "POST") : "DELETE";
      const saved = await readerRequest<Agent | Skill>(token, resource, {
        method,
        body: changes,
        signal: controller.signal,
      });
      if (active.current !== controller) return;
      setCollection((current) => {
        if (!current) return current;
        if (kind === "agents") {
          return {
            ...current,
            agents: updateRows(
              current.agents,
              id,
              changes ? (saved as Agent) : null,
            ),
          };
        }
        return {
          ...current,
          skills: updateRows(
            current.skills,
            id,
            changes ? (saved as Skill) : null,
          ),
        };
      });
      setNotice(
        changes ? `${LABEL[kind]} 已保存。` : `${LABEL[kind]} 已删除。`,
      );
      if (changes || (editor?.kind === kind && editor.record?.id === id)) {
        setEditor(null);
      }
      setDeletion(null);
      focusAfterEditing(changes ? editorTrigger.current : null);
    } catch (failure) {
      if (active.current !== controller) return;
      if (failure instanceof ReaderRequestError) {
        if (failure.status === 401) {
          clearToken();
          navigate("/login");
          return;
        }
        if (failure.status === 404) {
          setError("找不到这项配置或绑定。请确认 Skill 和文献仍然可用。");
          return;
        }
        if ([400, 409].includes(failure.status) && failure.message) {
          setError(failure.message);
          return;
        }
      }
      setError("暂时无法完成操作，请重试。");
    } finally {
      if (active.current === controller) {
        active.current = null;
        setBusy(false);
      }
    }
  }

  const editorForm = editor && collection && (
    <ConfigurationForm
      key={`${editor.kind}/${editor.record?.id ?? "new"}`}
      editor={editor}
      collection={collection}
      busy={busy}
      error={deletion ? "" : error}
      onSave={(changes) => void mutate(editor.kind, editor.record?.id, changes)}
      onCancel={() => {
        setEditor(null);
        setError("");
        focusAfterEditing(editorTrigger.current);
      }}
    />
  );

  return (
    <div className="page management-page">
      <h3 ref={heading} tabIndex={-1} className="reader-sr-only">
        助手管理
      </h3>
      {notice && <Feedback>{notice}</Feedback>}
      {loadError ? (
        <Feedback error>
          助手配置没有载入。
          <button type="button" onClick={() => setReload((value) => value + 1)}>
            重试
          </button>
        </Feedback>
      ) : !collection ? (
        <Feedback>正在读取助手配置。</Feedback>
      ) : (
        <>
          <section
            className="panel reader-panel management-list"
            aria-label="Agent 列表"
          >
            <div className="management-section-header">
              <h3>Agent</h3>
              <button
                type="button"
                disabled={busy}
                onClick={(event) =>
                  startEditing({ kind: "agents" }, event.currentTarget)
                }
              >
                新建 Agent
              </button>
            </div>
            {collection.agents.length ? (
              <ul>
                {collection.agents.map((agent) => (
                  <li key={agent.id}>
                    <div className="management-row">
                      <div>
                        <strong>{agent.name}</strong>
                        <p className="muted">
                          {agent.scope_mode === "library"
                            ? "整个文献库"
                            : `${agent.paper_ids.length} 篇指定文献`}{" "}
                          · {agent.skill_ids.length} 项 Skill
                        </p>
                        {agent.scope_mode === "selected" &&
                          !agent.paper_ids.length && (
                            <p>指定文献已删除，请重新绑定。</p>
                          )}
                      </div>
                      <div className="management-actions">
                        <button
                          type="button"
                          aria-label={`编辑 Agent ${agent.name}`}
                          disabled={busy}
                          onClick={(event) =>
                            startEditing(
                              { kind: "agents", record: agent },
                              event.currentTarget,
                            )
                          }
                        >
                          编辑
                        </button>
                        <button
                          type="button"
                          aria-label={`删除 Agent ${agent.name}`}
                          disabled={busy}
                          onClick={(event) => {
                            setError("");
                            setDeletion({
                              kind: "agents",
                              record: agent,
                              trigger: event.currentTarget,
                            });
                          }}
                        >
                          删除
                        </button>
                      </div>
                    </div>
                    {editor?.kind === "agents" &&
                      editor.record?.id === agent.id &&
                      editorForm}
                  </li>
                ))}
              </ul>
            ) : (
              <p>暂无 Agent。新建后可在阅读助手中选择。</p>
            )}
            {editor?.kind === "agents" && !editor.record && editorForm}
          </section>
          <section
            className="panel reader-panel management-list"
            aria-label="Skill 列表"
          >
            <div className="management-section-header">
              <h3>Skill</h3>
              <button
                type="button"
                disabled={busy}
                onClick={(event) =>
                  startEditing({ kind: "skills" }, event.currentTarget)
                }
              >
                新建 Skill
              </button>
            </div>
            {collection.skills.length ? (
              <ul>
                {collection.skills.map((skill) => (
                  <li key={skill.id}>
                    <div className="management-row">
                      <strong>{skill.name}</strong>
                      <div className="management-actions">
                        <button
                          type="button"
                          aria-label={`编辑 Skill ${skill.name}`}
                          disabled={busy}
                          onClick={(event) =>
                            startEditing(
                              { kind: "skills", record: skill },
                              event.currentTarget,
                            )
                          }
                        >
                          编辑
                        </button>
                        <button
                          type="button"
                          aria-label={`删除 Skill ${skill.name}`}
                          disabled={busy}
                          onClick={(event) => {
                            setError("");
                            setDeletion({
                              kind: "skills",
                              record: skill,
                              trigger: event.currentTarget,
                            });
                          }}
                        >
                          删除
                        </button>
                      </div>
                    </div>
                    {editor?.kind === "skills" &&
                      editor.record?.id === skill.id &&
                      editorForm}
                  </li>
                ))}
              </ul>
            ) : (
              <p>暂无 Skill。请先新建 Skill，再绑定到 Agent。</p>
            )}
            {editor?.kind === "skills" && !editor.record && editorForm}
          </section>
        </>
      )}
      {deletion && (
        <DeleteConfirmation
          filename={deletion.record.name}
          subject={LABEL[deletion.kind]}
          description={`永久删除「${deletion.record.name}」？`}
          busy={busy}
          error={error}
          onCancel={cancelDeletion}
          onConfirm={() => void mutate(deletion.kind, deletion.record.id)}
        />
      )}
    </div>
  );
}

function updateRows<T extends { id: string }>(
  rows: T[],
  id: string | undefined,
  saved: T | null,
): T[] {
  if (!saved) return rows.filter((row) => row.id !== id);
  if (!id) return [...rows, saved];
  return rows.map((row) => (row.id === id ? saved : row));
}

function ConfigurationForm({
  editor,
  collection,
  busy,
  error,
  onSave,
  onCancel,
}: {
  editor: Editor;
  collection: Collection;
  busy: boolean;
  error: string;
  onSave: (changes: AgentDraft | SkillDraft | Partial<AgentDraft>) => void;
  onCancel: () => void;
}) {
  const [name, setName] = useState(editor.record?.name ?? "");
  const [prompt, setPrompt] = useState(
    editor.kind === "agents"
      ? (editor.record?.role_prompt ?? "")
      : (editor.record?.instructions ?? ""),
  );
  const original = editor.kind === "agents" ? editor.record : undefined;
  const [agent, setAgent] = useState<AgentDraft>(original ?? EMPTY_AGENT);
  const nameField = useRef<HTMLInputElement>(null);
  const label = LABEL[editor.kind];
  const title = `${editor.record ? "编辑" : "新建"} ${label}`;
  useEffect(() => nameField.current?.focus(), []);

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (editor.kind === "skills") {
      onSave({ name, instructions: prompt });
      return;
    }
    const paperIds = agent.scope_mode === "library" ? [] : agent.paper_ids;
    // 只编辑名称或提示词时，保留由删除文献产生的空指定范围。
    const scopeUnchanged =
      original &&
      original.scope_mode === agent.scope_mode &&
      original.paper_ids.length === paperIds.length &&
      original.paper_ids.every((id) => paperIds.includes(id));
    onSave({
      name,
      role_prompt: prompt,
      ...((agent.question_templates || original?.question_templates) && {
        question_templates: (agent.question_templates ?? [])
          .map((text) => text.trim())
          .filter(Boolean),
      }),
      skill_ids: agent.skill_ids,
      ...(!scopeUnchanged && {
        scope_mode: agent.scope_mode,
        paper_ids: paperIds,
      }),
    });
  }

  function moveSkill(index: number, offset: number) {
    const ordered = [...agent.skill_ids];
    const [moved] = ordered.splice(index, 1);
    ordered.splice(index + offset, 0, moved);
    setAgent({ ...agent, skill_ids: ordered });
  }

  return (
    <form
      className="panel reader-panel reader-form management-form"
      aria-label={title}
      onSubmit={save}
    >
      <h3>{title}</h3>
      <fieldset disabled={busy} className="management-fields">
        <label>
          名称
          <input
            ref={nameField}
            required
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
        </label>
        <label>
          {editor.kind === "agents" ? "角色提示词" : "技能提示词"}
          <textarea
            required
            rows={5}
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
          />
        </label>
        {editor.kind === "agents" && (
          <>
            <fieldset className="management-bindings">
              <legend>问题模板（可选，最多五个）</legend>
              {(agent.question_templates ?? []).map(
                (text, index, templates) => (
                  <div key={index} className="reader-template-row">
                    <textarea
                      aria-label={`问题模板 ${index + 1}`}
                      rows={2}
                      value={text}
                      onChange={(event) =>
                        setAgent({
                          ...agent,
                          question_templates: templates.map((old, i) =>
                            i === index ? event.target.value : old,
                          ),
                        })
                      }
                    />
                    <button
                      type="button"
                      aria-label={`移除问题模板 ${index + 1}`}
                      onClick={() =>
                        setAgent({
                          ...agent,
                          question_templates: templates.filter(
                            (_, i) => i !== index,
                          ),
                        })
                      }
                    >
                      移除
                    </button>
                  </div>
                ),
              )}
              <button
                type="button"
                disabled={(agent.question_templates?.length ?? 0) >= 5}
                onClick={() =>
                  setAgent({
                    ...agent,
                    question_templates: [
                      ...(agent.question_templates ?? []),
                      "",
                    ],
                  })
                }
              >
                添加问题模板
              </button>
            </fieldset>
            <fieldset className="management-bindings">
              <legend>绑定 Skill</legend>
              {collection.skills.length ? (
                collection.skills.map((skill) => (
                  <label className="management-choice" key={skill.id}>
                    <input
                      type="checkbox"
                      checked={agent.skill_ids.includes(skill.id)}
                      onChange={(event) =>
                        setAgent({
                          ...agent,
                          skill_ids: toggleId(
                            agent.skill_ids,
                            skill.id,
                            event.target.checked,
                          ),
                        })
                      }
                    />
                    {skill.name}
                  </label>
                ))
              ) : (
                <p>请先创建 Skill。</p>
              )}
              {agent.skill_ids.length > 1 && (
                <ol aria-label="技能顺序">
                  {agent.skill_ids.map((id, index) => {
                    const skill = collection.skills.find(
                      (item) => item.id === id,
                    )?.name;
                    return (
                      <li key={id}>
                        {skill}
                        <span className="management-actions">
                          <button
                            type="button"
                            disabled={index === 0}
                            onClick={() => moveSkill(index, -1)}
                            aria-label={`上移 ${skill}`}
                          >
                            上移
                          </button>
                          <button
                            type="button"
                            disabled={index === agent.skill_ids.length - 1}
                            onClick={() => moveSkill(index, 1)}
                            aria-label={`下移 ${skill}`}
                          >
                            下移
                          </button>
                        </span>
                      </li>
                    );
                  })}
                </ol>
              )}
            </fieldset>
            <fieldset className="management-bindings">
              <legend>提问范围</legend>
              <label className="management-choice">
                <input
                  type="radio"
                  name="scope"
                  checked={agent.scope_mode === "library"}
                  onChange={() => setAgent({ ...agent, scope_mode: "library" })}
                />
                整个文献库
              </label>
              <label className="management-choice">
                <input
                  type="radio"
                  name="scope"
                  checked={agent.scope_mode === "selected"}
                  onChange={() =>
                    setAgent({ ...agent, scope_mode: "selected" })
                  }
                />
                指定文献
              </label>
              {agent.scope_mode === "selected" &&
                (collection.papers.length ? (
                  collection.papers.map((paper) => (
                    <label className="management-choice" key={paper.id}>
                      <input
                        type="checkbox"
                        checked={agent.paper_ids.includes(paper.id)}
                        onChange={(event) =>
                          setAgent({
                            ...agent,
                            paper_ids: toggleId(
                              agent.paper_ids,
                              paper.id,
                              event.target.checked,
                            ),
                          })
                        }
                      />
                      {paper.filename}
                    </label>
                  ))
                ) : (
                  <p>
                    暂无已入库文献。<Link to="/library">返回文献库</Link>
                  </p>
                ))}
            </fieldset>
          </>
        )}
        {error && <Feedback error>{error}</Feedback>}
        <div className="management-actions">
          <button className="button-primary" type="submit">
            {busy ? "正在处理。" : `保存 ${label}`}
          </button>
          <button type="button" onClick={onCancel}>
            取消编辑
          </button>
        </div>
      </fieldset>
    </form>
  );
}

function toggleId(ids: string[], id: string, checked: boolean): string[] {
  return checked ? [...ids, id] : ids.filter((item) => item !== id);
}
