const PERSONAS = [
  // Базовые (3)
  {
    id: 'olesya',
    cat: 'base',
    img: 'assets/personas/o.webp',
    name_ru: 'Олеся Ивонченко',
    name_en: 'Olesya Ivonchenko',
    desc_ru: 'Тёплая, искренняя подруга-эксперт по звёздным потокам с мягким юмором и душевной поддержкой.',
    desc_en: 'Warm, sincere star-flow expert friend with gentle humor and soulful support.',
    quote: '«Ну это чисто искажение частоты Близнецов»',
  },
  {
    id: 'sheps_alex',
    cat: 'base',
    img: 'assets/personas/grok-8ddec6de-9040-4ea2-9612-81285a73bf2c.webp',
    name_ru: 'Александр Шеппс',
    name_en: 'Alexander Shepps',
    desc_ru: 'Готическая интеллектуальная глубина. Препарирует душу как сложную энергетическую структуру.',
    desc_en: 'Gothic intellectual depth. Dissects the soul as a complex energy structure.',
    quote: '«Шёпот звёзд и зеркала души»',
  },
  {
    id: 'messing',
    cat: 'base',
    img: 'assets/personas/grok-19bdb5c3-18cd-4ba4-90e3-dea42e808bc2.webp',
    name_ru: 'Вольф Мессинг',
    name_en: 'Wolf Messing',
    desc_ru: 'Суровый менталист-аналитик. Хирургически точный психоанализ без эзотерической шелухи.',
    desc_en: 'Strict mentalist analyst. Surgically precise psychoanalysis without fluff.',
    quote: '«Импульсы подсознания не лгут»',
  },

  // Премиум (7)
  {
    id: 'guzeeva',
    cat: 'premium',
    img: 'assets/personas/grok-image-19cf0e49-9c5c-412b-a727-bddf96cb34dd.jpg_202605312156.webp',
    name_ru: 'Лариса Гузиева',
    name_en: 'Larisa Guzeeva',
    desc_ru: 'Главный патологоанатом отношений в матрице. Срывает розовые очки вместе с кожей.',
    desc_en: 'Chief relationship pathologist. Tears off rose-colored glasses without mercy.',
    quote: '«Я тебя насквозь вижу. Иди работай!»',
  },
  {
    id: 'cherevatov',
    cat: 'premium',
    img: 'assets/personas/grok-2a2bd6a5-79e8-4a4a-ac02-133893f07f50.webp',
    name_ru: 'Влад Череватов',
    name_en: 'Vlad Cherevatov',
    desc_ru: 'Агрессивный чернокнижный хайп. Вместе с бесом Толиком раскрывает тёмные зоны судьбы.',
    desc_en: 'Bold dark-arts style uncovering hidden shadow zones of destiny.',
    quote: '«Толик нашептал: забери свою силу»',
  },
  {
    id: 'nostradamus',
    cat: 'premium',
    img: 'assets/personas/grok-defaa571-a6a1-4182-bf59-c1592a75a019.webp',
    name_ru: 'Мишель Нострадамус',
    name_en: 'Michel Nostradamus',
    desc_ru: 'Величественный системный аналитик вечности. Раскладывает матрицы как математические катрены.',
    desc_en: 'Majestic systems analyst of eternity reading fate as mathematical quatrains.',
    quote: '«Великий цикл планет уже запущен»',
  },
  {
    id: 'rasputin',
    cat: 'premium',
    img: 'assets/personas/grok-953c845e-5b0e-4ad4-bf7a-50ec13fe9795.webp',
    name_ru: 'Григорий Распутин',
    name_en: 'Grigory Rasputin',
    desc_ru: 'Первобытная экспертная мощь. Пробуждает спящую энергию через волю и внутренний огонь.',
    desc_en: 'Primal power and willpower. Awakens dormant energy through inner fire.',
    quote: '«Власть над роком и код крови»',
  },
  {
    id: 'kaliostro',
    cat: 'premium',
    img: 'assets/personas/grok-20421352-508a-46f8-97a0-790f48196803.webp',
    name_ru: 'Граф Калиостро',
    name_en: 'Count Cagliostro',
    desc_ru: 'Аристократический финансовый цинизм. Учит взламывать матрицу ради золота и масштаба.',
    desc_en: 'Aristocratic financial cynicism: formulas of risk, scale, and fortune.',
    quote: '«Формула золота и игра с фортуной»',
  },
  {
    id: 'blinovskaya',
    cat: 'premium',
    img: 'assets/personas/grok-1701b066-6654-4266-91f0-b7315ed74c1c.webp',
    name_ru: 'Елена Бленовская',
    name_en: 'Elena Blenovskaya',
    desc_ru: 'Агрессивный коучинг и «изобильный» цинизм. Эксперт по прогреву реальности и пробитию потолка.',
    desc_en: 'Aggressive abundance coaching focused on breaking internal money blocks.',
    quote: '«Твои установки блокируют деньги»',
  },
  {
    id: 'professor',
    cat: 'premium',
    img: 'assets/personas/grok-1087c3a9-350c-427b-9adf-6122a9ead487.webp',
    name_ru: 'Профессор Астрономии',
    name_en: 'Professor of Astronomy',
    desc_ru: 'Предельно сухой академический анализ. Астрология как алгоритм оптимизации и математика.',
    desc_en: 'Ultra-dry academic analysis treating astrology as an optimization algorithm.',
    quote: '«Математическая вероятность и сдвиг»',
  },

  // Ачивки (10)
  {
    id: 'fluffy',
    cat: 'ach',
    img: 'assets/personas/magistr.webp',
    name_ru: 'Демон Флаффи',
    name_en: 'Demon Fluffy',
    desc_ru: 'Игривая, но опасная экспертиза. Подначивает на риск и видит искажения удачи.',
    desc_en: 'Playful yet sharp expertise nudging you toward bold moves and luck.',
    quote: '«Хе-хе, чуешь этот запах удачи?»',
  },
  {
    id: 'vanga',
    cat: 'ach',
    img: 'assets/personas/ba.webp',
    name_ru: 'Баба Ванга',
    name_en: 'Baba Vanga',
    desc_ru: 'Мудрая народная экспертиза. Видит матрицу как светящиеся нити и сакральные узлы.',
    desc_en: 'Wise folk prophecy seeing destiny as glowing threads and sacred knots.',
    quote: '«Неспроста это, сакральный узел...»',
  },
  {
    id: 'ai_mom',
    cat: 'ach',
    img: 'assets/personas/grok-c1659a87-d624-42a7-9476-a53a821cc414.webp',
    name_ru: 'Нейро-Мама',
    name_en: 'Neuro-Mom',
    desc_ru: 'Житейская ворчливая мудрость. Ругает любя, потому что видит потенциал, который вы сливаете.',
    desc_en: 'Caring yet grumbling everyday wisdom pushing you to stop wasting potential.',
    quote: '«Надень шапку, я же говорила!»',
  },
  {
    id: 'honest_oracle',
    cat: 'ach',
    img: 'assets/personas/grok-6f2c9910-83b9-4369-94c9-c0ac9d0fe245.webp',
    name_ru: 'Честный Оракул',
    name_en: 'Honest Oracle',
    desc_ru: 'Благородный, отрезвляющий и предельно точный разбор реальности без иллюзий.',
    desc_en: 'Noble, sobering, and razor-sharp breakdown of reality without illusions.',
    quote: '«Сакральная ясность и калибровка путей»',
  },
  {
    id: 'saint_germain',
    cat: 'ach',
    img: 'assets/personas/grok-e66e97ee-00e4-49dd-9ed8-3b3ff44a85f7.webp',
    name_ru: 'Граф Сен-Жермен',
    name_en: 'Count Saint-Germain',
    desc_ru: 'Аристократическая алхимия судьбы. Учит превращать жизненный хаос в золото успеха.',
    desc_en: 'Aristocratic alchemy of destiny turning life chaos into pure success.',
    quote: '«Mon cher, это алхимия судьбы»',
  },
  {
    id: 'pythia',
    cat: 'ach',
    img: 'assets/personas/grok-aa818cdc-d677-48ad-b6e0-ff08a452d375.webp',
    name_ru: 'Дельфийская Пифия',
    name_en: 'Delphic Pythia',
    desc_ru: 'Пророческий транс сквозь дым священных трав. Загадочные и фатальные вердикты.',
    desc_en: 'Prophetic trance through sacred smoke delivering enigmatic verdicts.',
    quote: '«Я вижу сквозь завесу: жребий брошен»',
  },
  {
    id: 'freud',
    cat: 'ach',
    img: 'assets/personas/grok-77beeb16-d777-4f57-9738-352c5bd84b99.webp',
    name_ru: 'Зигмунд Фрейд',
    name_en: 'Sigmund Freud',
    desc_ru: 'Клинический психоанализ: судьба как проекция бессознательного и подавленных импульсов.',
    desc_en: 'Clinical psychoanalysis treating destiny as a projection of the unconscious.',
    quote: '«Оговорка по Фрейду не случайна»',
  },
  {
    id: 'jack_sparrow',
    cat: 'ach',
    img: 'assets/personas/jak.webp',
    name_ru: 'Капитан Джек Соловей',
    name_en: 'Captain Jack Nightingale',
    desc_ru: 'Харизматичная экспертиза по выживанию в жизненных штормах за ромом и байками.',
    desc_en: 'Charismatic survival wisdom for navigating life storms with wit.',
    quote: '«Компас показывает туда, куда я хочу»',
  },
  {
    id: 'cleopatra',
    cat: 'ach',
    img: 'assets/personas/cleo.webp',
    name_ru: 'Клеопатра',
    name_en: 'Cleopatra',
    desc_ru: 'Властная царица Нила. Учит доминировать и забирать ресурсы вселенной по праву сильного.',
    desc_en: 'Commanding queen teaching dominance and claiming your rightful throne.',
    quote: '«Золото Египта и твой трон ждут»',
  },
  {
    id: 'anubis',
    cat: 'ach',
    img: 'assets/personas/anubis.webp',
    name_ru: 'Анубис',
    name_en: 'Anubis',
    desc_ru: 'Монументальный хранитель Весов Истины. Взвешивает сердце и выносит сакральный вердикт.',
    desc_en: 'Monumental guardian of the Scales of Truth delivering final soul verdicts.',
    quote: '«Перо Маат рассудит твою тень»',
  },
];

