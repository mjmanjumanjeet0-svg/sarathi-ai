"use strict";

/* ========================================
   SARATHI AI — APP.JS
   Login + Chat + History + Settings
======================================== */

const $ = id => document.getElementById(id);

const STORAGE_KEY = "sarathi_ai_chats_v1";
const SETTINGS_KEY = "sarathi_ai_settings_v1";
let sessionAuthToken = null;
let messageLoginGranted = false;

const TRUSTED_WORKER_ORIGIN = "https://sarathi-ai.mjmanjumanjeet0.workers.dev";

const DEFAULT_SETTINGS = {
  workerUrl: TRUSTED_WORKER_ORIGIN,
  assistantName: "सारथी"
};

let activeReplySpeakButton = null;

const state = {
  chats: [],
  activeId: null,
  busy: false,
  webEnabled: localStorage.getItem("sarathi_ai_web_search_v1") === "true",
  recognition: null,
  attachments: [],
  voiceReplyPending: false,
  voiceStopRequested: false
};

/* ========================================
   GENERAL HELPERS
======================================== */

function makeId() {
  return Date.now().toString(36) +
    Math.random().toString(36).slice(2, 8);
}

function loadJSON(key, fallback) {
  try {
    const value = localStorage.getItem(key);
    return value ? JSON.parse(value) : fallback;
  } catch {
    return fallback;
  }
}

function saveJSON(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
    return true;
  } catch {
    setStatus("डेटा सेव नहीं हो सका।");
    return false;
  }
}

function setStatus(message) {
  const element = $("status");
  if (element) element.textContent = message || "";
}

function resetReplySpeakButton() {
  if (!activeReplySpeakButton) return;
  activeReplySpeakButton.textContent = "🔊 जवाब सुनें";
  activeReplySpeakButton.setAttribute("aria-label", "जवाब को फ़ोन पर सुनें");
  activeReplySpeakButton.setAttribute("aria-pressed", "false");
  activeReplySpeakButton = null;
}

function stopReplySpeech() {
  if (window.SarathiNative?.stopSpeaking) window.SarathiNative.stopSpeaking();
  else window.speechSynthesis?.cancel?.();
  resetReplySpeakButton();
}

window.SarathiPlayback = {
  complete: resetReplySpeakButton,
  stop: stopReplySpeech
};

function getSettings() {
  const saved = loadJSON(SETTINGS_KEY, {});
  return {
    ...DEFAULT_SETTINGS,
    ...(saved && typeof saved === "object" ? saved : {})
  };
}

function saveSettings(settings) {
  return saveJSON(SETTINGS_KEY, settings);
}

function isTrustedWorkerUrl(value) {
  try {
    const parsed = new URL(String(value || "").trim());
    return parsed.protocol === "https:"
      && parsed.origin === TRUSTED_WORKER_ORIGIN
      && parsed.username === ""
      && parsed.password === ""
      && (parsed.pathname === "/" || parsed.pathname === "")
      && parsed.search === ""
      && parsed.hash === "";
  } catch {
    return false;
  }
}

function getWorkerUrl() {
  const configured = String(getSettings().workerUrl || "").trim();
  // A modified localStorage value must never redirect credentials or bearer
  // tokens to an arbitrary HTTPS endpoint.
  return isTrustedWorkerUrl(configured) ? TRUSTED_WORKER_ORIGIN : DEFAULT_SETTINGS.workerUrl;
}

function activeChat() {
  return state.chats.find(chat => chat.id === state.activeId) || null;
}

function safeDialogOpen(dialog) {
  if (!dialog) return;
  try {
    if (!dialog.open) dialog.showModal();
  } catch {
    setStatus("डायलॉग नहीं खुल सका।");
  }
}

/* ========================================
   LOGIN AND TOKEN
======================================== */

function requestLoginPassword() {
  return new Promise(resolve => {
    const dialog = document.createElement("dialog");
    dialog.setAttribute("aria-labelledby", "sarathiLoginTitle");
    dialog.style.cssText = "width:min(92vw,380px);border:1px solid var(--border,#ddd);border-radius:16px;padding:22px;color:var(--text,inherit);background:var(--panel,#fff)";
    const form = document.createElement("form");
    form.method = "dialog";
    const heading = document.createElement("h2");
    heading.id = "sarathiLoginTitle";
    heading.textContent = "सारथी AI लॉगिन";
    const label = document.createElement("label");
    label.textContent = "अपना लॉगिन पासवर्ड लिखें";
    label.style.cssText = "display:block;margin:14px 0 6px";
    const input = document.createElement("input");
    input.type = "password";
    input.name = "password";
    input.autocomplete = "current-password";
    input.required = true;
    input.style.cssText = "box-sizing:border-box;width:100%;padding:12px;border:1px solid var(--border,#aaa);border-radius:10px";
    label.appendChild(input);
    const actions = document.createElement("div");
    actions.style.cssText = "display:flex;justify-content:flex-end;gap:10px;margin-top:18px";
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.textContent = "रद्द करें";
    const submit = document.createElement("button");
    submit.type = "submit";
    submit.textContent = "लॉगिन";
    actions.append(cancel, submit);
    form.append(heading, label, actions);
    dialog.appendChild(form);
    document.body.appendChild(dialog);
    let settled = false;
    const finish = value => {
      if (settled) return;
      settled = true;
      if (dialog.open) dialog.close();
      dialog.remove();
      resolve(value);
    };
    form.addEventListener("submit", event => {
      event.preventDefault();
      const value = input.value;
      if (!value) return;
      finish(value);
    });
    cancel.addEventListener("click", () => {
      finish(null);
    });
    dialog.addEventListener("cancel", event => {
      event.preventDefault();
      finish(null);
      dialog.close();
    });
    dialog.addEventListener("close", () => finish(null), { once: true });
    try {
      dialog.showModal();
      input.focus();
    } catch {
      finish(null);
    }
  });
}

async function loginWorker() {
  const password = await requestLoginPassword();

  if (!password) {
    throw new Error("लॉगिन पासवर्ड जरूरी है।");
  }

  const response = await fetch(getWorkerUrl() + "/api/login", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ password })
  });

  let data;

  try {
    data = await response.json();
  } catch {
    throw new Error("लॉगिन सर्वर से सही जवाब नहीं मिला।");
  }

  if (!response.ok || !data.token) {
    throw new Error(data.error || "लॉगिन नहीं हो सका।");
  }

  // Keep the credential only in memory. It disappears when the app/WebView closes.
  sessionAuthToken = data.token;
  return sessionAuthToken;
}

async function getAuthToken(requireMessageLogin = false) {
  // App launch requires login, and the first message requires a second confirmation.
  // After that, the in-memory token is reused for this open app session only.
  if (requireMessageLogin && !messageLoginGranted) {
    const token = await loginWorker();
    messageLoginGranted = true;
    return token;
  }

  if (sessionAuthToken) return sessionAuthToken;
  return await loginWorker();
}

/* ========================================
   SAFE TEXT FORMATTING
======================================== */

function escapeHTML(value) {
  return String(value).replace(/[&<>"']/g, character => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;"
  })[character]);
}

function formatAuditUrl(value) {
  return String(value || "")
    .replace(/(?:\n|\/n|\\\/n)HTTP:\s*\d+[\s\S]*$/i, "")
    .replace(/[\r\n].*$/s, "")
    .trim();
}

function formatInline(text) {
  let safe = escapeHTML(text);
  safe = safe.replace(/`([^`]+)`/g, "<code>$1</code>");
  safe = safe.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  safe = safe.replace(/\*(.+?)\*/g, "<em>$1</em>");
  // Render plain HTTPS article URLs as safe clickable links.
  safe = safe.replace(/https:\/\/[^\s<]+/gi, match => {
    const trailing = (match.match(/[),.;!?।]+$/) || [""])[0];
    const candidate = trailing ? match.slice(0, -trailing.length) : match;
    const safeUrl = safeSourceUrl(candidate.replace(/&amp;/g, "&"));
    if (!safeUrl) return match;
    return '<a href="' + escapeHTML(safeUrl) + '" target="_self" rel="noopener noreferrer" style="color:#1673d1;text-decoration:underline;text-underline-offset:3px;cursor:pointer">' +
      escapeHTML(safeUrl) + '</a>' + trailing;
  });
  return safe;
}
function formatText(raw) {
  const normalizedRaw = String(raw || "").replace(/\\n/g, "\n").replace(/\r/g, "");
  const lines = normalizedRaw.split("\n");
  const output = [];
  let listType = null;
  let codeMode = false;
  let codeLines = [];

  function closeList() {
    if (!listType) return;
    output.push(listType === "ul" ? "</ul>" : "</ol>");
    listType = null;
  }

  for (let lineIndex = 0; lineIndex < lines.length; lineIndex++) {
    const line = lines[lineIndex];
    if (/^\s*```/.test(line)) {
      closeList();

      if (!codeMode) {
        codeMode = true;
        codeLines = [];
      } else {
        output.push("<pre><code>" +
          escapeHTML(codeLines.join("\n")) +
          "</code></pre>");
        codeMode = false;
      }
      continue;
    }

    if (codeMode) {
      codeLines.push(line);
      continue;
    }

    if (!line.trim()) {
      // Keep a Markdown list open across blank lines when the next
      // non-empty line continues the same list type. Otherwise each
      // numbered item starts a fresh <ol> and appears as "1.".
      let nextLine = "";
      for (let j = lineIndex + 1; j < lines.length; j++) {
        if (lines[j].trim()) {
          nextLine = lines[j];
          break;
        }
      }
      const nextUnordered = /^\\s*[-*]\\s+/.test(nextLine);
      const nextOrdered = /^\\s*\\d+[.)]\\s+/.test(nextLine);
      const continuesList =
        (listType === "ul" && nextUnordered) ||
        (listType === "ol" && nextOrdered);
      if (!continuesList) closeList();
      continue;
    }

    const unordered = line.match(/^\s*[-*]\s+(.+)/);
    const ordered = line.match(/^\s*\d+[.)]\s+(.+)/);

    if (unordered || ordered) {
      const nextType = unordered ? "ul" : "ol";

      if (listType !== nextType) {
        closeList();
        output.push(nextType === "ul" ? "<ul>" : "<ol>");
        listType = nextType;
      }

      output.push("<li>" + formatInline((unordered || ordered)[1]) + "</li>");
      continue;
    }

    closeList();

    const heading = line.match(/^\s{0,3}(#{1,3})\s+(.+)/);

    if (heading) {
      const level = heading[1].length;
      output.push(`<h${level}>${formatInline(heading[2])}</h${level}>`);
    } else {
      output.push("<p>" + formatInline(line) + "</p>");
    }
  }

  closeList();

  if (codeMode) {
    output.push("<pre><code>" +
      escapeHTML(codeLines.join("\n")) +
      "</code></pre>");
  }

  return output.join("\n");
}

/* ========================================
   CHAT HISTORY
======================================== */

function saveChats() {
  saveJSON(STORAGE_KEY, state.chats);
}

function createChat() {
  const chat = {
    id: makeId(),
    title: "नई बातचीत",
    messages: [],
    pinned: false,
    createdAt: Date.now(),
    updatedAt: Date.now()
  };

  state.chats.unshift(chat);
  state.activeId = chat.id;

  saveChats();
  renderHistory();
  renderMessages();
  showWelcome();

  return chat;
}

function ensureChat() {
  if (!state.chats.length) {
    createChat();
    return;
  }

  if (!activeChat()) state.activeId = state.chats[0].id;
}

function loadChats() {
  const loaded = loadJSON(STORAGE_KEY, []);

  if (Array.isArray(loaded)) {
    state.chats = loaded
      .filter(chat => chat && typeof chat === "object")
      .map(chat => ({
        id: chat.id || makeId(),
        title: chat.title || "नई बातचीत",
        messages: Array.isArray(chat.messages) ? chat.messages : [],
        pinned: Boolean(chat.pinned),
        project: typeof chat.project === "string" ? chat.project.slice(0, 60) : "",
        createdAt: chat.createdAt || Date.now(),
        updatedAt: chat.updatedAt || Date.now()
      }));
  }

  if (state.chats.length) {
    state.activeId = state.chats[0].id;
  } else {
    createChat();
  }

  ensureChat();
}

function renderHistory() {
  const list = $("historyList");
  if (!list) return;

  list.replaceChildren();

  const chats = [...state.chats].sort((a, b) => {
    if (a.pinned !== b.pinned) {
      return Number(b.pinned) - Number(a.pinned);
    }
    return (b.updatedAt || 0) - (a.updatedAt || 0);
  });

  for (const chat of chats) {
    const row = document.createElement("div");
    row.className = "history-row";

    const button = document.createElement("button");
    button.type = "button";
    button.className = "history-item";
    button.textContent = (chat.pinned ? "📌 " : "") +
      (chat.project ? "📁 " + chat.project + " · " : "") + chat.title;
    button.title = chat.title;

    if (chat.id === state.activeId) button.classList.add("active");

    button.addEventListener("click", () => {
      $("educationHub")?.classList.add("hidden");
      state.activeId = chat.id;
      renderHistory();
      renderMessages();
      showWelcome();
      closeSidebar();
      closeMoreMenu();
    });

    const deleteButton = document.createElement("button");
    deleteButton.type = "button";
    deleteButton.className = "delete-chat-btn";
    deleteButton.textContent = "🗑️";
    deleteButton.title = "बातचीत हटाएँ";

    deleteButton.addEventListener("click", event => {
      event.stopPropagation();
      deleteChatById(chat.id);
    });

    row.append(button, deleteButton);
    list.appendChild(row);
  }
}

function deleteChatById(chatId) {
  if (!window.confirm("क्या यह बातचीत हटानी है?")) return;

  state.chats = state.chats.filter(chat => chat.id !== chatId);

  if (state.activeId === chatId) state.activeId = null;

  if (!state.chats.length) {
    const chat = {
      id: makeId(),
      title: "नई बातचीत",
      messages: [],
      pinned: false,
      createdAt: Date.now(),
      updatedAt: Date.now()
    };
    state.chats.push(chat);
    state.activeId = chat.id;
  } else if (!activeChat()) {
    state.activeId = state.chats[0].id;
  }

  saveChats();
  renderHistory();
  renderMessages();
  showWelcome();
}

function deleteCurrentChat() {
  const chat = activeChat();
  if (chat) deleteChatById(chat.id);
}

/* ========================================
   WELCOME AND MESSAGES
======================================== */

function showWelcome() {
  const chat = activeChat();
  const hasMessages = Boolean(chat && chat.messages.length);

  if ($("welcome")) $("welcome").hidden = hasMessages;
  if ($("messages")) $("messages").hidden = !hasMessages;
}

function renderQuizCard(message) {
  const quiz = message.quiz;
  if (!quiz || !Array.isArray(quiz.questions)) return null;
  const card = document.createElement("section");
  card.className = "quiz-card";
  const heading = document.createElement("h3");
  heading.textContent = quiz.title || "सारथी अभ्यास टेस्ट";
  card.appendChild(heading);
  const chosen = Array.isArray(quiz.selected) ? quiz.selected : [];
  quiz.questions.forEach((item, index) => {
    const block = document.createElement("fieldset");
    block.className = "quiz-question";
    const legend = document.createElement("legend");
    legend.textContent = (index + 1) + ". " + item.question;
    block.appendChild(legend);
    (item.options || []).forEach((option, optionIndex) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "quiz-option";
      button.textContent = String.fromCharCode(65 + optionIndex) + ". " + option;
      button.disabled = Boolean(quiz.submitted);
      if (chosen[index] === optionIndex) button.classList.add("selected");
      button.addEventListener("click", () => {
        quiz.selected = Array.isArray(quiz.selected) ? quiz.selected : [];
        quiz.selected[index] = optionIndex;
        saveChats();
        renderMessages();
      });
      block.appendChild(button);
    });
    if (quiz.submitted) {
      const feedback = document.createElement("p");
      const correct = Number(item.answer) === Number(chosen[index]);
      feedback.className = "quiz-feedback " + (correct ? "correct" : "incorrect");
      feedback.textContent = (correct ? "सही उत्तर। " : "सही उत्तर: " + String.fromCharCode(65 + Number(item.answer)) + ". ") + (item.explanation || "");
      block.appendChild(feedback);
    }
    card.appendChild(block);
  });
  const footer = document.createElement("div");
  footer.className = "quiz-footer";
  if (quiz.submitted) {
    const score = document.createElement("strong");
    score.textContent = "आपका परिणाम: " + quiz.score + " / " + quiz.questions.length;
    footer.appendChild(score);
  } else {
    const submit = document.createElement("button");
    submit.type = "button";
    submit.className = "quiz-submit";
    submit.textContent = "टेस्ट जमा करें";
    submit.disabled = quiz.questions.some((_, i) => !Number.isInteger(chosen[i]));
    submit.addEventListener("click", () => {
      quiz.score = quiz.questions.reduce((total, item, i) => total + (Number(item.answer) === Number(chosen[i]) ? 1 : 0), 0);
      quiz.submitted = true;
      saveChats();
      renderMessages();
    });
    footer.appendChild(submit);
  }
  card.appendChild(footer);
  return card;
}

