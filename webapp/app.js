const tg = window.Telegram?.WebApp;
if (tg) {
  tg.ready();
  tg.expand();
  tg.setHeaderColor("secondary_bg_color");
}

const state = {
  filter: "all",
  search: "",
  offset: 0,
  limit: 40,
  loading: false,
  hasMore: true,
};

const messagesList = document.getElementById("messagesList");
const loadMoreBtn = document.getElementById("loadMore");
const searchInput = document.getElementById("searchInput");
const statsBar = {
  total: document.getElementById("statTotal"),
  deleted: document.getElementById("statDeleted"),
  edited: document.getElementById("statEdited"),
};

function getHeaders() {
  const headers = { "Content-Type": "application/json" };
  if (tg?.initData) {
    headers["X-Telegram-Init-Data"] = tg.initData;
  }
  return headers;
}

async function fetchStats() {
  try {
    const res = await fetch("/api/stats", { headers: getHeaders() });
    if (!res.ok) throw new Error("stats error");
    const data = await res.json();
    const s = data.stats;
    statsBar.total.textContent = `${s.total} сообщ.`;
    statsBar.deleted.textContent = `🗑 ${s.deleted}`;
    statsBar.edited.textContent = `✏️ ${s.edited}`;
  } catch (e) {
    console.error(e);
  }
}

function formatDate(iso) {
  if (!iso) return "";
  try {
    const d = new Date(iso);
    return d.toLocaleString("ru-RU", {
      day: "2-digit",
      month: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso.slice(0, 16);
  }
}

function typeLabel(type) {
  const map = {
    photo: "📷 Фото",
    video: "🎬 Видео",
    video_note: "📹 Кружок",
    voice: "🎤 Голосовое",
    audio: "🎵 Аудио",
    document: "📄 Документ",
    sticker: "🎗 Стикер",
    animation: "🖼 GIF",
    text: "",
  };
  return map[type] || type || "";
}

function renderMessage(m) {
  const classes = ["msg"];
  if (m.is_deleted) classes.push("deleted");
  else if (m.is_edited) classes.push("edited");

  const badges = [];
  if (m.is_deleted) badges.push('<span class="badge badge-deleted">удалено</span>');
  if (m.is_edited) badges.push('<span class="badge badge-edited">правка</span>');
  if (m.file_id) badges.push('<span class="badge badge-media">медиа</span>');
  if (m.is_view_once) badges.push('<span class="badge badge-viewonce">view once</span>');

  const text = m.text || m.caption || "";
  const typeInfo = typeLabel(m.content_type);

  let oldBlock = "";
  if (m.is_edited && m.original_text) {
    oldBlock = `
      <div class="msg-old">
        <div class="msg-old-label">Было</div>
        ${escapeHtml(m.original_text).slice(0, 300)}
      </div>`;
  }

  return `
    <div class="${classes.join(" ")}">
      <div class="msg-header">
        <div class="msg-name">${escapeHtml(m.from_user_name || "Unknown")}</div>
        <div class="msg-meta">
          ${badges.join("")}
          <span>${formatDate(m.date)}</span>
        </div>
      </div>
      ${text ? `<div class="msg-text">${escapeHtml(text)}</div>` : ""}
      ${typeInfo && !text ? `<div class="msg-type">${typeInfo}</div>` : ""}
      ${typeInfo && text ? `<div class="msg-type">${typeInfo}</div>` : ""}
      ${oldBlock}
    </div>`;
}

function escapeHtml(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function loadMessages(reset = false) {
  if (state.loading) return;
  state.loading = true;

  if (reset) {
    state.offset = 0;
    state.hasMore = true;
    messagesList.innerHTML = '<div class="loading">Загрузка...</div>';
  }

  try {
    const params = new URLSearchParams({
      limit: state.limit,
      offset: state.offset,
      filter: state.filter,
    });
    if (state.search) params.set("search", state.search);

    const res = await fetch(`/api/messages?${params}`, { headers: getHeaders() });
    if (!res.ok) {
      if (res.status === 403) {
        messagesList.innerHTML = '<div class="empty">Доступ только для владельца бота</div>';
        loadMoreBtn.style.display = "none";
        return;
      }
      throw new Error("load error");
    }

    const data = await res.json();
    const msgs = data.messages || [];

    if (reset) messagesList.innerHTML = "";

    if (msgs.length === 0 && state.offset === 0) {
      messagesList.innerHTML = '<div class="empty">Сообщений пока нет</div>';
      state.hasMore = false;
    } else {
      messagesList.insertAdjacentHTML("beforeend", msgs.map(renderMessage).join(""));
      state.offset += msgs.length;
      state.hasMore = msgs.length >= state.limit;
    }

    loadMoreBtn.style.display = state.hasMore ? "block" : "none";
  } catch (e) {
    console.error(e);
    if (reset) {
      messagesList.innerHTML = '<div class="empty">Ошибка загрузки</div>';
    }
  } finally {
    state.loading = false;
  }
}

// Filters
document.querySelectorAll(".filter").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".filter").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.filter = btn.dataset.filter;
    loadMessages(true);
  });
});

// Search
let searchTimer;
searchInput.addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    state.search = searchInput.value.trim();
    loadMessages(true);
  }, 350);
});

loadMoreBtn.addEventListener("click", () => loadMessages(false));

// Init
fetchStats();
loadMessages(true);