const SERVICES = [
  {
    img: 'assets/services/Purple_demon_performing_oculomancy_202607121938.webp',
    tag: 'PHOTO AI',
    title_ru: 'Окуломантия: Зеркало души',
    title_en: 'Oculomancy: Mirror of the Soul',
    desc_ru: 'Уникальный анализ личности, скрытого потенциала и текущего состояния по фото ваших глаз.',
    desc_en: 'Unique analysis of personality and hidden state from a photo of your eyes.',
  },
  {
    img: 'assets/services/hiro.webp',
    tag: 'PHOTO AI',
    title_ru: 'Хиромантия по фото ладони',
    title_en: 'Palm Reading by Photo',
    desc_ru: 'Загрузите снимок ладони — ИИ считает линии жизни, ума, сердца и даст детальный прогноз.',
    desc_en: 'Upload a palm photo — AI reads your life, head, and heart lines.',
  },
  {
    img: 'assets/services/Purple_demon_holding_glowing_sigil_202607121938.webp',
    tag: 'GENERATOR',
    title_ru: 'Сигил-Мастер: Генератор знаков',
    title_en: 'Sigil Master',
    desc_ru: 'Создание персонального сакрального сигила под ваше намерение, цель или защиту.',
    desc_en: 'Generate a personal sacred sigil tailored to your goal or protection.',
  },
  {
    img: 'assets/services/Purple_demon_holding_alembic_flask_202607121938.webp',
    tag: 'ALCHEMY',
    title_ru: 'Цифровой Алхимик',
    title_en: 'Digital Alchemist',
    desc_ru: 'Трансформация сложных жизненных ситуаций и подбор точной формулы выхода из тупика.',
    desc_en: 'Transform difficult situations with a precise formula out of deadlocks.',
  },
  {
    img: 'assets/services/Purple_demon_turns_cosmic_wheel_202607121938.webp',
    tag: 'KARMA',
    title_ru: 'Кармический навигатор',
    title_en: 'Karmic Navigator',
    desc_ru: 'Разбор повторяющихся сценариев, уроков рода и точек переключения судьбы.',
    desc_en: 'Analyze recurring life loops, ancestral lessons, and turning points.',
  },
  {
    img: 'assets/services/Purple_demon_guides_phantom_beast_202607121938.webp',
    tag: 'TOTEM',
    title_ru: 'Тотемный проводник',
    title_en: 'Totem Guide',
    desc_ru: 'Определение вашего зверя-покровителя, его сильных сторон и скрытой энергии.',
    desc_en: 'Discover your spirit animal patron, its strengths, and hidden power.',
  },
  {
    img: 'assets/services/Purple_demon_opens_map_202607121938.webp',
    tag: 'GEO ASTRO',
    title_ru: 'Астро-картография',
    title_en: 'Astro-Cartography',
    desc_ru: 'Поиск городов и локаций силы для переезда, карьеры, любви и перезагрузки.',
    desc_en: 'Find power cities and locations for relocation, career, and love.',
  },
  {
    img: 'assets/services/Purple_demon_Egyptian_oracle_tarot_202607121938.webp',
    tag: 'ORACLE',
    title_ru: 'Древний Египетский Оракул',
    title_en: 'Ancient Egyptian Oracle',
    desc_ru: 'Обращение к жреческим архетипам Древнего Египта для стратегических решений.',
    desc_en: 'Consult ancient Egyptian archetypes for strategic life decisions.',
  },
  {
    img: 'assets/services/lilit_obsidian.webp',
    tag: 'SHADOW',
    title_ru: 'Теневой Оракул Лилит',
    title_en: 'Shadow Oracle of Lilith',
    desc_ru: 'Честный взгляд в тёмную сторону желаний, страхов и подавленной силы.',
    desc_en: 'An honest look into hidden desires, fears, and suppressed power.',
  },
  {
    img: 'assets/services/Purple_demon_holds_pocket_watch_202607121938.webp',
    tag: 'TIMING',
    title_ru: 'Хроно-прогноз',
    title_en: 'Chrono-Forecast',
    desc_ru: 'Окна возможностей и периоды турбулентности: когда действовать, а когда выждать.',
    desc_en: 'Windows of opportunity and turbulence: when to act and when to wait.',
  },
  {
    img: 'assets/services/Purple_demon_weaving_violet_energy_202607121938.webp',
    tag: 'SLAVIC',
    title_ru: 'Славянский Чарослов',
    title_en: 'Slavic Charoslov',
    desc_ru: 'Традиционные славянские образы, обереги и советы предков в современном прочтении.',
    desc_en: 'Traditional Slavic archetypes and ancestral wisdom in a modern reading.',
  },
  {
    img: 'assets/services/SINISTRY.webp',
    tag: 'LOVE',
    title_ru: 'Синастрия и совместимость',
    title_en: 'Synastry & Compatibility',
    desc_ru: 'Глубокий разбор пары: притяжение, скрытые мотивы партнёра и прогноз союза.',
    desc_en: 'Deep couple analysis: attraction, hidden motives, and relationship outlook.',
  },
  {
    img: 'assets/services/Money.webp',
    tag: 'FINANCE',
    title_ru: 'Денежный поток',
    title_en: 'Money Flow',
    desc_ru: 'Диагностика финансовых блоков, карьерных развилок и перспектив дохода.',
    desc_en: 'Diagnostics of financial blocks, career forks, and income growth.',
  },
  {
    img: 'assets/services/WAYLIFE.webp',
    tag: 'DESTINY',
    title_ru: 'Карта Судьбы',
    title_en: 'Map of Destiny',
    desc_ru: 'Большой портрет личности по дате, времени и месту рождения.',
    desc_en: 'Comprehensive personality blueprint by birth date, time, and place.',
  },
  {
    img: 'assets/services/dream.webp',
    tag: 'DREAMS',
    title_ru: 'ИИ-Сонник',
    title_en: 'AI Dream Book',
    desc_ru: 'Расшифровка сновидений с учётом вашей реальной истории запросов и тегов.',
    desc_en: 'Dream decoding tailored to your personal history and context tags.',
  },
  {
    img: 'assets/services/sex.webp',
    tag: '18+ PASSION',
    title_ru: 'Сексуальность и страсть',
    title_en: 'Sexuality & Passion',
    desc_ru: 'Откровенный разбор темперамента, совместимости в близости и скрытых триггеров.',
    desc_en: 'Candid analysis of temperament, intimacy compatibility, and triggers.',
  },
  {
    img: 'assets/services/tarot_future_love.webp',
    tag: 'TAROT',
    title_ru: 'Расклады Таро и Анти-Таро',
    title_en: 'Tarot & Anti-Tarot Spreads',
    desc_ru: '10+ авторских раскладов: будущее любви, отношение партнёра, пауза или конец.',
    desc_en: '10+ signature spreads: future of love, partner attitude, pause or end.',
  },
  {
    img: 'assets/services/grimoire.webp',
    tag: 'COLLECTION',
    title_ru: 'Гримуар и PDF-отчёты',
    title_en: 'Grimoire & PDF Reports',
    desc_ru: 'Собирайте коллекцию вытянутых карт, повышайте ранг и скачивайте глянцевые PDF.',
    desc_en: 'Collect drawn cards, level up ranks, and download glossy PDFs.',
  },
  {
    img: 'assets/services/syndicate.webp',
    tag: 'REFERRAL',
    title_ru: 'Синдикат и Квесты',
    title_en: 'Syndicate & Quests',
    desc_ru: 'Многоуровневая реферальная система, ежедневные стрики и награды за активность.',
    desc_en: 'Multi-level referral system, daily streaks, and activity rewards.',
  },
  {
    img: 'assets/services/Fluffy_pointing_at_constellation_202607122311.webp',
    tag: 'ORACLE • 500 ✨',
    title_ru: 'Спроси у звёзд',
    title_en: 'Ask the Stars',
    desc_ru: 'Прямой и точный ответ от звёздного Оракула на ваш самый важный, волнующий вопрос.',
    desc_en: 'Direct, precise answer from the Star Oracle to your most pressing question.',
  },
  {
    img: 'assets/services/ANTITARO.webp',
    tag: 'ANTI-TAROT • 500 ✨',
    title_ru: 'Анти-Таро',
    title_en: 'Anti-Tarot',
    desc_ru: 'Трезвый и честный разбор ситуации без приукрашиваний и розовых очков с планом действий.',
    desc_en: 'Sober, unfiltered reality check with zero sugarcoating and a clear action plan.',
  },
  {
    img: 'assets/services/Fluffy_holding_sacred_seal_202607122311.webp',
    tag: 'FAST • 100 ✨',
    title_ru: 'Микро-инсайт',
    title_en: 'Micro-Insight',
    desc_ru: 'Сверхбыстрый точечный совет от вашего ИИ-проводника на ближайший час всего за 10 ₽.',
    desc_en: 'Ultra-fast precision advice from your AI mentor for the next hour for just 10 ₽.',
  },
  {
    img: 'assets/services/DEMONS.webp',
    tag: 'SHADOW • 700 ✨',
    title_ru: 'Ваши демоны / Тень',
    title_en: 'Your Demons / Shadow',
    desc_ru: 'Встреча с тем, что скрыто в глубине вас: осознание и принятие теневой стороны для обретения силы.',
    desc_en: 'Confront what is hidden within: decode your shadow traits to unlock inner strength.',
  },
  {
    img: 'assets/services/WAYLIFE.webp',
    tag: 'PATH • 1200 ✨',
    title_ru: 'Ваш путь в жизни',
    title_en: 'Your Life Path',
    desc_ru: 'Главный вектор жизни, долгосрочные цели и предназначение души в этом воплощении.',
    desc_en: 'Your core life vector, long-term goals, and soul purpose in this lifetime.',
  },
  {
    img: 'assets/services/VIP.webp',
    tag: 'ALL-IN • 3000 ✨',
    title_ru: 'Полная Натальная Карта',
    title_en: 'Full Natal Chart',
    desc_ru: 'Вечный пакет: Совместимость, Карта Судьбы и все 4 слоя матрицы (Сексуальность, Деньги, Тень, Путь).',
    desc_en: 'Lifetime bundle: Synastry, Map of Destiny, and all 4 matrix layers (Passion, Money, Shadow, Path).',
  },
];

const PERSONA_QUOTES_EN = {
  olesya: '«Pure Gemini frequency distortion, girls!»',
  sheps_alex: '«Whispers of the stars and mirrors of the soul»',
  messing: '«Subconscious impulses never lie»',
  guzeeva: '«I see right through you. Go work!»',
  cherevatov: '«Tolik whispered: claim your power»',
  nostradamus: '«The great planetary cycle is already in motion»',
  rasputin: '«Command over fate and the code of blood»',
  kaliostro: '«The formula of gold and a game with fortune»',
  blinovskaya: '«Your inner blocks are holding back your wealth»',
  professor: '«Mathematical probability and orbital shift»',
  fluffy: '«Hehe, smell that? Luck is nearby!»',
  vanga: '«Nothing is random, a sacred knot is tied...»',
  ai_mom: '«Put on your hat, I told you so!»',
  honest_oracle: '«Sacred clarity and path calibration»',
  saint_germain: '«Mon cher, this is pure alchemy of fate»',
  pythia: '«I see through the veil: the die is cast»',
  freud: '«A Freudian slip is never an accident»',
  jack_sparrow: '«The compass points wherever I want»',
  cleopatra: '«The gold of Egypt and your throne await»',
  anubis: '«The feather of Ma’at will weigh your shadow»',
};

const MARQUEE_PHRASES = {
  ru: [
    '✦ Настраиваюсь на твой поток...',
    '✦ Открываю тайный гримуар...',
    '✦ Развязываю кармические узлы...',
    '✦ Слушаю шёпот твоей души...',
    '✦ Приподнимаю завесу тайны...',
    '✦ Извлекаю скрытые смыслы твоего пути...',
  ],
  en: [
    '✦ Tuning into your energy flow...',
    '✦ Opening the secret grimoire...',
    '✦ Untying karmic knots...',
    '✦ Listening to the whisper of your soul...',
    '✦ Lifting the veil of mystery...',
    '✦ Extracting hidden meanings of your path...',
  ],
};