function parseSarathiQuiz(raw) {
  const text = String(raw || "").replace(/^\s*\x60{3}(?:json)?\s*/i, "").replace(/\s*\x60{3}\s*$/, "");
  const start = text.indexOf("{");
  const end = text.lastIndexOf("}");
  if (start < 0 || end <= start) return null;
  try {
    const data = JSON.parse(text.slice(start, end + 1));
    if (!Array.isArray(data.questions) || data.questions.length < 3 || data.questions.length > 20) return null;
    const questions = data.questions.map(q => ({
      question: typeof q?.question === "string" ? q.question.trim() : "",
      options: Array.isArray(q?.options) ? q.options.slice(0, 4).map(option =>
        typeof option === "string" ? option.trim() : ""
      ) : [],
      answer: q?.answer,
      explanation: typeof q?.explanation === "string" ? q.explanation.trim() : ""
    }));
    if (questions.some(q =>
      !q.question ||
      q.options.length !== 4 ||
      q.options.some(option => !option) ||
      !Number.isInteger(q.answer) ||
      q.answer < 0 ||
      q.answer > 3
    )) return null;
    return { title: String(data.title || "अभ्यास टेस्ट"), questions, selected: [], submitted: false, score: null };
  } catch { return null; }
}

function formatNewsSourceDate(value) {
  if (!value) return "प्रकाशन समय उपलब्ध नहीं";
  const date = new Date(value);
  if (!Number.isFinite(date.getTime())) return "प्रकाशन समय उपलब्ध नहीं";
  return new Intl.DateTimeFormat("hi-IN", {
    timeZone: "Asia/Kolkata",
    dateStyle: "medium",
    timeStyle: "short",
    hour12: true
  }).format(date) + " IST";
}

function renderMessages() {
  const container = $("messages");
  if (!container) return;

  container.replaceChildren();

  const chat = activeChat();
  if (!chat) {
    showWelcome();
    return;
  }

  for (const message of chat.messages) {
    const wrapper = document.createElement("article");
    wrapper.className = "message " +
      (message.role === "user" ? "user-message" : "assistant-message");

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = message.role === "user" ? "🙂" : "🦚";

    const content = document.createElement("div");
    content.className = "message-content";

    const label = document.createElement("div");
    label.className = "message-label";
    label.textContent = message.role === "user" ? "आप" : getSettings().assistantName;

    const body = document.createElement("div");
    body.className = "message-body";
    body.innerHTML = formatText(message.content || "");
    if (message.role !== "user" && Array.isArray(message.sources) && message.sources.length) {
      const sourceBox = document.createElement("section");
      sourceBox.className = "message-sources";
      sourceBox.style.cssText = "margin-top:14px;padding-top:10px;border-top:1px solid var(--border,#ddd)";
      const sourceHeading = document.createElement("strong");
      sourceHeading.textContent = /खूनी रविवार|bloody sunday/i.test(message.content || "")
        ? "ऐतिहासिक संदर्भ और स्रोत"
        : "खोज में मिले स्रोत";
      sourceBox.appendChild(sourceHeading);
      const sourceList = document.createElement("ol");
      sourceList.style.cssText = "margin:6px 0 0;padding-left:22px";
      for (const source of message.sources) {
        try {
          const safeUrl = safeSourceUrl(source.url);
          if (!safeUrl) continue;
          const url = new URL(safeUrl);
          const item = document.createElement("li");
          const link = document.createElement("a");
          link.href = url.href;
          link.target = "_self";
          link.rel = "noopener noreferrer";
          link.textContent = String(source.title || source.publisher || url.hostname).slice(0, 240);
          link.style.cssText = "display:block;font-weight:600;line-height:1.45;overflow-wrap:anywhere";
          item.appendChild(link);
          const meta = document.createElement("small");
          const unverifiedNewsTranslation = /हिंदी अनुवाद और सार का सत्यापन पूरा नहीं हुआ|हिंदी शीर्षक\/सार का सत्यापन पूरा नहीं हुआ/i.test(message.content || "");
          meta.textContent = [
            source.publisher || url.hostname,
            "प्रकाशित: " + formatNewsSourceDate(source.publishedAt),
            "अपडेट: " + (source.updatedAt ? formatNewsSourceDate(source.updatedAt) : "अलग अपडेट समय उपलब्ध नहीं")
          ].filter(Boolean).join(" · ");
          meta.style.cssText = "display:block;margin:2px 0 7px;color:var(--muted,#777);line-height:1.4";
          if (meta.textContent) item.appendChild(meta);
          if (unverifiedNewsTranslation) {
            const translationStatus = document.createElement("small");
            translationStatus.textContent = "हिंदी अनुवाद: सत्यापन पूरा नहीं हुआ — उपलब्ध नहीं";
            translationStatus.style.cssText = "display:block;margin:0 0 7px;color:var(--muted,#777);line-height:1.4";
            item.appendChild(translationStatus);
          }
          const secondaryReports = Array.isArray(source.corroboratingSources) ? source.corroboratingSources : [];
          if (secondaryReports.length) {
            const secondaryList = document.createElement("ul");
            secondaryList.style.cssText = "margin:4px 0 4px 14px;padding-left:14px";
            for (const secondary of secondaryReports) {
              const secondaryUrl = safeSourceUrl(secondary.url);
              if (!secondaryUrl) continue;
              const secondaryItem = document.createElement("li");
              const secondaryLink = document.createElement("a");
              secondaryLink.href = secondaryUrl;
              secondaryLink.target = "_self";
              secondaryLink.rel = "noopener noreferrer";
              secondaryLink.textContent = String(secondary.title || secondary.publisher || "दूसरी रिपोर्ट").slice(0, 240);
              secondaryLink.style.cssText = "display:block;line-height:1.4;overflow-wrap:anywhere";
              secondaryItem.appendChild(secondaryLink);
              const secondaryMeta = document.createElement("small");
              secondaryMeta.textContent = [
                secondary.publisher || new URL(secondaryUrl).hostname,
                "प्रकाशित: " + formatNewsSourceDate(secondary.publishedAt),
                "अपडेट: " + (secondary.updatedAt ? formatNewsSourceDate(secondary.updatedAt) : "अलग अपडेट समय उपलब्ध नहीं")
              ].filter(Boolean).join(" · ");
              secondaryMeta.style.cssText = "display:block;margin:2px 0 5px;color:var(--muted,#777);line-height:1.4";
              if (secondaryMeta.textContent) secondaryItem.appendChild(secondaryMeta);
              secondaryList.appendChild(secondaryItem);
            }
            if (secondaryList.children.length) {
              const secondaryLabel = document.createElement("small");
              secondaryLabel.textContent = "इसी खबर पर दूसरी रिपोर्ट (घटना-मिलान; स्वतंत्र संपादकीय पुष्टि अलग से प्रमाणित नहीं):";
              secondaryLabel.style.cssText = "display:block;margin-top:5px;color:var(--muted,#777)";
              item.append(secondaryLabel, secondaryList);
            }
          }
          if (!item.querySelector("ul")) {
            const noIndependentSource = document.createElement("small");
            noIndependentSource.textContent = "स्वतंत्र दूसरा स्रोत उपलब्ध नहीं — इस खबर की दो-स्रोत पुष्टि नहीं हुई।";
            noIndependentSource.style.cssText = "display:block;margin:2px 0 7px;color:var(--muted,#777);line-height:1.4;font-weight:600";
            item.appendChild(noIndependentSource);
          }
          item.style.cssText = "margin:8px 0;";
          sourceList.appendChild(item);
        } catch {}
      }
      if (sourceList.children.length) {
        sourceBox.appendChild(sourceList);
        body.appendChild(sourceBox);
      }
    }
    if (message.imageUrl) {
      const imageWrap = document.createElement("div");
      imageWrap.style.cssText = "position:relative;display:inline-block;max-width:100%;margin-top:10px";
      const image = document.createElement("img");
      image.src = message.imageUrl;
      image.alt = "सारथी द्वारा बनाई गई तस्वीर";
      image.loading = "lazy";
      image.style.cssText = "display:block;max-width:100%;height:auto;border-radius:12px";
      const downloadButton = document.createElement("button");
      downloadButton.type = "button";
      downloadButton.className = "image-download-btn";
      downloadButton.textContent = "⬇";
      downloadButton.title = "फोटो डाउनलोड करें";
      downloadButton.setAttribute("aria-label", "फोटो डाउनलोड करें");
      downloadButton.style.cssText = "position:absolute;right:9px;bottom:9px;width:36px;height:36px;border:0;border-radius:50%;background:rgba(20,20,20,.78);color:#fff;font-size:21px;cursor:pointer;display:grid;place-items:center";
      downloadButton.addEventListener("click", async () => {
        downloadButton.disabled = true;
        try {
          await downloadSarathiImage(message.imageUrl, true);
          setStatus("फोटो डाउनलोड हो गई।");
        } catch (error) {
          setStatus("फोटो डाउनलोड नहीं हो सकी। फोटो पर देर तक दबाकर सेव करने की कोशिश करें।");
        } finally {
          downloadButton.disabled = false;
        }
      });
      imageWrap.append(image, downloadButton);
      body.append(imageWrap);
    }

    content.append(label, body);
    const quizCard = renderQuizCard(message);
    if (quizCard) content.appendChild(quizCard);

    if (message.role !== "user") {
      const speakButton = document.createElement("button");
      speakButton.type = "button";
      speakButton.className = "speak-btn";
      speakButton.textContent = "🔊 जवाब सुनें";
      speakButton.setAttribute("aria-label", "जवाब को फ़ोन पर सुनें");
      speakButton.setAttribute("aria-pressed", "false");
      speakButton.addEventListener("click", () => {
        if (activeReplySpeakButton === speakButton) {
          stopReplySpeech();
          setStatus("जवाब पढ़ना बंद कर दिया गया है।");
          return;
        }
        if (!window.SarathiNative || typeof window.SarathiNative.speak !== "function") {
          setStatus("फ़ोन की स्थानीय आवाज़ सुविधा अभी उपलब्ध नहीं है।");
          return;
        }
        stopReplySpeech();
        activeReplySpeakButton = speakButton;
        speakButton.textContent = "⏹ आवाज़ बंद करें";
        speakButton.setAttribute("aria-label", "जवाब पढ़ना बंद करें");
        speakButton.setAttribute("aria-pressed", "true");
        window.SarathiNative.speak(String(message.content || ""));
        setStatus("जवाब पढ़ा जा रहा है। बंद करने के लिए यही बटन दबाएँ।");
      });
      content.appendChild(speakButton);
    }

    wrapper.append(avatar, content);
    container.appendChild(wrapper);
  }

  showWelcome();
  container.scrollTop = container.scrollHeight;
}

function hasInlineNewsArticleUrl(text) {
  // Worker digests use “मूल लेख का सीधा लिंक”; accept legacy labels too.
  // Only a real HTTPS destination counts, not an empty label or placeholder.
  return /(?:मूल लेख का सीधा लिंक|मूल समाचार लिंक|मूल लिंक|सीधा लिंक)\s*[:：]\s*(?:https:\/\/[^\s]+|\[[^\]]+\]\(https:\/\/[^)]+\))/i.test(String(text || ""));
}

function shouldShowSearchSources(data) {
  // Hide the extra panel only when the inline digest really contains article URLs.
  // If an inline link is blank or missing, keep the verified source cards visible.
  const replyText = String(data?.reply || "");
  // Accept both the legacy colon heading and the new two-line original/Hindi heading.
  const isInlineNewsList = /(?:^|\n)खबर\s*1(?:\s*\([^)]*\))?(?::|\n)/i.test(replyText) &&
    replyText.includes("प्रकाशक:") && replyText.includes("प्रकाशित:");
  const hasInlineArticleUrl = hasInlineNewsArticleUrl(replyText);
  const hasVerifiedSources = Array.isArray(data?.sources) &&
    data.sources.some(source => safeSourceUrl(source?.url) && String(source?.title || "").trim());
  const hasLegacySourceList = replyText.includes("खोज में मिले मूल शीर्षक:");
  // Explicitly curated source records (for deterministic historical answers) are
  // allowed without claiming that a live web search was performed.
  const sourcesAreExplicitlyProvided = data?.showSources === true;
  return Boolean(data && (data.searchAttempted === true || sourcesAreExplicitlyProvided) &&
    hasVerifiedSources && (!isInlineNewsList || !hasInlineArticleUrl || hasLegacySourceList));
}

function safeSourceUrl(value) {
  try {
    const url = new URL(String(value || ""));
    if (url.protocol !== "https:" || !url.hostname || url.username || url.password) return "";
    if (/(?:^|[\\/_-])(?:x{3,}|placeholder|replace[-_]?me|todo)(?:$|[\\/_.?-])/i.test(url.pathname + url.search)) return "";
    url.hash = "";
    return url.href;
  } catch {
    return "";
  }
}

function getStrictVerifiedNewsPairCount(diagnostics = {}) {
  // The final URL list is the strongest source when present. A zero in a
  // legacy/partially populated strict counter must not mask positive final
  // qualified-pair evidence emitted by the same Worker response.
  if (Array.isArray(diagnostics?.finalQualifiedPairUrls)) {
    return diagnostics.finalQualifiedPairUrls.length;
  }
  const strictCount = diagnostics?.strictVerifiedPrimaryArticles;
  const hasStrictCount = strictCount !== undefined && strictCount !== null &&
    Number.isFinite(Number(strictCount));
  const pairCount = diagnostics?.qualifiedPairs;
  const hasPairCount = pairCount !== undefined && pairCount !== null &&
    Number.isFinite(Number(pairCount));
  if (hasStrictCount && Number(strictCount) > 0) {
    return Math.floor(Number(strictCount));
  }
  if (hasPairCount && Number(pairCount) > 0) {
    return Math.floor(Number(pairCount));
  }
  if (hasStrictCount) return Math.max(0, Math.floor(Number(strictCount)));
  const primaryCount = diagnostics?.qualifiedPrimaryArticles;
  const hasPrimaryCount = primaryCount !== undefined && primaryCount !== null &&
    Number.isFinite(Number(primaryCount));
  return hasPrimaryCount ? Math.max(0, Math.floor(Number(primaryCount))) : 0;
}

function sanitizeSourceRecords(sources, limit = 8) {
  if (!Array.isArray(sources)) return [];
  const seen = new Set();
  const accepted = [];
  for (const source of sources) {
    if (!source || typeof source !== "object") continue;
    const url = safeSourceUrl(source.url);
    const title = typeof source.title === "string" ? source.title.trim() : "";
    if (!url || !title || seen.has(url)) continue;
    seen.add(url);
    const parsed = new URL(url);
    const corroboratingSources = [];
    const secondarySeen = new Set([url]);
    for (const secondary of (Array.isArray(source.corroboratingSources) ? source.corroboratingSources : []).slice(0, 2)) {
      const secondaryUrl = safeSourceUrl(secondary?.url);
      const secondaryTitle = typeof secondary?.title === "string" ? secondary.title.trim() : "";
      if (!secondaryUrl || !secondaryTitle || secondarySeen.has(secondaryUrl)) continue;
      secondarySeen.add(secondaryUrl);
      const secondaryParsed = new URL(secondaryUrl);
      corroboratingSources.push({
        title: secondaryTitle.slice(0, 240),
        url: secondaryUrl,
        publisher: String(secondary.publisher || secondaryParsed.hostname).slice(0, 100),
        publishedAt: String(secondary.publishedAt || "").slice(0, 80),
        updatedAt: String(secondary.updatedAt || "").slice(0, 80)
      });
    }
    accepted.push({
      title: title.slice(0, 240),
      url,
      publisher: String(source.publisher || parsed.hostname).slice(0, 100),
      publishedAt: String(source.publishedAt || "").slice(0, 80),
      updatedAt: String(source.updatedAt || "").slice(0, 80),
      corroboratingSources
    });
    if (accepted.length >= Math.max(1, Math.min(8, Number(limit) || 8))) break;
  }
  return accepted;
}


function buildStrictVerifiedNewsDisplay(sources) {
  // In strict mode the Worker returns only final primary stories with at least
  // one page-read, event-matched independent publisher in corroboratingSources.
  // Use that publishable list as the display source of truth, not model prose or
  // a potentially stale diagnostics counter.
  const verifiedSources = sanitizeSourceRecords(sources, 5)
    .filter(source => source.corroboratingSources.length > 0);
  if (!verifiedSources.length) {
    return {
      sources: [],
      reply: "आपकी शर्त के अनुसार दो स्वतंत्र मूल लेखों से पुष्टि योग्य कोई खबर अंतिम सूची में उपलब्ध नहीं हुई। इसलिए कोई अपुष्ट खबर नहीं दिखाई गई।"
    };
  }
  const details = verifiedSources.map((source, index) => {
    const corroborators = source.corroboratingSources.map((item, itemIndex) =>
      "  " + (itemIndex + 1) + ". " + item.title + " — " + item.publisher
    ).join("\n");
    return (index + 1) + ". " + source.title +
      "\nमुख्य प्रकाशक: " + source.publisher +
      "\nस्वतंत्र पुष्टि करने वाले मूल लेख:\n" + corroborators;
  });
  return {
    sources: verifiedSources,
    reply: "अंतिम सत्यापन में " + verifiedSources.length +
      " खबर की कम-से-कम एक अलग समाचार संस्थान के पढ़े गए मूल लेख से पुष्टि हुई। नीचे केवल वही खबरें हैं जिनके मुख्य और दूसरे मूल लेख Worker की अंतिम जाँच में योग्य पाए गए।\n\n" +
      details.join("\n\n")
  };
}

