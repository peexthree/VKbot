const PERSONAS = [
  // Базовые (3)
  {
    id: 'olesya',
    cat: 'base',
    img: 'assets/personas/o.webp',
    video: 'assets/video/olesya_loop.mp4?v=2',
    name_ru: 'Олеся',
    name_en: 'Olesya',
    desc_ru: 'Тёплая, искренняя подруга-эксперт по звёздным потокам с мягким юмором и душевной поддержкой.',
    desc_en: 'Warm, sincere star-flow expert friend with gentle humor and soulful support.',
    quote: '«Ну это чисто искажение частоты Близнецов»',
  },
  {
    id: 'sheps_alex',
    cat: 'base',
    img: 'assets/personas/grok-8ddec6de-9040-4ea2-9612-81285a73bf2c.webp',
    video: 'assets/video/sheps_loop.mp4?v=2',
    name_ru: 'Александр',
    name_en: 'Alexander',
    desc_ru: 'Готическая интеллектуальная глубина. Препарирует душу как сложную энергетическую структуру.',
    desc_en: 'Gothic intellectual depth. Dissects the soul as a complex energy structure.',
    quote: '«Шёпот звёзд и зеркала души»',
  },
  {
    id: 'messing',
    cat: 'base',
    img: 'assets/personas/grok-19bdb5c3-18cd-4ba4-90e3-dea42e808bc2.webp',
    video: 'assets/video/messing_loop.mp4',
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
    video: 'assets/video/larisa_loop.mp4',
    name_ru: 'Лариса',
    name_en: 'Larisa',
    desc_ru: 'Главный патологоанатом отношений в матрице. Срывает розовые очки вместе с кожей.',
    desc_en: 'Chief relationship pathologist. Tears off rose-colored glasses without mercy.',
    quote: '«Я тебя насквозь вижу. Иди работай!»',
  },
  {
    id: 'cherevatov',
    cat: 'premium',
    img: 'assets/personas/grok-2a2bd6a5-79e8-4a4a-ac02-133893f07f50.webp',
    video: 'assets/video/cherevatov_loop.mp4?v=2',
    name_ru: 'Влад',
    name_en: 'Vlad',
    desc_ru: 'Агрессивный чернокнижный хайп. Вместе с бесом Толиком раскрывает тёмные зоны судьбы.',
    desc_en: 'Bold dark-arts style uncovering hidden shadow zones of destiny.',
    quote: '«Толик нашептал: забери свою силу»',
  },
  {
    id: 'nostradamus',
    cat: 'premium',
    img: 'assets/personas/grok-defaa571-a6a1-4182-bf59-c1592a75a019.webp',
    video: 'assets/video/nostradamus_loop.mp4',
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
    video: 'assets/video/rasputin_loop.mp4?v=2',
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
    video: 'assets/video/graf_loop.mp4',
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
    video: 'assets/video/elena_loop.mp4',
    name_ru: 'Елена Изобилие',
    name_en: 'Elena Abundance',
    desc_ru: 'Агрессивный коучинг и «изобильный» цинизм. Эксперт по прогреву реальности и пробитию потолка.',
    desc_en: 'Aggressive abundance coaching focused on breaking internal money blocks.',
    quote: '«Твои установки блокируют деньги»',
  },
  {
    id: 'professor',
    cat: 'premium',
    img: 'assets/personas/grok-1087c3a9-350c-427b-9adf-6122a9ead487.webp',
    video: 'assets/video/professor_loop.mp4',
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
    video: 'assets/video/fluffy_loop.mp4',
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
    video: 'assets/video/vanga_loop.mp4',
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
    video: 'assets/video/ai_mom_loop.mp4',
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
    video: 'assets/video/honest_oracle_loop.mp4',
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
    video: 'assets/video/saint_germain_loop.mp4?v=2',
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
    video: 'assets/video/pythia_loop.mp4?v=2',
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
    video: 'assets/video/zigmund_loop.mp4',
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
    video: 'assets/video/jak_loop.mp4',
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
    video: 'assets/video/cleopatra_loop.mp4',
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
    video: 'assets/video/anubis_loop.mp4',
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
    desc_ru: 'Загрузите снимок ладони - ИИ считает линии жизни, ума, сердца и даст детальный прогноз.',
    desc_en: 'Upload a palm photo - AI reads your life, head, and heart lines.',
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
    tag: 'TAROT • 400–2900 ✨',
    title_ru: 'Расклады Таро и Анти-Таро',
    title_en: 'Tarot & Anti-Tarot Spreads',
    desc_ru: '10+ авторских раскладов: будущее любви, отношение партнёра, пауза или конец и трезвый Анти-Таро.',
    desc_en: '10+ signature spreads: future of love, partner attitude, pause or end, and unfiltered Anti-Tarot.',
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
    tag: 'ORACLE • от 200 ✨',
    title_ru: 'Спроси у звёзд',
    title_en: 'Ask the Stars',
    desc_ru: 'Прямой и точный ответ от звёздного Оракула на ваш самый важный, волнующий вопрос.',
    desc_en: 'Direct, precise answer from the Star Oracle to your most pressing question.',
  },
  {
    img: 'assets/services/ANTITARO.webp',
    tag: 'FREE • +100 ✨',
    title_ru: 'Карта Дня',
    title_en: 'Card of the Day',
    desc_ru: 'Ежедневный бесплатный аркан дня с персональным напутствием и наградой +100 ✨ на баланс.',
    desc_en: 'Free daily Arcana pull with personal guidance and a +100 ✨ energy reward.',
  },
  {
    img: 'assets/services/Fluffy_holding_sacred_seal_202607122311.webp',
    tag: 'FAST • 100 ✨',
    title_ru: 'Микро-инсайт',
    title_en: 'Micro-Insight',
    desc_ru: 'Сверхбыстрый точечный совет от вашего ИИ-проводника на ближайший час всего за 100 ✨.',
    desc_en: 'Ultra-fast precision advice from your AI mentor for the next hour for just 100 ✨.',
  },
  {
    img: 'assets/services/DEMONS.webp',
    tag: 'SHADOW • от 400 ✨',
    title_ru: 'Ваши демоны / Тень',
    title_en: 'Your Demons / Shadow',
    desc_ru: 'Встреча с тем, что скрыто в глубине вас: осознание и принятие теневой стороны для обретения силы.',
    desc_en: 'Confront what is hidden within: decode your shadow traits to unlock inner strength.',
  },
  {
    img: 'assets/services/WAYLIFE.webp',
    tag: 'PATH • от 500 ✨',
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
    page_title: 'АНТИ-ТАР - 20 ИИ-наставников, Таро, Окуломантия и Хиромантия',
    nav_showcase: 'Наставники и каталог',
    nav_demo: 'Призрачный UI',
    nav_tech: 'Технологии',
    nav_ritual: 'Карта Дня',
    nav_pricing: 'Тарифы',
    nav_faq: 'FAQ',
    btn_start_vk: 'VK',
    btn_start_tg: 'Telegram',
    hero_badge: 'VK • Telegram • Mini App',
    hero_title: 'Твой личный <span>ИИ-оракул</span> и 20 наставников без воды',
    hero_sub: 'Персональные расклады Таро, сканер ладони и глаз по фото и PDF-отчёты за 15 секунд — в одном чате без спама.',
    cta_vk_bot: 'Попробовать в VK',
    cta_tg_bot: 'Попробовать в Telegram',
    cta_final_vk: 'Забрать 50 ✨ в VK',
    cta_final_tg: 'Забрать 50 ✨ в Telegram',
    trust_1_t: 'Старт за 0&nbsp;₽',
    trust_1_d: '+50 искр бонусов на старте, 3 наставника бесплатно, без привязки карты',
    trust_2_t: 'Без автосписаний',
    trust_2_d: 'Никаких подписок — оплата после ответа, всё прозрачно',
    trust_3_t: 'Единый профиль VK и TG',
    trust_3_d: '78 карт ТАРО, 20 Персонажей, 20+ услуг и разборов',
    hero_tab_tarot: 'Таро 78',
    hero_tab_persona: 'Наставник',
    hero_tab_photo: 'По фото',
    sim_brand: 'АНТИ-ТАР',
    sim_dock_toggle: 'Меню бота',
    sim_btn_menu: 'Гримуар',
    sim_btn_tarot: 'Расклад Таро',
    sim_btn_scan: 'Скан по фото',
    sim_btn_pdf: 'PDF-отчёт',
    sim_btn_vk: 'Открыть VK',
    sim_btn_tg: 'Telegram',
    sim_grim_title: 'Гримуар Арканов',
    sim_grim_hint: 'Тяни видео вверх-вниз - и листай гримуар',
    sim_grim_scrub: 'Тяни, чтобы листать',
    sim_grim_chip1: 'Коллекция: Пентакли',
    sim_tarot_title: 'Расклад «Триада Любви»',
    sim_tarot_prompt: 'Выбери карту интуитивно',
    sim_tarot_again: 'Ещё расклад',
    sim_tag_saved: 'Тег сохранён: Отношения',
    sim_cost_400: 'Списано: 400 ✨',
    sim_cost_250: 'Списано: 250 ✨',
    sim_scan_title: 'Скан по фото',
    sim_scan_running: 'Сканирую…',
    sim_scan_done: 'Готово',
    sim_scan_step1: 'Кадр найден: ладонь, линии сердца и ума',
    sim_scan_step2: 'Холмы и знаки считаны',
    sim_scan_step3: 'Вердикт наставника готов',
    sim_scan_verdict_t: 'Вердикт за 3 секунды',
    sim_scan_verdict: 'Сильный холм Юпитера - лидерская энергия. Фото удалено сразу после ответа.',
    sim_scan_again: 'Сканировать ещё',
    sim_pdf_title: 'PDF «Наше Будущее»',
    sim_pdf_attach: 'Прикрепляю…',
    sim_pdf_attached: 'Прикреплён в это окно',
    sim_bonus: 'Забрать бонус +500 ✨',
    demo_eyebrow: 'ПРИЗРАЧНЫЙ ИНТЕРФЕЙС',
    demo_title: 'Одно живое окно вместо 30 сообщений в чате',
    demo_sub: 'Покликайте кнопки на экране слева: бот не заваливает переписку, а мгновенно перерисовывает одно сообщение - от меню до скана и PDF.',
    demo_s1_t: 'Чистый чат без спама',
    demo_s1_d: 'Меню, выбор колоды, оплата и результат работают в одном редактируемом сообщении.',
    demo_s2_t: 'Окуломантия по фото глаза',
    demo_s2_d: 'Анализ взгляда и радужки за секунды - снимок удаляется сразу после ответа.',
    demo_s3_t: 'Хиромантия по фото ладони',
    demo_s3_d: 'Разбор линий судьбы, ума и сердца с персональными рекомендациями.',
    demo_s4_t: 'Гримуар 78 карт и PDF',
    demo_s4_d: 'Собирайте коллекцию Арканов и выгружайте глубокие расклады в PDF.',
    tech_kicker: 'Технологии и продукт',
    tech_title: 'Под капотом — скорость, память и честный биллинг',
    tech_sub: 'Не шаблонный чат-бот, а полноценная ИИ-система с контекстной памятью и PDF-генератором.',
    tech_c1_t: 'Ghost UI движок',
    tech_c1_d: 'Интерфейс редактирует одно активное окно и блокирует двойные списания через Redis-локи.',
    tech_c2_t: 'Память по тегам',
    tech_c2_d: 'Наставник помнит ваши ключевые события и прошлые расклады - не нужно объяснять всё заново.',
    tech_c3_t: 'Честный биллинг',
    tech_c3_d: 'Курс 10 ✨ = 1 ₽. Энергия списывается строго после того, как ИИ успешно выдал ответ.',
    tech_c4_t: 'PDF-отчёты и Гримуар',
    tech_c4_d: 'Глубокие разборы (до 20 Арканов) сохраняются в оформленный PDF-документ прямо в чат.',
    pdf_label: 'Пример PDF-отчёта · «Наше Будущее»',
    pdf_watch_video: 'Смотреть видео расклада в телефоне',
    examples_kicker: 'Один вопрос — 3 стиля ответа',
    examples_title: 'Один вопрос - три разных характера',
    examples_sub: 'Выбирайте наставника под настроение: от тёплой поддержки до жёсткого разбора.',
    examples_prompt: '«Что он ко мне чувствует и стоит ли писать первой?»',
    tag_base: 'Бесплатно',
    tag_premium: 'Премиум',
    ex1_tab: 'Олеся · Мягко',
    ex2_tab: 'Лариса · Жёстко',
    ex3_tab: 'Влад · С характером',
    ex1_name: 'Олеся:',
    ex1_text: '«Выдохни! Тут не холод, а ступор: он не знает, как подступиться. Напиши первой лёгкий повод - и поток сдвинется.»',
    ex2_name: 'Лариса:',
    ex2_text: '«Снимай розовые очки. Когда человек хочет - он находит время. Не пиши первой: увидишь цену его чувств за 48 часов.»',
    ex3_name: 'Влад:',
    ex3_text: '«Тяга жгучая, но он боится потерять контроль. Не пиши с позиции просителя - бей уверенно либо держи паузу.»',
    showcase_kicker: 'КАТАЛОГ ВОЗМОЖНОСТЕЙ',
    showcase_title: 'Выбери свою судьбу',
    showcase_sub: 'Выберите характер ответа ИИ, полистайте 20 наставников, фото-сканеры и авторские расклады Таро.',
    tab_personas: '20 Наставников',
    tab_services: '25 Модулей',
    tab_spreads: '10 Раскладов',
    filter_all: 'Все (20)',
    filter_base: 'Бесплатные (3)',
    filter_premium: 'Премиум (7)',
    filter_ach: 'За квесты (10)',
    ach_hint: '9 наставников за квесты открываются бесплатно за активность: ежедневные визиты, коллекцию карт и задания внутри бота.',
    services_sub: 'Окуломантия и хиромантия по фото, матрица судьбы, сонник, синастрия и Гримуар.',
    sp_filter_all: 'Все (10)',
    sp_filter_triad: 'Триады 400–500 ✨',
    sp_filter_deep: 'Глубокие 700–1200 ✨',
    sp_filter_vip: 'VIP 20 Арканов + PDF',
    sp_positions_toggle: 'Посмотреть позиции расклада ↓',
    ritual_badge: 'ПОПРОБУЙ ПРЯМО СЕЙЧАС',
    ritual_title: 'Вытяни свою Карту Дня из 78 Арканов',
    ritual_desc: 'Нажмите на кнопку — вытянем карту из полной колоды АНТИ-ТАР. Персональный разбор по вашей дате рождения ждёт в боте.',
    ritual_btn: 'Вытянуть карту',
    ritual_btn_again: 'Вытянуть другую карту',
    ritual_continue_vk: 'Полный разбор в VK',
    ritual_continue_tg: 'Полный разбор в Telegram',
    pricing_kicker: 'ТАРИФЫ И СТАРТ',
    pricing_kicker: 'СВОБОДНЫЙ ДОСТУП И ПОДДЕРЖКА',
    pricing_title: 'Начните бесплатно — всё главное уже открыто',
    pricing_sub: 'Карта Дня, 50 ✨ на старте и 12 наставников доступны бесплатно. А если захотите отблагодарить проект — можно открыть ещё больше возможностей.',
    pricing_rate_pill: 'Курс: <strong>10 ✨ = 1 ₽</strong> · Без автосписаний',
    pricing_toggle: 'Поддержать проект и открыть больше возможностей',
    free_banner_t: 'Бесплатный старт: 50 ✨ + Карта Дня + 3 наставника',
    free_banner_d: 'Попробуйте бота сразу после запуска без привязки карты. Ежедневные бонусы и квесты дают бесплатную энергию.',
    free_banner_vk: 'Забрать в VK',
    free_banner_tg: 'Забрать в TG',
    promo_banner_t: 'Активировать тайный шифр или промокод',
    promo_banner_d: 'Введи секретный шифр из поста канала или промокод, чтобы забрать энергию в Telegram или скопировать для VK-бота.',
    promo_btn_tg: 'Активировать в TG',
    promo_btn_vk: 'Для VK',
    promo_placeholder: 'ЗВЕЗДА-777',
    hero_stage_label: 'Таро · 78 Арканов',
    hero_online: 'Онлайн',
    sim_msg_counter: 'Сообщений в чате: 1',
    footer_vk: 'Сообщество VK',
    footer_tg: 'Канал TG',
    t1_dur: 'ПАКЕТ ЭНЕРГИИ',
    t1_name: 'Старт · Энергия',
    t1_f1: 'Хватает на 2–3 расклада Таро, Сонник или Синастрию',
    t1_f2: 'Единый баланс для VK, Telegram и Mini App',
    t1_f3: 'Разовый платёж без подписок и автосписаний',
    t2_dur: 'ВЕЧНЫЙ ДОСТУП',
    t2_name: 'Натальная Карта',
    t2_f1: 'Полный разбор всех сфер личности, кармы, денег и любви',
    t2_f2: 'Вечный доступ к натальным разделам + PDF-отчёт',
    t2_f3: 'Глубокая память по тегам в VK и Telegram',
    t3_badge: '★ Максимум выгоды',
    t3_dur: '30 ДНЕЙ · VIP',
    t3_name: 'VIP-Адепт',
    t3_f1: 'Утренний «Шёпот звёзд» + наставник «Граф Сен-Жермен»',
    t3_f2: 'Безлимит на ИИ-Сонник и Хиромантию на 30 дней',
    t3_f3: 'Вечный доступ к Полной Натальной Карте',
    t_btn_vk: 'В VK',
    t_btn_tg: 'В Telegram',
    faq_kicker: 'Частые вопросы',
    faq_title: 'Главное за 30 секунд',
    faq1_q: 'Можно ли пользоваться бесплатно?',
    faq1_a: 'Да. При старте вы получаете 50 ✨, ежедневную «Карту Дня» и 3 базовых ИИ-наставников бесплатно. Ещё 9 наставников открываются бесплатно за активность и квесты, а Граф Сен-Жермен — со статусом VIP.',
    faq5_q: 'Что такое Энергия звёзд (✨) и сколько списывается за расклад?',
    faq5_a: 'Это внутренняя валюта по курсу 10 ✨ = 1 ₽. Микро-инсайт стоит 100 ✨ (10 ₽), триады Таро — 400–500 ✨ (40–50 ₽), глубокие разборы — 700–1200 ✨, VIP на 20 Арканов с PDF-книгой — 1900–2900 ✨.',
    faq6_q: 'Что будет, если энергии ✨ не хватает?',
    faq6_a: 'Баланс никогда не уходит в минус. Бот заранее предупредит перед запуском платного модуля и предложит бесплатные способы пополнения (ежедневный стрик, квесты, рефералы) или пополнение от 99 ₽ (1 200 ✨ или 75 ⭐).',
    faq2_q: 'Есть ли скрытые подписки или автосписания?',
    faq2_a: 'Нет. Регулярных автосписаний нет: энергия (10 ✨ = 1 ₽) списывается только по вашему подтверждению и строго после готового ответа ИИ.',
    faq7_q: 'Правда ли расклад готовится за 15 секунд?',
    faq7_a: 'Да. Асинхронная очередь и Ghost UI без пересылки лишних сообщений позволяют получать большинство ответов и раскладов за 10–15 секунд.',
    faq3_q: 'Как работают хиромантия и окуломантия по фото?',
    faq3_a: 'Отправьте чёткое фото ладони или глаз при дневном свете прямо в чат — ИИ разберёт детали, а сам снимок удаляется сразу после ответа и не используется для биометрии.',
    faq4_q: 'Синхронизируются ли VK и Telegram?',
    faq4_a: 'Да, в боте есть единый аккаунт: ваш баланс энергии, открытые персонажи и собранная коллекция Гримуара синхронизируются между VK, Telegram и Mini App.',
    cta_title: 'Готовы заглянуть за занавес?',
    cta_desc: 'Запустите АНТИ-ТАР в VK или Telegram — 50 ✨, 3 наставника и Карта Дня уже ждут внутри.',
    footer_requisites: 'Оператор сервиса: Сычёв Игорь Матвеевич (самозанятый, НПД, ФЗ № 422-ФЗ) • ИНН: 026906141678 • <a href="mailto:security@appseal.online">security@appseal.online</a> • <a href="https://vk.ru/taroanti" target="_blank" rel="noopener">vk.ru/taroanti</a>',
    legal_offer: 'Публичная оферта',
    legal_privacy: 'Политика конфиденциальности',
    legal_disclaimer: '18+. Сервис «АНТИ-ТАР» носит исключительно развлекательный и информационный характер. Результаты работы ИИ-моделей не являются медицинской, юридической, финансовой или психологической консультацией.',
  },
  en: {
    page_title: 'ANTI-TAR - 20 AI Mentors, Tarot, Oculomancy & Palmistry',
    nav_showcase: 'Mentors & Catalog',
    nav_demo: 'Ghost UI',
    nav_tech: 'Tech',
    nav_ritual: 'Daily Card',
    nav_pricing: 'Pricing',
    nav_faq: 'FAQ',
    btn_start_vk: 'VK',
    btn_start_tg: 'Telegram',
    hero_badge: 'VK • Telegram • Mini App',
    hero_title: 'Your personal <span>AI Oracle</span> & 20 mentors - zero fluff',
    hero_sub: 'Personal Tarot spreads, eye & palm photo scanner, and PDF reports in 15 seconds - inside one spam-free chat.',
    cta_vk_bot: 'Try in VK',
    cta_tg_bot: 'Try in Telegram',
    cta_final_vk: 'Claim 50 ✨ in VK',
    cta_final_tg: 'Claim 50 ✨ in Telegram',
    trust_1_t: '0&nbsp;₽ Start',
    trust_1_d: '+50 bonus sparks on start, 3 mentors free, no card required',
    trust_2_t: 'No auto-charges',
    trust_2_d: 'No subscriptions — pay only after the answer, fully transparent',
    trust_3_t: 'Unified VK &amp; TG Profile',
    trust_3_d: '78 Tarot cards, 20 AI Mentors, 20+ tools and readings',
    hero_stage_label: 'Tarot · 78 Arcana',
    hero_online: 'Online',
    sim_msg_counter: 'Messages in chat: 1',
    footer_vk: 'VK Community',
    footer_tg: 'TG Channel',
    hero_tab_tarot: '78 Tarot',
    hero_tab_persona: 'Mentor AI',
    hero_tab_photo: 'Photo Scan',
    sim_brand: 'ANTI-TAR',
    sim_dock_toggle: 'Bot Menu',
    sim_btn_menu: 'Grimoire',
    sim_btn_tarot: 'Tarot Spread',
    sim_btn_scan: 'Photo Scan',
    sim_btn_pdf: 'PDF Report',
    sim_btn_vk: 'Open VK',
    sim_btn_tg: 'Telegram',
    sim_grim_title: 'Grimoire of Arcana',
    sim_grim_hint: 'Drag the video up and down to flip through the grimoire',
    sim_grim_scrub: 'Drag to browse',
    sim_grim_chip1: 'Collection: Pentacles',
    sim_tarot_title: 'Love Triad Spread',
    sim_tarot_prompt: 'Pick a card by intuition',
    sim_tarot_again: 'Draw again',
    sim_tag_saved: 'Tag saved: Relationships',
    sim_cost_400: 'Charged: 400 ✨',
    sim_cost_250: 'Charged: 250 ✨',
    sim_scan_title: 'Photo scan',
    sim_scan_running: 'Scanning…',
    sim_scan_done: 'Done',
    sim_scan_step1: 'Frame found: palm, heart and mind lines',
    sim_scan_step2: 'Mounts and marks read',
    sim_scan_step3: 'Mentor verdict ready',
    sim_scan_verdict_t: 'Verdict in 3 seconds',
    sim_scan_verdict: 'Strong Mount of Jupiter - leadership energy. Photo deleted right after the reply.',
    sim_scan_again: 'Scan again',
    sim_pdf_title: 'PDF "Our Future"',
    sim_pdf_attach: 'Attaching…',
    sim_pdf_attached: 'Attached in this window',
    sim_bonus: 'Claim bonus +500 ✨',
    demo_eyebrow: 'GHOST INTERFACE',
    demo_title: 'One live window instead of 30 chat messages',
    demo_sub: 'Click the buttons on the left: the bot never floods your chat and smoothly rewrites a single message from menu to scan and PDF.',
    demo_s1_t: 'Clean chat, zero spam',
    demo_s1_d: 'Menu, deck selection, billing, and results stay inside one editable window.',
    demo_s2_t: 'Eye photo oculomancy',
    demo_s2_d: 'Reads gaze and iris patterns in seconds - photo deleted right after reply.',
    demo_s3_t: 'Palm photo palmistry',
    demo_s3_d: 'Detailed reading of life, head, and heart lines with personal advice.',
    demo_s4_t: '78-card Grimoire & PDF',
    demo_s4_d: 'Collect Arcana and export deep spreads into formatted PDF documents.',
    tech_kicker: 'TECHNOLOGY & PRODUCT',
    tech_title: 'Under the hood: speed, memory & fair billing',
    tech_sub: 'Not a template chatbot - a full AI platform with tag memory and a PDF engine.',
    tech_c1_t: 'Ghost UI Engine',
    tech_c1_d: 'Edits one active window in place and prevents double charges via Redis locks.',
    tech_c2_t: 'Tag Memory',
    tech_c2_d: 'Your mentor remembers key life events and past readings - no repeating yourself.',
    tech_c3_t: 'Fair Billing',
    tech_c3_d: 'Rate 10 ✨ = 1 ₽. Energy is deducted strictly after the AI delivers a reply.',
    tech_c4_t: 'PDF Reports & Grimoire',
    tech_c4_d: 'Deep spreads (up to 20 Arcana) export directly to chat as polished PDF files.',
    pdf_label: 'Sample PDF Report · «Our Future»',
    pdf_watch_video: 'Watch spread video in phone',
    examples_kicker: 'One question — 3 styles',
    examples_title: 'One question - three distinct personalities',
    examples_sub: 'Pick a mentor for your mood: from warm support to unfiltered reality checks.',
    examples_prompt: '«What does he feel for me and should I text first?»',
    tag_base: 'Free',
    tag_premium: 'Premium',
    ex1_tab: 'Olesya · Warm',
    ex2_tab: 'Larisa · Direct',
    ex3_tab: 'Vlad · Bold',
    ex1_name: 'Olesya:',
    ex1_text: '«Breathe out! It is not coldness, just freeze mode. Drop a light hook first - and the flow starts moving.»',
    ex2_name: 'Larisa:',
    ex2_text: '«Take off the rose-colored glasses. When someone wants to be around, they find time. Hold back and watch.»',
    ex3_name: 'Vlad:',
    ex3_text: '«The pull is fierce, but he fears losing control. Never text needy - strike confident or hold silence.»',
    showcase_kicker: 'EXPLORE FEATURES',
    showcase_title: 'Choose Your Destiny',
    showcase_sub: 'Compare AI reply styles, browse 20 mentors, photo scanners, and signature Tarot spreads.',
    tab_personas: '20 Mentors',
    tab_services: '25 Modules',
    tab_spreads: '10 Spreads',
    filter_all: 'All (20)',
    filter_base: 'Free (3)',
    filter_premium: 'Premium (7)',
    filter_ach: 'Quests (10)',
    ach_hint: '10 quest mentors unlock for free via daily streaks, card collection, and in-bot tasks.',
    services_sub: 'Oculomancy & palmistry by photo, Destiny Matrix, Dream Book, synastry, and Grimoire.',
    sp_filter_all: 'All (10)',
    sp_filter_triad: 'Triads 400–500 ✨',
    sp_filter_deep: 'Deep 700–1200 ✨',
    sp_filter_vip: 'VIP 20 Cards + PDF',
    sp_positions_toggle: 'View spread positions ↓',
    ritual_badge: 'TRY RIGHT NOW',
    ritual_title: 'Draw your Card of the Day from 78 Arcana',
    ritual_desc: 'Click to pull a random card from the full ANTI-TAR deck. A full personal breakdown awaits inside the bot.',
    ritual_btn: 'Draw a Card',
    ritual_btn_again: 'Draw Another Card',
    ritual_continue_vk: 'Full reading in VK',
    ritual_continue_tg: 'Full reading in Telegram',
    pricing_kicker: 'PRICING & FREE START',
    pricing_kicker: 'FREE ACCESS & SUPPORT',
    pricing_title: 'Start free — everything essential is already open',
    pricing_sub: 'Daily Card, 50 ✨ on start, and 13 mentors are available for free. If you want to support the project, you can unlock even more possibilities.',
    pricing_rate_pill: 'Rate: <strong>10 ✨ = 1 ₽</strong> · No auto-charges',
    pricing_toggle: 'Support the project & unlock more possibilities',
    free_banner_t: 'Free start: 50 ✨ + Daily Card + 3 mentors',
    free_banner_d: 'Try the bot immediately with no card required. Daily streaks and quests grant free energy.',
    free_banner_vk: 'Claim in VK',
    free_banner_tg: 'Claim in TG',
    promo_banner_t: 'Redeem a secret cipher or promo code',
    promo_banner_d: 'Enter a secret cipher from our channel or a promo code to activate energy in Telegram or copy it for VK.',
    promo_btn_tg: 'Redeem in TG',
    promo_btn_vk: 'For VK',
    promo_placeholder: 'STAR-777',
    t1_dur: 'ENERGY PACK',
    t1_name: 'Start · Energy',
    t1_f1: 'Enough for 2–3 Tarot spreads, Dream Book, or Synastry',
    t1_f2: 'Unified balance across VK, Telegram, and Mini App',
    t1_f3: 'One-time purchase with zero auto-charges',
    t2_dur: 'LIFETIME ACCESS',
    t2_name: 'Full Natal Chart',
    t2_f1: 'Full breakdown of personality, karma, money, and love',
    t2_f2: 'Lifetime access to natal modules + PDF report',
    t2_f3: 'Deep tag memory synced across VK and Telegram',
    t3_badge: '★ Best Value',
    t3_dur: '30 DAYS · VIP',
    t3_name: 'VIP Adept',
    t3_f1: 'Morning «Whisper of Stars» + «Count Saint-Germain» mentor',
    t3_f2: 'Unlimited AI Dream Book & Palmistry for 30 days',
    t3_f3: 'Lifetime access to Full Natal Chart',
    t_btn_vk: 'In VK',
    t_btn_tg: 'In Telegram',
    faq_kicker: 'FAQ',
    faq_title: 'Key answers in 30 seconds',
    faq1_q: 'Can I use ANTI-TAR for free?',
    faq1_a: 'Yes. You get 50 ✨ on start, a free daily Card of the Day, and 3 base AI mentors. 10 more mentors unlock for free via quests, and Count Saint-Germain unlocks with VIP.',
    faq5_q: 'What is Star Energy (✨) and how much does a reading cost?',
    faq5_a: 'Star Energy is our in-bot currency at 10 ✨ = 1 ₽. Micro-Insight costs 100 ✨ (10 ₽), Tarot triads are 400–500 ✨, deep spreads are 700–1200 ✨, and VIP 20-card PDF books are 1900–2900 ✨.',
    faq6_q: 'What happens if I run out of ✨ energy?',
    faq6_a: 'Your balance never goes negative. The bot warns you before running a paid module and offers free ways to earn energy (daily streaks, quests, referrals) or top-ups from 99 ₽ (1 200 ✨ or 75 ⭐).',
    faq2_q: 'Are there hidden subscriptions or auto-charges?',
    faq2_a: 'No. There are zero auto-charges: Star Energy (10 ✨ = 1 ₽) is deducted only after your confirmation and a completed AI reply.',
    faq7_q: 'Does a reading really take 15 seconds?',
    faq7_a: 'Yes. Async generation and Ghost UI without message spam deliver most readings in 10–15 seconds.',
    faq3_q: 'How do palm and eye photo readings work?',
    faq3_a: 'Send a clear daylight photo of your palm or eyes directly in chat - AI analyzes the details, and your photo is deleted immediately after replying.',
    faq4_q: 'Do VK and Telegram sync?',
    faq4_a: 'Yes, one unified account syncs your Star Energy balance, unlocked mentors, and Grimoire collection across VK, Telegram, and Mini App.',
    cta_title: 'Ready to look behind the curtain?',
    cta_desc: 'Launch ANTI-TAR in VK or Telegram - 50 ✨, 3 mentors, and your Card of the Day are waiting.',
    footer_requisites: 'Operator: Igor Matveevich Sychev (Self-employed, Federal Law No. 422-FZ) • INN: 026906141678 • <a href="mailto:security@appseal.online">security@appseal.online</a> • <a href="https://vk.ru/taroanti" target="_blank" rel="noopener">vk.ru/taroanti</a>',
    legal_offer: 'Public Offer',
    legal_privacy: 'Privacy Policy',
    legal_disclaimer: '18+. ANTI-TAR is for entertainment and informational purposes only. AI outputs do not constitute medical, legal, financial, or psychological advice.',
  },
};