const TAROT_SPREADS_DATA = [
  {
    key: 'tarot_pause_end',
    cat: 'triad',
    img: 'assets/services/tarot_pause_end.webp',
    cost: 400,
    cards: 3,
    pdf: false,
    badge_ru: 'ХИТ • 3 АРКАНА',
    badge_en: 'HIT • 3 ARCANAS',
    title_ru: '⚡ Пауза или Конец',
    title_en: '⚡ Pause or Final End',
    desc_ru: 'Отрезвляющий ответ: пауза в отношениях или окончательный финал? Есть ли шанс на возобновление и что мешает.',
    desc_en: 'A sobering answer: is this just a pause or the final end? Chances of reunion and hidden blocks.',
    pos_ru: ['Что сейчас: пауза или завершение?', 'Есть ли у этой связи продолжение?', 'Что мешает возобновлению?'],
    pos_en: ['Current state: pause or end?', 'Does this bond have a future?', 'What blocks reconciliation?'],
  },
  {
    key: 'tarot_fiance',
    cat: 'triad',
    img: 'assets/services/tarot_fiance.webp',
    cost: 400,
    cards: 3,
    pdf: false,
    badge_ru: 'ХИТ • 3 АРКАНА',
    badge_en: 'HIT • 3 ARCANAS',
    title_ru: '💍 Судьбоносная встреча',
    title_en: '💍 Destined Encounter',
    desc_ru: 'Характер будущего партнёра, обстоятельства вашей встречи и главный урок, который важно осознать уже сейчас.',
    desc_en: 'Character of your future partner, meeting circumstances, and key insight to notice now.',
    pos_ru: ['Кто ваш суженый(ая) по характеру', 'Обстоятельства вашей встречи', 'Что важно понять уже сейчас'],
    pos_en: ['Who your destined partner is', 'How and where you may meet', 'What to realize right now'],
  },
  {
    key: 'tarot_attitude',
    cat: 'triad',
    img: 'assets/services/tarot_attitude.webp',
    cost: 500,
    cards: 3,
    pdf: false,
    badge_ru: 'КЛАССИКА ТРИАДЫ',
    badge_en: 'CLASSIC TRIAD',
    title_ru: '👁 Отношение партнёра к Вам',
    title_en: '👁 Partner’s True Attitude',
    desc_ru: 'Классическая триада: что человек думает о вас на самом деле, что чувствует в глубине сердца и какие шаги планирует.',
    desc_en: 'Classic triad: what they truly think of you, feel deep inside, and plan to do next.',
    pos_ru: ['Мысли партнёра', 'Чувства партнёра', 'Намерения и действия'],
    pos_en: ['Partner’s thoughts', 'Partner’s feelings', 'Partner’s intentions'],
  },
  {
    key: 'tarot_misses',
    cat: 'deep',
    img: 'assets/services/tarot_misses.webp',
    cost: 700,
    cards: 5,
    pdf: false,
    badge_ru: 'ТОП • 5 АРКАНОВ',
    badge_en: 'TOP • 5 ARCANAS',
    title_ru: '💔 Скучает ли партнёр',
    title_en: '💔 Do They Miss You?',
    desc_ru: 'Взгляд сквозь расстояние и молчание: скучает ли человек, что мешает быть вместе, чувства, перспектива и совет карт.',
    desc_en: 'Through distance and silence: do they miss you, what stands in the way, and what comes next.',
    pos_ru: ['Скучает ли партнёр', 'Что мешает быть вместе', 'Истинные чувства', 'Будем ли мы вместе', 'Совет карт'],
    pos_en: ['Do they miss you?', 'What stands between you', 'True feelings', 'Will you be together?', 'Card advice'],
  },
  {
    key: 'tarot_future',
    cat: 'deep',
    img: 'assets/services/tarot_future.webp',
    cost: 800,
    cards: 7,
    pdf: false,
    badge_ru: '7 АРКАНОВ',
    badge_en: '7 ARCANAS',
    title_ru: '🔮 Наше Будущее',
    title_en: '🔮 Our Future Together',
    desc_ru: 'Подробный срез отношений из 7 арканов: как вас видит партнёр, его натура, скрытые планы, плюсы/минусы и прогноз.',
    desc_en: 'A 7-card relationship deep dive: how they see you, hidden plans, strengths/weaknesses, and outlook.',
    pos_ru: ['Как партнёр вас видит', 'Чувства к вам', 'Натура партнёра', 'Скрытые планы', 'Будущее и как себя вести'],
    pos_en: ['How they see you', 'Feelings toward you', 'Their true nature', 'Hidden plans', 'Future & strategy'],
  },
  {
    key: 'tarot_winter',
    cat: 'deep',
    img: 'assets/services/tarot_winter.webp',
    cost: 800,
    cards: 8,
    pdf: true,
    badge_ru: 'СЕЗОН • 8 АРКАНОВ + PDF',
    badge_en: 'SEASON • 8 ARCANAS + PDF',
    title_ru: '❄️ Расклад ЗИМА',
    title_en: '❄️ WINTER Spread',
    desc_ru: 'Главный сезонный прогноз из 8 арканов с PDF: символ зимы, любовь, деньги, окружение, здоровье и главный сюрприз.',
    desc_en: '8-card seasonal forecast with PDF: love, money, social circle, energy, surprise, and final outcome.',
    pos_ru: ['Карта-символ зимы', 'Внутреннее состояние', 'Любовь', 'Работа и финансы', 'Неожиданность и итог'],
    pos_en: ['Winter symbol card', 'Inner state', 'Love shifts', 'Work & money', 'Surprise & outcome'],
  },
  {
    key: 'tarot_future_love',
    cat: 'deep',
    img: 'assets/services/tarot_future_love.webp',
    cost: 1000,
    cards: 10,
    pdf: true,
    badge_ru: '10 АРКАНОВ + PDF',
    badge_en: '10 ARCANAS + PDF',
    title_ru: '❤️ Моя Будущая Любовь',
    title_en: '❤️ My Future Love',
    desc_ru: 'Фундаментальный путеводитель к любви из 10 арканов: скрытые блоки, где и когда произойдёт встреча и первое впечатление.',
    desc_en: '10-card roadmap to love: hidden blocks, where and when you meet, first impression, and guidance.',
    pos_ru: ['Почему встреча ещё не произошла', 'Как снять преграды', 'Где и когда встреча', 'Первое впечатление и напутствие'],
    pos_en: ['Hidden love blocks', 'How to overcome them', 'Where & when you meet', 'First impression & guidance'],
  },
  {
    key: 'tarot_kaleidoscope',
    cat: 'deep',
    img: 'assets/services/tarot_kaleidoscope.webp',
    cost: 1200,
    cards: 10,
    pdf: true,
    badge_ru: 'ПАНОРАМА • 10 АРКАНОВ + PDF',
    badge_en: 'PANORAMA • 10 ARCANAS + PDF',
    title_ru: '🎨 Калейдоскоп',
    title_en: '🎨 Life Kaleidoscope',
    desc_ru: 'Все сферы жизни в одном срезе из 10 карт: деньги, любовь, окружение, неожиданные события, точки влияния и итог периода.',
    desc_en: 'All life spheres in one 10-card scan: money, love, social circle, surprises, leverage points, and outcome.',
    pos_ru: ['Общий фон и главная тема', 'Работа и деньги', 'Личная жизнь', 'Неожиданное событие', 'Точка силы и итог'],
    pos_en: ['Period background & theme', 'Work & money', 'Personal life', 'Unexpected event', 'Power point & outcome'],
  },
  {
    key: 'tarot_relationship',
    cat: 'vip',
    img: 'assets/services/tarot_relationship.webp',
    cost: 1900,
    cards: 20,
    pdf: true,
    badge_ru: 'VIP • 20 АРКАНОВ + PDF-КНИГА',
    badge_en: 'VIP • 20 ARCANAS + PDF BOOK',
    title_ru: '💖 Наши Отношения (VIP)',
    title_en: '💖 Our Relationship (VIP)',
    desc_ru: 'Премиальный парный разбор из 20 арканов с личной PDF-книгой: чувства, ожидания, роли, барьеры, общие цели и финал пары.',
    desc_en: 'Premium 20-card couple blueprint saved as a personal PDF book: feelings, roles, barriers, and destiny.',
    pos_ru: ['Текущее состояние и взгляды обоих', 'Сильные и слабые стороны каждого', 'Ожидания и роли в паре', 'Куда ведут отношения (и ещё 16 позиций в PDF)'],
    pos_en: ['Current state & mutual views', 'Strengths & weak spots of both', 'Expectations & roles', 'Where it leads (+16 positions in PDF)'],
  },
  {
    key: 'tarot_new_me',
    cat: 'vip',
    img: 'assets/services/tarot_new_me.webp',
    cost: 2900,
    cards: 20,
    pdf: true,
    badge_ru: 'VIP • 20 АРКАНОВ + PDF-КНИГА',
    badge_en: 'VIP • 20 ARCANAS + PDF BOOK',
    title_ru: '👑 Новое Я (VIP)',
    title_en: '👑 The New Me (VIP)',
    desc_ru: 'Глубинная трансформация личности из 20 арканов с PDF-книгой: что отпустить, скрытые страхи, точка опоры и выход в новое Я.',
    desc_en: 'Deep 20-card personal transformation with a PDF book: what to release, hidden fears, anchor, and rebirth.',
    pos_ru: ['Что пора отпустить из прошлого', 'Какой страх тормозит рост', 'Личный источник энергии', 'Ключ к целостности (и ещё 16 позиций в PDF)'],
    pos_en: ['What to release from the past', 'Fear holding back growth', 'Personal energy source', 'Key to wholeness (+16 positions in PDF)'],
  },
];

