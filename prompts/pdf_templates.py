# -*- coding: utf-8 -*-
"""Премиальные HTML/CSS-шаблоны WeasyPrint для PDF-отчётов АНТИ-ТАР."""


def _build_common_css(
    *,
    accent: str,
    accent_rgb: str,
    accent_light: str,
    page_tint: str,
    wrapper_bg: str,
    panel_bg: str,
    text_color: str,
    muted_color: str,
) -> str:
    """Единая редакционная CSS-система для всех PDF-отчётов (full-bleed A4 без белых полей)."""
    bg_layer = (
        f"linear-gradient({page_tint}, {page_tint}), "
        "url('cards/uslugi/pdf_background_final.png') no-repeat center center"
        if page_tint
        else "url('cards/uslugi/pdf_background_final.png') no-repeat center center"
    )
    return f"""
        @font-face {{
            font-family: 'Lora';
            src: url('Lora-Regular.ttf') format('truetype');
            font-weight: 400;
            font-style: normal;
        }}
        @font-face {{
            font-family: 'Lora';
            src: url('Lora-Bold.ttf') format('truetype');
            font-weight: 700;
            font-style: normal;
        }}

        @page {{
            size: A4;
            margin: 18mm 16mm 21mm 16mm;
            background: #100b1a {bg_layer};
            background-size: 210mm 297mm;
            @bottom-left {{
                content: "АНТИ-ТАР • САКРАЛЬНАЯ АНАЛИТИКА";
                font-family: 'Lora', serif;
                font-size: 7.5pt;
                letter-spacing: 1.6px;
                color: rgba({accent_rgb}, 0.50);
                vertical-align: top;
                padding-top: 3mm;
            }}
            @bottom-right {{
                content: counter(page) " / " counter(pages);
                font-family: 'Lora', serif;
                font-size: 8.5pt;
                font-weight: 700;
                color: rgba({accent_rgb}, 0.72);
                vertical-align: top;
                padding-top: 3mm;
            }}
        }}
        @page :first {{
            margin: 0;
            @bottom-left {{
                content: none;
            }}
            @bottom-right {{
                content: none;
            }}
        }}

        * {{
            box-sizing: border-box;
        }}
        body {{
            margin: 0;
            padding: 0;
            font-family: 'Lora', serif;
            background: transparent;
            color: {text_color};
            -webkit-print-color-adjust: exact;
        }}

        /* ---------------- ОБЛОЖКА (СТР. 1) ---------------- */
        .cover {{
            height: 297mm;
            width: 210mm;
            position: relative;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            padding: 24mm 20mm 26mm 20mm;
            text-align: center;
            overflow: hidden;
            page-break-after: always;
        }}
        .logo-top {{
            display: block;
            width: 136px;
            max-width: 28%;
            margin: 0 auto 18px auto;
        }}
        .cover-media {{
            display: block;
            max-width: 82mm;
            max-height: 82mm;
            width: auto;
            height: auto;
            object-fit: contain;
            margin: 0 auto 22px auto;
            border-radius: 14px;
            border: 2px solid {accent};
            box-shadow: 0 14px 36px rgba(0, 0, 0, 0.7), 0 0 28px rgba({accent_rgb}, 0.35);
        }}
        .cover-media-circle {{
            border-radius: 50%;
            width: 72mm;
            height: 72mm;
            object-fit: cover;
        }}
        .cover-card {{
            position: relative;
            background: rgba(15, 10, 26, 0.90);
            border: 1.5px solid rgba({accent_rgb}, 0.78);
            border-radius: 16px;
            box-shadow: 0 18px 48px rgba(0, 0, 0, 0.72), 0 0 32px rgba({accent_rgb}, 0.22);
            padding: 26px 34px 24px 34px;
            width: 100%;
            max-width: 152mm;
            margin: 0 auto;
        }}
        .cover-kicker {{
            font-size: 9pt;
            letter-spacing: 3.4px;
            color: {accent};
            text-transform: uppercase;
            font-weight: 700;
            margin-bottom: 10px;
        }}
        .cover-ritual-title {{
            font-size: 23pt;
            font-weight: 700;
            color: #ffffff;
            letter-spacing: 1.4px;
            line-height: 1.24;
            text-transform: uppercase;
            margin: 0 0 14px 0;
        }}
        .cover-divider {{
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 12px;
            margin: 0 auto 18px auto;
            color: {accent};
            font-size: 10pt;
            letter-spacing: 5px;
        }}
        .cover-divider::before,
        .cover-divider::after {{
            content: "";
            display: inline-block;
            width: 44px;
            height: 1px;
            background: rgba({accent_rgb}, 0.45);
        }}
        .meta-table {{
            width: 100%;
            border-collapse: collapse;
            text-align: left;
            font-size: 10.5pt;
            line-height: 1.55;
        }}
        .meta-table td {{
            padding: 6px 8px;
            border-bottom: 1px solid rgba({accent_rgb}, 0.14);
            vertical-align: top;
        }}
        .meta-table tr:last-child td {{
            border-bottom: none;
        }}
        .meta-label {{
            width: 34%;
            color: {muted_color};
            font-size: 9pt;
            letter-spacing: 1.2px;
            text-transform: uppercase;
            font-weight: 700;
        }}
        .meta-value {{
            width: 66%;
            color: {accent_light};
            font-weight: 700;
        }}
        .cover-footer {{
            position: absolute;
            bottom: 14mm;
            left: 0;
            right: 0;
            font-size: 8pt;
            letter-spacing: 2.8px;
            color: rgba({accent_rgb}, 0.62);
            text-transform: uppercase;
        }}

        /* ---------------- КОНТЕНТНЫЕ СТРАНИЦЫ ---------------- */
        .page-body {{
            position: relative;
        }}
        .section-header {{
            text-align: center;
            background: {wrapper_bg};
            border: 1px solid rgba({accent_rgb}, 0.30);
            border-radius: 14px;
            padding: 18px 24px 16px 24px;
            margin-bottom: 16px;
            page-break-after: avoid;
            break-after: avoid;
        }}
        .section-header-kicker {{
            font-size: 8pt;
            letter-spacing: 2.8px;
            text-transform: uppercase;
            color: {accent};
            font-weight: 700;
            margin-bottom: 6px;
        }}
        .content-title {{
            font-size: 18pt;
            font-weight: 700;
            color: #ffffff;
            margin: 0;
            letter-spacing: 1.2px;
            text-transform: uppercase;
            line-height: 1.25;
        }}
        .content-subtitle {{
            font-size: 9.5pt;
            color: {muted_color};
            margin-top: 6px;
            letter-spacing: 0.4px;
        }}
        .badge {{
            display: inline-block;
            background: {accent};
            color: #0d0a16;
            font-weight: 700;
            font-size: 9.5pt;
            padding: 5px 16px;
            border-radius: 20px;
            margin-top: 12px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}

        .panel {{
            background: {panel_bg};
            border: 1px solid rgba({accent_rgb}, 0.24);
            border-left: 3.5px solid {accent};
            border-radius: 12px;
            padding: 18px 22px;
            margin: 0 0 15px 0;
            orphans: 3;
            widows: 3;
        }}
        .panel h3 {{
            font-size: 12pt;
            font-weight: 700;
            color: {accent_light};
            margin: 0 0 11px 0;
            padding-bottom: 8px;
            border-bottom: 1px solid rgba({accent_rgb}, 0.18);
            text-transform: uppercase;
            letter-spacing: 0.9px;
            page-break-after: avoid;
            break-after: avoid;
        }}
        .panel-body {{
            font-size: 11.2pt;
            line-height: 1.66;
            text-align: left;
            color: {text_color};
        }}
        .panel-body p {{
            margin: 0 0 10px 0;
        }}
        .panel-body p:last-child {{
            margin-bottom: 0;
        }}

        /* Акцентная карточка для аффирмаций и мантр */
        .panel-accent {{
            background: linear-gradient(135deg, rgba({accent_rgb}, 0.14), rgba(18, 12, 32, 0.90));
            border: 1.5px solid rgba({accent_rgb}, 0.55);
            border-radius: 14px;
            padding: 20px 24px;
            margin: 16px 0;
            page-break-inside: avoid;
            break-inside: avoid;
        }}
        .panel-accent h3 {{
            font-size: 12pt;
            font-weight: 700;
            color: {accent_light};
            text-align: center;
            margin: 0 0 14px 0;
            padding-bottom: 10px;
            border-bottom: 1px solid rgba({accent_rgb}, 0.28);
            text-transform: uppercase;
            letter-spacing: 1.2px;
        }}
        .ritual-list {{
            list-style: none;
            margin: 0;
            padding: 0;
        }}
        .ritual-list li {{
            position: relative;
            padding: 8px 12px 8px 26px;
            margin-bottom: 8px;
            background: rgba(12, 8, 22, 0.55);
            border-radius: 8px;
            font-size: 11.2pt;
            line-height: 1.55;
            color: {accent_light};
        }}
        .ritual-list li:last-child {{
            margin-bottom: 0;
        }}
        .ritual-list li::before {{
            content: "✦";
            position: absolute;
            left: 10px;
            top: 8px;
            color: {accent};
            font-size: 9.5pt;
        }}

        /* ---------------- ПРЕЗЕНТАЦИЯ КАРТЫ АРКАНА ---------------- */
        .arcana-showcase {{
            background: {wrapper_bg};
            border: 1.5px solid rgba({accent_rgb}, 0.42);
            border-radius: 16px;
            padding: 22px 24px 20px 24px;
            margin: 16px 0;
            text-align: center;
            page-break-inside: avoid;
            break-inside: avoid;
        }}
        .arcana-kicker {{
            font-size: 8.5pt;
            letter-spacing: 2.8px;
            text-transform: uppercase;
            color: {accent};
            font-weight: 700;
            margin-bottom: 14px;
        }}
        .arcana-frame {{
            display: inline-block;
            padding: 6px;
            border-radius: 14px;
            background: linear-gradient(145deg, rgba({accent_rgb}, 0.45), rgba(20, 14, 34, 0.9));
            box-shadow: 0 14px 36px rgba(0, 0, 0, 0.72), 0 0 24px rgba({accent_rgb}, 0.24);
            margin-bottom: 16px;
        }}
        .arcana-image {{
            display: block;
            max-height: 108mm;
            max-width: 72mm;
            width: auto;
            height: auto;
            object-fit: contain;
            border-radius: 10px;
        }}
        .arcana-name {{
            font-size: 17pt;
            font-weight: 700;
            color: {accent_light};
            letter-spacing: 1.2px;
            text-transform: uppercase;
            margin: 0 0 8px 0;
        }}
        .arcana-desc {{
            font-size: 10.8pt;
            line-height: 1.58;
            color: {text_color};
            max-width: 128mm;
            margin: 0 auto;
        }}

        /* ---------------- ФИНАЛЬНАЯ СТРАНИЦА ---------------- */
        .final-page {{
            height: 256mm;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            position: relative;
            padding: 10mm 8mm 18mm 8mm;
            page-break-before: always;
            break-before: page;
            page-break-inside: avoid;
            break-inside: avoid;
        }}
        .final-logo {{
            width: 148px;
            display: block;
            margin: 0 auto 22px auto;
        }}
        .final-seal {{
            width: 86px;
            height: 86px;
            border-radius: 50%;
            border: 1.5px solid {accent};
            background: rgba(16, 11, 28, 0.88);
            box-shadow: 0 0 28px rgba({accent_rgb}, 0.30);
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            margin: 0 auto 20px auto;
        }}
        .final-seal-icon {{
            font-size: 22pt;
            color: {accent};
            line-height: 1;
        }}
        .final-title {{
            font-weight: 700;
            font-size: 17pt;
            letter-spacing: 2.2px;
            text-transform: uppercase;
            color: #ffffff;
            margin: 0 0 10px 0;
        }}
        .final-guide {{
            font-size: 11.5pt;
            color: {accent_light};
            margin: 0 0 24px 0;
        }}
        .final-quote-box {{
            background: {wrapper_bg};
            border: 1px solid rgba({accent_rgb}, 0.32);
            border-radius: 14px;
            padding: 18px 26px;
            max-width: 138mm;
            margin: 0 auto 22px auto;
        }}
        .final-quote {{
            font-size: 11.5pt;
            line-height: 1.65;
            color: {text_color};
            margin: 0;
        }}
        .final-cta {{
            background: rgba({accent_rgb}, 0.10);
            border: 1px solid rgba({accent_rgb}, 0.42);
            border-radius: 12px;
            padding: 14px 22px;
            max-width: 138mm;
            margin: 0 auto;
        }}
        .final-cta-title {{
            font-size: 9.5pt;
            font-weight: 700;
            letter-spacing: 1.5px;
            text-transform: uppercase;
            color: {accent_light};
            margin: 0 0 6px 0;
        }}
        .final-cta-text {{
            font-size: 9.8pt;
            line-height: 1.5;
            color: {text_color};
            margin: 0;
        }}
        .final-disclaimer {{
            position: absolute;
            bottom: 2mm;
            left: 0;
            right: 0;
            font-size: 8pt;
            color: rgba(240, 230, 210, 0.48);
            letter-spacing: 0.4px;
        }}
    """


