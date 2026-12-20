"""Фоновый автоответчик и дашборд Instagram (@antitar.ru) без расхода лимитов Gemini."""

import asyncio
import datetime
import os
import random
import tempfile
from typing import Any, Optional

import aiohttp
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from loguru import logger

from cache import redis_client
from bots.tg.vk_crosspost import crosspost_carousel_to_vk, crosspost_reel_to_vk

GRAPH_BASE = "https://graph.facebook.com/v22.0"
# Пауза исходящих DM на 30 дней после ограничения Meta (снять после 11.01.2027)
DM_SENDING_PAUSED = True

STORY_PACK = [
    ("05_story_devil_mandela.jpg", "Аркан XV: Что с рукой Дьявола?"),
    ("06_story_love_spread.jpg", "Отношения: Что он скрывает?"),
    ("07_story_palm_reading.jpg", "Хиромантия по фото"),
    ("08_story_money_code.jpg", "Финансовый код Калиостро"),
    ("09_story_moon_ritual.jpg", "Ритуал: Карта Дня"),
    ("10_story_missing_dog.jpg", "Мандела: Куда пропала собака?"),
    ("11_story_eye_reading.jpg", "Окуломантия по фото глаз"),
    ("12_story_natal_chart.jpg", "Натальная карта: Код судьбы"),
    ("13_story_matrix_destiny.jpg", "Матрица Судьбы"),
]
STORY_CDN_BASE = "https://antitar.ru/assets/ig-stories/pack2"