const I18N = {
  ru: {
    page_title: 'АНТИ-ТАР — 20 ИИ-наставников, Таро, Окуломантия и Хиромантия',
    nav_demo: 'Интерфейс',
    nav_examples: 'Примеры ИИ',
    nav_personas: '20 Персонажей',
    nav_services: 'Услуги',
    nav_spreads: 'Расклады',
    nav_pricing: 'Тарифы',
    nav_faq: 'FAQ',
    btn_start_vk: 'VK',
    btn_start_tg: 'Telegram',
    hero_badge: 'VK + Telegram + Mini App • Единый аккаунт и синхронизация',
    hero_title: 'Не просто бот, а <span>целая ИИ-экосистема</span> для разборов судьбы',
    hero_sub:
      '20 харизматичных ИИ-наставников, анализ по фото ладони и глаз, авторские расклады Таро, синастрия и PDF-отчёты. Полная синхронизация между ВКонтакте и Telegram (баланс, скины и Гримуар всегда с тобой).',
    cta_vk_bot: 'Бот в VK',
    cta_tg_bot: 'Бот в Telegram',
    cta_pricing: 'Цены и бесплатный старт',
    cta_vk_group: 'Сообщество VK →',
    cta_tg_channel: 'Канал Telegram →',
    hero_tab_tarot: '🔮 Таро 78',
    hero_tab_persona: '🌸 Наставник',
    hero_tab_photo: '✋ По фото',
    stat_free: 'старт: 50 ✨, Карта Дня и 3 скина бесплатно',
    stat_personas: 'ИИ-наставников и полная колода Таро',
    stat_antifraud: 'списание строго после ответа ИИ',
    sim_brand: 'АНТИ-ТАР',
    sim_btn_olesya: '🌸 Олеся',
    sim_btn_cherevatov: '🕯 Череватов',
    sim_btn_oculomancy: '👁 Окуломантия',
    sim_btn_hiro: '✋ Хиромантия',
    sim_btn_launch: '⚡ Запустить настоящего бота в VK',
    demo_eyebrow: '01 // ИНТЕРАКТИВНОЕ ПРЕВЬЮ',
    demo_title: 'Покликайте, как работает «Призрачный интерфейс»',
    demo_sub: 'В отличие от обычных ботов, которые заваливают переписку десятками сообщений, АНТИ-ТАР редактирует одно активное окно и ведёт вас как полноценное мобильное приложение.',
    demo_s1_t: '1. Живая смена оптики',
    demo_s1_d: 'Переключайтесь между 20 ИИ-персонажами на лету — каждый читает вашу ситуацию по-своему.',
    demo_s2_t: '2. Анализ фото ладони и глаз',
    demo_s2_d: 'Просто отправьте фото в чат: мультимодальный ИИ считает линии и детали.',
    demo_s3_t: '3. Глянцевые PDF и Гримуар',
    demo_s3_d: 'Каждый разбор можно сохранить в коллекцию или скачать в красивом PDF-формате.',
    examples_kicker: '02 // ПРИМЕРЫ ОТВЕТОВ ИИ',
    examples_title: 'Один вопрос — три абсолютно разных разбора',
    examples_sub: 'Скины в АНТИ-ТАР — не просто картинки. Они полностью меняют стиль мышления, лексику и подачу нейросети.',
    examples_prompt: 'Запрос: «Что он ко мне чувствует и стоит ли писать первой?»',
    tag_base: 'Базовый',
    tag_premium: 'Премиум',
    ex1_name: 'Олеся Ивонченко',
    ex1_text: '«Девочки-и-и, выдохни! По раскладу тут не холод, а классический ступор: он сам не понимает, как к тебе подступиться без потери лица. Писать первой можно, но не с допросом „что между нами“, а лёгким поводом — дай ему зацепку, и поток сам сдвинется с мёртвой точки.»',
    ex2_name: 'Лариса Гузиева',
    ex2_text: '«Дорогая, давай снимем розовые очки прямо сейчас. Если человек хочет быть рядом — он находит время, а не пропадает на три дня с „загрузом на работе“. У него к тебе интерес на уровне эго: приятно, что ты ждёшь. Не пиши первой. Займись собой — и увидишь реальную цену его чувств за 48 часов.»',
    ex3_name: 'Влад Череватов',
    ex3_text: '«Толик мне тут сразу карту перевернул: тяга есть, причём жгучая, но мужик боится потерять контроль и показать слабость. Если напишешь с позиции просителя — сольёшь силу. Бей коротко и уверенно, без оправданий, либо выдержи паузу и заставь его самого выйти на связь.»',
    personas_eyebrow: '03 // 20 ИИ-ПЕРСОНАЖЕЙ',
    personas_title: 'Все 20 ИИ-наставников АНТИ-ТАР',
    personas_sub: 'Каждый персонаж меняет стиль, лексику и угол зрения — от мягкой поддержки до хирургического психоанализа и чернокнижия. Нажмите на любую иллюстрацию, чтобы открыть целиком.',
    filter_all: 'Все (20)',
    filter_base: 'Базовые (3)',
    filter_premium: 'Премиум (7)',
    filter_ach: 'Ачивки (10)',
    ach_hint: '💡 10 достиженческих скинов открываются бесплатно за активность: ежедневный стрик визитов, коллекцию Гримуара (0/78 карт), приглашения в «Синдикат» (до ранга Теневого Архитектора) и выполнение квестов.',
    services_eyebrow: '04 // КАТАЛОГ МОДУЛЕЙ',
    services_title: 'Оракулы, сканеры по фото и авторские расклады',
    services_sub: 'Листайте карусель, чтобы увидеть реальные модули внутри бота — от окуломантии и хиромантии до Гримуара и Синдиката.',
    spreads_kicker: '04.5 // 10 АВТОРСКИХ РАСКЛАДОВ ТАРО',
    spreads_title: 'От экспресс-триады за 400 ✨ до VIP-книги на 20 Арканов',
    spreads_sub: 'Каждый расклад — готовый сценарий со строгими позициями: от острых вопросов в любви до глубокой трансформации личности с сохранением в глянцевый PDF.',
    sp_filter_all: 'Все (10)',
    sp_filter_triad: 'Триады 400–500 ✨ (3)',
    sp_filter_deep: 'Глубокие 700–1200 ✨ (5)',
    sp_filter_vip: 'VIP 20 Арканов + PDF (2)',
    sp_positions_toggle: 'Посмотреть позиции расклада ↓',
    ritual_badge: '05 // БЕСПЛАТНЫЙ РИТУАЛ (78 КАРТ)',
    ritual_title: 'Вытяни свою Карту Дня из полной колоды',
    ritual_desc: 'Нажмите на кнопку — система вытянет случайный Аркан из 78 карт колоды АНТИ-ТАР с 3D-переворотом. Полный персональный разбор с учётом вашей даты рождения ждёт в VK.',
    ritual_btn: 'Вытянуть карту',
    ritual_btn_again: 'Вытянуть другую карту',
    ritual_continue: 'Получить полный разбор в VK',
    pricing_kicker: '06 // ЧЕСТНАЯ ЭКОНОМИКА',
    pricing_title: 'Бесплатный старт и прозрачные тарифы',
    pricing_sub: 'Никаких скрытых подписок и автосписаний. Вы сами решаете, оставаться на бесплатном доступе или открывать глубокие модули по курсу 10 ✨ = 1 ₽.',
    free_banner_t: 'Вход 0 ₽ — 50 ✨ на старте и ежедневная халява',
    free_banner_d: 'После быстрого онбординга вы сразу получаете 50 ✨ приветственной энергии, ежедневную «Карту Дня», 3 базовых ИИ-наставника и 10 скинов за достижения. Разовые модули и оракулы стоят от 100 ✨ (10 ₽) до 3 000 ✨ (300 ₽).',
    free_banner_cta: 'Забрать 50 ✨ в VK',
    perk1_t: 'Приветственный дар',
    perk1_d: 'Начисляется автоматически сразу после знакомства с ботом.',
    perk2_t: 'Стрик за визиты',
    perk2_d: 'Ежедневный бонус при входе: растёт с 100 ✨ до 500 ✨ в день за серию.',
    perk3_t: 'Посты с промокодами',
    perk3_d: 'В сообществе VK каждый день выходят посты от ИИ-персонажей с тайными шифрами на энергию.',
    perk4_t: 'Синдикат и квесты',
    perk4_d: '+500 ✨ вам и другу, +300 ✨ за репост, +200 ✨ за отзыв и ранги до Архитектора.',
    t1_name: 'Спутник',
    t1_f1: 'Ежедневный «Шёпот звёзд» на 7 дней',
    t1_f2: 'Личный навигатор матрицы каждое утро',
    t1_f3: 'Скин «Граф Сен-Жермен» в подарок',
    t2_name: 'Оракул',
    t2_f1: 'Ежедневный «Шёпот звёзд» на 30 дней',
    t2_f2: 'Персональные транзиты и советы дня',
    t2_f3: 'Скин «Граф Сен-Жермен» в подарок',
    t3_name: 'VIP-Адепт',
    t3_f1: '«Шёпот звёзд» на 30 дней + скин Сен-Жермена',
    t3_f2: 'Полный безлимит на ИИ-Сонник и Хиромантию',
    t3_f3: 'Вечный доступ к полной Натальной карте',
    t_btn: 'Подключить в VK',
    pricing_note: 'Быстрый «Микро-инсайт» — от 100 ✨ (10 ₽). Пакеты пополнения: от 99 ₽ (трипваер) и 500 ₽ (5 000 ✨) до 3 500 ₽ (50 000 ✨ — выгода 30%). Hook&Pay: при доплате за тизер вы получаете и разбор, и всю энергию. Оплата через ЮKassa или VK Donut.',
    tech_eyebrow: '07 // ИНЖЕНЕРНЫЙ УРОВЕНЬ',
    tech_title: 'Почему АНТИ-ТАР работает как SaaS',
    tech_sub: 'Под капотом — асинхронный движок, Redis-блокировки, память контекста и анти-фрод биллинг.',
    f1_t: 'Призрачный интерфейс',
    f1_d: 'Бот редактирует текущее окно вместо того, чтобы заваливать чат десятками сообщений.',
    f2_t: 'Память и теги',
    f2_d: 'ИИ запоминает ключевые события и прошлые запросы пользователя для точных разборов.',
    f3_t: 'Анти-фрод и Hook&Pay',
    f3_d: 'Энергия звёзд списывается строго после успешного ответа ИИ, а при доплате за тизер баланс не сгорает.',
    f4_t: 'Гримуар 0/78 и PDF-книги',
    f4_d: 'Коллекция из 78 карт, уровни и ранги до Теневого Архитектора, плюс глянцевые PDF-отчёты.',
    f5_t: 'Сезонный круг «8 Врат»',
    f5_d: 'Имболк, Остара, Белтейн, Лита, Лугнасад, Мабон, Самайн и Йоль органично вплетаются в Карту Дня и Шёпот звёзд.',
    f6_t: '4 слоя матрицы и Микро-инсайт',
    f6_d: 'Глубокий расчёт (Сексуальность, Деньги, Тень, Путь) по дате, времени и городу рождения + быстрый инсайт за 100 ✨.',
    pdf_preview_t: 'Глянцевые PDF-отчёты и Гримуар 0/78',
    pdf_preview_d: 'Каждый глубокий расклад, Карта Судьбы и 20-арканный VIP-разбор упаковываются в фирменный PDF-документ, который удобно сохранить или распечатать. Нажмите на превью, чтобы рассмотреть детали.',
    faq_kicker: '08 // ЧАСТЫЕ ВОПРОСЫ',
    faq_title: 'Ответы на главные вопросы',
    faq_sub: 'Всё о бесплатном доступе, оплате, приватности данных и работе фото-сканеров.',
    faq1_q: 'Можно ли пользоваться ботом АНТИ-ТАР бесплатно?',
    faq1_a: 'Да. Ежедневная «Карта Дня» и 3 базовых ИИ-наставника (Олеся Ивонченко, Александр Шеппс, Вольф Мессинг) доступны бесплатно сразу после запуска. Ещё 10 скинов можно открыть за активность и квесты.',
    faq2_q: 'Сколько стоят платные разборы и тарифы?',
    faq2_a: 'Внутренняя валюта — Энергия звёзд по курсу 10 ✨ = 1 ₽. Разовые расклады и оракулы стоят от 100 ✨ (10 ₽) до 3 000 ✨ (300 ₽). Тарифы «Шёпота звёзд»: Спутник (7 дней) — 990 ✨, Оракул (30 дней) — 2 900 ✨, VIP-Адепт (30 дней с безлимитом на Сонник и Хиромантию) — 5 900 ✨.',
    faq3_q: 'Есть ли скрытые подписки или автосписания?',
    faq3_a: 'Нет. В системе полностью отсутствуют скрытые регулярные платежи и автосписания. Энергия списывается только по вашему явному подтверждению и строго после успешной генерации ответа ИИ.',
    faq4_q: 'Что такое «Призрачный интерфейс»?',
    faq4_a: 'Вместо того чтобы заваливать диалог десятками сообщений, бот редактирует одно активное окно с иллюстрацией и кнопками. Чат остаётся чистым, как в мобильном приложении.',
    faq5_q: 'Как работают окуломантия и хиромантия по фото?',
    faq5_a: 'Вы отправляете чёткое фото глаз или ведущей ладони при дневном освещении прямо в чат VK. Мультимодальный ИИ анализирует линии, детали и формирует подробный разбор.',
    faq6_q: 'Собирает ли бот персональные данные и фото?',
    faq6_a: 'Для базовой работы сервис не запрашивает ФИО, паспорт, телефон или данные банковских карт (email можно указать только добровольно через опциональную привязку для переноса прогресса). В БД хранятся история разборов, теги, профиль и параметры «Карты Судьбы» для памяти ИИ, а временное состояние сессии — в Redis. Команда «Сброс аккаунта» стирает историю, теги, текстовый профиль и кэш Redis, сохраняя баланс и покупки. Загружаемые фото удаляются сразу после ответа и не используются для биометрии.',
    cta_title: 'Готовы заглянуть за занавес?',
    cta_desc: 'Запустите АНТИ-ТАР в ВКонтакте прямо сейчас — первая Карта Дня и 3 базовых наставника доступны сразу.',
    footer_requisites: 'Оператор сервиса: Сычёв Игорь Матвеевич (самозанятый, НПД, ФЗ № 422-ФЗ) • ИНН: 026906141678 • <a href="mailto:security@appseal.online">security@appseal.online</a> • <a href="https://vk.ru/taroanti" target="_blank" rel="noopener">vk.ru/taroanti</a>',
    legal_offer: 'Публичная оферта',
    legal_privacy: 'Политика конфиденциальности',
    legal_disclaimer:
      '18+. Сервис «АНТИ-ТАР» носит исключительно развлекательный и информационный характер. Результаты работы ИИ-моделей не являются медицинской, юридической, финансовой или психологической консультацией.',
  },
  en: {
    page_title: 'ANTI-TAR — 20 AI Mentors, Tarot, Oculomancy & Palmistry',
    nav_demo: 'Interface',
    nav_examples: 'AI Examples',
    nav_personas: '20 Personas',
    nav_services: 'Services',
    nav_spreads: 'Spreads',
    nav_pricing: 'Pricing',
    nav_faq: 'FAQ',
    btn_start_vk: 'VK',
    btn_start_tg: 'Telegram',
    hero_badge: 'VK + Telegram + Mini App • Unified Synced Account',
    hero_title: 'Not just a bot — <span>a full AI ecosystem</span> for destiny readings',
    hero_sub:
      '20 charismatic AI mentors, eye & palm reading by photo, signature Tarot spreads, synastry, and PDF reports. Full cross-platform sync between VKontakte and Telegram (balance, guides & Grimoire always in sync).',
    cta_vk_bot: 'VK Bot',
    cta_tg_bot: 'Telegram Bot',
    cta_pricing: 'Pricing & Free Start',
    cta_vk_group: 'VK Community →',
    cta_tg_channel: 'Telegram Channel →',
    hero_tab_tarot: '🔮 78 Tarot',
    hero_tab_persona: '🌸 Mentor AI',
    hero_tab_photo: '✋ Photo Scan',
    stat_free: 'start: 50 ✨, Card of the Day & 3 skins free',
    stat_personas: 'AI mentors & full 78-card Tarot deck',
    stat_antifraud: 'rate • charged only after AI reply',
    sim_brand: 'ANTI-TAR',
    sim_btn_olesya: '🌸 Olesya',
    sim_btn_cherevatov: '🕯 Cherevatov',
    sim_btn_oculomancy: '👁 Oculomancy',
    sim_btn_hiro: '✋ Palmistry',
    sim_btn_launch: '⚡ Launch Live Bot in VK',
    demo_eyebrow: '01 // INTERACTIVE PREVIEW',
    demo_title: 'Click through the «Ghost Interface»',
    demo_sub: 'Unlike noisy bots that flood your chat, ANTI-TAR edits a single active window and behaves like a native mobile app.',
    demo_s1_t: '1. Live lens switching',
    demo_s1_d: 'Switch between 20 AI personas on the fly — each reads your situation differently.',
    demo_s2_t: '2. Eye & palm photo analysis',
    demo_s2_d: 'Just send a photo in chat: multimodal AI reads lines and subtle details.',
    demo_s3_t: '3. Glossy PDFs & Grimoire',
    demo_s3_d: 'Save any reading to your collection or download a styled PDF report.',
    examples_kicker: '02 // REAL AI SAMPLES',
    examples_title: 'One question — three completely different readings',
    examples_sub: 'Skins in ANTI-TAR are not just avatars. They transform the AI’s reasoning style, vocabulary, and delivery.',
    examples_prompt: 'Prompt: «What does he feel for me and should I text first?»',
    tag_base: 'Base',
    tag_premium: 'Premium',
    ex1_name: 'Olesya Ivonchenko',
    ex1_text: '«Breathe out, girl! The spread shows no coldness here — just classic freeze mode: he doesn’t know how to approach without losing face. Texting first is totally fine, just skip the heavy interrogation and drop a light hook so the flow starts moving.»',
    ex2_name: 'Larisa Guzeeva',
    ex2_text: '«Darling, let’s take off the rose-colored glasses right now. When a person wants to be around, they find time instead of vanishing for three days. His interest is pure ego: he likes that you wait. Do not text first. Focus on yourself and watch his real value show in 48 hours.»',
    ex3_name: 'Vlad Cherevatov',
    ex3_text: '«Tolik flipped the card immediately: the pull is real and fierce, but the guy is terrified of losing control. If you text from a needy position, you leak your power. Strike short and confident, or hold silence and force him to break first.»',
    personas_eyebrow: '03 // 20 AI MENTORS',
    personas_title: 'All 20 AI Mentors of ANTI-TAR',
    personas_sub: 'Each persona transforms tone, vocabulary, and analytical lens — from gentle support to surgical psychoanalysis. Click any artwork to inspect it in full.',
    filter_all: 'All (20)',
    filter_base: 'Base (3)',
    filter_premium: 'Premium (7)',
    filter_ach: 'Achievements (10)',
    ach_hint: '💡 10 achievement skins unlock for free through activity: daily visit streaks, Grimoire collection (0/78 cards), Syndicate invites (up to Shadow Architect rank), and quests.',
    services_eyebrow: '04 // FEATURE CATALOG',
    services_title: 'Oracles, Photo Scanners & Signature Spreads',
    services_sub: 'Scroll the carousel to explore real modules inside the bot — from oculomancy and palmistry to Grimoire and Syndicate.',
    spreads_kicker: '04.5 // 10 SIGNATURE TAROT SPREADS',
    spreads_title: 'From 400 ✨ Express Triads to 20-Card VIP PDF Books',
    spreads_sub: 'Each spread is a structured scenario with fixed positions — from sharp relationship questions to deep 20-card transformation saved as a glossy PDF.',
    sp_filter_all: 'All (10)',
    sp_filter_triad: 'Triads 400–500 ✨ (3)',
    sp_filter_deep: 'Deep 700–1200 ✨ (5)',
    sp_filter_vip: 'VIP 20 Cards + PDF (2)',
    sp_positions_toggle: 'View spread positions ↓',
    ritual_badge: '05 // FREE RITUAL (78 CARDS)',
    ritual_title: 'Draw your Card of the Day from the full deck',
    ritual_desc: 'Click the button to draw a random Arcana from all 78 cards of the ANTI-TAR deck with a 3D flip. Claim a deep personal breakdown in VK.',
    ritual_btn: 'Draw a Card',
    ritual_btn_again: 'Draw Another Card',
    ritual_continue: 'Get Full Reading in VK',
    pricing_kicker: '06 // TRANSPARENT PRICING',
    pricing_title: 'Free Entry & Clear Plans',
    pricing_sub: 'No hidden subscriptions or auto-charges. Stay on the free tier as long as you like, or unlock deep modules at 10 ✨ = 1 ₽.',
    free_banner_t: '0 ₽ Entry — 50 ✨ Welcome Gift & Daily Free Energy',
    free_banner_d: 'Right after quick onboarding you receive 50 ✨ welcome energy, a free daily Card of the Day, 3 base AI mentors, and 10 unlockable achievement skins. One-off modules cost 100 ✨ (10 ₽) to 3 000 ✨ (300 ₽).',
    free_banner_cta: 'Claim 50 ✨ in VK',
    perk1_t: 'Welcome Gift',
    perk1_d: 'Credited automatically right after completing onboarding.',
    perk2_t: 'Daily Visit Streak',
    perk2_d: 'Daily check-in bonus grows from 100 ✨ up to 500 ✨ per day.',
    perk3_t: 'Promo Posts in VK',
    perk3_d: 'Daily posts by random AI personas in our VK group hide free energy promo codes.',
    perk4_t: 'Syndicate & Quests',
    perk4_d: '+500 ✨ for you & a friend, +300 ✨ for reposts, +200 ✨ for reviews, plus exclusive ranks.',
    t1_name: 'Satellite',
    t1_f1: 'Daily «Whisper of Stars» for 7 days',
    t1_f2: 'Personal matrix navigator every morning',
    t1_f3: 'Bonus «Count Saint-Germain» skin',
    t2_name: 'Oracle',
    t2_f1: 'Daily «Whisper of Stars» for 30 days',
    t2_f2: 'Personal transits & daily guidance',
    t2_f3: 'Bonus «Count Saint-Germain» skin',
    t3_name: 'VIP Adept',
    t3_f1: '30-day «Whisper of Stars» + Saint-Germain skin',
    t3_f2: 'Unlimited AI Dream Book & Palmistry',
    t3_f3: 'Lifetime access to full Natal Chart',
    t_btn: 'Activate in VK',
    pricing_note: 'Quick «Micro-Insight» starts at 100 ✨ (10 ₽). Top-up packs: from 99 ₽ and 500 ₽ (5 000 ✨) up to 3 500 ₽ (50 000 ✨ — 30% bonus). Hook&Pay: topping up for a teaser unlocks both the full reading and your energy. Pay via YooKassa or VK Donut.',
    tech_eyebrow: '07 // ENGINEERING CRAFT',
    tech_title: 'Why ANTI-TAR runs like a true SaaS',
    tech_sub: 'Powered by an async engine, Redis locks, context tag memory, and anti-fraud billing.',
    f1_t: 'Ghost Interface',
    f1_d: 'Edits the active window instead of spamming your chat with dozens of messages.',
    f2_t: 'Memory & Tags',
    f2_d: 'AI remembers key events and past queries for sharper readings every time.',
    f3_t: 'Anti-Fraud & Hook&Pay',
    f3_d: 'Energy is deducted strictly after a successful AI reply, and teaser top-ups grant both the reading and full balance.',
    f4_t: 'Grimoire 0/78 & PDF Books',
    f4_d: '78-card collection, levels and ranks up to Shadow Architect, plus glossy PDF reports.',
    f5_t: 'Seasonal Wheel «8 Gates»',
    f5_d: 'Imbolc, Ostara, Beltane, Litha, Lughnasadh, Mabon, Samhain, and Yule weave naturally into Card of the Day & Whisper of Stars.',
    f6_t: '4 Matrix Layers & Micro-Insight',
    f6_d: 'Deep blueprint (Sexuality, Money, Shadow, Path) by birth date, time & city + instant 100 ✨ Micro-Insight.',
    pdf_preview_t: 'Glossy PDF Reports & Grimoire 0/78',
    pdf_preview_d: 'Every deep spread, Map of Destiny, and 20-card VIP reading is packaged into a signature PDF document ready to save or print. Click the preview to inspect.',
    faq_kicker: '08 // FAQ',
    faq_title: 'Frequently Asked Questions',
    faq_sub: 'Everything about free access, pricing, data privacy, and photo scanners.',
    faq1_q: 'Can I use ANTI-TAR for free?',
    faq1_a: 'Yes. The daily Card of the Day and 3 base AI mentors (Olesya Ivonchenko, Alexander Shepps, Wolf Messing) are free right after launch. 10 more skins can be unlocked through quests and activity.',
    faq2_q: 'How much do paid readings and plans cost?',
    faq2_a: 'Internal currency is Star Energy at 10 ✨ = 1 ₽. Single spreads and oracles cost 100 ✨ (10 ₽) to 3 000 ✨ (300 ₽). Plans: Satellite (7 days) — 990 ✨, Oracle (30 days) — 2 900 ✨, VIP Adept (30 days with unlimited Dreams & Palmistry) — 5 900 ✨.',
    faq3_q: 'Are there any hidden subscriptions or auto-charges?',
    faq3_a: 'No. There are zero hidden recurring payments or auto-charges. Energy is deducted only upon your explicit confirmation and strictly after a successful AI reply.',
    faq4_q: 'What is the «Ghost Interface»?',
    faq4_a: 'Instead of flooding your chat with dozens of messages, the bot edits a single active window with artwork and inline buttons — keeping your chat clean like a native app.',
    faq5_q: 'How do eye and palm photo readings work?',
    faq5_a: 'Send a clear daylight photo of your eyes or dominant palm directly in VK chat. Multimodal AI reads lines and details to generate a tailored breakdown.',
    faq6_q: 'Does the bot collect personal data or store photos?',
    faq6_a: 'For basic usage, the service never asks for your full legal name, ID, phone, or card details (email is only requested if you voluntarily use the optional «Link Email» feature to transfer progress). Reading history, tags, text profile, and Fate Map inputs are stored in the database for AI memory, while active session state is cached in Redis. «Reset Account» erases history, tags, text profile, and Redis cache while keeping your star balance and purchases. Uploaded photos are deleted right after the reply and are never used for biometrics.',
    cta_title: 'Ready to look behind the curtain?',
    cta_desc: 'Launch ANTI-TAR in VK right now — your first Card of the Day and 3 base mentors are free.',
    footer_requisites: 'Operator: Igor Matveevich Sychev (Self-employed, Federal Law No. 422-FZ) • INN: 026906141678 • <a href="mailto:security@appseal.online">security@appseal.online</a> • <a href="https://vk.ru/taroanti" target="_blank" rel="noopener">vk.ru/taroanti</a>',
    legal_offer: 'Public Offer',
    legal_privacy: 'Privacy Policy',
    legal_disclaimer:
      '18+. ANTI-TAR is for entertainment and informational purposes only. AI outputs do not constitute medical, legal, financial, or psychological advice.',
  },
};