const LEGAL_HTML = {
  offer: {
    ru: (window.OFFER_HTML || {}).ru || '',
    en: (window.OFFER_HTML || {}).en || '',
  },
  privacy: {
    ru: `
      <p>Сервис «АНТИ-ТАР» (VK-бот, Telegram-бот <code>@ANTITAR_BOT</code>, Telegram Mini App и лендинг) придерживается принципа минимизации данных: для базового использования мы <strong>не запрашиваем ФИО, паспорт, телефон и платёжные реквизиты</strong>.</p>
      <h4>1. Какие данные не запрашиваются и что является опциональным</h4>
      <p>Сервис не запрашивает ваши ФИО, паспортные данные, номер телефона, адрес проживания, реквизиты банковских карт и биометрические данные. Приём платежей и выдача чеков полностью выполняются на стороне платёжных операторов ООО НКО «ЮМани» (ЮKassa), VK Donut, Lava.top или Telegram Stars. Адрес электронной почты не требуется для работы бота и может быть указан только добровольно через опциональную функцию «Привязать Email» (с подтверждением по одноразовому коду) для переноса прогресса между платформами.</p>
      <h4>2. Какие технические данные и данные профиля используются</h4>
      <p>Используются технические идентификаторы <code>vk_id</code> / <code>tg_id</code>, добровольно указанная дата рождения (для натальных модулей), история разборов и контекстные теги. Активное состояние кэшируется в Redis, а профиль и баланс хранятся в Supabase. По запросу на <a href="mailto:security@appseal.online">security@appseal.online</a> все данные удаляются в срок до 10 рабочих дней (ФЗ № 152-ФЗ).</p>
      <p><em>Дата последней редакции: 8 декабря 2026 г. · <a href="privacy.html" class="legal-link-gold">Открыть полную версию</a></em></p>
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
let currentSimKey = 'chat';
let currentCard = null;
let cardDrawn = false;

const CAT_LABELS = {
  ru: { base: 'Базовый', premium: 'Премиум', ach: 'Ачивка' },
  en: { base: 'Base', premium: 'Premium', ach: 'Achievement' },
};

const SIM_STATES = {
  menu: {
    img: 'assets/ui/ghost-menu-screen.jpg',
    title_ru: 'Главное меню · Баланс: 50 ✨',
    title_en: 'Main Menu · Balance: 50 ✨',
    text_ru: 'Активный наставник: Олеся. Нажми любую кнопку ниже - это же сообщение мгновенно перерисуется без спама в ленте.',
    text_en: 'Active mentor: Olesya. Tap any button below - this single message morphs in place with zero chat spam.',
    status: 'GHOST UI · MENU',
    log_ru: 'Окно обновлено: Главное меню (сообщений в чате: 1)',
    log_en: 'Window updated: Main Menu (chat messages: 1)',
    tags_ru: ['Контекст: Любовь', 'Спам: 0 сообщений'],
    tags_en: ['Context: Love', 'Spam: 0 messages'],
  },
  tarot: {
    img: 'assets/cards/35.webp',
    title_ru: 'Расклад «Триада Любви» · Выпал Король Жезлов',
    title_en: 'Love Triad Spread · King of Wands Drawn',
    text_ru: 'ИИ-разбор готов: «Он настроен решительно, но ждёт твоего знака. Пиши легко и уверенно - инициатива сработает.»',
    text_en: 'AI reading ready: «He feels strong attraction and waits for a signal. Drop a light, confident message.»',
    status: 'GHOST UI · TAROT',
    log_ru: 'Окно перерисовано за 0.1с - без нового сообщения',
    log_en: 'Window redrawn in 0.1s - no new chat message',
    tags_ru: ['Тег сохранён: Отношения', 'Списано: 400 ✨'],
    tags_en: ['Tag saved: Relationships', 'Charged: 400 ✨'],
  },
  chat: {
    img: 'assets/ui/ghost-menu-screen.jpg',
    title_ru: 'Вопрос наставнику · потоковый ответ',
    title_en: 'Ask the Mentor · Streaming Reply',
    text_ru: 'Олеся отвечает потоком в это же окно - без спама и ожидания.',
    text_en: 'Olesya streams her reply into this same window - no spam, no waiting.',
    status: 'GHOST UI · CHAT',
    log_ru: 'Вопрос отправлен · ответ наставника стримится в это окно',
    log_en: 'Question sent · mentor reply streams into this window',
    tags_ru: ['Поток: слово за словом', 'Спам: 0 сообщений'],
    tags_en: ['Stream: word by word', 'Spam: 0 messages'],
  },
  scan: {
    img: 'assets/services/hiro.webp',
    title_ru: 'Фото-сканер · Хиромантия и Окуломантия',
    title_en: 'Photo Scanner · Palmistry & Oculomancy',
    text_ru: 'Линия сердца чёткая, выраженный холм Юпитера - сильная лидерская энергия. Оригинал фото удалён с сервера сразу после ответа.',
    text_en: 'Clear heart line and strong Mount of Jupiter - leadership energy. Original photo deleted immediately after reply.',
    status: 'GHOST UI · SCANNER',
    log_ru: 'Анализ завершён · Фото удалено, окно обновлено',
    log_en: 'Scan complete · Photo deleted, window updated',
    tags_ru: ['Приватность: Фото удалено', 'Точность: Vision AI'],
    tags_en: ['Privacy: Photo deleted', 'Engine: Vision AI'],
  },
  pdf: {
    img: 'assets/ui/pdf-sample-1.jpg',
    title_ru: 'PDF-отчёт «Наше Будущее» сформирован',
    title_en: 'PDF Report «Our Future» Generated',
    text_ru: 'Готовый 5-страничный разбор с картами, позициями и советами Дельфийской Пифии отправлен в чат одним файлом.',
    text_en: 'Polished 5-page spread report with card artwork and Pythia guidance delivered directly as a PDF file.',
    status: 'GHOST UI · PDF',
    log_ru: 'PDF прикреплён в это же окно без спама',
    log_en: 'PDF attached inside the same window',
    tags_ru: ['Формат: PDF A4', 'Страниц: 5'],
    tags_en: ['Format: PDF A4', 'Pages: 5'],
  },
  easter: {
    img: 'assets/cards/0.webp',
    title_ru: '🔮 Пасхалка: Тайный Аркан 0 · Шут',
    title_en: '🔮 Easter Egg: Secret Arcana 0 · The Fool',
    text_ru: 'Ты нашёл скрытую дверь Гримуара! Настоящая магия любит внимательных: загляни в бота и напиши наставнику, что видел нулевой Аркан — пространство уже на твоей стороне.',
    text_en: 'You found the hidden Grimoire door! Real magic rewards the observant: step into the bot and mention Arcana Zero — the flow is already on your side.',
    status: 'SECRET · ARCANA 0',
    log_ru: 'Скрытый режим активирован (пасхалка Гримуара)',
    log_en: 'Secret mode unlocked (Grimoire Easter Egg)',
    tags_ru: ['Секрет: 1/1', 'Аркан: 0 · Шут', 'Удача: +100%'],
    tags_en: ['Secret: 1/1', 'Arcana: 0 · Fool', 'Luck: +100%'],
  },
};

let simMenuTapCount = 0;
let simEasterTimer = null;

function triggerSimEasterEgg() {
  simMenuTapCount = 0;
  renderSim('easter');
}

// --- Sim demo v2: fixed-height stage, living scenes, energy loop ---
let simBalance = 1250;
let simLastCardId = -1;
let simTarotBusy = false;
let simTypingTimer = null;
let simScanTimers = [];
let simPdfTimer = null;
let simPdfAttachTimer = null;
let simGrimMinis = 0;
let simGrimScrub = 0;
let simDemoVisible = false;

function simFmt(n) {
  return Math.round(n).toLocaleString(currentLang === 'ru' ? 'ru-RU' : 'en-US');
}

let simBalanceShown = simBalance;
let simBalanceTween = null;

function setSimBalance(v, pulse) {
  simBalance = Math.max(0, v);
  const val = document.getElementById('simBalanceVal');
  if (val) {
    // Odometer-style roll: tween the displayed number toward the new balance.
    if (simBalanceTween) cancelAnimationFrame(simBalanceTween);
    const from = simBalanceShown;
    const to = simBalance;
    if (from === to || simReducedMotion()) {
      simBalanceShown = to;
      val.textContent = simFmt(to);
    } else {
      const t0 = performance.now();
      const dur = 380;
      const step = (t) => {
        const k = Math.min(1, (t - t0) / dur);
        const eased = 1 - Math.pow(1 - k, 3);
        simBalanceShown = Math.round(from + (to - from) * eased);
        val.textContent = simFmt(simBalanceShown);
        if (k < 1) simBalanceTween = requestAnimationFrame(step);
        else simBalanceTween = null;
      };
      simBalanceTween = requestAnimationFrame(step);
    }
  }
  const pill = document.getElementById('simBalance');
  if (pill && pulse !== false) {
    pill.classList.remove('is-pulse');
    void pill.offsetWidth;
    pill.classList.add('is-pulse');
  }
}

function simShowBonus() {
  const b = document.getElementById('simBonusBtn');
  if (b) b.hidden = false;
}

function simHideBonus() {
  const b = document.getElementById('simBonusBtn');
  if (b) b.hidden = true;
}

function simCharge(cost) {
  if (simBalance >= cost) {
    setSimBalance(simBalance - cost);
    simHideBonus();
    return true;
  }
  simShowBonus();
  return false;
}

function simSetLog(ru, en) {
  const logEl = document.getElementById('simActionLog');
  if (logEl) logEl.textContent = currentLang === 'ru' ? ru : en;
}

function simDict(key, fallback) {
  const d = typeof I18N !== 'undefined' ? I18N[currentLang] : null;
  return (d && d[key]) || fallback;
}

function simClearTyping() {
  if (simTypingTimer) {
    clearInterval(simTypingTimer);
    simTypingTimer = null;
  }
}

function simClearScan() {
  simScanTimers.forEach((t) => clearTimeout(t));
  simScanTimers = [];
}

function simStopPdf() {
  if (simPdfTimer) {
    clearInterval(simPdfTimer);
    simPdfTimer = null;
  }
  if (simPdfAttachTimer) {
    clearTimeout(simPdfAttachTimer);
    simPdfAttachTimer = null;
  }
}

function simTypeText(el, full) {
  simClearTyping();
  if (!el || !full) return;
  el.textContent = '';
  el.classList.add('is-typing');
  let i = 0;
  simTypingTimer = setInterval(() => {
    i += 2;
    el.textContent = full.slice(0, i);
    if (i >= full.length) {
      simClearTyping();
      el.classList.remove('is-typing');
    }
  }, 14);
}

// Streaming reply: Thinking pill first, then the answer streams word by word.
let simStreamTimer = null;
function simClearStream() {
  if (simStreamTimer) {
    clearInterval(simStreamTimer);
    simStreamTimer = null;
  }
}

function simShowThinking(el, show) {
  if (el) el.hidden = !show;
}

function simStreamText(el, full, thinkingEl, onDone) {
  simClearStream();
  simClearTyping();
  if (!el || !full) {
    if (onDone) onDone();
    return;
  }
  const reduced = simReducedMotion();
  simShowThinking(thinkingEl, !reduced);
  el.textContent = '';
  if (reduced) {
    el.textContent = full;
    simShowThinking(thinkingEl, false);
    if (onDone) onDone();
    return;
  }
  setTimeout(() => {
    simShowThinking(thinkingEl, false);
    el.classList.add('is-streaming');
    const words = full.split(' ');
    let i = 0;
    simStreamTimer = setInterval(() => {
      i += 1;
      el.textContent = words.slice(0, i).join(' ');
      if (i >= words.length) {
        simClearStream();
        el.classList.remove('is-streaming');
        if (onDone) onDone();
      }
    }, 85);
  }, 650);
}

function updateGrimCounter() {
  const total = 41 + simGrimMinis + simGrimScrub;
  const countEl = document.getElementById('simGrimCount');
  if (countEl) countEl.textContent = String(total);
  const bar = document.getElementById('simGrimBar');
  if (bar) bar.style.width = (total / 78 * 100).toFixed(1) + '%';
}

function resetTarotRound() {
  simClearTyping();
  simClearStream();
  simShowThinking(document.getElementById('simTarotThinking'), false);
  simTarotBusy = false;
  document.querySelectorAll('.sim-fan-card').forEach((c) => {
    c.classList.remove('is-picked', 'is-dim');
    c.disabled = false;
  });
  const prompt = document.getElementById('simTarotPrompt');
  if (prompt) prompt.classList.remove('is-dim');
  const result = document.getElementById('simResult');
  if (result) result.hidden = true;
  const again = document.getElementById('simTarotAgain');
  if (again) again.hidden = true;
}

function pickTarotCard(btn) {
  if (simTarotBusy || !btn || typeof TAROT_DECK === 'undefined' || !TAROT_DECK.length) return;
  if (!simCharge(400)) return;
  simTarotBusy = true;

  let card = TAROT_DECK[Math.floor(Math.random() * TAROT_DECK.length)];
  if (TAROT_DECK.length > 1 && card.id === simLastCardId) {
    card = TAROT_DECK[(card.id + 1) % TAROT_DECK.length];
  }
  simLastCardId = card.id;

  document.querySelectorAll('.sim-fan-img').forEach((im) => { im.src = card.img; });
  document.querySelectorAll('.sim-fan-card').forEach((c) => {
    c.disabled = true;
    c.classList.toggle('is-picked', c === btn);
    c.classList.toggle('is-dim', c !== btn);
  });
  const prompt = document.getElementById('simTarotPrompt');
  if (prompt) prompt.classList.add('is-dim');

  setTimeout(() => {
    const nameEl = document.getElementById('simResultName');
    const subEl = document.getElementById('simResultSub');
    const textEl = document.getElementById('simResultText');
    if (nameEl) nameEl.textContent = currentLang === 'ru' ? card.name_ru : card.name_en;
    if (subEl) subEl.textContent = currentLang === 'ru' ? card.sub_ru : card.sub_en;
    const result = document.getElementById('simResult');
    if (result) result.hidden = false;
    const again = document.getElementById('simTarotAgain');
    if (again) again.hidden = false;
    simStreamText(
      textEl,
      currentLang === 'ru' ? card.desc_ru : card.desc_en,
      document.getElementById('simTarotThinking')
    );
    simSetLog(
      'Расклад готов · окно перерисовано, сообщений в чате: 1',
      'Spread ready · window redrawn, chat messages: 1'
    );
  }, 520);
}

function runSimScan() {
  simClearScan();
  const vp = document.getElementById('simScanViewport');
  const badge = document.getElementById('simScanBadge');
  const steps = document.querySelectorAll('#simScanSteps li');
  const verdict = document.getElementById('simScanVerdict');
  const again = document.getElementById('simScanAgain');
  steps.forEach((s) => s.classList.remove('is-done'));
  if (verdict) verdict.hidden = true;
  if (again) again.hidden = true;
  if (badge) {
    badge.textContent = simDict('sim_scan_running', 'Сканирую…');
    badge.classList.remove('is-done');
  }
  if (vp) vp.classList.add('is-on');
  if (!simCharge(250)) {
    if (vp) vp.classList.remove('is-on');
    return;
  }
  const delays = [650, 1350, 2050];
  delays.forEach((delay, i) => {
    simScanTimers.push(setTimeout(() => {
      if (steps[i]) steps[i].classList.add('is-done');
      if (i === delays.length - 1) {
        if (vp) vp.classList.remove('is-on');
        if (badge) {
          badge.textContent = simDict('sim_scan_done', 'Готово');
          badge.classList.add('is-done');
        }
        if (verdict) verdict.hidden = false;
        const verdictTextEl = document.getElementById('simScanVerdictText');
        const fullVerdict = verdictTextEl ? verdictTextEl.textContent : '';
        simStreamText(verdictTextEl, fullVerdict, document.getElementById('simScanThinking'), () => {
          if (again) again.hidden = false;
        });
        simSetLog(
          'Анализ завершён · фото удалено, окно обновлено',
          'Scan complete · photo deleted, window updated'
        );
      }
    }, delay));
  });
}

function simReducedMotion() {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

function playSimVideo(video, src) {
  if (!video || simReducedMotion()) return;
  if (src && video.dataset.src !== src) {
    video.dataset.src = src;
    video.src = src;
    video.load();
  }
  if (simDemoVisible) video.play().catch(() => {});
}

function pauseSimVideos() {
  document.querySelectorAll('.sim-grim-video, .sim-pdf-video').forEach((v) => {
    if (!v.paused) v.pause();
  });
}

function startSimPdf() {
  simStopPdf();
  playSimVideo(document.getElementById('simPdfVideo'), 'assets/ui/pdf-spread-demo.webm');
  const bar = document.getElementById('simPdfBar');
  const state = document.getElementById('simPdfState');
  if (state) state.textContent = simDict('sim_pdf_attach', 'Прикрепляю…');
  if (bar) {
    bar.classList.remove('is-done');
    void bar.offsetWidth;
    bar.classList.add('is-done');
  }
  simPdfAttachTimer = setTimeout(() => {
    if (state) state.textContent = simDict('sim_pdf_attached', 'Прикреплён в это окно');
  }, 1500);
}

let simChatTimers = [];
function simClearChat() {
  simChatTimers.forEach((t) => clearTimeout(t));
  simChatTimers = [];
  simClearStream();
}

const SIM_CHAT_TEXTS = {
  ru: {
    title: 'Вопрос Олесе',
    btn: 'Вопрос',
    cost: '−100 ✨',
    question: 'Что меня ждёт в отношениях?',
    reply: 'Луна над вами сейчас мягкая, но неясная: он думает о тебе больше, чем показывает. Не дави - дай разговору случиться самому, и первые знаки придут уже на этой неделе.',
    note: 'Демо: в боте ты пишешь свой вопрос - наставник отвечает потоком, как здесь.',
    ghost: 'Напиши вопрос наставнику...',
  },
  en: {
    title: 'Ask Olesya',
    btn: 'Question',
    cost: '-100 ✨',
    question: 'What awaits me in love?',
    reply: 'The Moon over you two is soft but unclear right now: he thinks about you more than he shows. Do not push - let the conversation happen on its own, and the first signs will come this very week.',
    note: 'Demo: in the bot you type your own question and the mentor streams the reply, just like here.',
    ghost: 'Ask the mentor anything...',
  },
};

function runSimChat() {
  simClearChat();
  const t = SIM_CHAT_TEXTS[currentLang];
  const titleEl = document.getElementById('simChatTitle');
  const btnEl = document.getElementById('simBtnChat');
  const costEl = document.getElementById('simChatCost');
  const noteEl = document.getElementById('simChatNote');
  const qEl = document.getElementById('simChatQuestion');
  const replyEl = document.getElementById('simChatReply');
  const ghostEl = document.getElementById('simPromptGhost');
  const thinkingEl = document.getElementById('simChatThinking');
  if (titleEl) titleEl.textContent = t.title;
  if (btnEl) btnEl.textContent = t.btn;
  if (costEl) costEl.textContent = t.cost;
  if (noteEl) noteEl.textContent = t.note;
  if (qEl) qEl.textContent = '';
  if (replyEl) {
    replyEl.hidden = true;
    replyEl.textContent = '';
  }
  simShowThinking(thinkingEl, false);
  if (!simCharge(100)) return;
  if (simReducedMotion()) {
    if (qEl) qEl.textContent = t.question;
    if (ghostEl) ghostEl.textContent = t.ghost;
    if (replyEl) {
      replyEl.hidden = false;
      replyEl.textContent = t.reply;
    }
    return;
  }
  // Prompt box self-types, "sends", bubble appears, thinking pill, streamed reply.
  let gi = 0;
  if (ghostEl) ghostEl.textContent = '';
  const ghostTimer = setInterval(() => {
    gi += 1;
    if (ghostEl) ghostEl.textContent = t.question.slice(0, gi);
    if (gi >= t.question.length) clearInterval(ghostTimer);
  }, 45);
  simChatTimers.push(ghostTimer);
  const sendAt = Math.max(900, t.question.length * 45 + 250);
  simChatTimers.push(setTimeout(() => {
    if (ghostEl) ghostEl.textContent = t.ghost;
    if (qEl) qEl.textContent = t.question;
  }, sendAt));
  simChatTimers.push(setTimeout(() => {
    if (replyEl) replyEl.hidden = false;
    simStreamText(replyEl, t.reply, thinkingEl);
  }, sendAt + 350));
}

const SIM_ORDER = ['chat', 'tarot', 'scan', 'pdf', 'menu'];

function renderSim(key) {
  currentSimKey = key;
  const state = SIM_STATES[key] || SIM_STATES.menu;
  document.querySelectorAll('[data-sim]').forEach((b) => b.classList.toggle('active', b.dataset.sim === key));
  document.querySelectorAll('.sim-scene').forEach((s) => {
    s.classList.toggle('is-active', s.dataset.scene === key);
  });

  const status = document.getElementById('simStatus');
  if (status) status.textContent = state.status || 'GHOST UI · LIVE';
  simSetLog(state.log_ru, state.log_en);

  const morphBar = document.getElementById('ghostMorphBar');
  if (morphBar) {
    morphBar.classList.add('is-flash');
    setTimeout(() => morphBar.classList.remove('is-flash'), 450);
  }
  const counter = document.getElementById('simMsgCounter');
  if (counter) {
    counter.classList.remove('is-pulse');
    void counter.offsetWidth;
    counter.classList.add('is-pulse');
  }

  simStopPdf();
  simClearScan();
  simClearTyping();
  simClearChat();
  pauseSimVideos();

  const stepBar = document.getElementById('simStepBar');
  if (stepBar) {
    const idx = SIM_ORDER.indexOf(key);
    stepBar.style.width = (idx >= 0 ? ((idx + 1) / SIM_ORDER.length) * 100 : 100) + '%';
  }

  if (key === 'menu') playSimVideo(document.getElementById('simGrimVideo'), 'assets/ui/grimoire-demo.webm');
  if (key === 'tarot') resetTarotRound();
  if (key === 'scan') runSimScan();
  if (key === 'pdf') startSimPdf();
  if (key === 'chat') runSimChat();
  if (key === 'easter') {
    const titleEl = document.getElementById('simEasterTitle');
    const textEl = document.getElementById('simEasterText');
    const tagsEl = document.getElementById('simEasterTags');
    if (titleEl) titleEl.textContent = currentLang === 'ru' ? state.title_ru : state.title_en;
    if (textEl) textEl.textContent = currentLang === 'ru' ? state.text_ru : state.text_en;
    if (tagsEl) {
      const tags = currentLang === 'ru' ? state.tags_ru : state.tags_en;
      tagsEl.innerHTML = tags.map((t) => '<span class="vk-meta-chip">' + t + '</span>').join('');
    }
    const scene = document.querySelector('.sim-scene[data-scene="easter"]');
    if (scene) {
      scene.classList.remove('is-easter');
      void scene.offsetWidth;
      scene.classList.add('is-easter');
    }
  }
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

const CAROUSEL_DOTS_MAP = {
  personasTrack: 'personasDots',
  servicesTrack: 'servicesDots',
  spreadsTrack: 'spreadsDots',
};

function buildCarouselDots(trackId) {
  const dotsId = CAROUSEL_DOTS_MAP[trackId];
  const track = document.getElementById(trackId);
  const dotsBox = dotsId ? document.getElementById(dotsId) : null;
  if (!track || !dotsBox) return;
  const cards = Array.from(track.querySelectorAll('.slide-card'));
  if (dotsBox.children.length === cards.length) return;
  dotsBox.innerHTML = '';
  cards.forEach((card, i) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.setAttribute('aria-label', `${i + 1} / ${cards.length}`);
    b.addEventListener('click', () => {
      const current = track.querySelectorAll('.slide-card')[i];
      if (!current) return;
      track.scrollTo({ left: Math.max(0, current.offsetLeft - track.offsetLeft - 2), behavior: 'smooth' });
    });
    dotsBox.appendChild(b);
  });
}

function updateCarouselCounter(trackId, counterId) {
  const track = document.getElementById(trackId);
  const counter = document.getElementById(counterId);
  if (!track || !counter) return;
  buildCarouselDots(trackId);
  const cards = Array.from(track.querySelectorAll('.slide-card'));
  const total = cards.length;
  const dotsBox = document.getElementById(CAROUSEL_DOTS_MAP[trackId]);
  const setActiveDot = (idx) => {
    if (!dotsBox) return;
    Array.from(dotsBox.children).forEach((d, i) => d.classList.toggle('is-active', i === idx));
  };
  if (!total) {
    counter.textContent = '0 / 0';
    return;
  }
  const scrollLeft = track.scrollLeft;
  if (scrollLeft <= 8) {
    counter.textContent = `1 / ${total}`;
    setActiveDot(0);
    return;
  }
  let closestIdx = 0;
  let minDiff = Infinity;
  const baseLeft = cards[0].offsetLeft;
  for (let i = 0; i < cards.length; i++) {
    const diff = Math.abs((cards[i].offsetLeft - baseLeft) - scrollLeft);
    if (diff < minDiff) {
      minDiff = diff;
      closestIdx = i;
    }
  }
  counter.textContent = `${closestIdx + 1} / ${total}`;
  setActiveDot(closestIdx);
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
      const mediaHtml = p.video
        ? `<video src="${p.video}" poster="${p.img}" autoplay muted loop playsinline preload="metadata" class="slide-video"></video>`
        : `<img src="${p.img}" alt="${name}" loading="lazy" />`;
      return `
        <article class="slide-card${p.video ? ' slide-card--video' : ''}">
          <div class="slide-media">
            ${mediaHtml}
            <img src="assets/icons/zoom-expand.svg" alt="" aria-hidden="true" width="34" height="34" class="zoom-hint" />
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
          <img src="assets/icons/zoom-expand.svg" alt="" aria-hidden="true" width="20" height="20" class="zoom-hint" />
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
            <img src="assets/icons/zoom-expand.svg" alt="" aria-hidden="true" width="34" height="34" class="zoom-hint" />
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

  document.querySelectorAll('[data-i18n-placeholder]').forEach((el) => {
    const key = el.getAttribute('data-i18n-placeholder');
    if (dict[key]) el.setAttribute('placeholder', dict[key]);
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
    track.scrollBy({ left: dir * 387, behavior: 'smooth' });
  });
});