function shouldShowSearchWarning(data) {
  return Boolean(data && data.searchAttempted === true && data.searchWarning &&
    (data.searchUnavailable === true || data.providerBusy === true ||
      !Array.isArray(data.sources) || data.sources.length === 0));
}

function addMessage(role, content, imageUrl, sources) {
  let chat = activeChat();
  if (!chat) chat = createChat();

  chat.messages.push({
    id: makeId(),
    role,
    content: String(content || ""),
    ...(imageUrl ? { imageUrl: String(imageUrl) } : {}),
    ...(Array.isArray(sources) && sources.length ? { sources: sanitizeSourceRecords(sources) } : {}),
    createdAt: Date.now()
  });

  chat.updatedAt = Date.now();

  if (chat.title === "नई बातचीत" && role === "user") {
    chat.title = String(content || "नई बातचीत").trim().slice(0, 35) || "नई बातचीत";
  }

  saveChats();
  renderHistory();
  renderMessages();
}

function setBusy(busy) {
  state.busy = busy;

  const button = $("sendBtn");
  const input = $("messageInput");

  if (button) {
    button.disabled = busy;
    button.textContent = busy ? "…" : "➤";
  }

  if (input) input.disabled = busy;
}

function isSimpleGreeting(prompt) {
  const normalized = String(prompt || "")
    .toLocaleLowerCase("hi-IN")
    .replace(/[!！?？.,،؛:;।॥🙏😊🙂🦚👋]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  if (!normalized || normalized.length > 70) return false;
  const words = normalized.split(" ");
  const allowed = new Set([
    "नमस्ते", "नमस्कार", "हेलो", "हैलो", "हाय", "सारथी",
    "राम", "प्रणाम", "सुप्रभात", "शुभ", "सुबह", "शाम",
    "hi", "hello", "hey", "good", "morning", "evening"
  ]);
  return words.length <= 6 && words.every(word => allowed.has(word));
}

function filterSourcesForPrompt(prompt, sources) {
  const q = String(prompt || "").toLocaleLowerCase("hi-IN");
  const items = Array.isArray(sources) ? sources : [];
  let pattern = null;

  if (/(सोने|सोना|gold|bullion|22\s*k|24\s*k)/i.test(q)) {
    pattern = /(gold|सोना|सोने|bullion|22\s*k|24\s*k|gold[- ]?(rate|price)|precious[- ]?metal)/i;
  }
  if (/(चांदी|चाँदी|silver)/i.test(q)) {
    const silverPattern = /(silver|चांदी|चाँदी|bullion|precious[- ]?metal)/i;
    if (pattern) {
      const goldPattern = pattern;
      pattern = { test: value => goldPattern.test(value) || silverPattern.test(value) };
    } else {
      pattern = silverPattern;
    }
  }
  if (/(मौसम|weather|तापमान|temperature)/i.test(q)) {
    pattern = /(weather|मौसम|temperature|forecast|तापमान)/i;
  } else if (/(ट्रेन|रेल|train|railway|पीएनआर|pnr)/i.test(q)) {
    pattern = /(train|railway|रेल|ट्रेन|pnr|indianrail)/i;
  }

  if (!pattern) return items;
  return items.filter(source => pattern.test(
    `${source.title || ""} ${source.url || ""} ${source.snippet || ""}`
  ));
}

async function downloadSarathiImage(imageUrl, edited) {
  const response = await fetch(imageUrl);
  if (!response.ok) throw new Error("फोटो डाउनलोड नहीं हो सकी।");
  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = edited ? "sarathi-edited-photo.png" : "sarathi-created-photo.png";
  link.style.display = "none";
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(objectUrl), 60000);
}

function buildBoundedChatMessages(messages, maxTotalChars = 16000) {
  const valid = (Array.isArray(messages) ? messages : [])
    .filter(item => item && ["user", "assistant"].includes(item.role) && typeof item.content === "string")
    .slice(-8);
  const latestUserIndex = valid.map(item => item.role).lastIndexOf("user");
  if (latestUserIndex < 0) return [];

  // Never truncate the newest user message: numbered multi-question prompts must
  // arrive at the Worker from their first character through their last character.
  const latest = valid[latestUserIndex].content.trim();
  if (latest.length > 12000) {
    throw new Error("एक संदेश अधिकतम 12,000 अक्षरों का हो सकता है। कृपया इसे दो भागों में भेजें।");
  }

  const history = valid.slice(0, latestUserIndex);
  const kept = [];
  let remaining = Math.max(0, maxTotalChars - latest.length);
  for (let i = history.length - 1; i >= 0 && remaining > 0; i--) {
    const item = history[i];
    // Preserve the start of earlier turns so the original questions/context survive.
    const content = item.content.trim().slice(0, Math.min(1800, remaining));
    if (!content) continue;
    kept.unshift({ role: item.role, content });
    remaining -= content.length;
  }
  kept.push({ role: "user", content: latest });
  return kept;
}

function buildChatRequestPayload(prompt, webSearch) {
  const fullPrompt = String(prompt || "");
  if (fullPrompt.length > 12000) {
    throw new Error("एक संदेश अधिकतम 12,000 अक्षरों का हो सकता है। कृपया इसे दो भागों में भेजें।");
  }
  return {
    message: fullPrompt,
    messages: buildBoundedChatMessages(activeChat()?.messages || []),
    webSearch: Boolean(webSearch)
  };
}

async function postChatWithRetry(url, token, payload) {
  let lastError = null;
  for (let attempt = 0; attempt < 2; attempt++) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 85000);
    try {
      const response = await fetch(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": "Bearer " + token
        },
        body: JSON.stringify(payload),
        signal: controller.signal
      });
      if (![502, 503, 504].includes(response.status) || attempt === 1) return response;
      lastError = new Error("सर्वर अस्थायी रूप से व्यस्त है।");
    } catch (error) {
      lastError = error?.name === "AbortError"
        ? new Error("सर्वर से जवाब आने में समय अधिक लगा।")
        : error;
      if (lastError && typeof lastError === "object") {
        // Safe diagnostics only: endpoint and attempt count; never log tokens or chat text.
        lastError.sarathiEndpoint = new URL(url).origin + new URL(url).pathname;
        lastError.sarathiAttempt = attempt + 1;
      }
      // Do not replay a full news verification after it already timed out.
      // A retry of the same slow pipeline doubles load without improving evidence.
      if (attempt === 1 || error?.name === "AbortError") throw lastError;
    } finally {
      clearTimeout(timeout);
    }
    await new Promise(resolve => setTimeout(resolve, 900));
  }
  throw lastError || new Error("सर्वर से संपर्क नहीं हो सका।");
}

function hasRecentNewsSearchContext(prompt) {
  const q = String(prompt || "").toLocaleLowerCase("hi-IN").trim();
  const isNewsFollowUp = /(?:खबर|समाचार|news|headlines?).{0,35}(?:क्यों|कहाँ|कहां|बताओ|बताइए|दिखाओ|नहीं|और|अपडेट|विस्तार)|(?:क्यों|और|तो).{0,30}(?:खबर|समाचार|news)|(?:उन्हें|इन्हें|उसकी|उनकी).{0,20}(?:खबर|समाचार|news)/i.test(q);
  if (!isNewsFollowUp) return false;

  // Carry forward a recent explicit news-search request in this same chat.
  // This prevents follow-up questions from silently switching back to offline chat.
  const recent = (activeChat()?.messages || []).slice(-10);
  return recent.some(item =>
    item?.role === "user" &&
    /(?:खबर|समाचार|news|headlines?)/i.test(String(item.content || "")) &&
    (explicitlyRequestsWebSearch(item.content) ||
      /(?:आज|ताज़ा|ताजा|लेटेस्ट|latest|breaking|खोज|सर्च|ढूँढ|ढूंढ|search)/i.test(String(item.content || "")))
  );
}

function explicitlyRequestsWebSearch(prompt) {
  const q = String(prompt || "").toLocaleLowerCase("hi-IN").trim();
  return /(?:इंटरनेट|वेब|online)\s*(?:पर\s*)?(?:खोज(?:ो|ें|ना)?|सर्च(?:ो| करें| करना)?|search(?:\s+for)?|ढूँढ(?:ो|ें)?|देख(?:ो|ें)?)/i.test(q)
    || /(?:google|गूगल)\s*(?:पर\s*)?(?:खोज(?:ो|ें)?|सर्च(?:ो| करें)?|करो|करें)/i.test(q)
    || /(?:search|खोज|सर्च|ढूँढो|ढूंढो)\s+(?:the\s+)?(?:internet|web|online|इंटरनेट|वेब)/i.test(q)
    || /(?:ताज़ा|ताजा|आज की|लेटेस्ट|latest|current|breaking)\s*(?:खबरें?|समाचार|news|updates?)/i.test(q)
    || /^(?:इंटरनेट|वेब|गूगल|google)\s*(?:खोजो|सर्च करो|पर खोजो|पर सर्च करो)$/i.test(q);
}

function stripSarathiWakePrefix(prompt) {
  return String(prompt || "")
    .toLocaleLowerCase("hi-IN")
    .replace(/^(?:(?:हेलो|हैलो|hello|hi|नमस्ते|हे)\s+)?(?:(?:सारथी|सरथी|सर\s*जी|सरजी|सारथी\s+जी)\s+)+/i, "")
    .trim();
}

function detectNewChatCommand(prompt) {
  const value = stripSarathiWakePrefix(prompt)
    .replace(/[।.!?]+$/g, "")
    .replace(/\s+/g, " ")
    .trim();

  return /^(?:(?:कृपया|प्लीज)\s*)?(?:(?:एक\s+)?(?:नई|न्यू)\s+(?:चैट|चैटिंग|बातचीत)(?:\s+(?:को|खोलने के लिए))?\s*(?:खोलो|खोल दो|ओपन करो|ओपन|वन करो|बना दो|बनाओ|शुरू करो|स्टार्ट करो|start|open|new chat)|(?:नई|न्यू)\s+(?:बातचीत|चैट)\s*(?:शुरू|आरंभ)\s*(?:करो|करें)|new\s+chat|(?:start|open)\s+(?:a\s+)?new\s+(?:chat|conversation))$/i.test(value);
}


function formatCourtSearchDiagnosticsForChat(diagnostics) {
  const run = diagnostics?.currentRun;
  if (!run) return "";
  const yesNo = value => value === true ? "हाँ" : value === false ? "नहीं" : "अज्ञात";
  const time = value => {
    if (!value || !Number.isFinite(Date.parse(value))) return "उपलब्ध नहीं";
    return new Date(value).toLocaleString("hi-IN", {
      timeZone: "Asia/Kolkata", dateStyle: "medium", timeStyle: "short"
    }) + " IST";
  };
  const official = run.officialSearch || {};
  const news = run.newsSearch || {};
  const lines = [
    "🔎 तकनीकी जाँच — इस बार की नई अदालत-खोज",
    diagnostics.previousRunNote || "पिछली खोज का लॉग उपलब्ध नहीं है।",
    "खोज शुरू: " + time(run.startedAt),
    "खोज समाप्त: " + time(run.finishedAt),
    "",
    "आधिकारिक अदालत वेबसाइट खोज:",
    "• खोज का प्रयास: " + yesNo(official.attempted),
    "• सेवा: " + (official.provider || "अज्ञात"),
    "• HTTP स्थिति: " + (official.httpStatus ?? "उपलब्ध नहीं"),
    "• त्रुटि कोड: " + (official.errorCode || "नहीं"),
    "• कुल परिणाम: " + (official.rawResultCount ?? "अज्ञात"),
    "• आधिकारिक डोमेन के रिकॉर्ड: " + (official.officialDomainRecordCount ?? "अज्ञात"),
    "• जाँचे गए रिकॉर्ड: " + (official.recordsInspected ?? "अज्ञात"),
    "• चेतावनी: " + (official.warning || "नहीं"),
    "",
    "समाचार खोज:",
    "• खोज का प्रयास: " + yesNo(news.attempted),
    "• HTTP स्थिति: " + (news.httpStatus ?? "उपलब्ध नहीं"),
    "• कुल परिणाम: " + (news.rawResultCount ?? "अज्ञात"),
    "• जाँच के योग्य समाचार: " + (news.relevantCandidateCount ?? "अज्ञात"),
    "• चेतावनी: " + (news.warning || "नहीं"),
    "",
    "आधिकारिक डोमेन जिनके लिए खोज अनुरोध भेजा गया:",
    Array.isArray(official.domainsSubmitted) && official.domainsSubmitted.length
      ? official.domainsSubmitted.join(", ")
      : "कोई डोमेन सूची उपलब्ध नहीं।"
  ];
  const candidates = Array.isArray(run.candidateChecks) ? run.candidateChecks : [];
  lines.push("", "संभावित समाचार और रिकॉर्ड-मिलान:");
  if (!candidates.length) lines.push("• कोई योग्य समाचार उम्मीदवार नहीं मिला; इसलिए केस-मिलान नहीं किया गया।");
  candidates.forEach((candidate, index) => {
    lines.push(
      "",
      "समाचार उम्मीदवार " + (index + 1) + ": " + (candidate.newsTitle || "शीर्षक उपलब्ध नहीं"),
      "• मूल समाचार लिंक: " + (candidate.newsUrl || "उपलब्ध नहीं"),
      "• समाचार प्रकाशन समय: " + time(candidate.newsPublishedAt),
      "• पहचाने गए केस नंबर: " + ((candidate.caseNumbers || []).join(", ") || "नहीं मिले"),
      "• पहचाने गए पक्षकार: " + ((candidate.partyNames || []).join(", ") || "शीर्षक से नहीं निकले"),
      "• आधिकारिक रिकॉर्ड मिलान: " + (candidate.matchedOfficialRecord ? "मिला — " + candidate.matchedOfficialRecord.title + " (" + candidate.matchedOfficialRecord.url + ")" : "नहीं मिला"),
      "• अस्वीकृति कारण: " + ((candidate.rejectionReasons || []).map(item => item.reason + " (" + item.recordsAffected + ")").join("; ") || "तुलना योग्य रिकॉर्ड उपलब्ध नहीं")
    );
    (candidate.recordComparisons || []).slice(0, 5).forEach((record, recordIndex) => {
      lines.push("  रिकॉर्ड तुलना " + (recordIndex + 1) + ": " + (record.title || "शीर्षक उपलब्ध नहीं") +
        " | " + (record.url || "लिंक उपलब्ध नहीं") +
        " | केस: " + ((record.caseNumbers || []).join(", ") || "नहीं मिला") +
        " | पक्षकार: " + ((record.partyNames || []).join(", ") || "नहीं निकले") +
        " | परिणाम: " + (record.matched ? "मेल" : "मेल नहीं") +
        " | कारण: " + ((record.rejectionReasons || []).join("; ") || "लागू नहीं"));
    });
  });
  const records = Array.isArray(official.recordCandidates) ? official.recordCandidates : [];
  lines.push("", "आधिकारिक पोर्टल से लौटे रिकॉर्ड (अधिकतम 30):");
  if (!records.length) lines.push("• कोई आधिकारिक रिकॉर्ड परिणाम नहीं लौटा।");
  records.slice(0, 15).forEach((record, index) => {
    lines.push((index + 1) + ". " + (record.title || "शीर्षक उपलब्ध नहीं") + " — " + (record.url || "लिंक उपलब्ध नहीं") +
      (record.indexedDate ? " | सर्च परिणाम की तारीख: " + time(record.indexedDate) + " (यह आदेश की तारीख होना जरूरी नहीं)" : ""));
  });
  lines.push("", "सुरक्षा नियम: आधिकारिक रिकॉर्ड का आवश्यक केस/विषय/पक्षकार मिलान न होने पर खबर प्रकाशित नहीं की जाएगी।");
  return lines.join("\n");
}

/* ========================================
   SEND MESSAGE
======================================== */

