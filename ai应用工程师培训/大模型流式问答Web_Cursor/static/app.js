const STORAGE_KEY = "mm-stream-chat-v1";
const NOTES = {
  doubao: "豆包的 ModelName 通常是火山方舟里的推理接入点 ID，请改成自己的接入点。",
  Step: "阶跃星辰的模型 ID 以控制台为准，默认值不对时直接改 ModelName。",
  ERNIE: "千帆的模型 ID 以控制台列表为准。",
  Claude: "这里走 OpenAI 兼容的 Chat Completions。若测试失败，把 URL 改成你的兼容网关。",
  自定义: "填写任意 OpenAI 兼容服务的 URL、模型名和 API Key。",
};

const $ = (id) => document.getElementById(id);

const state = loadState();
let providers = [];
let pendingImages = [];
let abortController = null;
let renderQueued = false;

function loadState() {
  const empty = {
    theme: "sky",
    provider: "DeepSeek",
    settings: {},
    conversations: [],
    activeId: null,
  };
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
    return saved && typeof saved === "object" ? { ...empty, ...saved } : empty;
  } catch {
    return empty;
  }
}

function persist() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // 本地图片的 data URL 可能超过浏览器存储上限，当前页对话仍然保留。
  }
}

function uid() {
  return crypto.randomUUID();
}

function activeConversation() {
  return state.conversations.find((item) => item.id === state.activeId) || null;
}

function ensureConversation() {
  let conversation = activeConversation();
  if (conversation) return conversation;
  conversation = {
    id: uid(),
    title: "新对话",
    updatedAt: new Date().toISOString(),
    messages: [],
  };
  state.conversations.unshift(conversation);
  state.activeId = conversation.id;
  persist();
  return conversation;
}

function currentSettings() {
  const preset = providers.find((item) => item.id === state.provider) || {
    id: "DeepSeek",
    base_url: "https://api.deepseek.com",
    model: "deepseek-flash",
  };
  const saved = state.settings[state.provider] || {};
  return {
    provider: state.provider,
    base_url: saved.base_url || preset.base_url || "",
    model: saved.model || preset.model || "",
    api_key: saved.api_key || "",
  };
}

function applyTheme() {
  document.body.dataset.theme = state.theme || "sky";
  $("theme").value = state.theme || "sky";
}