// Interactive tabs for AI response comparison inside Showcase
document.querySelectorAll('[data-example-tab]').forEach((tab) => {
  tab.addEventListener('click', () => {
    const idx = tab.dataset.exampleTab;
    document.querySelectorAll('[data-example-tab]').forEach((t) => {
      const isSelected = t === tab;
      t.classList.toggle('active', isSelected);
      t.setAttribute('aria-selected', String(isSelected));
    });
    document.querySelectorAll('[data-example-card]').forEach((card) => {
      card.classList.toggle('is-active', card.dataset.exampleCard === idx);
    });
  });
});

// Unified showcase tabs (Personas / Modules / Spreads)
document.querySelectorAll('[data-showcase-tab]').forEach((tab) => {
  tab.addEventListener('click', () => {
    const target = tab.dataset.showcaseTab;
    document.querySelectorAll('[data-showcase-tab]').forEach((t) => {
      const isSelected = t === tab;
      t.classList.toggle('active', isSelected);
      t.setAttribute('aria-selected', String(isSelected));
    });
    document.querySelectorAll('[data-showcase-pane]').forEach((pane) => {
      pane.classList.toggle('is-active', pane.dataset.showcasePane === target);
    });
    if (target === 'personas') updateCarouselCounter('personasTrack', 'personasCounter');
    if (target === 'services') updateCarouselCounter('servicesTrack', 'servicesCounter');
    if (target === 'spreads') updateCarouselCounter('spreadsTrack', 'spreadsCounter');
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
function setupCarouselAutoScroll(trackId, delayOffsetMs = 0, intervalMs = 3600) {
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
      const step = (firstCard ? firstCard.offsetWidth : 365) + 22;
      const atEnd = track.scrollLeft + track.clientWidth >= track.scrollWidth - 12;
      if (atEnd) {
        track.scrollTo({ left: 0, behavior: 'smooth' });
      } else {
        track.scrollBy({ left: step, behavior: 'smooth' });
      }
    }, intervalMs);
  }, delayOffsetMs);
}

