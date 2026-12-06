import json
import random
import os
import asyncio
import datetime
import tempfile
from datetime import timezone, timedelta
from loguru import logger
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from vkbottle.bot import BotLabeler
from vkbottle import GroupEventType
import re

from modules.bot_init import bot
from ai_service import generate_text, clean_ai_json, sanitize_user_input
from ai.logic import get_last_generation_error
from prompts.rubrics import RUBRIC_PROMPTS
from cache import redis_client as redis
from database.autoposter import (
    get_daily_used_content, get_active_poll, close_poll,
    save_hidden_promo, save_active_poll,
    add_post_history, add_community_post
)
from database import get_user
from modules.utils.logic import (
    extract_russian_date, calculate_destiny_card, calculate_purpose_arcana,
    calculate_user_rank
)
from modules.utils.visual import generate_diagnosis_card, generate_card_history_image
from modules.utils.consts import (
    SKIN_VISUALS, SKIN_DISPLAY_NAMES, SKIN_SHORT_NAMES,
    SKIN_EMOJIS, HIDDEN_CIPHER_WORDS, ADMIN_ID
)
from modules.utils.photos import upload_wall_photo
from modules.utils.news import fetch_trending_news
from cards_data import get_card_data

# Интеллектуальный движок Gemini-Редактора (Интеллектуальная основа для глубокого анализа)
GEMINI_ASSISTANT_INSTRUCTION = (
    "ИНТЕЛЛЕКТУАЛЬНЫЙ ДВИЖОК И СИСТЕМНЫЙ КОНТЕКСТ РЕДАКТОРА (GEMINI-REDACTOR):\n"
    "Ты — гениальный главный редактор и мастер вирального сторителлинга.\n\n"
    "--- ДВУХСЛОЙНАЯ АРХИТЕКТУРА ИНТЕГРАЦИИ (КРИТИЧЕСКОЕ ТРЕБОВАНИЕ) ---\n"
    "1. ПЕРВЫЙ СЛОЙ (Gemini-Редактор): Ты используешь глубокую логику, психологические триггеры, "
    "построение цепляющего сторителлинга и раскрытие сути без лишней воды.\n"
    "2. ВТОРОЙ СЛОЙ (Исполнитель/Персонаж): Поверх этой глубокой логики ты накладываешь маску выбранного персонажа (его уникальные фразы, ToV и характер).\n"
    "3. ТЕХНИЧЕСКИЙ ВЫВОД (ФИНАЛЬНЫЙ ФИЛЬТР): При формировании итогового текста ты обязан ЖЕСТКО соблюдать правила форматирования ВК и Анти-Таро:\n"
    "   - СТРОЖАЙШЕ ЗАПРЕЩЕНО использовать Markdown (никаких **, # в начале строк, списков и таблиц в стиле Markdown).\n"
    "   - Обязательно сохраняй атмосферные эмодзи персонажей (🔮, 🕯, 🌙, 👁) для создания мистической атмосферы.\n"
    "   - ХУК (ПЕРВЫЕ ДВЕ СТРОКИ, до 150 символов): Обязан сразу цеплять в мобильной ленте до кнопки «Показать полностью»: [Интрига / Неочевидный факт] + [Личная боль / Любопытство]. Избегай абстрактных вступлений!\n"
    "   - ДРОБЛЕНИЕ ТЕКСТА: Разделяй текст на короткие абзацы — строго по 1-2 предложения с пустой строкой между ними, чтобы текст легко читался со смартфона.\n"
    "   - КОНЦОВКА: В самом конце поста сделай сильный вывод или открытый жизненный вопрос, на который хочется ответить в комментариях. Органично вплетай в Tone of Voice персонажа. Категорически запрещено добавлять ссылки и фразы вроде 'подпишись', 'переходи по ссылке' или 'напиши в личку'.\n"
    "   - Разделяй абзацы исключительно пустой строкой.\n"
    "   - Ответ верни СТРОГО в указанном JSON-формате.\n"
    "   - КРИТИЧЕСКИЙ ЗАПРЕТ НА ЧЕРНЫЕ ТЕМЫ И ТЯЖЕЛЫЕ МЕТАФОРЫ: Категорически запрещено упоминать любые военные или геополитические действия (СВО, БПЛА, прилеты, взрывы, обстрелы, конфликт, санкции), имена политиков (Трамп, Байден, Путин и т.д.) и использовать тяжелые тревожные метафоры ('стальные птицы смерти', 'струны гильотины', 'агония мира', 'апокалипсис', 'запах гари', 'кровь на асфальте').\n"
)

# Загрузка тем и персонажей
CONTENT_PATH = "data/content_core.json"
GROUP_ID = int(os.environ.get("GROUP_ID", "219181948"))

RUBRIC_NAMES = {
    "PROVOCATION": "ПРОВОКАЦИЯ",
    "MYTH_BUST": "РАЗРУШЕНИЕ МИФОВ",
    "BATTLE": "БИТВА АРХЕТИПОВ",
    "PRACTICUM": "ПРАКТИКУМ",
    "SUPPORT": "САКРАЛЬНАЯ ПОДДЕРЖКА",
    "FACT": "МИСТИЧЕСКИЙ ФАКТ",
    "POLL": "ИНТЕРАКТИВНЫЙ ОПРОС",
    "NEWS_BREAKDOWN": "РАЗБОР ИНФОПОВОДА",
    "STAR_SYNASTRY": "ЗВЕЗДНЫЙ РАЗБОР",
    "TREND_WATCH": "ТРЕНД-АНАЛИЗ",
    "CARD_HISTORY": "ИСТОРИЯ АРКАНА",
    "SACRED_SCIENCE": "САКРАЛЬНАЯ НАУКА",
    "DREAM_DECODING": "ХРОНИКИ СНОВ",
    "PALM_CHRONICLES": "ТАЙНЫ ХИРОМАНТИИ",
    "KARMA_STORY": "КАРМИЧЕСКАЯ ХРОНИКА",
    "CHAKRA_FLOW": "ПОТОКИ ЧАКР",
    "SACRED_RITUAL": "САКРАЛЬНЫЙ РИТУАЛ",
    "REVELATION": "ОТКРОВЕНИЕ"
}

labeler = BotLabeler()

# ==================== САКРАЛЬНЫЙ ПУЛ И ЦИКЛИЧЕСКАЯ ОЧЕРЕДЬ ====================

async def get_remaining_rubrics_pool() -> list:
    """Возвращает список оставшихся рубрик в текущем цикле из Redis."""
    try:
        val = await redis.get("autopost_pool:remaining")
        if val:
            decoded = val.decode() if isinstance(val, bytes) else val
            pool = json.loads(decoded)
            if isinstance(pool, list) and pool:
                valid_pool = [r for r in pool if r in RUBRIC_NAMES]
                if valid_pool:
                    return valid_pool
    except Exception as e:
        logger.error(f"Ошибка получения пула рубрик из Redis: {e}")

    return await reset_rubrics_pool()

async def reset_rubrics_pool() -> list:
    """Инициализирует/сбрасывает пул всеми 18 рубриками."""
    pool = list(RUBRIC_NAMES.keys())
    try:
        await redis.set("autopost_pool:remaining", json.dumps(pool))
        logger.info(f"🔄 Сакральный круг замкнулся. Пул рубрик инициализирован заново: {pool}")
    except Exception as e:
        logger.error(f"Ошибка сохранения пула рубрик в Redis: {e}")
    return pool

async def save_rubrics_pool(pool: list):
    """Сохраняет текущий пул рубрик в Redis."""
    try:
        await redis.set("autopost_pool:remaining", json.dumps(pool))
    except Exception as e:
        logger.error(f"Ошибка сохранения пула рубрик в Redis: {e}")

