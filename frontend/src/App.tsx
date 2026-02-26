import { useEffect, useMemo, useState } from "react";
import { CopilotKitProvider, ProxiedCopilotRuntimeAgent, UseAgentUpdate, useAgent } from "@copilotkit/react-core/v2";

type AgentMode = "search" | "research" | "insight";

type MessageMeta = {
  mode?: string;
  timings_ms?: Record<string, number>;
  citations?: string[];
  partial_results?: boolean;
};

type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  citations?: string[];
  meta?: MessageMeta;
};

type ChatThread = {
  id: string;
  title: string;
  createdAt: string;
  updatedAt: string;
  selectedMode: AgentMode;
  caseId: string;
  messages: ChatMessage[];
};

const AGENT_ID = "research_assistant";
const MODES: AgentMode[] = ["search", "research", "insight"];
const STORAGE_KEY = "deep_agent_threads_v1";

function nowIso() {
  return new Date().toISOString();
}

function safeRandomId(prefix: string): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return `${prefix}_${crypto.randomUUID()}`;
  }
  return `${prefix}_${Math.random().toString(36).slice(2, 10)}`;
}

function makeThread(mode: AgentMode): ChatThread {
  const createdAt = nowIso();
  return {
    id: safeRandomId("thread"),
    title: "New Thread",
    createdAt,
    updatedAt: createdAt,
    selectedMode: mode,
    caseId: "case_demo",
    messages: [],
  };
}

function parseUserQuery(raw: string): string {
  const match = raw.match(/(?:^|\n)QUERY:\s*([\s\S]*)$/);
  return (match?.[1] ?? raw).trim();
}

function parseAssistantPayload(raw: string): { content: string; meta?: MessageMeta; citations: string[] } {
  const marker = "\n\n[META]";
  const idx = raw.lastIndexOf(marker);
  if (idx === -1) {
    return { content: raw, citations: [] };
  }
  const content = raw.slice(0, idx).trim();
  const metaText = raw.slice(idx + marker.length).trim();
  try {
    const meta = JSON.parse(metaText) as MessageMeta;
    const citations = Array.isArray(meta.citations) ? meta.citations : [];
    return { content, meta, citations };
  } catch {
    return { content: raw, citations: [] };
  }
}

function toChatMessages(agentMessages: Array<{ id: string; role: string; content?: string }>): ChatMessage[] {
  const mapped: ChatMessage[] = [];
  for (const msg of agentMessages) {
    if (msg.role !== "user" && msg.role !== "assistant") continue;
    const raw = msg.content ?? "";
    if (msg.role === "user") {
      mapped.push({
        id: msg.id,
        role: "user",
        content: parseUserQuery(raw),
        timestamp: nowIso(),
      });
      continue;
    }
    const parsed = parseAssistantPayload(raw);
    mapped.push({
      id: msg.id,
      role: "assistant",
      content: parsed.content,
      timestamp: nowIso(),
      citations: parsed.citations,
      meta: parsed.meta,
    });
  }
  return mapped;
}