setupCarouselAutoScroll('personasTrack', 300, 1900);
setupCarouselAutoScroll('servicesTrack', 1500);
setupCarouselAutoScroll('spreadsTrack', 2600);

const drawBtn = document.getElementById('drawCardBtn');
const ritualResult = document.getElementById('ritualResult');
const ritualCardFlip = document.getElementById('ritualCardFlip');
const ritualLoader = document.getElementById('ritualLoader');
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
    if (ritualLoader && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      ritualLoader.hidden = false;
    }

    const minDelay = new Promise((resolve) => setTimeout(resolve, wasFlipped ? 360 : 650));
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
      if (ritualLoader) ritualLoader.hidden = true;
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
  document.body.style.overflow = '';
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

// Landing secret cipher / promo code activation (deep-link to TG or copy for VK)
const landingPromoForm = document.getElementById('landingPromoForm');
const landingPromoInput = document.getElementById('landingPromoInput');
const landingPromoVkBtn = document.getElementById('landingPromoVkBtn');
const landingPromoStatus = document.getElementById('landingPromoStatus');

function setLandingPromoStatus(msg, isError = false, linkHref = '', linkLabel = '') {
  if (!landingPromoStatus) return;
  landingPromoStatus.textContent = msg;
  if (linkHref) {
    // Дублируем действие ссылкой: если браузер заблокировал popup, пользователь
    // всё равно сможет перейти и активировать шифр.
    const link = document.createElement('a');
    link.href = linkHref;
    link.target = '_blank';
    link.rel = 'noopener';
    link.textContent = linkLabel || linkHref;
    landingPromoStatus.appendChild(document.createTextNode(' '));
    landingPromoStatus.appendChild(link);
  }
  landingPromoStatus.classList.toggle('is-err', isError);
  landingPromoStatus.classList.toggle('is-visible', Boolean(msg));
}

