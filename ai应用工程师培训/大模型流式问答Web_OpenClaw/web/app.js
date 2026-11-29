(function () {
  'use strict';

  var LS_CONVS = 'oc_chat_convs_v1';
  var LS_CONFIG = 'oc_chat_config_v1';
  var LS_THEME = 'oc_chat_theme_v1';

  var state = {
    providers: [],
    presetMap: {},
    convs: [],
    currentId: null,
    config: null,
    attachments: [],
    streaming: false,
    controller: null,
    editingProvider: null,
    lastRefs: null
  };

  var el = {};
  var md = null;
  var nearBottom = true;

  function $(id) { return document.getElementById(id); }
  function uid() { return 'c_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 8); }
  function pad2(n) { return n < 10 ? '0' + n : String(n); }
  function fmtTime(ts) {
    var d = new Date(ts);
    return (d.getMonth() + 1) + '-' + pad2(d.getDate()) + ' ' + pad2(d.getHours()) + ':' + pad2(d.getMinutes());
  }

  function loadLS(key, fb) {
    try { var raw = localStorage.getItem(key); return raw ? JSON.parse(raw) : fb; }
    catch (e) { return fb; }
  }
  function saveLS(key, val) {
    try { localStorage.setItem(key, JSON.stringify(val)); }
    catch (e) { console.warn('[storage] 保存失败', e); }
  }

  /* ================= 配置 ================= */

  function defaultConfig() {
    return { providerId: 'deepseek', thinking: true, effort: 'high', perProvider: {} };
  }

  function presetOf(pid) {
    return state.presetMap[pid] || { id: pid, name: pid, url: '', model: '', vision: false };
  }

  function providerValues(pid) {
    var cfg = state.config || defaultConfig();
    var saved = (cfg.perProvider && cfg.perProvider[pid]) || {};
    var preset = presetOf(pid);
    return {
      baseUrl: saved.baseUrl !== undefined ? saved.baseUrl : (preset.url || ''),
      model: saved.model !== undefined ? saved.model : (preset.model || ''),
      apiKey: saved.apiKey !== undefined ? saved.apiKey : ''
    };
  }

  function requestConfig() {
    var pid = state.config.providerId;
    var v = providerValues(pid);
    return {
      providerId: pid,
      baseUrl: v.baseUrl,
      model: v.model,
      apiKey: v.apiKey,
      thinking: state.config.thinking !== false,
      effort: state.config.effort || 'high'
    };
  }

  function updateModelChip() {
    var pid = state.config.providerId;
    var preset = presetOf(pid);
    var v = providerValues(pid);
    el.modelChip.textContent = (preset.name || pid) + ' · ' + (v.model || '未设置模型');
  }

  /* ================= Markdown ================= */

  function initMarkdown() {
    if (!window.markdownit) return;
    md = window.markdownit({
      html: false,
      linkify: true,
      breaks: true,
      highlight: function (str, lang) {
        if (lang && window.hljs && window.hljs.getLanguage(lang)) {
          try {
            return '<pre class="hljs"><code>' +
              window.hljs.highlight(str, { language: lang, ignoreIllegals: true }).value +
              '</code></pre>';
          } catch (e) { /* fallthrough */ }
        }
        return '<pre class="hljs"><code>' + md.utils.escapeHtml(str) + '</code></pre>';
      }
    });
  }

  function renderMarkdown(text, node) {
    if (!md) { node.textContent = text; return; }
    node.innerHTML = md.render(text);
    if (window.renderMathInElement) {
      try {
        window.renderMathInElement(node, {
          delimiters: [
            { left: '$$', right: '$$', display: true },
            { left: '\[', right: '\]', display: true },
            { left: '$', right: '$', display: false },
            { left: '\(', right: '\)', display: false }
          ],
          throwOnError: false
        });
      } catch (e) { /* ignore */ }
    }
  }

  /* ================= 会话 ================= */

  function currentConv() {
    for (var i = 0; i < state.convs.length; i++) {
      if (state.convs[i].id === state.currentId) return state.convs[i];
    }
    return null;
  }

  function persistConvs() { saveLS(LS_CONVS, state.convs); }

  function newConversation(silent) {
    var conv = { id: uid(), title: '新对话', createdAt: Date.now(), updatedAt: Date.now(), messages: [] };
    state.convs.unshift(conv);
    state.currentId = conv.id;
    persistConvs();
    renderConvList();
    renderChat();
    if (!silent) el.input.focus();
  }

  function selectConversation(id) {
    state.currentId = id;
    persistConvs();
    renderConvList();
    renderChat();
    if (window.innerWidth <= 820) el.app.classList.remove('mobile-open');
  }

  function deleteConversation(id) {
    if (!window.confirm('删除这个对话？')) return;
    state.convs = state.convs.filter(function (c) { return c.id !== id; });
    if (state.currentId === id) state.currentId = state.convs.length ? state.convs[0].id : null;
    persistConvs();
    renderConvList();
    renderChat();
  }

  function renderConvList() {
    el.convList.innerHTML = '';
    if (!state.convs.length) {
      var empty = document.createElement('div');
      empty.className = 'conv-meta';
      empty.style.padding = '10px 12px';
      empty.textContent = '暂无历史对话';
      el.convList.appendChild(empty);
      return;
    }
    state.convs.forEach(function (conv) {
      var item = document.createElement('div');
      item.className = 'conv-item' + (conv.id === state.currentId ? ' active' : '');
      item.dataset.id = conv.id;

      var title = document.createElement('div');
      title.className = 'conv-title';
      title.textContent = conv.title || '新对话';

      var meta = document.createElement('div');
      meta.className = 'conv-meta';
      meta.textContent = conv.messages.length + ' 条 · ' + fmtTime(conv.updatedAt || conv.createdAt);

      var del = document.createElement('button');
      del.className = 'conv-del';
      del.type = 'button';
      del.textContent = '×';
      del.title = '删除';
      del.addEventListener('click', function (ev) {
        ev.stopPropagation();
        deleteConversation(conv.id);
      });

      item.appendChild(title);
      item.appendChild(meta);
      item.appendChild(del);
      item.addEventListener('click', function () { selectConversation(conv.id); });
      el.convList.appendChild(item);
    });
  }

  /* ================= 渲染消息 ================= */

  function makeHero() {
    var box = document.createElement('div');
    box.className = 'hero';

    var h1 = document.createElement('h1');
    h1.textContent = '有什么可以帮你？';
    var p = document.createElement('p');
    p.textContent = '支持文字与图片提问，流式输出，默认展示思考过程。';

    var chips = document.createElement('div');
    chips.className = 'hero-chips';

    var samples = [
      { t: '解释概念', d: '用通俗的话解释什么是向量数据库' },
      { t: '写代码', d: '用 Python 写一个 SSE 流式转发服务' },
      { t: '数学公式', d: '推导一下 softmax 的梯度，并给出 LaTeX 公式' },
      { t: '看图说话', d: '点左下角图片按钮，上传一张图让我分析' }
    ];

    samples.forEach(function (s) {
      var chip = document.createElement('button');
      chip.className = 'hero-chip';
      chip.type = 'button';
      var b = document.createElement('b');
      b.textContent = s.t;
      var sp = document.createElement('span');
      sp.textContent = s.d;
      chip.appendChild(b);
      chip.appendChild(sp);
      chip.addEventListener('click', function () {
        el.input.value = s.d;
        autoGrow();
        el.input.focus();
      });
      chips.appendChild(chip);
    });

    box.appendChild(h1);
    box.appendChild(p);
    box.appendChild(chips);
    return box;
  }

  function makeMessageNode(msg, idx) {
    var node = document.createElement('div');
    node.className = 'msg ' + msg.role;
    node.dataset.idx = String(idx);

    var avatar = document.createElement('div');
    avatar.className = 'avatar';
    avatar.textContent = msg.role === 'user' ? '你' : 'AI';
    node.appendChild(avatar);

    var body = document.createElement('div');
    body.className = 'msg-body';

    if (msg.role === 'user') {
      if (msg.images && msg.images.length) {
        var thumbs = document.createElement('div');
        thumbs.className = 'msg-thumbs';
        msg.images.forEach(function (src) {
          var im = document.createElement('img');
          im.src = src;
          im.alt = '图片';
          im.addEventListener('click', function () { window.open(src, '_blank'); });
          thumbs.appendChild(im);
        });
        body.appendChild(thumbs);
      }
      var plain = document.createElement('div');
      plain.className = 'plain-text';
      plain.style.whiteSpace = 'pre-wrap';
      plain.textContent = msg.content || '';
      body.appendChild(plain);
      node.appendChild(body);
      return { node: node, refs: { body: body } };
    }

    var thinking = document.createElement('div');
    thinking.className = 'thinking';
    var head = document.createElement('button');
    head.type = 'button';
    head.className = 'thinking-head';
    head.innerHTML = '<span class="spin"></span><span class="t-label">思考过程</span><span class="caret">▾</span>';
    var thinkingBody = document.createElement('div');
    thinkingBody.className = 'thinking-body';
    thinking.appendChild(head);
    thinking.appendChild(thinkingBody);
    head.addEventListener('click', function () { thinking.classList.toggle('open'); });
    body.appendChild(thinking);

    var content = document.createElement('div');
    content.className = 'md';
    body.appendChild(content);

    var meta = document.createElement('div');
    meta.className = 'msg-meta';
    meta.style.display = 'none';
    body.appendChild(meta);

    node.appendChild(body);

    var refs = {
      body: body,
      thinking: thinking,
      thinkingBody: thinkingBody,
      content: content,
      meta: meta,
      errorBox: null
    };
    return { node: node, refs: refs };
  }

  function paintAssistant(msg, refs, streaming) {
    if (msg.reasoning) {
      refs.thinking.style.display = '';
      refs.thinkingBody.textContent = msg.reasoning;
      refs.thinking.classList.toggle('open', !!streaming);
      refs.thinking.classList.toggle('done', !streaming);
      var label = refs.thinking.querySelector('.t-label');
      if (label) {
        label.textContent = streaming ? '思考中…' : ('思考过程 · ' + msg.reasoning.length + ' 字');
      }
    } else {
      refs.thinking.style.display = 'none';
    }

    if (msg.content) {
      renderMarkdown(msg.content, refs.content);
    } else if (!msg.error && !streaming) {
      refs.content.textContent = '';
    }

    if (msg.error) {
      if (!refs.errorBox) {
        var box = document.createElement('div');
        box.className = 'msg-error';
        refs.errorBox = box;
        refs.body.appendChild(box);
      }
      refs.errorBox.textContent = msg.error;
    } else if (refs.errorBox) {
      refs.errorBox.remove();
      refs.errorBox = null;
    }

    var bits = [];
    if (msg.elapsed) bits.push('耗时 ' + (msg.elapsed / 1000).toFixed(1) + 's');
    if (msg.usage && (msg.usage.total_tokens || msg.usage.output_tokens)) {
      bits.push('tokens ' + (msg.usage.total_tokens || msg.usage.output_tokens));
    }
    if (msg.stopped) bits.push('已停止');
    if (bits.length) {
      refs.meta.style.display = '';
      refs.meta.textContent = bits.join(' · ');
    } else {
      refs.meta.style.display = 'none';
    }
  }

  function renderChat() {
    el.chat.innerHTML = '';
    var conv = currentConv();
    if (!conv || !conv.messages.length) {
      el.chat.appendChild(makeHero());
      state.lastRefs = null;
      return;
    }
    var lastRefs = null;
    conv.messages.forEach(function (m, i) {
      var built = makeMessageNode(m, i);
      built.node._refs = built.refs;
      el.chat.appendChild(built.node);
      if (m.role === 'assistant') {
        paintAssistant(m, built.refs, false);
        lastRefs = built.refs;
      }
    });
    state.lastRefs = lastRefs;
    scrollToBottom(true);
  }

  function scrollToBottom(force) {
    if (!force && !nearBottom) return;
    el.chat.scrollTop = el.chat.scrollHeight;
  }

  /* ================= 发送 ================= */

  function toApiMessages(conv) {
    var out = [];
    conv.messages.forEach(function (m) {
      if (m.role === 'user') {
        var parts = [];
        if (m.content) parts.push({ type: 'text', text: m.content });
        (m.images || []).forEach(function (u) {
          parts.push({ type: 'image_url', image_url: { url: u } });
        });
        var content;
        if (parts.length === 1 && parts[0].type === 'text') content = m.content;
        else if (parts.length) content = parts;
        else content = '';
        out.push({ role: 'user', content: content });
      } else if (m.role === 'assistant' && m.content) {
        out.push({ role: 'assistant', content: m.content });
      }
    });
    return out;
  }

  function setSendingUI(sending) {
    if (sending) {
      el.sendBtn.textContent = '停止';
      el.sendBtn.classList.add('stopping');
      el.sendBtn.disabled = false;
    } else {
      el.sendBtn.textContent = '发送';
      el.sendBtn.classList.remove('stopping');
      el.sendBtn.disabled = false;
    }
  }

  function readStream(res, onEvent) {
    return new Promise(function (resolve, reject) {
      if (!res.body || !res.body.getReader) {
        res.text().then(function (t) {
          reject(new Error('响应不是流式：' + t.slice(0, 300)));
        });
        return;
      }
      var reader = res.body.getReader();
      var decoder = new TextDecoder('utf-8');
      var buf = '';

      function pump() {
        reader.read().then(function (chunk) {
          if (chunk.done) { resolve(); return; }
          buf += decoder.decode(chunk.value, { stream: true });
          var idx;
          while ((idx = buf.indexOf('\n\n')) >= 0) {
            var raw = buf.slice(0, idx);
            buf = buf.slice(idx + 2);
            raw.split('\n').forEach(function (line) {
              if (line.indexOf('data:') !== 0) return;
              var data = line.slice(5).trim();
              if (!data) return;
              try { onEvent(JSON.parse(data)); } catch (e) { /* ignore */ }
            });
          }
          pump();
        }).catch(reject);
      }
      pump();
    });
  }

  function sendMessage() {
    if (state.streaming) return;

    var conv = currentConv();
    if (!conv) { newConversation(true); conv = currentConv(); }

    var text = el.input.value.trim();
    var images = state.attachments.map(function (a) { return a.url; });
    if (!text && !images.length) return;

    conv.messages.push({ role: 'user', content: text, images: images, ts: Date.now() });
    if (conv.title === '新对话') {
      conv.title = (text || '图片对话').slice(0, 22);
    }

    var apiMessages = toApiMessages(conv);

    state.attachments = [];
    renderAttachments();
    el.input.value = '';
    autoGrow();

    var assistant = { role: 'assistant', content: '', reasoning: '', ts: Date.now(), error: '' };
    conv.messages.push(assistant);
    conv.updatedAt = Date.now();
    persistConvs();

    renderChat();
    renderConvList();

    var lastNode = el.chat.lastElementChild;
    var refs = lastNode ? lastNode._refs : null;
    if (!refs) return;

    var pending = false;
    var timer = null;

    function flush() {
      pending = false;
      paintAssistant(assistant, refs, true);
      scrollToBottom(false);
    }
    function schedule() {
      if (pending) return;
      pending = true;
      if (timer) return;
      timer = window.setTimeout(function () {
        timer = null;
        if (pending) flush();
      }, 60);
    }

    state.streaming = true;
    setSendingUI(true);
    var controller = new AbortController();
    state.controller = controller;

    nearBottom = true;
    scrollToBottom(true);

    fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ messages: apiMessages, config: requestConfig() }),
      signal: controller.signal
    }).then(function (res) {
      if (!res.ok && !res.body) {
        return res.text().then(function (t) {
          assistant.error = 'HTTP ' + res.status + '：' + t.slice(0, 300);
          schedule();
        });
      }
      return readStream(res, function (evt) {
        if (evt.type === 'reasoning' && evt.text) {
          assistant.reasoning += evt.text;
          schedule();
        } else if (evt.type === 'content' && evt.text) {
          assistant.content += evt.text;
          schedule();
        } else if (evt.type === 'error') {
          assistant.error = evt.message || '未知错误';
          schedule();
        } else if (evt.type === 'usage') {
          assistant.usage = evt.usage;
        } else if (evt.type === 'elapsed') {
          assistant.elapsed = evt.ms;
        }
      });
    }).catch(function (err) {
      if (err && err.name === 'AbortError') {
        assistant.stopped = true;
      } else {
        assistant.error = String(err && err.message ? err.message : err);
      }
      schedule();
    }).then(function () {
      state.streaming = false;
      state.controller = null;
      setSendingUI(false);
      if (timer) { window.clearTimeout(timer); timer = null; }
      paintAssistant(assistant, refs, false);
      scrollToBottom(false);

      if (!assistant.content && !assistant.reasoning && !assistant.error) {
        conv.messages.pop();
      }
      conv.updatedAt = Date.now();
      persistConvs();
      renderConvList();
      el.input.focus();
    });
  }

  /* ================= 图片 ================= */

  function readImageFile(file) {
    return new Promise(function (resolve, reject) {
      if (!/^image\//.test(file.type)) { reject(new Error('不是图片')); return; }
      var reader = new FileReader();
      reader.onload = function () { resolve(String(reader.result)); };
      reader.onerror = function () { reject(new Error('读取失败')); };
      reader.readAsDataURL(file);
    });
  }

  function downscale(dataUrl, maxSide) {
    return new Promise(function (resolve) {
      var img = new Image();
      img.onload = function () {
        var w = img.naturalWidth || img.width;
        var h = img.naturalHeight || img.height;
        var scale = Math.min(1, maxSide / Math.max(w, h));
        if (scale >= 1 && dataUrl.length < 1200000) { resolve(dataUrl); return; }
        var cw = Math.max(1, Math.round(w * scale));
        var ch = Math.max(1, Math.round(h * scale));
        var canvas = document.createElement('canvas');
        canvas.width = cw;
        canvas.height = ch;
        canvas.getContext('2d').drawImage(img, 0, 0, cw, ch);
        try { resolve(canvas.toDataURL('image/jpeg', 0.86)); }
        catch (e) { resolve(dataUrl); }
      };
      img.onerror = function () { resolve(dataUrl); };
      img.src = dataUrl;
    });
  }

  function addFiles(files) {
    var list = Array.prototype.slice.call(files || []);
    if (!list.length) return Promise.resolve();
    var chain = Promise.resolve();
    list.forEach(function (file) {
      chain = chain.then(function () {
        if (state.attachments.length >= 4) {
          window.alert('最多添加 4 张图片');
          return;
        }
        return readImageFile(file).then(function (raw) {
          return downscale(raw, 1280);
        }).then(function (small) {
          state.attachments.push({ url: small, name: file.name || 'image' });
          renderAttachments();
        }).catch(function (e) {
          console.warn('[image]', e);
        });
      });
    });
    return chain;
  }

  function renderAttachments() {
    el.attachments.innerHTML = '';
    state.attachments.forEach(function (att, i) {
      var chip = document.createElement('div');
      chip.className = 'att-chip';
      var img = document.createElement('img');
      img.src = att.url;
      img.alt = att.name;
      img.addEventListener('click', function () { window.open(att.url, '_blank'); });
      var del = document.createElement('button');
      del.type = 'button';
      del.textContent = '×';
      del.addEventListener('click', function () {
        state.attachments.splice(i, 1);
        renderAttachments();
      });
      chip.appendChild(img);
      chip.appendChild(del);
      el.attachments.appendChild(chip);
    });
  }

  /* ================= 设置 ================= */

  function fillProviderSelect(selected) {
    el.providerSelect.innerHTML = '';
    state.providers.forEach(function (p) {
      var opt = document.createElement('option');
      opt.value = p.id;
      opt.textContent = p.name + (p.vision ? '  ·  支持图片' : '');
      if (p.id === selected) opt.selected = true;
      el.providerSelect.appendChild(opt);
    });
  }

  function loadProviderForm(pid) {
    var v = providerValues(pid);
    el.urlInput.value = v.baseUrl;
    el.modelInput.value = v.model;
    el.keyInput.value = v.apiKey;

    var preset = presetOf(pid);
    if (preset.hasEnvKey) {
      el.keyTip.textContent = '该项目已内置 DeepSeek Key（来自 .env）。此处留空即使用内置 Key；填写则优先使用填写值。';
    } else {
      el.keyTip.textContent = 'Key 仅保存在本机浏览器 localStorage，不会上传到第三方。';
    }
    el.testResult.textContent = '';
    el.testResult.className = 'test-result';
  }

  function openSettings() {
    state.editingProvider = state.config.providerId;
    fillProviderSelect(state.editingProvider);
    loadProviderForm(state.editingProvider);
    el.thinkingToggle.checked = state.config.thinking !== false;
    el.settingsMask.hidden = false;
  }

  function saveFormValues(pid) {
    if (!pid) return;
    if (!state.config.perProvider) state.config.perProvider = {};
    state.config.perProvider[pid] = {
      baseUrl: el.urlInput.value.trim(),
      model: el.modelInput.value.trim(),
      apiKey: el.keyInput.value.trim()
    };
  }

  function testConnection() {
    var pid = state.editingProvider;
    el.testResult.className = 'test-result';
    el.testResult.textContent = '测试中…';
    el.testBtn.disabled = true;

    fetch('/api/test', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        providerId: pid,
        baseUrl: el.urlInput.value.trim(),
        model: el.modelInput.value.trim(),
        apiKey: el.keyInput.value.trim()
      })
    }).then(function (r) { return r.json(); }).then(function (data) {
      el.testResult.className = 'test-result ' + (data.ok ? 'ok' : 'bad');
      el.testResult.textContent = (data.ok ? '✅ ' : '❌ ') + data.message +
        (data.latency ? '（' + data.latency + 'ms）' : '');
    }).catch(function (e) {
      el.testResult.className = 'test-result bad';
      el.testResult.textContent = '❌ ' + e.message;
    }).then(function () {
      el.testBtn.disabled = false;
    });
  }

  /* ================= 历史文件 ================= */

  function download(filename, obj) {
    var blob = new Blob([JSON.stringify(obj, null, 2)], { type: 'application/json;charset=utf-8' });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    window.setTimeout(function () {
      URL.revokeObjectURL(url);
      if (a.parentNode) a.parentNode.removeChild(a);
    }, 800);
  }

  function saveCurrentConversation() {
    var conv = currentConv();
    if (!conv) { window.alert('当前没有对话'); return; }
    download('chat-' + conv.id + '.json', conv);
  }

  function saveAllConversations() {
    if (!state.convs.length) { window.alert('还没有任何对话'); return; }
    var stamp = new Date().toISOString().slice(0, 10);
    download('chats-' + stamp + '.json', {
      app: 'llm-stream-web',
      version: 1,
      exportedAt: new Date().toISOString(),
      conversations: state.convs
    });
  }

  function importHistory(file) {
    var reader = new FileReader();
    reader.onload = function () {
      try {
        var data = JSON.parse(String(reader.result));
        var list = [];
        if (Array.isArray(data)) list = data;
        else if (data && Array.isArray(data.conversations)) list = data.conversations;
        else if (data && data.id && Array.isArray(data.messages)) list = [data];
        else throw new Error('无法识别的 JSON 结构');

        var added = 0;
        list.forEach(function (c) {
          if (!c || !Array.isArray(c.messages)) return;
          var conv = {
            id: c.id || uid(),
            title: c.title || '导入的对话',
            createdAt: c.createdAt || Date.now(),
            updatedAt: c.updatedAt || Date.now(),
            messages: c.messages.map(function (m) {
              return {
                role: m.role === 'assistant' ? 'assistant' : 'user',
                content: typeof m.content === 'string' ? m.content : '',
                reasoning: m.reasoning || '',
                images: Array.isArray(m.images) ? m.images : [],
                ts: m.ts || Date.now()
              };
            })
          };
          var dup = state.convs.some(function (x) { return x.id === conv.id; });
          if (dup) conv.id = uid();
          state.convs.unshift(conv);
          added++;
        });

        if (!state.currentId && state.convs.length) state.currentId = state.convs[0].id;
        persistConvs();
        renderConvList();
        renderChat();
        window.alert('已导入 ' + added + ' 个对话');
      } catch (e) {
        window.alert('导入失败：' + e.message);
      }
    };
    reader.readAsText(file, 'utf-8');
  }

  /* ================= 交互 ================= */

  function autoGrow() {
    el.input.style.height = 'auto';
    el.input.style.height = Math.max(32, Math.min(el.input.scrollHeight, 180)) + 'px';
  }

  function applyTheme(name) {
    document.documentElement.setAttribute('data-theme', name);
    saveLS(LS_THEME, name);
    el.themeSelect.value = name;
  }

  function bindEvents() {
    el.newChatBtn.addEventListener('click', function () { newConversation(); });

    el.collapseBtn.addEventListener('click', function () {
      el.app.classList.toggle('collapsed');
    });
    el.menuBtn.addEventListener('click', function () {
      el.app.classList.toggle('mobile-open');
    });

    el.saveCurrentBtn.addEventListener('click', saveCurrentConversation);
    el.saveAllBtn.addEventListener('click', saveAllConversations);
    el.loadBtn.addEventListener('click', function () { el.loadFile.click(); });
    el.loadFile.addEventListener('change', function () {
      if (el.loadFile.files && el.loadFile.files[0]) {
        importHistory(el.loadFile.files[0]);
      }
      el.loadFile.value = '';
    });

    el.themeSelect.addEventListener('change', function () { applyTheme(el.themeSelect.value); });

    el.imgFileBtn.addEventListener('click', function () { el.imgFile.click(); });
    el.imgFile.addEventListener('change', function () {
      addFiles(el.imgFile.files);
      el.imgFile.value = '';
    });

    el.imgUrlBtn.addEventListener('click', function () {
      el.imgUrlInput.value = '';
      el.urlMask.hidden = false;
      el.imgUrlInput.focus();
    });
    el.closeUrl.addEventListener('click', function () { el.urlMask.hidden = true; });
    el.cancelUrl.addEventListener('click', function () { el.urlMask.hidden = true; });
    el.confirmUrl.addEventListener('click', function () {
      var url = el.imgUrlInput.value.trim();
      if (!/^https?:\/\//i.test(url)) {
        window.alert('请输入 http(s) 开头的图片地址');
        return;
      }
      state.attachments.push({ url: url, name: 'url' });
      renderAttachments();
      el.urlMask.hidden = true;
    });

    el.input.addEventListener('input', autoGrow);
    el.input.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        if (!state.streaming) sendMessage();
      }
    });
    el.input.addEventListener('paste', function (e) {
      var items = e.clipboardData && e.clipboardData.items;
      if (!items) return;
      var files = [];
      for (var i = 0; i < items.length; i++) {
        if (items[i].kind === 'file' && /^image\//.test(items[i].type)) {
          var f = items[i].getAsFile();
          if (f) files.push(f);
        }
      }
      if (files.length) {
        e.preventDefault();
        addFiles(files);
      }
    });

    el.sendBtn.addEventListener('click', function () {
      if (state.streaming && state.controller) {
        state.controller.abort();
        return;
      }
      sendMessage();
    });

    el.settingsBtn.addEventListener('click', openSettings);
    el.closeSettings.addEventListener('click', function () { el.settingsMask.hidden = true; });
    el.cancelSettings.addEventListener('click', function () { el.settingsMask.hidden = true; });
    el.settingsMask.addEventListener('click', function (e) {
      if (e.target === el.settingsMask) el.settingsMask.hidden = true;
    });
    el.urlMask.addEventListener('click', function (e) {
      if (e.target === el.urlMask) el.urlMask.hidden = true;
    });

    el.providerSelect.addEventListener('change', function () {
      saveFormValues(state.editingProvider);
      state.editingProvider = el.providerSelect.value;
      loadProviderForm(state.editingProvider);
    });

    el.testBtn.addEventListener('click', testConnection);

    el.saveSettings.addEventListener('click', function () {
      saveFormValues(state.editingProvider);
      state.config.providerId = state.editingProvider;
      state.config.thinking = el.thinkingToggle.checked;
      saveLS(LS_CONFIG, state.config);
      updateModelChip();
      el.settingsMask.hidden = true;
    });

    el.chat.addEventListener('scroll', function () {
      var gap = el.chat.scrollHeight - el.chat.scrollTop - el.chat.clientHeight;
      nearBottom = gap < 120;
    });
  }

  /* ================= 启动 ================= */

  function cacheEls() {
    el.app = $('app');
    el.sidebar = $('sidebar');
    el.convList = $('convList');
    el.newChatBtn = $('newChatBtn');
    el.collapseBtn = $('collapseBtn');
    el.menuBtn = $('menuBtn');
    el.saveCurrentBtn = $('saveCurrentBtn');
    el.saveAllBtn = $('saveAllBtn');
    el.loadBtn = $('loadBtn');
    el.loadFile = $('loadFile');
    el.modelChip = $('modelChip');
    el.themeSelect = $('themeSelect');
    el.settingsBtn = $('settingsBtn');
    el.chat = $('chat');
    el.attachments = $('attachments');
    el.imgFileBtn = $('imgFileBtn');
    el.imgFile = $('imgFile');
    el.imgUrlBtn = $('imgUrlBtn');
    el.input = $('input');
    el.sendBtn = $('sendBtn');
    el.settingsMask = $('settingsMask');
    el.closeSettings = $('closeSettings');
    el.cancelSettings = $('cancelSettings');
    el.saveSettings = $('saveSettings');
    el.providerSelect = $('providerSelect');
    el.urlInput = $('urlInput');
    el.modelInput = $('modelInput');
    el.keyInput = $('keyInput');
    el.keyTip = $('keyTip');
    el.thinkingToggle = $('thinkingToggle');
    el.testBtn = $('testBtn');
    el.testResult = $('testResult');
    el.urlMask = $('urlMask');
    el.imgUrlInput = $('imgUrlInput');
    el.closeUrl = $('closeUrl');
    el.cancelUrl = $('cancelUrl');
    el.confirmUrl = $('confirmUrl');
  }

  function boot() {
    cacheEls();
    initMarkdown();

    var theme = loadLS(LS_THEME, 'sky') || 'sky';
    applyTheme(theme);

    state.config = Object.assign(defaultConfig(), loadLS(LS_CONFIG, {}) || {});
    if (!state.config.perProvider) state.config.perProvider = {};

    var convs = loadLS(LS_CONVS, []);
    state.convs = Array.isArray(convs) ? convs : [];
    if (state.convs.length) state.currentId = state.convs[0].id;

    bindEvents();
    renderConvList();
    renderChat();
    updateModelChip();
    autoGrow();

    fetch('/api/providers').then(function (r) { return r.json(); }).then(function (data) {
      var list = (data && data.providers) || [];
      state.providers = list;
      state.presetMap = {};
      list.forEach(function (p) { state.presetMap[p.id] = p; });
      fillProviderSelect(state.config.providerId);
      updateModelChip();
    }).catch(function (e) {
      console.warn('加载模型列表失败', e);
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
