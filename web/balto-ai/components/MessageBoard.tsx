"use client";

import { useEffect, useState } from "react";
import Panel from "@/components/Panel";
import type { BoardMessage } from "@/lib/db";

const MAX_MESSAGE = 500;

export default function MessageBoard({ initialMessages }: { initialMessages: BoardMessage[] }) {
  const [messages, setMessages] = useState(initialMessages);
  const [user, setUser] = useState("");
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Naam onthouden tussen bezoeken (puur gemak)
  useEffect(() => {
    try {
      const saved = localStorage.getItem("balto-username");
      if (saved) setUser(saved);
    } catch {}
  }, []);

  // Elke 5 seconden verversen
  useEffect(() => {
    const id = setInterval(async () => {
      try {
        const res = await fetch("/api/messages", { cache: "no-store" });
        if (res.ok) setMessages(await res.json());
      } catch {
        // volgende ronde opnieuw
      }
    }, 5000);
    return () => clearInterval(id);
  }, []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!text.trim() || sending) return;

    setSending(true);
    setError(null);
    try {
      const res = await fetch("/api/messages", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user, message: text }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error ?? "Sending failed");

      setMessages((prev) => [data, ...prev]);
      setText("");
      try {
        localStorage.setItem("balto-username", user);
      } catch {}
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sending failed");
    } finally {
      setSending(false);
    }
  }

  return (
    <Panel title="Chat" className="min-h-0 flex-1">
      <form onSubmit={handleSubmit} className="mb-4 space-y-2.5">
        <input
          value={user}
          onChange={(e) => setUser(e.target.value)}
          aria-label="Your name"
          placeholder="Your name (optional)"
          maxLength={30}
          className="pixel-field"
        />
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              e.currentTarget.form?.requestSubmit();
            }
          }}
          aria-label="Message"
          placeholder="Leave a message for Balto…"
          maxLength={MAX_MESSAGE}
          rows={2}
          className="pixel-field block resize-none"
        />
        <div className="flex items-center gap-3">
          <button
            type="submit"
            disabled={sending || !text.trim()}
            className="h-11 bg-berry px-5 font-pixel text-xl font-semibold text-white shadow-[inset_0_-5px_0_var(--color-berry-dark)] disabled:bg-soft disabled:shadow-none"
          >
            {sending ? "Sending…" : "Send"}
          </button>
          <span className="text-sm text-soft">
            {text.length}/{MAX_MESSAGE}
          </span>
          {error && <span className="text-sm font-semibold text-berry">{error}</span>}
        </div>
      </form>

      <div className="min-h-0 flex-1 overflow-y-auto">
        {messages.length === 0 ? (
          <p className="text-sm text-soft">No messages yet.</p>
        ) : (
          <ul className="space-y-2.5">
            {messages.map((m) => (
              <li key={m.id} className={`px-3.5 py-2.5 ${m.user === "Balto" ? "bg-butter" : "bg-sky"}`}>
                <div className="mb-1 flex items-center gap-2 text-sm text-soft">
                  <span className="font-bold text-ink">{m.user}</span>
                  <span className="ml-auto">day {m.day}, tick {m.tick}</span>
                </div>
                <p className="whitespace-pre-wrap break-words">{m.message}</p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Panel>
  );
}