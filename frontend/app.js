/* global axios */

const API = {
  session: "/api/session",
  chat: "/api/chat",
  assessment: "/api/assessment",
  history: "/api/history",
  suggestions: "/api/suggestions",
  nightStart: "/api/night/start",
  nightNext: "/api/night/next",
  assessQuestions: "/api/assessment/questions",
  resources: "/api/resources",
  diary: "/api/diary",
  counselingInfo: "/api/campus/counseling-info",
};

const $ = (id) => document.getElementById(id);

let sessionId = "";
let selected = {};
let nightMode = false;
let assessMeta = { questions: [], options: [] };

const LS = {
  chats: "lxm_chat_history_v1",
};

function fmtTime(iso) {
  try {
    const d = new Date(iso);
    const hh = String(d.getHours()).padStart(2, "0");
    const mm = String(d.getMinutes()).padStart(2, "0");
    return `${hh}:${mm}`;
  } catch {
    return "";
  }
}

function escapeHtml(s) {
  return String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function renderMarkdownLite(text) {
  // Very small subset: **bold**
  const safe = escapeHtml(text);
  return safe.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/\n/g, "<br/>");
}

function appendMessage(role, content, ts = new Date().toISOString()) {
  const list = $("chatList");
  const wrap = document.createElement("div");
  wrap.className = `msg ${role}`;

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.innerHTML = renderMarkdownLite(content);

  const meta = document.createElement("div");
  meta.className = "meta";
  meta.textContent = fmtTime(ts);

  const inner = document.createElement("div");
  inner.appendChild(bubble);
  inner.appendChild(meta);

  wrap.appendChild(inner);
  list.appendChild(wrap);
  list.scrollTop = list.scrollHeight;
}

function setChips(items) {
  const box = $("chips");
  if (!box) return;
  box.innerHTML = "";
  (items || []).slice(0, 8).forEach((t) => {
    const c = document.createElement("button");
    c.type = "button";
    c.className = "chip";
    c.textContent = t;
    c.addEventListener("click", () => {
      $("chatInput").value = t;
      $("chatInput").focus();
    });
    box.appendChild(c);
  });
}

function setTab(tab) {
  const tabChat = $("tabChat");
  const tabAssess = $("tabAssess");
  const tabResources = $("tabResources");
  const tabDiary = $("tabDiary");
  const tabHistory = $("tabHistory");
  const viewChat = $("viewChat");
  const viewAssess = $("viewAssess");
  const viewResources = $("viewResources");
  const viewDiary = $("viewDiary");
  const viewHistory = $("viewHistory");

  const isChat = tab === "chat";
  const isAssess = tab === "assess";
  const isRes = tab === "resources";
  const isDiary = tab === "diary";
  const isHist = tab === "history";

  tabChat.classList.toggle("tabActive", isChat);
  tabAssess.classList.toggle("tabActive", isAssess);
  tabResources.classList.toggle("tabActive", isRes);
  tabDiary.classList.toggle("tabActive", isDiary);
  tabHistory.classList.toggle("tabActive", isHist);

  viewChat.classList.toggle("viewActive", isChat);
  viewAssess.classList.toggle("viewActive", isAssess);
  viewResources.classList.toggle("viewActive", isRes);
  viewDiary.classList.toggle("viewActive", isDiary);
  viewHistory.classList.toggle("viewActive", isHist);
}

async function ensureSession() {
  if (sessionId) return sessionId;
  const r = await axios.post(API.session, {});
  sessionId = r.data.session_id;
  return sessionId;
}

async function startNewSession() {
  sessionId = "";
  selected = {};
  nightMode = false;
  $("chatList").innerHTML = "";
  $("chatInput").value = "";
  hideReport();
  await loadAssessmentQuestions();
  resetAssessmentUI();
  await ensureSession();
  await primeAssistant();
  await refreshSuggestions();
  await refreshResources();
  await refreshCounselInfo();
}

async function primeAssistant() {
  // Trigger assistant greeting with an empty message, then hide user empty line locally.
  const sid = await ensureSession();
  const r = await axios.post(API.chat, { session_id: sid, message: "我想先从这里开始" });
  const msgs = r.data.messages || [];
  // Render only assistant messages from last batch.
  const lastTwo = msgs.slice(-2);
  lastTwo.forEach((m) => {
    if (m.role === "assistant") appendMessage("assistant", m.content, m.ts);
  });
}

