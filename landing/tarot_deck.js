const TAROT_DECK = [
  {
    "id": 0,
    "img": "assets/cards/0.jpeg",
    "name_ru": "Шут",
    "sub_ru": "Новые начала",
    "desc_ru": "Спонтанность, риск, прыжок веры, начало пути без опыта.",
    "name_en": "The Fool",
    "sub_en": "New Beginnings",
    "desc_en": "Spontaneity, risk, leap of faith, starting a path with fresh eyes."
  },
  {
    "id": 1,
    "img": "assets/cards/1.jpeg",
    "name_ru": "Маг",
    "sub_ru": "Мастерство",
    "desc_ru": "Сила воли, проявление идей, ресурсы для успеха, концентрация.",
    "name_en": "The Magician",
    "sub_en": "Mastery",
    "desc_en": "Willpower, manifestation, all resources in your hands, sharp focus."
  },
  {
    "id": 2,
    "img": "assets/cards/2.jpeg",
    "name_ru": "Жрица",
    "sub_ru": "Интуиция",
    "desc_ru": "Тайны, подсознание, внутренний голос, пассивная мудрость.",
    "name_en": "The High Priestess",
    "sub_en": "Intuition",
    "desc_en": "Mysteries, subconscious, inner voice, quiet wisdom."
  },
  {
    "id": 3,
    "img": "assets/cards/3.jpeg",
    "name_ru": "Императрица",
    "sub_ru": "Изобилие",
    "desc_ru": "Творчество, плодородие, забота, материнская энергия.",
    "name_en": "The Empress",
    "sub_en": "Abundance",
    "desc_en": "Creativity, fertility, care, nurturing energy."
  },
  {
    "id": 4,
    "img": "assets/cards/4.jpeg",
    "name_ru": "Император",
    "sub_ru": "Структура",
    "desc_ru": "Авторитет, стабильность, контроль, отцовская фигура.",
    "name_en": "The Emperor",
    "sub_en": "Structure",
    "desc_en": "Authority, stability, control, strategic order."
  },
  {
    "id": 5,
    "img": "assets/cards/5.jpeg",
    "name_ru": "Иерофант",
    "sub_ru": "Традиции",
    "desc_ru": "Обучение, духовное руководство, конформизм.",
    "name_en": "The Hierophant",
    "sub_en": "Tradition",
    "desc_en": "Learning, spiritual guidance, proven principles."
  },
  {
    "id": 6,
    "img": "assets/cards/6.jpeg",
    "name_ru": "Влюбленные",
    "sub_ru": "Выбор",
    "desc_ru": "Гармония, партнёрство, этические дилеммы.",
    "name_en": "The Lovers",
    "sub_en": "Choice",
    "desc_en": "Harmony, partnership, heartfelt decisions."
  },
  {
    "id": 7,
    "img": "assets/cards/7.jpeg",
    "name_ru": "Колесница",
    "sub_ru": "Победа",
    "desc_ru": "Направление, воля, триумф через дисциплину.",
    "name_en": "The Chariot",
    "sub_en": "Victory",
    "desc_en": "Direction, willpower, triumph through discipline."
  },
  {
    "id": 8,
    "img": "assets/cards/8.jpeg",
    "name_ru": "Сила",
    "sub_ru": "Внутренняя сила",
    "desc_ru": "Терпение, смелость, укрощение инстинктов.",
    "name_en": "Strength",
    "sub_en": "Inner Power",
    "desc_en": "Patience, courage, taming raw instincts."
  },
  {
    "id": 9,
    "img": "assets/cards/9.jpeg",
    "name_ru": "Отшельник",
    "sub_ru": "Самоанализ",
    "desc_ru": "Мудрость, одиночество, внутренний поиск.",
    "name_en": "The Hermit",
    "sub_en": "Introspection",
    "desc_en": "Wisdom, solitude, cutting out noise to hear yourself."
  },
  {
    "id": 10,
    "img": "assets/cards/10.jpeg",
    "name_ru": "Колесо Фортуны",
    "sub_ru": "Изменения",
    "desc_ru": "Циклы судьбы, удача, поворот событий.",
    "name_en": "Wheel of Fortune",
    "sub_en": "Turning Point",
    "desc_en": "Cycles of fate, luck, unexpected shifts."
  },
  {
    "id": 11,
    "img": "assets/cards/11.jpeg",
    "name_ru": "Справедливость",
    "sub_ru": "Баланс",
    "desc_ru": "Правда, карма, объективность, закон.",
    "name_en": "Justice",
    "sub_en": "Balance",
    "desc_en": "Truth, karma, objectivity, fair cause and effect."
  },
  {
    "id": 12,
    "img": "assets/cards/12.jpeg",
    "name_ru": "Повешенный",
    "sub_ru": "Жертва",
    "desc_ru": "Новый взгляд, сдача, пауза для перспективы.",
    "name_en": "The Hanged Man",
    "sub_en": "New Perspective",
    "desc_en": "Pause, letting go, seeing the situation from a new angle."
  },
  {
    "id": 13,
    "img": "assets/cards/13.jpeg",
    "name_ru": "Смерть",
    "sub_ru": "Трансформация",
    "desc_ru": "Конец цикла, обновление, неизбежные перемены.",
    "name_en": "Death",
    "sub_en": "Transformation",
    "desc_en": "End of a cycle, renewal, inevitable change."
  },
  {
    "id": 14,
    "img": "assets/cards/14.jpeg",
    "name_ru": "Умеренность",
    "sub_ru": "Гармония",
    "desc_ru": "Баланс, терпение, синтез противоположностей.",
    "name_en": "Temperance",
    "sub_en": "Harmony",
    "desc_en": "Balance, patience, synthesis of opposites."
  },
  {
    "id": 15,
    "img": "assets/cards/15.jpeg",
    "name_ru": "Дьявол",
    "sub_ru": "Зависимость",
    "desc_ru": "Материализм, иллюзии, теневые аспекты.",
    "name_en": "The Devil",
    "sub_en": "Shadow & Desire",
    "desc_en": "Attachment, illusions, facing hidden temptations."
  },
  {
    "id": 16,
    "img": "assets/cards/16.jpeg",
    "name_ru": "Башня",
    "sub_ru": "Крах",
    "desc_ru": "Внезапные перемены, разрушение иллюзий, озарение.",
    "name_en": "The Tower",
    "sub_en": "Breakthrough",
    "desc_en": "Sudden upheaval, shattering illusions, raw truth."
  },
  {
    "id": 17,
    "img": "assets/cards/17.jpeg",
    "name_ru": "Звезда",
    "sub_ru": "Надежда",
    "desc_ru": "Вдохновение, исцеление, духовное руководство.",
    "name_en": "The Star",
    "sub_en": "Hope",
    "desc_en": "Inspiration, healing, clear guiding vector."
  },
  {
    "id": 18,
    "img": "assets/cards/18.jpeg",
    "name_ru": "Луна",
    "sub_ru": "Иллюзии",
    "desc_ru": "Страхи, обман, интуиция в темноте.",
    "name_en": "The Moon",
    "sub_en": "Illusions",
    "desc_en": "Deep fears, hidden motives, intuition in the dark."
  },
  {
    "id": 19,
    "img": "assets/cards/19.jpeg",
    "name_ru": "Солнце",
    "sub_ru": "Радость",
    "desc_ru": "Успех, ясность, жизненная сила.",
    "name_en": "The Sun",
    "sub_en": "Joy & Clarity",
    "desc_en": "Success, visibility, vital warmth and truth."
  },
  {
    "id": 20,
    "img": "assets/cards/20.jpeg",
    "name_ru": "Суд",
    "sub_ru": "Пробуждение",
    "desc_ru": "Возрождение, отпущение прошлого, призыв.",
    "name_en": "Judgement",
    "sub_en": "Awakening",
    "desc_en": "Rebirth, releasing the past, answering your calling."
  },
  {
    "id": 21,
    "img": "assets/cards/21.jpeg",
    "name_ru": "Мир",
    "sub_ru": "Завершение",
    "desc_ru": "Целостность, гармония, достижение цели.",
    "name_en": "The World",
    "sub_en": "Completion",
    "desc_en": "Wholeness, harmony, milestone achieved."
  },
  {
    "id": 22,
    "img": "assets/cards/22.jpeg",
    "name_ru": "Туз Жезлов",
    "sub_ru": "Вдохновение",
    "desc_ru": "Новые идеи, потенциал энергии, начало проекта.",
    "name_en": "Ace of Wands",
    "sub_en": "Fire & Drive",
    "desc_en": "Archetype of Ace of Wands (Fire & Drive): a clear signal to align your next move with intention."
  },
  {
    "id": 23,
    "img": "assets/cards/23.jpeg",
    "name_ru": "Двойка Жезлов",
    "sub_ru": "Планирование",
    "desc_ru": "Выбор пути, видение будущего, расширение.",
    "name_en": "Two of Wands",
    "sub_en": "Fire & Drive",
    "desc_en": "Archetype of Two of Wands (Fire & Drive): a clear signal to align your next move with intention."
  },
  {
    "id": 24,
    "img": "assets/cards/24.jpeg",
    "name_ru": "Тройка Жезлов",
    "sub_ru": "Ожидание",
    "desc_ru": "Прогресс, делегирование, первые плоды.",
    "name_en": "Three of Wands",
    "sub_en": "Fire & Drive",
    "desc_en": "Archetype of Three of Wands (Fire & Drive): a clear signal to align your next move with intention."
  },
  {
    "id": 25,
    "img": "assets/cards/25.jpeg",
    "name_ru": "Четверка Жезлов",
    "sub_ru": "Стабильность",
    "desc_ru": "Праздник, дом, гармония сообщества.",
    "name_en": "Four of Wands",
    "sub_en": "Fire & Drive",
    "desc_en": "Archetype of Four of Wands (Fire & Drive): a clear signal to align your next move with intention."
  },
  {
    "id": 26,
    "img": "assets/cards/26.jpeg",
    "name_ru": "Пятерка Жезлов",
    "sub_ru": "Конфликт",
    "desc_ru": "Соревнование, разногласия, вызовы.",
    "name_en": "Five of Wands",
    "sub_en": "Fire & Drive",
    "desc_en": "Archetype of Five of Wands (Fire & Drive): a clear signal to align your next move with intention."
  },
  {
    "id": 27,
    "img": "assets/cards/27.jpeg",
    "name_ru": "Шестерка Жезлов",
    "sub_ru": "Победа",
    "desc_ru": "Признание, успех, триумф.",
    "name_en": "Six of Wands",
    "sub_en": "Fire & Drive",
    "desc_en": "Archetype of Six of Wands (Fire & Drive): a clear signal to align your next move with intention."
  },
  {
    "id": 28,
    "img": "assets/cards/28.jpeg",
    "name_ru": "Семерка Жезлов",
    "sub_ru": "Защита",
    "desc_ru": "Стойкость, конкуренция, оборона позиции.",
    "name_en": "Seven of Wands",
    "sub_en": "Fire & Drive",
    "desc_en": "Archetype of Seven of Wands (Fire & Drive): a clear signal to align your next move with intention."
  },
  {
    "id": 29,
    "img": "assets/cards/29.jpeg",
    "name_ru": "Восьмерка Жезлов",
    "sub_ru": "Скорость",
    "desc_ru": "Быстрые изменения, движение, новости.",
    "name_en": "Eight of Wands",
    "sub_en": "Fire & Drive",
    "desc_en": "Archetype of Eight of Wands (Fire & Drive): a clear signal to align your next move with intention."
  },
  {
    "id": 30,
    "img": "assets/cards/30.jpeg",
    "name_ru": "Девятка Жезлов",
    "sub_ru": "Стойкость",
    "desc_ru": "Усталость, но бдительность, стойкость.",
    "name_en": "Nine of Wands",
    "sub_en": "Fire & Drive",
    "desc_en": "Archetype of Nine of Wands (Fire & Drive): a clear signal to align your next move with intention."
  },
  {
    "id": 31,
    "img": "assets/cards/31.jpeg",
    "name_ru": "Десятка Жезлов",
    "sub_ru": "Бремя",
    "desc_ru": "Перегрузка, ответственность, предел сил.",
    "name_en": "Ten of Wands",
    "sub_en": "Fire & Drive",
    "desc_en": "Archetype of Ten of Wands (Fire & Drive): a clear signal to align your next move with intention."
  },
  {
    "id": 32,
    "img": "assets/cards/32.jpeg",
    "name_ru": "Паж Жезлов",
    "sub_ru": "Энтузиазм",
    "desc_ru": "Новости, творчество, страсть новичка.",
    "name_en": "Page of Wands",
    "sub_en": "Fire & Drive",
    "desc_en": "Archetype of Page of Wands (Fire & Drive): a clear signal to align your next move with intention."
  },
  {
    "id": 33,
    "img": "assets/cards/33.jpeg",
    "name_ru": "Рыцарь Жезлов",
    "sub_ru": "Действие",
    "desc_ru": "Приключения, импульс, путешествия.",
    "name_en": "Knight of Wands",
    "sub_en": "Fire & Drive",
    "desc_en": "Archetype of Knight of Wands (Fire & Drive): a clear signal to align your next move with intention."
  },
  {
    "id": 34,
    "img": "assets/cards/34.jpeg",
    "name_ru": "Королева Жезлов",
    "sub_ru": "Харизма",
    "desc_ru": "Уверенность, страсть, независимость.",
    "name_en": "Queen of Wands",
    "sub_en": "Fire & Drive",
    "desc_en": "Archetype of Queen of Wands (Fire & Drive): a clear signal to align your next move with intention."
  },
  {
    "id": 35,
    "img": "assets/cards/35.jpeg",
    "name_ru": "Король Жезлов",
    "sub_ru": "Лидерство",
    "desc_ru": "Видение, вдохновение, предпринимательство.",
    "name_en": "King of Wands",
    "sub_en": "Fire & Drive",
    "desc_en": "Archetype of King of Wands (Fire & Drive): a clear signal to align your next move with intention."
  },
  {
    "id": 36,
    "img": "assets/cards/36.jpeg",
    "name_ru": "Туз Кубков",
    "sub_ru": "Любовь",
    "desc_ru": "Новые эмоции, исцеление, интуиция.",
    "name_en": "Ace of Cups",
    "sub_en": "Emotions & Love",
    "desc_en": "Archetype of Ace of Cups (Emotions & Love): a clear signal to align your next move with intention."
  },
  {
    "id": 37,
    "img": "assets/cards/37.jpeg",
    "name_ru": "Двойка Кубков",
    "sub_ru": "Союз",
    "desc_ru": "Партнёрство, взаимность, романтика.",
    "name_en": "Two of Cups",
    "sub_en": "Emotions & Love",
    "desc_en": "Archetype of Two of Cups (Emotions & Love): a clear signal to align your next move with intention."
  },
  {
    "id": 38,
    "img": "assets/cards/38.jpeg",
    "name_ru": "Тройка Кубков",
    "sub_ru": "Радость",
    "desc_ru": "Дружба, праздник, сообщество.",
    "name_en": "Three of Cups",
    "sub_en": "Emotions & Love",
    "desc_en": "Archetype of Three of Cups (Emotions & Love): a clear signal to align your next move with intention."
  },
  {
    "id": 39,
    "img": "assets/cards/39.jpeg",
    "name_ru": "Четверка Кубков",
    "sub_ru": "Апатия",
    "desc_ru": "Переоценка, скука, упущенные шансы.",
    "name_en": "Four of Cups",
    "sub_en": "Emotions & Love",
    "desc_en": "Archetype of Four of Cups (Emotions & Love): a clear signal to align your next move with intention."
  },
  {
    "id": 40,
    "img": "assets/cards/40.jpeg",
    "name_ru": "Пятерка Кубков",
    "sub_ru": "Потеря",
    "desc_ru": "Сожаление, горе, фокус на неудачах.",
    "name_en": "Five of Cups",
    "sub_en": "Emotions & Love",
    "desc_en": "Archetype of Five of Cups (Emotions & Love): a clear signal to align your next move with intention."
  },
  {
    "id": 41,
    "img": "assets/cards/41.jpeg",
    "name_ru": "Шестерка Кубков",
    "sub_ru": "Ностальгия",
    "desc_ru": "Воспоминания, невинность, гармония.",
    "name_en": "Six of Cups",
    "sub_en": "Emotions & Love",
    "desc_en": "Archetype of Six of Cups (Emotions & Love): a clear signal to align your next move with intention."
  },
  {
    "id": 42,
    "img": "assets/cards/42.jpeg",
    "name_ru": "Семерка Кубков",
    "sub_ru": "Иллюзии",
    "desc_ru": "Выборы, фантазии, рассеянность.",
    "name_en": "Seven of Cups",
    "sub_en": "Emotions & Love",
    "desc_en": "Archetype of Seven of Cups (Emotions & Love): a clear signal to align your next move with intention."
  },
  {
    "id": 43,
    "img": "assets/cards/43.jpeg",
    "name_ru": "Восьмерка Кубков",
    "sub_ru": "Уход",
    "desc_ru": "Поиск смысла, оставление прошлого.",
    "name_en": "Eight of Cups",
    "sub_en": "Emotions & Love",
    "desc_en": "Archetype of Eight of Cups (Emotions & Love): a clear signal to align your next move with intention."
  },
  {
    "id": 44,
    "img": "assets/cards/44.jpeg",
    "name_ru": "Девятка Кубков",
    "sub_ru": "Удовольствие",
    "desc_ru": "Желания сбываются, удовлетворение.",
    "name_en": "Nine of Cups",
    "sub_en": "Emotions & Love",
    "desc_en": "Archetype of Nine of Cups (Emotions & Love): a clear signal to align your next move with intention."
  },
  {
    "id": 45,
    "img": "assets/cards/45.jpeg",
    "name_ru": "Десятка Кубков",
    "sub_ru": "Счастье",
    "desc_ru": "Семья, эмоциональное изобилие.",
    "name_en": "Ten of Cups",
    "sub_en": "Emotions & Love",
    "desc_en": "Archetype of Ten of Cups (Emotions & Love): a clear signal to align your next move with intention."
  },
  {
    "id": 46,
    "img": "assets/cards/46.jpeg",
    "name_ru": "Паж Кубков",
    "sub_ru": "Чувствительность",
    "desc_ru": "Творчество, интуиция, эмоции.",
    "name_en": "Page of Cups",
    "sub_en": "Emotions & Love",
    "desc_en": "Archetype of Page of Cups (Emotions & Love): a clear signal to align your next move with intention."
  },
  {
    "id": 47,
    "img": "assets/cards/47.jpeg",
    "name_ru": "Рыцарь Кубков",
    "sub_ru": "Романтика",
    "desc_ru": "Приглашение, мечты, идеализм.",
    "name_en": "Knight of Cups",
    "sub_en": "Emotions & Love",
    "desc_en": "Archetype of Knight of Cups (Emotions & Love): a clear signal to align your next move with intention."
  },
  {
    "id": 48,
    "img": "assets/cards/48.jpeg",
    "name_ru": "Королева Кубков",
    "sub_ru": "Эмпатия",
    "desc_ru": "Забота, сострадание, эмоциональная глубина.",
    "name_en": "Queen of Cups",
    "sub_en": "Emotions & Love",
    "desc_en": "Archetype of Queen of Cups (Emotions & Love): a clear signal to align your next move with intention."
  },
  {
    "id": 49,
    "img": "assets/cards/49.jpeg",
    "name_ru": "Король Кубков",
    "sub_ru": "Баланс",
    "desc_ru": "Эмоциональный контроль, дипломатия.",
    "name_en": "King of Cups",
    "sub_en": "Emotions & Love",
    "desc_en": "Archetype of King of Cups (Emotions & Love): a clear signal to align your next move with intention."
  },
  {
    "id": 50,
    "img": "assets/cards/50.jpeg",
    "name_ru": "Туз Мечей",
    "sub_ru": "Ясность",
    "desc_ru": "Прорыв, правда, новый интеллект.",
    "name_en": "Ace of Swords",
    "sub_en": "Mind & Truth",
    "desc_en": "Archetype of Ace of Swords (Mind & Truth): a clear signal to align your next move with intention."
  },
  {
    "id": 51,
    "img": "assets/cards/51.jpeg",
    "name_ru": "Двойка Мечей",
    "sub_ru": "Нерешительность",
    "desc_ru": "Тупик, выбор, слепота.",
    "name_en": "Two of Swords",
    "sub_en": "Mind & Truth",
    "desc_en": "Archetype of Two of Swords (Mind & Truth): a clear signal to align your next move with intention."
  },
  {
    "id": 52,
    "img": "assets/cards/52.jpeg",
    "name_ru": "Тройка Мечей",
    "sub_ru": "Боль",
    "desc_ru": "Разрыв, предательство, страдание.",
    "name_en": "Three of Swords",
    "sub_en": "Mind & Truth",
    "desc_en": "Archetype of Three of Swords (Mind & Truth): a clear signal to align your next move with intention."
  },
  {
    "id": 53,
    "img": "assets/cards/53.jpeg",
    "name_ru": "Четверка Мечей",
    "sub_ru": "Отдых",
    "desc_ru": "Восстановление, медитация, пауза.",
    "name_en": "Four of Swords",
    "sub_en": "Mind & Truth",
    "desc_en": "Archetype of Four of Swords (Mind & Truth): a clear signal to align your next move with intention."
  },
  {
    "id": 54,
    "img": "assets/cards/54.jpeg",
    "name_ru": "Пятерка Мечей",
    "sub_ru": "Поражение",
    "desc_ru": "Конфликт, предательство, эгоизм.",
    "name_en": "Five of Swords",
    "sub_en": "Mind & Truth",
    "desc_en": "Archetype of Five of Swords (Mind & Truth): a clear signal to align your next move with intention."
  },
  {
    "id": 55,
    "img": "assets/cards/55.jpeg",
    "name_ru": "Шестерка Мечей",
    "sub_ru": "Переход",
    "desc_ru": "Выздоровление, движение от беды.",
    "name_en": "Six of Swords",
    "sub_en": "Mind & Truth",
    "desc_en": "Archetype of Six of Swords (Mind & Truth): a clear signal to align your next move with intention."
  },
  {
    "id": 56,
    "img": "assets/cards/56.jpeg",
    "name_ru": "Семерка Мечей",
    "sub_ru": "Обман",
    "desc_ru": "Стратегия, хитрость, кража.",
    "name_en": "Seven of Swords",
    "sub_en": "Mind & Truth",
    "desc_en": "Archetype of Seven of Swords (Mind & Truth): a clear signal to align your next move with intention."
  },
  {
    "id": 57,
    "img": "assets/cards/57.jpeg",
    "name_ru": "Восьмерка Мечей",
    "sub_ru": "Ограничения",
    "desc_ru": "Страх, ловушка, самосаботаж.",
    "name_en": "Eight of Swords",
    "sub_en": "Mind & Truth",
    "desc_en": "Archetype of Eight of Swords (Mind & Truth): a clear signal to align your next move with intention."
  },
  {
    "id": 58,
    "img": "assets/cards/58.jpeg",
    "name_ru": "Девятка Мечей",
    "sub_ru": "Тревога",
    "desc_ru": "Кошмары, вина, беспокойство.",
    "name_en": "Nine of Swords",
    "sub_en": "Mind & Truth",
    "desc_en": "Archetype of Nine of Swords (Mind & Truth): a clear signal to align your next move with intention."
  },
  {
    "id": 59,
    "img": "assets/cards/59.jpeg",
    "name_ru": "Десятка Мечей",
    "sub_ru": "Конец",
    "desc_ru": "Рухнувшие надежды, дно, перезапуск.",
    "name_en": "Ten of Swords",
    "sub_en": "Mind & Truth",
    "desc_en": "Archetype of Ten of Swords (Mind & Truth): a clear signal to align your next move with intention."
  },
  {
    "id": 60,
    "img": "assets/cards/60.jpeg",
    "name_ru": "Паж Мечей",
    "sub_ru": "Любопытство",
    "desc_ru": "Идеи, бдительность, наблюдательность.",
    "name_en": "Page of Swords",
    "sub_en": "Mind & Truth",
    "desc_en": "Archetype of Page of Swords (Mind & Truth): a clear signal to align your next move with intention."
  },
  {
    "id": 61,
    "img": "assets/cards/61.jpeg",
    "name_ru": "Рыцарь Мечей",
    "sub_ru": "Решимость",
    "desc_ru": "Действие, импульс, конфронтация.",
    "name_en": "Knight of Swords",
    "sub_en": "Mind & Truth",
    "desc_en": "Archetype of Knight of Swords (Mind & Truth): a clear signal to align your next move with intention."
  },
  {
    "id": 62,
    "img": "assets/cards/62.jpeg",
    "name_ru": "Королева Мечей",
    "sub_ru": "Независимость",
    "desc_ru": "Ясность ума, правда, границы.",
    "name_en": "Queen of Swords",
    "sub_en": "Mind & Truth",
    "desc_en": "Archetype of Queen of Swords (Mind & Truth): a clear signal to align your next move with intention."
  },
  {
    "id": 63,
    "img": "assets/cards/63.jpeg",
    "name_ru": "Король Мечей",
    "sub_ru": "Логика",
    "desc_ru": "Авторитет, интеллект, справедливость.",
    "name_en": "King of Swords",
    "sub_en": "Mind & Truth",
    "desc_en": "Archetype of King of Swords (Mind & Truth): a clear signal to align your next move with intention."
  },
  {
    "id": 64,
    "img": "assets/cards/64.jpeg",
    "name_ru": "Туз Пентаклей",
    "sub_ru": "Процветание",
    "desc_ru": "Новые возможности, богатство, здоровье.",
    "name_en": "Ace of Pentacles",
    "sub_en": "Wealth & Craft",
    "desc_en": "Archetype of Ace of Pentacles (Wealth & Craft): a clear signal to align your next move with intention."
  },
  {
    "id": 65,
    "img": "assets/cards/65.jpeg",
    "name_ru": "Двойка Пентаклей",
    "sub_ru": "Баланс",
    "desc_ru": "Адаптация, жонглирование, гибкость.",
    "name_en": "Two of Pentacles",
    "sub_en": "Wealth & Craft",
    "desc_en": "Archetype of Two of Pentacles (Wealth & Craft): a clear signal to align your next move with intention."
  },
  {
    "id": 66,
    "img": "assets/cards/66.jpeg",
    "name_ru": "Тройка Пентаклей",
    "sub_ru": "Мастерство",
    "desc_ru": "Сотрудничество, навыки, команда.",
    "name_en": "Three of Pentacles",
    "sub_en": "Wealth & Craft",
    "desc_en": "Archetype of Three of Pentacles (Wealth & Craft): a clear signal to align your next move with intention."
  },
  {
    "id": 67,
    "img": "assets/cards/67.jpeg",
    "name_ru": "Четверка Пентаклей",
    "sub_ru": "Контроль",
    "desc_ru": "Стабильность, жадность, безопасность.",
    "name_en": "Four of Pentacles",
    "sub_en": "Wealth & Craft",
    "desc_en": "Archetype of Four of Pentacles (Wealth & Craft): a clear signal to align your next move with intention."
  },
  {
    "id": 68,
    "img": "assets/cards/68.jpeg",
    "name_ru": "Пятерка Пентаклей",
    "sub_ru": "Нужда",
    "desc_ru": "Изоляция, бедность, потеря.",
    "name_en": "Five of Pentacles",
    "sub_en": "Wealth & Craft",
    "desc_en": "Archetype of Five of Pentacles (Wealth & Craft): a clear signal to align your next move with intention."
  },
  {
    "id": 69,
    "img": "assets/cards/69.jpeg",
    "name_ru": "Шестерка Пентаклей",
    "sub_ru": "Щедрость",
    "desc_ru": "Баланс давания/получения, помощь.",
    "name_en": "Six of Pentacles",
    "sub_en": "Wealth & Craft",
    "desc_en": "Archetype of Six of Pentacles (Wealth & Craft): a clear signal to align your next move with intention."
  },
  {
    "id": 70,
    "img": "assets/cards/70.jpeg",
    "name_ru": "Семерка Пентаклей",
    "sub_ru": "Оценка",
    "desc_ru": "Терпение, инвестиции, урожай.",
    "name_en": "Seven of Pentacles",
    "sub_en": "Wealth & Craft",
    "desc_en": "Archetype of Seven of Pentacles (Wealth & Craft): a clear signal to align your next move with intention."
  },
  {
    "id": 71,
    "img": "assets/cards/71.jpeg",
    "name_ru": "Восьмерка Пентаклей",
    "sub_ru": "Труд",
    "desc_ru": "Фокус, мастерство, усердие.",
    "name_en": "Eight of Pentacles",
    "sub_en": "Wealth & Craft",
    "desc_en": "Archetype of Eight of Pentacles (Wealth & Craft): a clear signal to align your next move with intention."
  },
  {
    "id": 72,
    "img": "assets/cards/72.jpeg",
    "name_ru": "Девятка Пентаклей",
    "sub_ru": "Роскошь",
    "desc_ru": "Независимость, самодостаточность.",
    "name_en": "Nine of Pentacles",
    "sub_en": "Wealth & Craft",
    "desc_en": "Archetype of Nine of Pentacles (Wealth & Craft): a clear signal to align your next move with intention."
  },
  {
    "id": 73,
    "img": "assets/cards/73.jpeg",
    "name_ru": "Десятка Пентаклей",
    "sub_ru": "Наследие",
    "desc_ru": "Семья, долгосрочный успех.",
    "name_en": "Ten of Pentacles",
    "sub_en": "Wealth & Craft",
    "desc_en": "Archetype of Ten of Pentacles (Wealth & Craft): a clear signal to align your next move with intention."
  },
  {
    "id": 74,
    "img": "assets/cards/74.jpeg",
    "name_ru": "Паж Пентаклей",
    "sub_ru": "Обучение",
    "desc_ru": "Амбиции, практичность, возможности.",
    "name_en": "Page of Pentacles",
    "sub_en": "Wealth & Craft",
    "desc_en": "Archetype of Page of Pentacles (Wealth & Craft): a clear signal to align your next move with intention."
  },
  {
    "id": 75,
    "img": "assets/cards/75.jpeg",
    "name_ru": "Рыцарь Пентаклей",
    "sub_ru": "Надёжность",
    "desc_ru": "Методичность, упорство, рутина.",
    "name_en": "Knight of Pentacles",
    "sub_en": "Wealth & Craft",
    "desc_en": "Archetype of Knight of Pentacles (Wealth & Craft): a clear signal to align your next move with intention."
  },
  {
    "id": 76,
    "img": "assets/cards/76.jpeg",
    "name_ru": "Королева Пентаклей",
    "sub_ru": "Практичность",
    "desc_ru": "Забота, изобилие, заботливость.",
    "name_en": "Queen of Pentacles",
    "sub_en": "Wealth & Craft",
    "desc_en": "Archetype of Queen of Pentacles (Wealth & Craft): a clear signal to align your next move with intention."
  },
  {
    "id": 77,
    "img": "assets/cards/77.jpeg",
    "name_ru": "Король Пентаклей",
    "sub_ru": "Успех",
    "desc_ru": "Безопасность, процветание, лидер.",
    "name_en": "King of Pentacles",
    "sub_en": "Wealth & Craft",
    "desc_en": "Archetype of King of Pentacles (Wealth & Craft): a clear signal to align your next move with intention."
  }
];
