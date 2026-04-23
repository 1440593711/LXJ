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
  auth: "lxm_auth_v1",
};

const MINDFUL_AUDIO_FALLBACK_SOURCES = [
  "https://www.orangefreesounds.com/wp-content/uploads/2016/02/Meditation-music-free.mp3",
  "https://cdn.jsdelivr.net/npm/sample-audio-files@1.0.7/media/Justice_Genesis_first_30_seconds_tight.wav",
];

const AUTH_DEMO = {
  username: "student",
  password: "123456",
};

let appBootstrapped = false;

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
  const scaleNote = report.standard_scale_note ? `（${report.standard_scale_note}）` : "";
  $("reportSummary").textContent = `${report.title}：${report.interpretation || report.summary || ""}${scaleNote}`;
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
  const keys = (assessMeta.questions || []).map((q) => q.key).filter(Boolean);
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

function renderResourceItem(r, opts = {}) {
  const showVinylPlayer = Boolean(opts.showVinylPlayer);
  const title = escapeHtml(r.title || "");
  const scene = escapeHtml(r.scene || "");
  const type = escapeHtml(r.type || "");
  const url = r.url ? `<a class="resLink" href="${escapeHtml(r.url)}" target="_blank" rel="noopener">打开资源</a>` : "";
  const content = r.content ? `<div class="resContent">${escapeHtml(r.content)}</div>` : "";
  const isMindfulAudio = (r.id || "") === "mindful-breathing-audio" && showVinylPlayer;
  const vinylPlayer = isMindfulAudio
    ? `<div class="vinylPlayerWrap">
        <button class="vinylPlayer" type="button" data-audio-url="${escapeHtml(r.url || "")}" data-resource-id="${escapeHtml(r.id || "")}" aria-label="播放或暂停正念呼吸音频">
          <span class="vinylDisc">
            <span class="vinylGroove"></span>
            <span class="vinylCenter"></span>
          </span>
          <span class="vinylArm"></span>
          <span class="vinylHint">点击播放 / 暂停</span>
        </button>
        <div class="vinylControls">
          <div class="vinylTimeRow">
            <span class="vinylTimeCurrent">00:00</span>
            <input class="vinylProgress" type="range" min="0" max="100" value="0" step="1" aria-label="播放进度" />
            <span class="vinylTimeTotal">00:00</span>
          </div>
          <div class="vinylVolumeRow">
            <span class="vinylVolumeLabel">音量</span>
            <input class="vinylVolume" type="range" min="0" max="100" value="70" step="1" aria-label="音量调节" />
          </div>
        </div>
      </div>`
    : "";
  return `<div class="resItem"><div class="resTitle">${title}</div><div class="resMeta">适用场景：${scene} · 类型：${type}</div>${url}${content}${vinylPlayer}</div>`;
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
    const mindfulAudioItem = items.find((it) => (it.id || "") === "mindful-breathing-audio");
    const recommendedPinned = [
      ...(mindfulAudioItem ? [mindfulAudioItem] : []),
      ...recommended.filter((it) => (it.id || "") !== "mindful-breathing-audio"),
    ];
    recBox.innerHTML = recommendedPinned
      .map((item, idx) => renderResourceItem(item, { showVinylPlayer: idx === 0 }))
      .join("");
    allBox.innerHTML = items.map((item) => renderResourceItem(item)).join("");
    miniBox.innerHTML = recommended.slice(0, 3).map((item) => renderResourceItem(item)).join("");
    bindMindfulAudioPlayer(recBox);
  } catch {
    // ignore
  }
}