function AppInner() {
  const runtimeUrl = import.meta.env.VITE_COPILOTKIT_RUNTIME_URL ?? "http://127.0.0.1:8123/copilotkit";
  const [threads, setThreads] = useState<ChatThread[]>(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return [makeThread("search")];
      const parsed = JSON.parse(raw) as ChatThread[];
      return parsed.length > 0 ? parsed : [makeThread("search")];
    } catch {
      return [makeThread("search")];
    }
  });
  const [activeThreadId, setActiveThreadId] = useState<string>(() => threads[0]?.id ?? makeThread("search").id);
  const [draft, setDraft] = useState("");

  const { agent } = useAgent({
    agentId: AGENT_ID,
    updates: [
      UseAgentUpdate.OnMessagesChanged,
      UseAgentUpdate.OnRunStatusChanged,
      UseAgentUpdate.OnStateChanged,
    ],
  });

  const activeThread = useMemo(
    () => threads.find((t) => t.id === activeThreadId) ?? threads[0],
    [threads, activeThreadId],
  );

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(threads));
  }, [threads]);

  useEffect(() => {
    if (!activeThread) return;
    agent.threadId = activeThread.id;
    agent.setMessages(
      activeThread.messages.map((m) => ({
        id: m.id,
        role: m.role,
        content: m.content,
      })),
    );
  }, [activeThreadId, agent]);

  useEffect(() => {
    if (!activeThread) return;
    agent.setState({
      mode: activeThread.selectedMode,
      case_id: activeThread.caseId,
      thread_id: activeThread.id,
    });
  }, [activeThread?.selectedMode, activeThread?.caseId, activeThread?.id, agent]);

  useEffect(() => {
    if (!activeThread) return;
    const converted = toChatMessages(agent.messages as Array<{ id: string; role: string; content?: string }>);
    setThreads((prev) => {
      const current = prev.find((thread) => thread.id === activeThread.id);
      if (!current) return prev;
      if (JSON.stringify(current.messages) === JSON.stringify(converted)) {
        return prev;
      }
      return prev.map((thread) =>
        thread.id === activeThread.id
          ? {
              ...thread,
              messages: converted,
              updatedAt: nowIso(),
            }
          : thread,
      );
    });
  }, [agent.messages, activeThread?.id]);

  const createThread = () => {
    const next = makeThread("search");
    setThreads((prev) => [next, ...prev]);
    setActiveThreadId(next.id);
    setDraft("");
  };

  const changeMode = (mode: AgentMode) => {
    if (!activeThread) return;
    setThreads((prev) =>
      prev.map((thread) =>
        thread.id === activeThread.id
          ? { ...thread, selectedMode: mode, updatedAt: nowIso() }
          : thread,
      ),
    );
  };

  const sendMessage = async () => {
    if (!activeThread) return;
    const query = draft.trim();
    if (!query || agent.isRunning) return;

    const wireMessage = [
      `MODE:${activeThread.selectedMode}`,
      `CASE_ID:${activeThread.caseId}`,
      `THREAD_ID:${activeThread.id}`,
      `QUERY:${query}`,
    ].join("\n");

    agent.addMessage({
      id: safeRandomId("msg"),
      role: "user",
      content: wireMessage,
    });

    setDraft("");
    setThreads((prev) =>
      prev.map((thread) =>
        thread.id === activeThread.id && thread.title === "New Thread"
          ? { ...thread, title: query.slice(0, 56), updatedAt: nowIso() }
          : thread,
      ),
    );

    try {
      await agent.runAgent({
        context: [
          { description: "mode", value: activeThread.selectedMode },
          { description: "case_id", value: activeThread.caseId },
          { description: "thread_id", value: activeThread.id },
        ],
      });
    } catch (error) {
      const text = error instanceof Error ? error.message : "Unknown error";
      agent.addMessage({
        id: safeRandomId("err"),
        role: "assistant",
        content: `Request failed: ${text}`,
      });
    }
  };

  if (!activeThread) return null;

  return (
    <div className="app-shell">
      <aside className="left-rail">
        <div className="brand">epstein.ai</div>
        <button className="new-thread-button" onClick={createThread}>
          New Thread
        </button>

        <div className="thread-list">
          {threads.map((thread) => (
            <button
              key={thread.id}
              onClick={() => setActiveThreadId(thread.id)}
              className={thread.id === activeThread.id ? "thread-item active" : "thread-item"}
            >
              <span className="thread-title">{thread.title}</span>
              <span className="thread-meta">{thread.selectedMode}</span>
            </button>
          ))}
        </div>
      </aside>

      <main className="main-stage">
        <header className="top-bar">
          <div className="top-title">{activeThread.title}</div>
          <div className="top-status">{agent.isRunning ? "Running..." : "Ready"}</div>
        </header>

        <div className="mode-row">
          {MODES.map((mode) => (
            <button
              key={mode}
              onClick={() => changeMode(mode)}
              className={activeThread.selectedMode === mode ? "mode-pill active" : "mode-pill"}
            >
              {mode}
            </button>
          ))}
          <span className="runtime-hint">runtime: {runtimeUrl}</span>
        </div>

        <section className="messages">
          {activeThread.messages.length === 0 ? (
            <div className="empty-state">
              <h2>Ask anything</h2>
              <p>Use search for speed, research for synthesis, insight for graph-rag analysis.</p>
            </div>
          ) : (
            activeThread.messages.map((message) => (
              <article key={message.id} className={`message-card ${message.role}`}>
                <div className="message-head">
                  <span>{message.role}</span>
                  {message.meta?.mode ? <span className="mode-chip">{message.meta.mode}</span> : null}
                </div>
                <div className="message-body">{message.content}</div>
                {message.citations && message.citations.length > 0 ? (
                  <div className="sources-block">
                    <div className="sources-title">Sources</div>
                    <ol>
                      {message.citations.map((citation) => (
                        <li key={citation}>
                          <a href={citation} target="_blank" rel="noreferrer">
                            {citation}
                          </a>
                        </li>
                      ))}
                    </ol>
                  </div>
                ) : null}
              </article>
            ))
          )}
        </section>

        <footer className="composer-wrap">
          <div className="composer">
            <textarea
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              placeholder="Ask follow-up"
              rows={2}
              onKeyDown={(event) => {
                if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
                  event.preventDefault();
                  void sendMessage();
                }
              }}
            />
            <button onClick={() => void sendMessage()} disabled={agent.isRunning}>
              {agent.isRunning ? "..." : "Send"}
            </button>
          </div>
        </footer>
      </main>
    </div>
  );
}

export default function App() {
  const runtimeUrl = import.meta.env.VITE_COPILOTKIT_RUNTIME_URL ?? "http://127.0.0.1:8123/copilotkit";
  const localAgent = useMemo(
    () =>
      new ProxiedCopilotRuntimeAgent({
        runtimeUrl,
        transport: "single",
        agentId: AGENT_ID,
        description: "Local Deep Investigation Agent",
      }),
    [runtimeUrl],
  );

  return (
    <CopilotKitProvider
      agents__unsafe_dev_only={{
        [AGENT_ID]: localAgent,
      }}
    >
      <AppInner />
    </CopilotKitProvider>
  );
}