async function refreshSuggestions() {
  const sid = await ensureSession();
  try {
    const r = await axios.get(API.suggestions, { params: { session_id: sid } });
    setChips(r.data.suggestions || []);
  } catch {
    setChips([]);
  }
}

function readLocalChats() {
  try {
    const raw = localStorage.getItem(LS.chats);
    const arr = JSON.parse(raw || "[]");
    return Array.isArray(arr) ? arr : [];
  } catch {
    return [];
  }
}

function writeLocalChats(items) {
  localStorage.setItem(LS.chats, JSON.stringify(items || []));
}

function saveCurrentChatToLocal() {
  const list = [];
  document.querySelectorAll("#chatList .msg").forEach((node) => {
    const role = node.classList.contains("assistant") ? "assistant" : "user";
    const bubble = node.querySelector(".bubble");
    const content = bubble ? bubble.textContent : "";
    list.push({ role, content, ts: new Date().toISOString() });
  });
  const all = readLocalChats();
  all.unshift({ id: crypto.randomUUID(), saved_at: new Date().toISOString(), items: list });
  writeLocalChats(all.slice(0, 30));
}

function renderHistory() {
  const box = $("historyList");
  const all = readLocalChats();
  box.innerHTML = "";
  if (!all.length) {
    box.innerHTML = "<div class=\"reportSummary\">暂无本地历史。你可以在聊天页点击“保存”。</div>";
    return;
  }
  all.forEach((h) => {
    const div = document.createElement("div");
    div.className = "diaryItem";
    const when = new Date(h.saved_at).toLocaleString();
    div.innerHTML = `<div class="diaryHead"><div class="diaryDate">${escapeHtml(when)}</div><div class="diaryMood">点击回放</div></div>`;
    div.addEventListener("click", () => {
      $("chatList").innerHTML = "";
      (h.items || []).forEach((m) => appendMessage(m.role, m.content, m.ts));
      setTab("chat");
    });
    box.appendChild(div);
  });
}

async function sendChat() {
  const input = $("chatInput");
  const text = (input.value || "").trim();
  if (!text) return;
  input.value = "";

  appendMessage("user", text);
  const sid = await ensureSession();
  try {
    if (nightMode) {
      const r = await axios.post(API.nightNext, { session_id: sid, answer: text });
      if (r.data.done) {
        appendMessage("assistant", r.data.message, new Date().toISOString());
        nightMode = false;
      } else {
        appendMessage("assistant", r.data.question, new Date().toISOString());
      }
      await refreshSuggestions();
      return;
    }

    const r = await axios.post(API.chat, { session_id: sid, message: text });
    appendMessage("assistant", r.data.reply, new Date().toISOString());
    setChips(r.data.suggestions || []);
  } catch (e) {
    appendMessage("assistant", "我在的。刚刚连接有点不稳定，我们再试一次也可以。", new Date().toISOString());
  }
}

function buildOptions(container, qKey) {
  const opts = assessMeta.options || [];
  container.innerHTML = "";
  opts.forEach((o) => {
    const btn = document.createElement("div");
    btn.className = "opt";
    btn.textContent = o.label;
    btn.setAttribute("role", "button");
    btn.setAttribute("tabindex", "0");
    btn.addEventListener("click", () => {
      selected[qKey] = o.value;
      syncQuestionUI(qKey);
    });
    btn.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        selected[qKey] = o.value;
        syncQuestionUI(qKey);
      }
    });
    container.appendChild(btn);
  });
}

function syncQuestionUI(qKey) {
  const blocks = document.querySelectorAll(`.qOptions[data-q="${qKey}"] .opt`);
  blocks.forEach((el, idx) => {
    const value = (assessMeta.options || [])[idx]?.value;
    el.classList.toggle("optActive", selected[qKey] === value);
  });
}

async function loadAssessmentQuestions() {
  try {
    const r = await axios.get(API.assessQuestions);
    assessMeta = { questions: r.data.questions || [], options: r.data.options || [] };
    const box = $("assessQuestions");
    box.innerHTML = "";
    assessMeta.questions.forEach((q, i) => {
      const wrap = document.createElement("div");
      wrap.className = "q";
      wrap.innerHTML = `<div class="qTitle">${i + 1}. ${escapeHtml(q.text)}</div><div class="qOptions" data-q="${q.key}"></div>`;
      box.appendChild(wrap);
    });
  } catch {
    assessMeta = { questions: [], options: [] };
  }
}

