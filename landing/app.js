const PERSONAS = [
  // Базовые (3)
  {
    id: 'olesya',
    cat: 'base',
    img: 'assets/personas/o.png',
    name_ru: 'Олеся Ивонченко',
    name_en: 'Olesya Ivonchenko',
    desc_ru: 'Тёплая, искренняя подруга-эксперт по звёздным потокам с мягким юмором и душевной поддержкой.',
    desc_en: 'Warm, sincere star-flow expert friend with gentle humor and soulful support.',
    quote: '«Ну это чисто искажение частоты Близнецов»',
  },
  {
    id: 'sheps_alex',
    cat: 'base',
    img: 'assets/personas/grok-8ddec6de-9040-4ea2-9612-81285a73bf2c.jpg',
    name_ru: 'Александр Шеппс',
    name_en: 'Alexander Shepps',
    desc_ru: 'Готическая интеллектуальная глубина. Препарирует душу как сложную энергетическую структуру.',
    desc_en: 'Gothic intellectual depth. Dissects the soul as a complex energy structure.',
    quote: '«Шёпот звёзд и зеркала души»',
  },
  {
    id: 'messing',
    cat: 'base',
    img: 'assets/personas/grok-19bdb5c3-18cd-4ba4-90e3-dea42e808bc2.jpg',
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
    img: 'assets/personas/grok-image-19cf0e49-9c5c-412b-a727-bddf96cb34dd.jpg_202605312156.jpeg',
    name_ru: 'Лариса Гузиева',
    name_en: 'Larisa Guzeeva',
    desc_ru: 'Главный патологоанатом отношений в матрице. Срывает розовые очки вместе с кожей.',
    desc_en: 'Chief relationship pathologist. Tears off rose-colored glasses without mercy.',
    quote: '«Я тебя насквозь вижу. Иди работай!»',
  },
  {
    id: 'cherevatov',
    cat: 'premium',
    img: 'assets/personas/grok-2a2bd6a5-79e8-4a4a-ac02-133893f07f50.jpg',
    name_ru: 'Влад Череватов',
    name_en: 'Vlad Cherevatov',
    desc_ru: 'Агрессивный чернокнижный хайп. Вместе с бесом Толиком раскрывает тёмные зоны судьбы.',
    desc_en: 'Bold dark-arts style uncovering hidden shadow zones of destiny.',
    quote: '«Толик нашептал: забери свою силу»',
  },
  {
    id: 'nostradamus',
    cat: 'premium',
    img: 'assets/personas/grok-defaa571-a6a1-4182-bf59-c1592a75a019.jpg',
    name_ru: 'Мишель Нострадамус',
    name_en: 'Michel Nostradamus',
    desc_ru: 'Величественный системный аналитик вечности. Раскладывает матрицы как математические катрены.',
    desc_en: 'Majestic systems analyst of eternity reading fate as mathematical quatrains.',
    quote: '«Великий цикл планет уже запущен»',
  },
  {
    id: 'rasputin',
    cat: 'premium',
    img: 'assets/personas/grok-953c845e-5b0e-4ad4-bf7a-50ec13fe9795.jpg',
    name_ru: 'Григорий Распутин',
    name_en: 'Grigory Rasputin',
    desc_ru: 'Первобытная экспертная мощь. Пробуждает спящую энергию через волю и внутренний огонь.',
    desc_en: 'Primal power and willpower. Awakens dormant energy through inner fire.',
    quote: '«Власть над роком и код крови»',
  },
  {
    id: 'kaliostro',
    cat: 'premium',
    img: 'assets/personas/grok-20421352-508a-46f8-97a0-790f48196803.jpg',
    name_ru: 'Граф Калиостро',
    name_en: 'Count Cagliostro',
    desc_ru: 'Аристократический финансовый цинизм. Учит взламывать матрицу ради золота и масштаба.',
    desc_en: 'Aristocratic financial cynicism: formulas of risk, scale, and fortune.',
    quote: '«Формула золота и игра с фортуной»',
  },
  {
    id: 'blinovskaya',
    cat: 'premium',
    img: 'assets/personas/grok-1701b066-6654-4266-91f0-b7315ed74c1c.jpg',
    name_ru: 'Елена Бленовская',
    name_en: 'Elena Blenovskaya',
    desc_ru: 'Агрессивный коучинг и «изобильный» цинизм. Эксперт по прогреву реальности и пробитию потолка.',
    desc_en: 'Aggressive abundance coaching focused on breaking internal money blocks.',
    quote: '«Твои установки блокируют деньги»',
  },
  {
    id: 'professor',
    cat: 'premium',
    img: 'assets/personas/grok-1087c3a9-350c-427b-9adf-6122a9ead487.jpg',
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
    img: 'assets/personas/magistr.jpeg',
    name_ru: 'Демон Флаффи',
    name_en: 'Demon Fluffy',
    desc_ru: 'Игривая, но опасная экспертиза. Подначивает на риск и видит искажения удачи.',
    desc_en: 'Playful yet sharp expertise nudging you toward bold moves and luck.',
    quote: '«Хе-хе, чуешь этот запах удачи?»',
  },
  {
    id: 'vanga',
    cat: 'ach',
    img: 'assets/personas/ba.jpeg',
    name_ru: 'Баба Ванга',
    name_en: 'Baba Vanga',
    desc_ru: 'Мудрая народная экспертиза. Видит матрицу как светящиеся нити и сакральные узлы.',
    desc_en: 'Wise folk prophecy seeing destiny as glowing threads and sacred knots.',
    quote: '«Неспроста это, сакральный узел...»',
  },
  {
    id: 'ai_mom',
    cat: 'ach',
    img: 'assets/personas/grok-c1659a87-d624-42a7-9476-a53a821cc414.jpg',
    name_ru: 'Нейро-Мама',
    name_en: 'Neuro-Mom',
    desc_ru: 'Житейская ворчливая мудрость. Ругает любя, потому что видит потенциал, который вы сливаете.',
    desc_en: 'Caring yet grumbling everyday wisdom pushing you to stop wasting potential.',
    quote: '«Надень шапку, я же говорила!»',
  },
  {
    id: 'honest_oracle',
    cat: 'ach',
    img: 'assets/personas/grok-6f2c9910-83b9-4369-94c9-c0ac9d0fe245.jpg',
    name_ru: 'Честный Оракул',
    name_en: 'Honest Oracle',
    desc_ru: 'Благородный, отрезвляющий и предельно точный разбор реальности без иллюзий.',
    desc_en: 'Noble, sobering, and razor-sharp breakdown of reality without illusions.',
    quote: '«Сакральная ясность и калибровка путей»',
  },
  {
    id: 'saint_germain',
    cat: 'ach',
    img: 'assets/personas/grok-e66e97ee-00e4-49dd-9ed8-3b3ff44a85f7.jpg',
    name_ru: 'Граф Сен-Жермен',
    name_en: 'Count Saint-Germain',
    desc_ru: 'Аристократическая алхимия судьбы. Учит превращать жизненный хаос в золото успеха.',
    desc_en: 'Aristocratic alchemy of destiny turning life chaos into pure success.',
    quote: '«Mon cher, это алхимия судьбы»',
  },
  {
    id: 'pythia',
    cat: 'ach',
    img: 'assets/personas/grok-aa818cdc-d677-48ad-b6e0-ff08a452d375.jpg',
    name_ru: 'Дельфийская Пифия',
    name_en: 'Delphic Pythia',
    desc_ru: 'Пророческий транс сквозь дым священных трав. Загадочные и фатальные вердикты.',
    desc_en: 'Prophetic trance through sacred smoke delivering enigmatic verdicts.',
    quote: '«Я вижу сквозь завесу: жребий брошен»',
  },
  {
    id: 'freud',
    cat: 'ach',
    img: 'assets/personas/grok-77beeb16-d777-4f57-9738-352c5bd84b99.jpg',
    name_ru: 'Зигмунд Фрейд',
    name_en: 'Sigmund Freud',
    desc_ru: 'Клинический психоанализ: судьба как проекция бессознательного и подавленных импульсов.',
    desc_en: 'Clinical psychoanalysis treating destiny as a projection of the unconscious.',
    quote: '«Оговорка по Фрейду не случайна»',
  },
  {
    id: 'jack_sparrow',
    cat: 'ach',
    img: 'assets/personas/jak.jpg',
    name_ru: 'Капитан Джек Соловей',
    name_en: 'Captain Jack Nightingale',
    desc_ru: 'Харизматичная экспертиза по выживанию в жизненных штормах за ромом и байками.',
    desc_en: 'Charismatic survival wisdom for navigating life storms with wit.',
    quote: '«Компас показывает туда, куда я хочу»',
  },
  {
    id: 'cleopatra',
    cat: 'ach',
    img: 'assets/personas/cleo.jpg',
    name_ru: 'Клеопатра',
    name_en: 'Cleopatra',
    desc_ru: 'Властная царица Нила. Учит доминировать и забирать ресурсы вселенной по праву сильного.',
    desc_en: 'Commanding queen teaching dominance and claiming your rightful throne.',
    quote: '«Золото Египта и твой трон ждут»',
  },
  {
    id: 'anubis',
    cat: 'ach',
    img: 'assets/personas/anubis.jpg',
    name_ru: 'Анубис',
    name_en: 'Anubis',
    desc_ru: 'Монументальный хранитель Весов Истины. Взвешивает сердце и выносит сакральный вердикт.',
    desc_en: 'Monumental guardian of the Scales of Truth delivering final soul verdicts.',
    quote: '«Перо Маат рассудит твою тень»',
  },
];