def _build_cover_meta_block() -> str:
    return """
            <div class="cover-divider">✦</div>
            <table class="meta-table">
                <tr>
                    <td class="meta-label">Имя</td>
                    <td class="meta-value">{{ user_name }}</td>
                </tr>
                <tr>
                    <td class="meta-label">Точка входа</td>
                    <td class="meta-value">{{ birth_info }}</td>
                </tr>
                {% if character_name %}
                <tr>
                    <td class="meta-label">Проводник</td>
                    <td class="meta-value">{{ character_name }}</td>
                </tr>
                {% endif %}
                {% if current_date %}
                <tr>
                    <td class="meta-label">Дата ритуала</td>
                    <td class="meta-value">{{ current_date }}</td>
                </tr>
                {% endif %}
            </table>
    """


def _build_final_page(title: str, quote: str) -> str:
    return f"""
    <div class="final-page">
        <img src="cards/uslugi/logo.png" class="final-logo" alt="Анти-Тар">
        <div class="final-seal">
            <div class="final-seal-icon">✦</div>
        </div>
        <div class="final-title">{title}</div>
        <div class="final-guide">
            Проводник: {{% if character_name %}}{{{{ character_name }}}}{{% else %}}Анти-Тар{{% endif %}}{{% if current_date %}} • {{{{ current_date }}}}{{% endif %}}
        </div>
        <div class="final-quote-box">
            <p class="final-quote">«{quote}»</p>
        </div>
        <div class="final-cta">
            <div class="final-cta-title">Понравился разбор?</div>
            <p class="final-cta-text">Оставь оценку в боте после прочтения и получи <strong>+50 Энергии звёзд</strong> на следующий ритуал.</p>
        </div>
        <div class="final-disclaimer">
            Диагностика судьбы носит информационно-рекомендательный характер • Храни это знание бережно
        </div>
    </div>
    """


