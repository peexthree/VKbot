(function () {
  var BOT_HANDLE = "@ANTITAR_BOT";
  var DEFAULT_START = "ig_bio";

  function sanitizeSource(raw) {
    if (!raw) return DEFAULT_START;
    var cleaned = String(raw).replace(/[^a-zA-Z0-9_-]/g, "").slice(0, 48);
    if (!cleaned) return DEFAULT_START;
    return cleaned.indexOf("ig_") === 0 ? cleaned : "ig_" + cleaned;
  }

  var params = new URLSearchParams(window.location.search);
  var startParam = sanitizeSource(params.get("src") || params.get("start"));

  var tgLink = document.getElementById("tg-link");
  if (tgLink) {
    tgLink.href = "https://t.me/ANTITAR_BOT?start=" + encodeURIComponent(startParam);
  }

  var copyBtn = document.getElementById("copy-btn");
  var copyLabel = document.getElementById("copy-label");
  var copySub = document.getElementById("copy-sub");

  function showCopiedState() {
    if (!copyBtn || !copyLabel || !copySub) return;
    copyBtn.classList.add("is-copied");
    copyLabel.textContent = "Скопировано: " + BOT_HANDLE;
    copySub.textContent = "Вставьте в поиск Telegram";
    window.setTimeout(function () {
      copyBtn.classList.remove("is-copied");
      copyLabel.textContent = "Скопировать " + BOT_HANDLE;
      copySub.textContent = "Для быстрого поиска в Telegram";
    }, 3000);
  }

  function fallbackCopy(text) {
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    try {
      document.execCommand("copy");
      showCopiedState();
    } catch (_) {
      // Ignore if clipboard is blocked
    }
    document.body.removeChild(area);
  }

  if (copyBtn) {
    copyBtn.addEventListener("click", function () {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(BOT_HANDLE).then(showCopiedState).catch(function () {
          fallbackCopy(BOT_HANDLE);
        });
      } else {
        fallbackCopy(BOT_HANDLE);
      }
    });
  }
})();
