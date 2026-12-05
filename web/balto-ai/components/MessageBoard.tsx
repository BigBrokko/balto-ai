"use client";

import { useEffect, useState } from "react";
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
      if (!res.ok) throw new Error(data.error ?? "Versturen mislukt");

      setMessages((prev) => [data, ...prev]);
      setText("");
      try {
        localStorage.setItem("balto-username", user);
      } catch {}
    } catch (err) {
      setError(err instanceof Error ? err.message : "Versturen mislukt");
    } finally {
      setSending(false);
    }
  }

  return (
    <section className="flex min-h-0 flex-1 flex-col rounded-lg border-2 border-black p-4">
      <h2 className="mb-4 font-bold">Prikbord</h2>

      <form onSubmit={handleSubmit} className="mb-4 space-y-2">
        <input
          value={user}
          onChange={(e) => setUser(e.target.value)}
          placeholder="Je naam (optioneel)"
          maxLength={30}
          className="w-full rounded border-2 border-black px-3 py-1.5 text-sm"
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
          placeholder="Laat een bericht achter voor Balto…"
          maxLength={MAX_MESSAGE}
          rows={2}
          className="w-full resize-none rounded border-2 border-black px-3 py-1.5 text-sm"
        />
        <div className="flex items-center gap-3">
          <button
            type="submit"
            disabled={sending || !text.trim()}
            className="rounded border-2 border-black bg-black px-3 py-1 text-sm font-semibold text-white disabled:opacity-40"
          >
            {sending ? "Versturen…" : "Plaatsen"}
          </button>
          <span className="text-xs text-gray-500">
            {text.length}/{MAX_MESSAGE}
          </span>
          {error && <span className="text-xs text-red-600">{error}</span>}
        </div>
      </form>

      <div className="min-h-0 flex-1 overflow-y-auto">
        {messages.length === 0 ? (
          <p className="text-sm text-gray-500">Nog geen berichten.</p>
        ) : (
          <ul className="space-y-2">
            {messages.map((m) => (
              <li key={m.id} className="rounded border-2 border-black px-3 py-2">
                <div className="mb-1 flex items-center gap-2 text-xs text-gray-500">
                  <span className="font-semibold text-gray-800">{m.user}</span>
                  <span className="ml-auto">dag {m.day} · tick {m.tick}</span>
                </div>
                <p className="whitespace-pre-wrap break-words text-sm">{m.message}</p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}