function bindMindfulAudioPlayer(container) {
  const playerBtn = container.querySelector(".vinylPlayer");
  if (!playerBtn) return;
  const hint = playerBtn.querySelector(".vinylHint");
  const progress = container.querySelector(".vinylProgress");
  const volume = container.querySelector(".vinylVolume");
  const timeCurrent = container.querySelector(".vinylTimeCurrent");
  const timeTotal = container.querySelector(".vinylTimeTotal");
  const primaryUrl = String(playerBtn.getAttribute("data-audio-url") || "").trim();
  const resourceId = String(playerBtn.getAttribute("data-resource-id") || "").trim();
  const sources =
    resourceId === "mindful-breathing-audio"
      ? MINDFUL_AUDIO_FALLBACK_SOURCES
      : [...(primaryUrl ? [primaryUrl] : []), ...MINDFUL_AUDIO_FALLBACK_SOURCES];
  if (!sources.length) return;

  let sourceIdx = 0;
  const audio = new Audio();
  audio.preload = "none";
  audio.src = sources[sourceIdx];
  audio.volume = 0.7;

  function fmtDuration(sec) {
    if (!Number.isFinite(sec) || sec < 0) return "00:00";
    const total = Math.floor(sec);
    const mm = String(Math.floor(total / 60)).padStart(2, "0");
    const ss = String(total % 60).padStart(2, "0");
    return `${mm}:${ss}`;
  }

  playerBtn.addEventListener("click", async () => {
    if (audio.paused) {
      try {
        await audio.play();
        playerBtn.classList.add("isPlaying");
        if (hint) hint.textContent = "正在播放，点击暂停";
      } catch {
        // no-op: playback errors will be handled by audio error fallback
      }
      return;
    }
    audio.pause();
  });

  if (volume) {
    volume.addEventListener("input", () => {
      const nextVol = Number(volume.value) / 100;
      audio.volume = Math.max(0, Math.min(1, nextVol));
    });
  }

  if (progress) {
    progress.addEventListener("input", () => {
      if (!Number.isFinite(audio.duration) || audio.duration <= 0) return;
      const next = (Number(progress.value) / 100) * audio.duration;
      audio.currentTime = Math.max(0, Math.min(audio.duration, next));
    });
  }

  audio.addEventListener("loadedmetadata", () => {
    if (timeTotal) timeTotal.textContent = fmtDuration(audio.duration);
    if (timeCurrent) timeCurrent.textContent = fmtDuration(audio.currentTime);
  });

  audio.addEventListener("timeupdate", () => {
    if (timeCurrent) timeCurrent.textContent = fmtDuration(audio.currentTime);
    if (progress && Number.isFinite(audio.duration) && audio.duration > 0) {
      progress.value = String(Math.floor((audio.currentTime / audio.duration) * 100));
    }
  });

  audio.addEventListener("error", async () => {
    if (sourceIdx >= sources.length - 1) {
      playerBtn.classList.remove("isPlaying");
      if (hint) hint.textContent = "音频加载失败，请稍后再试";
      return;
    }
    sourceIdx += 1;
    audio.src = sources[sourceIdx];
    try {
      await audio.play();
      playerBtn.classList.add("isPlaying");
      if (hint) hint.textContent = "已切换备用音源，点击暂停";
    } catch {
      // allow next error event to continue fallback chain
    }
  });

  audio.addEventListener("pause", () => {
    playerBtn.classList.remove("isPlaying");
    if (hint) hint.textContent = "点击播放 / 暂停";
  });
  audio.addEventListener("ended", () => {
    playerBtn.classList.remove("isPlaying");
    audio.currentTime = 0;
    if (progress) progress.value = "0";
    if (timeCurrent) timeCurrent.textContent = "00:00";
    if (hint) hint.textContent = "点击播放 / 暂停";
  });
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

function tsToMillis(value) {
  const t = new Date(value || "").getTime();
  return Number.isFinite(t) ? t : Date.now();
}

function clamp01(v) {
  return Math.max(0, Math.min(1, v));
}

function scoreDiaryEntry(entry) {
  const moodMap = {
    开心:90,
    平静: 80,
    焦虑: 38,
    压力大: 52,
    低落: 72,
    烦躁: 35,
    委屈: 33,
    孤独: 30,
  };
  const content = String(entry.content || "");
  const positiveWords = ["轻松", "放松", "好转", "平静", "开心", "希望", "稳定", "踏实", "谢谢"];
  const negativeWords = ["焦虑", "紧张", "难受", "崩溃", "失眠", "害怕", "烦躁", "压抑", "绝望", "痛苦"];
  let bonus = 0;
  positiveWords.forEach((w) => {
    if (content.includes(w)) bonus += 4;
  });
  negativeWords.forEach((w) => {
    if (content.includes(w)) bonus -= 4;
  });
  const base = moodMap[entry.mood] ?? 50;
  return Math.max(5, Math.min(95, base + bonus));
}

function scoreChatSnapshot(chatRecord) {
  const items = Array.isArray(chatRecord.items) ? chatRecord.items : [];
  const userText = items
    .filter((m) => m.role === "user")
    .map((m) => String(m.content || ""))
    .join(" ");
  if (!userText.trim()) return 50;
  const positiveWords = ["谢谢", "好些", "轻松", "舒服", "可以", "稳定", "睡着", "有帮助"];
  const negativeWords = ["焦虑", "紧张", "难受", "崩溃", "睡不着", "害怕", "压抑", "痛苦", "烦"];
  let delta = 0;
  positiveWords.forEach((w) => {
    if (userText.includes(w)) delta += 5;
  });
  negativeWords.forEach((w) => {
    if (userText.includes(w)) delta -= 5;
  });
  return Math.max(8, Math.min(92, 50 + delta));
}

function buildMindTrendPoints(diaryItems) {
  const points = [];
  (diaryItems || []).forEach((entry) => {
    points.push({
      ts: tsToMillis(entry.ts || entry.date),
      value: scoreDiaryEntry(entry),
      source: "日记",
      label: entry.mood || "未标注",
    });
  });
  readLocalChats().forEach((chat) => {
    points.push({
      ts: tsToMillis(chat.saved_at),
      value: scoreChatSnapshot(chat),
      source: "聊天",
      label: "本地保存",
    });
  });
  return points.sort((a, b) => a.ts - b.ts).slice(-20);
}

function renderMindTrend(diaryItems) {
  const svg = $("mindTrendSvg");
  const legend = $("mindTrendLegend");
  if (!svg || !legend) return;

  const points = buildMindTrendPoints(diaryItems);
  if (!points.length) {
    svg.innerHTML = "";
    legend.textContent = "暂无可视化数据。保存日记或在聊天页点击“保存”后，这里会生成你的心灵变化曲线。";
    return;
  }

  const w = 680;
  const h = 240;
  const p = 26;
  const minV = 0;
  const maxV = 100;
  const minT = points[0].ts;
  const maxT = points[points.length - 1].ts;
  const spanT = Math.max(1, maxT - minT);
  const toX = (t) => p + ((t - minT) / spanT) * (w - p * 2);
  const toY = (v) => h - p - clamp01((v - minV) / (maxV - minV)) * (h - p * 2);

  const coords = points.map((pt) => ({ ...pt, x: toX(pt.ts), y: toY(pt.value) }));

  // 只有当点数大于等于3时才画连线，否则不画线（避免只有两个点时画长线）
  let pathD = "";
  if (coords.length >= 3) {
    pathD = coords.map((c, i) => `${i === 0 ? "M" : "L"} ${c.x.toFixed(2)} ${c.y.toFixed(2)}`).join(" ");
  }

  let yGrid = "";
  [20, 40, 60, 80].forEach((v) => {
    const y = toY(v);
    yGrid += `<line x1="${p}" y1="${y}" x2="${w - p}" y2="${y}" stroke="#ecdccf" stroke-width="1" stroke-dasharray="4 4"></line>`;
    yGrid += `<text x="${p - 6}" y="${y + 4}" text-anchor="end" font-size="10" fill="#9a7e68">${v}</text>`;
  });

  const dots = coords
    .map((c) => {
      const color = c.source === "日记" ? "#b5784f" : "#7b9ab5";
      const title = `${new Date(c.ts).toLocaleDateString()} ${c.source} ${c.label}：${Math.round(c.value)}`;
      return `<circle cx="${c.x}" cy="${c.y}" r="4.5" fill="${color}" stroke="#fff" stroke-width="2"><title>${escapeHtml(title)}</title></circle>`;
    })
    .join("");

  svg.innerHTML = `
    <rect x="0" y="0" width="${w}" height="${h}" fill="transparent"></rect>
    ${yGrid}
    <path d="${pathD}" fill="none" stroke="#d28f60" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"></path>
    ${dots}
  `;

  const latest = coords[coords.length - 1];
  const trend = coords.length >= 2 ? latest.value - coords[coords.length - 2].value : 0;
  const trendText = trend > 2 ? "最近状态在回升" : trend < -2 ? "最近状态有些下滑" : "最近状态相对平稳";
  legend.textContent = `最近记录：${Math.round(latest.value)} / 100，${trendText}。说明：日记点为棕色，聊天点为蓝色，分值用于自我观察，不代表医学诊断。`;
}

async function refreshDiaryList() {
  try {
    const r = await axios.get(API.diary);
    const box = $("diaryList");
    const items = r.data.items || [];
    box.innerHTML = "";
    if (!items.length) {
      box.innerHTML = "<div class=\"reportSummary\">暂无日记记录。</div>";
      renderMindTrend(items);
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
    renderMindTrend(items);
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
  $("logoutBtn").addEventListener("click", () => {
    localStorage.removeItem(LS.auth);
    showLoginView();
  });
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

function showAppView() {
  $("loginView").classList.add("authHidden");
  $("appRoot").classList.remove("authHidden");
}

function showLoginView() {
  $("appRoot").classList.add("authHidden");
  $("loginView").classList.remove("authHidden");
}

function isLoggedIn() {
  return Boolean(localStorage.getItem(LS.auth));
}

function bindLoginEvents() {
  const form = $("loginForm");
  if (!form) return;
  form.addEventListener("submit", (ev) => {
    ev.preventDefault();
    const username = ($("loginUsername").value || "").trim();
    const password = ($("loginPassword").value || "").trim();
    const feedback = $("loginFeedback");
    if (!username || !password) {
      feedback.textContent = "请填写账号和密码。";
      return;
    }
    if (username !== AUTH_DEMO.username || password !== AUTH_DEMO.password) {
      feedback.textContent = "账号或密码不正确，请重试。";
      return;
    }
    localStorage.setItem(LS.auth, JSON.stringify({ username, ts: new Date().toISOString() }));
    feedback.textContent = "";
    showAppView();
    if (!appBootstrapped) {
      boot().catch(() => {
        feedback.textContent = "初始化失败，请刷新后重试。";
        showLoginView();
      });
      return;
    }
    startNewSession();
  });
}

async function boot() {
  if (appBootstrapped) return;
  appBootstrapped = true;
  await loadAssessmentQuestions();
  resetAssessmentUI();
  bindEvents();
  await startNewSession();
}

bindLoginEvents();
if (isLoggedIn()) {
  showAppView();
  boot();
} else {
  showLoginView();
}