function getNormalizedLandingPromo() {
  if (!landingPromoInput) return '';
  return landingPromoInput.value.trim().toUpperCase().replace(/[^A-ZА-ЯЁ0-9_-]/g, '');
}

if (landingPromoForm && landingPromoInput) {
  landingPromoForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const code = getNormalizedLandingPromo();
    if (!code) {
      setLandingPromoStatus(
        currentLang === 'en' ? 'Enter a cipher or promo code first.' : 'Сначала введи шифр или промокод.',
        true,
      );
      landingPromoInput.focus();
      return;
    }
    const tgUrl = `https://t.me/ANTITAR_BOT?start=promo_${encodeURIComponent(code)}`;
    // window.open может быть заблокирован браузером/расширением - ссылка в статусе страхует.
    try {
      window.open(tgUrl, '_blank', 'noopener');
    } catch (_) {
      // Блокировка popup не должна ломать статус
    }
    setLandingPromoStatus(
      currentLang === 'en'
        ? `Opening Telegram bot to activate ${code}…`
        : `Открываю Telegram-бота для активации шифра ${code} — нажми «Start» в чате.`,
      false,
      tgUrl,
      currentLang === 'en' ? 'Open Telegram' : 'Открыть Telegram',
    );
  });
}

if (landingPromoVkBtn && landingPromoInput) {
  landingPromoVkBtn.addEventListener('click', async () => {
    const code = getNormalizedLandingPromo();
    if (!code) {
      setLandingPromoStatus(
        currentLang === 'en' ? 'Enter a cipher or promo code first.' : 'Сначала введи шифр или промокод.',
        true,
      );
      landingPromoInput.focus();
      return;
    }
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(code);
      }
    } catch (_) {
      // Ignore clipboard errors on restricted origins
    }
    const vkUrl = 'https://vk.ru/im/convo/-219181948?utm_source=landing&utm_medium=site&utm_campaign=start';
    try {
      window.open(vkUrl, '_blank', 'noopener');
    } catch (_) {
      // Блокировка popup не должна ломать статус
    }
    setLandingPromoStatus(
      currentLang === 'en'
        ? `Code ${code} copied! In VK bot open Profile → «Ввести шифр» and paste it.`
        : `Шифр ${code} скопирован! В VK-боте нажми «Профиль» → «✒️ Ввести шифр» и вставь его.`,
      false,
      vkUrl,
      currentLang === 'en' ? 'Open VK chat' : 'Открыть VK-чат',
    );
  });
}