# =====================================================================
# GROUP A: Сигилы и персональные артефакты (Золото / Уголь)
# =====================================================================
GROUP_A_TEMPLATE = (
    """<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <style>"""
    + _build_common_css(
        accent="#d4af37",
        accent_rgb="212, 175, 55",
        accent_light="#ffe8a3",
        page_tint="rgba(14, 10, 22, 0.72)",
        wrapper_bg="rgba(18, 13, 30, 0.88)",
        panel_bg="rgba(24, 18, 38, 0.86)",
        text_color="#f5ead4",
        muted_color="#cbb999",
    )
    + """
    </style>
</head>
<body>
    <div class="cover">
        <img src="cards/uslugi/logo.png" class="logo-top" alt="Анти-Тар">
        {% if sigil_photo %}
        <img src="{{ sigil_photo }}" class="cover-media cover-media-circle" alt="Сигил">
        {% endif %}
        <div class="cover-card">
            <div class="cover-kicker">Персональный Артефакт</div>
            <div class="cover-ritual-title">{{ section_name or 'Печать Изобилия' }}</div>
"""
    + _build_cover_meta_block()
    + """
        </div>
        <div class="cover-footer">АНТИ-ТАР • САКРАЛЬНАЯ АНАЛИТИКА</div>
    </div>

    <div class="page-body">
        <div class="section-header">
            <div class="section-header-kicker">Сакральный Артефакт</div>
            <div class="content-title">{{ section_name or 'Печать Изобилия и Удачи' }}</div>
            <div class="content-subtitle">Геометрия знака, активация и вектор воплощения намерения</div>
        </div>

        {% if geom_analysis %}
        <div class="panel">
            <h3>1. Сакральная Геометрия Знака</h3>
            <div class="panel-body">{{ geom_analysis | safe }}</div>
        </div>
        {% endif %}

        {% if activation_ritual %}
        <div class="panel">
            <h3>2. Ритуал Ментальной Активации</h3>
            <div class="panel-body">{{ activation_ritual | safe }}</div>
        </div>
        {% endif %}

        {% if energy_vector %}
        <div class="panel">
            <h3>3. Энергетический Вектор Действия</h3>
            <div class="panel-body">{{ energy_vector | safe }}</div>
        </div>
        {% endif %}

        {% if focus_mantras %}
        <div class="panel-accent">
            <h3>4. Мантры Фиксации Сознания</h3>
            <ul class="ritual-list">
                {{ focus_mantras | safe }}
            </ul>
        </div>
        {% endif %}
    </div>
"""
    + _build_final_page(
        "Ритуал Сигила Завершён",
        "Символ закреплён в пространстве намерения. Возвращайся к нему в моменты тишины, и вектор событий выстроится сам.",
    )
    + """
</body>
</html>"""
)


