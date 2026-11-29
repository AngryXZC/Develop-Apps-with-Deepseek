/* 历史对话：localStorage 持久化 + JSON 导入导出 */
(function (global) {
  'use strict';

  var CONV_KEY = 'mmqa.conversations.v1';
  var ACTIVE_KEY = 'mmqa.activeId.v1';
  var SETTINGS_KEY = 'mmqa.settings.v1';
  var FORMAT = 'multimodal-chat-history';

  function uid() {
    return 'c_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 8);
  }

  function read(key, fallback) {
    try {
      var raw = global.localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (err) {
      return fallback;
    }
  }

  function write(key, value) {
    try {
      global.localStorage.setItem(key, JSON.stringify(value));
      return true;
    } catch (err) {
      console.warn('保存失败', err);
      return false;
    }
  }

  function normalizeConversation(raw) {
    if (!raw || typeof raw !== 'object') return null;
    var messages = Array.isArray(raw.messages) ? raw.messages : [];
    var clean = messages.filter(function (m) {
      return m && ['user', 'assistant', 'system'].indexOf(m.role) !== -1;
    }).map(function (m) {
      var item = { id: m.id || uid(), role: m.role, createdAt: m.createdAt || new Date().toISOString() };
      if (m.role === 'assistant') {
        item.thinking = typeof m.thinking === 'string' ? m.thinking : '';
        item.content = typeof m.content === 'string' ? m.content : '';
        if (m.error) item.error = m.error;
        if (m.model) item.model = m.model;
      } else {
        item.content = Array.isArray(m.content) ? m.content : [{ type: 'text', text: String(m.content || '') }];
        item.images = Array.isArray(m.images) ? m.images : [];
      }
      return item;
    });
    return {
      id: raw.id || uid(),
      title: String(raw.title || '新对话').slice(0, 80),
      createdAt: raw.createdAt || new Date().toISOString(),
      updatedAt: raw.updatedAt || new Date().toISOString(),
      messages: clean
    };
  }

  var Store = {
    all: function () {
      var list = read(CONV_KEY, []);
      if (!Array.isArray(list)) return [];
      return list.map(normalizeConversation).filter(Boolean);
    },
    get: function (id) {
      return this.all().find(function (c) { return c.id === id; }) || null;
    },
    save: function (conversation) {
      var normalized = normalizeConversation(conversation);
      if (!normalized) return null;
      var list = this.all();
      var index = list.findIndex(function (c) { return c.id === normalized.id; });
      if (index >= 0) list[index] = normalized;
      else list.unshift(normalized);
      write(CONV_KEY, list);
      return normalized;
    },
    remove: function (id) {
      write(CONV_KEY, this.all().filter(function (c) { return c.id !== id; }));
      if (this.activeId() === id) this.setActive(null);
    },
    clear: function () { write(CONV_KEY, []); this.setActive(null); },
    activeId: function () { return read(ACTIVE_KEY, null); },
    setActive: function (id) { write(ACTIVE_KEY, id); },
    create: function () {
      var now = new Date().toISOString();
      return { id: uid(), title: '新对话', createdAt: now, updatedAt: now, messages: [] };
    },
    settings: function () { return read(SETTINGS_KEY, {}); },
    saveSettings: function (settings) { return write(SETTINGS_KEY, settings); },

    exportAll: function (list) {
      return JSON.stringify({
        format: FORMAT,
        version: 1,
        exportedAt: new Date().toISOString(),
        conversations: list || this.all()
      }, null, 2);
    },
    exportOne: function (conversation) {
      return JSON.stringify({
        format: FORMAT,
        version: 1,
        exportedAt: new Date().toISOString(),
        conversations: [conversation]
      }, null, 2);
    },
    importData: function (text) {
      var data = JSON.parse(text);
      var rawList;
      if (Array.isArray(data)) rawList = data;
      else if (data && Array.isArray(data.conversations)) rawList = data.conversations;
      else if (data && Array.isArray(data.messages)) rawList = [data];
      else throw new Error('JSON 格式不认识：缺少 conversations 或 messages 字段');

      var imported = rawList.map(normalizeConversation).filter(Boolean);
      if (!imported.length) throw new Error('JSON 中没有有效的对话');

      // 合并：同 id 覆盖，新 id 追加；本地已有对话保留
      var list = this.all();
      var byId = {};
      list.forEach(function (c) { byId[c.id] = c; });
      imported.forEach(function (c) {
        if (byId[c.id]) {
          // 仅当导入的对话更新时才覆盖本地版本
          if (new Date(c.updatedAt) > new Date(byId[c.id].updatedAt)) byId[c.id] = c;
        } else {
          byId[c.id] = c;
        }
      });
      var merged = Object.keys(byId).map(function (id) { return byId[id]; });
      merged.sort(function (a, b) { return new Date(b.updatedAt) - new Date(a.updatedAt); });
      write(CONV_KEY, merged);
      return imported;
    }
  };

  global.HistoryStore = Store;
})(window);