function escapeHtml(text) {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function renderMarkdown(source) {
  const maths = [];
  const stash = (display, tex) => {
    maths.push({ display, tex });
    return `%%MATH${maths.length - 1}%%`;
  };
  let text = source || "";
  text = text.replace(/\$\$([\s\S]+?)\$\$/g, (_, tex) => stash(true, tex));
  text = text.replace(/\\\[([\s\S]+?)\\\]/g, (_, tex) => stash(true, tex));
  text = text.replace(/\\\(([\s\S]+?)\\\)/g, (_, tex) => stash(false, tex));
  text = text.replace(/(^|[^\\$])\$([^\n$]+?)\$/g, (_, lead, tex) => lead + stash(false, tex));
  let html;
  if (window.marked && window.DOMPurify) {
    html = DOMPurify.sanitize(marked.parse(text, { breaks: true }));
  } else {
    html = escapeHtml(text).replaceAll("\n", "<br>");
  }
  if (!window.katex) return html;
  return html.replace(/%%MATH(\d+)%%/g, (_, index) => {
    const item = maths[Number(index)];
    try {
      return katex.renderToString(item.tex, { displayMode: item.display, throwOnError: false });
    } catch {
      return escapeHtml(item.tex);
    }
  });
}

function renderHistory() {
  const box = $("history");
  box.replaceChildren();
  for (const conversation of state.conversations) {
    const row = document.createElement("div");
    row.className = "row";
    const open = document.createElement("button");
    open.type = "button";
    open.textContent = conversation.title || "新对话";
    open.className = conversation.id === state.activeId ? "active" : "";
    open.addEventListener("click", () => {
      state.activeId = conversation.id;
      persist();
      renderHistory();
      renderMessages();
    });
    const del = document.createElement("button");
    del.type = "button";
    del.className = "del";
    del.textContent = "×";
    del.title = "删除";
    del.addEventListener("click", () => {
      state.conversations = state.conversations.filter((item) => item.id !== conversation.id);
      if (state.activeId === conversation.id) state.activeId = state.conversations[0]?.id || null;
      persist();
      renderHistory();
      renderMessages();
    });
    row.append(open, del);
    box.append(row);
  }
}

function renderMessages() {
  const conversation = activeConversation();
  $("chat-title").textContent = conversation?.title || "新对话";
  const box = $("messages");
  box.replaceChildren();
  if (!conversation) return;
  for (const message of conversation.messages) {
    const wrap = document.createElement("article");
    wrap.className = `msg ${message.role}`;
    if (message.role === "user") {
      if (message.images?.length) {
        const images = document.createElement("div");
        images.className = "user-images";
        for (const image of message.images) {
          const img = document.createElement("img");
          img.src = image.url;
          img.alt = "用户图片";
          images.append(img);
        }
        wrap.append(images);
      }
      const bubble = document.createElement("div");
      bubble.className = "user-bubble";
      bubble.textContent = message.text || (message.images?.length ? "请描述这张图片。" : "");
      wrap.append(bubble);
    } else {
      if (message.reasoning) {
        const thinking = document.createElement("div");
        thinking.className = "thinking";
        thinking.innerHTML = `<span class="label">思考</span><div class="body">${renderMarkdown(message.reasoning)}</div>`;
        wrap.append(thinking);
      }
      const answer = document.createElement("div");
      answer.className = "answer";
      const body = message.error
        ? `<div class="error">${escapeHtml(message.error)}</div>`
        : renderMarkdown(message.text || "");
      answer.innerHTML = `<span class="label">回答</span><div class="body">${body}</div>`;
      wrap.append(answer);
    }
    box.append(wrap);
  }
  box.scrollTop = box.scrollHeight;
}

function scheduleRender() {
  if (renderQueued) return;
  renderQueued = true;
  requestAnimationFrame(() => {
    renderQueued = false;
    renderMessages();
  });
}

function renderPreviews() {
  const box = $("previews");
  box.replaceChildren();
  for (const image of pendingImages) {
    const wrap = document.createElement("div");
    const img = document.createElement("img");
    img.src = image.url;
    img.alt = image.name || "预览";
    const remove = document.createElement("button");
    remove.type = "button";
    remove.textContent = "移除";
    remove.addEventListener("click", () => {
      pendingImages = pendingImages.filter((item) => item !== image);
      renderPreviews();
    });
    wrap.append(img, remove);
    box.append(wrap);
  }
}

function fillProviderSelect() {
  const select = $("provider");
  select.replaceChildren();
  for (const item of providers) {
    const option = document.createElement("option");
    option.value = item.id;
    option.textContent = item.id;
    select.append(option);
  }
  select.value = state.provider;
}

function fillSettingsForm() {
  const settings = currentSettings();
  $("provider").value = settings.provider;
  $("base-url").value = settings.base_url;
  $("model-name").value = settings.model;
  $("api-key").value = settings.api_key;
  $("provider-note").textContent = NOTES[settings.provider] || "URL 和 ModelName 已填入该厂商的公开默认值，可以改。";
  $("test-result").textContent = "";
}

function readSettingsForm() {
  return {
    provider: $("provider").value,
    base_url: $("base-url").value.trim(),
    model: $("model-name").value.trim(),
    api_key: $("api-key").value.trim(),
  };
}

function downloadJson(filename, data) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  link.click();
  URL.revokeObjectURL(link.href);
}

function exportPayload(conversations) {
  return {
    version: 1,
    exportedAt: new Date().toISOString(),
    conversations,
  };
}

function normalizeLoaded(data) {
  if (Array.isArray(data)) return data;
  if (data && Array.isArray(data.conversations)) return data.conversations;
  if (data && data.id && Array.isArray(data.messages)) return [data];
  throw new Error("JSON 里没有对话列表。");
}

async function loadProviders() {
  const response = await fetch("/api/providers");
  const data = await response.json();
  providers = data.providers || [];
  if (!providers.some((item) => item.id === state.provider)) state.provider = "DeepSeek";
  fillProviderSelect();
  if (data.deepseek_key_ready) {
    $("api-key").placeholder = "DeepSeek 留空则使用本目录 .env（已检测到）";
  }
}

function setBusy(busy) {
  $("send").hidden = busy;
  $("stop").hidden = !busy;
  $("input").disabled = busy;
}