# =====================================================================
# GROUP B: Биометрия (Хиромантия / Окуломантия — Серебро / Глубокий синий)
# =====================================================================
GROUP_B_TEMPLATE = (
    """<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <style>"""
    + _build_common_css(
        accent="#9ec4b0",
        accent_rgb="158, 196, 176",
        accent_light="#d9f0e3",
        page_tint="rgba(8, 14, 24, 0.76)",
        wrapper_bg="rgba(14, 22, 38, 0.88)",
        panel_bg="rgba(18, 28, 48, 0.86)",
        text_color="#e6eef7",
        muted_color="#a5bacb",
    )
    + """
    </style>
</head>
<body>
    <div class="cover">
        <img src="cards/uslugi/logo.png" class="logo-top" alt="Анти-Тар">
        {% if eye_photo %}
        <img src="{{ eye_photo }}" class="cover-media cover-media-circle" alt="Радужка">
        {% elif palm_photos and palm_photos[0] %}
        <img src="{{ palm_photos[0] }}" class="cover-media" alt="Линии ладони">
        {% endif %}
        <div class="cover-card">
            <div class="cover-kicker">Сакральная Биометрия</div>
            <div class="cover-ritual-title">{{ section_name or 'Чтение Проекций' }}</div>
"""
    + _build_cover_meta_block()
    + """
        </div>
        <div class="cover-footer">АНТИ-ТАР • САКРАЛЬНАЯ АНАЛИТИКА</div>
    </div>

    <div class="page-body">
        <div class="section-header">
            <div class="section-header-kicker">Биометрический Разбор</div>
            <div class="content-title">{{ section_name or 'Сакральный Читатель Проекций' }}</div>
            <div class="content-subtitle">Расшифровка индивидуальных маркеров и скрытых линий судьбы</div>
        </div>

        {% if palm_photos and palm_photos[1] %}
        <div class="arcana-showcase">
            <div class="arcana-kicker">✦ Правая Ладонь • Реализация Потока ✦</div>
            <div class="arcana-frame">
                <img src="{{ palm_photos[1] }}" class="arcana-image" alt="Правая ладонь">
            </div>
        </div>
        {% endif %}

        {% if iris_or_line_decoding %}
        <div class="panel">
            <h3>1. Дешифровка Внешних Маркеров</h3>
            <div class="panel-body">{{ iris_or_line_decoding | safe }}</div>
        </div>
        {% endif %}

        {% if spiritual_vulnerability %}
        <div class="panel">
            <h3>2. Сакральная Уязвимость и Блоки</h3>
            <div class="panel-body">{{ spiritual_vulnerability | safe }}</div>
        </div>
        {% endif %}

        {% if intuition_unlk %}
        <div class="panel">
            <h3>3. Вектор Раскрытия Интуиции</h3>
            <div class="panel-body">{{ intuition_unlk | safe }}</div>
        </div>
        {% endif %}

        {% if daily_mudras %}
        <div class="panel">
            <h3>4. Практики Сонастройки</h3>
            <div class="panel-body">{{ daily_mudras | safe }}</div>
        </div>
        {% endif %}
    </div>
"""
    + _build_final_page(
        "Чтение Проекций Завершено",
        "Линии тела и зеркало взгляда никогда не лгут. Осознанный выбор сегодня меняет рисунок завтрашнего дня.",
    )
    + """
</body>
</html>"""
)