// Sticky/fixed header scroll state (transparent + large logo at top -> compact glass on scroll)
const siteHeader = document.querySelector('.header');
if (siteHeader) {
  let headerTicking = false;
  const syncHeaderScrollState = () => {
    headerTicking = false;
    siteHeader.classList.toggle('is-scrolled', window.scrollY > 12);
  };
  syncHeaderScrollState();
  window.addEventListener(
    'scroll',
    () => {
      if (!headerTicking) {
        headerTicking = true;
        window.requestAnimationFrame(syncHeaderScrollState);
      }
    },
    { passive: true },
  );
}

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

const phoneDock = document.getElementById('phoneDock');
const phoneDockToggle = document.getElementById('phoneDockToggle');

function setPhoneDockOpen(isOpen) {
  if (!phoneDock || !phoneDockToggle) return;
  phoneDock.classList.toggle('is-open', isOpen);
  phoneDockToggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
}

if (phoneDockToggle) {
  phoneDockToggle.addEventListener('click', () => {
    const isOpen = phoneDock ? !phoneDock.classList.contains('is-open') : false;
    setPhoneDockOpen(isOpen);
  });
}

document.querySelectorAll('[data-sim]').forEach((btn) => {
  btn.addEventListener('click', () => {
    const target = btn.dataset.sim;
    if (target === 'menu' && currentSimKey === 'menu') {
      simMenuTapCount += 1;
      clearTimeout(simEasterTimer);
      simEasterTimer = setTimeout(() => { simMenuTapCount = 0; }, 1800);
      if (simMenuTapCount >= 3) {
        triggerSimEasterEgg();
        return;
      }
    } else {
      simMenuTapCount = 0;
    }
    renderSim(target);
  });
});

const phoneNotchEl = document.querySelector('#phoneDevice .phone-notch');
if (phoneNotchEl) {
  let notchTaps = 0;
  let notchTimer = null;
  phoneNotchEl.addEventListener('click', () => {
    notchTaps += 1;
    clearTimeout(notchTimer);
    notchTimer = setTimeout(() => { notchTaps = 0; }, 1800);
    if (notchTaps >= 3) {
      notchTaps = 0;
      triggerSimEasterEgg();
    }
  });
}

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
  renderSim('chat');
  renderPersonas();
  renderServices();
  renderSpreads();
  renderLegalModals();
}
initPdfPreview();