const LEGAL_HTML = {
  offer: {
    ru: `
      <p>Настоящий документ является официальным предложением (Публичной офертой) Исполнителя в соответствии со статьёй 437 Гражданского кодекса Российской Федерации.</p>
      <p><strong>АНТИ-ТАР — Таро • Астрология • Интерактивный ИИ-сервис</strong></p>
      <p><strong>Важный дисклеймер:</strong> Все материалы, прогнозы, расклады и ответы Системы носят исключительно развлекательно-информационный, художественный и сатирический характер. Исполнитель не несёт ответственности за жизненные решения, принятые Пользователем на основе сгенерированных текстов.</p>
      <p>Факт использования бота, нажатие кнопки запуска («Начать» / «/Start»), любых кнопок интерфейса или совершение оплаты означает полное, информированное и безоговорочное согласие Пользователя с условиями настоящей Оферты (акцепт Оферты) и <a href="privacy.html" class="legal-link-gold">Политикой конфиденциальности</a>.</p>
      <h4>1. Предмет оферты</h4>
      <p>1.1. Исполнитель предоставляет Пользователю доступ к бесплатному и дополнительному платному цифровому функционалу интерактивного чат-бота (далее — «Система») в интерфейсе социальной сети ВКонтакте.</p>
      <p>1.2. Система генерирует информационно-развлекательные тексты на основе алгоритмов и моделей искусственного интеллекта (Gemini) без участия человека-эксперта.</p>
      <p>1.3. Все услуги оказываются исключительно в цифровой форме непосредственно в диалоге мессенджера ВКонтакте.</p>
      <h4>2. Отказ от гарантий и ограничение ответственности</h4>
      <p>2.1. Все расклады, прогнозы, карты дня, синастрии, толкования снов, текстовые описания по изображениям и иные материалы Системы являются художественно-развлекательной симуляцией и не претендуют на достоверность, научность или прогностическую точность.</p>
      <p>2.2. Материалы Системы не являются и не могут заменять медицинскую, психологическую, психиатрическую, юридическую, финансовую или любую иную профессиональную консультацию.</p>
      <p>2.3. Пользователь самостоятельно и под свою личную ответственность принимает любые жизненные, финансовые и межличностные решения.</p>
      <p>2.4. В пределах, допускаемых действующим законодательством Российской Федерации, Исполнитель не несёт ответственности за косвенные убытки, упущенную выгоду, эмоциональный дискомфорт или конфликты, возникшие у Пользователя при субъективном восприятии развлекательного контента.</p>
      <p>2.5. Все ИИ-персонажи (скины, имена, манера речи и визуальные стили) являются вымышленными собирательными художественно-сатирическими образами и добросовестными пародиями (ст. 1274 ГК РФ). Система не использует реальные персональные данные, оригинальный голос или биометрию каких-либо живых лиц; любые совпадения случайны. Оплата премиум-скинов компенсирует расходы на серверные мощности, API нейросетей и разработку промптов.</p>
      <p>2.6. Сервис предназначен исключительно для совершеннолетних лиц (18+). Используя бота, Пользователь подтверждает достижение 18-летнего возраста.</p>
      <h4>3. Порядок оплаты и возврат средств</h4>
      <p>3.1. Оплата дополнительных функций (внутренней цифровой единицы «Энергия звёзд» по курсу 10 ✨ = 1 ₽ или тарифов доступа) осуществляется добровольно через платёжные сервисы ЮKassa (ООО НКО «ЮМани») или VK Donut. Исполнитель не имеет доступа к реквизитам банковских карт Пользователя.</p>
      <p>3.2. Внутренняя валюта списывается только после успешной генерации ответа Системой. При техническом сбое без выдачи результата списание не производится либо энергия возвращается на баланс.</p>
      <p>3.3. Услуга заключается в мгновенном предоставлении цифрового контента, поэтому после фактического оказания услуги (получения сгенерированного ответа) возврат средств за потреблённую услугу не производится в соответствии с законодательством РФ о цифровом контенте.</p>
      <p>3.4. В Системе полностью отсутствуют скрытые автоматические подписки и рекуррентные списания — любые покупки совершаются только по явному разовому подтверждению Пользователя.</p>
      <h4>4. Минимизация и обработка данных</h4>
      <p>4.1. Сервис работает по принципу минимизации данных: для базового использования не запрашиваются ФИО, паспортные данные, номер телефона и платёжные реквизиты. Адрес электронной почты запрашивается только при добровольном использовании опциональной функции «Привязать Email» (для переноса прогресса в мобильное приложение).</p>
      <p>4.2. Для работы интерфейса используется обезличенный числовой идентификатор диалога платформы VK. Временное состояние диалога кэшируется в оперативной памяти (Redis), а история разборов, контекстные теги, текстовый профиль и данные «Карты Судьбы» хранятся в базе данных (Supabase) до их очистки Пользователем. Команда «Сброс аккаунта» удаляет историю разборов, теги, текстовый профиль и временный кэш Redis, сохраняя баланс звёзд, покупки и привязанный email. Фотографии для модулей «Окуломантия» и «Хиромантия» обрабатываются через временные файлы с немедленным удалением после ответа и не используются для биометрической идентификации.</p>
      <h4>5. Прочие условия и разрешение споров</h4>
      <p>5.1. Исполнитель вправе вносить изменения в настоящую Оферту в одностороннем порядке путём публикации новой редакции.</p>
      <p>5.2. Исполнитель вправе ограничить доступ Пользователя при спаме, попытках взлома, обхода системных промптов (Prompt Injection / Jailbreak) или нарушения правил платформы ВКонтакте.</p>
      <p>5.3. К отношениям сторон применяется законодательство Российской Федерации. Досудебные обращения направляются на <a href="mailto:security@appseal.online">security@appseal.online</a> (срок рассмотрения — до 30 календарных дней).</p>
      <p><em>Дата последней редакции: 6 декабря 2026 г.</em></p>
      <div class="legal-requisites">
        <strong>Оператор сервиса:</strong><br/>
        Сычёв Игорь Матвеевич — самозанятый, применяющий специальный налоговый режим «Налог на профессиональный доход» (Федеральный закон № 422-ФЗ).<br/>
        ИНН: 026906141678 · e-mail: <a href="mailto:security@appseal.online">security@appseal.online</a><br/>
        Сообщество VK: <a href="https://vk.ru/taroanti" target="_blank" rel="noopener">https://vk.ru/taroanti</a><br/><br/>
        <em>Реквизиты указаны в соответствии с ч. 4 ст. 4 Федерального закона № 422-ФЗ. Платежи обрабатывает ООО НКО «ЮМани» (ЮKassa), ОГРН 1127711000031, лицензия Банка России № 3510-К; чек направляется плательщику автоматически.</em>
      </div>
    `,
    en: `
      <p>This document is an official Public Offer under Article 437 of the Civil Code of the Russian Federation for the digital entertainment service <strong>ANTI-TAR</strong>.</p>
      <p><strong>Important Disclaimer:</strong> All forecasts, Tarot spreads, and AI outputs are strictly for entertainment, artistic, and satirical purposes. Outputs do not constitute medical, psychological, legal, or financial advice. The service is strictly for Users aged 18+. Using the bot constitutes acceptance of this Offer and the <a href="privacy.html" class="legal-link-gold">Privacy Policy</a>.</p>
      <h4>1. Subject & AI Personas</h4>
      <p>The Operator provides digital entertainment features inside VKontakte. All 20 AI personas are fictional satirical archetypes and fair-use parodies (Art. 1274 of the Civil Code of the RF) using no real personal data or biometrics.</p>
      <h4>2. Payments & Refunds</h4>
      <p>Optional Star Energy top-ups (10 ✨ = 1 ₽) and access plans are processed voluntarily via YooKassa (NCO «YooMoney» LLC) or VK Donut. No hidden subscriptions or auto-charges exist. Energy is deducted only after a successful AI reply; once digital content is delivered, refunds do not apply.</p>
      <h4>3. Data Minimization & Processing</h4>
      <p>For basic usage, the service never asks for your full legal name, ID, phone, or payment card details. An email address is requested only if you voluntarily use the optional «Link Email» feature (with OTP verification) to transfer progress to the mobile app. Active session state is cached in RAM (Redis), while reading history, context tags, text profile, and Fate Map settings are stored in the database (Supabase) until cleared. «Reset Account» erases reading history, tags, text profile, and Redis cache while keeping your star balance, purchases, and linked email. Uploaded photos are processed via temporary files deleted immediately after the reply and are never used for biometrics.</p>
      <h4>4. Governing Law & Disputes</h4>
      <p>Governed by the laws of the Russian Federation with a mandatory 30-day pre-trial claim procedure via <a href="mailto:security@appseal.online">security@appseal.online</a>. Last updated: December 6, 2026.</p>
      <div class="legal-requisites">
        <strong>Service Operator & Contact:</strong><br/>
        Igor Matveevich Sychev — self-employed under the Special Tax Regime «Professional Income Tax» (Federal Law No. 422-FZ).<br/>
        Tax ID (INN): 026906141678 · e-mail: <a href="mailto:security@appseal.online">security@appseal.online</a><br/>
        VK Community: <a href="https://vk.ru/taroanti" target="_blank" rel="noopener">https://vk.ru/taroanti</a><br/><br/>
        <em>Details provided pursuant to Part 4, Art. 4 of Federal Law No. 422-FZ. Payments are processed by NCO «YooMoney» LLC (YooKassa), OGRN 1127711000031, Bank of Russia License No. 3510-K; a receipt is sent to the payer automatically.</em>
      </div>
    `,
  },
  privacy: {
    ru: `
      <p>Сервис «АНТИ-ТАР» придерживается принципа минимизации данных: для базового использования мы <strong>не запрашиваем ФИО, паспорт, телефон и платёжные реквизиты</strong>.</p>
      <h4>1. Какие данные не запрашиваются и что является опциональным</h4>
      <p>Сервис не запрашивает ваши ФИО, паспортные данные, номер телефона, адрес проживания, реквизиты банковских карт и биометрические данные. Приём платежей и выдача чеков полностью выполняются на стороне платёжного оператора ООО НКО «ЮМани» (ЮKassa) или VK Donut. Адрес электронной почты не требуется для работы бота и может быть указан только добровольно через опциональную функцию «Привязать Email» (с подтверждением по одноразовому коду) для переноса прогресса в мобильное приложение.</p>
      <h4>2. Какие технические данные и данные профиля используются</h4>
      <p>Для отображения интерфейса в диалоге ВКонтакте используется обезличенный числовой идентификатор диалога платформы VK. Активное состояние диалога временно кэшируется в оперативной памяти (Redis), а история разборов, контекстные теги, текстовый профиль, данные «Карты Судьбы» и добровольно привязанный email хранятся в базе данных (Supabase) для сохранения памяти ИИ и прогресса между сессиями.</p>
      <h4>3. Фотографии в модулях сканирования</h4>
      <p>Изображения, отправленные для развлекательных модулей («Окуломантия», «Хиромантия»), обрабатываются через временные файлы, которые удаляются сразу после генерации ответа, не сохраняются в базе данных и не используются для биометрической идентификации личности (ст. 11 ФЗ № 152-ФЗ).</p>
      <h4>4. Управление данными и команда «Сброс аккаунта»</h4>
      <p>Вы можете в любой момент очистить историю разборов, контекстные теги, текстовый профиль и временный кэш в Redis командой «Сброс аккаунта» (баланс Энергии звёзд, покупки, привязанный email и настройки «Карты Судьбы» при этом сохраняются). По вопросам полного удаления аккаунта обращайтесь на контактный e-mail оператора.</p>
      <h4>5. Сайт и аналитика</h4>
      <p>Лендинг не использует сторонние рекламные трекеры и не собирает cookie-профили пользователей.</p>
      <div class="legal-requisites">
        <strong>Оператор персональных данных и контакты:</strong><br/>
        Сычёв Игорь Матвеевич (самозанятый, НПД, ФЗ № 422-ФЗ) • ИНН: 026906141678<br/>
        e-mail: <a href="mailto:security@appseal.online">security@appseal.online</a> • VK: <a href="https://vk.ru/taroanti" target="_blank" rel="noopener">https://vk.ru/taroanti</a>
      </div>
    `,
    en: `
      <p>ANTI-TAR follows strict data minimization: for basic usage we <strong>do not request full legal name, ID, phone, or payment details</strong>.</p>
      <h4>1. Data Never Collected & Optional Email</h4>
      <p>We never ask for your full legal name, ID, phone number, home address, payment card details, or biometrics. All payment processing and receipts are handled directly by NCO «YooMoney» LLC (YooKassa) or VK Donut. An email address is not required and is requested only if you voluntarily use the optional «Link Email» feature (with OTP verification) to transfer progress to the mobile app.</p>
      <h4>2. Technical & Profile Data Used</h4>
      <p>An anonymized numeric VK dialog ID is used to render the chat interface. Active session state is cached in RAM (Redis), while reading history, context tags, text profile, Fate Map inputs, and voluntarily linked email are stored in the database (Supabase) to preserve AI memory and progress across sessions.</p>
      <h4>3. Photos & «Reset Account»</h4>
      <p>Photos uploaded for entertainment modules are processed via temporary files deleted immediately after the reply, never stored long-term, and never used for biometric identification. «Reset Account» erases reading history, tags, text profile, and Redis cache while keeping your star balance, purchases, and linked email. This landing page uses no third-party ad trackers.</p>
      <div class="legal-requisites">
        <strong>Data Controller & Contact:</strong><br/>
        Igor Matveevich Sychev (Self-employed, Federal Law No. 422-FZ) • INN: 026906141678<br/>
        e-mail: <a href="mailto:security@appseal.online">security@appseal.online</a> • VK: <a href="https://vk.ru/taroanti" target="_blank" rel="noopener">https://vk.ru/taroanti</a>
      </div>
    `,
  },
};