# =====================================================================
# GROUP C: Древние Оракулы (Янтарь / Бордо)
# =====================================================================
GROUP_C_TEMPLATE = (
    """<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <style>"""
    + _build_common_css(
        accent="#df9a57",
        accent_rgb="223, 154, 87",
        accent_light="#ffd7b0",
        page_tint="rgba(22, 12, 16, 0.74)",
        wrapper_bg="rgba(32, 18, 22, 0.88)",
        panel_bg="rgba(40, 22, 26, 0.86)",
        text_color="#faeae0",
        muted_color="#d1b09c",
    )
    + """
    </style>
</head>
<body>
    <div class="cover">
        <img src="cards/uslugi/logo.png" class="logo-top" alt="Анти-Тар">
        <div class="cover-card">
            <div class="cover-kicker">Древний Оракул</div>
            <div class="cover-ritual-title">{{ section_name or 'Голос Оракула' }}</div>
"""
    + _build_cover_meta_block()
    + """
        </div>
        <div class="cover-footer">АНТИ-ТАР • САКРАЛЬНАЯ АНАЛИТИКА</div>
    </div>

    <div class="page-body">
        <div class="section-header">
            <div class="section-header-kicker">Древний Оракул</div>
            <div class="content-title">{{ section_name or 'Древние Оракулы и Силы Духов' }}</div>
            <div class="content-subtitle">Послание древних сил, работа с тенью и сакральная сонастройка</div>
        </div>

        {% if message_from_abyss %}
        <div class="panel">
            <h3>1. Послание Древних Сил</h3>
            <div class="panel-body">{{ message_from_abyss | safe }}</div>
        </div>
        {% endif %}

        {% if shadow_integration %}
        <div class="panel">
            <h3>2. Интеграция Скрытых Сил</h3>
            <div class="panel-body">{{ shadow_integration | safe }}</div>
        </div>
        {% endif %}

        {% if sacred_taboo %}
        <div class="panel">
            <h3>3. Сакральные Табу</h3>
            <div class="panel-body">{{ sacred_taboo | safe }}</div>
        </div>
        {% endif %}

        {% if astral_totem_ritual %}
        <div class="panel">
            <h3>4. Ритуал Сонастройки</h3>
            <div class="panel-body">{{ astral_totem_ritual | safe }}</div>
        </div>
        {% endif %}
    </div>
"""
    + _build_final_page(
        "Ритуал Оракула Завершён",
        "Тот, кто услышал голос древних знаков и не отвернулся от своей тени, обретает подлинную силу.",
    )
    + """
</body>
</html>"""
)


# =====================================================================
# GROUP D: Астрология и Алхимия Сфер (Бирюза / Ночной индиго)
# =====================================================================
GROUP_D_TEMPLATE = (
    """<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <style>"""
    + _build_common_css(
        accent="#38b2ac",
        accent_rgb="56, 178, 172",
        accent_light="#a7f3d0",
        page_tint="rgba(10, 11, 28, 0.74)",
        wrapper_bg="rgba(16, 18, 40, 0.88)",
        panel_bg="rgba(22, 24, 52, 0.86)",
        text_color="#e6f5f3",
        muted_color="#9ec5c2",
    )
    + """
    </style>
</head>
<body>
    <div class="cover">
        <img src="cards/uslugi/logo.png" class="logo-top" alt="Анти-Тар">
        <div class="cover-card">
            <div class="cover-kicker">Звёздный Резонанс</div>
            <div class="cover-ritual-title">{{ section_name or 'Алхимия Сфер' }}</div>
"""
    + _build_cover_meta_block()
    + """
        </div>
        <div class="cover-footer">АНТИ-ТАР • САКРАЛЬНАЯ АНАЛИТИКА</div>
    </div>

    <div class="page-body">
        <div class="section-header">
            <div class="section-header-kicker">Астрологическая Аналитика</div>
            <div class="content-title">{{ section_name or 'Звёздный Резонанс и Алхимия Сфер' }}</div>
            <div class="content-subtitle">Натальные ритмы, формула баланса и настройка жизненного пространства</div>
            {% if cosmic_frequency_status %}
            <div><span class="badge">{{ cosmic_frequency_status }}</span></div>
            {% endif %}
        </div>

        {% if macrocosm_resonance %}
        <div class="panel">
            <h3>1. Резонанс Макрокосма</h3>
            <div class="panel-body">{{ macrocosm_resonance | safe }}</div>
        </div>
        {% endif %}

        {% if balance_formula %}
        <div class="panel">
            <h3>2. Формула Баланса</h3>
            <div class="panel-body">{{ balance_formula | safe }}</div>
        </div>
        {% endif %}

        {% if space_alignment %}
        <div class="panel">
            <h3>3. Ритуал Сонастройки</h3>
            <div class="panel-body">{{ space_alignment | safe }}</div>
        </div>
        {% endif %}
    </div>
"""
    + _build_final_page(
        "Резонанс Сфер Зафиксирован",
        "Звёзды не принуждают, но освещают лучший маршрут. Двигайся в такт со своим временем.",
    )
    + """
</body>
</html>"""
)