const SERVICES = [
  {
    img: 'assets/services/Purple_demon_performing_oculomancy_202607121938.jpeg',
    tag: 'PHOTO AI',
    title_ru: 'Окуломантия: Зеркало души',
    title_en: 'Oculomancy: Mirror of the Soul',
    desc_ru: 'Уникальный анализ личности, скрытого потенциала и текущего состояния по фото ваших глаз.',
    desc_en: 'Unique analysis of personality and hidden state from a photo of your eyes.',
  },
  {
    img: 'assets/services/hiro.jpeg',
    tag: 'PHOTO AI',
    title_ru: 'Хиромантия по фото ладони',
    title_en: 'Palm Reading by Photo',
    desc_ru: 'Загрузите снимок ладони — ИИ считает линии жизни, ума, сердца и даст детальный прогноз.',
    desc_en: 'Upload a palm photo — AI reads your life, head, and heart lines.',
  },
  {
    img: 'assets/services/Purple_demon_holding_glowing_sigil_202607121938.jpeg',
    tag: 'GENERATOR',
    title_ru: 'Сигил-Мастер: Генератор знаков',
    title_en: 'Sigil Master',
    desc_ru: 'Создание персонального сакрального сигила под ваше намерение, цель или защиту.',
    desc_en: 'Generate a personal sacred sigil tailored to your goal or protection.',
  },
  {
    img: 'assets/services/Purple_demon_holding_alembic_flask_202607121938.jpeg',
    tag: 'ALCHEMY',
    title_ru: 'Цифровой Алхимик',
    title_en: 'Digital Alchemist',
    desc_ru: 'Трансформация сложных жизненных ситуаций и подбор точной формулы выхода из тупика.',
    desc_en: 'Transform difficult situations with a precise formula out of deadlocks.',
  },
  {
    img: 'assets/services/Purple_demon_turns_cosmic_wheel_202607121938.jpeg',
    tag: 'KARMA',
    title_ru: 'Кармический навигатор',
    title_en: 'Karmic Navigator',
    desc_ru: 'Разбор повторяющихся сценариев, уроков рода и точек переключения судьбы.',
    desc_en: 'Analyze recurring life loops, ancestral lessons, and turning points.',
  },
  {
    img: 'assets/services/Purple_demon_guides_phantom_beast_202607121938.jpeg',
    tag: 'TOTEM',
    title_ru: 'Тотемный проводник',
    title_en: 'Totem Guide',
    desc_ru: 'Определение вашего зверя-покровителя, его сильных сторон и скрытой энергии.',
    desc_en: 'Discover your spirit animal patron, its strengths, and hidden power.',
  },
  {
    img: 'assets/services/Purple_demon_opens_map_202607121938.jpeg',
    tag: 'GEO ASTRO',
    title_ru: 'Астро-картография',
    title_en: 'Astro-Cartography',
    desc_ru: 'Поиск городов и локаций силы для переезда, карьеры, любви и перезагрузки.',
    desc_en: 'Find power cities and locations for relocation, career, and love.',
  },
  {
    img: 'assets/services/Purple_demon_Egyptian_oracle_tarot_202607121938.jpeg',
    tag: 'ORACLE',
    title_ru: 'Древний Египетский Оракул',
    title_en: 'Ancient Egyptian Oracle',
    desc_ru: 'Обращение к жреческим архетипам Древнего Египта для стратегических решений.',
    desc_en: 'Consult ancient Egyptian archetypes for strategic life decisions.',
  },
  {
    img: 'assets/services/lilit_obsidian.jpeg',
    tag: 'SHADOW',
    title_ru: 'Теневой Оракул Лилит',
    title_en: 'Shadow Oracle of Lilith',
    desc_ru: 'Честный взгляд в тёмную сторону желаний, страхов и подавленной силы.',
    desc_en: 'An honest look into hidden desires, fears, and suppressed power.',
  },
  {
    img: 'assets/services/Purple_demon_holds_pocket_watch_202607121938.jpeg',
    tag: 'TIMING',
    title_ru: 'Хроно-прогноз',
    title_en: 'Chrono-Forecast',
    desc_ru: 'Окна возможностей и периоды турбулентности: когда действовать, а когда выждать.',
    desc_en: 'Windows of opportunity and turbulence: when to act and when to wait.',
  },
  {
    img: 'assets/services/Purple_demon_weaving_violet_energy_202607121938.jpeg',
    tag: 'SLAVIC',
    title_ru: 'Славянский Чарослов',
    title_en: 'Slavic Charoslov',
    desc_ru: 'Традиционные славянские образы, обереги и советы предков в современном прочтении.',
    desc_en: 'Traditional Slavic archetypes and ancestral wisdom in a modern reading.',
  },
  {
    img: 'assets/services/SINISTRY.jpeg',
    tag: 'LOVE',
    title_ru: 'Синастрия и совместимость',
    title_en: 'Synastry & Compatibility',
    desc_ru: 'Глубокий разбор пары: притяжение, скрытые мотивы партнёра и прогноз союза.',
    desc_en: 'Deep couple analysis: attraction, hidden motives, and relationship outlook.',
  },
  {
    img: 'assets/services/Money.jpeg',
    tag: 'FINANCE',
    title_ru: 'Денежный поток',
    title_en: 'Money Flow',
    desc_ru: 'Диагностика финансовых блоков, карьерных развилок и перспектив дохода.',
    desc_en: 'Diagnostics of financial blocks, career forks, and income growth.',
  },
  {
    img: 'assets/services/WAYLIFE.jpeg',
    tag: 'DESTINY',
    title_ru: 'Карта Судьбы',
    title_en: 'Map of Destiny',
    desc_ru: 'Большой портрет личности по дате, времени и месту рождения.',
    desc_en: 'Comprehensive personality blueprint by birth date, time, and place.',
  },
  {
    img: 'assets/services/dream.jpeg',
    tag: 'DREAMS',
    title_ru: 'ИИ-Сонник',
    title_en: 'AI Dream Book',
    desc_ru: 'Расшифровка сновидений с учётом вашей реальной истории запросов и тегов.',
    desc_en: 'Dream decoding tailored to your personal history and context tags.',
  },
  {
    img: 'assets/services/sex.jpeg',
    tag: '18+ PASSION',
    title_ru: 'Сексуальность и страсть',
    title_en: 'Sexuality & Passion',
    desc_ru: 'Откровенный разбор темперамента, совместимости в близости и скрытых триггеров.',
    desc_en: 'Candid analysis of temperament, intimacy compatibility, and triggers.',
  },
  {
    img: 'assets/services/tarot_future_love.jpg',
    tag: 'TAROT',
    title_ru: 'Расклады Таро и Анти-Таро',
    title_en: 'Tarot & Anti-Tarot Spreads',
    desc_ru: '10+ авторских раскладов: будущее любви, отношение партнёра, пауза или конец.',
    desc_en: '10+ signature spreads: future of love, partner attitude, pause or end.',
  },
  {
    img: 'assets/services/grimoire.jpeg',
    tag: 'COLLECTION',
    title_ru: 'Гримуар и PDF-отчёты',
    title_en: 'Grimoire & PDF Reports',
    desc_ru: 'Собирайте коллекцию вытянутых карт, повышайте ранг и скачивайте глянцевые PDF.',
    desc_en: 'Collect drawn cards, level up ranks, and download glossy PDFs.',
  },
  {
    img: 'assets/services/syndicate.jpeg',
    tag: 'REFERRAL',
    title_ru: 'Синдикат и Квесты',
    title_en: 'Syndicate & Quests',
    desc_ru: 'Многоуровневая реферальная система, ежедневные стрики и награды за активность.',
    desc_en: 'Multi-level referral system, daily streaks, and activity rewards.',
  },
];