CAROUSEL_QUEUE = [
    {
        "id": "carousel_01_pick3",
        "publish_after": "2026-12-10",
        "title": "Карусель: Выбери карту (1, 2 или 3)",
        "slides": [
            "https://antitar.ru/assets/ig-carousel/pack1/slide_01.jpg",
            "https://antitar.ru/assets/ig-carousel/pack1/slide_02.jpg",
            "https://antitar.ru/assets/ig-carousel/pack1/slide_03.jpg",
            "https://antitar.ru/assets/ig-carousel/pack1/slide_04.jpg",
            "https://antitar.ru/assets/ig-carousel/pack1/slide_05.jpg",
        ],
        "caption": (
            "ВЫБЕРИ СВОЮ КАРТУ (1, 2 или 3) И СВАЙПАЙ ВЛЕВО 🔮\n\n"
            "Закрой глаза на пару секунд, подумай о главном вопросе и выбери число интуитивно.\n"
            "Листай карусель, чтобы увидеть расшифровку своего Аркана ✨\n\n"
            "Напиши в комментариях цифру, которая выпала тебе - 1, 2 или 3 👇\n"
            "А подробный личный разбор и 50 энергии на старт ждут в боте по ссылке в шапке профиля 😈\n\n"
            "#таро #картадня #выберикарту #арканы #антитар"
        ),
    },
    {
        "id": "carousel_02_december",
        "publish_after": "2026-12-12",
        "title": "Карусель: Что ждёт тебя до конца декабря?",
        "slides": [f"https://antitar.ru/assets/ig-carousel/pack2/slide_{i:02d}.jpg" for i in range(1, 6)],
        "caption": (
            "ЧТО ЖДЁТ ТЕБЯ ДО КОНЦА ДЕКАБРЯ? 🔮\n\n"
            "Закрой глаза на пару секунд, выбери карту (1, 2 или 3) и свайпай влево ✨\n\n"
            "Пиши свою цифру в комментариях 👇 А подробный личный разбор и 50 ✨ на старте ждут в боте по ссылке в шапке профиля!\n\n"
            "#таро #выберикарту #прогнозтаро #арканы #антитар"
        ),
    },
    {
        "id": "carousel_12_breakthrough_2027",
        "publish_after": "2026-12-13",
        "title": "Видео-карусель: 3 карты Таро перед прорывом в 2027",
        "slides": [
            "https://antitar.ru/assets/ig-carousel/pack12/slide_01.mp4",
            "https://antitar.ru/assets/ig-carousel/pack12/slide_02.jpg",
            "https://antitar.ru/assets/ig-carousel/pack12/slide_03.jpg",
            "https://antitar.ru/assets/ig-carousel/pack12/slide_04.jpg",
            "https://antitar.ru/assets/ig-carousel/pack12/slide_05.jpg",
            "https://antitar.ru/assets/ig-carousel/pack12/slide_06.jpg",
        ],
        "caption": (
            "3 КАРТЫ ТАРО ПЕРЕД БОЛЬШИМ ПРОРЫВОМ В 2027 🔮✨\n\n"
            "Перед резким ростом в деньгах, любви или судьбе в раскладах почти всегда появляются эти 3 Аркана — листай карусель и проверь, какой из них уже идёт к тебе!\n\n"
            "Сохрани, чтобы не потерять, и напиши в комментариях, какая карта отозвалась больше: 1, 2 или 3 👇\n"
            "А свой главный Старший Аркан на 2027 год забирай за 15 секунд по ссылке в шапке профиля!\n\n"
            "#таро2027 #прогноз2027 #таро #арканы #антитар"
        ),
    },
    {
        "id": "carousel_03_money_cards",
        "publish_after": "2026-12-14",
        "title": "Карусель: 5 карт Таро к скорым деньгам",
        "slides": [f"https://antitar.ru/assets/ig-carousel/pack3/slide_{i:02d}.jpg" for i in range(1, 6)],
        "caption": (
            "5 КАРТ ТАРО, КОТОРЫЕ ПРЕДВЕЩАЮТ СКОРЫЕ ДЕНЬГИ 💰✨\n\n"
            "Сохрани эту шпаргалку, чтобы не потерять, и листай карусель!\n"
            "А свой личный финансовый код забирай в боте по ссылке в шапке профиля 🔮\n\n"
            "#таро #деньгитаро #пентакли #финансовыйкод #антитар"
        ),
    },
    {
        "id": "carousel_14_doors_2027",
        "publish_after": "2026-12-15",
        "title": "Видео-карусель: 3 запертые двери в 2027 (Пифия vs Сен-Жермен)",
        "slides": [
            "https://antitar.ru/assets/ig-carousel/pack14/slide_01.mp4",
            "https://antitar.ru/assets/ig-carousel/pack14/slide_02.jpg",
            "https://antitar.ru/assets/ig-carousel/pack14/slide_03.jpg",
            "https://antitar.ru/assets/ig-carousel/pack14/slide_04.jpg",
            "https://antitar.ru/assets/ig-carousel/pack14/slide_05.jpg",
            "https://antitar.ru/assets/ig-carousel/pack14/slide_06.jpg",
        ],
        "caption": (
            "3 ЗАПЕРТЫЕ ДВЕРИ В 2027: КАКУЮ ОТКРОЕШЬ ИНТУИЦИЕЙ? 🗝️🔮\n\n"
            "Не думай долго — выбери 1 (Золотой ключ), 2 (Серебряное зеркало) или 3 (Чёрный свиток) и листай карусель!\n"
            "Дельфийская Пифия откроет дар, который ждёт за дверью, а Граф Сен-Жермен назовёт скрытое условие, без которого он не сработает.\n\n"
            "Сохрани, чтобы не потерять, и напиши в комментариях номер своей двери (1, 2 или 3) и кто тебе ближе: Пифия или Сен-Жермен 👇\n"
            "А личный прогноз на 2027 год за 15 секунд — по ссылке в шапке профиля!\n\n"
            "#таро2027 #прогноз2027 #выберикарту #таро #антитар"
        ),
    },
    {
        "id": "carousel_04_secrets",
        "publish_after": "2026-12-16",
        "title": "Карусель: Что он(а) скрывает от тебя?",
        "slides": [f"https://antitar.ru/assets/ig-carousel/pack4/slide_{i:02d}.jpg" for i in range(1, 6)],
        "caption": (
            "ЧТО ОН(А) СКРЫВАЕТ ОТ ТЕБЯ? 🌙\n\n"
            "Загадай человека, выбери одну из трёх карт (1, 2 или 3) и свайпай влево ✨\n\n"
            "Какая карта выпала тебе? Пиши цифру в комментариях 👇 Полный разбор отношений — в боте в шапке профиля!\n\n"
            "#таро #отношения #выберикарту #раскладтаро #антитар"
        ),
    },
    {
        "id": "carousel_15_crystals_2027",
        "publish_after": "2026-12-17",
        "title": "Видео-карусель: Почему ты застрял(а)? (Нейро-Мама vs Честный Оракул)",
        "slides": [
            "https://antitar.ru/assets/ig-carousel/pack15/slide_01.mp4",
            "https://antitar.ru/assets/ig-carousel/pack15/slide_02.jpg",
            "https://antitar.ru/assets/ig-carousel/pack15/slide_03.jpg",
            "https://antitar.ru/assets/ig-carousel/pack15/slide_04.jpg",
            "https://antitar.ru/assets/ig-carousel/pack15/slide_05.jpg",
            "https://antitar.ru/assets/ig-carousel/pack15/slide_06.jpg",
        ],
        "caption": (
            "ПОЧЕМУ ТЫ ЗАСТРЯЛ(А)? ВЫБЕРИ СВОЙ КАМЕНЬ СИЛЫ (1, 2 или 3) 💎🔮\n\n"
            "1 — Розовый кварц · 2 — Чёрный обсидиан · 3 — Тигровый глаз.\n"
            "Листай карусель: Нейро-Мама мягко поддержит, а Честный Оракул скажет ту самую правду без фильтров!\n\n"
            "Сохрани, чтобы не потерять, и напиши в комментариях номер камня (1, 2 или 3) и кто тебе ближе: Нейро-Мама или Честный Оракул 👇\n"
            "А личный разбор за 15 секунд — по ссылке в шапке профиля!\n\n"
            "#таро #выберикарту #камнисилы #психология #антитар"
        ),
    },
    {
        "id": "carousel_05_solstice",
        "publish_after": "2026-12-18",
        "title": "Карусель: 21 декабря · Зимнее солнцестояние (4 шага)",
        "slides": [f"https://antitar.ru/assets/ig-carousel/pack5/slide_{i:02d}.jpg" for i in range(1, 6)],
        "caption": (
            "21 ДЕКАБРЯ — ЗИМНЕЕ СОЛНЦЕСТОЯНИЕ: 4 ШАГА НА ЖЕЛАНИЕ ☀️🕯️\n\n"
            "Сохрани эту шпаргалку до 21 декабря и перешли близкому человеку!\n"
            "Напиши в комментариях «Да будет так!» ✨\n\n"
            "#зимнеесолнцестояние #21декабря #желание #эзотерика #антитар"
        ),
    },
    {
        "id": "carousel_16_prophets_2027",
        "publish_after": "2026-12-19",
        "title": "Видео-карусель: Первые 90 дней 2027 (Нострадамус vs Баба Ванга)",
        "slides": [
            "https://antitar.ru/assets/ig-carousel/pack16/slide_01.mp4",
            "https://antitar.ru/assets/ig-carousel/pack16/slide_02.jpg",
            "https://antitar.ru/assets/ig-carousel/pack16/slide_03.jpg",
            "https://antitar.ru/assets/ig-carousel/pack16/slide_04.jpg",
            "https://antitar.ru/assets/ig-carousel/pack16/slide_05.jpg",
            "https://antitar.ru/assets/ig-carousel/pack16/slide_06.jpg",
        ],
        "caption": (
            "ПЕРВЫЕ 90 ДНЕЙ 2027 ГОДА: БАТТЛ ДВУХ ПРОРОКОВ — НОСТРАДАМУС VS БАБА ВАНГА ✨🔮\n\n"
            "Выбери символ интуицией: 1 — Золотое Солнце · 2 — Серебряная Луна · 3 — Падающая Звезда и листай карусель!\n"
            "Нострадамус откроет большой поворот судьбы, а Баба Ванга даст тихий совет, как сохранить удачу.\n\n"
            "Сохрани, чтобы не потерять, и напиши в комментариях номер знака (1, 2 или 3) и кто тебе ближе: Нострадамус или Баба Ванга 👇\n"
            "А личное пророчество на 2027 год за 15 секунд — по ссылке в шапке профиля!\n\n"
            "#таро2027 #пророчество2027 #бабаванга #нострадамус #антитар"
        ),
    },
    {
        "id": "carousel_06_photo_scanners",
        "publish_after": "2026-12-20",
        "title": "Карусель: Окуломантия и хиромантия по фото",
        "slides": [f"https://antitar.ru/assets/ig-carousel/pack6/slide_{i:02d}.jpg" for i in range(1, 6)],
        "caption": (
            "ЧТО ЧИТАЮТ ПО ФОТО ЛАДОНИ И ГЛАЗ? 👁️✋\n\n"
            "Листай карусель — в АНТИ-ТАР ИИ разбирает линии ладони и взгляд за 15 секунд (а само фото сразу удаляется).\n"
            "Забирай 50 ✨ на старте бесплатно по ссылке в шапке профиля ✨\n\n"
            "#хиромантия #окуломантия #гаданиепофото #таро #антитар"
        ),
    },
    {
        "id": "carousel_17_dreams_2027",
        "publish_after": "2026-12-21",
        "title": "Видео-карусель: 3 вещих сна перед удачей (Фрейд vs Анубис)",
        "slides": [
            "https://antitar.ru/assets/ig-carousel/pack17/slide_01.mp4",
            "https://antitar.ru/assets/ig-carousel/pack17/slide_02.jpg",
            "https://antitar.ru/assets/ig-carousel/pack17/slide_03.jpg",
            "https://antitar.ru/assets/ig-carousel/pack17/slide_04.jpg",
            "https://antitar.ru/assets/ig-carousel/pack17/slide_05.jpg",
            "https://antitar.ru/assets/ig-carousel/pack17/slide_06.jpg",
        ],
        "caption": (
            "3 ВЕЩИХ СНА ПЕРЕД БОЛЬШИМИ ДЕНЬГАМИ И ЛЮБОВЬЮ: ФРЕЙД VS АНУБИС 🌙🔮\n\n"
            "Вспомни, какой из этих 3 сюжетов снился тебе недавно: 1 — Чистая вода · 2 — Полёт во сне · 3 — Старый дом.\n"
            "Листай карусель: Фрейд объяснит сигнал психики, а Анубис раскроет древнее предзнаменование!\n\n"
            "Сохрани, чтобы не потерять, и напиши в комментариях, что снилось тебе на этой неделе — и кто тебе ближе: Фрейд или Анубис 👇\n"
            "А расшифровать любой свой сон за 15 секунд можно по ссылке в шапке профиля!\n\n"
            "#сонник #вещийсон #сны #фрейд #антитар"
        ),
    },
    {
        "id": "carousel_07_mentors",
        "publish_after": "2026-12-22",
        "title": "Карусель: Какой ИИ-наставник подходит именно тебе?",
        "slides": [f"https://antitar.ru/assets/ig-carousel/pack7/slide_{i:02d}.jpg" for i in range(1, 6)],
        "caption": (
            "КАКОЙ ИИ-НАСТАВНИК ПОДХОДИТ ИМЕННО ТЕБЕ? 🎭✨\n\n"
            "Мягкая поддержка Олеси, жёсткая правда Ларисы или глубина Распутина, Графа и Анубиса — переключай характер ответа в один клик!\n"
            "Кто ближе тебе? Пиши в комментариях 👇\n\n"
            "#таро #наставники #иитаро #эзотерика #антитар"
        ),
    },
    {
        "id": "carousel_08_year_lesson",
        "publish_after": "2026-12-24",
        "title": "Карусель: Главный урок уходящего года",
        "slides": [f"https://antitar.ru/assets/ig-carousel/pack8/slide_{i:02d}.jpg" for i in range(1, 6)],
        "caption": (
            "ГЛАВНЫЙ УРОК УХОДЯЩЕГО ГОДА 🃏✨\n\n"
            "Выбери карту интуицией (1, 2 или 3) и свайпай влево, чтобы увидеть свой итог.\n"
            "Пиши цифру в комментариях 👇 А личный годовой разбор ждёт в боте в шапке профиля!\n\n"
            "#таро #итогигода #выберикарту #арканы #антитар"
        ),
    },
    {
        "id": "carousel_09_dreams",
        "publish_after": "2026-12-26",
        "title": "Карусель: Мини-сонник — к чему это снится?",
        "slides": [f"https://antitar.ru/assets/ig-carousel/pack9/slide_{i:02d}.jpg" for i in range(1, 6)],
        "caption": (
            "МИНИ-СОННИК: К ЧЕМУ СНЯТСЯ БЫВШИЕ, ВОДА И ПАДЕНИЕ? 🌙\n\n"
            "Сохрани эту шпаргалку и напиши в комментариях, что снилось тебе на этой неделе 👇\n"
            "А полный разбор любого сна за 15 секунд — в боте по ссылке в шапке профиля ✨\n\n"
            "#сонник #сны #кчемуснится #психология #антитар"
        ),
    },
    {
        "id": "carousel_10_gift_2027",
        "publish_after": "2026-12-28",
        "title": "Карусель: Твой главный подарок на 2027 год",
        "slides": [f"https://antitar.ru/assets/ig-carousel/pack10/slide_{i:02d}.jpg" for i in range(1, 6)],
        "caption": (
            "ТВОЙ ГЛАВНЫЙ ПОДАРОК НА 2027 ГОД 🎁✨\n\n"
            "Выбери карту (1, 2 или 3) и свайпай влево, чтобы узнать, что подарит тебе новый год!\n"
            "Пиши цифру в комментариях 👇 Личный прогноз на 2027 год — в боте в шапке профиля!\n\n"
            "#прогноз2027 #таро2027 #выберикарту #новыйгод #антитар"
        ),
    },
    {
        "id": "carousel_11_newyear_ritual",
        "publish_after": "2026-12-30",
        "title": "Карусель: Ритуал новогодней ночи",
        "slides": [f"https://antitar.ru/assets/ig-carousel/pack11/slide_{i:02d}.jpg" for i in range(1, 6)],
        "caption": (
            "РИТУАЛ НОВОГОДНЕЙ НОЧИ: КАК ЗАГАДАТЬ ЖЕЛАНИЕ, ЧТОБЫ СБЫЛОСЬ ✨🎄\n\n"
            "Сохрани, напиши в комментариях «Да будет так!» и перешли близким с наступающим 2027 годом!\n\n"
            "#новыйгод2027 #желание #ритуал #таро #антитар"
        ),
    },
]