# =====================================================================
# GROUP E: Основные персональные разборы и Таро (Золото / Фиолетовый бархат)
# =====================================================================
GROUP_E_TEMPLATE = (
    """<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <style>"""
    + _build_common_css(
        accent="#d4af37",
        accent_rgb="212, 175, 55",
        accent_light="#ffe8a3",
        page_tint="rgba(14, 10, 26, 0.58)",
        wrapper_bg="rgba(18, 12, 32, 0.88)",
        panel_bg="rgba(24, 16, 40, 0.86)",
        text_color="#f4ead8",
        muted_color="#cbb999",
    )
    + """
    </style>
</head>
<body>
    <div class="cover">
        <img src="cards/uslugi/logo.png" class="logo-top" alt="Анти-Тар">
        <div class="cover-card">
            <div class="cover-kicker">Сакральное Откровение</div>
            <div class="cover-ritual-title">{{ section_name or 'Персональный Разбор' }}</div>
"""
    + _build_cover_meta_block()
    + """
        </div>
        <div class="cover-footer">АНТИ-ТАР • САКРАЛЬНАЯ АНАЛИТИКА</div>
    </div>

    <div class="page-body">
        <div class="section-header">
            <div class="section-header-kicker">Персональный Разбор</div>
            <div class="content-title">{{ section_name or 'Разбор Арканов Таро' }}</div>
            <div class="content-subtitle">Глубинный анализ ключевых энергий, уроков и векторов роста</div>
        </div>

        {% if tarot_arcana_analysis %}
        <div class="panel">
            <h3>{% if karmic_lesson or energy_alignment_tips or daily_affirmations %}1. Глубокий Разбор{% else %}Сакральное Толкование{% endif %}</h3>
            <div class="panel-body">{{ tarot_arcana_analysis | safe }}</div>
        </div>
        {% elif text_content %}
        <div class="panel">
            <h3>Сакральное Толкование</h3>
            <div class="panel-body">{{ text_content | safe }}</div>
        </div>
        {% endif %}

        {% if karmic_lesson %}
        <div class="panel">
            <h3>2. Кармический Урок Ситуации</h3>
            <div class="panel-body">{{ karmic_lesson | safe }}</div>
        </div>
        {% endif %}

        {% if energy_alignment_tips %}
        <div class="panel">
            <h3>3. Советы по Выравниванию Энергии</h3>
            <div class="panel-body">{{ energy_alignment_tips | safe }}</div>
        </div>
        {% endif %}

        {% if daily_affirmations %}
        <div class="panel-accent">
            <h3>4. Сакральные Аффирмации</h3>
            <ul class="ritual-list">
                {{ daily_affirmations | safe }}
            </ul>
        </div>
        {% endif %}

        {% if card_image_path %}
        <div class="arcana-showcase">
            <div class="arcana-kicker">✦ Аркан Вашего Разбора ✦</div>
            <div class="arcana-frame">
                <img src="{{ card_image_path }}" class="arcana-image" alt="{{ card_name or 'Аркан' }}">
            </div>
            {% if card_name %}
            <div class="arcana-name">{{ card_name }}</div>
            {% endif %}
            {% if card_description %}
            <div class="arcana-desc">{{ card_description | safe }}</div>
            {% endif %}
        </div>
        {% endif %}
    </div>
"""
    + _build_final_page(
        "Ритуал Завершён",
        "Пусть знаки судьбы осветят твой путь, а внутренний покой и ясность ведут к верным решениям.",
    )
    + """
</body>
</html>"""
)


