import { FormEvent, useState } from "react";
import { api, type ChatMessage } from "../api";

export function Assistant() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [tools, setTools] = useState<string[]>([]);

  async function send(e: FormEvent) {
    e.preventDefault();
    const question = input.trim();
    if (!question || busy) return;
    setInput("");
    setBusy(true);
    const history = [...messages];
    setMessages([...history, { role: "user", content: question }]);
    try {
      const reply = await api.ask(question, history);
      setTools(reply.tool_calls.map((t) => `${t.tool}(${JSON.stringify(t.args)})`));
      setMessages((m) => [...m, { role: "assistant", content: reply.answer }]);
    } catch (err) {
      setMessages((m) => [...m, { role: "assistant", content: `Error: ${(err as Error).message}` }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <aside className="assistant">
      <h2>Ask the data</h2>
      <div className="messages">
        {messages.map((m, i) => (
          <p key={i} className={m.role}>{m.content}</p>
        ))}
        {busy && <p className="assistant muted">Thinking…</p>}
      </div>
      {tools.length > 0 && (
        <details>
          <summary>Tools used ({tools.length})</summary>
          <ul>{tools.map((t, i) => <li key={i}><code>{t}</code></li>)}</ul>
        </details>
      )}
      <form onSubmit={send}>
        <input value={input} onChange={(e) => setInput(e.target.value)}
               placeholder="e.g. Which category grew most last quarter?" />
        <button disabled={busy}>Send</button>
      </form>
    </aside>
  );
}