async def pull_next_rubric() -> str:
    """Берет рубрику из пула с весом по кликабельности (CTR).

    Данные post_clicks собирались, но не использовались (аудит 2026-11):
    теперь сильные рубрики (топ по средним кликам за 45 дней) получают x3
    к вероятности, слабые - x1. Нет статистики - обычный случайный выбор.
    """
    pool = await get_remaining_rubrics_pool()
    if not pool:
        pool = await reset_rubrics_pool()

    rubric = None
    try:
        from database.autoposter import get_rubric_ctr_stats

        stats = await get_rubric_ctr_stats(days=45)
        if stats and len(stats) >= 6:
            avg_all = sum(stats.values()) / len(stats)
            weights = []
            for r in pool:
                rub_avg = stats.get(r)
                if rub_avg is None:
                    weights.append(1.0)  # нет данных - базовый вес
                elif rub_avg >= avg_all * 1.3:
                    weights.append(3.0)  # сильная рубрика
                elif rub_avg >= avg_all * 0.7:
                    weights.append(2.0)  # нормальная
                else:
                    weights.append(1.0)  # слабая
            rubric = random.choices(pool, weights=weights, k=1)[0]
            logger.info(f"🔮 CTR-взвешенный выбор: {rubric} (средние клики по рубрикам: "
                        + ", ".join(f"{k}={v:.1f}" for k, v in sorted(stats.items(), key=lambda x: -x[1])[:5]) + ")")
    except Exception as e:
        logger.error(f"Ошибка CTR-взвешивания, обычный выбор: {e}")

    if not rubric:
        rubric = random.choice(pool)
    pool.remove(rubric)
    await save_rubrics_pool(pool)
    logger.info(f"🔮 Из пула выбрана рубрика: {rubric}. Осталось в пуле: {len(pool)} рубрик.")
    return rubric


# Серийники (аудит 2026-11): по понедельникам выходит очередная часть арки
SERIES_ARCS = [
    {
        "theme": "Неделя Тени",
        "parts": [
            "Знакомство с Тенью: что твоя тень скрывает от тебя самого",
            "Как Тень саботирует твои деньги и отношения",
            "Три знака, что Тень управляет тобой прямо сейчас",
            "Ритуал встречи с Тенью: безопасный первый шаг",
            "Интеграция: когда Тень становится союзником",
        ],
    },
    {
        "theme": "Аркан за арканом: путь героя",
        "parts": [
            "Шут: почему старт без гарантий - единственно верный",
            "Маг и Жрица: воля против интуиции",
            "Влюбленные и Колесница: выбор, который все меняет",
            "Отшельник и Колесо Фортуны: одиночество как точка роста",
            "Мир: как душа проходит полный цикл",
        ],
    },
    {
        "theme": "Деньги и звёзды",
        "parts": [
            "Почему энергия утекает до зарплаты: три кармических дыры",
            "2-й дом: твой личный код изобилия",
            "Табу на бедность: фразы, которые блокируют поток",
            "Ритуал притока: настройка канала изобилия",
            "Протокол удержания: как не слить внезапно пришедшее",
        ],
    },
]


def _redis_int(raw) -> int:
    if raw is None:
        return 0
    if isinstance(raw, bytes):
        raw = raw.decode()
    try:
        return int(raw)
    except (ValueError, TypeError):
        return 0


async def take_series_slot():
    """Понедельник = день сериала. Возвращает (arc, part_idx, part_text) или None."""
    now = datetime.datetime.now(datetime.timezone.utc)
    if now.weekday() != 0:  # Monday
        return None
    try:
        got_slot = await redis.set("series:slot_taken", "1", ex=172800, nx=True)
        if not got_slot:
            return None  # на этой неделе сериал уже вышел
        arc_idx = _redis_int(await redis.get("series:arc")) % len(SERIES_ARCS)
        part_idx = _redis_int(await redis.get("series:part")) % 5
        await redis.set("series:part", part_idx + 1)
        if part_idx >= 4:
            # арка пройдена - переходим к следующей
            await redis.set("series:arc", (arc_idx + 1) % len(SERIES_ARCS))
            await redis.set("series:part", 0)
        arc = SERIES_ARCS[arc_idx]
        return arc, part_idx, arc["parts"][part_idx]
    except Exception as e:
        logger.error(f"Ошибка слота сериала: {e}")
        return None

async def draw_fallback_rubric(failed_rubric: str) -> str:
    """
    Если выбранная новостная рубрика дала сбой, возвращаем её обратно в пул
    и выбираем любую другую доступную рубрику.
    """
    pool = await get_remaining_rubrics_pool()
    if failed_rubric not in pool:
        pool.append(failed_rubric)

    alternatives = [r for r in pool if r != failed_rubric]
    if not alternatives:
        await reset_rubrics_pool()
        pool = await get_remaining_rubrics_pool()
        alternatives = [r for r in pool if r != failed_rubric]
        if not alternatives:
            alternatives = pool

    chosen = random.choice(alternatives)
    if chosen in pool:
        pool.remove(chosen)
    await save_rubrics_pool(pool)
    logger.warning(f"⚠️ Фолбэк: вместо зафейленной {failed_rubric} выбрана {chosen}. Пул сохранен.")
    return chosen

# ==============================================================================

@labeler.raw_event(GroupEventType.WALL_POST_NEW, dataclass=dict)
async def ignore_self_wall_posts(event: dict):
    """
    Защита от самопостинга: игнорируем события о новых постах,
    если они созданы самим сообществом.
    """
    obj = event.get("object", {})
    try:
        from_id = int(obj.get("from_id", 0))
    except (ValueError, TypeError):
        from_id = 0

    if from_id == -GROUP_ID:
        return

@labeler.raw_event(GroupEventType.WALL_REPLY_NEW, dataclass=dict)
async def handle_diagnosis_comment(event: dict):
    """
    Интерактив «Вскрытие»: ответ на комментарий с датой рождения.
    """
    obj = event.get("object", {})
    text = obj.get("text", "")
    try:
        from_id = int(obj.get("from_id", 0))
        post_id = int(obj.get("post_id", 0))
        comment_id = int(obj.get("id", 0))
    except (ValueError, TypeError):
        return

    if from_id <= 0: return # Игнорируем группы и пустые ID

    birth_date = extract_russian_date(text)

    # Проверка, что дата является основой сообщения (не слишком длинный текст и дата присутствует)
    if birth_date and len(text.strip()) < 50:
        # Анти-фрод (аудит 2026-11): спамер с датами в комментариях монополизировал
        # глобальные 15 RPM и блокировал платных юзеров. Лимит: 1 разбор/час/юзер
        try:
            if not await redis.set(f"comment_ai:{from_id}", "1", ex=3600, nx=True):
                logger.info(f"Comment AI limit for {from_id} - skip (1/час)")
                return
        except Exception:
            pass

        s_text = sanitize_user_input(text)
        logger.info(f"Получен запрос на вскрытие от {from_id} под постом {post_id}: {birth_date}")

        # Получаем имя пользователя из ВК
        try:
            vk_users = await bot.api.users.get(user_ids=[from_id])
            user_name = vk_users[0].first_name if vk_users else "Адепт"
        except Exception:
            user_name = "Адепт"

        # ПОЛУЧЕНИЕ ПРИВЯЗАННОГО ПЕРСОНАЖА ИЗ REDIS
        try:
            target_skin = await redis.get(f"post_skin:{post_id}")
            if target_skin:
                target_skin = target_skin.decode() if isinstance(target_skin, bytes) else target_skin
                logger.info(f"Для поста {post_id} найден привязанный персонаж: {target_skin}")
            else:
                target_skin = random.choice(list(SKIN_DISPLAY_NAMES.keys()))
                logger.info(f"Персонаж для поста {post_id} не найден в кэше, выбран рандомный: {target_skin}")
        except Exception as e:
            logger.error(f"Ошибка получения скина из Redis: {e}")
            target_skin = "olesya"

        main_arcana = calculate_destiny_card(birth_date)
        purpose_arcana = calculate_purpose_arcana(birth_date)

        user = await get_user(from_id)

        if user:
            level, _ = calculate_user_rank(user)
            active_skin_id = user.get("active_skin", "olesya")
            active_skin_name = SKIN_DISPLAY_NAMES.get(active_skin_id, active_skin_id)

            user_context = (
                f"Адепт: {user_name}, Уровень: {level}, Активный персонаж: {active_skin_name}. "
                f"Главный Аркан Судьбы: {main_arcana}, Аркан Предназначения: {purpose_arcana}."
            )
        else:
            user_context = (
                f"Адепт: {user_name} (не зарегистрирован). "
                f"Главный Аркан Судьбы: {main_arcana}, Аркан Предназначения: {purpose_arcana}."
            )

        prompt = (
            f"Проведи мгновенный нумерологический разбор («Откровение») адепта на основе его Арканов: {user_context}. "
            f"Пользователь также написал: <user_input>{s_text}</user_input>. "
            f"Твой ответ должен быть максимально ядовитым, жестким и психологически точным «диагнозом» его текущего состояния. "
            f"Бей по теневым сторонам именно этих Арканов ({main_arcana} и {purpose_arcana}). "
            "Помни: инструменты (цифры, арканы) безупречны, проблема всегда в кармических блоках и лени самого пользователя. "
            "Используй стиль Анти-Таро: цинизм, никакой пощады, метафоры звездной карты и кармических узлов. "
            f"ОБЯЗАТЕЛЬНО упомяни цифры Арканов ({main_arcana} и {purpose_arcana}) в тексте разбора. "
            "В САМОМ КОНЦЕ разбора ОБЯЗАТЕЛЬНО задай короткий встречный провокационный вопрос по его Аркану, "
            "чтобы втянуть его в споры и заставить ответить повторно (например: «Узнаешь свою тень по 15 Аркану, или снова скажешь, что обстоятельства виноваты?»). "
            "Объем: 2-3 хлестких предложения. Без приветствий."
        )

        diagnosis = await generate_text(prompt, skin=target_skin, is_background=True)
        if diagnosis and diagnosis != "ERROR_RPM_LIMIT":
            # Принудительная очистка
            diagnosis = diagnosis.replace("\\n", "\n").replace("—", "-").replace("*", "")

            final_message = f"[id{from_id}|{user_name}], {diagnosis}"

            if not user:
                cta = "\n\nЭто лишь малая искра твоего истинного величия. Чтобы получить полный сакральный разбор, сонастроить жизненные потоки и забрать путеводитель по судьбе, нажми кнопку \"Написать сообществу\" и отправь команду \"Старт\"."
                final_message += cta

            try:
                await bot.api.wall.create_comment(
                    owner_id=-GROUP_ID,
                    post_id=post_id,
                    reply_to_comment=comment_id,
                    message=final_message
                )
            except Exception as e:
                logger.error(f"Ошибка при ответе на комментарий: {e}")