function resetAssessmentUI() {
  selected = {};
  document.querySelectorAll(".qOptions").forEach((c) => {
    const qKey = c.getAttribute("data-q");
    buildOptions(c, qKey);
    syncQuestionUI(qKey);
  });
}

function showReport(report) {
  $("report").classList.remove("hidden");
  $("reportSummary").textContent = `${report.title}：${report.interpretation || report.summary || ""}`;
  const dims = report.overall?.dims || report.overall || {};
  $("scoreAnxiety").textContent = `${dims.anxiety?.score ?? "-"}（${zhLevel(dims.anxiety?.level)}）`;
  $("scoreStress").textContent = `${dims.stress?.score ?? "-"}（${zhLevel(dims.stress?.level)}）`;
  $("scoreMood").textContent = `${dims.mood?.score ?? "-"}（${zhLevel(dims.mood?.level)}）`;

  const ul = $("reportSuggestions");
  ul.innerHTML = "";
  (report.actions || report.suggestions || []).forEach((s) => {
    const li = document.createElement("li");
    li.textContent = s;
    ul.appendChild(li);
  });
}

function hideReport() {
  $("report").classList.add("hidden");
}

function zhLevel(lv) {
  if (lv === "high") return "偏高";
  if (lv === "mid") return "中等";
  return "偏低";
}

function validateAnswers() {
  const keys = Array.from({ length: 12 }, (_, i) => `q${i + 1}`);
  const missing = keys.filter((k) => typeof selected[k] !== "number");
  return missing;
}

async function submitAssessment(ev) {
  ev.preventDefault();
  const missing = validateAnswers();
  if (missing.length) {
    appendMessage("assistant", "我在的。测评还差一点点：请把每一题都选一个选项，我们再一起看看结果，好吗？");
    setTab("assess");
    return;
  }
  const sid = await ensureSession();
  try {
    const r = await axios.post(API.assessment, { session_id: sid, answers: selected });
    const report = r.data.report;
    showReport(report);

    // Auto linkage: push assistant message into chat list.
    appendMessage("assistant", r.data.auto_message, new Date().toISOString());
    await refreshResources(r.data.recommend_resources || []);
    setTab("chat");
  } catch (e) {
    appendMessage("assistant", "我在的。刚刚提交测评时连接有点不稳定，我们可以再试一次。");
  }
}

async function startNightFlow() {
  const sid = await ensureSession();
  try {
    nightMode = true;
    const r = await axios.post(API.nightStart, { session_id: sid });
    appendMessage("assistant", r.data.question, new Date().toISOString());
  } catch {
    nightMode = false;
    appendMessage("assistant", "我在的。刚刚开始晚间问答时连接有点不稳定，我们可以再试一次。");
  }
}

function renderResourceItem(r) {
  const title = escapeHtml(r.title || "");
  const scene = escapeHtml(r.scene || "");
  const type = escapeHtml(r.type || "");
  const url = r.url ? `<a class="resLink" href="${escapeHtml(r.url)}" target="_blank" rel="noopener">打开资源</a>` : "";
  const content = r.content ? `<div class="resContent">${escapeHtml(r.content)}</div>` : "";
  return `<div class="resItem"><div class="resTitle">${title}</div><div class="resMeta">适用场景：${scene} · 类型：${type}</div>${url}${content}</div>`;
}

async function refreshResources(recommendedIds) {
  const sid = await ensureSession();
  try {
    const r = await axios.get(API.resources, { params: { session_id: sid } });
    const recBox = $("resourcesRecommended");
    const allBox = $("resourcesAll");
    const miniBox = $("reportResources");
    const recommended = r.data.recommended || [];
    const items = r.data.items || [];
    recBox.innerHTML = recommended.map(renderResourceItem).join("");
    allBox.innerHTML = items.map(renderResourceItem).join("");
    miniBox.innerHTML = recommended.slice(0, 3).map(renderResourceItem).join("");
  } catch {
    // ignore
  }
}

async function refreshCounselInfo() {
  try {
    const r = await axios.get(API.counselingInfo);
    const info = r.data.info || {};
    const line = `${info.name || "校内心理咨询中心"} · ${info.hours || ""} · ${info.location || ""}`;
    $("counselInfoInline").textContent = line.trim();
  } catch {
    $("counselInfoInline").textContent = "校内心理咨询中心入口（可对接）";
  }
}