async function sendMessage(text) {
  let prompt = String(
    text !== undefined ? text : ($("messageInput")?.value || "")
  ).trim();

  const quietCommand = /^(?:(?:अच्छा|ठीक)\s+है\s+सारथी|(?:ठीक|अच्छा)\s+है\s+बाय(?:\s+सारथी)?|ओके\s+सारथी|okay\s+sarathi|ok\s+sarathi|बस\s+सारथी|धन्यवाद\s+सारथी|बाय(?:\s+सारथी)?|bye(?:\s+sarathi)?|अलविदा(?:\s+सारथी)?)$/i.test(prompt);
  if (quietCommand) {
    state.voiceReplyPending = false;
    state.voiceStopRequested = true;
    if (window.SarathiNative && typeof window.SarathiNative.stopSpeaking === "function") {
      window.SarathiNative.stopSpeaking();
    }
    // Use the actual voice controller so Android receives endVoiceConversation
    // and browser recognition is stopped as well.
    if (window.SarathiVoice?.isActive?.()) window.SarathiVoice.stop();
    else window.SarathiNative?.endVoiceConversation?.();
    if (window.speechSynthesis) window.speechSynthesis.cancel();
    setStatus("ठीक है। बातचीत समाप्त। दोबारा शुरू करने के लिए माइक बटन दबाएँ। माइक्रोफोन बंद होने पर सारथी आपकी आवाज़ नहीं सुनता।");
    const input = $("messageInput");
    if (input) { input.value = ""; input.style.height = ""; }
    return;
  }

  if ((!prompt && !state.attachments.length) || state.busy) return;

  if (prompt && !state.attachments.length && detectNewChatCommand(prompt)) {
    const input = $("messageInput");
    if (input) { input.value = ""; input.style.height = ""; }
    createChat();
    closeSidebar();
    closeMoreMenu();
    setStatus("नई चैट खोल दी गई है।");
    const shouldSpeakConfirmation = state.voiceReplyPending || Boolean(window.SarathiVoice?.isActive?.());
    state.voiceReplyPending = false;
    if (shouldSpeakConfirmation) {
      const confirmation = "नई चैट खोल दी गई है। अब आप नया सवाल पूछ सकते हैं।";
      if (window.SarathiNative?.speak) window.SarathiNative.speak(confirmation);
      else window.SarathiVoice?.speak?.(confirmation);
    }
    return;
  }

  if (!prompt && state.attachments.length) prompt = "कृपया संलग्न फाइल/फोटो की सामग्री पढ़कर समझाओ और मेरे सवालों में मदद करो।";
  const shouldSpeakReply = state.voiceReplyPending || Boolean(window.SarathiVoice?.isActive?.());
  if (shouldSpeakReply) window.SarathiVoice?.pause?.();
  state.voiceReplyPending = false;
  // Every early media/file return must either speak its result or resume listening.
  const finishVoiceTurn = message => {
    if (!shouldSpeakReply) return;
    if (message) window.SarathiVoice?.speak?.(message);
    else window.SarathiVoice?.resumeAfterSpeech?.();
  };

  const workerUrl = getWorkerUrl();

  if (!workerUrl) {
    const message = "सारथी की सेटिंग में Worker URL उपलब्ध नहीं है। सेटिंग खोलकर सही पता भरें।";
    setStatus("सेटिंग्स में Worker URL भरें।");
    openSettings();
    finishVoiceTurn(message);
    return;
  }

  // Photo generation/editing is intentionally unavailable in zero-cost mode.
  // Photo attachments are used only for local Hindi/English OCR below.
  const asksForImageCreation = /(?:फोटो|तस्वीर|चित्र|इमेज).{0,35}(?:बनाओ|बना दो|तैयार करो|जनरेट|एडिट|बदल दो)|(?:बनाओ|बना दो|जनरेट|एडिट|बदल दो).{0,25}(?:फोटो|तस्वीर|चित्र|इमेज)/i.test(prompt);
  if (asksForImageCreation) {
    const message = "सारथी में AI फोटो बनाना या एडिट करना अभी उपलब्ध नहीं है। आप + से फोटो जोड़कर उसका हिंदी/अंग्रेज़ी पाठ OCR से पढ़वा सकते हैं। फोटो का मूल डेटा सर्वर पर नहीं भेजा जाएगा; पढ़ा गया पाठ भेजने से पहले अनुमति पूछी जाएगी।";
    addMessage("user", prompt);
    addMessage("assistant", message);
    setStatus("AI फोटो बनाना/एडिट करना बंद है; फोटो OCR उपलब्ध है।");
    finishVoiceTurn(message);
    return;
  }

  const input = $("messageInput");

  if (input) {
    input.value = "";
    input.style.height = "";
  }

  let attachmentContext = "";
  if (state.attachments.length) {
    if (!window.confirm("चुनी गई फाइलों से निकाला गया पाठ इंटरनेट के जरिए AI सेवा को भेजा जाएगा। क्या भेजना है?")) {
      finishVoiceTurn();
      return;
    }
    setBusy(true);
    try {
      attachmentContext = await extractAttachmentsText(state.attachments);
      if (!attachmentContext.trim()) throw new Error("फाइलों से कोई पढ़ने योग्य पाठ नहीं मिला।");
      const combinedPrompt = prompt + "\n\nसंलग्न सामग्री:\n" + attachmentContext;
      prompt = combinedPrompt.length > 11500
        ? combinedPrompt.slice(0, 11350) + "\n[सूचना: अनुरोध की कुल लंबाई सीमा के कारण कुछ सामग्री शामिल नहीं हुई।]"
        : combinedPrompt;
      state.attachments = [];
      renderAttachmentPreview();
    } catch (error) {
      setBusy(false);
      const fileError = "फाइल नहीं पढ़ी जा सकी: " + (error?.message || "अज्ञात त्रुटि");
      setStatus(fileError);
      finishVoiceTurn(fileError);
      return;
    }
    setBusy(false);
  }

  const needsCurrentInfo = /(आज|अभी|वर्तमान|ताज़ा|ताजा|लेटेस्ट|latest|current|today|now|भाव|कीमत|रेट|rate|price|मौसम|weather|तापमान|ट्रेन|रेल|train|pnr|समय सारणी|खबर|समाचार|news|सोने|सोना|gold|चांदी|चाँदी|silver|स्टॉक|शेयर बाजार|share market|exchange rate|डॉलर|रुपया|राष्ट्रपति|प्रधानमंत्री|मुख्यमंत्री|राज्यपाल|लोकसभा अध्यक्ष|सिलेबस|पाठ्यक्रम|परीक्षा तिथि|एडमिट कार्ड|प्रवेश पत्र|रिजल्ट|परिणाम|आवेदन|फॉर्म|फीस|पात्रता|नियम|official syllabus|exam date|admit card|result|eligibility|application form)/i.test(prompt);
  // The web toggle enables useful searches, but never search greetings, tiny follow-ups,
  // or stable basic facts such as India's capital.
  const isStableGeneralKnowledge = /(?:भारत|india).{0,18}(?:राजधानी|capital)|(?:राजधानी|capital).{0,18}(?:भारत|india)/i.test(prompt);
  const isTinyFollowUp = prompt.trim().length <= 8 && !needsCurrentInfo && !explicitlyRequestsWebSearch(prompt);
  // Only a standalone expression is local arithmetic; mixed prompts may also need web search.
  const isBasicArithmetic = /^\s*[0-9]+(?:[.][0-9]+)?(?:[ ]*[-+−×*÷/][ ]*[0-9]+(?:[.][0-9]+)?)+\s*$/.test(prompt);
  // Never search merely because the web toggle was left on.
  // Search only when the user explicitly asks for the internet, or a current fact is needed.
  const isBasicLearningQuestion = /(?:विज्ञान की उत्पत्ति|मानव शरीर|कंकाल|के बारे में (?:बताओ|जानकारी)|की जानकारी दो|क्या है|कौन थे|कौन थे\?|जीवन मंत्र|गांधी जी|गौतम बुद्ध|बुध ग्रह|समझाओ|परिभाषा|इतिहास बताओ)/i.test(prompt);
  // Search only when the user explicitly asks for it.
  // The Worker separately detects clearly time-sensitive requests (news, weather, live rates, train status).
  // A saved/left-on web toggle must never turn ordinary chat into an internet search.
  const useWebSearch = !isSimpleGreeting(prompt) && !isStableGeneralKnowledge &&
    !isTinyFollowUp && !isBasicArithmetic &&
    (explicitlyRequestsWebSearch(prompt) || hasRecentNewsSearchContext(prompt));

  addMessage("user", prompt);
  setBusy(true);
  setStatus(useWebSearch ? "सारथी इंटरनेट पर खोजकर जवाब तैयार कर रहा है…" : "सारथी जवाब तैयार कर रहा है…");

  let requestStage = "लॉगिन";
  try {
    let token = await getAuthToken(true);

    const chatPayload = buildChatRequestPayload(prompt, useWebSearch);
    requestStage = "चैट अनुरोध";
    let response = await postChatWithRetry(workerUrl + "/api/chat", token, chatPayload);

    let data;

    try {
      data = await response.json();
    } catch {
      throw new Error("सर्वर से सही जवाब नहीं मिला।");
    }

    if (response.status === 401 || response.status === 403) {
      sessionAuthToken = null;
      messageLoginGranted = false;
      token = await getAuthToken(true);

      response = await postChatWithRetry(workerUrl + "/api/chat", token, chatPayload);

      data = await response.json();
    }

    if (!response.ok) {
      const serverError = new Error(data.error || data.message || `सर्वर त्रुटि: ${response.status}`);
      serverError.code = data.code || ("HTTP_" + response.status);
      serverError.sarathiDetail = data.detail || "";
      serverError.sarathiStage = data.stage || "";
      serverError.sarathiDiagnostic = data.diagnostic || "";
      throw serverError;
    }

    const answer =
      data.reply ||
      data.response ||
      data.answer ||
      data.content ||
      data.choices?.[0]?.message?.content;

    if (typeof answer !== "string" || !answer.trim()) {
      throw new Error("AI से खाली जवाब मिला। Worker को जाँचना होगा।");
    }

    // Never display stray or unrelated links in ordinary conversation.
    // Sources are shown only when the user explicitly asks for an internet search.
    let cleanAnswer = answer.trim();
    // Preserve original article URLs in current-news digests even when the
    // prompt does not match the narrow explicit web-search detector.
    const hasInlineNewsSourceLinks = hasInlineNewsArticleUrl(cleanAnswer) || (/(?:खबर|समाचार)\s*1\s*[:：]/i.test(cleanAnswer) && /प्रकाशक\s*[:：]/i.test(cleanAnswer) && /प्रकाशित\s*[:：]/i.test(cleanAnswer) && /(खबर|समाचार|news)/i.test(prompt));
    if (!explicitlyRequestsWebSearch(prompt) && !hasInlineNewsSourceLinks) {
      cleanAnswer = cleanAnswer
        // Remove common source/reference sections, including English headings.
        .replace(/\n{0,2}\s*(?:🌐\s*)?(?:इंटरनेट से मिले स्रोत|स्रोत(?: सूची)?|references?|sources?|वेबसाइट(?:ें)?|लिंक(?:\s*सूची)?)\s*[:：]?\s*(?=\n|$)[\s\S]*$/i, "")
        // Remove standalone URLs and Markdown link lines inserted by a model.
        .replace(/^\s*(?:[-*•]\s*)?(?:\[[^\]]+\]\([^)]*https?:\/\/[^)]+\)|https?:\/\/\S+|www\.\S+)\s*$/gim, "")
        // Remove inline Markdown links while preserving their readable label.
        .replace(/\[([^\]]+)\]\(https?:\/\/[^)]+\)/g, "$1")
        // Remove bare URLs even if the model placed them after a sentence.
        .replace(/https?:\/\/\S+|www\.\S+/gi, "")
        .replace(/\n{3,}/g, "\n\n")
        .trim();
    } else if (data.sources?.length && !hasInlineNewsSourceLinks) {
      cleanAnswer = cleanAnswer
        // Validated clickable sources are rendered separately below the answer.
        .replace(/\n{0,2}\s*(?:🌐\s*)?(?:स्रोत(?: सूची)?|references?|sources?|वेबसाइट(?:ें)?|लिंक(?:\s*सूची)?)\s*[:：]?\s*(?=\n|$)[\s\S]*$/i, "")
        .replace(/\[([^\]]+)\]\(https?:\/\/[^)]+\)/g, "$1")
        .replace(/https?:\/\/\S+|www\.\S+/gi, "")
        .replace(/\n{3,}/g, "\n\n")
        .trim();
    }

    // Provider-busy replies can be cut off in transit. Prefer a complete, honest
    // fallback message while keeping the real retrieved links in the source panel.
    const hasNewsCrossCheckDiagnostics = Boolean(
      (data.newsCrossCheckDiagnostics && typeof data.newsCrossCheckDiagnostics === "object") ||
      (data.newsExecutionDiagnostics && typeof data.newsExecutionDiagnostics === "object")
    );
    const hasNewsFallbackSources = Array.isArray(data.sources) && data.sources.length > 0;
    if (
      ((data.providerBusy === true || data.newsSummaryUnverified === true) && hasNewsFallbackSources) ||
      hasNewsCrossCheckDiagnostics
    ) {
      // Strict independent-confirmation requests must fail closed at the final
      // display boundary too. The Worker may reject every story while returning
      // raw search records for a generic fallback; never let those records leak
      // into chat text or the clickable source panel.
      const requiresIndependentConfirmation =
        /(?:आज|ताज़ा|ताजा|नवीनतम|latest|today).{0,50}(?:खबर|समाचार|न्यूज़|न्यूज|news)|(?:खबर|समाचार|news).{0,50}(?:आज|ताज़ा|ताजा|latest|today)/i.test(prompt) ||
        /(?:दो|2|two)\s*(?:[-–—]\s*)?(?:अलग|स्वतंत्र|independent)(?:\s*[-–—]\s*(?:अलग|स्वतंत्र))?\s*(?:समाचार\s*)?(?:संस्थान(?:ों)?|प्रकाशक(?:ों)?|स्रोत(?:ों)?|मीडिया|अखबार|sources?|reports?)/i.test(prompt) ||
        /(?:independent|स्वतंत्र).{0,45}(?:confirmation|पुष्टि|sources?|स्रोत|प्रकाशक|संस्थान)/i.test(prompt) ||
        /तथ्यों?\s*(?:का|की)\s*(?:मिलान|तुलना|जाँच|जांच)/i.test(prompt) ||
        /(?:मूल लेख|मूल रिपोर्ट).{0,80}(?:दो|2|अलग|स्वतंत्र).{0,50}(?:मिलान|जाँच|जांच|पुष्टि)/i.test(prompt) ||
        /प्रमाण.{0,35}पर्याप्त.{0,65}(?:खबर|समाचार).{0,30}(?:मत|नहीं).{0,24}(?:दिखाओ|दिखाना|जोड़ो|बताओ)/i.test(prompt) ||
        /प्रत्येक\s+खबर.{0,60}मूल\s+स्रोत.{0,60}सत्यापन/i.test(prompt);
      const executionDiagnostics = data.newsExecutionDiagnostics || {};
      const nestedCrossCheckDiagnostics = executionDiagnostics.crossCheckDiagnostics;
      // Some Worker responses carry the populated audit at the top level while
      // the nested execution object is present but empty. Merge both sources
      // instead of letting an empty object mask final qualified-pair counts.
      const diagnostics = {
        ...(data.newsCrossCheckDiagnostics || {}),
        ...executionDiagnostics,
        ...(nestedCrossCheckDiagnostics &&
          typeof nestedCrossCheckDiagnostics === "object" &&
          Object.keys(nestedCrossCheckDiagnostics).length
          ? nestedCrossCheckDiagnostics
          : {})
      };
      const qualifiedPairCount = getStrictVerifiedNewsPairCount(diagnostics);
      // Preserve the Worker-formatted partial digest when at least one story
      // has a final, page-read, independent corroborator. Only use the
      // fail-closed diagnostic replacement when no story qualified.
      const strictNewsDisplay = requiresIndependentConfirmation
        ? buildStrictVerifiedNewsDisplay(data.sources)
        : null;
      if (requiresIndependentConfirmation && qualifiedPairCount <= 0 && !strictNewsDisplay.sources.length) {
        cleanAnswer = "आपकी शर्त के अनुसार मूल लेखों से पर्याप्त स्वतंत्र पुष्टि और सत्यापन पूरा नहीं हुआ। इसलिए कोई अपुष्ट खबर नहीं दिखाई गई।";
        // Fail closed at the final UI boundary even when only execution diagnostics or raw fallback candidates are present.
          if (Array.isArray(diagnostics.primaryDiscoveryAudit) && diagnostics.primaryDiscoveryAudit.length) {
            cleanAnswer += "\n\nप्राथमिक खोज उम्मीदवारों का पूरा लॉग:";
            for (const [index, item] of diagnostics.primaryDiscoveryAudit.entries()) {
              cleanAnswer += "\nप्राथमिक " + (index + 1) + ": " + (item.title || "शीर्षक उपलब्ध नहीं") +
                "\nप्रकाशक: " + (item.publisher || "अज्ञात") +
                "\nURL: " + (formatAuditUrl(item.url) || "उपलब्ध नहीं") +
                " | पेज पढ़ने के लिए चुना: " + (item.selectedForPageRead ? "हाँ" : "नहीं") +
                " | कारण: " + (item.rejectionReason || "चुना गया");
            }
          }
          if (Array.isArray(diagnostics.secondaryCandidateAudit) && diagnostics.secondaryCandidateAudit.length) {
            cleanAnswer += "\n\nदूसरे स्रोतों का प्रति-लेख सत्यापन लॉग:";
            for (const [index, item] of diagnostics.secondaryCandidateAudit.entries()) {
              cleanAnswer += "\nदूसरा लेख " + (index + 1) + ": " + (item.title || item.searchTitle || "शीर्षक उपलब्ध नहीं") +
                "\nप्रकाशक: " + (item.publisher || "अज्ञात") +
                "\nURL: " + (formatAuditUrl(item.url) || "उपलब्ध नहीं") +
                " | HTTP: " + (item.httpStatus ?? "नहीं खुला") +
                " | पेज: " + (item.fetchStatus || "NOT_FETCHED") +
                " | पढ़ा: " + (item.articleRead ? "हाँ" : "नहीं") +
                " | पाठ: " + (item.evidenceLength ?? 0) +
                " | शीर्षक मिला: " + (item.titleMatched === null || item.pageTitleMatched === null ? "जाँचा नहीं" : (item.titleMatched ?? item.pageTitleMatched) ? "हाँ" : "नहीं") +
                " | घटना मिली: " + (item.eventMatched ? "हाँ" : "नहीं") +
                "\nमिलान वाली प्राथमिक खबर: " + (item.matchedPrimaryTitle || "कोई नहीं") +
                " | प्रकाशक: " + (item.matchedPrimaryPublisher || "—") +
                "\nअस्वीकृति/स्थिति: " + (item.rejectionReason || "कारण उपलब्ध नहीं") +
                " | त्रुटि: " + (item.errorCode || "कोई नहीं");
            }
          }
        data.sources = [];
        if (diagnostics && typeof diagnostics === "object") {
          const gdeltStatuses = Array.isArray(diagnostics.gdeltHttpStatuses) && diagnostics.gdeltHttpStatuses.length
            ? diagnostics.gdeltHttpStatuses.join("/")
            : "उपलब्ध नहीं";
          const gdeltErrors = Array.isArray(diagnostics.gdeltErrors) && diagnostics.gdeltErrors.length
            ? ", त्रुटि " + diagnostics.gdeltErrors.join("/")
            : "";
          const rssStatuses = Object.entries(diagnostics.rssFeedStatusCounts || {})
            .map(([status, count]) => status + "×" + count).join(", ") || "स्थिति उपलब्ध नहीं";
          cleanAnswer += "\n\nखोज जाँच: कच्चे Exa परिणाम " + (diagnostics.primarySearchRawResultCount ?? executionDiagnostics.primarySearchRawResultCount ?? "—") +
            " | शुरुआती प्रासंगिक परिणाम " + (diagnostics.primarySearchRelevantResultCount ?? executionDiagnostics.primarySearchRelevantResultCount ?? "—") +
            " | मूल पेज fetch किए " + (diagnostics.primaryArticleCandidatesFetched ?? executionDiagnostics.primaryArticleCandidatesFetched ?? "—") +
            " | पढ़े गए प्राथमिक पेज " + (Array.isArray(diagnostics.primaryArticlePages || executionDiagnostics.primaryArticlePages || diagnostics.articlePages)
            ? (diagnostics.primaryArticlePages || executionDiagnostics.primaryArticlePages || diagnostics.articlePages).filter(item => item.fetchStatus === "opened" && item.articleRead === true).length
            : "—") +
          " | स्वीकृत प्राथमिक खबरें " + (diagnostics.primaryArticles ?? executionDiagnostics.primaryArticles ?? "—") +
            " | GDELT अनुरोध " + (diagnostics.gdeltRequests ?? "—") +
            " (HTTP " + gdeltStatuses + gdeltErrors + ") परिणाम " + (diagnostics.gdeltCandidates ?? "—") +
            " | RSS फीड " + (diagnostics.rssFeedCount ?? "—") + " (" + rssStatuses +
            ") परिणाम " + (diagnostics.rssCandidates ?? "—") +
            " | घटना-मिलान " + (diagnostics.eventMatchedCandidates ?? "—") +
            " (शीर्षक तुलना " + (diagnostics.comparedPairs ?? "—") +
            ", अधिकतम समान शब्द " + (diagnostics.maxSharedTitleTokens ?? "—") +
            ", अधिकतम शीर्षक-मिलान " + (diagnostics.maxTitleOverlapPercent ?? "—") + "%" +
            ", अलग प्रकाशक " + (diagnostics.crossPublisherMatches ?? "—") +
            ", उसी प्रकाशक " + (diagnostics.samePublisherMatches ?? "—") +
            ", पेज नहीं खुले " + (diagnostics.candidatePagesNotOpened ?? "—") +
            ", लेख-पाठ कम " + (diagnostics.candidateEvidenceTooShort ?? "—") +
            ", एजेंसी कॉपी " + (diagnostics.agencyAttributionRejected ?? "—") +
            ", मिलती-जुलती कॉपी " + (diagnostics.syndicatedCopyRejected ?? "—") +
            ", जोड़ी में जोड़े " + (diagnostics.attachedCorroborators ?? "—") + ")" +
            " | विश्वसनीय प्रकाशक वाले RSS उम्मीदवार " + (diagnostics.trustedPublisherCandidates ?? diagnostics.trustedRelevantCandidates ?? "—") +
            " | खुले और पढ़े गए दूसरे स्रोत " + (Array.isArray(diagnostics.secondaryCandidateAudit)
              ? diagnostics.secondaryCandidateAudit.filter(item => item.fetchStatus === "opened" && item.articleRead === true).length
              : (diagnostics.openedCandidates ?? "—")) +
            " | ताज़ा लेख " + (diagnostics.freshCandidates ?? "—") +
            " | स्वतंत्र पुष्टि योग्य जोड़ियाँ " + (diagnostics.qualifiedPairs ?? "—") +
            " | अंतिम सख्त सत्यापित मुख्य खबरें " + qualifiedPairCount;
          const primaryPageAudit = diagnostics.primaryArticlePages || executionDiagnostics.primaryArticlePages || diagnostics.articlePages || []; 
          if (Array.isArray(primaryPageAudit) && primaryPageAudit.length) {
            cleanAnswer += "\n\nमूल लेख पेज जाँच:";
            for (const [index, item] of primaryPageAudit.entries()) {
              cleanAnswer += "\nलेख " + (index + 1) + ": " + (item.title || "शीर्षक उपलब्ध नहीं") +
                "\nप्रकाशक: " + (item.publisher || "उपलब्ध नहीं") +
                " | खोज तारीख: " + (item.publishedAt || "उपलब्ध नहीं") +
                "\nURL: " + (formatAuditUrl(item.url) || "उपलब्ध नहीं") +
                "\nHTTP: " + (item.httpStatus ?? "उपलब्ध नहीं") +
                " | स्थिति: " + (item.fetchStatus || "NOT_FETCHED") +
                " | लेख पढ़ा: " + (item.articleRead ? "हाँ" : "नहीं") +
                " | पाठ लंबाई: " + (item.evidenceLength ?? 0) +
                "\nपेज शीर्षक: " + (item.pageTitle || "उपलब्ध नहीं") +
                " | शीर्षक मिलान: " + (item.titleMatched === null ? "जाँचा नहीं" : item.titleMatched ? "हाँ" : "नहीं") +
                " | त्रुटि: " + (item.errorCode || "कोई दर्ज त्रुटि नहीं");
            }
          }
        data.sources = [];
          if (diagnostics.bestPair && typeof diagnostics.bestPair === "object") {
            const pair = diagnostics.bestPair;
            cleanAnswer += "\n\nसबसे नज़दीकी घटना-मिलान (यह पुष्टि नहीं है):" +
              "\nमुख्य शीर्षक: " + (pair.primaryTitle || "उपलब्ध नहीं") +
              "\nदूसरा शीर्षक: " + (pair.candidateTitle || "उपलब्ध नहीं") +
              "\nप्रकाशक: " + (pair.primaryPublisher || "अज्ञात") + " बनाम " +
              (pair.candidatePublisher || "अज्ञात") +
              "\nसाझा शब्द: " + (pair.sharedTokens || []).join(", ") +
              " | संख्या: " + (pair.sharedTokenCount ?? 0) +
              " | समानता: " + (pair.overlapPercent ?? 0) + "%";
          } else {
            cleanAnswer += "\n\nसबसे नज़दीकी घटना-मिलान: कोई शीर्षक-जोड़ी दर्ज नहीं हुई।";
          }
          if (Array.isArray(diagnostics.crossCheckTargetTitles) && diagnostics.crossCheckTargetTitles.length) {
            cleanAnswer += "\nमुख्य खबरों के जाँच लक्ष्य: " + diagnostics.crossCheckTargetTitles.join(" || ");
          }
          if (diagnostics.crossCandidateStageCounts && typeof diagnostics.crossCandidateStageCounts === "object") {
            const stages = diagnostics.crossCandidateStageCounts;
            cleanAnswer += "\nदूसरे स्रोतों का चरणवार हिसाब: RSS परिणाम " + (stages.rssResults ?? "—") +
              ", यूनिक URL " + (stages.uniqueUrls ?? "—") +
              ", विश्वसनीय प्रकाशक वाले उम्मीदवार " + (stages.trustedPublisher ?? "—") +
              ", मुख्य URL से अलग " + (stages.distinctFromPrimary ?? "—") +
              ", एजेंसी कॉपी हटाई " + (stages.rejectedAsWireCopy ?? "—") +
              ", रैंकिंग के बाद चुने " + (stages.rankedCandidates ?? "—") +
              ", दूसरे पेज खुले " + (stages.secondaryPageOpened ?? "—") +
              ", तारीख पास " + (stages.secondaryDatePassed ?? "—") +
              ", शीर्षक जाँचे " + (stages.secondaryTitleMatched ?? "—");
            const ranking = stages.ranking || {};
            cleanAnswer += "\nउम्मीदवार रैंकिंग: कुल " + (ranking.eligibleCandidates ?? "—") +
              ", प्रासंगिकता पास " + (ranking.relevancePassedCandidates ?? "—") +
              ", कम प्रासंगिकता से हटे " + (ranking.rejectedForLowRelevance ?? "—") +
              ", स्वतंत्र प्रकाशक वाले " + (ranking.independentPublisherCandidates ?? "—") +
              ", अंतिम चयन " + (ranking.selectedCandidates ?? "—") +
              ", प्रकाशक सीमा से हटे " + (ranking.rejectedByPublisherCap ?? "—") +
              ", fetch सीमा से हटे " + (ranking.rejectedByFetchLimit ?? "—");
            if (Array.isArray(ranking.selectedArticles) && ranking.selectedArticles.length) {
              cleanAnswer += "\nचुने गए दूसरे लेख:" + ranking.selectedArticles.map((item, index) =>
                "\n" + (index + 1) + ". " + (item.publisher || "अज्ञात") + " — " + (item.title || "शीर्षक उपलब्ध नहीं")
              ).join("");
            }
            if (Array.isArray(ranking.perPrimary) && ranking.perPrimary.length) {
              cleanAnswer += "\nप्रति-प्राथमिक खबर रैंकिंग:" + ranking.perPrimary.map((item, index) =>
                "\n" + (index + 1) + ". " + (item.primaryTitle || "शीर्षक उपलब्ध नहीं") +
                " | योग्य " + (item.eligibleCandidates ?? 0) +
                " | प्रासंगिक " + (item.relevancePassedCandidates ?? 0) +
                " | चुने " + (item.selectedCandidates ?? 0) +
                " | स्वतंत्र प्रकाशक " + (item.independentPublisherCandidates ?? 0) +
                (Array.isArray(item.selectedArticles) && item.selectedArticles.length
                  ? " | लेख: " + item.selectedArticles.map(article =>
                      (article.publisher || "अज्ञात") + " — " + (article.title || "शीर्षक नहीं")
                    ).join("; ")
                  : " | कोई उम्मीदवार चयनित नहीं")
              ).join("");
            }
            const primaryGateAudit = diagnostics.primaryCandidateGateAudit ||
              executionDiagnostics.primaryCandidateGateAudit || [];
            if (Array.isArray(primaryGateAudit) && primaryGateAudit.length) {
              cleanAnswer += "\nप्राथमिक लेख स्वीकृति-जाँच:" + primaryGateAudit.map((item, index) =>
                "\n" + (index + 1) + ". " + (item.title || "शीर्षक उपलब्ध नहीं") +
                " | पेज: " + (item.fetchStatus || "अज्ञात") +
                " | पाठ: " + (item.evidenceLength ?? 0) +
                " | स्वीकार: " + (item.acceptedAsPrimary ? "हाँ" : "नहीं") +
                " | कारण: " + (item.rejectionReason || "स्वीकृत")
              ).join("");
            }
        }
      } else if (requiresIndependentConfirmation) {
        // Strict news must never fall through to the generic/unverified fallback:
        // display only the Worker-returned final source records with corroborators.
        data.sources = strictNewsDisplay.sources;
        cleanAnswer = strictNewsDisplay.reply;
      } else {
        // Preserve real source links for ordinary searches, but label them as
        // unverified whenever the Hindi digest could not be validated.
        const fallbackSources = sanitizeSourceRecords(data.sources, 5).map(source => ({
          ...source,
          title: "मूल शीर्षक (स्रोत की भाषा में): " + source.title
        }));
        cleanAnswer = data.newsSummaryUnverified === true
          ? "इंटरनेट खोज में " + fallbackSources.length +
            " लेख-परिणाम मिले। ये जरूरी नहीं कि उतनी ही अलग खबरें हों। हिंदी अनुवाद और सार का सत्यापन पूरा नहीं हुआ, इसलिए मूल शीर्षक स्रोत की भाषा में ही रखे गए हैं। " +
            "हर मुख्य खबर और उससे घटना-मिलान वाली दूसरी रिपोर्ट के सीधे लिंक नीचे स्रोत सूची में साथ दिखेंगे। दूसरी रिपोर्ट मिलना अपने-आप स्वतंत्र संपादकीय पुष्टि साबित नहीं करता।"
          : "इंटरनेट खोज में " + fallbackSources.length +
            " लेख-परिणाम मिले, लेकिन AI सेवा व्यस्त होने के कारण हिंदी शीर्षक और सार सत्यापित नहीं हो सके। " +
            "मूल शीर्षक और उपलब्ध स्रोतों के सीधे लिंक नीचे दिए गए हैं। इन्हें पाँच अलग खबरों की पुष्ट सूची न मानें।";
        data.sources = fallbackSources;
      }
    }
    }

    // Recover a known truncated news-fallback prefix when source metadata survived.
    // This keeps the chat from showing only "आज की खबरों की खोज में 2".
    if (
      Array.isArray(data.sources) &&
      data.sources.length > 0 &&
      /^आज की खबरों की खोज में\s+\d+\s*$/i.test(cleanAnswer)
    ) {
      cleanAnswer =
        "आज की खबरों की खोज में " + data.sources.length +
        " भरोसेमंद स्रोत मिले, लेकिन AI सेवा अभी उनका सार तैयार नहीं कर सकी। " +
        "इसलिए मैं बिना पुष्टि के खबरों का सार नहीं बनाऊँगी। नीचे उपलब्ध स्रोत दिए गए हैं; " +
        "उनके शीर्षक और प्रकाशन-तारीख देखकर मूल खबर पढ़ें। थोड़ी देर बाद फिर कोशिश करें।";
    }

    // Final display-side integrity guard for Bloody Sunday. If an upstream model
    // response is cut off in the casualty paragraph, replace only that unfinished
    // tail with a complete, cautious statement rather than showing a broken sentence.
    if (/(खूनी रविवार|bloody sunday)/i.test(prompt)) {
      const casualtyIndex = cleanAnswer.search(/मृतकों की संख्या/i);
      if (casualtyIndex >= 0) {
        const casualtyTail = cleanAnswer.slice(casualtyIndex).trim();
        if (!/[।.!?]["'”’)]*\s*$/.test(casualtyTail)) {
          cleanAnswer = cleanAnswer.slice(0, casualtyIndex).trimEnd() +
            "\n\nमृतकों की संख्या: इस घटना में मृतकों की कुल संख्या पर ऐतिहासिक स्रोतों में मतभेद है। उपलब्ध स्रोतों से एक सर्वमान्य और पूरी तरह प्रमाणित संख्या तय नहीं होती; इसलिए किसी एक निश्चित आँकड़े को अंतिम सत्य बताना उचित नहीं होगा।";
        }
      } else {
        cleanAnswer += "\n\nमृतकों की संख्या: ऐतिहासिक स्रोतों में अलग-अलग अनुमान मिलते हैं; उपलब्ध जानकारी से एक सर्वमान्य और पूरी तरह प्रमाणित कुल संख्या तय नहीं होती।";
      }
    }

    // Rebuild missing original-news links from the Worker’s verified source records.
    // The model's prose is not trusted to reproduce URLs; only HTTPS URLs returned
    // in data.sources are displayed. This also covers a blank "मूल लिंक:" field.
    const isCurrentNewsPrompt = /(?:आज|ताज़ा|ताजा|नवीनतम|latest|today).{0,50}(?:खबर|समाचार|न्यूज़|न्यूज|news)|(?:खबर|समाचार|news).{0,50}(?:आज|ताज़ा|ताजा|latest|today)/i.test(prompt);
    const hasUsableInlineNewsUrl = hasInlineNewsArticleUrl(cleanAnswer);
    if (data.providerBusy !== true && data.newsSummaryUnverified !== true && isCurrentNewsPrompt && !hasUsableInlineNewsUrl && Array.isArray(data.sources)) {
      const verifiedNewsSources = sanitizeSourceRecords(data.sources, 5);
      if (verifiedNewsSources.length) {
        const sourceLinks = verifiedNewsSources.map((source, index) => {
          const published = source.publishedAt && Number.isFinite(Date.parse(source.publishedAt))
            ? new Date(source.publishedAt).toLocaleDateString("hi-IN", { dateStyle: "medium" })
            : "तारीख उपलब्ध नहीं";
          return (index + 1) + ". " + source.title.replace(/[\[\]]/g, "") + "\n   मूल लिंक: " + source.url + "\n   प्रकाशक: " + (source.publisher || new URL(source.url).hostname) + "\n   प्रकाशित: " + published;
        });
        cleanAnswer = cleanAnswer.trim() + "\n\nमूल समाचार लिंक (खोज से मिले सत्यापित HTTPS स्रोत):\n" + sourceLinks.join("\n\n");
      }
    }

    // Empty current-news searches return a separate execution-diagnostics object.
    // Render it explicitly; otherwise the UI shows only the generic Exa warning.
    if (
      data.newsExecutionDiagnostics &&
      typeof data.newsExecutionDiagnostics === "object" &&
      !data.newsCrossCheckDiagnostics
    ) {
      // Successful news runs keep cross-check candidate audits nested under
      // newsExecutionDiagnostics.crossCheckDiagnostics. Flatten that object
      // before rendering so the presence of a successful story does not hide
      // the candidate-by-candidate evidence log.
      const diagnostics = {
        ...data.newsExecutionDiagnostics,
        ...(data.newsExecutionDiagnostics.crossCheckDiagnostics &&
          typeof data.newsExecutionDiagnostics.crossCheckDiagnostics === "object"
          ? data.newsExecutionDiagnostics.crossCheckDiagnostics
          : {}),
        ...(data.newsCrossCheckDiagnostics && typeof data.newsCrossCheckDiagnostics === "object"
          ? data.newsCrossCheckDiagnostics
          : {})
      };
      const searchDiagnostics = data.searchDiagnostics && typeof data.searchDiagnostics === "object"
        ? data.searchDiagnostics
        : {};
      const auditLines = [
        "तकनीकी खोज लॉग:",
        "अनुरोध शुरू: " + (diagnostics.requestStartedAt || "उपलब्ध नहीं"),
        "अनुरोध पूरा: " + (diagnostics.requestCompletedAt || "उपलब्ध नहीं"),
        "समय क्षेत्र: " + (diagnostics.timeZone || "उपलब्ध नहीं"),
        "सर्च अनुरोध भेजा गया: " + (diagnostics.searchRequestSent === true ? "हाँ" : "नहीं"),
        "मुख्य API: " + (diagnostics.searchApi || searchDiagnostics.primaryProvider || "उपलब्ध नहीं"),
        "HTTP Status: " + (diagnostics.primaryHttpStatus ?? searchDiagnostics.primaryHttpStatus ?? "उपलब्ध नहीं"),
        "Error Code: " + (diagnostics.primaryErrorCode || searchDiagnostics.errorCode || "कोई दर्ज त्रुटि नहीं"),
        "Fallback चला: " + (diagnostics.fallbackAttempted === true ? "हाँ" : "नहीं"),
        "Fallback API: " + (diagnostics.fallbackApi || searchDiagnostics.fallbackProvider || "नहीं"),
        "Fallback HTTP: " + (diagnostics.fallbackHttpStatus ?? searchDiagnostics.fallbackHttpStatus ?? "उपलब्ध नहीं"),
        "Fallback Error: " + (diagnostics.fallbackErrorCode || searchDiagnostics.fallbackErrorCode || "कोई दर्ज त्रुटि नहीं"),
        "कच्चे खोज परिणाम: " + (diagnostics.rawSearchResultCount ?? searchDiagnostics.rawResultCount ?? "—"),
        "प्रारंभिक प्रासंगिकता फ़िल्टर के बाद लेख: " + (searchDiagnostics.acceptedAfterRelevanceFilter ?? "—"),
        "प्रारंभिक फ़िल्टर अस्वीकृति कारण: " + Object.entries(diagnostics.initialFilterReasonCounts || {}).map(([reason, count]) => reason + "=" + count).join(", "),
        "मुख्य लेख परिणाम (अंतिम फ़िल्टर के बाद): " + (diagnostics.acceptedArticleCount ?? "—"),
        "Search Cache: " + (diagnostics.searchCache || "उपलब्ध नहीं"),
        "हर उम्मीदवार पेज का लॉग: " + (
          diagnostics.secondaryCandidateAudit?.length || diagnostics.primaryDiscoveryAudit?.length ||
          diagnostics.primaryArticlePages?.length || diagnostics.articlePages?.length ||
          diagnostics.crossCheckArticlePages?.length
            ? "उपलब्ध"
            : diagnostics.articlePageLogNote || (diagnostics.articlePageLogsAvailable ? "उपलब्ध" : "इस चरण में उपलब्ध नहीं")
        )
      ];
      cleanAnswer = cleanAnswer.trim() + "\n\n" + auditLines.join("\n");

      // Empty-result diagnostics must expose why each discovery candidate was filtered.
      if (diagnostics.initialFilterCandidateAudit?.length) {
        cleanAnswer += "\n\nशुरुआती उम्मीदवारों का फ़िल्टर लॉग:";
        for (const item of diagnostics.initialFilterCandidateAudit.slice(0, 15)) {
          cleanAnswer += "\nउम्मीदवार " + item.index + ": " + (item.title || "शीर्षक उपलब्ध नहीं") +
            "\nप्रकाशक: " + (item.publisher || "उपलब्ध नहीं") + " | निर्णय: " + (item.reason || "उपलब्ध नहीं") +
            "\nURL: " + (formatAuditUrl(item.url) || "उपलब्ध नहीं");
        }
      }
      if (diagnostics.candidateDiscoveryLog?.length) {
        cleanAnswer += "\n\nखोज प्रदाता से मिले उम्मीदवार URL (खोले/सत्यापित नहीं):";
        for (const item of diagnostics.candidateDiscoveryLog.slice(0, 12)) {
          cleanAnswer += "\nउम्मीदवार " + item.index + ": " + (item.title || "शीर्षक उपलब्ध नहीं") +
            "\nप्रकाशक: " + (item.publisher || "उपलब्ध नहीं") + " | तारीख: " + (item.publishedAt || "उपलब्ध नहीं") +
            "\nURL: " + (formatAuditUrl(item.url) || "उपलब्ध नहीं") + " | मूल पेज: नहीं खोला गया | सत्यापित: नहीं";
        }
      }

      // Show every discovered secondary candidate, including candidates
      // rejected before a page fetch. Field aliases support both audit schemas
      // used by the current Worker pipeline.
      if (Array.isArray(diagnostics.secondaryCandidateAudit) && diagnostics.secondaryCandidateAudit.length) {
        cleanAnswer += "\n\nदूसरे स्रोत के सभी उम्मीदवारों का विस्तृत ऑडिट:";
        for (const [index, item] of diagnostics.secondaryCandidateAudit.entries()) {
          const relevanceAccepted = item.relevanceAccepted ?? item.relevant;
          const pageFetchAttempted = item.pageFetchAttempted ?? item.ranked;
          const eventMatch = item.eventMatchedPrimary || item.matchedPrimaryTitle || item.matchedPrimary || null;
          const accepted = item.qualified ?? item.accepted;
          cleanAnswer += "\nउम्मीदवार " + (index + 1) + ": " + (item.title || item.searchTitle || "शीर्षक उपलब्ध नहीं") +
            "\nप्रकाशक: " + (item.publisher || "अज्ञात") +
            "\nURL: " + (formatAuditUrl(item.url) || "उपलब्ध नहीं") +
            " | प्रासंगिक: " + (relevanceAccepted === undefined ? "जाँचा नहीं" : relevanceAccepted ? "हाँ" : "नहीं") +
            " | Fetch चयन: " + (pageFetchAttempted === undefined ? "जाँचा नहीं" : pageFetchAttempted ? "हाँ" : "नहीं") +
            " | HTTP: " + (item.httpStatus ?? "नहीं खुला") +
            " | पेज: " + (item.fetchStatus || "NOT_FETCHED") +
            " | लेख पढ़ा: " + (item.articleRead === true ? "हाँ" : "नहीं") +
            " | पाठ: " + (item.evidenceLength ?? "—") +
            "\nपेज शीर्षक: " + (item.pageTitle || "उपलब्ध नहीं") +
            " | शीर्षक मिलान: " + (item.titleMatched === null ? "जाँचा नहीं" : item.titleMatched ? "हाँ" : "नहीं") +
            "\nघटना-मिलान: " + (eventMatch || (item.eventMatched ? "हाँ" : "नहीं")) +
            " | योग्य: " + (accepted === undefined ? "जाँचा नहीं" : accepted ? "हाँ" : "नहीं") +
            "\nमिलान वाली प्राथमिक खबर: " + (item.matchedPrimaryTitle || item.matchedPrimaryPublisher || "कोई नहीं") +
            "\nअस्वीकृति/स्थिति: " + (item.rejectionReason || "कारण उपलब्ध नहीं") +
            " | त्रुटि: " + (item.errorCode || "कोई नहीं");
          if (Array.isArray(item.pairDiagnostics) && item.pairDiagnostics.length) {
            const checkLabels = {
              publisherDifferent: "अलग प्रकाशक",
              dateWithin48Hours: "48 घंटे की तारीख",
              primaryPageRead: "प्राथमिक लेख पढ़ा",
              sourcePageRead: "दूसरा लेख पढ़ा",
              strongEventMatch: "घटना संकेत",
              factsAligned: "मुख्य तथ्य",
              agencyRejected: "एजेंसी संकेत",
              syndicatedCopy: "कॉपी/सिंडिकेशन"
            };
            cleanAnswer += "\\nप्रति-प्राथमिक सटीक जाँच:";
            for (const pair of item.pairDiagnostics.slice(0, 5)) {
              const checks = Object.entries(pair.checks || {}).map(([key, value]) =>
                (checkLabels[key] || key) + "=" + (value ? "हाँ" : "नहीं")
              ).join(" | ");
              cleanAnswer += "\\nप्राथमिक: " + (pair.primaryTitle || "शीर्षक उपलब्ध नहीं") +
                "\\nशीर्षक साझा संकेत: " + (pair.sharedTitleAnchorCount ?? 0) +
                " (" + (Array.isArray(pair.sharedTitleAnchors) ? pair.sharedTitleAnchors.join(", ") : "") + ")" +
                " | लेख साझा संकेत: " + (pair.sharedBodyAnchorCount ?? 0) +
                " (" + (Array.isArray(pair.sharedBodyAnchors) ? pair.sharedBodyAnchors.join(", ") : "") + ")" +
                "\\nतथ्य स्थिति: " + (pair.factStatus || "अज्ञात") +
                " — " + (pair.factReason || "कारण उपलब्ध नहीं") +
                "\\nजाँच: " + checks +
                "\\nअसफल गेट: " + ((pair.failedChecks || []).join(", ") || "कोई नहीं");
            }
          }
        }
      }

      // Show the per-URL evidence that the Worker already collected. A count
      // alone must never imply that an original publisher page was opened/read.
      if (Array.isArray(diagnostics.articlePages) && diagnostics.articlePages.length) {
        cleanAnswer += "\n\nमुख्य लेखों के मूल पेज का विवरण:";
        for (const [index, item] of diagnostics.articlePages.entries()) {
          cleanAnswer += "\nमुख्य लेख " + (index + 1) + ": " + (item.title || item.pageTitle || "शीर्षक उपलब्ध नहीं") +
            "\nप्रकाशक: " + (item.publisher || "उपलब्ध नहीं") +
            "\nURL: " + (formatAuditUrl(item.url) || "उपलब्ध नहीं") +
            "\nHTTP: " + (item.httpStatus ?? "उपलब्ध नहीं") +
            " | fetch: " + (item.fetchStatus || "NOT_FETCHED") +
            " | लेख पढ़ा: " + (item.articleRead === true ? "हाँ" : "नहीं") +
            " | cache: " + (item.cache || "उपलब्ध नहीं") +
            "\nपेज शीर्षक: " + (item.pageTitle || "उपलब्ध नहीं") +
            " | शीर्षक मिलान: " + (item.titleMatched === null ? "जाँचा नहीं" : item.titleMatched ? "हाँ" : "नहीं") +
            " | त्रुटि: " + (item.errorCode || "कोई दर्ज त्रुटि नहीं");
        }
      }
      if (Array.isArray(diagnostics.crossCheckArticlePages) && diagnostics.crossCheckArticlePages.length) {
        cleanAnswer += "\n\nदूसरे प्रकाशकों के मूल पेज का विवरण:";
        for (const [index, item] of diagnostics.crossCheckArticlePages.entries()) {
          cleanAnswer += "\nदूसरा लेख " + (index + 1) + ": " + (item.title || "शीर्षक उपलब्ध नहीं") +
            "\nमुख्य खबर: " + (item.primaryTitle || "उपलब्ध नहीं") +
            "\nप्रकाशक: " + (item.publisher || "उपलब्ध नहीं") +
            "\nURL: " + (formatAuditUrl(item.url) || "उपलब्ध नहीं") +
            "\nHTTP: " + (item.httpStatus ?? "उपलब्ध नहीं") +
            " | fetch: " + (item.fetchStatus || "NOT_FETCHED") +
            " | लेख पढ़ा: " + (item.articleRead === true ? "हाँ" : "नहीं") +
            "\nप्रकाशित: " + (item.publishedAt || "उपलब्ध नहीं") +
            " | त्रुटि: " + (item.errorCode || "कोई दर्ज त्रुटि नहीं");
        }
      }
    }

    // Structured court-search diagnostics must be rendered in the visible chat;
    // the browser otherwise ignores extra JSON fields returned by the Worker.
    if (data.courtSearchDiagnostics?.currentRun) {
      const courtDetails = formatCourtSearchDiagnosticsForChat(data.courtSearchDiagnostics);
      if (courtDetails && !cleanAnswer.includes("तकनीकी जाँच — इस बार की नई अदालत-खोज")) {
        cleanAnswer = cleanAnswer.trim() + "\n\n" + courtDetails;
      }
    }

    // Keep search failures visible in the chat, not only in the temporary status line.
    if (!((data.providerBusy === true || data.newsSummaryUnverified === true) && Array.isArray(data.sources) && data.sources.length > 0) &&
        shouldShowSearchWarning(data) && !cleanAnswer.includes(data.searchWarning) &&
        !/(?:भरोसेमंद समाचार परिणाम नहीं मिले|सत्यापित खोज परिणाम नहीं मिला|खोज परिणाम नहीं मिले|परिणाम नहीं मिले)/i.test(cleanAnswer)) {
      cleanAnswer += "\n\n⚠️ इंटरनेट खोज: " + data.searchWarning;
    }

    if (prompt.includes("SARATHI_QUIZ_JSON:")) {
      const quiz = parseSarathiQuiz(cleanAnswer);
      if (quiz) {
        addMessage("assistant", "आपका अभ्यास टेस्ट तैयार है। हर प्रश्न का एक विकल्प चुनकर टेस्ट जमा करें।");
        const chat = activeChat();
        chat.messages[chat.messages.length - 1].quiz = quiz;
        saveChats();
        renderMessages();
      } else {
        addMessage("assistant", "टेस्ट का प्रारूप सही नहीं मिला। कृपया MCQ टेस्ट फिर से शुरू करें।\n\n" + answer.trim());
      }
    } else {
      addMessage("assistant", cleanAnswer, null, shouldShowSearchSources(data) ? filterSourcesForPrompt(prompt, data.sources || []) : []);
    }

    // Only speak automatically for a reply triggered by an explicit voice command.
    // Typed messages stay silent; the user can still tap the per-message speaker button.
    if (shouldSpeakReply && window.SarathiVoice && typeof window.SarathiVoice.speak === "function") window.SarathiVoice.speak(cleanAnswer);

    if (shouldShowSearchWarning(data)) {
      setStatus("इंटरनेट खोज: " + data.searchWarning);
    } else {
      setStatus("");
    }
  } catch (error) {
    const rawMessage = String(error?.message || "");
    const errorName = String(error?.name || "Error");
    const errorCode = String(error?.code || (
      /networkerror|failed to fetch|load failed|network request failed/i.test(rawMessage)
        ? "NETWORK_FETCH_FAILED"
        : errorName === "AbortError" ? "REQUEST_ABORTED" : "CLIENT_REQUEST_FAILED"
    ));
    const isNetworkError = errorCode === "NETWORK_FETCH_FAILED" || /networkerror|failed to fetch|load failed|network request failed/i.test(rawMessage);
    const isRateLimit = /429|बहुत अधिक अनुरोध|अनुरोध सीमा/i.test(rawMessage);
    const message = isNetworkError
      ? "इंटरनेट या सर्वर से संपर्क नहीं हो पा रहा। अपना कनेक्शन जाँचें और थोड़ी देर बाद फिर कोशिश करें।"
      : isRateLimit
        ? "AI सेवा पर अभी बहुत अधिक अनुरोध हैं। 30–60 सेकंड बाद दोबारा पूछें।"
        : (rawMessage || "अस्थायी तकनीकी समस्या हुई।");

    // Diagnostic details contain no password, bearer token, or request body.
    const diagnostic = "तकनीकी विवरण: चरण=" + requestStage +
      "; कोड=" + errorCode + "; त्रुटि=" + errorName +
      (error?.sarathiStage ? "; Worker चरण=" + error.sarathiStage : "") +
      (error?.sarathiDetail ? "; Worker प्रकार=" + error.sarathiDetail : "") +
      (error?.sarathiDiagnostic ? "; निदान=" + error.sarathiDiagnostic : "") +
      (error?.sarathiEndpoint ? "; API=" + error.sarathiEndpoint : "") +
      (error?.sarathiAttempt ? "; प्रयास=" + error.sarathiAttempt : "") +
      (rawMessage ? "; संदेश=" + rawMessage.slice(0, 120) : "");

    addMessage(
      "assistant",
      "माफ़ कीजिए, अभी जवाब नहीं मिल पाया।\n\nकारण: " + message + "\n\n" + diagnostic
    );

    setStatus(isNetworkError ? "इंटरनेट कनेक्शन जाँचें" : isRateLimit ? "AI सेवा व्यस्त है" : "अस्थायी समस्या");
    if (shouldSpeakReply && window.SarathiVoice && typeof window.SarathiVoice.speak === "function") window.SarathiVoice.speak("माफ़ कीजिए, अभी जवाब नहीं मिल पाया। " + message);
  } finally {
    setBusy(false);
    if (input) {
      input.disabled = false;
      input.focus();
    }
  }
}

