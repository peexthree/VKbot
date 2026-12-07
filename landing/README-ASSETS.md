# АНТИ-ТАР — Графический и анимированный SVG-пак
Собрано строго по ТЗ для https://antitar.vercel.app/

## Структура пака (30 файлов)

### 1. Анимированные SVG-иконки (landing/assets/icons/)
- Hero / UI: sparkles-energy.svg, shield-antifraud.svg, vk-portal.svg, age-18.svg, zoom-expand.svg, arrow-swipe.svg, card-spark.svg
- #demo (32x32): ghost-window.svg, eye-scan.svg, palm-scan.svg, pdf-grimoire.svg
- #pricing (48x48): tier-free.svg, tier-satellite.svg, tier-oracle.svg, tier-vip.svg
- #tech (40x40): tech-ghost-ui.svg, tech-memory-tags.svg, tech-fair-billing.svg, tech-pdf-export.svg

Все SVG: чистый вектор без <image>, stroke-width="1.5", глобально уникальные ID (antitar-*), @keyframes + @media (prefers-reduced-motion: reduce).

### 2. Фоны, паттерны и карточная графика (landing/assets/bg/)
- card-back-custom.webp (600x800, 3:4)
- hero-nebula.webp (1920x1080)
- sacred-grid.svg (240x240, бесшовный тайл, 4-5% альфа)
- ritual-altar-bg.webp (1400x800)
- noise-overlay.png (256x256, бесшовное зерно 3-5% альфа)

### 3. UI-макеты и соцсети (landing/assets/ui/)
- og-cover.jpg (1200x630)
- pdf-preview-mockup.webp (900x650)
- vk-chat-bg.webp (400x600)

### 4. Фавиконки (landing/)
- favicon.svg (64x64)
- apple-touch-icon.png (180x180, без прозрачности, фон #08070d)
- icon-512.png (512x512)