def load_content():
    with open(CONTENT_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


MIN_POST_LENGTH = 300

AI_CLICHES = [
    "в современном мире", "в заключение", "не секрет, что",
    "стоит отметить", "в наши дни", "в наше время",
    "давайте разберемся", "день за днем",
]

_last_autopost_error: str | None = None


def get_last_autopost_error() -> str | None:
    """Возвращает причину последней отмены автопостинга."""
    return _last_autopost_error


def _normalize_post_text(text: str) -> str:
    """Нормализует переносы строк и очищает текст поста от хэштегов."""
    if not text:
        return ""
    normalized = text.replace("\\n", "\n")
    normalized = re.sub(r"#\w+", "", normalized).replace("#", "")
    return "\n".join(line.strip() for line in normalized.split("\n")).strip()


def _check_quality_gate(text: str) -> tuple[bool, str]:
    """Проверяет качество поста и возвращает (passed, reason)."""
    stripped = (text or "").strip()
    if len(stripped) < MIN_POST_LENGTH:
        return False, f"длина текста {len(stripped)} < {MIN_POST_LENGTH}"
    low = stripped.lower()
    for cliche in AI_CLICHES:
        if cliche in low:
            return False, f"найдено клише: '{cliche}'"
    newline_count = stripped.count("\n")
    if newline_count < 2:  # нет абзацной структуры
        return False, f"мало абзацев (переносов строки: {newline_count} < 2)"
    # Переспам эмодзи (игнорируем variation selectors FE00-FE0F и ZWJ 200D)
    emoji_count = sum(
        1
        for ch in stripped
        if ord(ch) > 0x2190 and not (0xFE00 <= ord(ch) <= 0xFE0F) and ord(ch) != 0x200D
    )
    if emoji_count > 18:
        return False, f"слишком много эмодзи ({emoji_count} > 18)"
    return True, "ok"


def _passes_quality_gate(text: str) -> bool:
    """Гейт качества поста (обертка над _check_quality_gate)."""
    passed, _ = _check_quality_gate(text)
    return passed

async def generate_post(is_morning: bool = True, forced_rubric: str = None, forced_skin: str = None):
    global _last_autopost_error
    _last_autopost_error = None
    content = load_content()
    skin_ids = list(content["TONES"].keys())
    topics_by_category = content["TOPICS"]
    news_context = ""

    # 1. Получаем список недавно использованного контента за 72ч
    used_skins, used_topics, used_rubrics = await get_daily_used_content()

    # 2. Проверка активного опроса (результаты вчерашнего голосования)
    forced_topic = None
    active_poll = await get_active_poll()
    if active_poll:
        try:
            res = await bot.api.request("polls.getById", {
                "owner_id": active_poll["owner_id"],
                "poll_id": active_poll["poll_id"]
            })
            # FIX (аудит 2026-11-10): polls.getById возвращает объект (или envelope
            # {"response": {...}}), а не список - проверка isinstance(res, list)
            # всегда была False и голосования молча игнорировались
            poll_data = None
            if isinstance(res, dict):
                poll_data = res.get("response") if isinstance(res.get("response"), dict) else res
            elif isinstance(res, list) and res:
                poll_data = res[0]
            if poll_data and poll_data.get("answers"):
                winner = max(poll_data["answers"], key=lambda a: a.get("votes", 0))
                forced_topic = winner.get("text")
                logger.info(f"Тема выбрана пользователями через опрос: {forced_topic}")
        except Exception as e:
            logger.error(f"Не удалось получить результаты опроса: {e}")
            forced_topic = active_poll["topic_name"]

        await close_poll(active_poll["id"])

    # Собираем все доступные темы
    all_available_topics = []
    for cat, t_list in topics_by_category.items():
        for t in t_list:
            if t not in used_topics:
                all_available_topics.append((cat, t))

    if forced_topic:
        category = "Голосование"
        topic = forced_topic
    elif all_available_topics:
        category, topic = random.choice(all_available_topics)
    else:
        category, topic = random.choice([(c, t) for c, ts in topics_by_category.items() for t in ts])

    # Выбор персонажа (исключая использованных за 24ч)
    if forced_skin:
        skin_id = forced_skin
    else:
        available_skins = [s for s in skin_ids if s not in used_skins]
        if not available_skins:
            available_skins = skin_ids
        skin_id = random.choice(available_skins)
    skin_name = SKIN_DISPLAY_NAMES.get(skin_id, skin_id)

    # Выбор рубрики
    if forced_rubric:
        rubric = forced_rubric
    else:
        rubric = await pull_next_rubric()

    # Обработка новостных рубрик и фолбэк
    if rubric in ["NEWS_BREAKDOWN", "STAR_SYNASTRY", "TREND_WATCH"]:
        news_list = await fetch_trending_news()
        if not news_list:
            logger.warning(f"⚠️ Не удалось получить новости для {rubric}, выполняем фолбэк...")
            rubric = await draw_fallback_rubric(rubric)
            if rubric in ["NEWS_BREAKDOWN", "STAR_SYNASTRY", "TREND_WATCH"]:
                # Если выбранная на замену рубрика тоже новостная, пробуем стянуть новости еще раз
                news_list = await fetch_trending_news()
                if not news_list:
                    # Сверхжесткий фолбэк на гарантированно не-новостную из оставшихся или просто случайную
                    pool = await get_remaining_rubrics_pool()
                    non_news = [r for r in pool if r not in ["NEWS_BREAKDOWN", "STAR_SYNASTRY", "TREND_WATCH"]]
                    if not non_news:
                        non_news = [r for r in RUBRIC_NAMES.keys() if r not in ["NEWS_BREAKDOWN", "STAR_SYNASTRY", "TREND_WATCH"]]
                    rubric = random.choice(non_news)
                    logger.warning(f"⚠️ Сверхжесткий фолбэк на ненавостную рубрику: {rubric}")

        if rubric in ["NEWS_BREAKDOWN", "STAR_SYNASTRY", "TREND_WATCH"] and news_list:
            selected_news = news_list[:7]
            topic = f"Анализ актуальных инфоповодов ({len(selected_news)} новостей)"
            news_context = "\n".join([f"НОВОСТЬ {i+1}: {n['title']}\nФАКТУРА: {n['description']}" for i, n in enumerate(selected_news)])
            category = "Новости"
            tones = ["Эмоциональный разбор", "Высоковибрационный хайп", "Циничный инсайд"]
        else:
            if rubric in ["SUPPORT", "FACT", "POLL", "CARD_HISTORY", "SACRED_SCIENCE", "DREAM_DECODING", "PALM_CHRONICLES", "KARMA_STORY", "CHAKRA_FLOW", "SACRED_RITUAL"]:
                tones = ["Психологическое сочувствие", "Глубокий экспертный инсайт"]
            else:
                tones = ["Жесткий цинизм", "Дерзкая провокация"]
    else:
        if rubric in ["SUPPORT", "FACT", "POLL", "CARD_HISTORY", "SACRED_SCIENCE", "DREAM_DECODING", "PALM_CHRONICLES", "KARMA_STORY", "CHAKRA_FLOW", "SACRED_RITUAL"]:
            tones = ["Психологическое сочувствие", "Глубокий экспертный инсайт"]
        else:
            tones = ["Жесткий цинизм", "Дерзкая провокация"]

    tone = random.choice(tones)

    # Инициализация параметров для CARD_HISTORY
    card_id = None
    card_name = None
    if rubric == "CARD_HISTORY":
        card_id = random.randint(0, 77)
        card_data = get_card_data(card_id)
        card_name = card_data.get("name", "Шут")
        category = "Карты Таро"
        topic = f"История Аркана {card_name}"
        logger.info(f"Выбран случайный Аркан для CARD_HISTORY: {card_name} (ID: {card_id})")

    # Принадлежность к научно-популярным/аналитическим рубрикам золотого стандарта (4 абзаца)
    is_targeted = rubric in ["SACRED_SCIENCE", "DREAM_DECODING", "PALM_CHRONICLES", "FACT", "KARMA_STORY", "CHAKRA_FLOW"]

    # СЕТКА ЭЗОТЕРИЧЕСКИХ ДИАГНОЗОВ (ВЕКТОРЫ А, Б, В, Г)
    if rubric == "CARD_HISTORY" or is_targeted:
        vector_instruction = (
            "КРИТИЧЕСКОЕ ТРЕБОВАНИЕ К АНАЛИЗУ:\n"
            "Поскольку этот пост является познавательным, историческим и исследовательским, тебе КАТЕГОРИЧЕСКИ ЗАПРЕЩЕНО накладывать "
            "деструктивные векторы поведения на читателя, искать у него психологические патологии, грехи, обвинять его в лени или прокрастинации, "
            "или давить на него! Читатель — твой увлеченный слушатель и исследователь тайн космоса, а не объект нападения. "
            "Сфокусируйся на глубоком, захватывающем и воодушевляющем раскрытии архетипа, законов Вселенной, истории символов или научных метафор."
        )
    else:
        # Случайный выбор гарантирует 25% вероятность для каждого вектора, включая Вектор Г (Фантазии)
        vector_choice = random.choice(["A", "B", "C", "D"])
        vector_descriptions = {
            "A": "Вектор А (Хаос): Человек делает слишком много пустых, суетливых действий, сливая энергию космоса на ментальный шум вместо точечного удара.",
            "B": "Вектор Б (Страх силы): Человек готов действовать, но блокирует свой потенциал, потому что боится масштаба собственной личности и ответственности перед своей судьбой.",
            "C": "Вектор В (Застой интеллекта): Человек ушел в глухой ментальный анализ, пытается все просчитать головой и полностью заглушил голос вселенной и интуиции.",
            "D": "Вектор Г (Фантазии): Человек уходит в пустые медитации, иллюзии, мечтания и пассивные ожидания чуда без реальных действий."
        }
        vector_instruction = (
            f"КРИТИЧЕСКОЕ ТРЕБОВАНИЕ К ПСИХОЛОГИЧЕСКОМУ АНАЛИЗУ:\n"
            f"В этом посте ты обязан препарировать деструктивное поведение читателя строго через призму следующего вектора:\n"
            f"{vector_descriptions[vector_choice]}\n"
            f"СТРОЖАЙШЕ ЗАПРЕЩЕНО сводить проблему к банальной лени, ленивости или прокрастинации. "
            f"Покажи глубокое понимание этого деструктивного вектора и дай его детальный разбор в ToV нашего проекта."
        )

    # СЕРИЙНИКИ (аудит 2026-11): по понедельникам - очередная часть арки.
    # Перекрывает тему и векторы: тон увлеченного рассказчика, без нападок.
    series_info = await take_series_slot()
    if series_info and not forced_rubric:
        _arc, _part_idx, _part_text = series_info
        category = "Сериал"
        topic = f"{_arc['theme']}. {_part_text}"
        tone = random.choice(["Психологическое сочувствие", "Глубокий экспертный инсайт"])
        is_targeted = True
        vector_instruction = (
            "КРИТИЧЕСКОЕ ТРЕБОВАНИЕ: этот пост - часть обучающего сериала. "
            "Тон - увлеченного рассказчика, раскрывающего тему глубоко и воодушевляюще, без нападок на читателя. "
            f"Это часть {_part_idx + 1} из 5 цикла «{_arc['theme']}». "
            + ("" if _part_idx >= 4 else "В САМОМ КОНЦЕ добавь одну строку-тизер: «Продолжение - в понедельник.» ")
        )
        logger.info(f"📚 Серийник: часть {_part_idx + 1}/5 - {topic}")

    # ГЕНЕРАЦИЯ СКРЫТОГО ШИФРА (20% шанс)
    has_promo = random.random() < 0.2
    hidden_code = None
    energy_reward = 0
    cipher_instruction = ""
    if has_promo:
        cipher_base = random.choice(HIDDEN_CIPHER_WORDS)
        cipher_num = random.randint(100, 999)
        hidden_code = f"{cipher_base}-{cipher_num}"
        energy_reward = random.randint(50, 200)

        # FIX (аудит 2026-11-10): в БД код сохраняется в post_to_vk ПОСЛЕ успешной
        # публикации (раньше - здесь, до всех точек abort, оставляя сироты в hidden_promos)
        logger.info(f"Сгенерирован скрытый шифр для поста: {hidden_code} на {energy_reward} ✨")

        cipher_masks = [
            f"как кармический узел или блок (например: 'энергия заблокирована в {hidden_code}')",
            f"как сакральный номер в реестре судеб (например: 'твой индекс в звездной карте - {hidden_code}')",
            f"как мистическую частоту или код доступа (например: 'ключ к переходу - {hidden_code}')",
            f"как количество накопленных грехов или очков кармы (например: 'счетчик тени замер на {hidden_code}')",
            f"как зашифрованное время или координату (например: 'встречаемся в точке {hidden_code}')",
            f"как индекс уровня хайпа или аномалии (например: 'уровень шума в эфире - {hidden_code}')",
            f"как номер старого архивного дела (например: 'согласно протоколу {hidden_code}')"
        ]
        chosen_mask = random.choice(cipher_masks)

        if is_targeted:
            cipher_instruction = (
                f"КРИТИЧЕСКОЕ ЗАДАНИЕ (ШИФР): Вшей в текст поста скрытый игровой шифр: {hidden_code}. "
                f"Вплети его {chosen_mask}. "
                "Инструкция по интеграции: Код должен быть написан именно так: КАПСОМ, латиницей, через дефис. "
                "НЕ выплевывай его сухим текстом в конце или в начале. "
                f"Ты обязан органично внедрить его СТРОГО во второй или третий абзац твоего 4-абзацного текста. "
                "Он должен выглядеть как естественная часть фразы или тайное знание, "
                "абсолютно не нарушая визуальную целостность 4-абзацной структуры."
            )
        else:
            cipher_instruction = (
                f"КРИТИЧЕСКОЕ ЗАДАНИЕ: Вшей в текст поста скрытый игровой шифр: {hidden_code}. "
                f"Подай его как конкретный маркер искажения частоты или кармический узел в звездной карте судьбы читателя. "
                f"Вплети его {chosen_mask}. "
                "Инструкция по интеграции: НЕ выплевывай его сухим текстом в конце или в начале. "
                f"Органично вплети его в сакральное повествование, чтобы он выглядел как естественная часть фразы "
                f"или тайное знание (например: «...тот самый шифр {hidden_code}, открывающий врата...» или «...искажение на частоте {hidden_code}...»). "
                "Он НЕ должен быть в конце или начале. Он должен быть органично вшит в середину одного из абзацев. "
                "Код должен быть написан именно так: КАПСОМ, латиницей, через дефис. "
                "НЕ делай на нем акцент, он должен выглядеть как естественная часть повествования."
            )
    else:
        cipher_instruction = "Скрытый игровой шифр в этом посте использовать НЕ нужно. Не упоминай никакие коды или шифры."

    # Логика Битвы Архетипов
    opponent_id = ""
    opponent_name = ""
    if rubric == "BATTLE":
        opponents = [s for s in skin_ids if s != skin_id]
        opponent_id = random.choice(opponents)
        opponent_name = SKIN_DISPLAY_NAMES.get(opponent_id, opponent_id)

    logger.info(f"Генерация поста: {rubric}, персонаж {skin_id}, tema '{topic}'")

    # Получаем текущую дату по Europe/Moscow (MSK UTC+3)
    tz_msk = timezone(timedelta(hours=3))
    now = datetime.datetime.now(tz_msk)
    days_of_week = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]
    current_day = days_of_week[now.weekday()]
    current_date_str = now.strftime("%d.%m.%Y")

    # Рандомизация структуры для борьбы с «одной схемой»
    jitter_caps = random.choice(["используй КАПС для акцентов на 3-5 ключевых словах", "используй КАПС только для финального вывода", "используй КАПС для выделения системных терминов"])

    # Формирование специфических инструкций под рубрику
    rubric_instruction = RUBRIC_PROMPTS.get(rubric, "")
    if rubric == "BATTLE":
        rubric_instruction = rubric_instruction.replace("твоим оппонентом", opponent_name)
    elif rubric in ["NEWS_BREAKDOWN", "STAR_SYNASTRY", "TREND_WATCH"]:
        news_select_prompt = (
            "ИНСТРУКЦИЯ ПО ВЫБОРУ НОВОСТИ: Ниже предложен список из нескольких свежих новостей. "
            "Внимательно изучи их и ВЫБЕРИ СТРОГО 1 САМУЮ ТРИГГЕРНУЮ, массовую и обсуждаемую новость "
            "(в сферах психологии, денег, технологий, поп-культуры или социальных феноменов) "
            "для твоего глубокого разбора в посте. Категорически запрещено пытаться объединить все новости в один пост!\n\n"
        )
        rubric_instruction = news_select_prompt + f"СВОДКА НОВОСТЕЙ ДЛЯ РАЗБОРА:\n{news_context}\n\n" + rubric_instruction
    elif rubric == "CARD_HISTORY":
        rubric_instruction = f"ВЫПУСК ПОСВЯЩЕН АРКАНУ: {card_name} (ID/номер {card_id}).\n\n" + rubric_instruction

    is_sunday = False

    # Глобальные запрещенные ИИ-фразы
    ai_phrases_instruction = (
        "ЗАПРЕЩЕННЫЕ ИИ-ФРАЗЫ (КРИТИЧЕСКОЕ ТРЕБОВАНИЕ): СТРОЖАЙШЕ ЗАПРЕЩЕНО использовать клише и паразиты вроде: "
        "\"В этой статье мы...\", \"Важно отметить\", \"В заключение\", \"Мир не стоит на месте\", "
        "\"Давайте разберемся\", \"Давайте окунемся в мир\", \"Важно помнить, что...\". "
        "Пиши так, будто текст пишет живой, выдающийся, эрудированный человек, без единого намека на шаблонный ИИ-бред."
    )

    # Инструкция по динамической концовке (ФИЛОСОФСКАЯ ТОЧКА БЕЗ CTA)
    dynamic_cta_instruction = (
        "КРИТИЧЕСКОЕ ТРЕБОВАНИЕ ДЛЯ КОНЦОВКИ (СТРОГО СОБЛЮДАТЬ): "
        "В самый конец поста сгенерируй глубокую, красивую экзистенциальную или философскую мысль, подводящую итог размышлениям. "
        "Она должна идеально подстраиваться под текущую тему разбора и твоего персонажа. "
        "Текст концовки должен быть максимально спрессованным, плотным, эзотерическим/психологическим и глубоким в ToV «Анти-Таро». "
        "Никаких призывов к действию (например: 'подпишись', 'перейди по ссылке', 'напиши в личку' или 'поделись в комментариях'), никаких ссылок, никаких банальностей и токсичности."
    )

    if is_targeted:
        role_description = f"Ты — {skin_name}. Разбери научный факт или феномен строго через свою уникальную харизму, метафоры и лексику."
        size_instruction = (
            "ОБЪЕМ ТЕКСТА (СТРОГО): Твой текст должен быть объемом СТРОГО ОТ 700 ДО 1400 СИМВОЛОВ (включая пробелы). "
            "Текст должен быть сжатым, плотным, информативным, абсолютно без воды."
        )
        structure_instruction = (
            "СТРУКТУРА ПОСТА (КРИТИЧЕСКОЕ ТРЕБОВАНИЕ — СТРОГО 4 СМЫСЛОВЫХ БЛОКА):\n"
            "Твой текст должен состоять ровно из 4 логических частей, каждая из которых физически раздроблена на ультра-короткие абзацы по 1-2 предложения с пустыми строками между ними:\n"
            "1. Блок 1 (Хук): Начинай сразу с шокирующего исторического/научного факта, даты, парадокса или эксперимента, ломающего привычную картину мира. Никаких вступлений.\n"
            "2. Блок 2 (Развитие интриги): Саспенс. Что именно пошло не так / удивило ученых / скрыто за гранью понимания.\n"
            "3. Блок 3 (Реальное применение/Глубинная суть): Как это связано с природой человека, кармой, арканами или скрытыми возможностями.\n"
            "4. Блок 4 (Открытый экзистенциальный вопрос): Напряженный вопрос к аудитории, вызывающий непреодолимое желание спорить в комментариях.\n"
            "Каждый из этих смысловых блоков не должен выглядеть монолитно — обязательно дроби его внутри на ультра-короткие абзацы по 1-2 предложения, разделенные пустой строкой, чтобы на экране смартфона всегда оставался 'воздух'. "
            "Поскольку пост должен состоять строго из 4 смысловых блоков, твоя глубокая философская концовка должна быть гармонично интегрирована в конец 4-го блока (вместе с экзистенциальным вопросом), либо заменять/дополнять его, сохраняя визуальную легкость."
        )
    else:
        role_description = f"Твоя роль: {skin_name}."
        size_instruction = (
            "ОБЪЕМ ТЕКСТА (СТРОГО): Твой текст должен быть объемом СТРОГО ОТ 1000 ДО 1400 СИМВОЛОВ (включая пробелы). "
            "Никаких раздутых текстов. Пиши емко, с конкретными жизненными примерами, "
            "метафорами и глубоким пониманием психологии."
        )
        structure_instruction = ""

    global_composition_instruction = (
        "ГЛОБАЛЬНАЯ КОМПОЗИЦИЯ: Органично склей элементы: Личность персонажа + Тематику рубрики + Мудрость/Философия Архетипа + Глубокая концовка."
        if (rubric == "CARD_HISTORY" or is_targeted) else
        "ГЛОБАЛЬНАЯ КОМПОЗИЦИЯ: Органично склей четыре элемента: Личность персонажа + Тематику рубрики + Боль/Эго читателя + Глубокая концовка."
    )

    prompt_base = (
        f"{GEMINI_ASSISTANT_INSTRUCTION}\n\n"
        f"Текущая дата: {current_date_str}, день недели: {current_day}. "
        "Напиши виральный пост для паблика Анти-Тар.\n\n"
        f"{role_description} Твой emotional_tone: {tone}.\n"
        f"Рубрика поста: {rubric}. ИНСТРУКЦИЯ К РУБРИКЕ: {rubric_instruction}\n\n"
        f"{structure_instruction}\n\n"
        f"{size_instruction}\n\n"
        f"{ai_phrases_instruction}\n\n"
        f"{vector_instruction}\n\n"
        f"{cipher_instruction}\n\n"
        f"{dynamic_cta_instruction}\n\n"
        f"{global_composition_instruction} "
        "Текст должен быть живым, сплошным, с резкими переходами, БЕЗ ПРИВЕТСТВИЙ и лишней воды. "
        "ВАЖНОЕ ТЕХНИЧЕСКОЕ ТРЕБОВАНИЕ: Верни ответ СТРОГО в формате JSON:\n"
        "{\n"
        "  \"text\": \"полный текст поста без призывов к действию и внешних ссылок\",\n"
        "  \"quote\": \"короткий жизненный инсайт или афоризм до 100 символов, который читатель захочет репостнуть себе в Истории или переслать другу\",\n"
        "  \"first_comment\": \"живой первый комментарий от лица персонажа: короткий вопрос по теме поста для дискуссии + предложение написать дату рождения в комментариях для персонального разбора\"\n"
        "}"
    )

    # Сезонный контекст (аудит 2026-11): врата года вплетаются в любой пост
    from modules.utils.seasonal import seasonal_post_line

    if rubric in ["NEWS_BREAKDOWN", "STAR_SYNASTRY", "TREND_WATCH"]:
        prompt = (
            f"{prompt_base}\n\n"
            "Дополнительные требования:\n"
            "- Используй ЭМОДЗИ для создания атмосферы (но не перебарщивай, 5-8 на пост).\n"
            "- Стиль: Эмоциональный, живой, хайповый, высокий уровень энергии. Обращайся к широкой аудитории (м/ж).\n"
            "- СТРОГО БЕЗ ПРИВЕТСТВИЙ. Пиши сразу к сути.\n"
            "- КАТЕГОРИЧЕСКИ ЗАПРЕЩЕНО добавлять хэштеги, знаки #, призывы к действию (CTA) или ссылки."
            + seasonal_post_line()
        )
    else:
        topic_case_instruction = (
            f"Базовый вектор темы: «{topic}». КРИТИЧЕСКОЕ ТРЕБОВАНИЕ: Не пиши общие абстрактные фразы на эту тему. "
            "Используй этот вектор как основу и сгенерируй внутри него узкий, жизненный бытовой кейс из реальности "
            "(например: почему человек годами сидит на ненавистной работе, прикрываясь астрологией, или почему не может отпустить токсичные отношения)."
        )
        prompt = (
            f"{prompt_base}\n\n"
            f"{topic_case_instruction}\n\n"
            "Дополнительные требования:\n"
            f"- Акценты: {jitter_caps}.\n"
            "- СТРОГО БЕЗ ПРИВЕТСТВИЙ. Пиши сразу к сути.\n"
            "- Используй ЭМОДЗИ СТРОГО как маркеры персонажей в начале реплик (для Битвы) или как редкие акценты.\n"
            "- КАТЕГОРИЧЕСКИ ЗАПРЕЩЕНО добавлять хэштеги, знаки #, призывы к действию (CTA) или ссылки."
            + seasonal_post_line()
        )

    raw_response = await generate_text(prompt, skin=skin_id, json_mode=True, is_background=True)
    if not raw_response or raw_response == "ERROR_RPM_LIMIT":
        api_err = get_last_generation_error()
        _last_autopost_error = api_err or (
            "превышен лимит RPM" if raw_response == "ERROR_RPM_LIMIT" else "ИИ вернул пустой ответ"
        )
        logger.error(f"Не удалось сгенерировать текст поста: {_last_autopost_error}")
        return None

    try:
        data = json.loads(clean_ai_json(raw_response))
        ai_text = _normalize_post_text(data.get("text", "") or "")
        quote = data.get("quote", "")
        first_comment = data.get("first_comment", "")
    except Exception as e:
        # FIX (аудит 2026-11): раньше сырой ответ ИИ (мусор/обрывок JSON)
        # уходил прямо на стену сообщества. Теперь пост отменяется.
        _last_autopost_error = f"ошибка парсинга JSON ответа ИИ ({type(e).__name__})"
        logger.error(f"Ошибка парсинга JSON поста - пост отменен: {e}")
        return None

    # Гейт качества (аудит 2026-11): клише, структура, эмодзи-спам.
    # Не прошел - одна перегенерация с ужесточенным промптом, иначе отмена.
    gate_ok, gate_reason = _check_quality_gate(ai_text)
    if not gate_ok:
        logger.warning(f"Гейт качества не пройден ({gate_reason}, len={len(ai_text)}) - перегенерация")
        retry_prompt = (
            prompt
            + "\n\nВНИМАНИЕ: первая версия отклонена редактором. ЖЕСТКИЕ ПРАВИЛА: "
            "запрещены фразы-клише (в современном мире, в заключение, не секрет что, стоит отметить, в наши дни); "
            "минимум 4 абзаца (3+ переноса строки); эмодзи - не больше 8 на весь пост."
        )
        raw_response = await generate_text(retry_prompt, skin=skin_id, json_mode=True, is_background=True)
        if raw_response and raw_response != "ERROR_RPM_LIMIT":
            try:
                data = json.loads(clean_ai_json(raw_response))
                _retry_text = _normalize_post_text(data.get("text", "") or "")
                retry_ok, retry_reason = _check_quality_gate(_retry_text)
                if retry_ok:
                    ai_text = _retry_text
                    quote = data.get("quote", "")
                    first_comment = data.get("first_comment", "")
                    logger.info("Перегенерация прошла гейт качества")
                else:
                    _last_autopost_error = f"гейт качества не пройден после перегенерации ({retry_reason})"
                    logger.error(f"Повторная генерация не прошла гейт ({retry_reason}) - пост отменен")
                    return None
            except Exception as e:
                _last_autopost_error = f"ошибка парсинга JSON при перегенерации ({type(e).__name__})"
                logger.error(f"Перегенерация: фейл парсинга - пост отменен: {e}")
                return None
        else:
            api_err = get_last_generation_error()
            _last_autopost_error = api_err or "перегенерация не удалась (пустой ответ/RPM)"
            logger.error(f"Перегенерация не удалась ({_last_autopost_error}) - пост отменен")
            return None

    if not ai_text or len(ai_text.strip()) < MIN_POST_LENGTH:
        _last_autopost_error = (
            f"текст ИИ слишком короткий ({len(ai_text.strip()) if ai_text else 0} < {MIN_POST_LENGTH} символов)"
        )
        logger.error(f"Генерация поста прервана: {_last_autopost_error}")
        return None

    if not quote or len(quote.strip()) < 5:
        clean_text_for_quote = re.sub(r'РУБРИКА:.*?\n', '', ai_text, flags=re.DOTALL).strip()
        quote = clean_text_for_quote[:95].strip()
        if len(quote) == 95:
            quote += "..."
    elif len(quote.strip()) > 100:
        quote = quote.strip()[:97] + "..."

    main_body = ai_text.strip()
    main_body = main_body.replace("\\n", "\n").replace("—", "-").replace("*", "")

    rubric_label = RUBRIC_NAMES.get(rubric, rubric)
    header = f"РУБРИКА: {rubric_label}"

    if rubric == "BATTLE" and opponent_id:
        skin_emoji = SKIN_EMOJIS.get(skin_id, '👁')
        opp_emoji = SKIN_EMOJIS.get(opponent_id, '😈')
        battle_title = f"{skin_emoji} {skin_name.upper()} vs {opp_emoji} {opponent_name.upper()}"
        header += f"\n{battle_title}"
    else:
        skin_emoji = SKIN_EMOJIS.get(skin_id, '👁')
        skin_short_name = SKIN_SHORT_NAMES.get(skin_id, skin_name).upper()
        header += f"\n{skin_emoji} {skin_short_name}"

    # Переносим техническую шапку в самый низ поста в качестве эстетичной подписи автора
    final_text = f"{main_body}\n\n{header}"

    return {
        "text": final_text,
        "ai_text": ai_text,
        "skin_id": skin_id,
        "opponent_id": opponent_id,
        "topic": topic,
        "category": category,
        "rubric": rubric,
        "quote": quote,
        "first_comment": first_comment,
        "is_sunday": is_sunday,
        "hidden_code": hidden_code,
        "energy_reward": energy_reward,
        "has_promo": has_promo,
        "card_id": card_id,
        "card_name": card_name
    }