REELS_QUEUE = [
    {
        "id": "ep06_larisa_pick3",
        "publish_at_utc": "2026-12-13T08:00:00",  # Воскресенье 13:00 (+05:00) / 11:00 МСК
        "title": "Эпизод 06: Выбери карту 1, 2 или 3 (Лариса)",
        "teaser_story_url": "https://antitar.ru/assets/ig-stories/teasers/teaser_ep06_larisa.jpg",
        "video_url": "https://antitar.ru/assets/ig-reels/ep06_larisa_pick3.mp4",
        "caption": (
            "ЧТО ЧЕЛОВЕК О ТЕБЕ ДУМАЕТ ПРЯМО СЕЙЧАС? 🔮\n\n"
            "Загадай человека и выбери одну из трёх карт в ролике: 1, 2 или 3!\n"
            "Лариса разбирает расклад без розовых очков:\n\n"
            "01. Луна - сам запутался в страхах, боится показаться слабым, но постоянно следит за тобой.\n"
            "02. Колесница - уже созрел к действию и скоро сам проявится или напишет первым!\n"
            "03. Отшельник - сними розовые очки: он закрылся в тишине, вложи энергию в себя.\n\n"
            "Какую цифру выбрал ты - 1, 2 или 3? Пиши в комментах 👇\n"
            "А полный личный разбор ждёт в боте по ссылке в шапке профиля ✨\n\n"
            "#таро #выберикарту #раскладтаро #отношения #антитар"
        ),
    },
    {
        "id": "ep07_graf_wealth",
        "publish_at_utc": "2026-12-16T14:00:00",  # Среда 16.12 в 19:00 (+05:00) / 17:00 МСК
        "title": "Эпизод 07: Почему не идут деньги? (Граф)",
        "teaser_story_url": "https://antitar.ru/assets/ig-stories/teasers/teaser_ep07_graf.jpg",
        "video_url": "https://antitar.ru/assets/ig-reels/ep07_graf_wealth.mp4",
        "caption": (
            "ПОЧЕМУ К ТЕБЕ НЕ ИДУТ ДЕНЬГИ?! 🤯\n\n"
            "Если деньги утекают сквозь пальцы - возможно, ты сам поставил себе этот блок!\n"
            "Выбери одну из трёх карт в ролике: 1, 2 или 3, и проверь свою денежную ловушку:\n\n"
            "01. Дьявол - подсознательный страх больших денег. Отпусти его!\n"
            "02. Колесо Фортуны - ты ждёшь удачного случая вместо того, чтобы рискнуть и забрать шанс.\n"
            "03. Маг - у тебя уже есть формула золота, но ты размениваешься на мелочи!\n\n"
            "Какую карту выбрал ты - 1, 2 или 3? Пиши цифру в комментах 👇\n"
            "А свой личный денежный код забирай в боте по ссылке в шапке профиля ✨\n\n"
            "#таро #деньгитаро #финансовыйблок #выберикарту #антитар"
        ),
    },
    {
        "id": "ep08_zigmund_dreams",
        "publish_at_utc": "2026-12-14T14:00:00",  # Понедельник 14.12 в 19:00 (+05:00) / 17:00 МСК
        "title": "Эпизод 08: Почему снится один и тот же сон? (Зигмунд)",
        "teaser_story_url": "https://antitar.ru/assets/ig-stories/teasers/teaser_ep08_zigmund.jpg",
        "video_url": "https://antitar.ru/assets/ig-reels/ep08_zigmund_dreams.mp4",
        "caption": (
            "ПОЧЕМУ ТЕБЕ СНИТСЯ ОДИН И ТОТ ЖЕ СОН ИЛИ БЫВШИЙ?!\n\n"
            "Это не случайность - твоё подсознание шлёт тревожный сигнал.\n"
            "Выбери одну из трёх карт в ролике: 1, 2 или 3, и проверь расшифровку:\n\n"
            "01. Луна - сработал защитный механизм, психика прячет подавленную обиду.\n"
            "02. Повешенный - классический незакрытый гештальт, ты завис в старом выборе.\n"
            "03. Влюблённые - во сне ты видишь не человека, а собственное желание перемен и внимания.\n\n"
            "Какая карта твоя - 1, 2 или 3? Пиши цифру в комментариях и расскажи, что снилось на этой неделе!\n"
            "Подписывайся на профиль, чтобы завтра разобрать следующий знак подсознания!\n\n"
            "#таро #сонник #сны #психоанализ #антитар"
        ),
    },
    {
        "id": "ep09_cleopatra_envy",
        "publish_at_utc": "2026-12-13T14:00:00",  # Воскресенье 13.12 в 19:00 (+05:00) / 17:00 МСК
        "title": "Эпизод 09: Кто тайно завидует тебе? (Клеопатра)",
        "teaser_story_url": "https://antitar.ru/assets/ig-stories/teasers/teaser_ep09_cleopatra.jpg",
        "video_url": "https://antitar.ru/assets/ig-reels/ep09_cleopatra_envy.mp4",
        "caption": (
            "КТО ТАЙНО ЗАВИДУЕТ ТЕБЕ ПРЯМО СЕЙЧАС?!\n\n"
            "За твоей спиной уже шепчутся - выбери карту интуицией (1, 2 или 3) и проверь знак:\n\n"
            "01. Башня - человек из близкого круга улыбается в лицо, но ждёт твоей ошибки. Держи планы при себе!\n"
            "02. Верховная Жрица - за тобой молча следит тайный наблюдатель из прошлого или в соцсетях.\n"
            "03. Солнце - твоя харизма сводит завистников с ума, но их яд до тебя не долетит!\n\n"
            "Сохрани это видео, чтобы не потерять подсказку, и перешли тому, кто первым пришёл в голову!\n"
            "А свою цифру 1, 2 или 3 пиши в комментариях.\n\n"
            "#таро #зависть #выберикарту #клеопатра #антитар"
        ),
    },
    {
        "id": "ep12_jak_lies",
        "publish_at_utc": "2026-12-17T14:00:00",  # Четверг 17.12 в 19:00 (+05:00) / 17:00 МСК
        "title": "Эпизод 12: 3 признака лжи (Капитан Джек Соловей)",
        "teaser_story_url": "https://antitar.ru/assets/ig-stories/teasers/teaser_ep12_jak.jpg",
        "video_url": "https://antitar.ru/assets/ig-reels/ep12_jak_lies.mp4",
        "caption": (
            "3 признака, что человек врёт тебе прямо в глаза 🎭\n\n"
            "А теперь проверка на промокод от Капитана Джека Соловья: какая карта в классическом Таро считается главной картой скрытой лжи и иллюзий?\n\n"
            "Пиши название в комментариях 👇\n"
            "А подробный личный разбор и 50 ✨ энергии на старт забирай по ссылке в шапке профиля!\n\n"
            "#таро #психология #ложь #джексоловей #антитар"
        ),
    },
    {
        "id": "ep14_pause_2027",
        "publish_at_utc": "2026-12-20T14:00:00",  # Воскресенье 20.12 в 19:00 (+05:00) / 17:00 МСК
        "title": "Эпизод 14: Жми на паузу — твой Аркан на 2027 год (Флаффи)",
        "teaser_story_url": "https://antitar.ru/assets/ig-stories/teasers/teaser_ep14_pause.jpg",
        "video_url": "https://antitar.ru/assets/ig-reels/ep14_pause_2027.mp4",
        "caption": (
            "ЖМИ НА ПАУЗУ! ⏸️ Твой главный Аркан и подарок судьбы на 2027 год 🔮\n\n"
            "Останови видео в любой момент и посмотри, какая карта Таро выпала именно тебе!\n\n"
            "Пиши в комментариях название своей карты + слово «2027» 👇\n"
            "А полный личный разбор твоего Аркана и 50 ✨ энергии на старт забирай по ссылке в шапке профиля 😈\n\n"
            "#таро #таро2027 #прогноз2027 #выберикарту #антитар"
        ),
    },
    {
        "id": "ep15_star_ibis",
        "publish_at_utc": "2026-12-19T14:00:00",  # Суббота 19.12 в 19:00 (+05:00) / 17:00 МСК
        "title": "Эпизод 15: Секрет карты «Звезда» 1909 года — Ибис (Профессор Астрономии)",
        "teaser_story_url": "https://antitar.ru/assets/ig-stories/teasers/teaser_ep15_star.jpg",
        "video_url": "https://antitar.ru/assets/ig-reels/ep15_star_ibis.mp4",
        "caption": (
            "90% ЛЮДЕЙ НЕ ЗАМЕЧАЮТ ЭТУ ДЕТАЛЬ НА КАРТЕ «ЗВЕЗДА» (1909) 🔭✨\n\n"
            "Успел найти крошечную птицу Ибиса на дереве справа за 5 секунд?\n"
            "В Древнем Египте Ибис — символ бога Тота, хранителя астрономии и тайных знаний, а 7 малых звёзд на небе — 7 древних планет.\n\n"
            "Пиши в комментариях слово «ТАЙНА» 👇\n"
            "А личный разбор твоего Аркана + 50 ✨ энергии на старт забирай по ссылке в шапке профиля!\n\n"
            "#таро #картазвезда #тайнытаро #астрономия #антитар"
        ),
    },
]

TRIGGER_WORDS = (
    "сумк", "котом", "узел", "рога", "ладон",
    "разбор", "бот", "хочу", "ссылк", "таро", "аркан", "плюс", "+", "2027", "тайна",
    "1", "2", "3", "да будет так", "бленовск", "мессинг", "пифи", "жермен",
    "оракул", "мама", "ванга", "фрейд", "анубис", "нострадамус",
)

PERSONA_MODES = ("auto", "fluffy", "rasputin", "olesya")

_FLUFFY_REPLIES = {
    "bag": [
        "Хе-хе, вот и я говорю - реальность подменили! 😈 Забирай бесплатный разбор своего Аркана по ссылке в шапке профиля ✨",
        "О да, Сумка - это знак, что у тебя уже есть скрытый опыт! 🃏 Жми на ссылку в профиле - посмотрим твой Аркан 🔮",
    ],
    "bindle": [
        "Хе-хе, поздравляю - ты из старой ветки реальности! 🌀 Загляни в бота по ссылке в профиле, узнай свой главный Аркан ✨",
        "Классический узелок! 😈 Но реальность сдвинулась - проверь свой расклад за 15 сек по ссылке в шапке 🔮",
    ],
    "default": [
        "Хе-хе, чувствую запах удачи! ✨ Забери 50 энергии и личный разбор от меня по ссылке в шапке профиля 🔮",
        "Не просто так этот ролик тебе попался 😈 Забирай бесплатную Карту Дня в боте - ссылка в профиле! ✨",
    ],
}