/* ========================================
   SETTINGS
======================================== */

function openSettings() {
  const settings = getSettings();
  const webButton = $("webToggle");
  if (webButton) {
    webButton.classList.remove("active");
    webButton.setAttribute("aria-pressed", "false");
    webButton.textContent = "🌐 इंटरनेट खोज: केवल अनुरोध पर";
    webButton.disabled = true;
    webButton.title = "सामान्य सवालों पर खोज नहीं होगी। स्पष्ट खोज अनुरोध या ताज़ा जानकारी पर ही खोज होगी।";
  }

  if ($("workerUrl")) $("workerUrl").value = settings.workerUrl || "";
  if ($("assistantName")) $("assistantName").value = settings.assistantName || "सारथी";

  safeDialogOpen($("settingsDialog"));
}

function handleSettingsSubmit(event) {
  event.preventDefault();

  const workerUrl = ($("workerUrl")?.value || "").trim().replace(/\/+$/, "");
  const assistantName = ($("assistantName")?.value || "सारथी").trim().slice(0, 50) || "सारथी";

  if (!workerUrl) {
    setStatus("Worker URL भरना जरूरी है।");
    return;
  }

  if (!isTrustedWorkerUrl(workerUrl)) {
    setStatus("सुरक्षा के लिए केवल सारथी AI का आधिकारिक Worker URL स्वीकार है।");
    return;
  }

  saveSettings({ workerUrl: TRUSTED_WORKER_ORIGIN, assistantName });
  $("settingsDialog")?.close();
  setStatus("सेटिंग्स सेव हो गईं।");
  renderMessages();
}