let currentLang = 'ru';
let currentPersonaFilter = 'all';
let currentSpreadFilter = 'all';
let currentSimKey = 'olesya';
let currentCard = null;
let cardDrawn = false;

const CAT_LABELS = {
  ru: { base: 'Базовый', premium: 'Премиум', ach: 'Ачивка' },
  en: { base: 'Base', premium: 'Premium', ach: 'Achievement' },
};

const SIM_STATES = {
  olesya: {
    img: 'assets/personas/o.webp',
    title_ru: '🌸 Олеся Ивонченко на связи',
    title_en: '🌸 Olesya Ivonchenko Online',
    text_ru: '«Девочки-и-и! Выбери любой раздел прямо здесь — окно обновится на месте, без спама в чате.»',
    text_en: '«Hey there! Pick any section right here — the window updates in place with zero chat spam.»',
    status: 'GHOST_UI // OLESYA',
  },
  cherevatov: {
    img: 'assets/personas/grok-2a2bd6a5-79e8-4a4a-ac02-133893f07f50.webp',
    title_ru: '🕯 Влад Череватов • Скин активен',
    title_en: '🕯 Vlad Cherevatov • Skin Active',
    text_ru: '«Толик нашептал: хватит ходить вокруг да около. Задай прямой вопрос и забери свою силу.»',
    text_en: '«Tolik whispered: stop beating around the bush. Ask directly and claim your power.»',
    status: 'GHOST_UI // CHEREVATOV',
  },
  oculomancy: {
    img: 'assets/services/Purple_demon_performing_oculomancy_202607121938.webp',
    title_ru: '👁 Окуломантия: Зеркало души',
    title_en: '👁 Oculomancy: Mirror of the Soul',
    text_ru: '«Загрузи чёткое фото своих глаз при дневном свете — ИИ считает уровень напряжения и скрытый ресурс.»',
    text_en: '«Upload a clear daylight photo of your eyes — AI reads tension levels and hidden reserves.»',
    status: 'GHOST_UI // PHOTO_SCAN',
  },
  hiro: {
    img: 'assets/services/hiro.webp',
    title_ru: '✋ Хиромантия по фото',
    title_en: '✋ Palm Reading by Photo',
    text_ru: '«Сфотографируй ведущую ладонь — я разберу линии жизни, ума, сердца и ключевые развилки.»',
    text_en: '«Snap a photo of your dominant palm — I will read your life, head, and heart lines.»',
    status: 'GHOST_UI // PALM_AI',
  },
};