window.addEventListener('resize', () => {
  updateCarouselCounter('personasTrack', 'personasCounter');
  updateCarouselCounter('servicesTrack', 'servicesCounter');
  updateCarouselCounter('spreadsTrack', 'spreadsCounter');
}, { passive: true });

// Subtle 3D tilt on desktop hover
// Sim demo v2 interactions: grimoire flips, fan pick, scan replay, bonus claim
setPhoneDockOpen(true);
setSimBalance(simBalance, false);
updateGrimCounter();

document.querySelectorAll('.sim-mini-tile').forEach((tile) => {
  tile.addEventListener('click', () => {
    const revealed = tile.classList.toggle('is-revealed');
    tile.setAttribute('aria-pressed', revealed ? 'true' : 'false');
    simGrimMinis = document.querySelectorAll('.sim-mini-tile.is-revealed').length;
    updateGrimCounter();
    if (revealed) {
      tile.classList.remove('is-spark');
      void tile.offsetWidth;
      tile.classList.add('is-spark');
    }
  });
});

// Grimoire video scrub: drag up/down to browse the loop, tap toggles play/pause.
const simGrimWrap = document.getElementById('simGrimVideoWrap');
const simGrimVideoEl = document.getElementById('simGrimVideo');
if (simGrimWrap && simGrimVideoEl) {
  let grimDragging = false;
  let grimLastY = 0;
  let grimMoved = 0;
  let grimWasPlaying = false;
  let grimFlashTimer = null;

  const syncGrimHint = () => {
    simGrimWrap.classList.toggle('is-paused', simGrimVideoEl.paused || simReducedMotion());
  };
  simGrimVideoEl.addEventListener('play', syncGrimHint);
  simGrimVideoEl.addEventListener('pause', syncGrimHint);
  simGrimVideoEl.addEventListener('timeupdate', () => {
    const d = simGrimVideoEl.duration;
    if (!d || !isFinite(d)) return;
    const next = Math.floor((simGrimVideoEl.currentTime / d) * 10);
    if (next !== simGrimScrub) {
      simGrimScrub = next;
      updateGrimCounter();
    }
  });
  syncGrimHint();

  simGrimWrap.addEventListener('pointerdown', (e) => {
    if (simGrimVideoEl.dataset.src === undefined) return;
    grimDragging = true;
    grimLastY = e.clientY;
    grimMoved = 0;
    grimWasPlaying = !simGrimVideoEl.paused;
    simGrimWrap.classList.add('is-dragging');
    if (simGrimWrap.setPointerCapture) simGrimWrap.setPointerCapture(e.pointerId);
    if (grimWasPlaying) simGrimVideoEl.pause();
  });
  simGrimWrap.addEventListener('pointermove', (e) => {
    if (!grimDragging) return;
    const dy = grimLastY - e.clientY; // drag up = forward through the grimoire
    grimLastY = e.clientY;
    grimMoved += Math.abs(dy);
    const d = simGrimVideoEl.duration;
    if (d && isFinite(d)) {
      let t = (simGrimVideoEl.currentTime + (dy / 260) * d) % d;
      if (t < 0) t += d;
      simGrimVideoEl.currentTime = t;
    }
  });
  const endGrimDrag = () => {
    if (!grimDragging) return;
    grimDragging = false;
    simGrimWrap.classList.remove('is-dragging');
    if (grimMoved < 6) {
      if (simGrimVideoEl.paused) {
        if (!simReducedMotion()) simGrimVideoEl.play().catch(() => {});
      } else {
        simGrimVideoEl.pause();
      }
    } else if (grimWasPlaying && !simReducedMotion()) {
      simGrimWrap.classList.add('is-flash');
      clearTimeout(grimFlashTimer);
      grimFlashTimer = setTimeout(() => simGrimWrap.classList.remove('is-flash'), 450);
      simGrimVideoEl.play().catch(() => {});
    }
    syncGrimHint();
  };
  simGrimWrap.addEventListener('pointerup', endGrimDrag);
  simGrimWrap.addEventListener('pointercancel', endGrimDrag);
}

document.querySelectorAll('.sim-fan-card').forEach((card) => {
  card.addEventListener('click', () => pickTarotCard(card));
});

const simTarotAgainBtn = document.getElementById('simTarotAgain');
if (simTarotAgainBtn) {
  simTarotAgainBtn.addEventListener('click', () => resetTarotRound());
}

const simScanAgainBtn = document.getElementById('simScanAgain');
if (simScanAgainBtn) {
  simScanAgainBtn.addEventListener('click', () => runSimScan());
}

const simBonusBtn = document.getElementById('simBonusBtn');
if (simBonusBtn) {
  simBonusBtn.addEventListener('click', () => {
    setSimBalance(simBalance + 500);
    simHideBonus();
    simSetLog(
      'Бонус +500 ✨ начислен · сообщений в чате: 1',
      'Bonus +500 ✨ added · chat messages: 1'
    );
  });
}