/* ========================================
   SIDEBAR AND MENUS
======================================== */

function closeSidebar() {
  $("sidebar")?.classList.remove("open", "visible");
  $("menuBtn")?.setAttribute("aria-expanded", "false");
}

function toggleSidebar() {
  const sidebar = $("sidebar");
  if (!sidebar) return;

  const isOpen = sidebar.classList.contains("open");
  sidebar.classList.toggle("open", !isOpen);
  $("menuBtn")?.setAttribute("aria-expanded", String(!isOpen));
}

function closeMoreMenu() {
  const menu = $("moreMenu");
  if (!menu) return;

  menu.classList.add("hidden");
  menu.classList.remove("open");
  menu.setAttribute("aria-hidden", "true");
}

function toggleMoreMenu() {
  const menu = $("moreMenu");
  if (!menu) return;

  const isClosed = menu.classList.contains("hidden");
  menu.classList.toggle("hidden", !isClosed);
  menu.classList.toggle("open", isClosed);
  menu.setAttribute("aria-hidden", String(isClosed));
}

function assignCurrentChatToProject() {
  const chat = activeChat();
  if (!chat) return;
  const current = chat.project || "";
  const entered = window.prompt(
    "इस बातचीत को किस प्रोजेक्ट में रखना है?\nखाली नाम देने पर प्रोजेक्ट से हटा दिया जाएगा।",
    current
  );
  if (entered === null) return;
  chat.project = entered.trim().slice(0, 60);
  chat.updatedAt = Date.now();
  saveChats();
  renderHistory();
  setStatus(chat.project
    ? "बातचीत “" + chat.project + "” प्रोजेक्ट में रखी गई।"
    : "बातचीत प्रोजेक्ट से हटा दी गई।");
}

