(function () {
  "use strict";

  const API_BASE = "https://anti-taro-tg.onrender.com";

  const DEFAULT_SPREADS = [
    { id: "tarot_pause_end", title: "⚡ Пауза или Конец", description: "Пауза в отношениях или окончательный финал? Есть ли шанс на возобновление и что мешает.", cards_count: 3, cost: 400 },
    { id: "tarot_fiance", title: "💍 Судьбоносная встреча", description: "Характер будущего партнёра, обстоятельства встречи и что важно осознать уже сейчас.", cards_count: 3, cost: 400 },
    { id: "tarot_attitude", title: "👁 Отношение партнера к Вам", description: "Классическая триада: мысли, истинные чувства и намерения партнёра.", cards_count: 3, cost: 500 },
    { id: "tarot_misses", title: "💔 Скучает ли партнер", description: "Скучает ли человек, что стоит преградой между вами, чувства, перспектива и совет карт.", cards_count: 5, cost: 700 },
    { id: "tarot_future", title: "🔮 Наше Будущее", description: "Подробный срез отношений из 7 арканов: видение, чувства, планы, плюсы/минусы и итог.", cards_count: 7, cost: 800 },
    { id: "tarot_winter", title: "❄️ Расклад ЗИМА", description: "Сезонный прогноз из 8 арканов + PDF: состояние, любовь, финансы, сюрприз и итог.", cards_count: 8, cost: 800 },
    { id: "tarot_future_love", title: "❤️ Моя Будущая Любовь", description: "Путеводитель к любви из 10 арканов + PDF: блоки, где и когда встреча, первое впечатление.", cards_count: 10, cost: 1000 },
    { id: "tarot_kaleidoscope", title: "🎨 Калейдоскоп", description: "Панорама всех сфер жизни из 10 карт + PDF: фон, деньги, любовь, точки силы и итог.", cards_count: 10, cost: 1200 },
    { id: "tarot_relationship", title: "💖 Наши Отношения (VIP)", description: "Премиальный парный разбор из 20 арканов + PDF: чувства, роли, барьеры и будущее пары.", cards_count: 20, cost: 1900 },
    { id: "tarot_new_me", title: "🦋 Новая Я (VIP)", description: "Фундаментальная трансформация из 20 арканов + PDF: таланты, предназначение и новый этап.", cards_count: 20, cost: 2900 }
  ];

  const DEFAULT_GUIDES = [
    { id: "olesya", name: "Олеся Ивонченко", emoji: "⚡", img: "o.webp", category: "free", price: 0, quote: "Твой проводник в потоке. Что на душе?", desc: "Тёплая, искренняя и слегка ироничная подруга-астролог. Бережно подсвечивает перекосы и помогает увидеть выход." },
    { id: "sheps_alex", name: "Александр Шеппс", emoji: "🌑", img: "grok-8ddec6de-9040-4ea2-9612-81285a73bf2c.webp", category: "free", price: 0, quote: "Арканы шепчут твое имя. Давай заглянем за грань.", desc: "Медиум и мастер готической глубины. Образная, поэтичная речь и работа с тонким миром." },
    { id: "messing", name: "Вольф Мессинг", emoji: "🧠", img: "grok-19bdb5c3-18cd-4ba4-90e3-dea42e808bc2.webp", category: "free", price: 0, quote: "Я знаю истину. Твой мозг транслирует ее мне.", desc: "Менталист и аналитик подсознания. Переводит символы Таро на язык скрытых мотивов и паттернов." },
    { id: "guzeeva", name: "Лариса Гузиева", emoji: "👠", img: "grok-image-19cf0e49-9c5c-412b-a727-bddf96cb34dd.jpg_202605312156.webp", category: "premium", price: 1500, quote: "Хватит витать в облаках. Пора снимать розовые очки.", desc: "Острая, ироничная и предельно трезвая жизненная экспертиза. Безжалостна к иллюзиям." },
    { id: "cherevatov", name: "Влад Череватов", emoji: "💀", img: "grok-2a2bd6a5-79e8-4a4a-ac02-133893f07f50.webp", category: "premium", price: 1500, quote: "Вся твоя магия в тебе. Проснись.", desc: "Дерзкий практик, вскрывающий теневые стороны любой ситуации и возвращающий ощущение силы." },
    { id: "nostradamus", name: "Мишель Нострадамус", emoji: "🔮", img: "grok-defaa571-a6a1-4182-bf59-c1592a75a019.webp", category: "premium", price: 1500, quote: "Знамение небес уже начертано. Открой книгу судьбы.", desc: "Величественный астроном и летописец длинных циклов времени." },
    { id: "rasputin", name: "Григорий Распутин", emoji: "🕯", img: "grok-953c845e-5b0e-4ad4-bf7a-50ec13fe9795.webp", category: "premium", price: 1500, quote: "Твоя воля - твоя власть. Покажи свою силу.", desc: "Первобытная воля, харизма и мощная внутренняя энергия. Будит решимость действовать." },
    { id: "kaliostro", name: "Граф Калиостро", emoji: "🍷", img: "grok-20421352-508a-46f8-97a0-790f48196803.webp", category: "premium", price: 1500, quote: "Действуй дерзко! Фортуна любит смелых.", desc: "Аристократ и алхимик большого масштаба. Учит мыслить стратегически и забирать возможности." },
    { id: "blinovskaya", name: "Елена Бленовская", emoji: "🎈", img: "grok-1701b066-6654-4266-91f0-b7315ed74c1c.webp", category: "premium", price: 1500, quote: "Отпускай в космос. Твои мысли формируют реальность.", desc: "Коуч по масштабу мышления и снятию внутренних финансовых потолков." },
    { id: "professor", name: "Профессор Астрономии", emoji: "🎓", img: "grok-1087c3a9-350c-427b-9adf-6122a9ead487.webp", category: "premium", price: 1500, quote: "Вероятность успеха вычислена. Начнем анализ.", desc: "Структурный системный аналитик. Переводит расклады на язык вероятностей и фактов." },
    { id: "fluffy", name: "Демон Флаффи", emoji: "😈", img: "magistr.webp", category: "quest", price: 0, quest_text: "Пригласи 5 активных друзей", quote: "Чуешь этот запах удачи? Топай вперед, мой смертный.", desc: "Обаятельный трикстер-талисман проекта. Подначивает на смелые шаги с лёгкой хитринкой." },
    { id: "vanga", name: "Баба Ванга", emoji: "👁", img: "ba.webp", category: "quest", price: 0, quest_text: "Заходи 7 дней подряд без пропусков", quote: "Вижу твое сердце. Всё наладится, детка.", desc: "Мудрая народная провидица, видящая переплетение судеб как светящиеся нити." },
    { id: "ai_mom", name: "Нейро-Мама", emoji: "🥘", img: "grok-c1659a87-d624-42a7-9476-a53a821cc414.webp", category: "quest", price: 0, quest_text: "Соверши 30 ритуалов или разборов", quote: "Надень шапку и послушай меня, детка моя.", desc: "Заботливая и бесконечно любящая житейская мудрость, заземляющая в любой шторм." },
    { id: "honest_oracle", name: "Честный Оракул", emoji: "🚬", img: "grok-6f2c9910-83b9-4369-94c9-c0ac9d0fe245.webp", category: "quest", price: 0, quest_text: "Собери комбо тегов: выход-из-кризиса и свобода", quote: "Сакральная ясность. Пора посмотреть правде в лицо.", desc: "Кристально ясный и спокойный голос истины без иллюзий и прикрас." },
    { id: "saint_germain", name: "Граф Сен-Жермен", emoji: "🎭", img: "grok-e66e97ee-00e4-49dd-9ed8-3b3ff44a85f7.webp", category: "quest", price: 0, quest_text: "Активная VIP-подписка", quote: "Свинец трудностей станет золотом успеха. C'est la vie.", desc: "Утончённый европейский алхимик, превращающий сложный опыт в ресурс." },
    { id: "pythia", name: "Дельфийская Пифия", emoji: "🏺", img: "grok-aa818cdc-d677-48ad-b6e0-ff08a452d375.webp", category: "quest", price: 0, quest_text: "Сделай 10 разборов в Соннике", quote: "Дым шепчет... Я вижу сквозь завесу времен.", desc: "Древнегреческая жрица, вещающая глубокие прорицания сквозь дым храма Аполлона." },
    { id: "freud", name: "Зигмунд Фрейд", emoji: "🛋", img: "grok-77beeb16-d777-4f57-9738-352c5bd84b99.webp", category: "quest", price: 0, quest_text: "Проверь совместимость с 3 партнёрами", quote: "Подавленное бессознательное не дремлет. Что тебе снилось?", desc: "Мастер клинического психоанализа, расшифровывающий арканы как проекции бессознательного." },
    { id: "jack_sparrow", name: "Капитан Джек Соловей", emoji: "⚓", img: "jak.webp", category: "quest", price: 0, quest_text: "Получи 15 карт в Гримуаре", quote: "Компас показывает туда, куда я хочу! На абордаж!", desc: "Харизматичный авантюрист, дающий точные советы о свободе, гибкости и смелости." },
    { id: "cleopatra", name: "Клеопатра", emoji: "👑", img: "cleo.webp", category: "quest", price: 0, quest_text: "Заполни профиль и открой 3 проводников", quote: "Моя воля священна. Твой трон ждет.", desc: "Царственная правительница, помогающая вернуть чувство собственной ценности и влияния." },
    { id: "anubis", name: "Анубис", emoji: "⚖", img: "anubis.webp", category: "quest", price: 0, quest_text: "Достигни 5 уровня Гримуара", quote: "Твоя тень говорит со мной. Взвесим твое сердце.", desc: "Страж вечности. Самые фундаментальные напутствия о предназначении и кармическом пути." }
  ];

  const state = {
    offline: false,
    me_error: false,
    guidesFilter: "all",
    grimoireFilter: "all",
    collection: null,
    user: {
      name: "Искатель",
      rank: "Неофит",
      level: 1,
      energy: 500,
      streak: 1,
      lunar_phase: "🌙 Растущая луна",
      seasonal_gate: "✦ Врата Интуиции",
      active_skin: "olesya",
      unlocked_skins: ["olesya", "sheps_alex", "messing"],
      unlocked_cards: [0, 1, 2, 3, 6, 9, 17, 19, 21],
      daily_bonus_claimed: false,
      daily_card: null
    },
    spreads: DEFAULT_SPREADS.slice(),
    guides: DEFAULT_GUIDES.map((g) => ({ ...g })),
    history: [],
    activeTab: "oracle",
    grimoireSeg: "cards",
    selectedSpread: null,
    deckPool: [],
    pickedCards: [],
    isSubmittingSpread: false
  };

  const tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;

  function getInitData() {
    return tg && typeof tg.initData === "string" ? tg.initData : "";
  }

  function haptic(type, style) {
    try {
      const hf = tg && tg.HapticFeedback;
      if (!hf) return;
      if (type === "impact" && hf.impactOccurred) {
        hf.impactOccurred(style || "light");
      } else if (type === "notify" && hf.notificationOccurred) {
        hf.notificationOccurred(style || "success");
      } else if (type === "select" && hf.selectionChanged) {
        hf.selectionChanged();
      }
    } catch (_) {
      // Ignore haptic errors on unsupported clients
    }
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function resolveCardImg(cardId) {
    const id = Number(cardId);
    const safeId = Number.isFinite(id) ? id : 0;
    return `../assets/cards/${safeId}.webp`;
  }

  function resolvePersonaImg(filename) {
    if (!filename) return "../assets/personas/o.webp";
    const clean = String(filename).replace(/^.*[\\/]/, "");
    const webp = clean.replace(/\.(jpe?g|png)$/i, ".webp");
    return `../assets/personas/${webp}`;
  }

  function attachImgFallback(imgEl, fallbackSrc) {
    imgEl.addEventListener("error", function onErr() {
      imgEl.removeEventListener("error", onErr);
      imgEl.src = fallbackSrc;
    });
  }

  let toastTimer = null;
  function showToast(msg) {
    const toast = document.getElementById("toast");
    if (!toast) return;
    toast.textContent = msg;
    toast.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toast.classList.add("hidden");
    }, 2800);
  }

  async function apiFetch(path, options) {
    const opts = options || {};
    const headers = Object.assign(
      {
        "Content-Type": "application/json",
        "X-Telegram-Init-Data": getInitData()
      },
      opts.headers || {}
    );
    const timeoutMs = opts.timeoutMs || (path.includes("/spread") || path.includes("/card_of_day") ? 60000 : 20000);
    const controller = typeof AbortController !== "undefined" ? new AbortController() : null;
    const timer = controller ? setTimeout(() => controller.abort(), timeoutMs) : null;
    let res;
    try {
      res = await fetch(`${API_BASE}${path}`, {
        method: opts.method || "GET",
        headers,
        body: opts.body ? JSON.stringify(opts.body) : undefined,
        signal: controller ? controller.signal : undefined
      });
    } catch (err) {
      if (err && err.name === "AbortError") {
        throw new Error("Сервер долго отвечает. Попробуй ещё раз через пару секунд.");
      }
      throw err;
    } finally {
      if (timer) clearTimeout(timer);
    }
    const text = await res.text();
    let data = {};
    try {
      data = text ? JSON.parse(text) : {};
    } catch (_) {
      data = { detail: text };
    }
    if (!res.ok) {
      const errMsg = data.detail || data.error || `HTTP ${res.status}`;
      throw new Error(errMsg);
    }
    return data;
  }

  function getDeck() {
    if (typeof TAROT_DECK !== "undefined" && Array.isArray(TAROT_DECK)) {
      return TAROT_DECK;
    }
    return Array.isArray(window.TAROT_DECK) ? window.TAROT_DECK : [];
  }

  function stripHtml(raw) {
    if (!raw) return "";
    return String(raw)
      .replace(/<br\s*\/?>/gi, "\n")
      .replace(/<\/p>/gi, "\n\n")
      .replace(/<[^>]+>/g, "")
      .replace(/\n{3,}/g, "\n\n")
      .trim();
  }

  function findCardById(ref) {
    const deck = getDeck();
    const fallback = deck[0] || {
      id: 0,
      name_ru: "Шут",
      sub_ru: "Новые начала",
      desc_ru: "Спонтанность, риск, прыжок веры.",
      name_en: "The Fool"
    };
    if (ref === undefined || ref === null || ref === "") return fallback;

    if (typeof ref === "object") {
      if (ref.id !== undefined || ref.card_id !== undefined) {
        return findCardById(ref.id !== undefined ? ref.id : ref.card_id);
      }
      if (ref.name_ru || ref.name) {
        return findCardById(ref.name_ru || ref.name);
      }
    }

    const rawStr = String(ref).trim();
    if (/^\d+$/.test(rawStr)) {
      const numId = Number(rawStr);
      return deck.find((c) => Number(c.id) === numId) || fallback;
    }

    const normalized = rawStr
      .replace(/\s*\([^)]*\)\s*/g, " ")
      .replace(/^\d+[.\s:-]+/, "")
      .trim()
      .toLowerCase();

    if (!normalized) return fallback;

    return (
      deck.find((c) => String(c.name_ru || "").trim().toLowerCase() === normalized) ||
      deck.find((c) => String(c.name_en || "").trim().toLowerCase() === normalized) ||
      deck.find((c) => {
        const ru = String(c.name_ru || "").trim().toLowerCase();
        return ru && (normalized.includes(ru) || ru.includes(normalized));
      }) ||
      fallback
    );
  }

  function getGuideById(id) {
    return state.guides.find((g) => g.id === id) || state.guides[0];
  }

  function mergeMePayload(data) {
    if (!data || typeof data !== "object") return;
    const u = data.profile || data.user || data;
    state.user.name = u.first_name || u.name || state.user.name;
    state.user.rank = u.rank || state.user.rank;
    if (u.level !== undefined) state.user.level = Number(u.level);
    if (u.balance !== undefined) state.user.energy = Number(u.balance);
    else if (u.energy !== undefined) state.user.energy = Number(u.energy);

    if (u.visit_streak !== undefined) state.user.streak = Number(u.visit_streak);
    else if (u.streak !== undefined) state.user.streak = Number(u.streak);

    if (data.lunar && data.lunar.name) state.user.lunar_phase = data.lunar.name;
    else if (u.lunar_phase) state.user.lunar_phase = u.lunar_phase;

    if (data.seasonal) {
      state.user.seasonal_gate = String(data.seasonal).replace(/<[^>]+>/g, "");
    } else if (u.seasonal_gate) {
      state.user.seasonal_gate = u.seasonal_gate;
    }

    if (u.active_skin) state.user.active_skin = u.active_skin;
    if (Array.isArray(u.purchased_skins)) state.user.unlocked_skins = u.purchased_skins;
    else if (Array.isArray(u.unlocked_skins)) state.user.unlocked_skins = u.unlocked_skins;

    if (Array.isArray(u.unlocked_cards)) {
      state.user.unlocked_cards = u.unlocked_cards.map(Number);
    } else if (u.unlocked_cards && typeof u.unlocked_cards === "object") {
      state.user.unlocked_cards = Object.keys(u.unlocked_cards)
        .filter((k) => /^\d+$/.test(String(k)))
        .map(Number);
    }

    if (u.daily_bonus_claimed !== undefined) {
      state.user.daily_bonus_claimed = Boolean(u.daily_bonus_claimed);
    }

    if (u.collection && typeof u.collection === "object") {
      state.collection = u.collection;
    }
    if (u.is_vip !== undefined) state.user.is_vip = Boolean(u.is_vip);
    if (u.daily_card) {
      state.user.daily_card = u.daily_card;
    } else if (u.card_of_day_remaining_hours) {
      state.user.daily_card = {
        id: 0,
        name: "Карта дня уже открыта",
        reading: `Сегодняшняя карта уже открыта. Следующая будет доступна через ${u.card_of_day_remaining_hours} ч.`
      };
    }

    if (Array.isArray(data.spreads) && data.spreads.length > 0) {
      state.spreads = data.spreads;
    } else if (data.spreads && typeof data.spreads === "object") {
      state.spreads = Object.entries(data.spreads).map(([k, sp]) => ({
        id: sp.key || k,
        title: sp.title || k,
        description: sp.desc || sp.description || "",
        cards_count: Number(sp.cards_count || 3),
        cost: Number(sp.cost || 0)
      }));
    }

    const rawHist = Array.isArray(u.readings_history) ? u.readings_history : data.history;
    if (Array.isArray(rawHist)) {
      state.history = rawHist
        .slice()
        .reverse()
        .map((h, idx) => ({
          id: h.id || `hist-${idx}`,
          spread_title: h.title || h.spread_title || h.section || "Расклад",
          created_at: h.created_at ? String(h.created_at).slice(0, 10) : "",
          cards: Array.isArray(h.card_ids) && h.card_ids.length
            ? h.card_ids
            : (Array.isArray(h.cards) ? h.cards : []),
          reading: stripHtml(h.summary || h.reading || h.text || "")
        }));
    }

    const rawSkins = Array.isArray(data.personas) ? data.personas : data.skins;
    if (Array.isArray(rawSkins) && rawSkins.length > 0) {
      const ownedFromPayload = [];
      state.guides = rawSkins.map((s) => {
        const sid = s.key || s.id;
        const local = DEFAULT_GUIDES.find((d) => d.id === sid) || {};
        const category = s.category || local.category || (Number(s.cost) === 0 ? "free" : "premium");
        const isOwned = Boolean(s.is_owned) || Boolean(s.is_active) || category === "free";
        if (isOwned && sid) ownedFromPayload.push(sid);
        return {
          id: sid,
          name: s.name || local.name || sid,
          emoji: s.emoji || local.emoji || "✨",
          img: s.visual || s.img || s.image || local.img || "o.webp",
          category,
          can_buy: s.can_buy !== undefined ? Boolean(s.can_buy) : category === "premium",
          price: s.cost !== undefined ? Number(s.cost) : (s.price !== undefined ? Number(s.price) : (local.price ?? 1500)),
          quote: s.quote || local.quote || "",
          desc: s.description || s.desc || local.desc || "",
          concept: s.concept || local.concept || "",
          style: s.style || local.style || "",
          effect: s.effect || local.effect || "",
          is_owned: isOwned,
          is_active: Boolean(s.is_active),
          quest_completed: Boolean(s.quest_completed),
          quest_text: s.quest_text || local.quest_text || "",
          quest_current: s.quest_current !== undefined && s.quest_current !== null ? Number(s.quest_current) : null,
          quest_total: s.quest_total !== undefined && s.quest_total !== null ? Number(s.quest_total) : null,
          quest_percent: s.quest_percent !== undefined && s.quest_percent !== null ? Number(s.quest_percent) : null,
          action: s.action || "",
          can_afford: s.can_afford !== undefined ? Boolean(s.can_afford) : undefined,
          unlock_hint: s.unlock_hint || local.unlock_hint || ""
        };
      });
      const mergedUnlocked = new Set([...(state.user.unlocked_skins || []), ...ownedFromPayload]);
      if (state.user.active_skin) mergedUnlocked.add(state.user.active_skin);
      state.user.unlocked_skins = Array.from(mergedUnlocked);
    }
  }

  function enableOfflinePreview() {
    state.offline = true;
    const banner = document.getElementById("offline-banner");
    if (banner) banner.classList.remove("hidden");
    const demoCard = document.getElementById("demo-mode-card");
    if (demoCard) {
      demoCard.classList.remove("hidden");
      const dismissBtn = document.getElementById("demo-mode-dismiss");
      if (dismissBtn && !dismissBtn.dataset.bound) {
        dismissBtn.dataset.bound = "1";
        dismissBtn.addEventListener("click", () => {
          demoCard.classList.add("hidden");
        });
      }
    }

    const tgUser = tg && tg.initDataUnsafe && tg.initDataUnsafe.user;
    if (tgUser && tgUser.first_name) {
      state.user.name = tgUser.first_name;
    } else {
      state.user.name = "Искатель";
    }
    state.user.rank = "Хранитель Арканов";
    state.user.level = 3;
    state.user.energy = 1200;
    state.user.streak = 5;
    state.history = [
      {
        id: "demo-1",
        spread_title: "Три Аркана",
        created_at: "Сегодня",
        cards: [2, 17, 19],
        reading: "Жрица, Звезда и Солнце складываются в редкий поток ясности: твоя интуиция уже знает ответ, а впереди - светлый выход из затянувшейся неопределённости."
      }
    ];
  }

  function renderHeaderAndOracle() {
    document.getElementById("hdr-energy").textContent = state.user.energy;
    document.getElementById("hdr-streak").textContent = state.user.streak;
    document.getElementById("user-name").textContent = state.user.name;
    document.getElementById("user-rank").textContent = state.user.rank;
    document.getElementById("user-level").textContent = `Ур. ${state.user.level}`;
    document.getElementById("lunar-phase").textContent = state.user.lunar_phase;
    document.getElementById("seasonal-gate").textContent = state.user.seasonal_gate;

    const bonusBtn = document.getElementById("btn-daily-bonus");
    const bonusLabel = document.getElementById("btn-bonus-label");
    if (state.user.daily_bonus_claimed) {
      bonusBtn.disabled = true;
      bonusLabel.textContent = "Получен ✓";
    } else {
      bonusBtn.disabled = false;
      bonusLabel.textContent = "Бонус дня";
    }

    const guide = getGuideById(state.user.active_skin);
    const guideSrc = resolvePersonaImg(guide.img);
    const miniImg = document.getElementById("hero-guide-mini");
    const activeImg = document.getElementById("active-guide-img");
    miniImg.src = guideSrc;
    activeImg.src = guideSrc;
    attachImgFallback(miniImg, "../assets/personas/o.webp");
    attachImgFallback(activeImg, "../assets/personas/o.webp");

    document.getElementById("active-guide-emoji").textContent = guide.emoji || "✨";
    document.getElementById("active-guide-name").textContent = guide.name;
    document.getElementById("active-guide-quote").textContent = guide.quote ? `«${guide.quote}»` : "";

    renderDailyCardState();
  }

  function renderDailyCardState() {
    const inner = document.getElementById("daily-card-inner");
    const readingBox = document.getElementById("daily-reading-box");
    const statusBadge = document.getElementById("daily-status-badge");
    const hint = document.getElementById("daily-card-hint");

    if (state.user.daily_card) {
      const dc = state.user.daily_card;
      const cardObj = findCardById(dc.card_id !== undefined ? dc.card_id : dc.id);
      const frontImg = document.getElementById("daily-front-img");
      frontImg.src = resolveCardImg(cardObj.id);
      attachImgFallback(frontImg, "../assets/cards/0.webp");

      document.getElementById("daily-card-name").textContent = cardObj.name_ru;
      document.getElementById("daily-card-sub").textContent = cardObj.sub_ru;
      document.getElementById("daily-card-desc").textContent = dc.reading || cardObj.desc_ru;

      inner.classList.add("is-flipped");
      readingBox.classList.remove("hidden");
      statusBadge.textContent = "Открыта";
      hint.textContent = "Аркан дня уже синхронизирован с твоим потоком";
    } else {
      inner.classList.remove("is-flipped");
      readingBox.classList.add("hidden");
      statusBadge.textContent = "Готова";
      hint.textContent = "Коснись рубашки, чтобы открыть аркан сегодняшнего дня";
    }
  }

  async function handleDailyFlip() {
    if (state.user.daily_card) {
      haptic("impact", "light");
      const cardObj = findCardById(state.user.daily_card.card_id !== undefined ? state.user.daily_card.card_id : state.user.daily_card.id);
      openCardModal(cardObj);
      return;
    }

    haptic("impact", "medium");
    let cardData = null;

    if (!state.offline) {
      try {
        const res = await apiFetch("/tg/api/card_of_day", { method: "POST", body: {} });
        cardData = res.daily_card || res;
        if (res.balance !== undefined) state.user.energy = Number(res.balance);
        else if (res.energy !== undefined) state.user.energy = Number(res.energy);
        if (Array.isArray(res.newly_unlocked) && res.newly_unlocked.length > 0) {
          showToast("✨ Новая карта в гримуаре!");
        }
      } catch (err) {
        showToast(`Не удалось получить карту: ${err.message}`);
        return;
      }
    } else {
      const deck = getDeck();
      const pick = deck[Math.floor(Math.random() * deck.length)] || { id: 0 };
      cardData = {
        card_id: pick.id,
        reading: `${pick.desc_ru} Совет дня: доверься знакам и сделай один осознанный шаг.`
      };
    }

    const cid = Number(cardData.card_id !== undefined ? cardData.card_id : cardData.id);
    if (!state.user.unlocked_cards.includes(cid)) {
      state.user.unlocked_cards.push(cid);
    }
    state.user.daily_card = cardData;
    renderHeaderAndOracle();
    renderGrimoire();
    haptic("notify", "success");
  }

  async function handleDailyBonus() {
    if (state.user.daily_bonus_claimed) return;
    haptic("impact", "medium");

    if (!state.offline) {
      try {
        const res = await apiFetch("/tg/api/daily_bonus", { method: "POST", body: {} });
        if (res.balance !== undefined) state.user.energy = Number(res.balance);
        else if (res.energy !== undefined) state.user.energy = Number(res.energy);
        else state.user.energy += Number(res.bonus || 50);
        if (res.visit_streak !== undefined) state.user.streak = Number(res.visit_streak);
        else if (res.streak !== undefined) state.user.streak = Number(res.streak);
        state.user.daily_bonus_claimed = true;
        showToast(`+${res.bonus || 50} ⚡ начислено!`);
      } catch (err) {
        showToast(err.message || "Бонус уже получен сегодня");
        return;
      }
    } else {
      state.user.energy += 50;
      state.user.streak += 1;
      state.user.daily_bonus_claimed = true;
      showToast("+50 ⚡ начислено (предпросмотр)");
    }

    haptic("notify", "success");
    renderHeaderAndOracle();
  }

  /* Tab 2: Spreads */
  function renderSpreadsList() {
    const list = document.getElementById("spreads-list");
    list.innerHTML = "";

    state.spreads.forEach((sp) => {
      const btn = el("button", "spread-item");
      btn.type = "button";

      const info = el("div", "spread-item-info");
      info.appendChild(el("div", "spread-item-title", sp.title));
      info.appendChild(el("div", "spread-item-desc", sp.description || ""));

      const meta = el("div", "spread-item-meta");
      meta.appendChild(el("span", "badge badge-gold", `✨ ${sp.cost || 0}`));
      const count = Math.max(1, Math.min(Number(sp.cards_count) || 3, 20));
      meta.appendChild(el("span", "spread-cards-count", `${count} карт.`));

      btn.appendChild(info);
      btn.appendChild(meta);
      btn.addEventListener("click", () => openSpreadStage(sp));
      list.appendChild(btn);
    });
  }

  function shuffleArray(arr) {
    const copy = arr.slice();
    for (let i = copy.length - 1; i > 0; i -= 1) {
      const j = Math.floor(Math.random() * (i + 1));
      const tmp = copy[i];
      copy[i] = copy[j];
      copy[j] = tmp;
    }
    return copy;
  }

  function openSpreadStage(spread) {
    haptic("impact", "light");
    state.selectedSpread = spread;
    state.pickedCards = [];

    const deck = getDeck();
    const requiredCount = Math.max(1, Math.min(Number(spread.cards_count) || 3, 20));
    const poolSize = Math.max(20, requiredCount);
    state.deckPool = shuffleArray(deck).slice(0, Math.min(poolSize, deck.length));

    document.getElementById("spreads-list").classList.add("hidden");
    document.getElementById("spread-result").classList.add("hidden");
    document.getElementById("spread-stage").classList.remove("hidden");

    document.getElementById("selected-spread-cost").textContent = `✨ ${spread.cost || 0}`;
    document.getElementById("selected-spread-title").textContent = spread.title;
    document.getElementById("spread-question").value = "";

    renderSpreadDeckGrid();
    updateSpreadPickProgress();
  }

  function renderSpreadDeckGrid() {
    const grid = document.getElementById("spread-deck-grid");
    grid.innerHTML = "";

    state.deckPool.forEach((cardObj, idx) => {
      const btn = el("button", "pick-card");
      btn.type = "button";
      btn.setAttribute("aria-label", `Выбрать карту ${idx + 1}`);

      const inner = el("div", "pick-card-inner");
      const back = el("div", "pick-card-face");
      const backImg = el("img", "pick-card-img");
      backImg.src = "../assets/bg/card-back-custom.webp";
      backImg.alt = "Рубашка";
      back.appendChild(backImg);

      const front = el("div", "pick-card-face pick-card-front");
      const frontImg = el("img", "pick-card-img");
      frontImg.src = resolveCardImg(cardObj.id);
      frontImg.alt = cardObj.name_ru || "Аркан";
      attachImgFallback(frontImg, "../assets/cards/0.webp");
      front.appendChild(frontImg);

      inner.appendChild(back);
      inner.appendChild(front);
      btn.appendChild(inner);

      btn.addEventListener("click", () => handlePickCard(btn, cardObj));
      grid.appendChild(btn);
    });
  }

  function handlePickCard(btnEl, cardObj) {
    if (!state.selectedSpread || state.isSubmittingSpread) return;
    const maxPick = Math.max(1, Math.min(Number(state.selectedSpread.cards_count) || 3, 20));
    const already = state.pickedCards.some((c) => c.id === cardObj.id);
    if (already) return;
    if (state.pickedCards.length >= maxPick) {
      showToast(`Уже выбрано ${maxPick} карт.`);
      return;
    }

    haptic("select");
    state.pickedCards.push(cardObj);
    btnEl.classList.add("is-picked");
    updateSpreadPickProgress();
  }

  function updateSpreadPickProgress() {
    const maxPick = state.selectedSpread ? Math.max(1, Math.min(Number(state.selectedSpread.cards_count) || 3, 20)) : 3;
    const current = state.pickedCards.length;
    document.getElementById("pick-progress-text").textContent = `Выбери карты: ${current} из ${maxPick}`;
    document.getElementById("btn-reset-picks").classList.toggle("hidden", current === 0);
    document.getElementById("btn-submit-spread").disabled = current < maxPick || state.isSubmittingSpread;
  }

  async function handleSubmitSpread() {
    if (!state.selectedSpread || state.isSubmittingSpread) return;
    const maxPick = Math.max(1, Math.min(Number(state.selectedSpread.cards_count) || 3, 20));
    if (state.pickedCards.length < maxPick) return;

    state.isSubmittingSpread = true;
    const submitBtn = document.getElementById("btn-submit-spread");
    submitBtn.disabled = true;
    submitBtn.textContent = "Проводник читает арканы...";
    haptic("impact", "medium");

    const question = document.getElementById("spread-question").value.trim();
    const cardIds = state.pickedCards.map((c) => Number(c.id));
    let renderedCards = state.pickedCards.slice();
    let readingText = "";

    if (!state.offline) {
      try {
        const res = await apiFetch("/tg/api/spread", {
          method: "POST",
          body: {
            spread_key: state.selectedSpread.id || state.selectedSpread.key,
            selected_cards: cardIds,
            question
          }
        });
        readingText = res.reading || res.interpretation || res.text || "Расклад завершён.";
        if (res.balance !== undefined) state.user.energy = Number(res.balance);
        else if (res.energy !== undefined) state.user.energy = Number(res.energy);
        if (Array.isArray(res.cards) && res.cards.length > 0) {
          const deck = getDeck();
          renderedCards = res.cards.map((c) => {
            const cid = Number(c.id);
            if (!Number.isNaN(cid) && !cardIds.includes(cid)) cardIds.push(cid);
            const found = deck.find((d) => Number(d.id) === cid);
            return Object.assign({}, found || { id: cid, name_ru: c.name || `Аркан #${cid}` }, {
              position: c.position || ""
            });
          });
        }
        if (Array.isArray(res.unlocked_cards)) state.user.unlocked_cards = res.unlocked_cards.map(Number);
        if (Array.isArray(res.newly_unlocked) && res.newly_unlocked.length > 0) {
          const deckNow = getDeck();
          const names = res.newly_unlocked.map((cid) => {
            const found = deckNow.find((d) => Number(d.id) === Number(cid));
            return found ? found.name_ru : `Аркан #${cid}`;
          }).join(", ");
          showToast(`✨ Новая карта в гримуаре: ${names}`);
        }
      } catch (err) {
        showToast(`Ошибка расклада: ${err.message}`);
        state.isSubmittingSpread = false;
        submitBtn.disabled = false;
        submitBtn.textContent = "Получить толкование ИИ";
        return;
      }
    } else {
      const guide = getGuideById(state.user.active_skin);
      const cardNames = state.pickedCards.map((c) => `${c.name_ru} (${c.sub_ru})`).join(" · ");
      const summary = state.pickedCards.map((c) => `• ${c.name_ru}: ${c.desc_ru}`).join("\n");
      readingText = `${guide.emoji} ${guide.name} настраивается на расклад «${state.selectedSpread.title}»:\n\nВыпавшие арканы: ${cardNames}.\n\n${summary}\n\n(Режим предпросмотра: открой мини-приложение в Telegram для живого толкования ИИ.)`;
    }

    cardIds.forEach((cid) => {
      if (!state.user.unlocked_cards.includes(cid)) state.user.unlocked_cards.push(cid);
    });

    state.history.unshift({
      id: `local-${Date.now()}`,
      spread_title: state.selectedSpread.title,
      created_at: "Только что",
      cards: cardIds,
      reading: readingText
    });

    renderSpreadResult(state.selectedSpread.title, renderedCards, readingText);
    renderHeaderAndOracle();
    renderGrimoire();
    haptic("notify", "success");

    state.isSubmittingSpread = false;
    submitBtn.textContent = "Получить толкование ИИ";
  }

  function renderSpreadResult(title, cards, readingText) {
    document.getElementById("spread-stage").classList.add("hidden");
    const resultBox = document.getElementById("spread-result");
    resultBox.classList.remove("hidden");

    document.getElementById("result-spread-title").textContent = title;
    const row = document.getElementById("result-cards-row");
    row.innerHTML = "";

    cards.forEach((c) => {
      const chip = el("div", "result-card-chip");
      const wrap = el("div", "result-card-img-wrap");
      const img = el("img", "result-card-img");
      img.src = resolveCardImg(c.id);
      img.alt = c.name_ru;
      attachImgFallback(img, "../assets/cards/0.webp");
      wrap.appendChild(img);
      chip.appendChild(wrap);
      chip.appendChild(el("div", "result-card-label", c.name_ru));
      row.appendChild(chip);
    });

    document.getElementById("result-reading-text").textContent = readingText;
  }

  function resetToSpreadList() {
    state.selectedSpread = null;
    state.pickedCards = [];
    document.getElementById("spread-stage").classList.add("hidden");
    document.getElementById("spread-result").classList.add("hidden");
    document.getElementById("spreads-list").classList.remove("hidden");
  }

  /* Tab 3: Grimoire */
  function renderGrimoire() {
    const deck = getDeck();
    const unlockedSet = new Set(state.user.unlocked_cards.map(Number));
    document.getElementById("grimoire-count").textContent = `${unlockedSet.size} / ${deck.length || 78}`;

    // Прогресс-бар коллекции и счётчик Старших Арканов (как в VK-гримуаре)
    const progressFill = document.getElementById("grimoire-progress-fill");
    if (progressFill && deck.length > 0) {
      progressFill.style.width = `${Math.round((unlockedSet.size / deck.length) * 100)}%`;
    }
    const majorEl = document.getElementById("grimoire-major");
    if (majorEl) {
      const majorCollected = Array.from(unlockedSet).filter((id) => id >= 0 && id < 22).length;
      majorEl.textContent =
        `Старших арканов: ${majorCollected}/22` +
        (majorCollected === 22 ? " · 👑 Все старшие собраны!" : "");
    }

    const grid = document.getElementById("grimoire-cards-grid");
    grid.innerHTML = "";

    deck.forEach((cardObj) => {
      const isUnlocked = unlockedSet.has(Number(cardObj.id));
      const cf = state.grimoireFilter || "all";
      if (cf === "unlocked" && !isUnlocked) return;
      if (cf === "locked" && isUnlocked) return;
      const tile = el("button", `grimoire-card-tile ${isUnlocked ? "is-unlocked" : "is-locked"}`);
      tile.type = "button";

      const wrap = el("div", "grimoire-tile-img-wrap");
      const img = el("img", "grimoire-tile-img");
      img.src = resolveCardImg(cardObj.id);
      img.alt = cardObj.name_ru;
      img.loading = "lazy";
      attachImgFallback(img, "../assets/cards/0.webp");
      wrap.appendChild(img);

      tile.appendChild(wrap);
      tile.appendChild(el("div", "grimoire-tile-name", cardObj.name_ru));
      if (!isUnlocked) {
        tile.appendChild(el("span", "lock-badge", "🔒"));
      }

      tile.addEventListener("click", () => {
        haptic("impact", "light");
        if (isUnlocked) {
          openCardModal(cardObj);
        } else {
          openLockedCardModal(cardObj);
        }
      });

      grid.appendChild(tile);
    });

    renderHistoryList();
  }

  function renderHistoryList() {
    const list = document.getElementById("grimoire-history-list");
    list.innerHTML = "";

    const segCount = document.getElementById("seg-history-count");
    if (segCount) segCount.textContent = state.history.length ? `(${state.history.length})` : "";

    if (!state.history.length) {
      list.appendChild(el("div", "empty-state", "Здесь появятся твои сохранённые расклады и откровения."));
      const cta = el("button", "btn-primary", "🔮 Сделать первый расклад");
      cta.type = "button";
      cta.addEventListener("click", () => switchTab("spreads"));
      list.appendChild(cta);
      return;
    }

    state.history.forEach((item) => {
      const btn = el("button", "history-item");
      btn.type = "button";

      const top = el("div", "history-item-top");
      top.appendChild(el("span", "history-item-title", item.spread_title || "Расклад"));
      top.appendChild(el("span", "history-item-date", item.created_at || ""));

      const snippet = el("div", "history-item-snippet", item.reading || "");
      btn.appendChild(top);
      btn.appendChild(snippet);

      btn.addEventListener("click", () => {
        haptic("impact", "light");
        openHistoryModal(item);
      });
      list.appendChild(btn);
    });
  }

  /* Tab 4: Guides */
  function renderGuidesGrid() {
    const grid = document.getElementById("guides-grid");
    grid.innerHTML = "";
    const unlockedSet = new Set(state.user.unlocked_skins || []);

    // Счётчик открытых и готовых к забору проводников в шапке вкладки
    const guidesCountEl = document.getElementById("guides-count");
    if (guidesCountEl) {
      const openedCount = state.guides.filter(
        (g) => g.category === "free" || g.is_owned || g.is_active || unlockedSet.has(g.id)
      ).length;
      const readyCount = state.guides.filter(
        (g) => g.category === "quest" && g.quest_completed && !g.is_owned && !unlockedSet.has(g.id)
      ).length;
      guidesCountEl.textContent =
        `· открыто ${openedCount}/${state.guides.length}` +
        (readyCount > 0 ? ` · 🎁 готово забрать: ${readyCount}` : "");
    }

    state.guides.forEach((g) => {
      const isActive = state.user.active_skin === g.id || Boolean(g.is_active);
      const isUnlocked =
        isActive ||
        Boolean(g.is_owned) ||
        unlockedSet.has(g.id) ||
        g.category === "free";
      const isQuest = g.category === "quest";
      const isLocked = !isUnlocked;

      // Фильтр-чипсы проводников (данные локальные, бэк не нужен)
      const gf = state.guidesFilter || "all";
      if (gf === "ready" && !(isQuest && g.quest_completed && !isUnlocked)) return;
      if (gf === "unlocked" && !isUnlocked) return;
      if (gf === "premium" && g.category !== "premium") return;
      if (gf === "quest" && !isQuest) return;

      const card = el(
        "button",
        `guide-card ${isActive ? "is-active" : ""} ${isLocked ? "is-locked" : ""}`.trim()
      );
      card.type = "button";

      const wrap = el("div", "guide-card-img-wrap");
      const img = el("img", "guide-card-img");
      img.src = resolvePersonaImg(g.img);
      img.alt = g.name;
      img.loading = "lazy";
      attachImgFallback(img, "../assets/personas/o.webp");
      wrap.appendChild(img);

      if (isLocked) {
        const lockBadge = el(
          "span",
          `guide-lock-badge ${isQuest && g.quest_completed ? "is-ready" : ""}`.trim(),
          isQuest && g.quest_completed ? "🎁" : "🔒"
        );
        lockBadge.setAttribute("aria-hidden", "true");
        wrap.appendChild(lockBadge);
      }

      card.appendChild(wrap);
      card.appendChild(el("div", "guide-card-name", `${g.emoji || ""} ${g.name}`.trim()));

      let statusClass = "status-locked";
      let statusLabel = `🔒 ${g.price ?? 1500} ✨`;
      if (isActive) {
        statusClass = "status-active";
        statusLabel = "⚡ Активен";
      } else if (isUnlocked) {
        statusClass = "status-unlocked";
        statusLabel = "✓ Открыт";
      } else if (isQuest && g.quest_completed) {
        statusClass = "status-unlocked";
        statusLabel = "🎁 Забрать";
      } else if (isQuest) {
        statusClass = "status-locked";
        statusLabel = "🔒 Ачивка";
      }
      card.appendChild(el("span", `guide-card-status ${statusClass}`, statusLabel));

      let hintText = "";
      if (isQuest && g.quest_text) {
        hintText = String(g.quest_text).split("\n")[0];
      } else if (g.unlock_hint) {
        hintText = g.unlock_hint;
      } else if (g.category === "free") {
        hintText = "Базовый проводник";
      } else if (isLocked) {
        hintText = `Разблокировка за ${g.price ?? 1500} ⚡`;
      }
      if (hintText) {
        card.appendChild(el("div", "guide-card-hint", hintText));
      }

      // Прогресс квеста на карточке: бар + доля из структурированных полей API
      // (раньше прогресс терялся - сетка брала только первую строку quest_text)
      if (isQuest && g.quest_percent !== null && g.quest_percent !== undefined) {
        const bar = el("div", "quest-progress");
        const fill = el("div", "quest-progress-fill");
        fill.style.width = `${Math.max(0, Math.min(100, Number(g.quest_percent) || 0))}%`;
        bar.appendChild(fill);
        card.appendChild(bar);
        const label =
          g.quest_current !== null && g.quest_current !== undefined &&
          g.quest_total !== null && g.quest_total !== undefined
            ? `${g.quest_current}/${g.quest_total}`
            : `${g.quest_percent}%`;
        card.appendChild(el("div", "quest-progress-label", label));
      }

      card.addEventListener("click", () => {
        haptic("impact", "light");
        openGuideModal(g, isActive, isUnlocked);
      });
      grid.appendChild(card);
    });
  }

  let lastFocusedBeforeModal = null;

  /* Modals */
  function openModal(title, contentNodes) {
    lastFocusedBeforeModal = document.activeElement;
    document.getElementById("modal-title").textContent = title;
    const body = document.getElementById("modal-body");
    body.innerHTML = "";
    contentNodes.forEach((n) => body.appendChild(n));
    const backdrop = document.getElementById("modal-backdrop");
    backdrop.classList.remove("hidden");
    const sheet = backdrop.querySelector(".modal-sheet");
    if (sheet) sheet.scrollTop = 0;
    document.body.classList.add("modal-open");
    const closeBtn = document.getElementById("modal-close");
    if (closeBtn) closeBtn.focus();
  }

  function closeModal() {
    document.getElementById("modal-backdrop").classList.add("hidden");
    document.body.classList.remove("modal-open");
    if (lastFocusedBeforeModal && typeof lastFocusedBeforeModal.focus === "function") {
      lastFocusedBeforeModal.focus();
      lastFocusedBeforeModal = null;
    }
  }

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      const backdrop = document.getElementById("modal-backdrop");
      if (backdrop && !backdrop.classList.contains("hidden")) {
        closeModal();
      }
    }
  });

  function openLockedCardModal(cardObj) {
    // Раньше клик по закрытой плитке давал только тост на 2.8 секунды.
    // Теперь - модалка-тизер с описанием аркана и CTA за его открытием.
    const artWrap = el("div", "modal-art-wrap");
    const img = el("img", "modal-art-img");
    img.src = resolveCardImg(cardObj.id);
    img.alt = cardObj.name_ru;
    attachImgFallback(img, "../assets/cards/0.webp");
    artWrap.appendChild(img);

    const sub = el("div", "modal-sub", `${cardObj.sub_ru} · ${cardObj.name_en || ""}`);
    const desc = el("p", "modal-text", cardObj.desc_ru || "");
    const lockedNote = el(
      "p",
      "modal-text",
      "🔒 Этот аркан ещё не открыт. Он попадёт в твой гримуар, когда выпадет в раскладе или Карте дня."
    );

    const nodes = [artWrap, sub, desc, lockedNote];

    const dailyBtn = el("button", "btn-gold", "☀️ Карта дня - шанс на аркан");
    dailyBtn.type = "button";
    dailyBtn.addEventListener("click", () => {
      closeModal();
      switchTab("oracle");
    });
    nodes.push(dailyBtn);

    const spreadsBtn = el("button", "btn-secondary", "🔮 Сделать расклад");
    spreadsBtn.type = "button";
    spreadsBtn.addEventListener("click", () => {
      closeModal();
      switchTab("spreads");
    });
    nodes.push(spreadsBtn);

    openModal(`🔒 ${cardObj.name_ru}`, nodes);
  }

  function openCardModal(cardObj) {
    const artWrap = el("div", "modal-art-wrap");
    const img = el("img", "modal-art-img");
    img.src = resolveCardImg(cardObj.id);
    img.alt = cardObj.name_ru;
    attachImgFallback(img, "../assets/cards/0.webp");
    artWrap.appendChild(img);

    const sub = el("div", "modal-sub", `${cardObj.sub_ru} · ${cardObj.name_en || ""}`);
    const desc = el("p", "modal-text", cardObj.desc_ru);

    openModal(cardObj.name_ru, [artWrap, sub, desc]);
  }

  function openHistoryModal(item) {
    const nodes = [];
    if (Array.isArray(item.cards) && item.cards.length > 0) {
      const row = el("div", "result-cards-row");
      item.cards.forEach((cid) => {
        const c = findCardById(cid);
        const chip = el("div", "result-card-chip");
        const wrap = el("div", "result-card-img-wrap");
        const img = el("img", "result-card-img");
        img.src = resolveCardImg(c.id);
        img.alt = c.name_ru;
        attachImgFallback(img, "../assets/cards/0.webp");
        wrap.appendChild(img);
        chip.appendChild(wrap);
        chip.appendChild(el("div", "result-card-label", c.name_ru));
        row.appendChild(chip);
      });
      nodes.push(row);
    }
    nodes.push(el("p", "modal-text", item.reading || ""));
    openModal(item.spread_title || "Архив разбора", nodes);
  }

  function openGuideModal(guide, isActive, isUnlocked) {
    const artWrap = el("div", "modal-art-wrap");
    const img = el("img", "modal-art-img");
    img.src = resolvePersonaImg(guide.img);
    img.alt = guide.name;
    attachImgFallback(img, "../assets/personas/o.webp");
    artWrap.appendChild(img);

    const isQuest = guide.category === "quest";
    const nodes = [artWrap];

    const statusRow = el("div", "modal-status-row");
    const categoryLabel =
      guide.category === "free"
        ? "Базовый проводник"
        : isQuest
          ? "Награда за достижение"
          : "Премиум-проводник";
    statusRow.appendChild(el("span", "badge badge-violet", categoryLabel));

    let accessBadgeText = "🔒 Заблокирован";
    let accessBadgeClass = "badge badge-gold";
    if (isActive) {
      accessBadgeText = "⚡ Активен сейчас";
    } else if (isUnlocked) {
      accessBadgeText = "✓ Разблокирован";
    } else if (isQuest && guide.quest_completed) {
      accessBadgeText = "🎁 Можно забрать!";
    }
    statusRow.appendChild(el("span", accessBadgeClass, accessBadgeText));
    nodes.push(statusRow);

    if (guide.quote) {
      nodes.push(el("div", "modal-quote", `«${guide.quote}»`));
    }

    if (guide.concept || guide.style || guide.effect) {
      const descList = el("div", "modal-desc-list");
      [guide.concept, guide.style, guide.effect].filter(Boolean).forEach((part) => {
        descList.appendChild(el("div", "modal-desc-item", part));
      });
      nodes.push(descList);
    } else if (guide.desc) {
      nodes.push(el("p", "modal-text", guide.desc));
    }

    if (isQuest && guide.quest_text) {
      const questBox = el("div", "modal-quest");
      questBox.appendChild(
        el("div", "modal-quest-title", isUnlocked ? "🏆 Ачивка выполнена" : "🎯 Как открыть (ачивка)")
      );
      // Квест построчно (чек-лист honest_oracle/cleopatra читается, а не стеной)
      // + прогресс-бар из структурированных полей API, если пришли
      String(guide.quest_text).split("\n").filter(Boolean).forEach((line) => {
        questBox.appendChild(el("div", "modal-quest-text", line));
      });
      if (guide.quest_percent !== null && guide.quest_percent !== undefined) {
        const bar = el("div", "quest-progress");
        const fill = el("div", "quest-progress-fill");
        fill.style.width = `${Math.max(0, Math.min(100, Number(guide.quest_percent) || 0))}%`;
        bar.appendChild(fill);
        questBox.appendChild(bar);
        const label =
          guide.quest_current !== null && guide.quest_current !== undefined &&
          guide.quest_total !== null && guide.quest_total !== undefined
            ? `${guide.quest_current}/${guide.quest_total}`
            : `${guide.quest_percent}%`;
        questBox.appendChild(el("div", "quest-progress-label", label));
      }
      nodes.push(questBox);
    } else {
      const unlockBox = el("div", `modal-unlock-box ${isUnlocked ? "is-unlocked" : ""}`.trim());
      unlockBox.appendChild(
        el("div", "modal-unlock-title", isUnlocked ? "🔓 Доступ открыт" : "🔒 Как разблокировать")
      );
      const hint =
        guide.unlock_hint ||
        (guide.category === "free"
          ? "Базовый проводник — доступен бесплатно с самого начала."
          : `Открывается за ${guide.price ?? 1500} ⚡ энергии на аккаунте.`);
      unlockBox.appendChild(el("div", "modal-unlock-text", hint));
      nodes.push(unlockBox);
    }

    if (state.me_error) {
      // Ошибка загрузки /me: покупка/активация на фейковые офлайн-данные запрещена,
      // предлагаем перезагрузку вместо действий в пустоту
      const btn = el("button", "btn-secondary", "⚠️ Нет связи с сервером");
      btn.type = "button";
      btn.disabled = true;
      nodes.push(btn);
      const retryBtn = el("button", "btn-primary", "↻ Повторить загрузку");
      retryBtn.type = "button";
      retryBtn.addEventListener("click", () => window.location.reload());
      nodes.push(retryBtn);
    } else if (isActive) {
      const btn = el("button", "btn-gold", "Сейчас активен ✓");
      btn.type = "button";
      btn.disabled = true;
      nodes.push(btn);
    } else if (isUnlocked) {
      const btn = el("button", "btn-primary", "Активировать проводника");
      btn.type = "button";
      btn.addEventListener("click", () => handleSelectOrUnlockGuide(guide, btn));
      nodes.push(btn);
    } else if (isQuest) {
      if (guide.quest_completed) {
        const btn = el("button", "btn-gold", "🎁 Забрать бесплатно!");
        btn.type = "button";
        btn.addEventListener("click", () => handleSelectOrUnlockGuide(guide, btn));
        nodes.push(btn);
      } else {
        const btn = el("button", "btn-secondary", "🔒 Откроется за достижение");
        btn.type = "button";
        btn.disabled = true;
        nodes.push(btn);
      }
    } else {
      const price = Number(guide.price ?? 1500);
      if (Number(state.user.energy) < price) {
        // Предпроверка энергии до запроса: бэк всё равно ответит 402, но
        // юзер сразу видит, сколько не хватает и куда идти за энергией
        const btn = el("button", "btn-secondary", `Не хватает ${price - Number(state.user.energy)} ⚡`);
        btn.type = "button";
        btn.addEventListener("click", () => {
          closeModal();
          switchTab("oracle");
          showToast("Энергию дают бонус дня, карта дня и шифры друзей ✨");
        });
        nodes.push(btn);
      } else {
        const btn = el("button", "btn-gold", `Открыть за ${price} ⚡`);
        btn.type = "button";
        btn.addEventListener("click", () => handleSelectOrUnlockGuide(guide, btn));
        nodes.push(btn);
      }
    }

    openModal(`${guide.emoji || ""} ${guide.name}`.trim(), nodes);
  }

  async function handleSelectOrUnlockGuide(guide, btn) {
    if (state.me_error) {
      showToast("Нет связи с сервером - покупка недоступна, попробуй позже");
      return;
    }
    const origLabel = btn.textContent;
    btn.disabled = true;
    btn.textContent =
      guide.category === "quest" && guide.quest_completed
        ? "Забираем…"
        : guide.category === "premium" && !guide.is_owned
          ? "Открываем…"
          : "Активируем…";
    haptic("impact", "medium");

    let skinRes = null;
    if (!state.offline) {
      try {
        const res = await apiFetch("/tg/api/skin", {
          method: "POST",
          body: { skin: guide.id }
        });
        skinRes = res;
        if (res.balance !== undefined) state.user.energy = Number(res.balance);
        else if (res.energy !== undefined) state.user.energy = Number(res.energy);
        if (Array.isArray(res.purchased_skins)) state.user.unlocked_skins = res.purchased_skins;
        else if (Array.isArray(res.unlocked_skins)) state.user.unlocked_skins = res.unlocked_skins;
        state.user.active_skin = res.active_skin || guide.id;
      } catch (err) {
        showToast(err.message || "Недостаточно энергии");
        btn.disabled = false;
        btn.textContent = origLabel;
        return;
      }
    } else {
      const unlocked = state.user.unlocked_skins;
      if (!unlocked.includes(guide.id) && Number(guide.price) > 0) {
        if (state.user.energy < Number(guide.price)) {
          showToast("Недостаточно энергии ⚡");
          btn.disabled = false;
          return;
        }
        state.user.energy -= Number(guide.price);
        unlocked.push(guide.id);
      }
      state.user.active_skin = guide.id;
    }

    const unlockedNow = new Set(state.user.unlocked_skins || []);
    unlockedNow.add(state.user.active_skin);
    state.guides.forEach((item) => {
      item.is_active = item.id === state.user.active_skin;
      item.is_owned = item.is_active || unlockedNow.has(item.id) || item.category === "free";
    });

    haptic("notify", "success");
    closeModal();
    renderHeaderAndOracle();
    renderGuidesGrid();
    if (skinRes && skinRes.claimed) {
      showToast(`🎁 ${guide.name} получен за достижение!`);
    } else if (skinRes && skinRes.purchased) {
      showToast(`Проводник ${guide.name} открыт · осталось ${state.user.energy} ⚡`);
    } else {
      showToast(`Проводник ${guide.name} активирован`);
    }
  }

  /* Navigation & Segmented Control */
  function switchTab(tabName, opts = {}) {
    if (state.activeTab === tabName && !opts.force) return;
    if (!opts.silent) haptic("select");
    state.activeTab = tabName;

    document.querySelectorAll(".tab-panel").forEach((panel) => {
      panel.classList.toggle("active", panel.id === `tab-${tabName}`);
    });
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === tabName);
    });

    const activePanel = document.getElementById(`tab-${tabName}`);
    if (!opts.silent && window.gsap && activePanel && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      window.gsap.fromTo(
        activePanel,
        { opacity: 0, y: 10 },
        { opacity: 1, y: 0, duration: 0.28, ease: "power2.out" }
      );
    }
  }

  function switchGrimoireSeg(seg, opts = {}) {
    if (!opts.silent) haptic("select");
    state.grimoireSeg = seg;
    document.querySelectorAll(".seg-btn").forEach((btn) => {
      const active = btn.dataset.seg === seg;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-selected", active ? "true" : "false");
    });
    document.getElementById("grimoire-cards-view").classList.toggle("hidden", seg !== "cards");
    document.getElementById("grimoire-history-view").classList.toggle("hidden", seg !== "history");
  }

  function bindEvents() {
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    // Фильтр-чипсы проводников и гримуара (локальная фильтрация, без API)
    document.querySelectorAll("[data-pfilter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.guidesFilter = btn.dataset.pfilter;
        document.querySelectorAll("[data-pfilter]").forEach((b) => b.classList.toggle("active", b === btn));
        haptic("select");
        renderGuidesGrid();
      });
    });
    document.querySelectorAll("[data-gfilter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.grimoireFilter = btn.dataset.gfilter;
        document.querySelectorAll("[data-gfilter]").forEach((b) => b.classList.toggle("active", b === btn));
        haptic("select");
        renderGrimoire();
      });
    });

    document.getElementById("btn-go-guides").addEventListener("click", () => switchTab("guides"));
    document.getElementById("daily-flip-btn").addEventListener("click", handleDailyFlip);
    document.getElementById("btn-daily-bonus").addEventListener("click", handleDailyBonus);

    document.getElementById("btn-spread-back").addEventListener("click", resetToSpreadList);
    document.getElementById("btn-new-spread").addEventListener("click", resetToSpreadList);
    document.getElementById("btn-reset-picks").addEventListener("click", () => {
      if (state.selectedSpread) openSpreadStage(state.selectedSpread);
    });
    document.getElementById("btn-submit-spread").addEventListener("click", handleSubmitSpread);

    document.querySelectorAll(".seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => switchGrimoireSeg(btn.dataset.seg));
    });

    document.getElementById("modal-close").addEventListener("click", closeModal);
    document.getElementById("modal-backdrop").addEventListener("click", (e) => {
      if (e.target.id === "modal-backdrop") closeModal();
    });

    const promoForm = document.getElementById("promo-form");
    if (promoForm) {
      promoForm.addEventListener("submit", handlePromoSubmit);
    }
  }

  async function handlePromoSubmit(e) {
    e.preventDefault();
    const input = document.getElementById("promo-code-input");
    const btn = document.getElementById("btn-redeem-promo");
    const feedback = document.getElementById("promo-feedback");
    if (!input || !btn || !feedback) return;

    const code = input.value.trim().toUpperCase();
    if (!code) {
      feedback.textContent = "Введи шифр или промокод.";
      feedback.className = "promo-feedback is-err";
      feedback.classList.remove("hidden");
      return;
    }

    btn.disabled = true;
    haptic("impact", "medium");

    if (!state.offline) {
      try {
        const res = await apiFetch("/tg/api/promo", {
          method: "POST",
          body: { code }
        });
        if (res.balance !== undefined) state.user.energy = Number(res.balance);
        renderHeaderAndOracle();
        input.value = "";
        feedback.textContent = res.message || `Шифр активирован: +${res.reward || 0} ✨`;
        feedback.className = "promo-feedback is-ok";
        feedback.classList.remove("hidden");
        showToast(feedback.textContent);
        haptic("notify", "success");
      } catch (err) {
        feedback.textContent = (err && err.message) || "Не удалось активировать шифр.";
        feedback.className = "promo-feedback is-err";
        feedback.classList.remove("hidden");
        showToast(feedback.textContent);
      } finally {
        btn.disabled = false;
      }
      return;
    }

    // Офлайн-превью
    state.user.energy += 50;
    renderHeaderAndOracle();
    input.value = "";
    feedback.textContent = `Демо-режим: шифр ${code} принят (+50 ✨). В Telegram-боте начисляется реальная награда.`;
    feedback.className = "promo-feedback is-ok";
    feedback.classList.remove("hidden");
    showToast("Шифр активирован (+50 ✨ демо)");
    btn.disabled = false;
  }

  function applyInitialView() {
    const params = new URLSearchParams(window.location.search || "");
    const rawView = (params.get("view") || "").trim().toLowerCase();
    const rawTab = (params.get("tab") || "").trim().toLowerCase();
    const focusedSubtitles = {
      guides: "Зал пророков",
      grimoire: "Гримуар Арканов",
      spreads: "Ритуал Таро",
    };

    if (focusedSubtitles[rawView]) {
      document.body.classList.add("focused-view");
      const subEl = document.getElementById("header-subtitle");
      if (subEl) subEl.textContent = focusedSubtitles[rawView];
      switchTab(rawView, { silent: true, force: true });
      if (rawView === "grimoire" && (rawTab === "history" || rawTab === "cards")) {
        switchGrimoireSeg(rawTab, { silent: true });
      }
    } else if (rawView === "oracle") {
      switchTab("oracle", { silent: true, force: true });
    }
  }

  function runEntranceAnimation() {
    if (!window.gsap || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const target = document.querySelector(`#tab-${state.activeTab} .anim-in`)
      ? `#tab-${state.activeTab} .anim-in`
      : `#tab-${state.activeTab}`;
    window.gsap.from(target, {
      opacity: 0,
      y: 16,
      duration: 0.4,
      stagger: 0.08,
      ease: "power2.out",
      clearProps: "transform"
    });
  }

  async function init() {
    if (tg) {
      try {
        tg.ready();
        tg.expand();
        if (tg.setHeaderColor) tg.setHeaderColor("#07080f");
        if (tg.setBackgroundColor) tg.setBackgroundColor("#07080f");
      } catch (_) {
        // Ignore Telegram SDK styling errors
      }
    }

    bindEvents();
    applyInitialView();

    const initData = getInitData();
    if (!initData) {
      enableOfflinePreview();
    } else {
      try {
        const me = await apiFetch("/tg/api/me");
        mergeMePayload(me);
      } catch (err) {
        state.offline = true;
        state.me_error = true;
        const banner = document.getElementById("offline-banner");
        if (banner) {
          const textSpan = banner.querySelector("span:not(.offline-dot)");
          const msg = `⚠️ Ошибка синхронизации с сервером: ${err && err.message ? err.message : "нет ответа"}`;
          if (textSpan) textSpan.textContent = msg;
          else banner.textContent = msg;
          banner.classList.remove("hidden");
        }
      }
    }

    renderHeaderAndOracle();
    renderSpreadsList();
    renderGrimoire();
    renderGuidesGrid();
    runEntranceAnimation();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