// Demo videos: play only while the demo section is on screen, first
// activation lazy-loads the source (preload=none in markup).
const simDemoEl = document.getElementById('demo');
if (simDemoEl && 'IntersectionObserver' in window) {
  new IntersectionObserver((entries) => {
    simDemoVisible = entries[0]?.isIntersecting ?? false;
    if (!simDemoVisible) {
      pauseSimVideos();
    } else if (!simReducedMotion()) {
      const activeVideo = document.querySelector('.sim-scene.is-active video');
      if (activeVideo) activeVideo.play().catch(() => {});
    }
  }, { threshold: 0.12 }).observe(simDemoEl);
}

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
      scaleX: 1,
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
      const targets = sec.querySelectorAll('.section-header, .demo-grid, .examples-grid, .tech-layout, .ritual-panel, .pricing-grid, .faq-list, .cta-box');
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
    img: 'assets/ui/hero-tarot-stage.webp',
    alt_ru: 'АНТИ-ТАР — ИИ Таро и Оракул',
    alt_en: 'ANTI-TAR - AI Tarot & Oracle',
    label_ru: 'Таро · 78 Арканов',
    label_en: 'AI Tarot · 78 Arcana',
  },
  persona: {
    img: 'assets/personas/o.webp',
    alt_ru: 'Олеся — ИИ-наставник',
    alt_en: 'Olesya - AI Mentor',
    label_ru: 'Наставник · Олеся',
    label_en: 'Mentor · Olesya AI',
  },
  photo: {
    img: 'assets/services/hiro.webp',
    alt_ru: 'Хиромантия и сканер по фото',
    alt_en: 'Palmistry & Photo Scanner',
    label_ru: 'Скан · Хиромантия',
    label_en: 'Scanner · Palmistry AI',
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
    if (heroStageLabel) heroStageLabel.textContent = currentLang === 'ru' ? item.label_ru : item.label_en;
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

function initPdfPreview() {
  const boxEl = document.getElementById('pdfPreviewBox');
  const mainImg = document.getElementById('pdfPreviewMain');
  const counterEl = document.getElementById('pdfPreviewCounter');
  const prevBtn = document.getElementById('pdfPrevBtn');
  const nextBtn = document.getElementById('pdfNextBtn');
  const watchBtn = document.getElementById('pdfWatchVideoBtn');
  if (!mainImg) return;

  const pages = [
    { src: 'assets/ui/pdf-sample-1.jpg', alt_ru: 'Пример PDF-отчёта «Наше Будущее» — страница 1 из 5 (Обложка)', alt_en: 'Sample PDF Report «Our Future» — page 1 of 5 (Cover)' },
    { src: 'assets/ui/pdf-sample-2.jpg', alt_ru: 'Пример PDF-отчёта «Наше Будущее» — страница 2 из 5 (Карта расклада)', alt_en: 'Sample PDF Report «Our Future» — page 2 of 5 (Spread Map)' },
    { src: 'assets/ui/pdf-sample-3.jpg', alt_ru: 'Пример PDF-отчёта «Наше Будущее» — страница 3 из 5 (Толкование 1–3)', alt_en: 'Sample PDF Report «Our Future» — page 3 of 5 (Interpretation 1–3)' },
    { src: 'assets/ui/pdf-sample-4.jpg', alt_ru: 'Пример PDF-отчёта «Наше Будущее» — страница 4 из 5 (Толкование 4–8)', alt_en: 'Sample PDF Report «Our Future» — page 4 of 5 (Interpretation 4–8)' },
    { src: 'assets/ui/pdf-sample-5.jpg', alt_ru: 'Пример PDF-отчёта «Наше Будущее» — страница 5 из 5 (Завершение ритуала)', alt_en: 'Sample PDF Report «Our Future» — page 5 of 5 (Ritual Finale)' },
  ];

  let currentPage = 0;
  let autoTimer = null;

  const setPage = (idx) => {
    currentPage = (idx + pages.length) % pages.length;
    const item = pages[currentPage];
    mainImg.src = item.src;
    mainImg.alt = currentLang === 'ru' ? item.alt_ru : item.alt_en;
    if (counterEl) {
      counterEl.textContent = `${currentPage + 1} / ${pages.length}`;
    }
  };

  const stopAuto = () => {
    if (autoTimer) {
      window.clearInterval(autoTimer);
      autoTimer = null;
    }
  };

  const startAuto = () => {
    stopAuto();
    autoTimer = window.setInterval(() => setPage(currentPage + 1), 3500);
  };

  if (prevBtn) prevBtn.addEventListener('click', () => { setPage(currentPage - 1); startAuto(); });
  if (nextBtn) nextBtn.addEventListener('click', () => { setPage(currentPage + 1); startAuto(); });
  if (boxEl) {
    boxEl.addEventListener('mouseenter', stopAuto);
    boxEl.addEventListener('mouseleave', startAuto);
  }
  startAuto();

  if (watchBtn) {
    watchBtn.addEventListener('click', () => {
      const demoEl = document.getElementById('demo');
      if (demoEl) {
        demoEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
      renderSim('pdf');
    });
  }
}

// Hero Trust Mini-Pills Popover
(function initHeroTrustPills() {
  const wrap = document.getElementById('heroTrustPills');
  const popover = document.getElementById('heroTrustPopover');
  if (!wrap || !popover) return;

  const detailsRu = {
    trust_1_d: '+50 искр бонусов на старте, 3 наставника бесплатно, без привязки карты',
    trust_2_d: 'Никаких подписок — оплата после ответа, всё прозрачно',
    trust_3_d: '78 карт ТАРО, 20 Персонажей, 20+ услуг и разборов',
  };
  const detailsEn = {
    trust_1_d: '+50 bonus sparks on start, 3 mentors free, no card required',
    trust_2_d: 'No subscriptions — pay only after the answer, fully transparent',
    trust_3_d: '78 Tarot cards, 20 AI Mentors, 20+ tools and readings',
  };

  let activeBtn = null;

  wrap.addEventListener('click', (e) => {
    const btn = e.target.closest('.trust-pill-btn');
    if (!btn) return;
    if (activeBtn === btn) {
      btn.classList.remove('is-active');
      btn.setAttribute('aria-expanded', 'false');
      popover.hidden = true;
      activeBtn = null;
      return;
    }
    wrap.querySelectorAll('.trust-pill-btn').forEach((b) => {
      b.classList.remove('is-active');
      b.setAttribute('aria-expanded', 'false');
    });
    btn.classList.add('is-active');
    btn.setAttribute('aria-expanded', 'true');
    const key = btn.dataset.trustDetail;
    const dict = currentLang === 'ru' ? detailsRu : detailsEn;
    popover.textContent = dict[key] || '';
    popover.hidden = false;
    activeBtn = btn;
  });

  document.addEventListener('click', (e) => {
    if (!activeBtn) return;
    if (!wrap.contains(e.target) && !popover.contains(e.target)) {
      activeBtn.classList.remove('is-active');
      activeBtn.setAttribute('aria-expanded', 'false');
      popover.hidden = true;
      activeBtn = null;
    }
  });
})();

// Ambient Sound Toggle (Lyria Soundtrack, externalized for strict CSP)
(function initAmbientSound() {
  const btn = document.getElementById('ambientSoundBtn');
  const audio = document.getElementById('ambientTarotAudio');
  const playIcon = document.getElementById('ambientPlayIcon');
  const pauseIcon = document.getElementById('ambientPauseIcon');
  if (!btn || !audio) return;
  audio.volume = 0.28;
  btn.addEventListener('click', () => {
    if (audio.paused) {
      audio.play().then(() => {
        if (playIcon) playIcon.style.display = 'none';
        if (pauseIcon) pauseIcon.style.display = 'block';
        btn.style.background = 'linear-gradient(135deg,rgba(255,214,107,0.95),rgba(245,158,11,0.9))';
        btn.style.color = '#120d1c';
        btn.style.boxShadow = '0 0 22px rgba(255,214,107,0.65)';
      }).catch(() => {});
    } else {
      audio.pause();
      if (playIcon) playIcon.style.display = 'block';
      if (pauseIcon) pauseIcon.style.display = 'none';
      btn.style.background = 'linear-gradient(135deg,rgba(139,92,246,0.3),rgba(235,193,108,0.22))';
      btn.style.color = '#ffe49c';
      btn.style.boxShadow = '0 0 14px rgba(255,214,107,0.28)';
    }
  });
})();

// Final CTA veil (2026-12-11): local Unicorn-style pilot - rising gold/violet
// motes over the velvet video loop. Lazy: starts only when the section is
// near the viewport, pauses offscreen / on hidden tab, static fallback
// (video loop + gradient seam) for reduced-motion and small screens.
(function initCtaVeil() {
  const canvas = document.getElementById('ctaVeilCanvas');
  if (!canvas || !canvas.getContext) return;
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  if (window.innerWidth < 768) return;

  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const section = canvas.closest('section') || canvas.parentElement;
  if (!section) return;

  let particles = [];
  let rafId = null;
  let isNearViewport = false;
  let resizeTimer = null;

  const spawnParticles = (w, h) => {
    const count = Math.max(36, Math.min(110, Math.floor((w * h) / 16000)));
    particles = Array.from({ length: count }, (_, i) => ({
      x: Math.random() * w,
      y: Math.random() * h,
      r: Math.random() * 2.0 + 0.8,
      vy: -(Math.random() * 0.22 + 0.06),
      driftPhase: Math.random() * Math.PI * 2,
      alpha: Math.random() * 0.55 + 0.3,
      gold: i % 3 !== 0,
    }));
  };

  const resizeVeil = () => {
    const w = section.clientWidth;
    const h = section.clientHeight;
    if (!w || !h) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    canvas.width = Math.floor(w * dpr);
    canvas.height = Math.floor(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    spawnParticles(w, h);
  };

  const drawVeil = (now) => {
    rafId = null;
    if (!isNearViewport || document.hidden) return;
    const w = section.clientWidth;
    const h = section.clientHeight;
    if (!w || !h) return;
    ctx.clearRect(0, 0, w, h);
    for (const p of particles) {
      p.y += p.vy;
      p.x += Math.sin(now / 1600 + p.driftPhase) * 0.12;
      if (p.y < -6) {
        p.y = h + 6;
        p.x = Math.random() * w;
      }
      const twinkle = 0.72 + 0.28 * Math.sin(now / 700 + p.driftPhase * 3);
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = p.gold
        ? 'rgba(235, 193, 108, ' + (p.alpha * twinkle).toFixed(3) + ')'
        : 'rgba(167, 139, 250, ' + (p.alpha * twinkle).toFixed(3) + ')';
      ctx.fill();
    }
    rafId = requestAnimationFrame(drawVeil);
  };

  const kick = () => {
    if (isNearViewport && !document.hidden && !rafId) {
      rafId = requestAnimationFrame(drawVeil);
    }
  };

  resizeVeil();
  window.addEventListener('resize', () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(resizeVeil, 150);
  }, { passive: true });
  document.addEventListener('visibilitychange', kick);

  if ('IntersectionObserver' in window) {
    const veilIo = new IntersectionObserver((entries) => {
      isNearViewport = entries[0]?.isIntersecting ?? false;
      if (isNearViewport) {
        if (!particles.length) resizeVeil();
        kick();
      }
    }, { rootMargin: '240px 0px', threshold: 0.05 });
    veilIo.observe(section);
  } else {
    isNearViewport = true;
    kick();
  }
})();

// === Motion pack: pill tabs, scramble kickers, magnetic CTA, drag carousels, expand services ===
(() => {
  const reduced = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const finePointer = () => window.matchMedia('(pointer: fine)').matches;

  // --- Sliding pill indicator for lang switch and showcase tabs ---
  function movePill(container, activeBtn) {
    if (!container || !activeBtn) return;
    const indicator = container.querySelector('.pill-indicator');
    if (!indicator) return;
    indicator.style.left = activeBtn.offsetLeft + 'px';
    indicator.style.width = activeBtn.offsetWidth + 'px';
  }

  function refreshPills() {
    const langBox = document.querySelector('.lang-switch');
    movePill(langBox, langBox ? langBox.querySelector('.lang-btn.active') : null);
    const tabsBox = document.querySelector('.showcase-tabs');
    movePill(tabsBox, tabsBox ? tabsBox.querySelector('.showcase-tab.active') : null);
  }

  refreshPills();
  window.addEventListener('load', refreshPills);
  window.addEventListener('resize', refreshPills, { passive: true });
  document.querySelectorAll('.lang-btn').forEach((b) => {
    b.addEventListener('click', () => requestAnimationFrame(refreshPills));
  });
  document.querySelectorAll('[data-showcase-tab]').forEach((b) => {
    b.addEventListener('click', () => requestAnimationFrame(refreshPills));
  });
  // Language switch changes label widths after applyLanguage re-renders.
  const langObserver = new MutationObserver(() => requestAnimationFrame(refreshPills));
  document.querySelectorAll('.lang-btn, .showcase-tab').forEach((b) => {
    langObserver.observe(b, { childList: true, characterData: true, subtree: true });
  });

  // --- Scramble decode on section kickers (once, when scrolled into view) ---
  const SCRAMBLE_CHARS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#/*+<>%&@$';
  function scrambleEl(el) {
    if (reduced()) return;
    const finalText = el.textContent.trim();
    if (!finalText) return;
    let frame = 0;
    const totalFrames = 18;
    const timer = setInterval(() => {
      frame += 1;
      const settled = Math.floor((frame / totalFrames) * finalText.length);
      let out = finalText.slice(0, settled);
      for (let i = settled; i < finalText.length; i++) {
        const ch = finalText[i];
        out += ch === ' ' || ch === '/' ? ch : SCRAMBLE_CHARS[Math.floor(Math.random() * SCRAMBLE_CHARS.length)];
      }
      el.textContent = out;
      if (frame >= totalFrames) {
        clearInterval(timer);
        el.textContent = finalText;
      }
    }, 28);
  }

  const kickers = document.querySelectorAll('.section-kicker');
  if ('IntersectionObserver' in window && !reduced()) {
    const kickerIo = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) {
          scrambleEl(e.target);
          kickerIo.unobserve(e.target);
        }
      });
    }, { threshold: 0.4 });
    kickers.forEach((k) => kickerIo.observe(k));
  }

  // --- Magnetic hero CTA (desktop only) ---
  const heroCta = document.querySelector('.hero-cta .portal-cta');
  if (heroCta && finePointer() && !reduced()) {
    heroCta.classList.add('is-magnetic');
    heroCta.style.transition = 'transform 0.25s cubic-bezier(0.22, 1, 0.36, 1)';
    heroCta.addEventListener('mousemove', (e) => {
      const r = heroCta.getBoundingClientRect();
      const dx = (e.clientX - (r.left + r.width / 2)) / r.width;
      const dy = (e.clientY - (r.top + r.height / 2)) / r.height;
      heroCta.style.transform = `translate(${(dx * 14).toFixed(1)}px, ${(dy * 8).toFixed(1)}px)`;
    });
    heroCta.addEventListener('mouseleave', () => {
      heroCta.style.transform = '';
    });
  }

  // --- Drag-to-scroll carousels with mouse grab (touch keeps native swipe) ---
  if (finePointer() && !reduced()) {
    document.querySelectorAll('.carousel-track').forEach((track) => {
      let down = false;
      let startX = 0;
      let startScroll = 0;
      let moved = false;
      track.addEventListener('pointerdown', (e) => {
        if (e.pointerType !== 'mouse') return;
        down = true;
        moved = false;
        startX = e.clientX;
        startScroll = track.scrollLeft;
      });
      track.addEventListener('pointermove', (e) => {
        if (!down) return;
        const dx = e.clientX - startX;
        if (Math.abs(dx) > 4) {
          moved = true;
          track.classList.add('is-dragging');
        }
        if (moved) track.scrollLeft = startScroll - dx;
      });
      const endDrag = () => {
        if (!down) return;
        down = false;
        track.classList.remove('is-dragging');
        if (moved) {
          // Swallow the click that follows a real drag (e.g. expand/lightbox).
          const swallow = (ev) => {
            ev.stopPropagation();
            ev.preventDefault();
          };
          track.addEventListener('click', swallow, { capture: true, once: true });
          setTimeout(() => track.removeEventListener('click', swallow, { capture: true }), 60);
        }
      };
      track.addEventListener('pointerup', endDrag);
      track.addEventListener('pointerleave', endDrag);
    });
  }

  // --- Expandable service cards: click body toggles widened card ---
  const servicesTrack = document.getElementById('servicesTrack');
  if (servicesTrack) {
    servicesTrack.addEventListener('click', (e) => {
      const media = e.target.closest('.slide-media');
      if (media) return; // media click opens lightbox (existing handler)
      const card = e.target.closest('.slide-card');
      if (!card) return;
      const wasExpanded = card.classList.contains('is-expanded');
      servicesTrack.querySelectorAll('.slide-card.is-expanded').forEach((c) => c.classList.remove('is-expanded'));
      if (!wasExpanded) card.classList.add('is-expanded');
    });
  }

  // Hint label on service cards (injected once after first render).
  function injectExpandHints() {
    document.querySelectorAll('#servicesTrack .slide-card .slide-body').forEach((body) => {
      if (body.querySelector('.expand-hint')) return;
      const hint = document.createElement('span');
      hint.className = 'expand-hint';
      hint.textContent = currentLang === 'ru' ? 'Нажми, чтобы раскрыть' : 'Click to expand';
      body.appendChild(hint);
    });
  }
  injectExpandHints();
  const servicesObserver = new MutationObserver(injectExpandHints);
  const st = document.getElementById('servicesTrack');
  if (st) servicesObserver.observe(st, { childList: true });
})();