function handleNewChat() {
  $("educationHub")?.classList.add("hidden");
  createChat();
  closeSidebar();
  closeMoreMenu();

  if ($("messageInput")) {
    $("messageInput").value = "";
    $("messageInput").style.height = "";
    $("messageInput").focus();
  }

  setStatus("");
}

function togglePinCurrentChat() {
  const chat = activeChat();
  if (!chat) return;

  chat.pinned = !chat.pinned;
  chat.updatedAt = Date.now();

  saveChats();
  renderHistory();
  closeMoreMenu();
  setStatus(chat.pinned ? "बातचीत पिन हो गई।" : "पिन हट गया।");
}

function renameCurrentChat() {
  const chat = activeChat();
  if (!chat) return;

  const title = window.prompt("बातचीत का नया नाम लिखो:", chat.title);
  if (title === null) return;

  const cleanTitle = title.trim().slice(0, 60);
  if (!cleanTitle) {
    setStatus("नाम खाली नहीं हो सकता।");
    return;
  }

  chat.title = cleanTitle;
  chat.updatedAt = Date.now();
  saveChats();
  renderHistory();
  closeMoreMenu();
}

async function shareCurrentChat() {
  const chat = activeChat();
  if (!chat) return;

  const text = [
    chat.title,
    "",
    ...chat.messages.map(message =>
      (message.role === "user" ? "आप: " : "सारथी: ") + message.content
    )
  ].join("\n");

  try {
    if (navigator.share) {
      await navigator.share({ title: chat.title, text });
    } else if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(text);
      setStatus("बातचीत कॉपी हो गई।");
    } else {
      window.prompt("बातचीत कॉपी करो:", text);
    }
  } catch (error) {
    if (error?.name !== "AbortError") setStatus("शेयर नहीं हो सका।");
  }

  closeMoreMenu();
}

function openFindDialog() {
  closeMoreMenu();
  safeDialogOpen($("findDialog"));

  if ($("findInput")) {
    $("findInput").value = "";
    $("findInput").focus();
  }

  if ($("findResult")) $("findResult").textContent = "";
}

function findInCurrentChat() {
  const query = ($("findInput")?.value || "").trim();
  const result = $("findResult");
  const chat = activeChat();

  if (!query) {
    if (result) result.textContent = "खोजने के लिए शब्द लिखो।";
    return;
  }

  const matches = chat?.messages.filter(message =>
    String(message.content || "").toLowerCase().includes(query.toLowerCase())
  ) || [];

  if (result) {
    result.textContent = matches.length
      ? `${matches.length} संदेश मिले।`
      : "कोई संदेश नहीं मिला।";
  }
}

/* ========================================
   VOICE INPUT
======================================== */

window.SarathiVoice = {
  onResult(transcript) {
    if (window.SarathiVoice?.isConversationMode?.()) {
      const spokenText = String(transcript || "").trim();
      if (!spokenText) {
        setStatus("आवाज़ समझ नहीं आई। फिर से बोलिए।");
        window.SarathiVoice?.resumeAfterSpeech?.();
        return;
      }
      setStatus("आपकी बात समझ रहा हूँ…");
      state.voiceReplyPending = true;
      window.SarathiNative?.setVoiceRequestInProgress?.(true);
      sendMessage(spokenText);
      return;
    }
    window.SarathiVoice?.nativeComplete?.();
    const input = $("messageInput");
    if (input && transcript) {
      input.value = (input.value ? input.value + " " : "") + transcript;
      input.focus();
      setStatus("आवाज़ लिख दी गई है। भेजने से पहले संदेश जाँच लें।");
    }
  },
  onError(message) {
    state.voiceReplyPending = false;
    if (window.SarathiVoice?.isActive?.()) window.SarathiVoice.stop();
    else window.SarathiVoice?.nativeComplete?.();
    setStatus(message || "आवाज़ सुविधा अभी उपलब्ध नहीं है।");
  },
  onStatus(message) {
    setStatus(message || "");
  }
};

/* ========================================
   ATTACHMENTS
======================================== */

const attachmentObjectUrls = new WeakMap();

function renderAttachmentPreview() {
  const preview = $("attachmentPreview");
  if (!preview) return;

  preview.replaceChildren();

  for (const file of state.attachments) {
    const item = document.createElement("div");
    const isImage = file.type.startsWith("image/") || /\.(png|jpe?g|webp)$/i.test(file.name);
    item.className = isImage ? "attachment-item attachment-image-item" : "attachment-item attachment-document-item";
    item.setAttribute("role", "group");
    item.setAttribute("aria-label", file.name);

    if (isImage) {
      let objectUrl = attachmentObjectUrls.get(file);
      if (!objectUrl) {
        objectUrl = URL.createObjectURL(file);
        attachmentObjectUrls.set(file, objectUrl);
      }
      const thumbnail = document.createElement("img");
      thumbnail.className = "attachment-thumbnail";
      thumbnail.src = objectUrl;
      thumbnail.alt = file.name;
      item.appendChild(thumbnail);
    } else {
      const fileIcon = document.createElement("span");
      fileIcon.className = "attachment-file-icon";
      fileIcon.textContent = /\.pdf$/i.test(file.name) || file.type === "application/pdf" ? "PDF" : "FILE";
      fileIcon.setAttribute("aria-hidden", "true");
      item.appendChild(fileIcon);
    }

    const details = document.createElement("span");
    details.className = "attachment-details";
    const name = document.createElement("strong");
    name.textContent = file.name;
    const size = document.createElement("small");
    size.textContent = file.size < 1024 * 1024
      ? Math.max(1, Math.round(file.size / 1024)) + " KB"
      : (file.size / (1024 * 1024)).toFixed(1) + " MB";
    details.append(name, size);

    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "attachment-remove";
    remove.textContent = "×";
    remove.title = "फाइल हटाएँ";
    remove.setAttribute("aria-label", file.name + " हटाएँ");
    remove.addEventListener("click", () => {
      const objectUrl = attachmentObjectUrls.get(file);
      if (objectUrl) URL.revokeObjectURL(objectUrl);
      state.attachments = state.attachments.filter(item => item !== file);
      renderAttachmentPreview();
    });

    item.append(details, remove);
    preview.appendChild(item);
  }

  const hasAttachments = state.attachments.length > 0;
  preview.hidden = !hasAttachments;
  preview.classList.toggle("hidden", !hasAttachments);
  $("chatForm")?.classList.toggle("has-attachments", hasAttachments);
}

function addFiles(fileList) {
  if (!fileList) return;
  const selected = Array.from(fileList);
  const supported = file => (
    ["image/png", "image/jpeg", "image/webp"].includes(file.type) ||
    /\.(png|jpe?g|webp)$/i.test(file.name) ||
    file.type === "application/pdf" ||
    file.name.toLowerCase().endsWith(".pdf") ||
    file.type === "text/plain" ||
    file.type === "text/csv" ||
    /\.(txt|csv|md|json)$/i.test(file.name) ||
    file.name.toLowerCase().endsWith(".docx")
  );
  const tooLarge = selected.filter(file => file.size > 20 * 1024 * 1024);
  const unsupported = selected.filter(file => file.size <= 20 * 1024 * 1024 && !supported(file));
  const eligible = selected.filter(file => file.size <= 20 * 1024 * 1024 && supported(file));
  const remaining = Math.max(0, 5 - state.attachments.length);
  const files = eligible.slice(0, remaining);
  const skippedByLimit = eligible.length - files.length;
  state.attachments.push(...files);
  renderAttachmentPreview();

  if (files.length && !tooLarge.length && !unsupported.length && !skippedByLimit) {
    setStatus("फाइल तैयार है। भेजने पर उसका पाठ AI को भेजा जाएगा।");
    return;
  }
  const notes = [];
  if (files.length) notes.push(files.length + " फाइल जोड़ी गईं।");
  if (tooLarge.length) notes.push(tooLarge.length + " फाइल 20 MB से बड़ी होने के कारण नहीं जोड़ी गईं।");
  if (unsupported.length) notes.push(unsupported.length + " फाइल का प्रारूप समर्थित नहीं है।");
  if (skippedByLimit) notes.push("एक संदेश में अधिकतम 5 फाइलें रखी जा सकती हैं; " + skippedByLimit + " अतिरिक्त फाइल नहीं जोड़ी गईं।");
  if (!notes.length && selected.length) notes.push("कोई नई फाइल नहीं जोड़ी गई।");
  notes.push("समर्थित प्रारूप: JPG/PNG/WEBP फोटो, PDF, DOCX, TXT, CSV, MD और JSON।");
  setStatus(notes.join(" "));
}
function loadExternalScript(src, globalName) {
  if (window[globalName]) return Promise.resolve(window[globalName]);
  if (window.__sarathiScriptPromises?.[src]) return window.__sarathiScriptPromises[src];
  window.__sarathiScriptPromises = window.__sarathiScriptPromises || {};
  const clearFailedLoad = script => {
    delete window.__sarathiScriptPromises[src];
    script.remove();
  };
  window.__sarathiScriptPromises[src] = new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = src;
    script.async = true;
    script.onload = () => {
      if (window[globalName]) resolve(window[globalName]);
      else {
        clearFailedLoad(script);
        reject(new Error("लाइब्रेरी लोड हुई, लेकिन उपलब्ध नहीं है। दोबारा कोशिश करें।"));
      }
    };
    script.onerror = () => {
      clearFailedLoad(script);
      reject(new Error("फाइल पढ़ने की लाइब्रेरी डाउनलोड नहीं हो सकी। इंटरनेट जाँचें और दोबारा कोशिश करें।"));
    };
    document.head.appendChild(script);
  });
  return window.__sarathiScriptPromises[src];
}

async function extractPdfText(file) {
  let pdfjs;
  try {
    pdfjs = await import("https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/pdf.min.mjs");
  } catch {
    throw new Error("PDF पढ़ने की लाइब्रेरी डाउनलोड नहीं हो सकी। इंटरनेट कनेक्शन जाँचकर दोबारा कोशिश करें।");
  }
  pdfjs.GlobalWorkerOptions.workerSrc = "https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/pdf.worker.min.mjs";
  const pdf = await pdfjs.getDocument({ data: new Uint8Array(await file.arrayBuffer()) }).promise;
  const pageLimit = Math.min(pdf.numPages, 25);
  const pageTexts = Array(pageLimit).fill("");
  const pagesNeedingOcr = [];

  for (let pageNo = 1; pageNo <= pageLimit; pageNo++) {
    const page = await pdf.getPage(pageNo);
    try {
      const content = await page.getTextContent();
      const pageText = content.items.map(item => item.str || "").join(" ").trim();
      if (pageText) pageTexts[pageNo - 1] = "[पृष्ठ " + pageNo + "]\n" + pageText;
      else pagesNeedingOcr.push(pageNo);
    } finally {
      page.cleanup();
    }
  }

  const ocrLimit = Math.min(pagesNeedingOcr.length, 5);
  if (ocrLimit > 0) {
    const Tesseract = await loadExternalScript(
      "https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.min.js", "Tesseract"
    );
    const worker = await Tesseract.createWorker("eng+hin");
    try {
      for (const pageNo of pagesNeedingOcr.slice(0, ocrLimit)) {
        const page = await pdf.getPage(pageNo);
        const canvas = document.createElement("canvas");
        try {
          const viewport = page.getViewport({ scale: 1.35 });
          canvas.width = Math.ceil(viewport.width);
          canvas.height = Math.ceil(viewport.height);
          const context = canvas.getContext("2d");
          if (!context) throw new Error("PDF पृष्ठ पढ़ने के लिए कैनवास उपलब्ध नहीं है।");
          await page.render({ canvasContext: context, viewport }).promise;
          const output = await worker.recognize(canvas);
          const recognized = output.data.text.trim();
          if (recognized) pageTexts[pageNo - 1] = "[पृष्ठ " + pageNo + " OCR]\n" + recognized;
        } finally {
          canvas.width = 0;
          canvas.height = 0;
          page.cleanup();
        }
      }
    } finally {
      await worker.terminate();
    }
  }

  const readablePages = pageTexts.filter(Boolean);
  let limited = limitExtractedFileText(readablePages.join("\n\n"));
  if (pagesNeedingOcr.length > ocrLimit) {
    limited += "\n[सूचना: " + (pagesNeedingOcr.length - ocrLimit) + " स्कैन/चित्र वाले पृष्ठ OCR की सीमा के कारण नहीं पढ़े गए।]";
  }
  if (pdf.numPages > pageLimit) {
    limited += "\n[सूचना: इस PDF के कुल " + pdf.numPages + " पृष्ठ हैं; फिलहाल पहले " + pageLimit + " पृष्ठ पढ़े गए हैं।]";
  }
  if (!readablePages.length) {
    limited += "\n[सूचना: पहले " + pageLimit + " पृष्ठों से पढ़ने योग्य टेक्स्ट नहीं मिला।]";
  }
  return limited;
}

function limitExtractedFileText(value) {
  const text = String(value || "");
  if (text.length <= 8500) return text;
  return text.slice(0, 8500) + "\n[सूचना: इस फाइल का केवल शुरुआती 8,500 अक्षर पढ़े गए हैं। बाकी सामग्री इस संदेश में शामिल नहीं हुई।]";
}

