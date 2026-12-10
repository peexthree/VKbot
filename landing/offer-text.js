// Единый источник текста публичной оферты АНТИ-ТАР.
// Отдаётся в модалку на главной (app.js -> LEGAL_HTML.offer)
// и инжектится на страницу terms.html. Правки вносить только здесь.
window.OFFER_HTML = {
  ru: `
      <p>Настоящий документ является официальным предложением (Публичной офертой) Исполнителя в соответствии со статьёй 437 Гражданского кодекса Российской Федерации.</p>
      <p><strong>АНТИ-ТАР - Таро • Астрология • Интерактивный ИИ-сервис</strong></p>
      <p><strong>Важный дисклеймер:</strong> Все материалы, прогнозы, расклады и ответы Системы носят исключительно развлекательно-информационный, художественный и сатирический характер. Исполнитель не несёт ответственности за жизненные решения, принятые Пользователем на основе сгенерированных текстов.</p>
      <p>Факт использования бота, нажатие кнопки запуска («Начать» / «/Start»), любых кнопок интерфейса или совершение оплаты означает полное, информированное и безоговорочное согласие Пользователя с условиями настоящей Оферты (акцепт Оферты) и <a href="privacy.html" class="legal-link-gold">Политикой конфиденциальности</a>.</p>
      <h4>1. Предмет оферты</h4>
      <p>1.1. Исполнитель предоставляет Пользователю доступ к бесплатному и дополнительному платному цифровому функционалу интерактивного чат-бота и мини-приложения (далее - «Система») в интерфейсах социальной сети ВКонтакте, мессенджера Telegram (<code>@ANTITAR_BOT</code>) и Telegram Mini App.</p>
      <p>1.2. Система генерирует информационно-развлекательные тексты и PDF-отчёты на основе алгоритмов и моделей искусственного интеллекта (Gemini) без участия человека-эксперта.</p>
      <p>1.3. Все услуги оказываются исключительно в цифровой форме непосредственно в диалоге мессенджера или интерфейсе Mini App.</p>
      <h4>2. Отказ от гарантий и ограничение ответственности</h4>
      <p>2.1. Все расклады, прогнозы, карты дня, синастрии, толкования снов, текстовые описания по изображениям и иные материалы Системы являются художественно-развлекательной симуляцией и не претендуют на достоверность, научность или прогностическую точность.</p>
      <p>2.2. Материалы Системы не являются и не могут заменять медицинскую, психологическую, психиатрическую, юридическую, финансовую или любую иную профессиональную консультацию.</p>
      <p>2.3. Пользователь самостоятельно и под свою личную ответственность принимает любые жизненные, финансовые и межличностные решения.</p>
      <p>2.4. В пределах, допускаемых действующим законодательством Российской Федерации, Исполнитель не несёт ответственности за косвенные убытки, упущенную выгоду, эмоциональный дискомфорт или конфликты, возникшие у Пользователя при субъективном восприятии развлекательного контента.</p>
      <p>2.5. Все ИИ-персонажи (скины, имена, манера речи и визуальные стили) являются вымышленными собирательными художественно-сатирическими образами и добросовестными пародиями (ст. 1274 ГК РФ). Система не использует реальные персональные данные, оригинальный голос или биометрию каких-либо живых лиц; любые совпадения случайны. Оплата премиум-скинов компенсирует расходы на серверные мощности, API нейросетей и разработку промптов.</p>
      <p>2.6. Сервис предназначен исключительно для совершеннолетних лиц (18+). Используя бота, Пользователь подтверждает достижение 18-летнего возраста.</p>
      <h4>3. Порядок оплаты и возврат средств</h4>
      <p>3.1. Оплата дополнительных функций (внутренней цифровой единицы «Энергия звёзд» по курсу 10 ✨ = 1 ₽ или тарифов доступа) осуществляется добровольно через платёжные сервисы ЮKassa (ООО НКО «ЮМани»), VK Donut, Lava.top или Telegram Stars. Исполнитель не имеет доступа к реквизитам банковских карт Пользователя.</p>
      <p>3.2. Внутренняя валюта списывается только после успешной генерации ответа Системой. При техническом сбое без выдачи результата списание не производится либо энергия возвращается на баланс.</p>
      <p>3.3. Услуга заключается в мгновенном предоставлении цифрового контента, поэтому после фактического оказания услуги (получения сгенерированного ответа) возврат средств за потреблённую услугу не производится в соответствии с законодательством РФ о цифровом контенте.</p>
      <p>3.4. В Системе полностью отсутствуют скрытые автоматические подписки и рекуррентные списания - любые покупки совершаются только по явному разовому подтверждению Пользователя.</p>
      <h4>4. Минимизация и обработка данных</h4>
      <p>4.1. Сервис работает по принципу минимизации данных: для базового использования не запрашиваются ФИО, паспортные данные, номер телефона и платёжные реквизиты. Адрес электронной почты запрашивается только при добровольном использовании опциональной функции «Привязать Email» (для синхронизации и переноса прогресса между платформами).</p>
      <p>4.2. Для работы интерфейса используется числовой идентификатор пользователя/диалога платформы VK или Telegram. Временное состояние диалога кэшируется в оперативной памяти (Redis), а история разборов, контекстные теги, текстовый профиль и добровольно введённая дата рождения («Карта Судьбы», «Синастрия», прогнозы) хранятся в базе данных (Supabase) до их очистки Пользователем или отзыва согласия в порядке, описанном в <a href="privacy.html" class="legal-link-gold">Политике конфиденциальности</a>. Команда «Сброс аккаунта» удаляет историю разборов, теги, текстовый профиль и временный кэш Redis, сохраняя баланс звёзд, покупки и привязанный email. Фотографии для модулей «Окуломантия» и «Хиромантия» обрабатываются через временные файлы с немедленным удалением после ответа, не сохраняются в БД и не используются для биометрической идентификации (ст. 11 ФЗ № 152-ФЗ).</p>
      <h4>5. Прочие условия и разрешение споров</h4>
      <p>5.1. Исполнитель вправе вносить изменения в настоящую Оферту в одностороннем порядке путём публикации новой редакции.</p>
      <p>5.2. Исполнитель вправе ограничить доступ Пользователя при спаме, попытках взлома, обхода системных промптов (Prompt Injection / Jailbreak) или нарушения правил платформ ВКонтакте и Telegram.</p>
      <p>5.3. К отношениям сторон применяется законодательство Российской Федерации. Досудебные обращения направляются на <a href="mailto:security@appseal.online">security@appseal.online</a> (срок рассмотрения - до 30 календарных дней).</p>
      <p><em>Дата последней редакции: 10 декабря 2026 г.</em></p>
      <div class="legal-requisites">
        <strong>Оператор сервиса:</strong><br/>
        Сычёв Игорь Матвеевич - самозанятый, применяющий специальный налоговый режим «Налог на профессиональный доход» (Федеральный закон № 422-ФЗ).<br/>
        ИНН: 026906141678 · e-mail: <a href="mailto:security@appseal.online">security@appseal.online</a><br/>
        Сообщество VK: <a href="https://vk.ru/taroanti" target="_blank" rel="noopener">https://vk.ru/taroanti</a><br/><br/>
        <em>Реквизиты указаны в соответствии с ч. 4 ст. 4 Федерального закона № 422-ФЗ. Платежи обрабатывает ООО НКО «ЮМани» (ЮKassa), ОГРН 1127711000031, лицензия Банка России № 3510-К; чек направляется плательщику автоматически.</em>
      </div>
    `,
  en: `
      <p>This document is an official Public Offer under Article 437 of the Civil Code of the Russian Federation for the digital entertainment service <strong>ANTI-TAR</strong>.</p>
      <p><strong>Important Disclaimer:</strong> All forecasts, Tarot spreads, and AI outputs are strictly for entertainment, artistic, and satirical purposes. Outputs do not constitute medical, psychological, legal, or financial advice. The service is strictly for Users aged 18+. Using the bot constitutes acceptance of this Offer and the <a href="privacy.html" class="legal-link-gold">Privacy Policy</a>.</p>
      <h4>1. Subject & AI Personas</h4>
      <p>The Operator provides digital entertainment features inside VKontakte and Telegram. All 20 AI personas are fictional satirical archetypes and fair-use parodies (Art. 1274 of the Civil Code of the RF) using no real personal data or biometrics.</p>
      <h4>2. Payments & Refunds</h4>
      <p>Optional Star Energy top-ups (10 ✨ = 1 ₽) and access plans are processed voluntarily via YooKassa (NCO «YooMoney» LLC), VK Donut, Lava.top or Telegram Stars. No hidden subscriptions or auto-charges exist. Energy is deducted only after a successful AI reply; once digital content is delivered, refunds do not apply.</p>
      <h4>3. Data Minimization & Processing</h4>
      <p>For basic usage, the service never asks for your full legal name, ID, phone, or payment card details. An email address is requested only if you voluntarily use the optional «Link Email» feature (with OTP verification) to transfer progress to the mobile app. Active session state is cached in RAM (Redis), while reading history, context tags, text profile, and Fate Map settings are stored in the database (Supabase) until cleared. «Reset Account» erases reading history, tags, text profile, and Redis cache while keeping your star balance, purchases, and linked email. Uploaded photos are processed via temporary files deleted immediately after the reply and are never used for biometrics.</p>
      <h4>4. Governing Law & Disputes</h4>
      <p>Governed by the laws of the Russian Federation with a mandatory 30-day pre-trial claim procedure via <a href="mailto:security@appseal.online">security@appseal.online</a>. Last updated: December 10, 2026.</p>
      <div class="legal-requisites">
        <strong>Service Operator & Contact:</strong><br/>
        Igor Matveevich Sychev - self-employed under the Special Tax Regime «Professional Income Tax» (Federal Law No. 422-FZ).<br/>
        Tax ID (INN): 026906141678 · e-mail: <a href="mailto:security@appseal.online">security@appseal.online</a><br/>
        VK Community: <a href="https://vk.ru/taroanti" target="_blank" rel="noopener">https://vk.ru/taroanti</a><br/><br/>
        <em>Details provided pursuant to Part 4, Art. 4 of Federal Law No. 422-FZ. Payments are processed by NCO «YooMoney» LLC (YooKassa), OGRN 1127711000031, Bank of Russia License No. 3510-K; a receipt is sent to the payer automatically.</em>
      </div>
    `,
};