async def create_vk_poll(options: list):
    """Создает опрос в ВК с выбором тем на завтра"""
    try:
        poll = await bot.api.polls.create(
            question="Энергию какого сакрального Аркана разблокировать завтра?",
            add_answers=json.dumps(options, ensure_ascii=False),
            owner_id=-GROUP_ID
        )
        return poll
    except Exception as e:
        logger.error(f"Ошибка при создании опроса: {e}")
    return None

async def _mirror_post_to_tg_channel(text: str, photo_filename: str | None = None) -> None:
    """Дублирует готовый пост из VK в Telegram-канал без повторных вызовов Gemini."""
    tg_token = os.getenv("TG_BOT_TOKEN", "").strip()
    tg_channel = os.getenv("TG_CHANNEL_ID", "").strip()
    if not tg_token or not tg_channel:
        return

    import aiohttp
    tg_username = os.getenv("TG_BOT_USERNAME", "").strip().lstrip("@")
    clean_text = re.sub(r"\[club\d+\|([^\]]+)\]", r"\1", text).strip()
    reply_markup = (
        {"inline_keyboard": [[{"text": "🔮 Открыть Оракула", "url": f"https://t.me/{tg_username}"}]]}
        if tg_username
        else None
    )

    photo_path = None
    if photo_filename:
        candidate = os.path.join("cards", "uslugi", photo_filename)
        if os.path.exists(candidate):
            photo_path = candidate

    try:
        async with aiohttp.ClientSession() as sess:
            if photo_path and len(clean_text) <= 1000:
                form = aiohttp.FormData()
                form.add_field("chat_id", tg_channel)
                form.add_field("caption", clean_text)
                if reply_markup:
                    form.add_field("reply_markup", json.dumps(reply_markup, ensure_ascii=False))
                with open(photo_path, "rb") as f:
                    form.add_field("photo", f, filename=os.path.basename(photo_path))
                    async with sess.post(
                        f"https://api.telegram.org/bot{tg_token}/sendPhoto",
                        data=form,
                        timeout=20,
                    ) as resp:
                        if resp.status == 200:
                            logger.info(f"Пост продублирован с фото в TG-канал {tg_channel}")
                            return
                        logger.warning(f"TG channel sendPhoto error {resp.status}: {await resp.text()}")

            payload: dict = {"chat_id": tg_channel, "text": clean_text[:4090]}
            if reply_markup:
                payload["reply_markup"] = reply_markup
            async with sess.post(
                f"https://api.telegram.org/bot{tg_token}/sendMessage",
                json=payload,
                timeout=15,
            ) as resp:
                if resp.status == 200:
                    logger.info(f"Пост продублирован текстом в TG-канал {tg_channel}")
                else:
                    logger.warning(f"TG channel sendMessage error {resp.status}: {await resp.text()}")
    except Exception as e:
        logger.warning(f"Ошибка кросс-постинга в TG-канал: {e}")