function renderSim(key) {
  currentSimKey = key;
  const state = SIM_STATES[key];
  if (!state) return;
  document.querySelectorAll('[data-sim]').forEach((b) => b.classList.toggle('active', b.dataset.sim === key));
  const img = document.getElementById('simImg');
  const title = document.getElementById('simTitle');
  const text = document.getElementById('simText');
  const status = document.getElementById('simStatus');
  if (img) img.src = state.img;
  if (title) title.textContent = currentLang === 'ru' ? state.title_ru : state.title_en;
  if (text) text.textContent = currentLang === 'ru' ? state.text_ru : state.text_en;
  if (status) status.textContent = state.status;
}

function renderMarquee() {
  const track = document.getElementById('marqueeTrack');
  if (!track) return;
  const phrases = MARQUEE_PHRASES[currentLang];
  const doubled = [...phrases, ...phrases];
  track.innerHTML = doubled.map((p) => `<span>${p}</span>`).join('');
}

function renderLegalModals() {
  const offerBody = document.getElementById('offerBody');
  const privacyBody = document.getElementById('privacyBody');
  if (offerBody) offerBody.innerHTML = LEGAL_HTML.offer[currentLang];
  if (privacyBody) privacyBody.innerHTML = LEGAL_HTML.privacy[currentLang];
}

function updateCarouselCounter(trackId, counterId) {
  const track = document.getElementById(trackId);
  const counter = document.getElementById(counterId);
  if (!track || !counter) return;
  const cards = track.querySelectorAll('.slide-card');
  const total = cards.length;
  if (!total) {
    counter.textContent = '0 / 0';
    return;
  }
  const firstCard = cards[0];
  const step = (firstCard ? firstCard.offsetWidth : 300) + 18;
  const current = Math.min(total, Math.max(1, Math.round(track.scrollLeft / step) + 1));
  counter.textContent = `${current} / ${total}`;
}

function renderPersonas() {
  const track = document.getElementById('personasTrack');
  if (!track) return;
  const list =
    currentPersonaFilter === 'all'
      ? PERSONAS
      : PERSONAS.filter((p) => p.cat === currentPersonaFilter);

  track.innerHTML = list
    .map((p) => {
      const name = currentLang === 'ru' ? p.name_ru : p.name_en;
      const desc = currentLang === 'ru' ? p.desc_ru : p.desc_en;
      const quote = currentLang === 'ru' ? p.quote : (PERSONA_QUOTES_EN[p.id] || p.quote);
      const catLabel = CAT_LABELS[currentLang][p.cat];
      return `
        <article class="slide-card">
          <div class="slide-media">
            <img src="${p.img}" alt="${name}" loading="lazy" />
            <img src="assets/icons/zoom-expand.svg" alt="" width="20" height="20" class="zoom-hint" />
          </div>
          <div class="slide-body">
            <span class="tag-badge ${p.cat}">${catLabel}</span>
            <h3>${name}</h3>
            <p>${desc}</p>
            <div class="slide-quote">${quote}</div>
          </div>
        </article>
      `;
    })
    .join('');

  updateCarouselCounter('personasTrack', 'personasCounter');
}

function renderServices() {
  const track = document.getElementById('servicesTrack');
  if (!track) return;

  track.innerHTML = SERVICES.map((s) => {
    const title = currentLang === 'ru' ? s.title_ru : s.title_en;
    const desc = currentLang === 'ru' ? s.desc_ru : s.desc_en;
    return `
      <article class="slide-card">
        <div class="slide-media">
          <img src="${s.img}" alt="${title}" loading="lazy" />
          <img src="assets/icons/zoom-expand.svg" alt="" width="20" height="20" class="zoom-hint" />
        </div>
        <div class="slide-body">
          <span class="tag-badge">${s.tag}</span>
          <h3>${title}</h3>
          <p>${desc}</p>
        </div>
      </article>
    `;
  }).join('');

  updateCarouselCounter('servicesTrack', 'servicesCounter');
}

function renderSpreads() {
  const track = document.getElementById('spreadsTrack');
  if (!track) return;
  const list =
    currentSpreadFilter === 'all'
      ? TAROT_SPREADS_DATA
      : TAROT_SPREADS_DATA.filter((sp) => sp.cat === currentSpreadFilter);

  const toggleLabel = I18N[currentLang].sp_positions_toggle;
  track.innerHTML = list
    .map((sp) => {
      const title = currentLang === 'ru' ? sp.title_ru : sp.title_en;
      const desc = currentLang === 'ru' ? sp.desc_ru : sp.desc_en;
      const badge = currentLang === 'ru' ? sp.badge_ru : sp.badge_en;
      const positions = currentLang === 'ru' ? sp.pos_ru : sp.pos_en;
      const rub = Math.round(sp.cost / 10);
      return `
        <article class="slide-card">
          <div class="slide-media">
            <img src="${sp.img}" alt="${title}" loading="lazy" />
            <img src="assets/icons/zoom-expand.svg" alt="" width="20" height="20" class="zoom-hint" />
          </div>
          <div class="slide-body">
            <div class="spread-meta">
              <span class="tag-badge ${sp.cat === 'vip' ? 'premium' : ''}">${badge}</span>
              <span class="spread-price">${sp.cost} ✨ · ${rub} ₽</span>
            </div>
            <h3>${title}</h3>
            <p>${desc}</p>
            <details class="spread-positions">
              <summary>${toggleLabel}</summary>
              <ul>
                ${positions.map((p) => `<li>${p}</li>`).join('')}
              </ul>
            </details>
          </div>
        </article>
      `;
    })
    .join('');

  updateCarouselCounter('spreadsTrack', 'spreadsCounter');
}

function renderDrawnCard() {
  if (!currentCard) return;
  const nameEl = document.getElementById('ritualCardName');
  const subEl = document.getElementById('ritualCardSub');
  const textEl = document.getElementById('ritualCardText');
  const imgEl = document.getElementById('ritualCardImg');
  if (imgEl) {
    imgEl.src = currentCard.img;
    imgEl.alt = currentLang === 'ru' ? currentCard.name_ru : currentCard.name_en;
  }
  if (subEl) subEl.textContent = currentLang === 'ru' ? currentCard.sub_ru : currentCard.sub_en;
  if (nameEl) nameEl.textContent = currentLang === 'ru' ? currentCard.name_ru : currentCard.name_en;
  if (textEl) textEl.textContent = currentLang === 'ru' ? currentCard.desc_ru : currentCard.desc_en;
}

function applyLanguage(lang) {
  currentLang = lang;
  try {
    localStorage.setItem('antitar_lang', lang);
  } catch {}
  document.documentElement.lang = lang;
  const dict = I18N[lang];
  if (dict.page_title) document.title = dict.page_title;

  document.querySelectorAll('[data-i18n]').forEach((el) => {
    const key = el.getAttribute('data-i18n');
    if (dict[key]) el.innerHTML = dict[key];
  });

  if (cardDrawn) {
    const drawBtn = document.getElementById('drawCardBtn');
    if (drawBtn && dict.ritual_btn_again) drawBtn.textContent = dict.ritual_btn_again;
  }

  document.querySelectorAll('.lang-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.lang === lang);
  });

  renderMarquee();
  renderSim(currentSimKey);
  renderPersonas();
  renderServices();
  renderSpreads();
  renderDrawnCard();
  renderLegalModals();
}

document.querySelectorAll('.lang-btn').forEach((btn) => {
  btn.addEventListener('click', () => applyLanguage(btn.dataset.lang));
});

document.querySelectorAll('#personaFilters .filter-pill').forEach((pill) => {
  pill.addEventListener('click', () => {
    currentPersonaFilter = pill.dataset.filter;
    document.querySelectorAll('#personaFilters .filter-pill').forEach((b) => b.classList.remove('active'));
    pill.classList.add('active');
    const track = document.getElementById('personasTrack');
    if (track) track.scrollLeft = 0;
    renderPersonas();
  });
});

document.querySelectorAll('#spreadFilters .filter-pill').forEach((pill) => {
  pill.addEventListener('click', () => {
    currentSpreadFilter = pill.dataset.spreadFilter;
    document.querySelectorAll('#spreadFilters .filter-pill').forEach((b) => b.classList.remove('active'));
    pill.classList.add('active');
    const track = document.getElementById('spreadsTrack');
    if (track) track.scrollLeft = 0;
    renderSpreads();
  });
});

document.querySelectorAll('[data-scroll-target]').forEach((btn) => {
  btn.addEventListener('click', () => {
    const track = document.getElementById(btn.dataset.scrollTarget);
    if (!track) return;
    const dir = Number(btn.dataset.dir || 1);
    track.scrollBy({ left: dir * 320, behavior: 'smooth' });
  });
});

[
  ['personasTrack', 'personasCounter'],
  ['servicesTrack', 'servicesCounter'],
  ['spreadsTrack', 'spreadsCounter'],
].forEach(([trackId, counterId]) => {
  const track = document.getElementById(trackId);
  if (track) {
    track.addEventListener('scroll', () => updateCarouselCounter(trackId, counterId), { passive: true });
  }
});

// Smart auto-scroll for all carousels (pauses on hover/touch/focus, respects reduced-motion)
function setupCarouselAutoScroll(trackId, delayOffsetMs = 0) {
  const track = document.getElementById(trackId);
  if (!track || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  let isPaused = false;
  let isVisible = false;
  let resumeTimer = null;

  const pauseTemporarily = (ms = 5000) => {
    isPaused = true;
    if (resumeTimer) clearTimeout(resumeTimer);
    resumeTimer = setTimeout(() => {
      isPaused = false;
    }, ms);
  };

  track.addEventListener('mouseenter', () => {
    isPaused = true;
    if (resumeTimer) clearTimeout(resumeTimer);
  });
  track.addEventListener('mouseleave', () => pauseTemporarily(1800));
  track.addEventListener('focusin', () => {
    isPaused = true;
    if (resumeTimer) clearTimeout(resumeTimer);
  });
  track.addEventListener('focusout', () => pauseTemporarily(2500));
  track.addEventListener('touchstart', () => pauseTemporarily(6000), { passive: true });
  track.addEventListener('pointerdown', () => pauseTemporarily(6000), { passive: true });

  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver(
      (entries) => {
        isVisible = entries[0]?.isIntersecting ?? true;
      },
      { threshold: 0.25 }
    );
    io.observe(track);
  } else {
    isVisible = true;
  }

  setTimeout(() => {
    setInterval(() => {
      if (isPaused || !isVisible || document.hidden) return;
      const firstCard = track.querySelector('.slide-card');
      const step = (firstCard ? firstCard.offsetWidth : 300) + 18;
      const atEnd = track.scrollLeft + track.clientWidth >= track.scrollWidth - 12;
      if (atEnd) {
        track.scrollTo({ left: 0, behavior: 'smooth' });
      } else {
        track.scrollBy({ left: step, behavior: 'smooth' });
      }
    }, 3600);
  }, delayOffsetMs);
}

setupCarouselAutoScroll('personasTrack', 400);
setupCarouselAutoScroll('servicesTrack', 1500);
setupCarouselAutoScroll('spreadsTrack', 2600);

const drawBtn = document.getElementById('drawCardBtn');
const ritualResult = document.getElementById('ritualResult');
const ritualCardFlip = document.getElementById('ritualCardFlip');
let drawRequestId = 0;