_RASPUTIN_REPLIES = {
    "horns": [
        "Сильная память - ветка реальности сдвинулась. Загляни в бота по ссылке в профиле, раскроем твой Аркан 🔥",
        "Многие помнят именно этот знак. Воля сильнее обстоятельств - забери личный разбор по ссылке в шапке 🔮",
    ],
    "palm": [
        "Именно так - открытая ладонь, ключ уже у тебя! 🔥 Забери разбор своей силы в боте по ссылке в профиле ✨",
        "Верно видишь знак. Пора разбудить внутренний огонь - ссылка на твой разбор в шапке профиля 🔮",
    ],
    "default": [
        "Случайностей нет - раз ты здесь, Аркан уже зовёт. Забери свой разбор в боте по ссылке в шапке 🔥",
        "Внутренний огонь не обманет. Забирай 50 энергии на личный расклад по ссылке в профиле 🔮",
    ],
}

_CHOICE_REPLIES = [
    "Отличный выбор! ✨ Карта №{n} выпадает не случайно — а что именно она значит для тебя лично, можно за 15 сек проверить по ссылке в шапке профиля 🔮",
    "Ого, многие сегодня выбирают именно {n}! 🔥 Напиши, откликнулось ли описание? Полный расклад ждёт по ссылке в шапке профиля ✨",
    "Сильный знак — №{n}! 🌙 Если хочешь глубже разобрать свою ситуацию с 20 ИИ-наставниками, заглядывай по ссылке в шапке профиля 🔮",
]

_2027_REPLIES = [
    "Сильный Аркан на 2027 год! 😈 Какая карта выпала на паузе? Полный разбор твоего 2027-го ждёт по ссылке в шапке профиля 🔮",
    "Хе-хе, 2027-й готовит тебе крутой поворот! ✨ Забери персональный прогноз от 20 ИИ-наставников по ссылке в шапке профиля 🔥",
]

_SECRET_REPLIES = [
    "Тайна раскрыта! 🔭 Птица Ибис — символ бога Тота, хранителя астрономии. А твой личный Аркан уже ждёт по ссылке в шапке профиля ✨",
    "Внимательный взгляд! 🌌 90% людей не замечают Ибиса за 5 секунд. Забирай личный разбор Таро по ссылке в шапке профиля 🔮",
]

_OLESYA_REPLIES = [
    "Ой, ну это чистое попадание в поток! ✨ Заглядывай в бота по ссылке в шапке профиля — разберём твой Аркан за 15 секунд 🔮",
    "Неспроста этот знак тебе попался! 🌙 Забирай личный расклад в боте по ссылке в шапке профиля ✨",
]

_DM_TEXT = (
    "✨ Привет! Вот твой портал в АНТИ-ТАР - забирай 50 ✨ энергии и личный разбор Аркана:\n"
    "• Telegram: https://t.me/ANTITAR_BOT\n"
    "• VK: https://vk.ru/im/convo/-219181948\n"
    "• Сайт: https://antitar.ru"
)


def _decode_redis(val: Any, default: str = "") -> str:
    if val is None:
        return default
    if isinstance(val, bytes):
        return val.decode("utf-8", errors="ignore")
    return str(val)


async def get_ig_settings() -> dict[str, Any]:
    """Читает текущие настройки и счётчики Instagram-бота из Redis."""
    try:
        enabled_raw = await redis_client.get("ig:cfg:enabled")
        dm_raw = await redis_client.get("ig:cfg:dm_enabled")
        persona_raw = await redis_client.get("ig:cfg:persona")
        replies_raw = await redis_client.get("ig:stats:replies")
        dms_raw = await redis_client.get("ig:stats:dms")
        story_idx_raw = await redis_client.get("ig:stories:idx")
        stories_auto_raw = await redis_client.get("ig:cfg:stories_auto")
        post_idx_raw = await redis_client.get("ig:posts:idx")
        return {
            "enabled": _decode_redis(enabled_raw, "1") != "0",
            "dm_enabled": False if DM_SENDING_PAUSED else (_decode_redis(dm_raw, "1") != "0"),
            "stories_auto": _decode_redis(stories_auto_raw, "1") != "0",
            "story_idx": int(_decode_redis(story_idx_raw, "0") or 0),
            "post_idx": int(_decode_redis(post_idx_raw, "0") or 0),
            "persona": _decode_redis(persona_raw, "auto") if _decode_redis(persona_raw, "auto") in PERSONA_MODES else "auto",
            "replies_total": int(_decode_redis(replies_raw, "0") or 0),
            "dms_total": int(_decode_redis(dms_raw, "0") or 0),
        }
    except Exception as e:
        logger.debug(f"IG settings redis read error: {e}")
        return {
            "enabled": True, "dm_enabled": True, "stories_auto": True,
            "story_idx": 0, "post_idx": 0, "persona": "auto", "replies_total": 0, "dms_total": 0,
        }


async def set_ig_setting(key: str, value: str) -> None:
    try:
        await redis_client.set(f"ig:cfg:{key}", value)
    except Exception as e:
        logger.warning(f"IG settings redis write error: {e}")


def _pick_reply(post_caption: str, comment_text: str, persona_mode: str = "auto") -> str:
    cap = (post_caption or "").lower()
    txt = (comment_text or "").lower()

    if "тайна" in txt:
        return random.choice(_SECRET_REPLIES)
    if "2027" in txt:
        return random.choice(_2027_REPLIES)
    for num in ("1", "2", "3"):
        if txt == num or f" {num} " in f" {txt} " or f"№{num}" in txt:
            return random.choice(_CHOICE_REPLIES).format(n=num)

    if persona_mode == "olesya":
        return random.choice(_OLESYA_REPLIES)

    use_rasputin = (
        persona_mode == "rasputin"
        or (persona_mode == "auto" and ("дьявол" in cap or "распутин" in cap or "ладон" in cap))
    )
    if use_rasputin:
        if "рог" in txt:
            return random.choice(_RASPUTIN_REPLIES["horns"])
        if "ладон" in txt or "ключ" in txt:
            return random.choice(_RASPUTIN_REPLIES["palm"])
        return random.choice(_RASPUTIN_REPLIES["default"])

    if "сумк" in txt:
        return random.choice(_FLUFFY_REPLIES["bag"])
    if "котом" in txt or "узел" in txt:
        return random.choice(_FLUFFY_REPLIES["bindle"])
    return random.choice(_FLUFFY_REPLIES["default"])


