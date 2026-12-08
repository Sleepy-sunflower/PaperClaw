import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
} from "react";
import type { FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { clearToken, readToken } from "../auth";
import { Feedback } from "../components/Presentation";
import {
  readerList,
  ReaderRequestError,
  type Agent,
  type PaperOption,
} from "../readerConfig";
import {
  readQuestionStream,
  type QuestionInput,
  type QuestionSource,
} from "../questionStream";
import { ReaderCitations } from "./ReaderCitations";
import { ReaderAnswer } from "./ReaderAnswer";

type Library =
  | { phase: "loading" | "failed" }
  | { phase: "loaded"; papers: PaperOption[]; agents: Agent[] };
type Turn = {
  id: number;
  input: QuestionInput;
  agentName: string;
  phase: "waiting" | "streaming" | "answered" | "no_match" | "failed";
  text: string;
  sources: QuestionSource[];
  keywords?: string[];
  error?: string;
};

const MAX_QUESTION_LENGTH = 1000;
const ANSWER_ERROR = "回答未能完成。网络或服务可能暂时不可用，请重试。";

export function ReaderPage({
  visible = true,
}: {
  visible?: boolean;
}): JSX.Element {
  const token = readToken();
  const navigate = useNavigate();
  const [library, setLibrary] = useState<Library>({ phase: "loading" });
  const [reload, setReload] = useState(0);
  const [question, setQuestion] = useState("");
  const [selection, setSelection] = useState({ id: "", replaced: false });
  const [validation, setValidation] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [pdfTurn, setPdfTurn] = useState<number | null>(null);
  const nextTurn = useRef(0);
  const active = useRef<AbortController | null>(null);
  const messages = useRef<HTMLDivElement>(null);
  const followsLatest = useRef(true);
  const composing = useRef(false);
  const questionField = useRef<HTMLTextAreaElement>(null);
  const busy = turns.some(
    ({ phase }) => phase === "waiting" || phase === "streaming",
  );
  const agent =
    library.phase === "loaded"
      ? library.agents.find((item) => item.id === selection.id)
      : undefined;
  const scopedPapers =
    library.phase === "loaded" && agent
      ? agent.scope_mode === "library"
        ? library.papers
        : library.papers.filter((paper) => agent.paper_ids.includes(paper.id))
      : [];
  const hasScope = Boolean(agent && scopedPapers.length);

  const endSession = useCallback(() => {
    clearToken();
    navigate("/login");
  }, [navigate]);

  // Disable sending before the refreshed configuration is available.
  useLayoutEffect(() => {
    setLibrary({ phase: "loading" });
  }, [visible, reload, token]);

  useEffect(() => {
    if (!visible || !token) return;
    const controller = new AbortController();
    void Promise.all([
      readerList<Agent>(token, "agents", controller.signal),
      readerList<PaperOption>(token, "papers", controller.signal),
    ])
      .then(([agents, papers]) => {
        if (controller.signal.aborted) return;
        setSelection((current) => {
          if (agents.some((item) => item.id === current.id)) return current;
          return {
            id:
              agents.find((item) => item.is_default)?.id ?? agents[0]?.id ?? "",
            replaced: Boolean(current.id) || current.replaced,
          };
        });
        setLibrary({ phase: "loaded", agents, papers });
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        if (error instanceof ReaderRequestError && error.status === 401)
          endSession();
        else setLibrary({ phase: "failed" });
      });
    return () => controller.abort();
  }, [endSession, reload, token, visible]);

  useEffect(
    () => () => {
      const controller = active.current;
      active.current = null;
      controller?.abort();
    },
    [token],
  );

  useLayoutEffect(() => {
    const log = messages.current;
    if (visible && log && followsLatest.current)
      log.scrollTop = log.scrollHeight;
  }, [turns, visible]);

  async function ask(
    id: number,
    input: QuestionInput,
    agentName: string,
  ): Promise<void> {
    if (!token || active.current) return;
    const body = messages.current?.parentElement;
    if (body) body.scrollTop = 0;
    const controller = new AbortController();
    active.current = controller;
    const waiting: Turn = {
      id,
      input,
      agentName,
      phase: "waiting",
      text: "",
      sources: [],
    };
    setTurns((current) =>
      current.some((turn) => turn.id === id)
        ? current.map((turn) => (turn.id === id ? waiting : turn))
        : [...current, waiting],
    );
    const timer = window.setTimeout(() => controller.abort(), 120000);
    let failure = ANSWER_ERROR;

    function update(updateTurn: (turn: Turn) => Turn) {
      if (active.current === controller) {
        setTurns((current) =>
          current.map((turn) => (turn.id === id ? updateTurn(turn) : turn)),
        );
      }
    }

    try {
      const response = await fetch("/api/v1/questions", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify(input),
        signal: controller.signal,
      });
      if (active.current !== controller) return;
      if (response.status === 401) {
        endSession();
        return;
      }
      if (!response.ok) {
        if (response.status === 404) {
          failure = "所选 Agent 已不可用。请选择另一项，或前往助手管理。";
          setReload((value) => value + 1);
        } else if (response.status === 503) {
          const body = await response.json();
          if (typeof body.message === "string" && body.message)
            failure = body.message;
        }
        throw new Error("question rejected");
      }
      if (
        !response.headers.get("content-type")?.startsWith("text/event-stream")
      ) {
        throw new Error("incorrect answer content type");
      }
      let keywords: string[] | undefined;
      const outcome = await readQuestionStream(response, {
        keywords: (terms) => {
          keywords = terms;
        },
        sources: (sources) => update((turn) => ({ ...turn, sources })),
        delta: (text) =>
          update((turn) => ({
            ...turn,
            phase: "streaming",
            text: turn.text + text,
          })),
      });
      update((turn) => ({ ...turn, phase: outcome, keywords }));
    } catch {
      update((turn) => ({ ...turn, phase: "failed", error: failure }));
    } finally {
      window.clearTimeout(timer);
      if (active.current === controller) active.current = null;
    }
  }

  function submit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (active.current || !visible || !agent || !hasScope) return;
    const trimmed = question.trim();
    if (!trimmed || [...trimmed].length > MAX_QUESTION_LENGTH) {
      setValidation("请输入 1 至 1000 个字符的问题。");
      return;
    }
    setValidation("");
    setQuestion("");
    followsLatest.current = true;
    void ask(
      ++nextTurn.current,
      { question: trimmed, agent_id: agent.id },
      agent.name,
    );
  }

  if (!token) return <Navigate to="/login" replace />;
  const showComposer = Boolean(
    question ||
    turns.length ||
    (agent && library.phase === "loaded" && library.papers.length),
  );

  return (
    <div className="reader-chat">
      <div className="reader-conversation-body">
        <div
          ref={messages}
          className="reader-messages"
          role="region"
          aria-label="问答消息"
          tabIndex={0}
          onScroll={(event) => {
            const log = event.currentTarget;
            followsLatest.current =
              log.scrollHeight - log.scrollTop - log.clientHeight <= 48;
          }}
        >
          {!turns.length && hasScope && (
            <div className="reader-chat-intro">
              <h3>想了解文献中的什么？</h3>
              <p>选择 Agent 后，就可以针对它绑定的资料提问。</p>
            </div>
          )}
          {library.phase === "loaded" && (!agent || !library.papers.length) && (
            <section className="reader-empty" aria-label="阅读助手状态">
              {agent ? (
                <>
                  <h3>暂无已入库文献</h3>
                  <p>请先上传文献，等待入库完成后再提问。</p>
                  <Link to="/library">返回文献库</Link>
                </>
              ) : (
                <>
                  <h3>暂无 Agent</h3>
                  <p>请先创建 Agent 并绑定 Skill。</p>
                  <Link to="/reader/manage">新建 Agent</Link>
                </>
              )}
            </section>
          )}
          <ol className="reader-turns">
            {turns.map((turn) => (
              <li key={turn.id} className="reader-turn">
                <p className="reader-question" aria-label="你的问题">
                  {turn.input.question}
                </p>
                <section className="reader-reply" aria-label="回答">
                  <h3>{turn.agentName}</h3>
                  {turn.phase === "waiting" && (
                    <Feedback>正在检索并准备回答。</Feedback>
                  )}
                  {turn.phase === "streaming" && (
                    <p className="reader-answer-status" role="status">
                      正在回答。
                    </p>
                  )}
                  {turn.text && <ReaderAnswer text={turn.text} />}
                  {turn.phase === "answered" && (
                    <span className="reader-sr-only" role="status">
                      回答完成。
                    </span>
                  )}
                  {turn.phase === "no_match" && (
                    <Feedback>资料里没有相关内容</Feedback>
                  )}
                  {turn.phase === "failed" && (
                    <Feedback error>
                      {turn.text && <p>已显示的回答未完成。</p>}
                      {turn.error}
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() =>
                          void ask(turn.id, turn.input, turn.agentName)
                        }
                      >
                        重试提问
                      </button>
                    </Feedback>
                  )}
                  {visible &&
                    turn.phase !== "waiting" &&
                    turn.phase !== "streaming" &&
                    (turn.sources.length > 0 ||
                      turn.keywords !== undefined) && (
                      <ReaderCitations
                        sources={turn.sources}
                        keywords={turn.keywords}
                        answer={turn.text}
                        token={token}
                        onSessionEnded={endSession}
                        previewSelected={pdfTurn === turn.id}
                        onPreviewSelected={() => setPdfTurn(turn.id)}
                      />
                    )}
                </section>
              </li>
            ))}
          </ol>
        </div>
        {showComposer && !!agent?.question_templates?.length && (
          <div className="reader-templates" role="group" aria-label="问题模板">
            {agent.question_templates.map((template, index) => (
              <button
                type="button"
                key={index}
                title={template}
                onClick={() => {
                  const next = question ? question + "\n" + template : template;
                  if (Array.from(next).length > MAX_QUESTION_LENGTH) {
                    setValidation("加入模板后问题超过 1000 字，请先缩短草稿。");
                  } else {
                    setQuestion(next);
                    setValidation("");
                  }
                  questionField.current?.focus();
                }}
              >
                {template}
              </button>
            ))}
          </div>
        )}
      </div>
      <div className="reader-composer-area">
        {library.phase === "loading" && (
          <Feedback>正在读取 Agent 和已入库文献。</Feedback>
        )}
        {library.phase === "failed" && (
          <Feedback error>
            Agent 或文献列表没有载入。网络或服务可能暂时不可用。
            <button
              type="button"
              onClick={() => setReload((value) => value + 1)}
            >
              重试
            </button>
          </Feedback>
        )}
        {library.phase === "loaded" && selection.replaced && (
          <Feedback>
            {agent
              ? `原 Agent 已不可用，当前选中「${agent.name}」。`
              : "原 Agent 已不可用，请先创建 Agent。"}
          </Feedback>
        )}
        {showComposer && (
          <form
            className="reader-form reader-composer"
            aria-label="提问"
            onSubmit={submit}
          >
            <textarea
              ref={questionField}
              aria-label="问题"
              placeholder="向文献提问…"
              rows={2}
              value={question}
              onChange={(event) => {
                setQuestion(event.target.value);
                setValidation("");
              }}
              onCompositionStart={() => {
                composing.current = true;
              }}
              onCompositionEnd={() => {
                composing.current = false;
              }}
              onKeyDown={(event) => {
                if (
                  event.key !== "Enter" ||
                  event.shiftKey ||
                  composing.current ||
                  event.nativeEvent.isComposing ||
                  event.nativeEvent.keyCode === 229
                )
                  return;
                event.preventDefault();
                if (!event.repeat) event.currentTarget.form?.requestSubmit();
              }}
            />
            {validation && <Feedback error>{validation}</Feedback>}
            <div className="reader-composer-toolbar">
              {agent && (
                <div className="reader-scope" aria-label="提问范围">
                  {agent.scope_mode === "library" ? (
                    <span>整个文献库</span>
                  ) : scopedPapers.length ? (
                    <details>
                      <summary>{scopedPapers.length} 篇指定文献</summary>
                      <ul>
                        {scopedPapers.map((paper) => (
                          <li key={paper.id}>{paper.filename}</li>
                        ))}
                      </ul>
                    </details>
                  ) : (
                    <span>
                      指定范围已空。
                      <Link to="/reader/manage">重新绑定文献</Link>
                    </span>
                  )}
                </div>
              )}
              <div className="reader-composer-actions">
                <select
                  aria-label="Agent"
                  disabled={!agent}
                  value={agent?.id ?? ""}
                  onChange={(event) =>
                    setSelection({ id: event.target.value, replaced: false })
                  }
                >
                  {library.phase === "loaded" &&
                    library.agents.map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.name}
                      </option>
                    ))}
                  {!agent && <option value="">选择 Agent</option>}
                </select>
                <button
                  type="submit"
                  className="button-primary"
                  disabled={busy || !hasScope}
                >
                  发送
                </button>
              </div>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