# =====================================================================
# TAROT SPREAD TEMPLATE: Специализированный шаблон многокарточных раскладов
# =====================================================================
TAROT_SPREAD_TEMPLATE = (
    """<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <style>"""
    + _build_common_css(
        accent="#d4af37",
        accent_rgb="212, 175, 55",
        accent_light="#ffe8a3",
        page_tint="rgba(14, 10, 24, 0.62)",
        wrapper_bg="rgba(18, 12, 32, 0.88)",
        panel_bg="rgba(24, 16, 40, 0.86)",
        text_color="#f4ead8",
        muted_color="#cbb999",
    )
    + """
        /* ---------------- ГАЛЕРЕЯ КАРТ РАСКЛАДА ---------------- */
        .cards-grid {
            display: flex;
            flex-wrap: wrap;
            justify-content: center;
            gap: 12px;
            margin: 14px 0 20px 0;
        }
        .card-cell {
            background: rgba(20, 14, 34, 0.88);
            border: 1px solid rgba(212, 175, 55, 0.38);
            border-radius: 10px;
            box-shadow: 0 8px 22px rgba(0, 0, 0, 0.55);
            padding: 10px 8px;
            text-align: center;
            page-break-inside: avoid;
            break-inside: avoid;
        }
        .grid-count-1 .card-cell { width: 46%; }
        .grid-count-2 .card-cell { width: 45%; }
        .grid-count-3 .card-cell { width: 31%; }
        .grid-count-4 .card-cell { width: 23%; }
        .grid-count-5 .card-cell { width: 31%; }
        .grid-count-6 .card-cell { width: 31%; }
        .grid-count-7 .card-cell,
        .grid-count-8 .card-cell { width: 23%; }
        .grid-count-9 .card-cell,
        .grid-count-10 .card-cell { width: 18.5%; }

        .card-cell-pos {
            font-size: 7.8pt;
            font-weight: 700;
            color: #d4af37;
            text-transform: uppercase;
            line-height: 1.3;
            margin-bottom: 6px;
            min-height: 24px;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .card-cell-img {
            max-height: 46mm;
            width: auto;
            max-width: 90%;
            object-fit: contain;
            border-radius: 6px;
            border: 1px solid rgba(212, 175, 55, 0.75);
            display: block;
            margin: 0 auto 6px auto;
        }
        .card-cell-name {
            font-size: 9pt;
            font-weight: 700;
            color: #ffffff;
            margin-top: 4px;
            line-height: 1.25;
        }
        .card-cell-sub {
            font-size: 7.5pt;
            color: #cbb999;
            font-style: italic;
            margin-top: 2px;
        }

        /* ---------------- ПАНЕЛИ ПОЗИЦИЙ РАСКЛАДА ---------------- */
        .prologue-box {
            background: rgba(28, 20, 44, 0.88);
            border: 1px solid rgba(212, 175, 55, 0.30);
            border-left: 3.5px solid #d4af37;
            border-radius: 12px;
            padding: 16px 22px;
            margin-bottom: 18px;
            font-size: 11pt;
            line-height: 1.66;
            color: #ffe8a3;
            page-break-inside: avoid;
            break-inside: avoid;
        }
        .prologue-header {
            font-weight: 700;
            font-size: 9.5pt;
            letter-spacing: 1.4px;
            color: #d4af37;
            text-transform: uppercase;
            margin-bottom: 8px;
        }
        .reading-panel {
            background: rgba(24, 16, 40, 0.86);
            border: 1px solid rgba(212, 175, 55, 0.28);
            border-radius: 12px;
            padding: 18px 22px;
            margin-bottom: 16px;
            page-break-inside: avoid;
            break-inside: avoid;
        }
        .reading-panel-header {
            display: flex;
            align-items: center;
            border-bottom: 1px solid rgba(212, 175, 55, 0.22);
            padding-bottom: 10px;
            margin-bottom: 12px;
        }
        .reading-panel-badge {
            background: #d4af37;
            color: #120c18;
            font-weight: 700;
            font-size: 10.5pt;
            width: 26px;
            height: 26px;
            border-radius: 50%;
            display: inline-block;
            text-align: center;
            line-height: 26px;
            margin-right: 12px;
            flex-shrink: 0;
        }
        .reading-panel-title {
            font-size: 11.8pt;
            font-weight: 700;
            color: #ffe8a3;
            letter-spacing: 0.6px;
            text-transform: uppercase;
        }
        .reading-panel-arcana {
            color: #ffffff;
            font-weight: 700;
            font-size: 11.5pt;
            margin-left: 6px;
        }
        .reading-panel-body {
            font-size: 11pt;
            line-height: 1.66;
            text-align: left;
            color: #f4ead8;
        }
        .reading-panel-body p {
            margin: 0 0 10px 0;
        }
        .reading-panel-body p:last-child {
            margin-bottom: 0;
        }
        .synthesis-panel {
            background: linear-gradient(135deg, rgba(212, 175, 55, 0.14), rgba(18, 12, 32, 0.92));
            border: 1.5px solid #d4af37;
            border-radius: 14px;
            padding: 20px 24px;
            margin: 20px 0 12px 0;
            page-break-inside: avoid;
            break-inside: avoid;
        }
        .synthesis-header {
            text-align: center;
            font-size: 12.5pt;
            font-weight: 700;
            color: #ffe8a3;
            letter-spacing: 1.4px;
            text-transform: uppercase;
            margin-bottom: 12px;
            border-bottom: 1px solid rgba(212, 175, 55, 0.30);
            padding-bottom: 10px;
        }
        .synthesis-body {
            font-size: 11.2pt;
            line-height: 1.7;
            text-align: left;
            color: #ffffff;
        }
    </style>
</head>
<body>
    <!-- 1. ОБЛОЖКА -->
    <div class="cover">
        <img src="cards/uslugi/logo.png" class="logo-top" alt="Анти-Тар">
        {% if spread_cover %}
        <img src="{{ spread_cover }}" class="cover-media" alt="{{ spread_title }}">
        {% endif %}
        <div class="cover-card">
            <div class="cover-kicker">Сакральный Расклад Таро</div>
            <div class="cover-ritual-title">«{{ spread_title }}»</div>
"""
    + _build_cover_meta_block()
    + """
        </div>
        <div class="cover-footer">АНТИ-ТАР • САКРАЛЬНАЯ АНАЛИТИКА</div>
    </div>

    <!-- 2. ГАЛЕРЕЯ ВЫПАВШИХ КАРТ -->
    {% if cards_list and cards_list|length > 0 %}
    <div class="page-body" style="page-break-after: always; break-after: page;">
        <div class="section-header">
            <div class="section-header-kicker">Карта Расклада</div>
            <div class="content-title">СВЯЩЕННАЯ КАРТА РАСКЛАДА</div>
            <div class="content-subtitle">Выпавшие Арканы судьбы и их сакральные позиции в круге таинства</div>
        </div>
        <div class="cards-grid grid-count-{{ cards_list|length }}">
            {% for c in cards_list %}
            <div class="card-cell">
                <div class="card-cell-pos">{{ c.pos_title }}</div>
                <img src="{{ c.img_path }}" class="card-cell-img" alt="{{ c.name }}">
                <div class="card-cell-name">{{ c.name }}</div>
                {% if c.subtitle %}
                <div class="card-cell-sub">{{ c.subtitle }}</div>
                {% endif %}
            </div>
            {% endfor %}
        </div>
    </div>
    {% endif %}

    <!-- 3. ДЕТАЛЬНОЕ ТОЛКОВАНИЕ -->
    <div class="page-body">
        <div class="section-header">
            <div class="section-header-kicker">Толкование Позиций</div>
            <div class="content-title">ТАИНСТВО ТОЛКОВАНИЯ</div>
            <div class="content-subtitle">Глубинный разбор каждого Аркана и сакральный резонанс вашей ситуации</div>
        </div>

        {% if prologue %}
        <div class="prologue-box">
            <div class="prologue-header">✦ Слово Проводника ({{ character_name }}) ✦</div>
            <div>{{ prologue | safe }}</div>
        </div>
        {% endif %}

        {% if sections and sections|length > 0 %}
            {% for s in sections %}
            <div class="reading-panel">
                <div class="reading-panel-header">
                    <span class="reading-panel-badge">{{ s.num if s.num else loop.index }}</span>
                    <div>
                        <span class="reading-panel-title">{{ s.title }}</span>
                        {% if s.card_name %}
                        <span class="reading-panel-arcana">— «{{ s.card_name }}»</span>
                        {% endif %}
                    </div>
                </div>
                <div class="reading-panel-body">
                    {{ s.content | safe }}
                </div>
            </div>
            {% endfor %}
        {% else %}
            <div class="reading-panel">
                <div class="reading-panel-header">
                    <span class="reading-panel-badge">✦</span>
                    <span class="reading-panel-title">САКРАЛЬНОЕ ТОЛКОВАНИЕ</span>
                </div>
                <div class="reading-panel-body">
                    {{ formatted_full_text | safe }}
                </div>
            </div>
        {% endif %}

        {% if synthesis %}
        <div class="synthesis-panel">
            <div class="synthesis-header">
                ✦ СИНТЕЗ КАРТ И САКРАЛЬНЫЙ СОВЕТ ✦
            </div>
            <div class="synthesis-body">
                {{ synthesis | safe }}
            </div>
        </div>
        {% endif %}
    </div>

    <!-- 4. ФИНАЛЬНАЯ СТРАНИЦА -->
"""
    + _build_final_page(
        "Ритуал Расклада Завершён",
        "Пусть знаки Арканов осветят твой путь в лабиринте времени, а воля твоя пребудет твёрдой, как алмаз.",
    )
    + """
</body>
</html>"""
)


def get_html_template(section: str) -> str:
    from prompts.services import SERVICE_GROUP_MAP
    from configs.tarot_spreads import TAROT_SPREAD_KEYS

    s_clean = section.lower().strip()
    if s_clean in TAROT_SPREAD_KEYS or s_clean.startswith("tarot_"):
        return TAROT_SPREAD_TEMPLATE

    group = SERVICE_GROUP_MAP.get(s_clean, "E")
    if group == "A":
        return GROUP_A_TEMPLATE
    elif group == "B":
        return GROUP_B_TEMPLATE
    elif group == "C":
        return GROUP_C_TEMPLATE
    elif group == "D":
        return GROUP_D_TEMPLATE
    else:
        return GROUP_E_TEMPLATE