_QUIZ_RULES: list[dict[str, Any]] = [
    {
        "id": "ep11_death",
        "promo_prefix": "EP11",
        "caption_keywords": ("смерть", "xiii", "конь", "анубис"),
        "correct": ("белый", "белая", "белом", "белого", "без косы", "роза", "флаг"),
        "wrong": ("чёрный", "черный", "чёрная", "черная", "чёрном", "черном", "с косой", "коса"),
        "reward": 100,
        "correct_replies": [
            "В яблочко! 🃏 Память не подвела — конь действительно белый. Отправил тебе личный промокод в Директ ✨",
            "Точно в цель! 🔥 Редко кто помнит про белого коня и флаг без косы. Проверяй личку — там подарок 🎁",
            "Браво! ✨ Эффект Манделы тебя не сломал. Загляни в Директ — выслал персональный код на энергию 🔮",
            "Абсолютно верно! ⚖️ Анубис одобряет такую внимательность. Личный промокод уже ждёт в личке ✨",
            "Да! Белый конь и никакого намёка на косу 🃏 Забирай свой персональный бонус в Директе 🔥",
            "Красиво! 🌙 Ты из тех 10%, кто реально помнит XIII Аркан. Отправил тебе промокод в личные сообщения ✨",
        ],
        "wrong_replies": [
            "Попался в эффект Манделы! 😈 На самом деле конь белый, а косы нет. Написал подробности и бонус в Директ ✨",
            "Вот так мозг и подменяет реальность! 🌀 Конь-то белый! Загляни в личку — отправил разбор и подарок на старт 🔮",
            "Почти, но нет 😉 Косы на карте нет вообще, а конь белый! Скинул в Директ приглашение в наш бот ✨",
            "Классическая ловушка памяти! 🃏 90% отвечают так же. Проверь личку — оставил тебе приветственный бонус 🌙",
            "А вот и нет — эффект Манделы сработал! 😈 Загляни в Директ, там ждёт твой портал в АНТИ-ТАР ✨",
            "Хе-хе, почти все так думают! 🔮 Но конь белый. Отправил тебе в личку, как забрать 50 ✨ на старте бесплатно!",
        ],
        "dm_correct": (
            "🏆 Верный ответ! Память тебя не подвела — на XIII Аркане «Смерть» конь действительно белый, а в руках флаг с белой розой.\n\n"
            "🎁 Твой личный промокод на {reward} ✨ энергии (1 активация, только для тебя):\n"
            "👉 {code}\n\n"
            "Активируй прямо сейчас в боте АНТИ-ТАР:\n"
            "• Telegram: https://t.me/ANTITAR_BOT?start=promo_{code}\n"
            "• VK: https://vk.ru/im/convo/-219181948\n"
            "• Сайт: https://antitar.ru"
        ),
        "dm_wrong": (
            "😈 Эффект Манделы сработал! На классической карте XIII «Смерть» конь на самом деле белый, а косы нет — только флаг с белой розой.\n\n"
            "✨ Но без подарка не оставим: забирай 50 ✨ энергии на старте и бесплатную Карту Дня в АНТИ-ТАР:\n"
            "• Telegram: https://t.me/ANTITAR_BOT\n"
            "• VK: https://vk.ru/im/convo/-219181948\n"
            "• Сайт: https://antitar.ru"
        ),
    },
    {
        "id": "ep12_jak_lies",
        "promo_prefix": "EP12",
        "caption_keywords": ("врёт", "врет", "ложь", "соловей", "иллюзий"),
        "correct": ("луна", "луну", "луны", "семёрка мечей", "семерка мечей", "7 мечей"),
        "wrong": ("*",),
        "reward": 100,
        "correct_replies": [
            "Смекаешь! 🏴‍☠️ Точно в цель — это Луна (или Семёрка Мечей). Отправил тебе личный промокод на 100 ✨ в Директ!",
            "В яблочко! 🌙 Тебя точно не проведёшь. Проверяй личку — там твой персональный код на энергию 🎁",
            "Бинго! 🔥 Главная карта скрытой лжи и иллюзий угадана верно. Загляни в Директ за промокодом ✨",
            "Красиво! 🃏 Джек Соловей снимает шляпу. Личный промокод на 100 ✨ уже ждёт тебя в личных сообщениях!",
            "Абсолютно верно! ✨ Редко кто знает Таро настолько точно. Отправил твой бонус в Директ 🔮",
            "Точный выстрел! 🌙 Проверь Директ — выслал тебе персональный промокод на 100 ✨ в АНТИ-ТАР!",
        ],
        "wrong_replies": [
            "Почти, но мимо 😉 Главная карта скрытой лжи — Луна (или Семёрка Мечей). Отправил тебе в Директ стартовый бонус 50 ✨!",
            "Хорошая версия, но в колоде за это отвечает Луна 🌙 Загляни в личку — оставил тебе подарок на старт в боте ✨",
            "Эх, немного не туда! 🏴‍☠️ Но без бонуса не отпущу — проверь Директ, там ждёт ссылка на АНТИ-ТАР и 50 ✨ 🔮",
            "Интригующий вариант, но верный ответ — Луна 🌙 Скинул тебе в личку приглашение и стартовую энергию ✨",
            "Не угадал, смекаешь? 😉 Правильный ответ — Луна. Но загляни в Директ — там твой бесплатный старт в боте 🃏",
            "Мимо цели, зато азарт отличный! 🔥 Написал в Директ правильный ответ и как забрать 50 ✨ бесплатно!",
        ],
        "dm_correct": (
            "🏴‍☠️ Смекаешь! Верный ответ — главная карта скрытой лжи и иллюзий в Таро это Луна (и Семёрка Мечей).\n\n"
            "🎁 Твой личный промокод на {reward} ✨ энергии (1 активация, только для тебя):\n"
            "👉 {code}\n\n"
            "Активируй прямо сейчас в боте АНТИ-ТАР:\n"
            "• Telegram: https://t.me/ANTITAR_BOT?start=promo_{code}\n"
            "• VK: https://vk.ru/im/convo/-219181948\n"
            "• Сайт: https://antitar.ru"
        ),
        "dm_wrong": (
            "🏴‍☠️ Почти! Главной картой скрытой лжи и иллюзий в Таро считается Луна (и Семёрка Мечей).\n\n"
            "✨ Но без подарка не оставим: забирай 50 ✨ энергии на старте и бесплатную Карту Дня в АНТИ-ТАР:\n"
            "• Telegram: https://t.me/ANTITAR_BOT\n"
            "• VK: https://vk.ru/im/convo/-219181948\n"
            "• Сайт: https://antitar.ru"
        ),
    },
    {
        "id": "ep13_solstice_vanga",
        "promo_prefix": "EP13",
        "caption_keywords": ("солнцестоян", "21 декабря", "ванга", "обряд"),
        "correct": ("да будет так", "будет так", "принимаю", "благодарю", "сбудется", "аминь", "йоль", "коляда", "карачун"),
        "wrong": ("*",),
        "reward": 100,
        "correct_replies": [
            "Да будет так, светлая душа! ☀️✨ Отправил тебе в Директ личный подарок на 100 ✨ энергии к новому солнечному циклу!",
            "Принято во Вселенную! 🕯️✨ Проверяй личку — там твой персональный промокод на 100 ✨ в АНТИ-ТАР 🎁",
            "Пусть сбудется самым лучшим образом! ❄️🔥 Загляни в Директ — выслал личный код на 100 ✨ энергии 🔮",
            "Сильное намерение! ☀️ Неспроста ты здесь. Личный промокод на 100 ✨ уже ждёт тебя в личных сообщениях ✨",
            "Да будет так! 🕯️ Пусть свет солнцестояния откроет нужную дорогу. Отправил тебе бонус на 100 ✨ в Директ!",
            "Слова закреплены! ✨ Проверь Директ — оставил тебе личный промокод на 100 ✨ в боте АНТИ-ТАР 🌙",
        ],
        "wrong_replies": [
            "Напиши «Да будет так!» и перешли близкому, чтобы закрепить намерение 🕯️ Отправил тебе в Директ стартовый бонус 50 ✨!",
            "Светлого тебе солнцестояния! ☀️ Загляни в личку — оставил тебе подарок на старт в боте ✨",
            "Пусть новый солнечный цикл принесёт удачу! ❄️ Скинул в Директ приглашение и 50 ✨ на первую Карту Дня 🔮",
            "Тёплого тебе перехода в новый год ✨ Проверь Директ — там твой портал в АНТИ-ТАР!",
            "Неспроста этот знак тебе попался 🕯️ Написал в Директ, как забрать 50 ✨ бесплатно!",
            "Пусть всё задуманное сбудется! ☀️ Загляни в личку — ждёт приветственный бонус ✨",
        ],
        "dm_correct": (
            "☀️ Да будет так! Пусть твоё главное желание в ночь Зимнего солнцестояния обязательно сбудется.\n\n"
            "🎁 Твой личный промокод на {reward} ✨ энергии (1 активация, только для тебя):\n"
            "👉 {code}\n\n"
            "Активируй прямо сейчас в боте АНТИ-ТАР:\n"
            "• Telegram: https://t.me/ANTITAR_BOT?start=promo_{code}\n"
            "• VK: https://vk.ru/im/convo/-219181948\n"
            "• Сайт: https://antitar.ru"
        ),
        "dm_wrong": (
            "🕯️ С наступающим Зимним солнцестоянием! Не забудь зажечь свечу 21 декабря и загадать главное желание.\n\n"
            "✨ Забирай 50 ✨ энергии на старте и бесплатную Карту Дня в АНТИ-ТАР:\n"
            "• Telegram: https://t.me/ANTITAR_BOT\n"
            "• VK: https://vk.ru/im/convo/-219181948\n"
            "• Сайт: https://antitar.ru"
        ),
    },
]


def _evaluate_quiz_comment(caption: str, comment_text: str) -> tuple[Optional[str], Optional[dict[str, Any]]]:
    cap = (caption or "").lower()
    txt = (comment_text or "").lower()
    for rule in _QUIZ_RULES:
        if any(k in cap for k in rule["caption_keywords"]):
            if any(k in txt for k in rule["correct"]):
                return "correct", rule
            if "*" in rule["wrong"] or any(k in txt for k in rule["wrong"]):
                return "wrong", rule
    return None, None


async def _send_private_dm(
    session: aiohttp.ClientSession,
    ig_user_id: str,
    token: str,
    comment_id: str,
    text: str = _DM_TEXT,
) -> bool:
    url = f"{GRAPH_BASE}/{ig_user_id}/messages"
    payload = {"recipient": {"comment_id": comment_id}, "message": {"text": text}}
    try:
        async with session.post(url, params={"access_token": token}, json=payload) as resp:
            if resp.status < 400:
                return True
            body = await resp.text()
            logger.debug(f"IG DM skipped ({resp.status}) for {comment_id}: {body[:160]}")
            return False
    except Exception as e:
        logger.debug(f"IG DM error for {comment_id}: {e}")
        return False


async def fetch_ig_dashboard() -> dict[str, Any]:
    """Загружает живую статистику профиля и последних Reels для админ-дашборда."""
    token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    if not token or not ig_user_id:
        return {"ok": False, "error": "IG_ACCESS_TOKEN или IG_USER_ID не заданы в Render Environment"}

    timeout = aiohttp.ClientTimeout(total=15)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        try:
            async with session.get(
                f"{GRAPH_BASE}/{ig_user_id}",
                params={"fields": "username,name,followers_count,media_count", "access_token": token},
            ) as r:
                if r.status != 200:
                    return {"ok": False, "error": f"Graph API {r.status}: {(await r.text())[:180]}"}
                profile = await r.json()

            async with session.get(
                f"{GRAPH_BASE}/{ig_user_id}/media",
                params={"fields": "id,caption,like_count,comments_count,permalink", "limit": 5, "access_token": token},
            ) as r:
                media = (await r.json()).get("data", []) if r.status == 200 else []

            for m in media:
                try:
                    async with session.get(
                        f"{GRAPH_BASE}/{m['id']}/insights",
                        params={"metric": "reach,views", "access_token": token},
                    ) as ir:
                        if ir.status == 200:
                            idata = (await ir.json()).get("data", [])
                            for item in idata:
                                vals = item.get("values") or []
                                if vals:
                                    m[item["name"]] = vals[0].get("value", 0)
                except Exception:
                    pass

            return {"ok": True, "profile": profile, "media": media}
        except Exception as e:
            return {"ok": False, "error": str(e)}


