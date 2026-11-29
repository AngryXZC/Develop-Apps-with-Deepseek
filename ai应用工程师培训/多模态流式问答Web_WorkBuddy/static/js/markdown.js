/* Markdown + LaTeX 渲染（全部使用本地 vendor 资源，无需联网） */
(function (global) {
  'use strict';

  if (!global.marked) {
    global.renderMarkdown = function (text) {
      return String(text || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/\n/g, '<br>');
    };
    return;
  }

  var tokenCounter = 0;
  var TOKEN_RE = /ZZMATH(?:B|I)(\d+)ENDMATHZZ/g;

  function escapeHtml(text) {
    return String(text == null ? '' : text)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function katexHtml(tex, displayMode) {
    if (!global.katex) return escapeHtml(tex);
    try {
      return global.katex.renderToString(tex, {
        displayMode: !!displayMode,
        throwOnError: false,
        strict: 'ignore',
        trust: false,
        output: 'html'
      });
    } catch (err) {
      return escapeHtml(tex);
    }
  }

  /* 用占位符保护公式，避免 marked 破坏 $、_、\ 等符号 */
  function protectMath(source) {
    var tokens = [];
    function makeToken(tex, display) {
      var id = tokens.length;
      tokens.push({ tex: tex, display: display });
      return 'ZZMATH' + (display ? 'B' : 'I') + id + 'ENDMATHZZ';
    }

    // 代码围栏内的内容不处理公式
    var segments = String(source || '').split(/(```[\s\S]*?```|~~~[\s\S]*?~~~)/g);
    var protectedText = segments.map(function (segment) {
      if (/^\s*(```|~~~)/.test(segment)) return segment;
      var out = segment;
      // 块级公式：$$...$$ 与 \[...\]
      out = out.replace(/\$\$([\s\S]+?)\$\$/g, function (_, tex) { return makeToken(tex, true); });
      out = out.replace(/\\\[([\s\S]+?)\\\]/g, function (_, tex) { return makeToken(tex, true); });
      // 行内公式：$...$（排除行首空格与货币写法）与 \(...\)
      out = out.replace(/(?<!\\)\$(?!\s)([^\n$]+?)(?<!\s)\$(?!\d)/g, function (_, tex) {
        return makeToken(tex, false);
      });
      out = out.replace(/\\\(([\s\S]+?)\\\)/g, function (_, tex) { return makeToken(tex, false); });
      return out;
    }).join('');

    return { text: protectedText, tokens: tokens };
  }

  /* 配置代码高亮（marked 18 使用 renderer.code） */
  global.marked.use({
    gfm: true,
    breaks: true,
    renderer: {
      code: function (code) {
        var lang = (code.lang || '').split(/\s+/)[0];
        var text = String(code.text || '');
        var highlighted;
        try {
          if (lang && global.hljs && global.hljs.getLanguage(lang)) {
            highlighted = global.hljs.highlight(text, { language: lang, ignoreIllegals: true }).value;
          } else if (global.hljs) {
            highlighted = global.hljs.highlightAuto(text).value;
          } else {
            highlighted = escapeHtml(text);
          }
        } catch (err) {
          highlighted = escapeHtml(text);
        }
        var label = lang ? '<span class="code-lang">' + escapeHtml(lang) + '</span>' : '';
        return '<pre data-lang="' + escapeHtml(lang) + '">' + label + '<code>' + highlighted + '</code></pre>';
      }
    }
  });

  function renderMarkdown(source) {
    var protectedResult = protectMath(source);
    var html;
    try {
      html = global.marked.parse(protectedResult.text);
    } catch (err) {
      html = escapeHtml(String(source || '')).replace(/\n/g, '<br>');
    }

    html = html.replace(TOKEN_RE, function (match, id) {
      var token = protectedResult.tokens[Number(id)];
      if (!token) return match;
      var rendered = katexHtml(token.tex, token.display);
      return token.display
        ? '<span class="math-block">' + rendered + '</span>'
        : rendered;
    });

    if (global.DOMPurify) {
      html = global.DOMPurify.sanitize(html, {
        ADD_ATTR: ['style', 'class', 'data-lang', 'target', 'rel'],
        FORBID_TAGS: ['script', 'iframe', 'object', 'embed', 'form'],
        FORBID_ATTR: ['onerror', 'onload', 'onclick']
      });
    }
    return html;
  }

  global.renderMarkdown = renderMarkdown;
  global.escapeHtml = escapeHtml;
})(window);