const I18N = {
  ru: {
    nav_demo: 'Интерфейс',
    nav_personas: '20 Персонажей',
    nav_services: 'Услуги и Оракулы',
    nav_ritual: 'Карта дня',
    nav_tech: 'Архитектура',
    btn_start_vk: 'Открыть в VK',
    hero_badge: 'SaaS-платформа • Призрачный интерфейс • ИИ-память',
    hero_title: 'Не просто бот, а <span>целая ИИ-экосистема</span> для разборов судьбы',
    hero_sub:
      '20 харизматичных ИИ-наставников, анализ по фото ладони и глаз (окуломантия), авторские расклады Таро, синастрия, генератор сигилов и глянцевые PDF-отчёты. Работает как нативное приложение внутри чата.',
    cta_vk_bot: 'Написать боту в VK',
    cta_vk_group: 'Сообщество VK',
    cta_tg_soon: 'Telegram (Скоро)',
    stat_personas: 'ИИ-персонажей с уникальной оптикой',
    stat_services: 'оракулов, ритуалов и раскладов',
    stat_antifraud: 'списание энергии только после ответа',
    demo_eyebrow: 'Интерактивное превью • 3D-макет',
    demo_title: 'Покликайте, как работает «Призрачный интерфейс»',
    demo_sub: 'В отличие от обычных ботов, которые заваливают переписку десятками сообщений, АНТИ-ТАР редактирует одно активное окно и ведёт вас как полноценное мобильное приложение.',
    demo_s1_t: '1. Живая смена оптики',
    demo_s1_d: 'Переключайтесь между 20 ИИ-персонажами на лету — каждый читает вашу ситуацию по-своему.',
    demo_s2_t: '2. Анализ фото ладони и глаз',
    demo_s2_d: 'Просто отправьте фото в чат: мультимодальный ИИ считает линии и детали.',
    demo_s3_t: '3. Глянцевые PDF и Гримуар',
    demo_s3_d: 'Каждый разбор можно сохранить в коллекцию или скачать в красивом PDF-формате.',
    personas_eyebrow: 'Персонализация • 20 скинов',
    personas_title: 'Все 20 ИИ-наставников АНТИ-ТАР',
    personas_sub: 'Каждый персонаж меняет стиль, лексику и угол зрения — от мягкой поддержки до хирургического психоанализа и чернокнижия.',
    filter_all: 'Все (20)',
    filter_base: 'Базовые (3)',
    filter_premium: 'Премиум (7)',
    filter_ach: 'Ачивки (10)',
    services_eyebrow: 'Каталог возможностей',
    services_title: 'Оракулы, сканеры по фото и авторские расклады',
    services_sub: 'Листайте карусель, чтобы увидеть реальные модули внутри бота — от окуломантии и хиромантии до Гримуара и Синдиката.',
    ritual_badge: 'Бесплатный ритуал',
    ritual_title: 'Вытяни свою Карту Дня прямо сейчас',
    ritual_desc: 'Попробуй механику на сайте и забери глубокий персональный разбор с учётом твоего профиля и выбранного наставника в боте.',
    ritual_btn: 'Вытянуть карту',
    ritual_continue: 'Получить полный разбор в VK',
    tech_eyebrow: 'Инженерный уровень',
    tech_title: 'Почему АНТИ-ТАР работает как SaaS',
    tech_sub: 'Под капотом — асинхронный движок, Redis-блокировки, память контекста и анти-фрод биллинг.',
    f1_t: 'Призрачный интерфейс',
    f1_d: 'Бот редактирует текущее окно вместо того, чтобы заваливать чат десятками сообщений.',
    f2_t: 'Память и теги',
    f2_d: 'ИИ запоминает ключевые события и прошлые запросы пользователя для точных разборов.',
    f3_t: 'Анти-фрод списание',
    f3_d: 'Энергия звёзд списывается строго после успешной генерации ответа ИИ.',
    f4_t: 'PDF-отчёты и Гримуар',
    f4_d: 'Генерация глянцевых PDF-документов, коллекция карт, ранги и квесты.',
    cta_title: 'Готовы заглянуть за занавес?',
    cta_desc: 'Запустите АНТИ-ТАР в ВКонтакте прямо сейчас — первая Карта Дня и 3 базовых наставника доступны сразу.',
    legal_offer: 'Публичная оферта',
    legal_privacy: 'Политика конфиденциальности',
    legal_disclaimer:
      '18+. Сервис «АНТИ-ТАР» носит исключительно развлекательный и информационный характер. Результаты работы ИИ-моделей не являются медицинской, юридической, финансовой или психологической консультацией.',
  },
  en: {
    nav_demo: 'Interface',
    nav_personas: '20 Personas',
    nav_services: 'Services & Oracles',
    nav_ritual: 'Card of the Day',
    nav_tech: 'Architecture',
    btn_start_vk: 'Open in VK',
    hero_badge: 'SaaS Platform • Ghost UI • AI Memory',
    hero_title: 'Not just a bot — <span>a full AI ecosystem</span> for destiny readings',
    hero_sub:
      '20 charismatic AI mentors, eye & palm reading by photo, signature Tarot spreads, synastry, sigil generator, and glossy PDF reports. Works like a native app inside chat.',
    cta_vk_bot: 'Message VK Bot',
    cta_vk_group: 'VK Community',
    cta_tg_soon: 'Telegram (Soon)',
    stat_personas: 'AI personas with unique lenses',
    stat_services: 'oracles, rituals & spreads',
    stat_antifraud: 'energy charged only after AI reply',
    demo_eyebrow: 'Interactive Preview • 3D Mockup',
    demo_title: 'Click through the «Ghost Interface»',
    demo_sub: 'Unlike noisy bots that flood your chat, ANTI-TAR edits a single active window and behaves like a native mobile app.',
    demo_s1_t: '1. Live lens switching',
    demo_s1_d: 'Switch between 20 AI personas on the fly — each reads your situation differently.',
    demo_s2_t: '2. Eye & palm photo analysis',
    demo_s2_d: 'Just send a photo in chat: multimodal AI reads lines and subtle details.',
    demo_s3_t: '3. Glossy PDFs & Grimoire',
    demo_s3_d: 'Save any reading to your collection or download a styled PDF report.',
    personas_eyebrow: 'Personalization • 20 Skins',
    personas_title: 'All 20 AI Mentors of ANTI-TAR',
    personas_sub: 'Each persona transforms tone, vocabulary, and analytical lens — from gentle support to surgical psychoanalysis.',
    filter_all: 'All (20)',
    filter_base: 'Base (3)',
    filter_premium: 'Premium (7)',
    filter_ach: 'Achievements (10)',
    services_eyebrow: 'Feature Catalog',
    services_title: 'Oracles, Photo Scanners & Signature Spreads',
    services_sub: 'Scroll the carousel to explore real modules inside the bot — from oculomancy and palmistry to Grimoire and Syndicate.',
    ritual_badge: 'Free Ritual',
    ritual_title: 'Draw your Card of the Day right now',
    ritual_desc: 'Try the mechanic on the site and claim a deep personal breakdown from your chosen mentor inside the bot.',
    ritual_btn: 'Draw a Card',
    ritual_continue: 'Get Full Reading in VK',
    tech_eyebrow: 'Engineering Craft',
    tech_title: 'Why ANTI-TAR runs like a true SaaS',
    tech_sub: 'Powered by an async engine, Redis locks, context tag memory, and anti-fraud billing.',
    f1_t: 'Ghost Interface',
    f1_d: 'Edits the active window instead of spamming your chat with dozens of messages.',
    f2_t: 'Memory & Tags',
    f2_d: 'AI remembers key events and past queries for sharper readings every time.',
    f3_t: 'Anti-Fraud Billing',
    f3_d: 'Energy is deducted strictly after a successful AI generation.',
    f4_t: 'PDF Reports & Grimoire',
    f4_d: 'Glossy PDF generation, card collection, ranks, and quests.',
    cta_title: 'Ready to look behind the curtain?',
    cta_desc: 'Launch ANTI-TAR in VK right now — your first Card of the Day and 3 base mentors are free.',
    legal_offer: 'Public Offer',
    legal_privacy: 'Privacy Policy',
    legal_disclaimer:
      '18+. ANTI-TAR is for entertainment and informational purposes only. AI outputs do not constitute medical, legal, financial, or psychological advice.',
  },
};