async def poll_instagram_comments(force: bool = False) -> int:
    """Проверяет новые комментарии под Reels @antitar.ru и отвечает без вызова Gemini."""
    token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    if not token or not ig_user_id:
        return 0

    cfg = await get_ig_settings()
    if not force and not cfg["enabled"]:
        return 0

    replied_now = 0
    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        try:
            async with session.get(
                f"{GRAPH_BASE}/{ig_user_id}",
                params={"fields": "username", "access_token": token},
            ) as r:
                if r.status != 200:
                    logger.warning(f"IG responder profile check failed: {r.status}")
                    return 0
                my_username = ((await r.json()).get("username") or "antitar.ru").lower()

            async with session.get(
                f"{GRAPH_BASE}/{ig_user_id}/media",
                params={"fields": "id,caption,comments_count", "limit": 8, "access_token": token},
            ) as r:
                if r.status != 200:
                    return 0
                media_items = (await r.json()).get("data", [])

            for m in media_items:
                if int(m.get("comments_count") or 0) == 0:
                    continue
                async with session.get(
                    f"{GRAPH_BASE}/{m['id']}/comments",
                    params={"fields": "id,username,text", "access_token": token},
                ) as cr:
                    if cr.status != 200:
                        continue
                    comments = (await cr.json()).get("data", [])

                for c in comments:
                    cid = str(c.get("id") or "")
                    uname = (c.get("username") or "").lower()
                    text = (c.get("text") or "").strip()
                    if not cid or not text or uname == my_username:
                        continue

                    redis_key = f"ig:replied:{cid}"
                    try:
                        acquired = await redis_client.set(redis_key, "1", ex=86400 * 60, nx=True)
                        if not acquired:
                            continue
                    except Exception as e:
                        logger.debug(f"IG responder redis error: {e}")
                        continue

                    quiz_status, quiz_rule = _evaluate_quiz_comment(m.get("caption") or "", text)
                    if quiz_status == "correct" and quiz_rule:
                        reply_text = random.choice(quiz_rule["correct_replies"])
                    elif quiz_status == "wrong" and quiz_rule:
                        reply_text = random.choice(quiz_rule["wrong_replies"])
                    else:
                        reply_text = _pick_reply(m.get("caption") or "", text, cfg["persona"])

                    if DM_SENDING_PAUSED:
                        reply_text = (
                            reply_text
                            .replace("Отправил тебе в Директ", "Забирай по ссылке в шапке профиля")
                            .replace("отправил в Директ", "забирай по ссылке в шапке профиля")
                            .replace("в Директ", "по ссылке в шапке профиля")
                            .replace("в Директе", "по ссылке в шапке профиля")
                            .replace("в личные сообщения", "по ссылке в шапке профиля")
                            .replace("в личку", "по ссылке в шапке профиля")
                            .replace("Проверяй личку —", "А")
                            .replace("Проверь личку —", "А")
                            .replace("Загляни в личку —", "А")
                        )

                    async with session.post(
                        f"{GRAPH_BASE}/{cid}/replies",
                        data={"message": reply_text, "access_token": token},
                    ) as rr:
                        if rr.status < 400:
                            replied_now += 1
                            try:
                                await redis_client.incr("ig:stats:replies")
                            except Exception:
                                pass
                            if cfg["dm_enabled"]:
                                dm_payload: Optional[str] = None
                                if quiz_status == "correct" and quiz_rule:
                                    from database.core import create_hidden_promo, generate_promo_code

                                    reward = int(quiz_rule.get("reward", 100))
                                    prefix = str(quiz_rule.get("promo_prefix") or "WIN")
                                    pcode = generate_promo_code(prefix)
                                    if await create_hidden_promo(pcode, reward, max_uses=1):
                                        dm_payload = quiz_rule["dm_correct"].format(reward=reward, code=pcode)
                                    else:
                                        dm_payload = _DM_TEXT
                                elif quiz_status == "wrong" and quiz_rule:
                                    dm_payload = quiz_rule["dm_wrong"]
                                elif any(t in text.lower() for t in TRIGGER_WORDS):
                                    dm_payload = _DM_TEXT

                                if dm_payload and await _send_private_dm(session, ig_user_id, token, cid, text=dm_payload):
                                    try:
                                        await redis_client.incr("ig:stats:dms")
                                    except Exception:
                                        pass
                        else:
                            err_body = await rr.text()
                            logger.warning(f"IG reply failed ({rr.status}) for {cid}: {err_body[:160]}")

            if replied_now:
                logger.info(f"IG responder: replied to {replied_now} new comment(s)")
        except Exception as e:
            logger.warning(f"IG responder poll error: {e}")
    return replied_now


async def poll_instagram_dms(force: bool = False) -> int:
    """Проверяет входящие сообщения в Instagram Direct и отвечает ссылкой на портал."""
    if DM_SENDING_PAUSED:
        return 0
    token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    if not token or not ig_user_id:
        return 0

    cfg = await get_ig_settings()
    if not force and (not cfg["enabled"] or not cfg["dm_enabled"]):
        return 0

    replied_now = 0
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        try:
            async with session.get(
                f"{GRAPH_BASE}/{ig_user_id}",
                params={"fields": "username", "access_token": token},
            ) as r:
                if r.status != 200:
                    return 0
                my_username = ((await r.json()).get("username") or "antitar.ru").lower()

            async with session.get(
                f"{GRAPH_BASE}/{ig_user_id}/conversations",
                params={
                    "platform": "instagram",
                    "fields": "id,updated_time,messages.limit(3){id,from,message,created_time}",
                    "limit": 15,
                    "access_token": token,
                },
            ) as r:
                if r.status != 200:
                    body = await r.text()
                    logger.warning(f"IG DM poll failed ({r.status}): {body[:200]}")
                    return 0
                conversations = (await r.json()).get("data", [])

            for conv in conversations:
                msgs = ((conv.get("messages") or {}).get("data")) or []
                if not msgs:
                    continue

                latest = msgs[0]
                msg_id = str(latest.get("id") or "")
                sender = latest.get("from") or {}
                sender_id = str(sender.get("id") or "")
                sender_uname = (sender.get("username") or "").lower()
                text = (latest.get("message") or "").strip()

                if not msg_id or not sender_id or not text:
                    continue
                if sender_id == ig_user_id or sender_uname == my_username:
                    continue

                created_raw = latest.get("created_time") or ""
                if created_raw:
                    try:
                        created_dt = datetime.datetime.fromisoformat(
                            created_raw.replace("Z", "+00:00")
                        )
                        if (now_utc - created_dt).total_seconds() > 86400:
                            continue
                    except Exception:
                        pass

                msg_key = f"ig:dm_replied:{msg_id}"
                cd_key = f"ig:dm_user_cd:{sender_id}"
                try:
                    if not await redis_client.set(msg_key, "1", ex=86400 * 30, nx=True):
                        continue
                    if not await redis_client.set(cd_key, "1", ex=3600 * 6, nx=True):
                        continue
                except Exception as e:
                    logger.debug(f"IG DM responder redis error: {e}")
                    continue

                async with session.post(
                    f"{GRAPH_BASE}/{ig_user_id}/messages",
                    params={"access_token": token},
                    json={"recipient": {"id": sender_id}, "message": {"text": _DM_TEXT}},
                ) as sr:
                    if sr.status < 400:
                        replied_now += 1
                        try:
                            await redis_client.incr("ig:stats:dms")
                        except Exception:
                            pass
                    else:
                        err_body = await sr.text()
                        logger.warning(
                            f"IG DM reply failed ({sr.status}) for {sender_id}: {err_body[:160]}"
                        )

            if replied_now:
                logger.info(f"IG DM responder: replied to {replied_now} new message(s)")
        except Exception as e:
            logger.warning(f"IG DM responder poll error: {e}")
    return replied_now


async def publish_next_scheduled_story(force: bool = False) -> dict[str, Any]:
    """Публикует следующую сторис из очереди STORY_PACK в Instagram."""
    token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    if not token or not ig_user_id:
        return {"ok": False, "error": "Нет IG_ACCESS_TOKEN / IG_USER_ID"}

    cfg = await get_ig_settings()
    if not force and not cfg["stories_auto"]:
        return {"ok": False, "error": "Авто-сторис выключены"}

    idx = cfg["story_idx"]
    if idx >= len(STORY_PACK):
        return {"ok": False, "error": "Очередь сторис (5/5) уже опубликована"}

    if not force:
        today_str = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        lock_key = f"ig:stories:daily:{today_str}"
        try:
            if not await redis_client.set(lock_key, "1", ex=86400, nx=True):
                return {"ok": False, "error": "Сегодня сторис уже выходила"}
        except Exception:
            pass

    fname, title = STORY_PACK[idx]
    img_url = f"{STORY_CDN_BASE}/{fname}"
    timeout = aiohttp.ClientTimeout(total=45)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        try:
            async with session.post(
                f"{GRAPH_BASE}/{ig_user_id}/media",
                data={"media_type": "STORIES", "image_url": img_url, "access_token": token},
            ) as r:
                body = await r.json()
                if r.status >= 400 or "id" not in body:
                    return {"ok": False, "error": f"Create failed: {body}"}
                cid = body["id"]

            for _ in range(12):
                async with session.get(
                    f"{GRAPH_BASE}/{cid}",
                    params={"fields": "status_code", "access_token": token},
                ) as sr:
                    sdata = await sr.json()
                    if sdata.get("status_code") == "FINISHED":
                        break
                await asyncio.sleep(2)

            async with session.post(
                f"{GRAPH_BASE}/{ig_user_id}/media_publish",
                data={"creation_id": cid, "access_token": token},
            ) as pr:
                pdata = await pr.json()
                if pr.status >= 400 or "id" not in pdata:
                    return {"ok": False, "error": f"Publish failed: {pdata}"}

            await redis_client.set("ig:stories:idx", str(idx + 1))
            logger.info(f"IG scheduled story published [{idx + 1}/{len(STORY_PACK)}]: {title} -> {pdata['id']}")
            return {"ok": True, "id": pdata["id"], "title": title, "index": idx + 1, "total": len(STORY_PACK)}
        except Exception as e:
            logger.warning(f"IG story publish error: {e}")
            return {"ok": False, "error": str(e)}


