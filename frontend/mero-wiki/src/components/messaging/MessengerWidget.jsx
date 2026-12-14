import { useCallback, useEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import { MessageCircle, Send, X } from "lucide-react";
import apiClient from "../../api/client";

function MessengerWidget() {
  const { pathname } = useLocation();
  const [authenticated, setAuthenticated] = useState(false);
  const [isOpen, setIsOpen] = useState(false);
  const [conversations, setConversations] = useState([]);
  const [selected, setSelected] = useState(null);
  const [messages, setMessages] = useState([]);
  const [userId, setUserId] = useState(null);
  const [draft, setDraft] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [liveConnected, setLiveConnected] = useState(false);
  const socketRef = useRef(null);
  const endOfMessagesRef = useRef(null);

  useEffect(() => {
    const token = localStorage.getItem("access_token");
    setAuthenticated(Boolean(token && token !== "null" && token !== "undefined"));
  }, [pathname]);

  const loadConversations = useCallback(async () => {
    try {
      const { data } = await apiClient.get("/messages/conversations/");
      setConversations(data);
    } catch (loadError) {
      setError(loadError.response?.data?.errors?.detail || "Unable to load your inbox.");
    }
  }, []);

  const openConversation = useCallback(async (conversation) => {
    setSelected(conversation);
    setLoading(true);
    setError("");
    try {
      const { data } = await apiClient.get(
        `/messages/conversations/${conversation.id}/`,
      );
      setSelected(data.conversation);
      setMessages(data.messages);
      await loadConversations();
    } catch (loadError) {
      setError(loadError.response?.data?.errors?.detail || "Unable to open this conversation.");
    } finally {
      setLoading(false);
    }
  }, [loadConversations]);

  useEffect(() => {
    if (!authenticated) {
      setIsOpen(false);
      setSelected(null);
      setConversations([]);
      setMessages([]);
      socketRef.current?.close();
      socketRef.current = null;
      return;
    }

    apiClient.get("/welcome/")
      .then(({ data }) => setUserId(data.id))
      .catch(() => setUserId(null));
  }, [authenticated]);

  useEffect(() => {
    if (authenticated && isOpen) loadConversations();
  }, [authenticated, isOpen, loadConversations]);

  useEffect(() => {
    const handleOpenConversation = (event) => {
      setIsOpen(true);
      openConversation(event.detail);
    };
    window.addEventListener("merowiki:open-conversation", handleOpenConversation);
    return () => window.removeEventListener("merowiki:open-conversation", handleOpenConversation);
  }, [openConversation]);

  useEffect(() => {
    if (!authenticated || !isOpen || !selected || !userId) return undefined;

    const token = localStorage.getItem("access_token");
    if (!token) return undefined;
    const apiOrigin = new URL(
      apiClient.defaults.baseURL || window.location.origin,
      window.location.origin,
    ).origin;
    const socketProtocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const socket = new WebSocket(
      `${socketProtocol}//${new URL(apiOrigin).host}/ws/messages/${selected.id}/`,
      ["merowiki", `jwt.${token}`],
    );
    socketRef.current = socket;

    socket.onopen = () => {
      setLiveConnected(true);
      setError("");
    };
    socket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === "message") {
        setMessages((current) => (
          current.some((message) => message.id === data.message.id)
            ? current
            : [...current, data.message]
        ));
        loadConversations();
      } else if (data.type === "error") {
        setError(data.message);
      }
    };
    socket.onerror = () => setError("Live messaging disconnected. You can still send a message.");
    socket.onclose = () => setLiveConnected(false);

    return () => {
      socket.close();
      setLiveConnected(false);
      if (socketRef.current === socket) socketRef.current = null;
    };
  }, [authenticated, isOpen, selected, userId, loadConversations]);

  useEffect(() => {
    if (!authenticated || !isOpen || !selected || liveConnected) return undefined;

    const intervalId = window.setInterval(async () => {
      try {
        const { data } = await apiClient.get(
          `/messages/conversations/${selected.id}/`,
        );
        setMessages(data.messages);
        loadConversations();
      } catch {
        setError("Unable to refresh messages.");
      }
    }, 5000);

    return () => window.clearInterval(intervalId);
  }, [authenticated, isOpen, selected, liveConnected, loadConversations]);

  useEffect(() => {
    endOfMessagesRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async (event) => {
    event.preventDefault();
    const body = draft.trim();
    if (!body || !selected) return;
    setError("");

    if (socketRef.current?.readyState === WebSocket.OPEN) {
      socketRef.current.send(JSON.stringify({ body }));
      setDraft("");
      return;
    }

    try {
      const { data } = await apiClient.post(
        `/messages/conversations/${selected.id}/`,
        { body },
      );
      setMessages((current) => (
        current.some((message) => message.id === data.id) ? current : [...current, data]
      ));
      setDraft("");
      loadConversations();
    } catch (sendError) {
      setError(sendError.response?.data?.errors?.body?.[0] || "Unable to send your message.");
    }
  };

  if (!authenticated) return null;

  const unreadTotal = conversations.reduce(
    (total, conversation) => total + conversation.unread_count,
    0,
  );

  return (
    <div className="fixed bottom-5 right-5 z-[70] flex flex-col items-end gap-3">
      {isOpen && (
        <section className="flex h-[min(34rem,calc(100dvh-7rem))] w-[calc(100vw-2.5rem)] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl sm:w-96">
          <header className="flex items-center justify-between bg-blue-700 px-4 py-3 text-white">
            {selected ? (
              <>
                <button
                  type="button"
                  onClick={() => {
                    setSelected(null);
                    setMessages([]);
                    loadConversations();
                  }}
                  className="truncate text-left font-semibold"
                >
                  ‹ Inbox · {selected.other_name}
                </button>
                <button type="button" onClick={() => setIsOpen(false)} aria-label="Close messages">
                  <X size={19} />
                </button>
              </>
            ) : (
              <>
                <h2 className="font-semibold">Messages</h2>
                <button type="button" onClick={() => setIsOpen(false)} aria-label="Close messages">
                  <X size={19} />
                </button>
              </>
            )}
          </header>

          {error && <p role="alert" className="bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}

          {selected ? (
            <>
              <div className="flex-1 space-y-3 overflow-y-auto p-4">
                {loading ? (
                  <p className="text-center text-sm text-slate-500">Loading messages...</p>
                ) : messages.length === 0 ? (
                  <p className="mt-8 text-center text-sm text-slate-500">
                    Start the conversation with {selected.other_name}.
                  </p>
                ) : messages.map((message) => {
                  const mine = message.sender_id === userId;
                  return (
                    <div key={message.id} className={`flex ${mine ? "justify-end" : "justify-start"}`}>
                      <div className={`max-w-[85%] rounded-2xl px-3 py-2 ${mine ? "bg-blue-600 text-white" : "bg-slate-100 text-slate-800"}`}>
                        <p className="whitespace-pre-wrap break-words text-sm">{message.body}</p>
                        <time className={`mt-1 block text-right text-[10px] ${mine ? "text-blue-100" : "text-slate-400"}`}>
                          {new Date(message.sent_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                        </time>
                      </div>
                    </div>
                  );
                })}
                <div ref={endOfMessagesRef} />
              </div>

              <form onSubmit={sendMessage} className="flex items-end gap-2 border-t border-slate-200 p-3">
                <textarea
                  value={draft}
                  onChange={(event) => setDraft(event.target.value)}
                  maxLength={2000}
                  rows={1}
                  aria-label="Write a message"
                  placeholder="Write a message..."
                  className="max-h-24 min-h-10 flex-1 resize-y rounded-xl border border-slate-200 px-3 py-2 text-sm outline-none focus:border-blue-500"
                />
                <button
                  type="submit"
                  disabled={!draft.trim()}
                  aria-label="Send message"
                  className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-blue-600 text-white disabled:opacity-50"
                >
                  <Send size={17} />
                </button>
              </form>
            </>
          ) : (
            <div className="flex-1 overflow-y-auto">
              {conversations.length === 0 ? (
                <p className="px-5 py-10 text-center text-sm text-slate-500">
                  No messages yet. Open a professional profile to start a conversation.
                </p>
              ) : conversations.map((conversation) => (
                <button
                  type="button"
                  key={conversation.id}
                  onClick={() => openConversation(conversation)}
                  className="flex w-full items-center gap-3 border-b border-slate-100 px-4 py-3 text-left hover:bg-slate-50"
                >
                  <span className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-blue-50 font-semibold text-blue-700">
                    {conversation.other_name.slice(0, 1).toUpperCase()}
                  </span>
                  <span className="min-w-0 flex-1">
                    <strong className="block truncate text-sm text-slate-800">{conversation.other_name}</strong>
                    <span className="block truncate text-xs text-slate-500">
                      {conversation.last_message?.body || "Conversation started"}
                    </span>
                  </span>
                  {conversation.unread_count > 0 && (
                    <span className="grid h-5 min-w-5 place-items-center rounded-full bg-blue-600 px-1 text-xs text-white">
                      {conversation.unread_count}
                    </span>
                  )}
                </button>
              ))}
            </div>
          )}
        </section>
      )}

      <button
        type="button"
        onClick={() => setIsOpen((current) => !current)}
        aria-label={isOpen ? "Close messages" : "Open messages"}
        className="relative flex items-center gap-2 rounded-full bg-blue-700 px-5 py-3 font-semibold text-white shadow-lg transition hover:bg-blue-800"
      >
        {isOpen ? <X size={20} /> : <MessageCircle size={20} />}
        <span>Messages</span>
        {unreadTotal > 0 && !isOpen && (
          <span className="absolute -right-1 -top-1 grid h-5 min-w-5 place-items-center rounded-full bg-red-500 px-1 text-xs">
            {unreadTotal}
          </span>
        )}
      </button>
    </div>
  );
}

export default MessengerWidget;
