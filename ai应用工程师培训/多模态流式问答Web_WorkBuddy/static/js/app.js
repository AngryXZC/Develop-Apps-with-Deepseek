/* 应用主逻辑：设置、输入、流式问答、渲染、历史对话 */
(function () {
  'use strict';

  var $ = function (id) { return document.getElementById(id); };
  var icon = function (name) { return '<svg><use href="#i-' + name + '"/></svg>'; };

  var THEMES = [
    { id: 'sky', name: '天空蓝（默认）', color: '#38bdf8' },
    { id: 'ocean', name: '深海青', color: '#14b8a6' },
    { id: 'forest', name: '森林绿', color: '#4ade80' },
    { id: 'sunrise', name: '暖阳橙', color: '#fb923c' },
    { id: 'sakura', name: '樱花粉', color: '#f472b6' },
    { id: 'violet', name: '暮光紫', color: '#a78bfa' },
    { id: 'midnight', name: '午夜黑', color: '#60a5fa' },
    { id: 'graphite', name: '石墨灰', color: '#a3b8cc' }
  ];

  var state = {
    config: null,
    presets: [],
    settings: null,
    conversation: null,
    attachments: [],
    streaming: false,
    abortController: null,
    renderTimer: null,
    lastRender: 0,
    draft: null,
    draftDirty: { url: false, model: false },
    pendingConfirm: null,
    emptyNode: null
  };

  /* ================= 通用工具 ================= */
  function uid() {
    return 'm_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 8);
  }
  function escapeHtml(text) { return window.escapeHtml ? window.escapeHtml(text) : String(text || '').replace(/&/g, '&amp;').replace(/</g, '&lt;'); }
  function download(filename, content) {
    var blob = new Blob([content], { type: 'application/json;charset=utf-8' });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url; a.download = filename; document.body.appendChild(a); a.click();
    document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  }
  function toast(message, kind) {
    var node = document.createElement('div');
    node.className = 'toast ' + (kind || 'info');
    node.textContent = message;
    $('toastContainer').appendChild(node);
    setTimeout(function () {
      node.style.opacity = '0'; node.style.transform = 'translateX(12px)';
      setTimeout(function () { node.remove(); }, 250);
    }, 3600);
  }
  function setStatus(text, kind) {
    var chip = $('statusChip');
    chip.className = 'status-chip' + (kind ? ' ' + kind : '');
    chip.innerHTML = '<span class="status-dot"></span>' + escapeHtml(text);
  }
  function humanTime(iso) {
    var d = new Date(iso);
    if (isNaN(d.getTime())) return '';
    var now = new Date();
    var sameDay = d.toDateString() === now.toDateString();
    var hh = String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
    return sameDay ? hh : (d.getMonth() + 1) + '/' + d.getDate() + ' ' + hh;
  }
  function presetOf(provider) {
    return state.presets.find(function (p) { return p.id === provider; }) || state.presets[state.presets.length - 1] || {};
  }
  function parseThinkingParams(text) {
    if (!text || !String(text).trim()) return null;
    try {
      var parsed = JSON.parse(text);
      if (!parsed || Array.isArray(parsed) || typeof parsed !== 'object') throw new Error('必须是 JSON 对象');
      return parsed;
    } catch (err) {
      throw new Error('思考参数不是合法 JSON：' + err.message);
    }
  }
  function titleFromText(text, fallback) {
    var line = String(text || '').trim().split('\n')[0].replace(/[#*`>\[\]]/g, '').trim();
    return line ? line.slice(0, 24) : (fallback || '新对话');
  }

  /* ================= 设置 ================= */
  function defaultSettings() {
    var d = (state.config && state.config.defaults) || {};
    return {
      provider: d.provider || 'deepseek',
      base_url: d.base_url || 'https://api.deepseek.com',
      model: d.model || 'deepseek-flash',
      api_key: d.api_key || '',
      api_style: 'openai',
      thinking: true,
      thinkingParamsText: ''
    };
  }
  function loadSettings() {
    var saved = HistoryStore.settings();
    var defaults = defaultSettings();
    if (!saved || typeof saved !== 'object') return defaults;
    var merged = Object.assign({}, defaults, saved);
    if (!merged.provider) merged.provider = defaults.provider;
    var preset = presetOf(merged.provider);
    if (!merged.base_url) merged.base_url = preset.base_url || '';
    if (!merged.model) merged.model = preset.model || '';
    if (!merged.api_style) merged.api_style = preset.api_style || 'openai';
    if (typeof merged.thinking !== 'boolean') merged.thinking = true;
    if (typeof merged.thinkingParamsText !== 'string') merged.thinkingParamsText = '';
    return merged;
  }
  function openSettings() {
    state.draft = Object.assign({}, state.settings);
    state.draftDirty = { url: false, model: false };
    renderProviderGrid();
    $('baseUrlInput').value = state.draft.base_url || '';
    $('modelInput').value = state.draft.model || '';
    $('apiStyleSelect').value = state.draft.api_style || 'openai';
    $('apiKeyInput').value = state.draft.api_key || '';
    $('thinkingParamsInput').value = state.draft.thinkingParamsText || '';
    $('apiKeyInput').type = 'password';
    $('toggleKeyBtn').textContent = '显示';
    $('testResult').textContent = '尚未测试';
    $('testResult').className = 'test-result';
    updatePresetNote();
    $('settingsModal').hidden = false;
  }
  function closeSettings() { $('settingsModal').hidden = true; }
  function renderProviderGrid() {
    $('providerGrid').innerHTML = state.presets.map(function (p) {
      return '<button type="button" class="provider-chip' + (p.id === state.draft.provider ? ' active' : '') +
        '" data-provider="' + escapeHtml(p.id) + '">' + escapeHtml(p.name) + '</button>';
    }).join('');
  }
  function updatePresetNote() {
    var preset = presetOf(state.draft.provider);
    $('presetNote').textContent = (preset.name || '') + '：' + (preset.note || '') +
      ' 预设地址 ' + (preset.base_url || '（空）') + '，预设模型 ' + (preset.model || '（空）') + '。';
  }
  function readDraftFromForm() {
    state.draft.base_url = $('baseUrlInput').value.trim();
    state.draft.model = $('modelInput').value.trim();
    state.draft.api_style = $('apiStyleSelect').value;
    state.draft.api_key = $('apiKeyInput').value.trim();
    state.draft.thinkingParamsText = $('thinkingParamsInput').value.trim();
  }
  function testConnection() {
    readDraftFromForm();
    var button = $('testConnectionBtn');
    var result = $('testResult');
    if (!state.draft.api_key) {
      result.textContent = '请先填写 API Key'; result.className = 'test-result fail'; return;
    }
    button.disabled = true;
    result.textContent = '正在测试…'; result.className = 'test-result loading';
    fetch('/api/test', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        provider: state.draft.provider, base_url: state.draft.base_url,
        model: state.draft.model, api_key: state.draft.api_key, api_style: state.draft.api_style
      })
    }).then(function (res) { return res.json().then(function (data) { return { ok: res.ok, data: data }; }); })
      .then(function (out) {
        result.textContent = (out.data.ok ? '✓ ' : '✗ ') + out.data.message +
          (out.data.latency_ms ? '（' + out.data.latency_ms + ' ms）' : '');
        result.className = 'test-result ' + (out.data.ok ? 'ok' : 'fail');
      })
      .catch(function (err) {
        result.textContent = '测试失败：' + err.message; result.className = 'test-result fail';
      })
      .finally(function () { button.disabled = false; });
  }
  function saveSettingsFromForm() {
    readDraftFromForm();
    try { parseThinkingParams(state.draft.thinkingParamsText); }
    catch (err) { toast(err.message, 'err'); return; }
    state.settings = Object.assign({}, state.settings, state.draft);
    HistoryStore.saveSettings(state.settings);
    closeSettings();
    updateHeader();
    toast('设置已保存', 'ok');
  }
  function updateHeader() {
    $('currentModelName').textContent = state.settings.model || '未设置模型';
    $('currentProviderName').textContent = presetOf(state.settings.provider).name || state.settings.provider;
    $('thinkingToggle').checked = !!state.settings.thinking;
  }
  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    $('themeSelect').value = theme;
    state.settings.theme = theme;
    HistoryStore.saveSettings(state.settings);
  }

  /* ================= 历史对话 ================= */
  function renderHistory() {
    var list = HistoryStore.all();
    var keyword = ($('historySearch').value || '').trim().toLowerCase();
    var filtered = keyword ? list.filter(function (c) {
      return (c.title + ' ' + c.messages.map(function (m) {
        return typeof m.content === 'string' ? m.content : (m.content || []).map(function (b) { return b.text || ''; }).join(' ');
      }).join(' ')).toLowerCase().indexOf(keyword) !== -1;
    }) : list;
    $('historyCount').textContent = String(list.length);
    var activeId = state.conversation && state.conversation.id;
    if (!filtered.length) {
      $('conversationList').innerHTML = '<div class="history-empty">' +
        (keyword ? '没有匹配的对话' : '还没有历史对话<br>发送第一条消息后会自动保存') + '</div>';
      return;
    }
    $('conversationList').innerHTML = filtered.map(function (c) {
      var preview = c.title || '新对话';
      return '<div class="conversation-item' + (c.id === activeId ? ' active' : '') + '" data-id="' + escapeHtml(c.id) + '" title="' + escapeHtml(preview) + '">' +
        icon('spark') + '<span class="conv-title">' + escapeHtml(preview) + '</span>' +
        '<span class="conv-delete" data-delete="' + escapeHtml(c.id) + '" title="删除对话">' + icon('trash') + '</span></div>';
    }).join('');
  }
  function loadConversation(id) {
    if (state.streaming) { toast('请先等待当前回答完成', 'info'); return; }
    var found = HistoryStore.get(id);
    if (!found) { toast('对话不存在', 'err'); return; }
    state.conversation = found;
    HistoryStore.setActive(id);
    renderHistory(); renderMessages();
  }
  function newConversation() {
    if (state.streaming) { toast('请先等待当前回答完成', 'info'); return; }
    state.conversation = HistoryStore.create();
    HistoryStore.save(state.conversation);
    HistoryStore.setActive(state.conversation.id);
    $('promptInput').value = '';
    state.attachments = [];
    renderAttachments(); renderHistory(); renderMessages();
    $('promptInput').focus();
  }
  function saveCurrentConversation() {
    if (!state.conversation) return;
    HistoryStore.save(state.conversation);
    var name = (state.conversation.title || '对话').replace(/[\\/:*?"<>|]/g, '_');
    download(name + '.json', HistoryStore.exportOne(state.conversation));
    toast('当前对话已导出为 JSON', 'ok');
  }
  function saveAllConversations() {
    download('多模态问答_全部历史_' + new Date().toISOString().slice(0, 10) + '.json', HistoryStore.exportAll());
    toast('全部对话已导出为 JSON', 'ok');
  }
  function loadHistoryFile(file) {
    var reader = new FileReader();
    reader.onload = function () {
      try {
        var imported = HistoryStore.importData(String(reader.result));
        renderHistory();
        if (imported.length) {
          var latest = imported[imported.length - 1];
          state.conversation = HistoryStore.get(latest.id) || latest;
          HistoryStore.setActive(latest.id);
          renderMessages();
        }
        toast('成功加载 ' + imported.length + ' 个对话', 'ok');
      } catch (err) {
        toast('加载失败：' + err.message, 'err');
      }
    };
    reader.readAsText(file, 'utf-8');
  }
  function askConfirm(title, text, onOk) {
    $('confirmTitle').textContent = title;
    $('confirmText').textContent = text;
    state.pendingConfirm = onOk;
    $('confirmModal').hidden = false;
  }

  /* ================= 图片输入 ================= */
  function compressImage(dataUrl, maxDimension, quality) {
    return new Promise(function (resolve) {
      var img = new Image();
      img.onload = function () {
        var w = img.width, h = img.height;
        if (Math.max(w, h) <= maxDimension) { resolve(dataUrl); return; }
        var scale = maxDimension / Math.max(w, h);
        var canvas = document.createElement('canvas');
        canvas.width = Math.round(w * scale); canvas.height = Math.round(h * scale);
        var ctx = canvas.getContext('2d');
        ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
        try { resolve(canvas.toDataURL('image/jpeg', quality)); }
        catch (err) { resolve(dataUrl); }
      };
      img.onerror = function () { resolve(dataUrl); };
      img.src = dataUrl;
    });
  }
  function addLocalImages(files) {
    Array.prototype.forEach.call(files, function (file) {
      if (!file.type || file.type.indexOf('image/') !== 0) { toast(file.name + ' 不是图片', 'err'); return; }
      if (file.size > 30 * 1024 * 1024) { toast(file.name + ' 超过 30 MB，未添加', 'err'); return; }
      var reader = new FileReader();
      reader.onload = async function () {
        var dataUrl = String(reader.result);
        if (file.size > 3 * 1024 * 1024 && file.type !== 'image/gif') {
          dataUrl = await compressImage(dataUrl, 1600, 0.9);
        }
        state.attachments.push({ url: dataUrl, name: file.name, type: 'local' });
        renderAttachments();
      };
      reader.readAsDataURL(file);
    });
  }
  function addImageUrl() {
    var input = $('imageUrlInput');
    var url = input.value.trim();
    if (!url) return;
    if (!/^https?:\/\//i.test(url)) { toast('图片 URL 必须以 http:// 或 https:// 开头', 'err'); return; }
    state.attachments.push({ url: url, name: url, type: 'url' });
    input.value = '';
    renderAttachments();
    hideUrlInput();
  }
  function hideUrlInput() { $('urlInputRow').hidden = true; }
  function showUrlInput() { $('urlInputRow').hidden = false; $('imageUrlInput').focus(); }
  function renderAttachments() {
    $('attachments').innerHTML = state.attachments.map(function (att, index) {
      return '<div class="attachment" data-index="' + index + '">' +
        '<img src="' + escapeHtml(att.url) + '" alt="' + escapeHtml(att.name) + '" data-preview="' + index + '" />' +
        '<span class="att-type">' + (att.type === 'url' ? 'URL' : '本地') + '</span>' +
        '<button class="remove-att" data-remove="' + index + '" title="移除">×</button></div>';
    }).join('');
    $('attachHint').textContent = state.attachments.length ? '已添加 ' + state.attachments.length + ' 张图片' : '';
  }
  function openPreview(src, caption) {
    $('previewImage').src = src;
    $('previewCaption').textContent = caption || '';
    $('previewModal').hidden = false;
  }

  /* ================= 消息渲染 ================= */
  function renderMessages() {
    var messages = state.conversation ? state.conversation.messages : [];
    state.emptyNode.style.display = messages.length ? 'none' : 'block';
    if (!messages.length) {
      $('messages').innerHTML = '';
      $('messages').appendChild(state.emptyNode);
      return;
    }
    if (state.emptyNode && state.emptyNode.parentNode) state.emptyNode.remove();
    var html = messages.map(function (m) { return messageHtml(m); }).join('');
    $('messages').innerHTML = html;
    requestAnimationFrame(function () { $('messages').scrollTop = $('messages').scrollHeight; });
  }
  function messageHtml(message) {
    if (message.role === 'user') {
      var text = '';
      var images = [];
      (message.content || []).forEach(function (block) {
        if (block.type === 'text') text += (block.text || '');
        if (block.type === 'image_url' && block.image_url && block.image_url.url) images.push(block.image_url.url);
      });
      return '<div class="message user" id="msg-' + escapeHtml(message.id) + '">' +
        '<div class="avatar user">我</div><div class="message-body">' +
        '<div class="message-name">你 · ' + humanTime(message.createdAt) + '</div>' +
        (images.length ? '<div class="user-images">' + images.map(function (url, i) {
          return '<img src="' + escapeHtml(url) + '" data-preview-user="' + i + '" data-msg="' + escapeHtml(message.id) + '" alt="用户图片" />';
        }).join('') + '</div>' : '') +
        (text ? '<div class="user-bubble">' + escapeHtml(text) + '</div>' : '') +
        '</div></div>';
    }
    var hasThinking = !!(message.thinking || (message.streaming && state.settings.thinking));
    var thinkingHtml = hasThinking ?
      '<div class="thinking-block' + (message.thinkingCollapsed ? ' collapsed' : '') + '" id="think-' + escapeHtml(message.id) + '">' +
      '<div class="thinking-header" data-toggle-think="' + escapeHtml(message.id) + '">' + icon('brain') +
      '<span>思考过程</span><span class="thinking-status" id="think-status-' + escapeHtml(message.id) + '">' +
      (message.streaming ? '思考中…' : '已完成') + '</span><span class="thinking-chevron">▾</span></div>' +
      '<div class="thinking-body" id="think-body-' + escapeHtml(message.id) + '">' +
      escapeHtml(message.thinking || '') + (message.streaming ? '<span class="thinking-cursor"></span>' : '') +
      '</div></div>' : '';
    var answerHtml = message.content
      ? window.renderMarkdown(message.content)
      : (message.streaming ? '' : '<span style="color:var(--text-muted)">（无回答内容）</span>');
    if (message.streaming) answerHtml += '<span class="typing-cursor" id="typing-' + escapeHtml(message.id) + '"></span>';
    if (message.error) answerHtml += '<div class="error-text">✗ ' + escapeHtml(message.error) + '</div>';
    return '<div class="message assistant" id="msg-' + escapeHtml(message.id) + '">' +
      '<div class="avatar assistant">' + icon('spark') + '</div><div class="message-body">' +
      '<div class="message-name">' + escapeHtml(message.model || '助手') + ' · ' + humanTime(message.createdAt) + '</div>' +
      thinkingHtml +
      '<div class="answer-card md" id="answer-' + escapeHtml(message.id) + '">' + answerHtml + '</div>' +
      (message.content ? '<div class="message-actions"><button data-copy="' + escapeHtml(message.id) + '">' + icon('copy') + '复制回答</button></div>' : '') +
      '</div></div>';
  }
  function updateAssistantNode(message) {
    var node = $('msg-' + message.id);
    if (!node) { renderMessages(); return; }
    var answer = $('answer-' + message.id);
    if (answer) {
      var html = message.content ? window.renderMarkdown(message.content) : '';
      if (message.streaming) html += '<span class="typing-cursor"></span>';
      if (message.error) html += '<div class="error-text">✗ ' + escapeHtml(message.error) + '</div>';
      answer.innerHTML = html;
    }
    var thinkBody = $('think-body-' + message.id);
    if (thinkBody) {
      thinkBody.innerHTML = escapeHtml(message.thinking || '') +
        (message.streaming ? '<span class="thinking-cursor"></span>' : '');
      var block = $('think-' + message.id);
      if (block && message.thinking && block.classList.contains('collapsed') === false) {
        thinkBody.scrollTop = thinkBody.scrollHeight;
      }
    }
    var status = $('think-status-' + message.id);
    if (status) status.textContent = message.streaming ? '思考中…' : '已完成';
  }
  function scheduleRender(message) {
    var now = Date.now();
    if (now - state.lastRender < 60 && state.renderTimer) return;
    state.lastRender = now;
    if (state.renderTimer) clearTimeout(state.renderTimer);
    state.renderTimer = setTimeout(function () {
      state.renderTimer = null;
      updateAssistantNode(message);
      var messagesEl = $('messages');
      messagesEl.scrollTop = messagesEl.scrollHeight;
    }, 40);
  }

  /* ================= 流式问答 ================= */
  function buildApiMessages(messages, currentId) {
    return messages.filter(function (m) { return m.id !== currentId; }).map(function (m) {
      if (m.role === 'assistant') return { role: 'assistant', content: m.content || '' };
      var content = [];
      (m.content || []).forEach(function (block) {
        if (block.type === 'text' && block.text) content.push({ type: 'text', text: block.text });
        if (block.type === 'image_url' && block.image_url && block.image_url.url) {
          content.push({ type: 'image_url', image_url: { url: block.image_url.url } });
        }
      });
      return { role: m.role, content: content.length ? content : '' };
    });
  }
  function sendMessage() {
    if (state.streaming) { toast('正在回答中，请稍候', 'info'); return; }
    var text = $('promptInput').value.trim();
    var attachments = state.attachments.slice();
    if (!text && !attachments.length) { toast('请输入文字或添加图片', 'info'); return; }
    if (!state.settings.api_key) { toast('请先在设置中填写 API Key', 'err'); openSettings(); return; }

    var content = [];
    if (text) content.push({ type: 'text', text: text });
    attachments.forEach(function (att) { content.push({ type: 'image_url', image_url: { url: att.url } }); });

    var userMessage = { id: uid(), role: 'user', content: content, images: attachments.slice(), createdAt: new Date().toISOString() };
    var assistantMessage = {
      id: uid(), role: 'assistant', thinking: '', content: '', error: '', model: state.settings.model,
      streaming: true, createdAt: new Date().toISOString()
    };
    var conversation = state.conversation;
    if (!conversation.messages.length) conversation.title = titleFromText(text, attachments.length ? '[图片对话]' : '新对话');
    conversation.messages.push(userMessage, assistantMessage);
    conversation.updatedAt = new Date().toISOString();
    HistoryStore.save(conversation); HistoryStore.setActive(conversation.id);
    renderHistory(); renderMessages();

    $('promptInput').value = ''; autoResizeInput();
    state.attachments = []; renderAttachments(); hideUrlInput();
    setStreaming(true);

    var thinkingParams;
    try { thinkingParams = parseThinkingParams(state.settings.thinkingParamsText); }
    catch (err) { thinkingParams = null; }

    var payload = {
      provider: state.settings.provider,
      base_url: state.settings.base_url,
      model: state.settings.model,
      api_key: state.settings.api_key,
      api_style: state.settings.api_style,
      thinking: !!state.settings.thinking,
      thinking_params: thinkingParams,
      messages: buildApiMessages(conversation.messages, assistantMessage.id)
    };

    state.abortController = new AbortController();
    fetch('/api/chat', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload), signal: state.abortController.signal
    }).then(async function (response) {
      if (!response.ok) {
        var errorText = await response.text();
        try { errorText = JSON.parse(errorText).detail || errorText; } catch (e) { /* ignore */ }
        throw new Error('HTTP ' + response.status + '：' + errorText);
      }
      if (!response.body) throw new Error('浏览器不支持流式读取');
      var reader = response.body.getReader();
      var decoder = new TextDecoder('utf-8');
      var buffer = '';
      while (true) {
        var chunk = await reader.read();
        if (chunk.done) break;
        buffer += decoder.decode(chunk.value, { stream: true });
        var frames = buffer.split(/\n\n/);
        buffer = frames.pop();
        for (var i = 0; i < frames.length; i++) handleFrame(frames[i], assistantMessage);
      }
      if (buffer.trim()) handleFrame(buffer, assistantMessage);
      finishStream(assistantMessage);
    }).catch(function (err) {
      if (err.name === 'AbortError') {
        assistantMessage.error = (assistantMessage.error ? assistantMessage.error + ' ' : '') + '已停止生成';
      } else {
        assistantMessage.error = (assistantMessage.error ? assistantMessage.error + '\n' : '') + err.message;
        setStatus('请求失败', 'error');
      }
      finishStream(assistantMessage);
    });
  }
  function handleFrame(frame, message) {
    var eventName = 'message';
    var dataLines = [];
    frame.split(/\r?\n/).forEach(function (line) {
      if (line.indexOf('event:') === 0) eventName = line.slice(6).trim();
      else if (line.indexOf('data:') === 0) dataLines.push(line.slice(5).trim());
      // 以 ':' 开头的是心跳注释，直接忽略
    });
    if (!dataLines.length) return;
    var dataText = dataLines.join('\n');
    if (dataText === '[DONE]') return;
    var data;
    try { data = JSON.parse(dataText); } catch (err) { return; }
    if (eventName === 'error' || data.type === 'error') {
      message.error = (message.error ? message.error + '\n' : '') + (data.message || '未知错误');
      return;
    }
    if (data.type === 'delta') {
      if (data.reasoning) message.thinking = (message.thinking || '') + data.reasoning;
      if (data.content) message.content = (message.content || '') + data.content;
      scheduleRender(message);
    } else if (data.type === 'done') {
      message.usage = data.usage;
      setStatus('已完成', '');
    }
  }
  function finishStream(message) {
    if (state.renderTimer) { clearTimeout(state.renderTimer); state.renderTimer = null; }
    message.streaming = false;
    setStreaming(false);
    updateAssistantNode(message);
    state.conversation.updatedAt = new Date().toISOString();
    HistoryStore.save(state.conversation);
    renderHistory();
    var messagesEl = $('messages');
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }
  function setStreaming(active) {
    state.streaming = active;
    $('sendBtn').disabled = false;
    $('sendLabel').textContent = active ? '停止' : '发送';
    $('sendBtn').classList.toggle('stop', active);
    $('sendIcon').innerHTML = '<use href="#i-' + (active ? 'stop' : 'send') + '"/>';
    setStatus(active ? '生成中…' : '就绪', active ? 'busy' : '');
  }
  function autoResizeInput() {
    var el = $('promptInput');
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 180) + 'px';
  }

  /* ================= 事件绑定 ================= */
  function bindEvents() {
    $('newChatBtn').addEventListener('click', newConversation);
    $('sidebarCollapse').addEventListener('click', function () { $('app').classList.add('sidebar-hidden'); });
    $('showSidebarBtn').addEventListener('click', function () { $('app').classList.remove('sidebar-hidden'); });
    $('settingsBtn').addEventListener('click', openSettings);
    $('closeSettingsBtn').addEventListener('click', closeSettings);
    $('cancelSettingsBtn').addEventListener('click', closeSettings);
    $('saveSettingsBtn').addEventListener('click', saveSettingsFromForm);
    $('resetSettingsBtn').addEventListener('click', function () {
      var defaults = defaultSettings();
      Object.keys(defaults).forEach(function (key) {
        var el = $({ base_url: 'baseUrlInput', model: 'modelInput', api_key: 'apiKeyInput', api_style: 'apiStyleSelect', thinkingParamsText: 'thinkingParamsInput' }[key]);
        if (el) el.value = defaults[key];
      });
      state.draft.provider = defaults.provider;
      renderProviderGrid(); updatePresetNote();
      toast('已恢复 .env 默认配置（尚未保存）', 'info');
    });
    $('providerGrid').addEventListener('click', function (event) {
      var chip = event.target.closest('[data-provider]');
      if (!chip) return;
      state.draft.provider = chip.dataset.provider;
      var preset = presetOf(state.draft.provider);
      $('baseUrlInput').value = preset.base_url || '';
      $('modelInput').value = preset.model || '';
      $('apiStyleSelect').value = preset.api_style || 'openai';
      renderProviderGrid(); updatePresetNote();
    });
    $('toggleKeyBtn').addEventListener('click', function () {
      var input = $('apiKeyInput');
      var visible = input.type === 'text';
      input.type = visible ? 'password' : 'text';
      this.textContent = visible ? '显示' : '隐藏';
    });
    $('testConnectionBtn').addEventListener('click', testConnection);
    $('settingsModal').addEventListener('click', function (event) {
      if (event.target === this) closeSettings();
    });
    $('thinkingToggle').addEventListener('change', function () {
      state.settings.thinking = this.checked;
      HistoryStore.saveSettings(state.settings);
      toast(this.checked ? '思考模式已开启' : '思考模式已关闭', 'info');
    });
    $('themeSelect').addEventListener('change', function () { applyTheme(this.value); });

    $('conversationList').addEventListener('click', function (event) {
      var del = event.target.closest('[data-delete]');
      if (del) {
        event.stopPropagation();
        var id = del.dataset.delete;
        var conv = HistoryStore.get(id);
        askConfirm('删除对话', '确定删除「' + ((conv && conv.title) || '未命名') + '」吗？此操作不可撤销。', function () {
          HistoryStore.remove(id);
          if (!state.conversation || state.conversation.id === id) newConversation();
          else renderHistory();
          toast('对话已删除', 'ok');
        });
        return;
      }
      var item = event.target.closest('[data-id]');
      if (item) loadConversation(item.dataset.id);
    });
    $('confirmCancelBtn').addEventListener('click', function () { $('confirmModal').hidden = true; state.pendingConfirm = null; });
    $('confirmOkBtn').addEventListener('click', function () {
      $('confirmModal').hidden = true;
      if (state.pendingConfirm) state.pendingConfirm();
      state.pendingConfirm = null;
    });
    $('historySearch').addEventListener('input', renderHistory);
    $('saveCurrentBtn').addEventListener('click', saveCurrentConversation);
    $('saveAllBtn').addEventListener('click', saveAllConversations);
    $('loadBtn').addEventListener('click', function () { $('historyFileInput').click(); });
    $('historyFileInput').addEventListener('change', function () {
      if (this.files[0]) loadHistoryFile(this.files[0]);
      this.value = '';
    });

    $('uploadImageBtn').addEventListener('click', function () { $('imageFileInput').click(); });
    $('imageFileInput').addEventListener('change', function () {
      if (this.files.length) addLocalImages(this.files);
      this.value = '';
    });
    $('inputUrlBtn').addEventListener('click', function () {
      if ($('urlInputRow').hidden) showUrlInput(); else hideUrlInput();
    });
    $('addImageUrlBtn').addEventListener('click', addImageUrl);
    $('cancelImageUrlBtn').addEventListener('click', hideUrlInput);
    $('imageUrlInput').addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); addImageUrl(); }
      if (e.key === 'Escape') hideUrlInput();
    });
    $('attachments').addEventListener('click', function (event) {
      var remove = event.target.closest('[data-remove]');
      if (remove) { state.attachments.splice(Number(remove.dataset.remove), 1); renderAttachments(); return; }
      var preview = event.target.closest('[data-preview]');
      if (preview) {
        var att = state.attachments[Number(preview.dataset.preview)];
        if (att) openPreview(att.url, att.name);
      }
    });
    $('messages').addEventListener('click', function (event) {
      var toggle = event.target.closest('[data-toggle-think]');
      if (toggle) {
        var id = toggle.dataset.toggleThink;
        var msg = state.conversation.messages.find(function (m) { return m.id === id; });
        if (msg) {
          msg.thinkingCollapsed = !msg.thinkingCollapsed;
          $('think-' + id).classList.toggle('collapsed', msg.thinkingCollapsed);
        }
        return;
      }
      var copy = event.target.closest('[data-copy]');
      if (copy) {
        var msg2 = state.conversation.messages.find(function (m) { return m.id === copy.dataset.copy; });
        if (msg2 && navigator.clipboard) navigator.clipboard.writeText(msg2.content).then(function () { toast('已复制回答', 'ok'); });
        return;
      }
      var preview = event.target.closest('[data-preview-user]');
      if (preview) {
        var msg3 = state.conversation.messages.find(function (m) { return m.id === preview.dataset.msg; });
        if (msg3 && msg3.images) {
          var img = msg3.images[Number(preview.dataset.previewUser)];
          if (img) openPreview(img.url, img.name || '图片');
        }
        return;
      }
      var suggestion = event.target.closest('[data-text]');
      if (suggestion) {
        $('promptInput').value = suggestion.dataset.text;
        autoResizeInput(); $('promptInput').focus();
      }
    });
    $('previewModal').addEventListener('click', function (e) {
      if (e.target === this || (e.target.closest && e.target.closest('#closePreviewBtn'))) this.hidden = true;
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        $('previewModal').hidden = true;
        if (!$('settingsModal').hidden) closeSettings();
        if (!$('confirmModal').hidden) { $('confirmModal').hidden = true; state.pendingConfirm = null; }
      }
    });

    var composing = false;
    $('promptInput').addEventListener('compositionstart', function () { composing = true; });
    $('promptInput').addEventListener('compositionend', function () { composing = false; });
    $('promptInput').addEventListener('input', autoResizeInput);
    $('promptInput').addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && !e.shiftKey && !composing) { e.preventDefault(); sendMessage(); }
    });
    $('sendBtn').addEventListener('click', function () {
      if (state.streaming && state.abortController) { state.abortController.abort(); toast('已停止生成', 'info'); }
      else sendMessage();
    });
    // 拖拽图片到输入区
    var composer = $('composer');
    composer.addEventListener('dragover', function (e) { e.preventDefault(); composer.style.borderColor = 'var(--accent)'; });
    composer.addEventListener('dragleave', function () { composer.style.borderColor = ''; });
    composer.addEventListener('drop', function (e) {
      e.preventDefault(); composer.style.borderColor = '';
      if (e.dataTransfer.files.length) addLocalImages(e.dataTransfer.files);
    });
  }

  /* ================= 启动 ================= */
  function init() {
    state.emptyNode = $('emptyState');
    $('themeSelect').innerHTML = THEMES.map(function (t) {
      return '<option value="' + t.id + '">' + t.name + '</option>';
    }).join('');

    fetch('/api/config').then(function (res) { return res.json(); }).then(function (config) {
      state.config = config;
      state.presets = config.presets || [];
      state.settings = loadSettings();
      if (!THEMES.some(function (t) { return t.id === state.settings.theme; })) state.settings.theme = 'sky';
      applyTheme(state.settings.theme);
      updateHeader();

      var conversations = HistoryStore.all();
      var activeId = HistoryStore.activeId();
      var active = conversations.find(function (c) { return c.id === activeId; });
      state.conversation = active || conversations[0] || HistoryStore.create();
      HistoryStore.save(state.conversation);
      HistoryStore.setActive(state.conversation.id);
      renderHistory(); renderMessages();
      bindEvents();
      setStatus('就绪');
    }).catch(function (err) {
      document.body.innerHTML = '<div style="padding:40px;font-family:sans-serif">无法加载配置：' + escapeHtml(err.message) + '<br>请确认后端服务已启动。</div>';
    });
  }

  init();
})();