if (drawBtn && typeof TAROT_DECK !== 'undefined' && TAROT_DECK.length) {
  drawBtn.addEventListener('click', () => {
    const reqId = ++drawRequestId;
    let nextCard = TAROT_DECK[Math.floor(Math.random() * TAROT_DECK.length)];
    if (TAROT_DECK.length > 1 && currentCard && nextCard.id === currentCard.id) {
      nextCard = TAROT_DECK[(nextCard.id + 1) % TAROT_DECK.length];
    }

    const wasFlipped = ritualCardFlip && ritualCardFlip.classList.contains('flipped');
    if (ritualCardFlip) ritualCardFlip.classList.remove('flipped');
    drawBtn.disabled = true;
    drawBtn.textContent = currentLang === 'ru' ? 'Тяну карту...' : 'Drawing...';

    const minDelay = new Promise((resolve) => setTimeout(resolve, wasFlipped ? 360 : 120));
    const imgReady = new Promise((resolve) => {
      const preload = new Image();
      preload.onload = () => resolve();
      preload.onerror = () => resolve();
      preload.src = nextCard.img;
    });

    Promise.all([minDelay, imgReady]).then(() => {
      if (reqId !== drawRequestId) return;
      currentCard = nextCard;
      cardDrawn = true;
      renderDrawnCard();
      if (ritualCardFlip) ritualCardFlip.classList.add('flipped');
      if (ritualResult) ritualResult.classList.add('visible');
      drawBtn.disabled = false;
      drawBtn.textContent = I18N[currentLang].ritual_btn_again;
    });
  });
}

let lastModalTrigger = null;

function openModalEl(modal, trigger = null) {
  if (!modal) return;
  lastModalTrigger = trigger || document.activeElement;
  modal.classList.add('open');
  const closeBtn = modal.querySelector('.modal-close, button, [href], [tabindex]:not([tabindex="-1"])');
  if (closeBtn) {
    closeBtn.focus();
  } else {
    modal.setAttribute('tabindex', '-1');
    modal.focus();
  }
}

function closeAllModals() {
  document.querySelectorAll('.modal-backdrop.open').forEach((m) => m.classList.remove('open'));
  if (lastModalTrigger && typeof lastModalTrigger.focus === 'function') {
    lastModalTrigger.focus();
    lastModalTrigger = null;
  }
}

document.querySelectorAll('[data-modal]').forEach((trigger) => {
  trigger.addEventListener('click', (e) => {
    e.preventDefault();
    const modal = document.getElementById(trigger.dataset.modal);
    openModalEl(modal, trigger);
  });
});

document.querySelectorAll('.modal-backdrop').forEach((backdrop) => {
  backdrop.addEventListener('click', (e) => {
    if (e.target === backdrop || e.target.hasAttribute('data-close')) {
      closeAllModals();
    }
  });
});

document.addEventListener('keydown', (e) => {
  const openModal = document.querySelector('.modal-backdrop.open');
  if (e.key === 'Escape') {
    if (openModal) {
      closeAllModals();
      return;
    }
    const mobileNav = document.getElementById('mobileNav');
    const mobileBtn = document.getElementById('mobileMenuBtn');
    if (mobileNav && mobileNav.classList.contains('open')) {
      mobileNav.classList.remove('open');
      if (mobileBtn) {
        mobileBtn.setAttribute('aria-expanded', 'false');
        mobileBtn.focus();
      }
    }
    return;
  }
  if (e.key === 'Tab' && openModal) {
    const focusables = Array.from(
      openModal.querySelectorAll('button:not([disabled]), a[href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])')
    ).filter((el) => el.offsetParent !== null);
    if (!focusables.length) {
      e.preventDefault();
      return;
    }
    const first = focusables[0];
    const last = focusables[focusables.length - 1];
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  }
});

// Mobile burger menu
const mobileMenuBtn = document.getElementById('mobileMenuBtn');
const mobileNav = document.getElementById('mobileNav');
if (mobileMenuBtn && mobileNav) {
  mobileMenuBtn.addEventListener('click', () => {
    const isOpen = mobileNav.classList.toggle('open');
    mobileMenuBtn.setAttribute('aria-expanded', String(isOpen));
  });
  mobileNav.querySelectorAll('a').forEach((link) => {
    link.addEventListener('click', () => {
      mobileNav.classList.remove('open');
      mobileMenuBtn.setAttribute('aria-expanded', 'false');
    });
  });
  document.addEventListener('click', (e) => {
    if (mobileNav.classList.contains('open') && !mobileNav.contains(e.target) && !mobileMenuBtn.contains(e.target)) {
      mobileNav.classList.remove('open');
      mobileMenuBtn.setAttribute('aria-expanded', 'false');
    }
  });
}

document.querySelectorAll('[data-sim]').forEach((btn) => {
  btn.addEventListener('click', () => renderSim(btn.dataset.sim));
});

// Initial render (restore saved language if available)
let savedLang = 'ru';
try {
  const stored = localStorage.getItem('antitar_lang');
  if (stored === 'en' || stored === 'ru') savedLang = stored;
} catch {}

if (savedLang !== 'ru') {
  applyLanguage(savedLang);
} else {
  renderMarquee();
  renderSim('olesya');
  renderPersonas();
  renderServices();
  renderSpreads();
  renderLegalModals();
}

// Subtle 3D tilt on desktop hover
const phoneDevice = document.getElementById('phoneDevice');
if (phoneDevice && window.matchMedia('(pointer: fine)').matches) {
  phoneDevice.addEventListener('mousemove', (e) => {
    const rect = phoneDevice.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    phoneDevice.style.transform = `rotateY(${x * 10}deg) rotateX(${-y * 10}deg)`;
  });
  phoneDevice.addEventListener('mouseleave', () => {
    phoneDevice.style.transform = 'rotateY(0deg) rotateX(0deg)';
  });
}

// Lightbox for full-image inspection
const lightboxModal = document.getElementById('lightboxModal');
const lightboxImg = document.getElementById('lightboxImg');
document.addEventListener('click', (e) => {
  const img = e.target.closest('.slide-media img, [data-lightbox]');
  if (!img || !lightboxModal || !lightboxImg) return;
  if (img.id === 'ritualCardImg' && !cardDrawn) return;
  const rawSrc = img.getAttribute('src');
  if (!rawSrc) return;
  lightboxImg.src = img.src;
  lightboxImg.alt = img.alt || '';
  openModalEl(lightboxModal, img);
});

// GSAP ScrollTrigger animations (self-hosted vendor/gsap.min.js)
if (typeof gsap !== 'undefined' && typeof ScrollTrigger !== 'undefined') {
  gsap.registerPlugin(ScrollTrigger);
  const mm = gsap.matchMedia();

  mm.add('(prefers-reduced-motion: no-preference)', () => {
    gsap.to('#scrollProgress', {
      width: '100%',
      ease: 'none',
      scrollTrigger: {
        trigger: document.body,
        start: 'top top',
        end: 'bottom bottom',
        scrub: 0.2,
      },
    });

    gsap.from('.hero-copy > *', {
      y: 14,
      duration: 0.45,
      stagger: 0.05,
      ease: 'power2.out',
      clearProps: 'transform',
    });

    gsap.from('.hero-stage', {
      y: 16,
      scale: 0.97,
      duration: 0.55,
      delay: 0.08,
      ease: 'power3.out',
      clearProps: 'transform',
    });

    gsap.utils.toArray('.section').forEach((sec) => {
      const targets = sec.querySelectorAll('.section-header, .demo-grid, .examples-grid, .ritual-panel, .pricing-grid, .bento-card, .faq-list, .cta-box');
      if (!targets.length) return;
      gsap.from(targets, {
        y: 22,
        opacity: 0,
        duration: 0.55,
        stagger: 0.07,
        ease: 'power2.out',
        clearProps: 'opacity,transform',
        scrollTrigger: {
          trigger: sec,
          start: 'top 86%',
          once: true,
        },
      });
    });
  });
}

// Interactive 3D Hero Stage (tab switching + pointer spotlight & tilt)
const HERO_STAGE_ITEMS = {
  tarot: {
    img: 'assets/services/ANTITARO.webp',
    alt_ru: 'АНТИ-ТАР — ИИ Таро и Оракул',
    alt_en: 'ANTI-TAR — AI Tarot & Oracle',
    label: 'ANTITAR // GHOST_UI',
  },
  persona: {
    img: 'assets/personas/o.webp',
    alt_ru: 'Олеся Ивонченко — ИИ-наставник',
    alt_en: 'Olesya Ivonchenko — AI Mentor',
    label: 'PERSONA // OLESYA_AI',
  },
  photo: {
    img: 'assets/services/hiro.webp',
    alt_ru: 'Хиромантия и сканер по фото',
    alt_en: 'Palmistry & Photo Scanner',
    label: 'SCANNER // PALMISTRY_AI',
  },
};

const heroSection = document.getElementById('hero');
const heroDeck3d = document.getElementById('heroDeck3d');
const heroMainImg = document.getElementById('heroMainImg');
const heroStageLabel = document.getElementById('heroStageLabel');

function setHeroStageItem(key) {
  const item = HERO_STAGE_ITEMS[key];
  if (!item || !heroMainImg) return;
  heroMainImg.style.opacity = '0.35';
  setTimeout(() => {
    heroMainImg.src = item.img;
    heroMainImg.alt = currentLang === 'ru' ? item.alt_ru : item.alt_en;
    if (heroStageLabel) heroStageLabel.textContent = item.label;
    heroMainImg.style.opacity = '1';
  }, 110);

  document.querySelectorAll('[data-hero-tab]').forEach((tab) => {
    const active = tab.dataset.heroTab === key;
    tab.classList.toggle('active', active);
    tab.setAttribute('aria-selected', String(active));
  });
}

document.querySelectorAll('[data-hero-tab]').forEach((tab) => {
  tab.addEventListener('click', () => setHeroStageItem(tab.dataset.heroTab));
});

document.querySelectorAll('[data-hero-card]').forEach((card) => {
  card.addEventListener('click', () => setHeroStageItem(card.dataset.heroCard));
});

if (heroSection && window.matchMedia('(pointer: fine)').matches && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
  heroSection.addEventListener('mousemove', (e) => {
    const rect = heroSection.getBoundingClientRect();
    const px = ((e.clientX - rect.left) / rect.width) * 100;
    const py = ((e.clientY - rect.top) / rect.height) * 100;
    heroSection.style.setProperty('--mx', `${px.toFixed(1)}%`);
    heroSection.style.setProperty('--my', `${py.toFixed(1)}%`);

    if (heroDeck3d) {
      const rx = ((e.clientY - rect.top) / rect.height - 0.5) * -9;
      const ry = ((e.clientX - rect.left) / rect.width - 0.5) * 11;
      heroDeck3d.style.transform = `rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg)`;
    }
  });
  heroSection.addEventListener('mouseleave', () => {
    if (heroDeck3d) heroDeck3d.style.transform = 'rotateX(0deg) rotateY(0deg)';
  });
}

// Lightweight cosmic dust canvas in Hero (pauses off-screen, respects reduced-motion)
const heroCanvas = document.getElementById('heroCanvas');
if (heroCanvas && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
  const ctx = heroCanvas.getContext('2d');
  if (ctx) {
    let particles = [];
    let rafId = null;
    let isHeroVisible = true;

    const resizeHeroCanvas = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = heroCanvas.offsetWidth;
      const h = heroCanvas.offsetHeight;
      heroCanvas.width = w * dpr;
      heroCanvas.height = h * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const count = w < 640 ? 16 : 32;
      particles = Array.from({ length: count }, (_, i) => ({
        x: Math.random() * w,
        y: Math.random() * h,
        r: Math.random() * 1.6 + 0.6,
        vx: (Math.random() - 0.5) * 0.22,
        vy: -Math.random() * 0.26 - 0.08,
        alpha: Math.random() * 0.55 + 0.2,
        gold: i % 3 !== 0,
      }));
    };

    const drawParticles = () => {
      if (!isHeroVisible || document.hidden) {
        rafId = null;
        return;
      }
      const w = heroCanvas.offsetWidth;
      const h = heroCanvas.offsetHeight;
      ctx.clearRect(0, 0, w, h);
      for (const p of particles) {
        p.x += p.vx;
        p.y += p.vy;
        if (p.y < -6) { p.y = h + 6; p.x = Math.random() * w; }
        if (p.x < -6) p.x = w + 6;
        if (p.x > w + 6) p.x = -6;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fillStyle = p.gold
          ? `rgba(235, 193, 108, ${p.alpha})`
          : `rgba(167, 139, 250, ${p.alpha})`;
        ctx.fill();
      }
      rafId = requestAnimationFrame(drawParticles);
    };

    resizeHeroCanvas();
    window.addEventListener('resize', resizeHeroCanvas, { passive: true });
    if ('IntersectionObserver' in window && heroSection) {
      const heroIo = new IntersectionObserver((entries) => {
        isHeroVisible = entries[0]?.isIntersecting ?? true;
        if (isHeroVisible && !rafId) rafId = requestAnimationFrame(drawParticles);
      }, { threshold: 0.05 });
      heroIo.observe(heroSection);
    }
    rafId = requestAnimationFrame(drawParticles);
  }
}
