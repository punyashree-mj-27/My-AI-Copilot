/* ===================== My AI Copilot – frontend ===================== */
(() => {
  "use strict";

  // ---------------------------------------------------------------- icons
  const P = {
    plus: '<path d="M12 5v14M5 12h14"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    trash: '<path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6M10 11v6M14 11v6"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
    download: '<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>',
    moon: '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    volume: '<path d="M11 5 6 9H3v6h3l5 4V5z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9 9 0 0 1 0 13"/>',
    stopvol: '<path d="M11 5 6 9H3v6h3l5 4V5z"/><path d="m16 9 5 6M21 9l-5 6"/>',
    file: '<path d="M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
    pdf: '<path d="M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8z"/><path d="M14 3v5h5"/><path d="M8.5 16v-4h1.2a1.2 1.2 0 0 1 0 2.4H8.5M13 12v4h.8a1.7 1.7 0 0 0 0-4zM17 12h-1.6v4M15.4 14h1.3"/>',
    paperclip: '<path d="m21 11-8.6 8.6a5 5 0 0 1-7-7l9.2-9.2a3.3 3.3 0 0 1 4.7 4.7l-9.2 9.2a1.7 1.7 0 0 1-2.4-2.4l8.5-8.5"/>',
    mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
    send: '<path d="M12 19V5M6 11l6-6 6 6"/>',
    stop: '<rect x="7" y="7" width="10" height="10" rx="1.5" fill="currentColor"/>',
    copy: '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a1 1 0 0 1 1-1h10"/>',
    check: '<path d="m5 12 5 5 9-10"/>',
    pen: '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="m13.5 6.5 4 4"/>',
    spark: '<path d="M12 3c.8 4.3 3.2 6.7 7.5 7.5-4.3.8-6.7 3.2-7.5 7.5-.8-4.3-3.2-6.7-7.5-7.5C8.8 9.7 11.2 7.3 12 3z"/>',
    calendar: '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>',
    refresh: '<path d="M20 11a8 8 0 0 0-14-4.5L4 9M4 4v5h5M4 13a8 8 0 0 0 14 4.5l2-2.5M20 20v-5h-5"/>',
  };
  const icon = (n) => `<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">${P[n] || ""}</svg>`;
  const paintIcons = (root = document) =>
    root.querySelectorAll("[data-icon]").forEach((el) => {
      if (!el.querySelector(":scope > svg.ic")) el.insertAdjacentHTML("afterbegin", icon(el.dataset.icon));
    });
  const setIcon = (el, n) => { el.dataset.icon = n; el.querySelector(":scope > svg.ic")?.remove(); el.insertAdjacentHTML("afterbegin", icon(n)); };

  // ---------------------------------------------------------------- dom
  const $ = (id) => document.getElementById(id);
  const el = {
    app: $("app"), sidebar: $("sidebar"), scrim: $("scrim"), chatList: $("chatList"), search: $("searchInput"),
    newChat: $("newChatBtn"), clearAll: $("clearAllBtn"), modelPill: $("modelPill"), modelName: $("modelName"),
    openSidebar: $("openSidebar"), closeSidebar: $("closeSidebar"), title: $("chatTitle"),
    autoSpeak: $("autoSpeakBtn"), download: $("downloadBtn"), downloadMenu: $("downloadMenu"), theme: $("themeBtn"),
    thread: $("thread"), welcome: $("welcome"), messages: $("messages"), greeting: $("greeting"),
    docBar: $("docBar"), quick: $("quickActions"), composer: $("composer"), input: $("input"),
    attach: $("attachBtn"), file: $("fileInput"), mic: $("micBtn"), rec: $("recIndicator"), recTime: $("recTime"),
    send: $("sendBtn"), counter: $("counter"), toasts: $("toasts"),
    modal: $("modal"), modalTitle: $("modalTitle"), modalText: $("modalText"), modalInput: $("modalInput"),
    modalOk: $("modalOk"), modalCancel: $("modalCancel"),
  };

  // ---------------------------------------------------------------- state
  const store = {
    get: (k, d) => { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch { return d; } },
    set: (k, v) => { try { localStorage.setItem(k, v); } catch {} },
  };
  const uuid = () => (crypto.randomUUID ? crypto.randomUUID() :
    "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
      const r = (Math.random() * 16) | 0; return (c === "x" ? r : (r & 0x3) | 0x8).toString(16);
    }));
  let clientId = store.get("copilot.clientId", "");
  if (!/^[A-Za-z0-9-]{8,64}$/.test(clientId)) { clientId = uuid(); store.set("copilot.clientId", clientId); }

  const state = {
    config: { max_message_chars: 8000, max_pdf_mb: 15 },
    chats: [],
    chatId: null,
    documents: [],
    streaming: null, // AbortController
    autoSpeak: store.get("copilot.autoSpeak", "0") === "1",
  };

  // ---------------------------------------------------------------- api
  async function api(path, opts = {}) {
    const headers = { "X-Client-Id": clientId, ...(opts.headers || {}) };
    if (opts.json !== undefined) { headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(opts.json); }
    const res = await fetch(path, { ...opts, headers });
    if (!res.ok) {
      let msg = `Request failed (${res.status})`;
      try { const j = await res.json(); if (j.detail) msg = typeof j.detail === "string" ? j.detail : msg; } catch {}
      const err = new Error(msg); err.status = res.status; throw err;
    }
    return res;
  }
  const apiJson = async (p, o) => { const r = await api(p, o); return r.status === 204 ? null : r.json(); };

  // ---------------------------------------------------------------- ui helpers
  function toast(msg, type = "") {
    const t = document.createElement("div");
    t.className = "toast " + type; t.textContent = msg;
    el.toasts.appendChild(t);
    setTimeout(() => t.remove(), type === "error" ? 5500 : 2800);
  }

  function modal({ title, text = "", input = null, ok = "OK", danger = false }) {
    return new Promise((resolve) => {
      el.modalTitle.textContent = title; el.modalText.textContent = text;
      el.modalText.hidden = !text;
      el.modalInput.hidden = input === null; el.modalInput.value = input ?? "";
      el.modalOk.textContent = ok; el.modalOk.className = "btn " + (danger ? "danger" : "primary");
      el.modal.hidden = false;
      (input !== null ? el.modalInput : el.modalOk).focus();
      if (input !== null) el.modalInput.select();
      const done = (v) => { el.modal.hidden = true; cleanup(); resolve(v); };
      const onOk = () => done(input !== null ? el.modalInput.value.trim() : true);
      const onCancel = () => done(input !== null ? null : false);
      const onKey = (e) => { if (e.key === "Escape") onCancel(); if (e.key === "Enter" && input !== null) onOk(); };
      const onBg = (e) => { if (e.target === el.modal) onCancel(); };
      function cleanup() {
        el.modalOk.removeEventListener("click", onOk); el.modalCancel.removeEventListener("click", onCancel);
        document.removeEventListener("keydown", onKey); el.modal.removeEventListener("click", onBg);
      }
      el.modalOk.addEventListener("click", onOk); el.modalCancel.addEventListener("click", onCancel);
      document.addEventListener("keydown", onKey); el.modal.addEventListener("click", onBg);
    });
  }

  const escapeHtml = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function renderMarkdown(text) {
    if (window.marked && window.DOMPurify) {
      const html = window.marked.parse(text, { gfm: true, breaks: true });
      return window.DOMPurify.sanitize(html);
    }
    // Fallback if the CDN libraries could not load.
    return escapeHtml(text)
      .replace(/```([\s\S]*?)```/g, (_, c) => `<pre><code>${c.replace(/^\w*\n/, "")}</code></pre>`)
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .split(/\n{2,}/).map((p) => (p.startsWith("<pre>") ? p : `<p>${p.replace(/\n/g, "<br>")}</p>`)).join("");
  }

  function enhanceContent(container) {
    container.querySelectorAll("a").forEach((a) => { a.target = "_blank"; a.rel = "noopener noreferrer"; });
    container.querySelectorAll("pre").forEach((pre) => {
      if (pre.querySelector(".copy-code")) return;
      const b = document.createElement("button");
      b.className = "copy-code"; b.type = "button"; b.textContent = "Copy";
      b.onclick = () => copyText(pre.querySelector("code")?.innerText || pre.innerText, () => { b.textContent = "Copied"; setTimeout(() => (b.textContent = "Copy"), 1500); });
      pre.appendChild(b);
    });
  }

  async function copyText(text, onDone) {
    try { await navigator.clipboard.writeText(text); }
    catch {
      const ta = document.createElement("textarea"); ta.value = text; document.body.appendChild(ta);
      ta.select(); document.execCommand("copy"); ta.remove();
    }
    onDone ? onDone() : toast("Copied to clipboard");
  }

  const nearBottom = () => el.thread.scrollHeight - el.thread.scrollTop - el.thread.clientHeight < 140;
  const scrollToBottom = (force = false) => { if (force || nearBottom()) el.thread.scrollTop = el.thread.scrollHeight; };

  function setWelcome(show) { el.welcome.classList.toggle("hidden", !show); }

  function setTitle(t) { el.title.textContent = t || "New chat"; document.title = (t && t !== "New chat" ? t + " · " : "") + (state.config.app_name || "My AI Copilot"); }

  function greeting() {
    const h = new Date().getHours();
    const part = h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
    el.greeting.textContent = `${part}! How can I help you today?`;
  }

  // ---------------------------------------------------------------- sidebar
  function groupLabel(iso) {
    const d = new Date(iso), now = new Date();
    const day = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
    const diff = Math.round((day(now) - day(d)) / 86400000);
    if (diff <= 0) return "Today";
    if (diff === 1) return "Yesterday";
    if (diff < 7) return "Previous 7 days";
    if (diff < 30) return "Previous 30 days";
    return "Older";
  }

  function renderChatList() {
    const q = el.search.value.trim().toLowerCase();
    const chats = state.chats.filter((c) => !q || c.title.toLowerCase().includes(q));
    el.chatList.innerHTML = "";
    if (!chats.length) {
      el.chatList.innerHTML = `<div class="empty-list">${q ? "No chats match your search." : "Your conversations will appear here."}</div>`;
      return;
    }
    let last = "";
    for (const c of chats) {
      const g = groupLabel(c.updated_at);
      if (g !== last) { el.chatList.insertAdjacentHTML("beforeend", `<div class="group-label">${g}</div>`); last = g; }
      const item = document.createElement("div");
      item.className = "chat-item" + (c.id === state.chatId ? " active" : "");
      item.setAttribute("role", "button"); item.tabIndex = 0; item.dataset.id = c.id;
      item.innerHTML = `<span class="t"></span><span class="acts">
        <button class="ren" title="Rename" aria-label="Rename">${icon("pen")}</button>
        <button class="del" title="Delete" aria-label="Delete">${icon("trash")}</button></span>`;
      item.querySelector(".t").textContent = c.title;
      item.querySelector(".t").title = c.title;
      el.chatList.appendChild(item);
    }
  }

  async function loadChats() {
    try { state.chats = await apiJson("/api/chats"); }
    catch (e) { toast(e.message, "error"); state.chats = []; }
    renderChatList();
  }

  function upsertChat(chat) {
    const i = state.chats.findIndex((c) => c.id === chat.id);
    const prev = i >= 0 ? state.chats.splice(i, 1)[0] : {};
    state.chats.unshift({ ...prev, ...chat, updated_at: new Date().toISOString() });
    renderChatList();
  }

  el.chatList.addEventListener("click", async (e) => {
    const item = e.target.closest(".chat-item"); if (!item) return;
    const id = item.dataset.id;
    if (e.target.closest(".del")) {
      e.stopPropagation();
      const chat = state.chats.find((c) => c.id === id);
      if (!(await modal({ title: "Delete chat?", text: `"${chat?.title}" will be permanently deleted.`, ok: "Delete", danger: true }))) return;
      try {
        await api(`/api/chats/${id}`, { method: "DELETE" });
        state.chats = state.chats.filter((c) => c.id !== id);
        if (state.chatId === id) newChat(); else renderChatList();
        toast("Chat deleted");
      } catch (err) { toast(err.message, "error"); }
      return;
    }
    if (e.target.closest(".ren")) {
      e.stopPropagation();
      const chat = state.chats.find((c) => c.id === id);
      const name = await modal({ title: "Rename chat", input: chat?.title || "", ok: "Save" });
      if (!name) return;
      try {
        await apiJson(`/api/chats/${id}`, { method: "PATCH", json: { title: name } });
        chat.title = name; renderChatList(); if (state.chatId === id) setTitle(name);
      } catch (err) { toast(err.message, "error"); }
      return;
    }
    openChat(id);
  });
  el.chatList.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.classList.contains("chat-item")) openChat(e.target.dataset.id); });
  el.search.addEventListener("input", renderChatList);

  el.clearAll.addEventListener("click", async () => {
    if (!state.chats.length) return toast("There is no history to clear.");
    if (!(await modal({ title: "Clear all chat history?", text: "All conversations and uploaded PDFs will be permanently deleted.", ok: "Delete all", danger: true }))) return;
    try { await api("/api/chats", { method: "DELETE" }); state.chats = []; newChat(); toast("Chat history cleared"); }
    catch (err) { toast(err.message, "error"); }
  });

  const openSidebar = () => el.app.classList.add("sidebar-open");
  const closeSidebar = () => el.app.classList.remove("sidebar-open");
  el.openSidebar.addEventListener("click", openSidebar);
  el.closeSidebar.addEventListener("click", closeSidebar);
  el.scrim.addEventListener("click", closeSidebar);

  // ---------------------------------------------------------------- chat view
  function newChat() {
    stopStreaming(true); stopSpeaking();
    state.chatId = null; state.documents = [];
    el.messages.innerHTML = ""; setWelcome(true); setTitle("New chat");
    renderDocs(); renderChatList(); closeSidebar();
    if (location.hash) history.replaceState(null, "", location.pathname);
    el.input.focus();
  }

  async function openChat(id) {
    if (state.streaming) stopStreaming(true);
    stopSpeaking(); closeSidebar();
    try {
      const chat = await apiJson(`/api/chats/${id}`);
      state.chatId = chat.id; state.documents = chat.documents;
      setTitle(chat.title);
      el.messages.innerHTML = "";
      chat.messages.forEach((m) => addMessage(m));
      setWelcome(!chat.messages.length && !chat.documents.length);
      renderDocs(); renderChatList();
      history.replaceState(null, "", `#/c/${chat.id}`);
      requestAnimationFrame(() => scrollToBottom(true));
    } catch (err) {
      if (err.status === 404) { toast("That chat no longer exists."); newChat(); loadChats(); }
      else toast(err.message, "error");
    }
  }

  async function ensureChat() {
    if (state.chatId) return state.chatId;
    const chat = await apiJson("/api/chats", { method: "POST", json: {} });
    state.chatId = chat.id; upsertChat(chat);
    history.replaceState(null, "", `#/c/${chat.id}`);
    return chat.id;
  }

  function addMessage(m, { streaming = false } = {}) {
    const wrap = document.createElement("div");
    wrap.className = `msg ${m.role}` + (streaming ? " streaming" : "");
    if (m.id) wrap.dataset.id = m.id;
    if (m.role === "user") {
      wrap.innerHTML = `<div class="bubble"></div>`;
      wrap.querySelector(".bubble").textContent = m.content;
    } else {
      wrap.innerHTML = `<img class="avatar" src="/static/favicon.svg" alt="" /><div class="body"><div class="content"></div></div>`;
      const content = wrap.querySelector(".content");
      if (streaming && !m.content) {
        content.innerHTML = `<div class="thinking"><span class="dots"><i></i><i></i><i></i></span>Thinking…</div>`;
      } else {
        content.innerHTML = renderMarkdown(m.content); enhanceContent(content);
        if (!streaming) addActions(wrap, m);
      }
    }
    el.messages.appendChild(wrap);
    return wrap;
  }

  function addActions(wrap, m) {
    const body = wrap.querySelector(".body");
    body.querySelector(".msg-actions")?.remove();
    const bar = document.createElement("div");
    bar.className = "msg-actions";
    bar.innerHTML = `
      <button data-act="copy" title="Copy">${icon("copy")}<span class="lbl">Copy</span></button>
      <button data-act="speak" title="Read aloud">${icon("volume")}<span class="lbl">Read aloud</span></button>
      <span class="dropdown"><button data-act="dl" title="Download response">${icon("download")}<span class="lbl">Download</span></button>
        <div class="menu"><button data-fmt="txt">${icon("file")}Response as TXT</button><button data-fmt="pdf">${icon("pdf")}Response as PDF</button></div></span>`;
    body.appendChild(bar);
    wrap._raw = m.content;
  }

  el.messages.addEventListener("click", async (e) => {
    const wrap = e.target.closest(".msg.assistant"); if (!wrap) return;
    const btn = e.target.closest("button"); if (!btn) return;
    const raw = wrap._raw || wrap.querySelector(".content").innerText;
    if (btn.dataset.act === "copy") {
      copyText(raw, () => { setIcon(btn, "check"); setTimeout(() => setIcon(btn, "copy"), 1400); });
    } else if (btn.dataset.act === "speak") {
      if (btn.classList.contains("on")) stopSpeaking(); else speak(raw, btn);
    } else if (btn.dataset.act === "dl") {
      e.stopPropagation(); closeMenus(); btn.nextElementSibling.classList.add("open");
    } else if (btn.dataset.fmt) {
      closeMenus();
      const id = wrap.dataset.id;
      if (btn.dataset.fmt === "txt" && !id) return saveBlob(new Blob([raw], { type: "text/plain" }), "response.txt");
      if (!id) return toast("Please wait until the response is saved.");
      downloadFrom(`/api/messages/${id}/export?format=${btn.dataset.fmt}`, `response.${btn.dataset.fmt}`);
    }
  });

  // ---------------------------------------------------------------- sending
  function updateComposer() {
    const len = el.input.value.length;
    el.input.style.height = "auto";
    el.input.style.height = Math.min(el.input.scrollHeight, 220) + "px";
    const max = state.config.max_message_chars;
    el.counter.textContent = len > max * 0.8 ? `${len}/${max}` : "";
    if (!state.streaming) el.send.disabled = !el.input.value.trim() || len > max;
  }
  el.input.addEventListener("input", updateComposer);
  el.input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing && !matchMedia("(pointer: coarse)").matches) {
      e.preventDefault(); el.composer.requestSubmit();
    }
  });
  el.composer.addEventListener("submit", (e) => {
    e.preventDefault();
    if (state.streaming) { stopStreaming(); return; }
    const text = el.input.value.trim();
    if (text) sendMessage(text);
  });

  function setStreamingUI(on) {
    el.send.classList.toggle("stop", on);
    setIcon(el.send, on ? "stop" : "send");
    el.send.title = on ? "Stop generating" : "Send";
    el.send.disabled = on ? false : !el.input.value.trim();
  }

  // Graceful stop: ask the server to stop (it saves the partial answer and ends the stream).
  // hard=true just drops the connection (used when switching chats; the server still saves).
  function stopStreaming(hard = false) {
    const s = state.streaming; if (!s) return;
    if (hard) { s.ctrl.abort(); return; }
    s.stopping = true;
    api(`/api/chats/${s.chatId}/stop`, { method: "POST" }).catch(() => s.ctrl.abort());
    setTimeout(() => { if (state.streaming === s) s.ctrl.abort(); }, 4000);
  }

  async function sendMessage(text) {
    stopSpeaking();
    el.input.value = ""; updateComposer();
    setWelcome(false);
    let chatId;
    try { chatId = await ensureChat(); }
    catch (err) { toast(err.message, "error"); el.input.value = text; updateComposer(); return; }

    const userEl = addMessage({ role: "user", content: text });
    const botEl = addMessage({ role: "assistant", content: "" }, { streaming: true });
    const content = botEl.querySelector(".content");
    scrollToBottom(true);

    const ctrl = new AbortController();
    const session = { ctrl, chatId, stopping: false };
    state.streaming = session; setStreamingUI(true);
    let full = "", pending = false, finalMsg = null, failed = null;

    const paint = () => {
      pending = false;
      const stick = nearBottom();
      content.innerHTML = renderMarkdown(full); enhanceContent(content);
      if (stick) scrollToBottom(true);
    };

    try {
      const res = await api(`/api/chats/${chatId}/messages`, { method: "POST", json: { content: text }, signal: ctrl.signal });
      const reader = res.body.getReader();
      const dec = new TextDecoder();
      let buf = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        let nl;
        while ((nl = buf.indexOf("\n")) >= 0) {
          const line = buf.slice(0, nl).trim(); buf = buf.slice(nl + 1);
          if (!line) continue;
          const ev = JSON.parse(line);
          if (ev.type === "start") {
            userEl.dataset.id = ev.user_message.id; setTitle(ev.title);
            upsertChat({ id: chatId, title: ev.title });
          } else if (ev.type === "delta") {
            full += ev.text;
            if (!pending) { pending = true; requestAnimationFrame(paint); }
          } else if (ev.type === "done") {
            finalMsg = ev.message;
          } else if (ev.type === "error") {
            failed = ev;
          }
        }
      }
    } catch (err) {
      if (err.name !== "AbortError") failed = { message: err.message, rollback: !full };
    } finally {
      state.streaming = null; setStreamingUI(false); updateComposer();
    }

    botEl.classList.remove("streaming");
    if (failed && failed.rollback) {
      userEl.remove(); botEl.remove();
      el.input.value = text; updateComposer();
      if (!el.messages.children.length && !state.documents.length) setWelcome(true);
      toast(failed.message, "error");
      return;
    }
    if (!full) {
      // Stopped before any text arrived.
      botEl.remove();
      if (ctrl.signal.aborted || session.stopping) toast("Generation stopped");
      return;
    }
    paint();
    const msg = finalMsg || { role: "assistant", content: full };
    if (msg.id) botEl.dataset.id = msg.id;
    addActions(botEl, { ...msg, content: full });
    if (failed) botEl.querySelector(".body").insertAdjacentHTML("beforeend", `<div class="note">${escapeHtml(failed.message)}</div>`);
    if (ctrl.signal.aborted && !msg.id) setTimeout(() => syncIds(chatId), 800); // partial reply saved server-side
    if (session.stopping) toast("Generation stopped");
    if (state.autoSpeak && !ctrl.signal.aborted && !session.stopping) speak(full, botEl.querySelector('[data-act="speak"]'));
  }

  async function syncIds(chatId) {
    if (state.chatId !== chatId || state.streaming) return;
    try {
      const chat = await apiJson(`/api/chats/${chatId}`);
      const bots = [...el.messages.querySelectorAll(".msg.assistant")];
      const saved = chat.messages.filter((m) => m.role === "assistant");
      bots.forEach((b, i) => { if (!b.dataset.id && saved[i]) b.dataset.id = saved[i].id; });
    } catch {}
  }

  // Suggestions & quick actions
  document.addEventListener("click", (e) => {
    const s = e.target.closest("[data-prompt],[data-upload]");
    if (!s || !(el.welcome.contains(s) || el.quick.contains(s))) return;
    if (s.dataset.upload) return el.file.click();
    if (state.streaming) return;
    sendMessage(s.dataset.prompt);
  });

  // ---------------------------------------------------------------- PDFs
  function renderDocs(loadingName) {
    el.docBar.innerHTML = "";
    for (const d of state.documents) {
      const chip = document.createElement("div");
      chip.className = "doc-chip";
      chip.innerHTML = `<span class="pdf-badge">PDF</span><span class="name"></span><span class="meta">${d.pages} page${d.pages === 1 ? "" : "s"}</span>
        <button title="Remove document" aria-label="Remove document">${icon("x")}</button>`;
      chip.querySelector(".name").textContent = d.filename; chip.querySelector(".name").title = d.filename;
      chip.querySelector("button").onclick = () => removeDoc(d);
      el.docBar.appendChild(chip);
    }
    if (loadingName) {
      el.docBar.insertAdjacentHTML("beforeend", `<div class="doc-chip loading"><span class="pdf-badge">PDF</span><span class="name">${escapeHtml(loadingName)}</span><span class="meta">Reading</span></div>`);
    }
    el.docBar.hidden = !state.documents.length && !loadingName;
    el.quick.hidden = !state.documents.length;
  }

  el.attach.addEventListener("click", () => el.file.click());
  el.file.addEventListener("change", async () => {
    const f = el.file.files[0]; el.file.value = "";
    if (!f) return;
    if (!/\.pdf$/i.test(f.name) && f.type !== "application/pdf") return toast("Please choose a PDF file.", "error");
    if (f.size > state.config.max_pdf_mb * 1024 * 1024) return toast(`PDF is larger than ${state.config.max_pdf_mb} MB.`, "error");
    el.attach.classList.add("busy"); renderDocs(f.name);
    try {
      const chatId = await ensureChat();
      const fd = new FormData(); fd.append("file", f);
      const doc = await apiJson(`/api/chats/${chatId}/documents`, { method: "POST", body: fd });
      state.documents.push(doc);
      setTitle(doc.chat_title); upsertChat({ id: chatId, title: doc.chat_title });
      setWelcome(false);
      const note = document.createElement("div");
      note.className = "doc-msg"; note.innerHTML = `${icon("pdf")}<span></span>`;
      note.querySelector("span").textContent = `${doc.filename} uploaded · ${doc.pages} page${doc.pages === 1 ? "" : "s"} · ask me anything about it`;
      el.messages.appendChild(note); scrollToBottom(true);
      toast("PDF ready. Ask a question or pick a quick action.");
    } catch (err) { toast(err.message, "error"); }
    finally { el.attach.classList.remove("busy"); renderDocs(); requestAnimationFrame(() => scrollToBottom(true)); }
  });

  async function removeDoc(d) {
    if (!(await modal({ title: "Remove document?", text: `"${d.filename}" will no longer be used to answer questions in this chat.`, ok: "Remove", danger: true }))) return;
    try {
      await api(`/api/chats/${state.chatId}/documents/${d.id}`, { method: "DELETE" });
      state.documents = state.documents.filter((x) => x.id !== d.id); renderDocs();
    } catch (err) { toast(err.message, "error"); }
  }

  // drag & drop
  ["dragover", "drop"].forEach((t) => document.addEventListener(t, (e) => {
    if (!e.dataTransfer?.types?.includes("Files")) return;
    e.preventDefault();
    if (t === "drop" && e.dataTransfer.files[0]) {
      const dt = new DataTransfer(); dt.items.add(e.dataTransfer.files[0]);
      el.file.files = dt.files; el.file.dispatchEvent(new Event("change"));
    }
  }));

  // ---------------------------------------------------------------- voice input (Groq Whisper)
  let rec = null, recChunks = [], recTimer = null, recStart = 0, recStream = null;
  const MAX_REC_MS = 120000;

  function pickMime() {
    const types = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus", "audio/ogg"];
    return types.find((t) => window.MediaRecorder?.isTypeSupported?.(t)) || "";
  }

  async function startRecording() {
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      return toast("Voice input needs a modern browser and a secure (https) connection.", "error");
    }
    try { recStream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
    catch { return toast("Microphone permission was denied.", "error"); }
    stopSpeaking();
    const mime = pickMime();
    rec = new MediaRecorder(recStream, mime ? { mimeType: mime } : undefined);
    recChunks = [];
    rec.ondataavailable = (e) => e.data.size && recChunks.push(e.data);
    rec.onstop = onRecordingStop;
    rec.start(250);
    recStart = Date.now();
    el.mic.classList.add("recording"); el.mic.title = "Stop recording";
    el.rec.hidden = false;
    recTimer = setInterval(() => {
      const s = Math.floor((Date.now() - recStart) / 1000);
      el.recTime.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
      if (Date.now() - recStart > MAX_REC_MS) stopRecording();
    }, 250);
  }

  function stopRecording() {
    if (rec && rec.state !== "inactive") rec.stop();
    clearInterval(recTimer);
    recStream?.getTracks().forEach((t) => t.stop());
    el.mic.classList.remove("recording"); el.mic.title = "Voice input";
    el.rec.hidden = true; el.recTime.textContent = "0:00";
  }

  async function onRecordingStop() {
    const type = rec.mimeType || "audio/webm";
    const blob = new Blob(recChunks, { type });
    rec = null;
    if (blob.size < 1500) return toast("I didn't catch that. Hold on a little longer.");
    const ext = type.includes("mp4") ? "m4a" : type.includes("ogg") ? "ogg" : "webm";
    const fd = new FormData();
    fd.append("audio", blob, `speech.${ext}`);
    el.mic.classList.add("busy");
    const ph = el.input.placeholder; el.input.placeholder = "Transcribing…";
    try {
      const { text } = await apiJson("/api/transcribe", { method: "POST", body: fd });
      if (!text) toast("No speech detected.");
      else {
        el.input.value = (el.input.value ? el.input.value.trimEnd() + " " : "") + text;
        updateComposer(); el.input.focus();
      }
    } catch (err) { toast(err.message, "error"); }
    finally { el.mic.classList.remove("busy"); el.input.placeholder = ph; }
  }

  el.mic.addEventListener("click", () => (rec ? stopRecording() : startRecording()));

  // ---------------------------------------------------------------- text-to-speech
  let speakingBtn = null;
  const synth = window.speechSynthesis;

  function plainForSpeech(md) {
    return md
      .replace(/```[\s\S]*?```/g, " (code block omitted) ")
      .replace(/`([^`]+)`/g, "$1")
      .replace(/!\[[^\]]*\]\([^)]*\)/g, "")
      .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
      .replace(/^#{1,6}\s+/gm, "")
      .replace(/^\s*[-*+]\s+/gm, "")
      .replace(/^\s*>\s?/gm, "")
      .replace(/\|/g, " ")
      .replace(/[*_~]{1,3}/g, "")
      .replace(/\n{2,}/g, ". ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function pickVoice() {
    const voices = synth.getVoices();
    const lang = (navigator.language || "en-US").toLowerCase();
    const base = lang.split("-")[0];
    const score = (v) => (v.lang.toLowerCase() === lang ? 4 : v.lang.toLowerCase().startsWith(base) ? 2 : 0)
      + (/natural|neural|google|microsoft|samantha/i.test(v.name) ? 1 : 0);
    return voices.slice().sort((a, b) => score(b) - score(a))[0] || null;
  }

  function speak(md, btn) {
    if (!synth) return toast("Text-to-speech is not supported in this browser.", "error");
    stopSpeaking();
    const text = plainForSpeech(md);
    // Chrome stops long utterances; speak sentence-sized chunks instead.
    const parts = text.match(/[^.!?]+[.!?]+|\S[^.!?]*$/g) || [text];
    const chunks = [];
    for (const p of parts) {
      const last = chunks[chunks.length - 1];
      if (last && (last + p).length < 220) chunks[chunks.length - 1] = last + " " + p.trim();
      else chunks.push(p.trim());
    }
    const voice = pickVoice();
    speakingBtn = btn || null;
    if (btn) { btn.classList.add("on"); setIcon(btn, "stopvol"); btn.title = "Stop reading"; const l = btn.querySelector(".lbl"); if (l) l.textContent = "Stop"; }
    chunks.forEach((c, i) => {
      const u = new SpeechSynthesisUtterance(c);
      if (voice) { u.voice = voice; u.lang = voice.lang; }
      u.rate = 1.02;
      if (i === chunks.length - 1) u.onend = () => resetSpeakBtn();
      u.onerror = () => resetSpeakBtn();
      synth.speak(u);
    });
  }

  function resetSpeakBtn() {
    const btn = speakingBtn; speakingBtn = null;
    if (btn) { btn.classList.remove("on"); setIcon(btn, "volume"); btn.title = "Read aloud"; const l = btn.querySelector(".lbl"); if (l) l.textContent = "Read aloud"; }
  }
  function stopSpeaking() { if (synth && (synth.speaking || synth.pending)) synth.cancel(); resetSpeakBtn(); }
  if (synth) synth.onvoiceschanged = () => synth.getVoices();

  function paintAutoSpeak() {
    el.autoSpeak.setAttribute("aria-pressed", String(state.autoSpeak));
    el.autoSpeak.title = state.autoSpeak ? "Auto read-aloud is ON" : "Read answers aloud automatically";
  }
  el.autoSpeak.addEventListener("click", () => {
    state.autoSpeak = !state.autoSpeak; store.set("copilot.autoSpeak", state.autoSpeak ? "1" : "0");
    paintAutoSpeak(); if (!state.autoSpeak) stopSpeaking();
    toast(state.autoSpeak ? "New answers will be read aloud" : "Auto read-aloud turned off");
  });

  // ---------------------------------------------------------------- downloads
  function saveBlob(blob, name) {
    const url = URL.createObjectURL(blob);
    const a = Object.assign(document.createElement("a"), { href: url, download: name });
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
  }

  async function downloadFrom(path, fallbackName) {
    try {
      const res = await api(path);
      const cd = res.headers.get("Content-Disposition") || "";
      const name = (cd.match(/filename="?([^"]+)"?/) || [])[1] || fallbackName;
      saveBlob(await res.blob(), name);
    } catch (err) { toast(err.message, "error"); }
  }

  function closeMenus() { document.querySelectorAll(".menu.open").forEach((m) => m.classList.remove("open")); }
  el.download.addEventListener("click", (e) => {
    e.stopPropagation();
    if (!state.chatId || !el.messages.querySelector(".msg")) return toast("Start a conversation first, then download it.");
    const open = el.downloadMenu.classList.contains("open"); closeMenus();
    if (!open) el.downloadMenu.classList.add("open");
  });
  el.downloadMenu.addEventListener("click", (e) => {
    const b = e.target.closest("[data-export]"); if (!b) return;
    closeMenus();
    downloadFrom(`/api/chats/${state.chatId}/export?format=${b.dataset.export}`, `chat.${b.dataset.export}`);
  });
  document.addEventListener("click", (e) => { if (!e.target.closest(".dropdown")) closeMenus(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") { closeMenus(); closeSidebar(); } });

  // ---------------------------------------------------------------- theme
  function paintTheme() {
    const dark = document.documentElement.dataset.theme === "dark";
    setIcon(el.theme, dark ? "sun" : "moon");
    document.querySelector('meta[name="theme-color"]').content = dark ? "#0f1117" : "#f6f7fb";
  }
  el.theme.addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next; store.set("copilot.theme", next); paintTheme();
  });

  // ---------------------------------------------------------------- boot
  el.newChat.addEventListener("click", newChat);
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === "o") { e.preventDefault(); newChat(); }
  });

  async function boot() {
    paintIcons(); paintTheme(); paintAutoSpeak(); greeting(); updateComposer();
    try {
      const cfg = await apiJson("/api/config");
      state.config = cfg;
      document.querySelectorAll("[data-app-name]").forEach((n) => (n.textContent = cfg.app_name));
      el.modelName.textContent = cfg.ai_ready ? cfg.model : "API key missing on server";
      el.modelPill.classList.add(cfg.ai_ready ? "ok" : "bad");
      el.input.placeholder = `Message ${cfg.app_name}`;
    } catch { el.modelName.textContent = "Server offline"; el.modelPill.classList.add("bad"); }
    await loadChats();
    const m = location.hash.match(/^#\/c\/([\w-]+)/);
    if (m) openChat(m[1]); else setTitle("New chat");
    if (!matchMedia("(pointer: coarse)").matches) el.input.focus();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