async function sendMessage(event) {
  event.preventDefault();
  const text = $("input").value.trim();
  const images = pendingImages.map((item) => ({ url: item.url }));
  if (!text && !images.length) return;
  const conversation = ensureConversation();
  conversation.messages.push({ role: "user", text, images });
  if (conversation.title === "新对话" && text) {
    conversation.title = text.slice(0, 18);
  }
  const assistant = { role: "assistant", text: "", reasoning: "", error: "" };
  conversation.messages.push(assistant);
  conversation.updatedAt = new Date().toISOString();
  $("input").value = "";
  pendingImages = [];
  renderPreviews();
  persist();
  renderHistory();
  renderMessages();

  const settings = currentSettings();
  const history = conversation.messages.slice(0, -1).map((message) => ({
    role: message.role,
    text: message.text || "",
    images: message.role === "user" ? message.images || [] : [],
    reasoning: message.reasoning || "",
  }));
  abortController = new AbortController();
  setBusy(true);
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      signal: abortController.signal,
      body: JSON.stringify({
        messages: history,
        base_url: settings.base_url,
        model: settings.model,
        api_key: settings.api_key,
        provider: settings.provider,
        thinking: $("thinking").checked,
      }),
    });
    if (!response.ok || !response.body) {
      assistant.error = `请求失败：HTTP ${response.status}`;
      scheduleRender();
      return;
    }
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const chunks = buffer.split("\n\n");
      buffer = chunks.pop() || "";
      for (const chunk of chunks) {
        const line = chunk.split("\n").find((item) => item.startsWith("data:"));
        if (!line) continue;
        const payload = JSON.parse(line.slice(5).trim());
        if (payload.type === "reasoning") assistant.reasoning += payload.delta || "";
        if (payload.type === "content") assistant.text += payload.delta || "";
        if (payload.type === "error") assistant.error = payload.message || "请求失败";
        scheduleRender();
      }
    }
  } catch (error) {
    if (error.name !== "AbortError") assistant.error = error.message || "请求失败";
  } finally {
    setBusy(false);
    abortController = null;
    conversation.updatedAt = new Date().toISOString();
    persist();
    renderMessages();
  }
}

function bind() {
  $("theme").addEventListener("change", () => {
    state.theme = $("theme").value;
    applyTheme();
    persist();
  });
  $("new-chat").addEventListener("click", () => {
    const current = activeConversation();
    if (current && current.messages.length === 0) return;
    state.activeId = null;
    ensureConversation();
    renderHistory();
    renderMessages();
  });
  $("save-one").addEventListener("click", () => {
    const conversation = activeConversation();
    if (!conversation) return;
    downloadJson(`${conversation.title || "对话"}.json`, exportPayload([conversation]));
  });
  $("save-all").addEventListener("click", () => {
    downloadJson("全部对话.json", exportPayload(state.conversations));
  });
  $("load-btn").addEventListener("click", () => $("load-file").click());
  $("load-file").addEventListener("change", async () => {
    const file = $("load-file").files?.[0];
    $("load-file").value = "";
    if (!file) return;
    try {
      const loaded = normalizeLoaded(JSON.parse(await file.text()));
      const known = new Map(state.conversations.map((item) => [item.id, item]));
      for (const item of loaded) {
        if (!item || !Array.isArray(item.messages)) continue;
        item.id = item.id || uid();
        item.title = item.title || "导入的对话";
        known.set(item.id, item);
      }
      state.conversations = [...known.values()];
      state.activeId = loaded[0]?.id || state.activeId;
      persist();
      renderHistory();
      renderMessages();
    } catch (error) {
      alert(error.message || "无法读取这个 JSON。");
    }
  });
  $("pick-image").addEventListener("click", () => $("file").click());
  $("file").addEventListener("change", () => {
    const file = $("file").files?.[0];
    $("file").value = "";
    if (!file) return;
    if (file.size > 8 * 1024 * 1024) {
      alert("图片超过 8MB，请换一张较小的。");
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      pendingImages.push({ url: String(reader.result), name: file.name });
      renderPreviews();
    };
    reader.readAsDataURL(file);
  });
  $("add-url").addEventListener("click", () => {
    const url = $("image-url").value.trim();
    if (!/^https?:\/\//i.test(url)) {
      alert("请输入 http 或 https 图片地址。");
      return;
    }
    pendingImages.push({ url, name: "URL 图片" });
    $("image-url").value = "";
    renderPreviews();
  });
  $("composer").addEventListener("submit", sendMessage);
  $("stop").addEventListener("click", () => abortController?.abort());
  $("open-settings").addEventListener("click", () => {
    fillSettingsForm();
    $("settings").showModal();
  });
  $("close-settings").addEventListener("click", () => $("settings").close());
  $("provider").addEventListener("change", () => {
    const draft = readSettingsForm();
    state.settings[state.provider] = {
      base_url: draft.base_url,
      model: draft.model,
      api_key: draft.api_key,
    };
    state.provider = draft.provider;
    fillSettingsForm();
  });
  $("settings-form").addEventListener("submit", () => {
    const draft = readSettingsForm();
    state.provider = draft.provider;
    state.settings[draft.provider] = {
      base_url: draft.base_url,
      model: draft.model,
      api_key: draft.api_key,
    };
    persist();
  });
  $("test-connection").addEventListener("click", async () => {
    const draft = readSettingsForm();
    $("test-result").textContent = "正在测试…";
    const response = await fetch("/api/test", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(draft),
    });
    const data = await response.json();
    $("test-result").textContent = data.ok ? `连接成功：${data.message}` : `连接失败：${data.message}`;
  });
}

applyTheme();
bind();
loadProviders().then(() => {
  renderHistory();
  renderMessages();
});