async function extractOneFile(file) {
  const name = file.name.toLowerCase();
  if (
    file.type.startsWith("text/") ||
    /\.(txt|csv|md|json)$/i.test(name)
  ) {
    return limitExtractedFileText(await file.text());
  }
  if (file.type === "application/pdf" || name.endsWith(".pdf")) {
    return await extractPdfText(file);
  }
  if (name.endsWith(".docx")) {
    const mammoth = await loadExternalScript(
      "https://cdn.jsdelivr.net/npm/mammoth@1.9.0/mammoth.browser.min.js", "mammoth"
    );
    const result = await mammoth.extractRawText({ arrayBuffer: await file.arrayBuffer() });
    return limitExtractedFileText(result.value || "");
  }
  if (file.type.startsWith("image/") || /\.(png|jpe?g|webp)$/i.test(name)) {
    const Tesseract = await loadExternalScript(
      "https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.min.js", "Tesseract"
    );
    const worker = await Tesseract.createWorker("eng+hin");
    try {
      const result = await worker.recognize(file);
      return limitExtractedFileText(result.data.text || "");
    } finally {
      await worker.terminate();
    }
  }
  throw new Error(file.name + ": यह फाइल प्रकार समर्थित नहीं है।");
}

async function extractAttachmentsText(files) {
  const output = [];
  let remaining = 9500;
  let skippedFiles = 0;
  for (let index = 0; index < files.length; index++) {
    const file = files[index];
    if (remaining <= 0) {
      skippedFiles = files.length - index;
      break;
    }
    setStatus("फाइल पढ़ी जा रही है: " + file.name);
    const content = await extractOneFile(file);
    const clean = String(content || "").trim();
    if (!clean) {
      output.push("[फाइल: " + file.name + "]\nइस फाइल से पढ़ने योग्य पाठ नहीं मिला।");
      continue;
    }
    const chunk = clean.slice(0, remaining);
    output.push("[फाइल: " + file.name + "]\n" + chunk);
    remaining -= chunk.length;
    if (chunk.length < clean.length) {
      output.push("[सूचना: कुल 9,500 अक्षरों की सीमा के कारण कुछ सामग्री और आगे की फाइलें शामिल नहीं हुईं।]");
      skippedFiles = files.length - index - 1;
      break;
    }
  }
  if (skippedFiles > 0) output.push("[सूचना: " + skippedFiles + " आगे की फाइलें इस संदेश में शामिल नहीं हुईं।]");
  return output.join("\n\n");
}

function openAttachmentDialog() {
  safeDialogOpen($("attachDialog"));
}

function closeAttachmentDialog() {
  $("attachDialog")?.close();
}

function choosePhotos() {
  const input = $("fileInput");
  if (!input) return;

  input.accept = "image/*";
  input.multiple = true;
  input.click();
  closeAttachmentDialog();
}

function chooseFiles() {
  const input = $("fileInput");
  if (!input) return;

  input.accept = ".pdf,.docx,.txt,.csv,.md,.json";
  input.multiple = true;
  input.click();
  closeAttachmentDialog();
}

function openCamera() {
  const input = $("fileInput");
  if (!input) return;

  input.accept = "image/*";
  input.setAttribute("capture", "environment");
  input.multiple = false;
  input.click();
  closeAttachmentDialog();

  setTimeout(() => input.removeAttribute("capture"), 1000);
}

/* ========================================
   WEB SEARCH SWITCH
======================================== */

function toggleWebSearch() {
  const button = $("webToggle");
  if (button) {
    button.classList.remove("active");
    button.setAttribute("aria-pressed", "false");
    button.textContent = "🌐 इंटरनेट खोज: केवल अनुरोध पर";
    button.disabled = true;
    button.title = "सामान्य सवालों पर खोज नहीं होगी। स्पष्ट खोज अनुरोध या ताज़ा जानकारी पर ही खोज होगी।";
  }
  setStatus("सामान्य सवालों पर इंटरनेट खोज बंद है; खोज केवल स्पष्ट अनुरोध या ताज़ा जानकारी पर होगी।");
}

function resizeMessageInput() {
  const input = $("messageInput");
  if (!input) return;

  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, 180) + "px";
}

function handlePromptClick(event) {
  const voiceButton = event.target.closest("[data-voice-action]");
  if (voiceButton?.getAttribute("data-voice-action") === "start") {
    if (window.SarathiVoice?.isActive?.()) {
      setStatus("सारथी से बातचीत पहले से चालू है। बोलिए।");
      return;
    }
    if (typeof window.SarathiVoice?.start === "function") {
      window.SarathiVoice.start();
      return;
    }
    setStatus("आवाज़ की सुविधा अभी उपलब्ध नहीं है। माइक बटन दबाकर कोशिश करें।");
    return;
  }
  const button = event.target.closest("[data-prompt]");
  const prompt = button?.getAttribute("data-prompt");
  if (prompt) sendMessage(prompt);
}


/* ========================================
   EDUCATION HUB — local learner profile + guided study prompts
======================================== */
const STUDY_PROFILE_KEY = "sarathi_ai_study_profile_v1";

function readStudyProfile() {
  try { return JSON.parse(localStorage.getItem(STUDY_PROFILE_KEY) || "{}"); }
  catch { return {}; }
}

function loadStudyProfile() {
  const profile = readStudyProfile();
  const fields = { studyLevel: "level", studyBoard: "board", studySubject: "subject", studyExam: "exam", studyTopic: "topic" };
  for (const [id, key] of Object.entries(fields)) {
    const element = $(id);
    if (element && profile[key]) element.value = profile[key];
  }
}

function runStudyAction(action) {
  const profile = {
    level: $("studyLevel")?.value.trim() || "",
    board: $("studyBoard")?.value.trim() || "",
    subject: $("studySubject")?.value.trim() || "",
    exam: $("studyExam")?.value.trim() || "",
    topic: $("studyTopic")?.value.trim() || ""
  };
  try { localStorage.setItem(STUDY_PROFILE_KEY, JSON.stringify(profile)); }
  catch { setStatus("पढ़ाई की जानकारी डिवाइस में सेव नहीं हो सकी।"); }

  const topic = profile.topic;
  const context = [
    profile.level && "कक्षा/कोर्स: " + profile.level,
    profile.board && "बोर्ड/विश्वविद्यालय: " + profile.board,
    profile.subject && "विषय/पेपर: " + profile.subject,
    profile.exam && "परीक्षा/वर्ष: " + profile.exam,
    topic && "अध्याय/टॉपिक/सवाल: " + topic
  ].filter(Boolean).join("\n");

  const tasks = {
    explain: "मुझे यह विषय शिक्षक की तरह आसान भाषा में चरणबद्ध समझाओ। उदाहरण और अंत में पुनरावर्तन भी दो।",
    notes: "इस विषय के व्यवस्थित, परीक्षा-उपयोगी अध्यायवार नोट्स बनाओ। महत्वपूर्ण परिभाषाएँ और तथ्य शामिल करो।",
    questions: "इस विषय के महत्वपूर्ण अभ्यास प्रश्न बनाओ। प्रश्नों को अंक और कठिनाई के अनुसार बाँटो। किसी प्रश्न के परीक्षा में आने की गारंटी मत देना।",
    quiz: "SARATHI_QUIZ_JSON: मेरे विषय और टॉपिक पर 10 MCQ का टेस्ट बनाओ। केवल वैध JSON लौटाओ, Markdown नहीं। संरचना: {\"title\":\"टेस्ट का नाम\",\"questions\":[{\"question\":\"प्रश्न\",\"options\":[\"A\",\"B\",\"C\",\"D\"],\"answer\":0,\"explanation\":\"कारण\"}]}। answer शून्य-आधारित सही विकल्प संख्या हो। हर प्रश्न के चार विकल्प हों।",
    paper: "इस पाठ्यक्रम के अनुसार अभ्यास के लिए मॉडल प्रश्नपत्र बनाओ। आधिकारिक पुराने पेपर न होने पर इसे स्पष्ट रूप से नमूना बताओ।",
    plan: "मेरे लिए यथार्थवादी पढ़ाई और पुनरावृत्ति योजना बनाओ। विषयों, छोटे अध्ययन सत्रों और अभ्यास को शामिल करो।",
    english: "मुझे अंग्रेजी बिल्कुल शुरुआत से A से Z तक सिखाओ। अक्षर, ध्वनि, उच्चारण, रोजमर्रा के शब्द, छोटे वाक्य और धीरे-धीरे पढ़ना-लिखना सिखाओ। हर चरण पर छोटा अभ्यास कराओ।",
    grammar: "हिंदी और अंग्रेजी व्याकरण की बुनियाद से पढ़ाई कराओ। संज्ञा, सर्वनाम, क्रिया, काल, वचन, लिंग, वाक्य रचना, parts of speech, tenses और उदाहरण समझाओ।",
    writing: "मुझे हिंदी और अंग्रेजी में सही लिखना और बोलना सिखाओ। अक्षर/शब्द से शुरुआत करके वाक्य, अनुच्छेद, आवेदन, पत्र और बातचीत का अभ्यास कराओ। मेरी गलतियाँ विनम्रता से सुधारो।",
    solve: "मेरे दिए सवाल को पहले समझो, जरूरी सूत्र/नियम बताओ और फिर चरण-दर-चरण हल समझाओ। गणना की जाँच भी करो; अगर सवाल अधूरा हो तो जरूरी जानकारी पूछो।",
    flashcards: "इस विषय के जरूरी शब्दों, परिभाषाओं, सूत्रों और तथ्यों के फ्लैशकार्ड बनाओ। पहले एक प्रश्न पूछो, मेरा उत्तर आने पर सही उत्तर और छोटा स्पष्टीकरण दो।",
    paperhelp: "इस परीक्षा के पुराने प्रश्नपत्रों और प्रश्नों का विश्लेषण करने में मदद करो। उपलब्ध आधिकारिक पेपर के स्रोत बताओ; पेपर न मिले तो साफ कहो और नमूना अभ्यास प्रश्न बनाओ।",
    career: "मेरी पढ़ाई और रुचि के अनुसार शिक्षा तथा करियर विकल्प समझाओ। योग्यता, प्रवेश प्रक्रिया, खर्च और आधिकारिक जानकारी के स्रोत बताओ। मेरी उम्र और सुरक्षा का ध्यान रखो।",
    book: "मेरी दी हुई किताब या PDF के उपलब्ध पाठ को अध्यायवार समझने में मदद करो। पहले बताओ कि फाइल की सामग्री वास्तव में पढ़ पा रहे हो या नहीं; न पढ़ पाने पर अनुमान मत लगाओ। कॉपीराइट वाली किताब का पूरा अध्याय न दो, सारांश और समझाइश दो।"
  };
  const prompt = "मेरी पढ़ाई में मदद करो।\n" + (context || "मेरे स्तर के अनुसार पहले जरूरी जानकारी पूछो।") +
    "\nकाम: " + (tasks[action] || tasks.explain) +
    "\nआधिकारिक सिलेबस, परीक्षा तिथि या पुस्तक के तथ्य उपलब्ध स्रोत से सत्यापित करो; जानकारी न हो तो साफ बताओ, अनुमान मत लगाओ।";
  $("educationHub")?.classList.add("hidden");
  $("examCenterToggle")?.setAttribute("aria-expanded", "false");
  sendMessage(prompt);
}

const STUDY_PROGRESS_KEY = "sarathi_ai_study_progress_v1";

function readStudyProgress() {
  try { return JSON.parse(localStorage.getItem(STUDY_PROGRESS_KEY) || '{"sessions":0,"lastDate":""}'); }
  catch { return { sessions: 0, lastDate: "" }; }
}

function renderStudyProgress() {
  const progress = readStudyProgress();
  const count = $("studyProgressCount");
  if (count) count.textContent = String(progress.sessions || 0) + " अध्ययन सत्र पूरे";
  const done = $("studyDoneBtn");
  if (done) {
    const today = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10);
    done.disabled = progress.lastDate === today;
    done.textContent = done.disabled ? "✓ आज का सत्र दर्ज है" : "✓ आज का सत्र पूरा";
  }
}

function bindStudyProgress() {
  renderStudyProgress();
  $("studyDoneBtn")?.addEventListener("click", () => {
    const progress = readStudyProgress();
    const today = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10);
    if (progress.lastDate !== today) {
      progress.sessions = Number(progress.sessions || 0) + 1;
      progress.lastDate = today;
      try { localStorage.setItem(STUDY_PROGRESS_KEY, JSON.stringify(progress)); } catch {}
    }
    renderStudyProgress();
    setStatus("आज का अध्ययन सत्र दर्ज हो गया।");
  });
  $("studyResetBtn")?.addEventListener("click", () => {
    if (!window.confirm("क्या पढ़ाई की प्रगति का रिकॉर्ड रीसेट करना है?")) return;
    localStorage.removeItem(STUDY_PROGRESS_KEY);
    renderStudyProgress();
  });
}

function bindEducationHub() {
  loadStudyProfile();
  $("studyCloseBtn")?.addEventListener("click", () => {
    $("educationHub")?.classList.add("hidden");
    $("messageInput")?.focus();
  });
  $("examCenterMenuBtn")?.addEventListener("click", () => {
    const hub = $("educationHub");
    if (!hub) return;
    hub.classList.remove("hidden");
    closeSidebar();
    hub.scrollIntoView({ behavior: "smooth", block: "start" });
  });
  $("educationHub")?.addEventListener("click", event => {
    const button = event.target.closest("[data-study]");
    if (button) runStudyAction(button.dataset.study);
  });
  const saveProfile = () => {
    const profile = {
      level: $("studyLevel")?.value || "",
      board: $("studyBoard")?.value || "",
      subject: $("studySubject")?.value || "",
      exam: $("studyExam")?.value || "",
      topic: $("studyTopic")?.value || ""
    };
    try { localStorage.setItem(STUDY_PROFILE_KEY, JSON.stringify(profile)); } catch {}
  };
  for (const id of ["studyLevel", "studyBoard", "studySubject", "studyExam"]) {
    $(id)?.addEventListener("change", saveProfile);
  }
  $("studyTopic")?.addEventListener("input", saveProfile);
  $("studyTopic")?.addEventListener("change", saveProfile);
}

/* ========================================
   EVENT LISTENERS
======================================== */

function bindEvents() {
  $("chatForm")?.addEventListener("submit", event => {
    event.preventDefault();
    sendMessage();
  });

  $("newChatBtn")?.addEventListener("click", handleNewChat);
  $("topNewBtn")?.addEventListener("click", handleNewChat);
  $("menuBtn")?.addEventListener("click", toggleSidebar);

  $("settingsBtn")?.addEventListener("click", () => {
    closeMoreMenu();
    openSettings();
  });

  $("settingsForm")?.addEventListener("submit", handleSettingsSubmit);

  $("cancelSettings")?.addEventListener("click", () => {
    $("settingsDialog")?.close();
  });

  $("moreBtn")?.addEventListener("click", toggleMoreMenu);
  $("attachBtn")?.addEventListener("click", openAttachmentDialog);
  $("closeAttach")?.addEventListener("click", closeAttachmentDialog);

  $("cameraOption")?.addEventListener("click", openCamera);
  $("photosOption")?.addEventListener("click", choosePhotos);
  $("filesOption")?.addEventListener("click", chooseFiles);
  $("webToggle")?.addEventListener("click", toggleWebSearch);

  $("messageInput")?.addEventListener("input", resizeMessageInput);
  $("messageInput")?.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      sendMessage();
    }
  });
  $("welcome")?.addEventListener("click", handlePromptClick);
  $("findNext")?.addEventListener("click", findInCurrentChat);

  $("fileInput")?.addEventListener("change", event => {
    addFiles(event.target.files);
    event.target.value = "";
  });

  $("moreMenu")?.addEventListener("click", event => {
    const button = event.target.closest("[data-action]");
    if (!button) return;

    switch (button.dataset.action) {
      case "share":
        shareCurrentChat();
        break;
      case "pin":
        togglePinCurrentChat();
        break;
      case "find":
        openFindDialog();
        break;
      case "new":
        handleNewChat();
        break;
      case "rename":
        renameCurrentChat();
        break;
      case "delete":
        deleteCurrentChat();
        closeMoreMenu();
        break;
      case "settings":
        closeMoreMenu();
        openSettings();
        break;
      case "home":
        window.location.href = new URL("./", window.location.href).href;
        break;
      case "project":
        assignCurrentChatToProject();
        closeMoreMenu();
        break;
      default:
        setStatus("यह विकल्प अभी उपलब्ध नहीं है।");
    }
  });

  document.addEventListener("click", event => {
    const menu = $("moreMenu");
    const button = $("moreBtn");

    if (
      menu &&
      !menu.classList.contains("hidden") &&
      !menu.contains(event.target) &&
      !button?.contains(event.target)
    ) {
      closeMoreMenu();
    }
  });

  document.addEventListener("keydown", event => {
    if (event.key === "Escape") closeMoreMenu();
  });
}

/* ========================================
   START
======================================== */

async function initApp() {
  // लोकल चैट इंटरफ़ेस सर्वर/नेटवर्क लॉगिन से स्वतंत्र खुलेगा।
  // लॉगिन की जाँच संदेश भेजने से पहले getAuthToken(true) में बनी रहती है।
  document.documentElement.style.visibility = "hidden";

  loadChats();
  bindEvents();
  bindEducationHub();
  bindStudyProgress();
  renderHistory();
  renderMessages();
  renderAttachmentPreview();
  showWelcome();

  const settings = getSettings();

  if ($("workerUrl")) $("workerUrl").value = settings.workerUrl || "";
  if ($("assistantName")) $("assistantName").value = settings.assistantName || "सारथी";
  document.documentElement.style.visibility = "visible";
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initApp);
} else {
  initApp();
}