async def publish_next_carousel_post(force: bool = False) -> dict[str, Any]:
    """Публикует отложенную карусель в ленту Instagram (не раньше publish_after)."""
    token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    if not token or not ig_user_id:
        return {"ok": False, "error": "Нет IG_ACCESS_TOKEN / IG_USER_ID"}

    cfg = await get_ig_settings()
    idx = cfg["post_idx"]
    if idx >= len(CAROUSEL_QUEUE):
        return {"ok": False, "error": "Очередь каруселей уже опубликована"}

    item = CAROUSEL_QUEUE[idx]
    today_str = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    if not force and today_str < item["publish_after"]:
        return {"ok": False, "error": f"Запланировано на {item['publish_after']}"}

    lock_key = f"ig:posts:published:{item['id']}"
    if not force:
        try:
            if not await redis_client.set(lock_key, "1", ex=86400 * 30, nx=True):
                return {"ok": False, "error": "Эта карусель уже опубликована"}
        except Exception:
            pass

    timeout = aiohttp.ClientTimeout(total=60)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        try:
            child_ids = []
            for slide_url in item["slides"]:
                is_video_slide = slide_url.lower().split("?")[0].endswith(".mp4")
                slide_data = (
                    {
                        "media_type": "VIDEO",
                        "video_url": slide_url,
                        "is_carousel_item": "true",
                        "access_token": token,
                    }
                    if is_video_slide
                    else {
                        "image_url": slide_url,
                        "is_carousel_item": "true",
                        "access_token": token,
                    }
                )
                async with session.post(
                    f"{GRAPH_BASE}/{ig_user_id}/media",
                    data=slide_data,
                ) as r:
                    body = await r.json()
                    if r.status >= 400 or "id" not in body:
                        return {"ok": False, "error": f"Slide failed: {body}"}
                    child_id = body["id"]
                    if is_video_slide:
                        for _ in range(30):
                            async with session.get(
                                f"{GRAPH_BASE}/{child_id}",
                                params={"fields": "status_code", "access_token": token},
                            ) as vsr:
                                vcode = (await vsr.json()).get("status_code")
                                if vcode == "FINISHED":
                                    break
                                if vcode in ("ERROR", "EXPIRED"):
                                    return {"ok": False, "error": f"Video slide processing failed: {vcode}"}
                            await asyncio.sleep(3)
                    child_ids.append(child_id)

            async with session.post(
                f"{GRAPH_BASE}/{ig_user_id}/media",
                data={
                    "media_type": "CAROUSEL",
                    "children": ",".join(child_ids),
                    "caption": item["caption"],
                    "access_token": token,
                },
            ) as cr:
                cbody = await cr.json()
                if cr.status >= 400 or "id" not in cbody:
                    return {"ok": False, "error": f"Carousel container failed: {cbody}"}
                cid = cbody["id"]

            for _ in range(15):
                async with session.get(
                    f"{GRAPH_BASE}/{cid}",
                    params={"fields": "status_code", "access_token": token},
                ) as sr:
                    if (await sr.json()).get("status_code") == "FINISHED":
                        break
                await asyncio.sleep(2)

            async with session.post(
                f"{GRAPH_BASE}/{ig_user_id}/media_publish",
                data={"creation_id": cid, "access_token": token},
            ) as pr:
                pdata = await pr.json()
                if pr.status >= 400 or "id" not in pdata:
                    return {"ok": False, "error": f"Carousel publish failed: {pdata}"}

            await redis_client.set("ig:posts:idx", str(idx + 1))
            logger.info(f"IG scheduled carousel published: {item['title']} -> {pdata['id']}")
            vk_res = await crosspost_carousel_to_vk(item["slides"], item["caption"])
            return {"ok": True, "id": pdata["id"], "title": item["title"], "vk": vk_res}
        except Exception as e:
            logger.warning(f"IG carousel publish error: {e}")
            return {"ok": False, "error": str(e)}


async def publish_next_scheduled_reel(force: bool = False) -> dict[str, Any]:
    """Публикует отложенный Reels из REELS_QUEUE в заданное время UTC."""
    token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    if not token or not ig_user_id:
        return {"ok": False, "error": "Нет IG_ACCESS_TOKEN / IG_USER_ID"}

    now_utc = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    for item in REELS_QUEUE:
        target_dt = datetime.datetime.fromisoformat(item["publish_at_utc"])

        # За 1 час до выхода Reels автоматически публикуем прогрев-сторис с пасхалкой
        teaser_url = item.get("teaser_story_url")
        teaser_dt = target_dt - datetime.timedelta(hours=1)
        if teaser_url and teaser_dt <= now_utc < target_dt:
            t_lock = f"ig:reels:teaser:{item['id']}"
            try:
                if await redis_client.set(t_lock, "1", ex=86400 * 60, nx=True):
                    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as t_sess:
                        try:
                            async with t_sess.post(
                                f"{GRAPH_BASE}/{ig_user_id}/media",
                                data={
                                    "media_type": "STORIES",
                                    "image_url": teaser_url,
                                    "access_token": token,
                                },
                            ) as tr:
                                tbody = await tr.json()
                                if tr.status < 400 and "id" in tbody:
                                    tcid = tbody["id"]
                                    for _ in range(12):
                                        async with t_sess.get(
                                            f"{GRAPH_BASE}/{tcid}",
                                            params={"fields": "status_code", "access_token": token},
                                        ) as tsr:
                                            tsdata = await tsr.json()
                                            if tsdata.get("status_code") == "FINISHED":
                                                break
                                        await asyncio.sleep(3)
                                    async with t_sess.post(
                                        f"{GRAPH_BASE}/{ig_user_id}/media_publish",
                                        data={"creation_id": tcid, "access_token": token},
                                    ) as tpr:
                                        tpdata = await tpr.json()
                                        if tpr.status < 400 and "id" in tpdata:
                                            logger.info(f"IG teaser Story published (1h before {item['id']}): {tpdata['id']}")
                                        else:
                                            await redis_client.delete(t_lock)
                                else:
                                    await redis_client.delete(t_lock)
                        except Exception as te:
                            await redis_client.delete(t_lock)
                            logger.warning(f"IG teaser Story error ({item['id']}): {te}")
            except Exception:
                pass

        if not force and now_utc < target_dt:
            continue

        lock_key = f"ig:reels:published:{item['id']}"
        try:
            if not await redis_client.set(lock_key, "1", ex=86400 * 60, nx=True):
                continue
        except Exception:
            if not force:
                continue

        timeout = aiohttp.ClientTimeout(total=120)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            try:
                async with session.post(
                    f"{GRAPH_BASE}/{ig_user_id}/media",
                    data={
                        "media_type": "REELS",
                        "video_url": item["video_url"],
                        "caption": item["caption"],
                        "share_to_feed": "true",
                        "access_token": token,
                    },
                ) as r:
                    cbody = await r.json()
                    if r.status >= 400 or "id" not in cbody:
                        await redis_client.delete(lock_key)
                        return {"ok": False, "error": f"Reel container failed: {cbody}"}
                    cid = cbody["id"]

                for _ in range(36):
                    async with session.get(
                        f"{GRAPH_BASE}/{cid}",
                        params={"fields": "status_code,status", "access_token": token},
                    ) as sr:
                        sdata = await sr.json()
                        code = sdata.get("status_code")
                        if code == "FINISHED":
                            break
                        if code in ("ERROR", "EXPIRED"):
                            await redis_client.delete(lock_key)
                            return {"ok": False, "error": f"Reel processing failed: {sdata}"}
                    await asyncio.sleep(5)

                async with session.post(
                    f"{GRAPH_BASE}/{ig_user_id}/media_publish",
                    data={"creation_id": cid, "access_token": token},
                ) as pr:
                    pdata = await pr.json()
                    if pr.status >= 400 or "id" not in pdata:
                        await redis_client.delete(lock_key)
                        return {"ok": False, "error": f"Reel publish failed: {pdata}"}

                logger.info(f"IG scheduled Reel published: {item['title']} -> {pdata['id']}")
                vk_res = await crosspost_reel_to_vk(item["video_url"], item["title"], item["caption"])
                return {"ok": True, "id": pdata["id"], "title": item["title"], "vk": vk_res}
            except Exception as e:
                await redis_client.delete(lock_key)
                logger.warning(f"IG Reel publish error: {e}")
                return {"ok": False, "error": str(e)}
    return {"ok": False, "error": "Нет готовых к публикации Reels"}


_LAST_PROMO_STORY_BYTES: bytes = b""
def _make_promo_story_tmp() -> str:
    fd, path = tempfile.mkstemp(prefix="daily_promo_story_", suffix=".jpg")
    os.close(fd)
    return path


_PROMO_STORY_TMP = _make_promo_story_tmp()


def render_daily_promo_story_bytes(code: str, energy: int) -> bytes:
    """Рендерит 1080x1920 сторис с промокодом и суммой поверх templates/promo_story_bg.jpg."""
    global _LAST_PROMO_STORY_BYTES, _PROMO_STORY_TMP
    import io
    from pathlib import Path
    from PIL import Image, ImageDraw, ImageFont

    root = Path(__file__).resolve().parents[2]
    tpl_path = root / "templates" / "promo_story_bg.jpg"
    font_path = root / "Lora-Bold.ttf"
    if not tpl_path.exists():
        return b""

    img = Image.open(tpl_path).convert("RGB")
    draw = ImageDraw.Draw(img)
    w, h = img.size

    try:
        code_font = ImageFont.truetype(str(font_path), 76)
        sub_font = ImageFont.truetype(str(font_path), 46)
    except Exception:
        code_font = ImageFont.load_default()
        sub_font = ImageFont.load_default()

    # Центр пустой золотой рамки на шаблоне 1080x1920
    cx = w // 2
    code_y = int(h * 0.478)
    sub_y = int(h * 0.538)

    # Тень + золотой код
    draw.text((cx + 3, code_y + 4), code, font=code_font, fill=(10, 8, 20), anchor="mm")
    draw.text((cx, code_y), code, font=code_font, fill=(255, 228, 148), anchor="mm")

    reward_line = f"+{energy} ЭНЕРГИИ"
    draw.text((cx + 2, sub_y + 3), reward_line, font=sub_font, fill=(10, 8, 20), anchor="mm")
    draw.text((cx, sub_y), reward_line, font=sub_font, fill=(246, 240, 255), anchor="mm")

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92, optimize=True)
    data = buf.getvalue()
    _LAST_PROMO_STORY_BYTES = data
    try:
        fd, tmp_path = tempfile.mkstemp(prefix="daily_promo_story_", suffix=".jpg")
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        _PROMO_STORY_TMP = tmp_path
    except Exception:
        pass
    return data