async function refreshDiaryList() {
  try {
    const r = await axios.get(API.diary);
    const box = $("diaryList");
    const items = r.data.items || [];
    box.innerHTML = "";
    if (!items.length) {
      box.innerHTML = "<div class=\"reportSummary\">暂无日记记录。</div>";
      return;
    }
    items
      .slice()
      .reverse()
      .forEach((it) => {
        const div = document.createElement("div");
        div.className = "diaryItem";
        const entryId = String(it.id || "");
        div.innerHTML = `<div class="diaryHead"><div class="diaryDate">${escapeHtml(it.date || it.ts || "")}</div><div class="diaryHeadRight"><div class="diaryMood">${escapeHtml(it.mood || "")}</div><button class="btn btnGhost diaryDeleteBtn" type="button" data-id="${escapeHtml(entryId)}">删除</button></div></div><div class="diaryText">${escapeHtml(it.content || "")}</div>`;
        box.appendChild(div);
      });

    box.querySelectorAll(".diaryDeleteBtn").forEach((btn) => {
      btn.addEventListener("click", async (ev) => {
        ev.preventDefault();
        const id = btn.getAttribute("data-id") || "";
        await deleteDiaryEntry(id);
      });
    });
  } catch {
    // ignore
  }
}

async function deleteDiaryEntry(entryId) {
  const id = String(entryId || "").trim();
  if (!id) return;
  try {
    await axios.delete(`${API.diary}/${encodeURIComponent(id)}`);
    $("diaryFeedback").textContent = "这条日记已删除。";
    await refreshDiaryList();
  } catch {
    $("diaryFeedback").textContent = "我在的。删除日记时连接有点不稳定，我们可以再试一次。";
  }
}

async function saveDiary() {
  const date = $("diaryDate").value || new Date().toISOString().slice(0, 10);
  const mood = $("diaryMood").value || "";
  const content = ($("diaryContent").value || "").trim();
  if (!content) {
    $("diaryFeedback").textContent = "我在的。你可以先写一句“我今天有点……”，也可以。";
    return;
  }
  try {
    const r = await axios.post(API.diary, { date, mood, content });
    $("diaryFeedback").textContent = r.data.ai_feedback || "我在的。";
    $("diaryContent").value = "";
    await refreshDiaryList();
  } catch {
    $("diaryFeedback").textContent = "我在的。刚刚保存日记时连接有点不稳定，我们可以再试一次。";
  }
}

function bindEvents() {
  $("tabChat").addEventListener("click", () => setTab("chat"));
  $("tabAssess").addEventListener("click", () => setTab("assess"));
  $("tabResources").addEventListener("click", async () => {
    setTab("resources");
    await refreshResources();
  });
  $("tabDiary").addEventListener("click", async () => {
    setTab("diary");
    await refreshDiaryList();
  });
  $("tabHistory").addEventListener("click", () => {
    setTab("history");
    renderHistory();
  });

  $("sendBtn").addEventListener("click", sendChat);
  $("chatInput").addEventListener("keydown", (ev) => {
    if (ev.key === "Enter" && !ev.shiftKey) {
      ev.preventDefault();
      sendChat();
    }
  });

  $("assessForm").addEventListener("submit", submitAssessment);
  $("assessResetBtn").addEventListener("click", () => {
    hideReport();
    resetAssessmentUI();
  });
  $("newSessionBtn").addEventListener("click", startNewSession);
  $("nightBtn").addEventListener("click", () => {
    setTab("chat");
    startNightFlow();
  });

  $("saveChatBtn").addEventListener("click", () => {
    saveCurrentChatToLocal();
    appendMessage("assistant", "我已经把这段聊天保存在你的本地设备里了。你也可以随时在“历史聊天（本地）”里查看或清除。");
  });
  $("historyClearBtn").addEventListener("click", () => {
    localStorage.removeItem(LS.chats);
    renderHistory();
  });

  $("diarySaveBtn").addEventListener("click", saveDiary);
  $("diaryRefreshBtn").addEventListener("click", refreshDiaryList);

  $("counselBtn").addEventListener("click", async () => {
    setTab("chat");
    appendMessage("assistant", "这是校内心理咨询中心对接入口（预留）。如果你愿意，我可以把你现在的需求整理成一句更容易开口的描述，帮助你预约时更轻松。");
  });
}

async function boot() {
  await loadAssessmentQuestions();
  resetAssessmentUI();
  bindEvents();
  await startNewSession();
}

boot();