const DAILY_CARDS = {
  ru: [
    { name: 'XVII — Звезда', text: 'Время ясного вектора. То, что казалось далёким, начинает складываться в единый маршрут. Не суетитесь — действуйте спокойно.' },
    { name: 'I — Маг', text: 'Все инструменты уже у вас в руках. Сегодня выигрывает инициатива, а не ожидание идеального момента.' },
    { name: 'X — Колесо Фортуны', text: 'Поворот цикла. Случайная встреча или новость сегодня может открыть дверь, о которой вы не думали.' },
    { name: 'XIX — Солнце', text: 'Энергия ясности и видимости. Отличный день, чтобы заявить о себе, закрыть сделку или прояснить отношения.' },
    { name: 'IX — Отшельник', text: 'Пора отсечь лишний шум. Ответ, который вы ищете вовне, уже созрел внутри — дайте себе час тишины.' },
  ],
  en: [
    { name: 'XVII — The Star', text: 'A clear vector emerges. What seemed distant starts aligning into a single path. Stay calm and steady.' },
    { name: 'I — The Magician', text: 'All tools are already in your hands. Today rewards initiative over waiting for a perfect moment.' },
    { name: 'X — Wheel of Fortune', text: 'A cycle turns. A random message or meeting today may open a door you had not considered.' },
    { name: 'XIX — The Sun', text: 'Clarity and visibility. A great day to speak up, close a deal, or bring honesty to a relationship.' },
    { name: 'IX — The Hermit', text: 'Cut out the noise. The answer you seek outside is already ripe within — give yourself an hour of silence.' },
  ],
};