async def daily_promo_story_handler(request: Any) -> Any:
    """Отдаёт последнюю сгенерированную картинку сторис с промокодом дня для Instagram Graph API."""
    from aiohttp import web

    data = _LAST_PROMO_STORY_BYTES
    read_path = os.path.join(tempfile.gettempdir(), os.path.basename(_PROMO_STORY_TMP))
    if not data and os.path.exists(read_path):
        try:
            with open(read_path, "rb") as f:
                data = f.read()
        except Exception:
            data = b""
    if not data:
        return web.Response(status=404, text="No daily promo story rendered yet")
    return web.Response(body=data, content_type="image/jpeg")


async def send_daily_story_promo(force: bool = False, energy_override: Optional[int] = None) -> dict[str, Any]:
    """В 10:00 МСК создаёт ежедневный промокод (50–500 ✨ на 10 человек, 1 в руки), рендерит сторис и публикует в Instagram."""
    from database.core import create_hidden_promo, generate_promo_code

    today_str = datetime.datetime.now(datetime.timezone.utc).strftime("%m%d")
    dedup_key = f"ig:daily_promo:{today_str}"
    if not force:
        try:
            if not await redis_client.set(dedup_key, "1", ex=86400 * 2, nx=True):
                return {"ok": False, "error": "already_sent_today"}
        except Exception:
            pass

    env_energy = os.getenv("IG_DAILY_PROMO_ENERGY", "").strip()
    if energy_override and energy_override > 0:
        energy = int(energy_override)
    elif env_energy.isdigit() and int(env_energy) > 0:
        energy = int(env_energy)
    else:
        energy = random.randrange(50, 501, 10)
    max_uses = int(os.getenv("IG_DAILY_PROMO_USES", "10") or 10)
    code = generate_promo_code(f"DAY{today_str}")
    created = await create_hidden_promo(code, energy, max_uses)
    if not created:
        return {"ok": False, "error": "db_create_failed"}

    img_bytes = render_daily_promo_story_bytes(code, energy)
    story_published_id = ""
    ig_token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    base_url = (os.getenv("WEBHOOK_BASE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")

    if img_bytes and ig_token and ig_user_id and base_url:
        story_url = f"{base_url}/tg/daily_promo_story.jpg?v={code}"
        try:
            timeout = aiohttp.ClientTimeout(total=45)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    f"{GRAPH_BASE}/{ig_user_id}/media",
                    data={"image_url": story_url, "media_type": "STORIES", "access_token": ig_token},
                ) as cr:
                    cdata = await cr.json()
                    if cr.status < 400 and cdata.get("id"):
                        cid = cdata["id"]
                        await asyncio.sleep(4)
                        async with session.post(
                            f"{GRAPH_BASE}/{ig_user_id}/media_publish",
                            data={"creation_id": cid, "access_token": ig_token},
                        ) as pr:
                            pdata = await pr.json()
                            if pr.status < 400 and pdata.get("id"):
                                story_published_id = str(pdata["id"])
        except Exception as e:
            logger.warning(f"Daily promo story IG publish error: {e}")

    tg_token = os.getenv("TG_BOT_TOKEN", "").strip()
    admin_id = (os.getenv("TG_ADMIN_ID") or os.getenv("ADMIN_TG_ID") or "").strip().split(",")[0].strip()
    if tg_token and admin_id:
        ig_status = f"✅ Опубликовано в Instagram Stories (id: {story_published_id})" if story_published_id else "ℹ️ Картинка готова (IG автопост пропущен или не настроен)"
        msg_text = (
            f"☀️ <b>Промокод дня для Stories (10:00 МСК)</b>\n\n"
            f"🎟 Код: <code>{code}</code>\n"
            f"✨ Номинал: <b>{energy} ✨</b> · Лимит: <b>{max_uses}</b> человек (1 в руки)\n"
            f"📸 {ig_status}\n"
            f"🔗 Ссылка: <code>https://t.me/ANTITAR_BOT?start=promo_{code}</code>"
        )
        try:
            timeout = aiohttp.ClientTimeout(total=15)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                await session.post(
                    f"https://api.telegram.org/bot{tg_token}/sendMessage",
                    json={"chat_id": int(admin_id), "text": msg_text, "parse_mode": "HTML"},
                )
        except Exception as e:
            logger.warning(f"Daily story promo TG notify error: {e}")

    logger.info(f"Daily story promo created: {code} ({energy} energy, {max_uses} uses, story={story_published_id})")
    return {"ok": True, "code": code, "energy": energy, "max_uses": max_uses, "story_id": story_published_id}


TEASER_STORIES_QUEUE = [
    {
        "id": "teaser_ep04_hermit",
        "publish_at_utc": "2026-12-11T13:00:00",  # 11.12 18:00 (+05:00) — за час до Отшельника
        "image_url": "https://antitar.ru/assets/ig-stories/teasers/teaser_ep04_hermit.jpg",
    },
    {
        "id": "teaser_ep05_vlad",
        "publish_at_utc": "2026-12-12T06:00:00",  # 12.12 11:00 (+05:00) — за час до Влада
        "image_url": "https://antitar.ru/assets/ig-stories/teasers/teaser_ep05_vlad.jpg",
    },
]


async def publish_next_scheduled_teaser() -> dict[str, Any]:
    """Публикует отложенные тизер-сторис за час до выхода роликов из родного планера Instagram."""
    token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    if not token or not ig_user_id:
        return {"ok": False, "error": "IG_ACCESS_TOKEN/IG_USER_ID not set"}

    now_utc = datetime.datetime.now(datetime.timezone.utc)
    timeout = aiohttp.ClientTimeout(total=45)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        for item in TEASER_STORIES_QUEUE:
            pub_dt = datetime.datetime.fromisoformat(item["publish_at_utc"]).replace(tzinfo=datetime.timezone.utc)
            if now_utc < pub_dt:
                continue
            lock_key = f"ig:teaser_pub:{item['id']}"
            try:
                if not await redis_client.set(lock_key, "1", ex=86400 * 30, nx=True):
                    continue
            except Exception:
                continue
            try:
                async with session.post(
                    f"{GRAPH_BASE}/{ig_user_id}/media",
                    data={"image_url": item["image_url"], "media_type": "STORIES", "access_token": token},
                ) as cr:
                    cdata = await cr.json()
                    if cr.status >= 400 or not cdata.get("id"):
                        await redis_client.delete(lock_key)
                        continue
                    cid = cdata["id"]
                await asyncio.sleep(4)
                async with session.post(
                    f"{GRAPH_BASE}/{ig_user_id}/media_publish",
                    data={"creation_id": cid, "access_token": token},
                ) as pr:
                    pdata = await pr.json()
                    if pr.status < 400 and pdata.get("id"):
                        logger.info(f"IG scheduled teaser published: {item['id']} -> {pdata['id']}")
                        return {"ok": True, "id": pdata["id"], "teaser": item["id"]}
                    await redis_client.delete(lock_key)
            except Exception as e:
                await redis_client.delete(lock_key)
                logger.warning(f"IG teaser publish error ({item['id']}): {e}")
    return {"ok": False, "error": "no_due_teasers"}


# Глобальная пауза всех обращений к Instagram Graph API (до снятия блокировки).
# Чтобы включить обратно — установить IG_API_ENABLED=1 в переменных окружения Render.
IG_API_PAUSED = os.getenv("IG_API_ENABLED", "0").strip().lower() not in ("1", "true", "yes")


def register_ig_responder_job(scheduler: AsyncIOScheduler) -> Optional[object]:
    """Регистрирует 5-минутный крон автоответчика, утренние сторис (10:00 MSK), промокод дня, карусели и отложенные Reels."""
    if IG_API_PAUSED:
        logger.warning("IG API PAUSED (IG_API_ENABLED != 1): all Instagram jobs skipped")
        return None
    scheduler.add_job(
        send_daily_story_promo,
        trigger=CronTrigger(hour=6, minute=0, timezone=datetime.timezone.utc),  # 11:00 (+05:00) / 09:00 МСК
        id="tg_ig_daily_story_promo",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    if not os.getenv("IG_ACCESS_TOKEN") or not os.getenv("IG_USER_ID"):
        logger.info("IG responder skipped: IG_ACCESS_TOKEN or IG_USER_ID not set")
        return None
    scheduler.add_job(
        publish_next_scheduled_story,
        trigger=CronTrigger(hour=13, minute=0, timezone=datetime.timezone.utc),  # 18:00 (+05:00) / 16:00 МСК
        id="tg_ig_daily_story",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        publish_next_carousel_post,
        trigger=CronTrigger(hour=9, minute=0, timezone=datetime.timezone.utc),  # 14:00 (+05:00) / 12:00 МСК
        id="tg_ig_scheduled_carousel",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        publish_next_scheduled_teaser,
        trigger=IntervalTrigger(minutes=5),
        id="tg_ig_scheduled_teasers",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        publish_next_scheduled_reel,
        trigger=IntervalTrigger(minutes=5),
        id="tg_ig_scheduled_reels",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        poll_instagram_dms,
        trigger=IntervalTrigger(minutes=10),
        id="tg_ig_dm_responder",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    return scheduler.add_job(
        poll_instagram_comments,
        trigger=IntervalTrigger(minutes=30),
        id="tg_ig_comment_responder",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
