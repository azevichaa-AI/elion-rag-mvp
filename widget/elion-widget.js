(function () {
  const API_URL = window.ELION_API_URL || "http://localhost:8000/api/chat";

  const css = `
  #elion-root { position: fixed; right: 24px; bottom: 24px; z-index: 999999; font-family: system-ui, -apple-system, Segoe UI, sans-serif; }
  #elion-button { width: 64px; height: 64px; border-radius: 50%; border: none; background: #1d4ed8; color: white; font-weight: 700; box-shadow: 0 12px 30px rgba(0,0,0,.22); cursor: pointer; }
  #elion-panel { display:none; width: 380px; max-width: calc(100vw - 32px); height: 560px; max-height: calc(100vh - 120px); background: #fff; border: 1px solid #dbe4f0; border-radius: 20px; box-shadow: 0 18px 50px rgba(15,23,42,.22); overflow: hidden; }
  #elion-header { padding: 16px; background: linear-gradient(135deg,#1d4ed8,#0f766e); color:white; }
  #elion-header h3 { margin:0; font-size: 18px; }
  #elion-header p { margin:4px 0 0; font-size: 13px; opacity:.9; }
  #elion-messages { height: 390px; overflow:auto; padding: 14px; background:#f8fafc; }
  .elion-msg { margin: 0 0 12px; padding: 10px 12px; border-radius: 14px; font-size: 14px; line-height: 1.35; }
  .elion-user { background:#dbeafe; margin-left: 34px; }
  .elion-bot { background:white; border:1px solid #e2e8f0; margin-right: 18px; }
  .elion-meta { margin-top:8px; font-size:12px; color:#64748b; }
  .elion-links a, .elion-actions a { display:inline-block; margin:6px 6px 0 0; padding:6px 8px; border-radius:999px; text-decoration:none; background:#eef2ff; color:#1e40af; font-size:12px; }
  .elion-files a { display:block; margin-top:6px; padding:7px 8px; border-radius:10px; text-decoration:none; background:#ecfdf5; color:#166534; font-size:12px; }
  #elion-form { display:flex; gap:8px; padding:12px; border-top:1px solid #e2e8f0; }
  #elion-input { flex:1; border:1px solid #cbd5e1; border-radius:14px; padding:10px; font-size:14px; }
  #elion-send { border:none; border-radius:14px; padding:0 14px; background:#1d4ed8; color:white; font-weight:700; cursor:pointer; }
  `;

  const style = document.createElement("style");
  style.textContent = css;
  document.head.appendChild(style);

  const root = document.createElement("div");
  root.id = "elion-root";
  root.innerHTML = `
    <div id="elion-panel">
      <div id="elion-header"><h3>Элион</h3><p>Виртуальный помощник ФБМФ МФТИ</p></div>
      <div id="elion-messages"></div>
      <form id="elion-form">
        <input id="elion-input" placeholder="Задайте вопрос…" autocomplete="off" />
        <button id="elion-send" type="submit">→</button>
      </form>
    </div>
    <button id="elion-button">Э</button>
  `;
  document.body.appendChild(root);

  const button = root.querySelector("#elion-button");
  const panel = root.querySelector("#elion-panel");
  const messages = root.querySelector("#elion-messages");
  const form = root.querySelector("#elion-form");
  const input = root.querySelector("#elion-input");

  function addMessage(text, who = "bot", card = null) {
    const div = document.createElement("div");
    div.className = `elion-msg elion-${who}`;
    div.textContent = text;
    if (card) {
      const meta = document.createElement("div");
      meta.className = "elion-meta";
      meta.textContent = `Уверенность: ${Math.round((card.confidence || 0) * 100)}% · Интент: ${card.intent_name || "general"}`;
      div.appendChild(meta);

      if (card.source_links && card.source_links.length) {
        const links = document.createElement("div");
        links.className = "elion-links";
        card.source_links.forEach((s) => {
          const a = document.createElement("a");
          a.href = s.url; a.target = "_blank"; a.rel = "noopener";
          a.textContent = "Подробнее на сайте";
          links.appendChild(a);
        });
        div.appendChild(links);
      }
      if (card.attached_files && card.attached_files.length) {
        const files = document.createElement("div");
        files.className = "elion-files";
        card.attached_files.forEach((f) => {
          const a = document.createElement("a");
          a.href = f.url; a.target = "_blank"; a.rel = "noopener";
          a.textContent = `📥 ${f.title}`;
          files.appendChild(a);
        });
        div.appendChild(files);
      }
      if (card.call_to_action && card.call_to_action.length) {
        const actions = document.createElement("div");
        actions.className = "elion-actions";
        card.call_to_action.forEach((b) => {
          const a = document.createElement("a");
          a.href = b.url; a.target = b.url.startsWith("#") ? "" : "_blank";
          a.textContent = b.title;
          actions.appendChild(a);
        });
        div.appendChild(actions);
      }
    }
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
  }

  button.addEventListener("click", () => {
    panel.style.display = panel.style.display === "block" ? "none" : "block";
    if (!messages.dataset.started) {
      addMessage("Здравствуйте! Я помогу найти информацию о поступлении, олимпиадах, летних школах и документах.");
      messages.dataset.started = "1";
    }
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    input.value = "";
    addMessage(text, "user");
    addMessage("Ищу ответ в базе знаний…", "bot");
    try {
      const resp = await fetch(API_URL, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message: text }) });
      const card = await resp.json();
      messages.lastChild.remove();
      addMessage(card.text_summary || "Не удалось получить ответ", "bot", card);
    } catch (err) {
      messages.lastChild.remove();
      addMessage("Не удалось соединиться с API. Проверьте, запущен ли backend на localhost:8000.", "bot");
    }
  });
})();