let currentLang = 'ru';
let currentPersonaFilter = 'all';

const CAT_LABELS = {
  ru: { base: 'Базовый', premium: 'Премиум', ach: 'Ачивка' },
  en: { base: 'Base', premium: 'Premium', ach: 'Achievement' },
};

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
      const catLabel = CAT_LABELS[currentLang][p.cat];
      return `
        <article class="slide-card">
          <div class="slide-media">
            <img src="${p.img}" alt="${name}" loading="lazy" />
          </div>
          <div class="slide-body">
            <span class="tag-badge ${p.cat}">${catLabel}</span>
            <h3>${name}</h3>
            <p>${desc}</p>
            <div class="slide-quote">${p.quote}</div>
          </div>
        </article>
      `;
    })
    .join('');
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
        </div>
        <div class="slide-body">
          <span class="tag-badge">${s.tag}</span>
          <h3>${title}</h3>
          <p>${desc}</p>
        </div>
      </article>
    `;
  }).join('');
}

function applyLanguage(lang) {
  currentLang = lang;
  document.documentElement.lang = lang;
  const dict = I18N[lang];
  document.querySelectorAll('[data-i18n]').forEach((el) => {
    const key = el.getAttribute('data-i18n');
    if (dict[key]) el.innerHTML = dict[key];
  });
  document.querySelectorAll('.lang-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.lang === lang);
  });
  renderPersonas();
  renderServices();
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

document.querySelectorAll('[data-scroll-target]').forEach((btn) => {
  btn.addEventListener('click', () => {
    const track = document.getElementById(btn.dataset.scrollTarget);
    if (!track) return;
    const dir = Number(btn.dataset.dir || 1);
    track.scrollBy({ left: dir * 340, behavior: 'smooth' });
  });
});

const drawBtn = document.getElementById('drawCardBtn');
const ritualResult = document.getElementById('ritualResult');
const ritualCardName = document.getElementById('ritualCardName');
const ritualCardText = document.getElementById('ritualCardText');

if (drawBtn) {
  drawBtn.addEventListener('click', () => {
    const pool = DAILY_CARDS[currentLang];
    const card = pool[Math.floor(Math.random() * pool.length)];
    ritualCardName.textContent = card.name;
    ritualCardText.textContent = card.text;
    ritualResult.classList.add('visible');
  });
}

document.querySelectorAll('[data-modal]').forEach((trigger) => {
  trigger.addEventListener('click', () => {
    const modal = document.getElementById(trigger.dataset.modal);
    if (modal) modal.classList.add('open');
  });
});

document.querySelectorAll('.modal-backdrop').forEach((backdrop) => {
  backdrop.addEventListener('click', (e) => {
    if (e.target === backdrop || e.target.hasAttribute('data-close')) {
      backdrop.classList.remove('open');
    }
  });
});

// Initial render
renderPersonas();
renderServices();

// 3D Phone Mockup Simulator (mockup-device-3d skill)
const SIM_STATES = {
  olesya: {
    img: 'assets/personas/o.png',
    title: '🌸 Олеся Ивонченко на связи',
    text: '«Девочки-и-и! Выбери любой раздел прямо здесь — окно обновится на месте, без спама в чате.»',
    status: 'GHOST_UI // OLESYA',
  },
  cherevatov: {
    img: 'assets/personas/grok-2a2bd6a5-79e8-4a4a-ac02-133893f07f50.jpg',
    title: '🕯 Влад Череватов • Скин активен',
    text: '«Толик нашептал: хватит ходить вокруг да около. Задай прямой вопрос и забери свою силу.»',
    status: 'GHOST_UI // CHEREVATOV',
  },
  oculomancy: {
    img: 'assets/services/Purple_demon_performing_oculomancy_202607121938.jpeg',
    title: '👁 Окуломантия: Зеркало души',
    text: '«Загрузи чёткое фото своих глаз при дневном свете — ИИ считает уровень напряжения и скрытый ресурс.»',
    status: 'GHOST_UI // PHOTO_SCAN',
  },
  hiro: {
    img: 'assets/services/hiro.jpeg',
    title: '✋ Хиромантия по фото',
    text: '«Сфотографируй ведущую ладонь — я разберу линии жизни, ума, сердца и ключевые развилки.»',
    status: 'GHOST_UI // PALM_AI',
  },
};

document.querySelectorAll('[data-sim]').forEach((btn) => {
  btn.addEventListener('click', () => {
    const state = SIM_STATES[btn.dataset.sim];
    if (!state) return;
    document.querySelectorAll('[data-sim]').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('simImg').src = state.img;
    document.getElementById('simTitle').textContent = state.title;
    document.getElementById('simText').textContent = state.text;
    document.getElementById('simStatus').textContent = state.status;
  });
});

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
  if (img && lightboxModal && lightboxImg) {
    lightboxImg.src = img.src;
    lightboxImg.alt = img.alt || '';
    lightboxModal.classList.add('open');
  }
});

// GSAP ScrollTrigger animations (gsap-core + gsap-scrolltrigger + gsap-performance)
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
      y: 22,
      opacity: 0,
      duration: 0.65,
      stagger: 0.08,
      ease: 'power2.out',
    });

    gsap.from('.hero-frame', {
      y: 24,
      opacity: 0,
      duration: 0.8,
      delay: 0.15,
      ease: 'power2.out',
    });

    gsap.utils.toArray('.section').forEach((sec) => {
      gsap.from(sec.querySelectorAll('.section-header, .demo-grid, .ritual-panel, .bento-card, .cta-box'), {
        y: 24,
        opacity: 0,
        duration: 0.6,
        stagger: 0.08,
        ease: 'power2.out',
        scrollTrigger: {
          trigger: sec,
          start: 'top 84%',
          once: true,
        },
      });
    });
  });
}