async def post_to_vk(is_morning: bool = True, forced_rubric: str = None):
    try:
        post_data = await generate_post(is_morning=is_morning, forced_rubric=forced_rubric)
        if not post_data:
            reason = get_last_autopost_error() or "ИИ вернул пустой ответ"
            logger.error(f"Аборт публикации: пост не сгенерирован ({reason})")
            alert_msg = f"🚨 Сбой автопостинга! Публикация отменена. Причина: {reason}"
            try:
                await bot.api.messages.send(peer_id=ADMIN_ID, message=alert_msg, random_id=random.getrandbits(63))
            except Exception as ae:
                logger.error(f"Не удалось отправить алерт админу: {ae}")
            return

        ai_text = post_data.get("ai_text", "")
        if len(ai_text.strip()) < MIN_POST_LENGTH:
            logger.error(
                f"Аборт публикации: текст ИИ слишком короткий ({len(ai_text)} < {MIN_POST_LENGTH} символов)"
            )
            alert_msg = (
                f"🚨 Сбой автопостинга! Публикация отменена. "
                f"Причина: текст ИИ слишком короткий ({len(ai_text.strip())} < {MIN_POST_LENGTH} символов)"
            )
            try:
                await bot.api.messages.send(peer_id=ADMIN_ID, message=alert_msg, random_id=random.getrandbits(63))
            except Exception as ae:
                logger.error(f"Не удалось отправить алерт админу: {ae}")
            return

        text = post_data["text"]

        text = text.replace("\\n", "\n")
        text = text.replace("—", "-")

        skin_id = post_data["skin_id"]
        opponent_id = post_data.get("opponent_id")
        rubric = post_data["rubric"]
        topic = post_data["topic"]

        attachments = []

        quote = post_data.get("quote")

        if rubric == "BATTLE" and opponent_id:
            photo1 = SKIN_VISUALS.get(skin_id, "main_menu.jpeg")
            photo2 = SKIN_VISUALS.get(opponent_id, "main_menu.jpeg")
            att1 = await upload_wall_photo(bot.api, photo1)
            att2 = await upload_wall_photo(bot.api, photo2)
            if att1: attachments.append(att1)
            if att2: attachments.append(att2)
        elif rubric == "CARD_HISTORY":
            try:
                card_filename = f"card_hist_{random.randint(1000,9999)}.jpg"
                # FIX (аудит 2026-11-10): карточки постов в системный temp, не в cards/
                card_path = os.path.join(tempfile.gettempdir(), card_filename)
                c_id = post_data.get("card_id", 0)
                c_name = post_data.get("card_name", "Шут")
                # to_thread: putpixel-цикл 256x256 + LANCZOS 1080x1080
                # замораживали event loop всего бота
                await asyncio.to_thread(generate_card_history_image, c_id, c_name, card_path)
                att_card = await upload_wall_photo(bot.api, card_path)
                if att_card:
                    attachments.append(att_card)
                if os.path.exists(card_path):
                    os.remove(card_path)
            except Exception as e:
                logger.error(f"Ошибка при создании картинки CARD_HISTORY: {e}")
                photo_filename = SKIN_VISUALS.get(skin_id, "main_menu.jpeg")
                att = await upload_wall_photo(bot.api, photo_filename)
                if att: attachments.append(att)
        else:
            # Управляемая вариативность бренда (Правило 50/50):
            # 50% случаев: Чистый крупный арт персонажа (без сетки в мобильной ленте, выше CTR).
            # 50% случаев: Арт персонажа + динамическая карточка с цитатой.
            style_roll = random.random()
            if style_roll < 0.50:
                logger.info("Ротация визуалов (50%): Арт персонажа + карточка с цитатой.")
                photo_filename = SKIN_VISUALS.get(skin_id, "main_menu.jpeg")
                att = await upload_wall_photo(bot.api, photo_filename)
                if att: attachments.append(att)
            else:
                logger.info("Ротация визуалов (50%): Крупный чистый арт персонажа (без сетки).")
                photo_filename = SKIN_VISUALS.get(skin_id, "main_menu.jpeg")
                att = await upload_wall_photo(bot.api, photo_filename)
                if att: attachments.append(att)
                quote = None  # Отключаем генерацию карточки-цитаты

        if quote:
            try:
                card_filename = f"diag_{random.randint(1000,9999)}.jpg"
                card_path = os.path.join(tempfile.gettempdir(), card_filename)
                await asyncio.to_thread(generate_diagnosis_card, quote, card_path)
                att_diag = await upload_wall_photo(bot.api, card_path)
                if att_diag:
                    attachments.append(att_diag)
                if os.path.exists(card_path):
                    os.remove(card_path)
            except Exception as e:
                logger.error(f"Ошибка при создании карточки: {e}")

        if rubric == "POLL":
            content = load_content()
            all_topics = [t for ts in content["TOPICS"].values() for t in ts]
            poll_options = random.sample(all_topics, min(4, len(all_topics)))
            poll = await create_vk_poll(poll_options)
            if poll:
                attachments.append(f"poll{poll.owner_id}_{poll.id}")
                await save_active_poll(poll.id, poll.owner_id, "Голосование", poll_options)

        if not text or text.strip() == "" or text == "Post text":
            logger.error("Аборт публикации: пустой текст")
            return
        if not attachments:
            logger.error("Аборт публикации: нет вложений")
            return

        res_wall = await bot.api.wall.post(
            owner_id=-GROUP_ID,
            from_group=1,
            message=text,
            attachments=",".join(attachments)
        )
        post_id = res_wall.post_id
        logger.info(f"Пост опубликован на стену: {post_id}")

        # FIX (аудит 2026-11-10): промокод сохраняем в БД только ПОСЛЕ успешной
        # публикации. Раньше save_hidden_promo звался в generate_post до всех
        # точек abort - отменённые посты оставляли осиротевшие коды в hidden_promos
        hidden_code = post_data.get("hidden_code")
        if hidden_code:
            await save_hidden_promo(hidden_code, post_data.get("energy_reward", 0))

        # Кросс-постинг в Telegram-канал (0 лишних токенов Gemini)
        await _mirror_post_to_tg_channel(text, SKIN_VISUALS.get(skin_id, "main_menu.jpeg"))

        # Сторис (аудит 2026-11): дублируем арт поста в истории сообщества
        # со ссылкой на бота. Best-effort: отсутствие права stories в токене
        # или сбой загрузки не ломают постинг.
        await publish_story_best_effort(skin_id)

        # Синхронизация с Supabase (community_posts)
        try:
            main_image_url = None
            for att in attachments:
                if att.startswith("photo"):
                    cached_url = await redis.get(f"photo_url:{att}")
                    if cached_url:
                        main_image_url = cached_url.decode() if isinstance(cached_url, bytes) else cached_url
                        logger.info(f"Найдена прямая ссылка на картинку для community_posts: {main_image_url}")
                        break

            # Сохраняем пост в Supabase
            await add_community_post(
                vk_post_id=post_id,
                text=text,
                image_url=main_image_url
            )
        except Exception as se:
            logger.error(f"Ошибка при сохранении поста {post_id} в Supabase: {se}")

        try:
            await redis.set(f"post_skin:{post_id}", skin_id, ex=2592000)
            logger.info(f"Привязка скина {skin_id} к посту {post_id} сохранена в Redis")
        except Exception as e:
            logger.error(f"Ошибка сохранения привязки скина в Redis: {e}")

        ai_first_comment = post_data.get("first_comment", "").strip()
        if not ai_first_comment:
            comment_text = "Напиши в комментариях свою дату рождения - и Проводник раскроет твою кармическую задачу на сегодня."
        else:
            comment_text = ai_first_comment

        promo_promised = bool(post_data.get("has_promo") and post_data.get("energy_reward"))
        if promo_promised and hidden_code and hidden_code not in text:
            # FIX (аудит 2026-11): ИИ не вшил шифр в пост. Обещать код в комментарии
            # нельзя - пользователи будут искать несуществующий шифр. Убираем
            # обещание и удаляем осиротевший промокод из БД.
            logger.warning(f"Скрытый шифр {hidden_code} не попал в текст поста - промо удалено, обещание снято")
            from database.autoposter import delete_hidden_promo
            await delete_hidden_promo(hidden_code)
            promo_promised = False

        if promo_promised:
            reward = post_data["energy_reward"]
            comment_text += f"\n\nP.S. В тексте этого поста спрятан сакральный шифр на {reward} ✨. Нашел? Отправь его мне в личные сообщения."

        comment_text += (
            f"\n\n🔮 Хочешь личный разбор без лишних глаз? "
            f"Напиши СТАРТ в сообщения сообщества (vk.me/club{GROUP_ID}) — первая Карта дня бесплатно."
        )

        comment_text = comment_text.replace("\\n", "\n").replace("—", "-")

        try:
            await bot.api.wall.create_comment(
                owner_id=-GROUP_ID,
                post_id=post_id,
                message=comment_text
            )
            logger.info(f"Оставлен сервисный комментарий под постом {post_id}")
        except Exception as e:
            logger.error(f"Ошибка при создании комментария: {e}")

        await add_post_history(topic, skin_id=skin_id, rubric=rubric)

    except Exception as e:
        logger.exception(f"Ошибка при автопостинге: {e}")

async def publish_story_best_effort(skin_id: str):
    """Публикует арт персонажа в сторис сообщества со ссылкой на бота.

    Требует право stories у токена сообщества. Любая ошибка глотается -
    сторис никогда не ломает постинг.
    """
    photo_filename = SKIN_VISUALS.get(skin_id)
    if not photo_filename:
        return
    photo_path = os.path.join("cards", photo_filename)
    if not os.path.exists(photo_path):
        return
    try:
        server = await bot.api.request("stories.getPhotoUploadServer", {
            "group_id": GROUP_ID,
            "link": json.dumps({"text": "Открыть бота", "url": f"https://vk.me/club{GROUP_ID}"}),
        })
        upload_url = (server or {}).get("upload_url")
        if not upload_url:
            logger.warning("stories.getPhotoUploadServer не вернул upload_url - сторис пропущена")
            return

        import aiofiles as _aiofiles

        async with _aiofiles.open(photo_path, "rb") as f:
            photo_bytes = await f.read()

        import aiohttp as _aiohttp

        async with _aiohttp.ClientSession() as session:
            # FIX (аудит 2026-11-10): было aiohttp.FormData() без импорта aiohttp -
            # NameError на каждой сторис, фича никогда не работала
            form = _aiohttp.FormData()
            form.add_field("photo", photo_bytes, filename=photo_filename, content_type="image/jpeg")
            async with session.post(upload_url, data=form) as resp:
                upload_result = await resp.json()

        upload_results = upload_result.get("response") or upload_result
        if not upload_results:
            logger.warning(f"Сторис-загрузка не вернула результат: {upload_result}")
            return

        await bot.api.request("stories.createStory", {
            "upload_results": json.dumps([upload_results]) if not isinstance(upload_results, list) else json.dumps(upload_results),
            "group_id": GROUP_ID,
            "add_to_news": 1,
        })
        logger.info(f"📖 Сторис с артом {photo_filename} опубликована")
    except Exception as e:
        logger.warning(f"Сторис не опубликована (не критично): {e}")


def setup_autoposter():
    msk_tz = "Europe/Moscow"
    scheduler = AsyncIOScheduler(timezone=msk_tz)

    morning_hour = 9
    morning_minute = 30

    evening_hour = 19
    evening_minute = 30

    scheduler.add_job(
        post_to_vk,
        CronTrigger(hour=morning_hour, minute=morning_minute, jitter=1800),
        kwargs={"is_morning": True},
        name="morning_autopost",
        # Рестарт Render в окно публикации больше не пропускает пост молча
        misfire_grace_time=3600,
        coalesce=True,
    )

    scheduler.add_job(
        post_to_vk,
        CronTrigger(hour=evening_hour, minute=evening_minute, jitter=1800),
        kwargs={"is_morning": False},
        name="evening_autopost",
        misfire_grace_time=3600,
        coalesce=True,
    )

    scheduler.start()
    logger.info(f"Автопостинг настроен (MSK): Утро {morning_hour}:{morning_minute:02d}, Вечер {evening_hour}:{evening_minute:02d}")
    return scheduler
