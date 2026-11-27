"""Ikki til: o'zbek (lotin) va rus."""
from __future__ import annotations

LANGS = ("uz", "ru")

STR: dict[str, dict[str, str]] = {"uz": {}, "ru": {}}


def _add(key: str, uz: str, ru: str) -> None:
    STR["uz"][key] = uz
    STR["ru"][key] = ru


def t(lang: str, key: str, **kw) -> str:
    text = STR.get(lang, STR["uz"]).get(key) or STR["uz"].get(key) or key
    return text.format(**kw) if kw else text


def variants(key: str) -> set[str]:
    """Tugma matnining har ikki tildagi varianti (filtrlar uchun)."""
    return {STR[lang][key] for lang in LANGS}


# ============================================================ umumiy / ro'yxatdan o'tish
_add("choose_language", "Tilni tanlang / Выберите язык", "Tilni tanlang / Выберите язык")
_add("language_set", "✅ Til o'zgartirildi.", "✅ Язык изменён.")
_add("admin_welcome", "👋 Assalomu alaykum, administrator! Menyudan tanlang.",
     "👋 Здравствуйте, администратор! Выберите пункт меню.")
_add("welcome", "👋 Xush kelibsiz, <b>{name}</b>!", "👋 Добро пожаловать, <b>{name}</b>!")
_add("ask_name", "Ro'yxatdan o'tish uchun <b>F.I.Sh.</b> (familiya, ism, sharif) ni yozing:",
     "Для регистрации напишите ваши <b>Ф.И.О.</b> (фамилия, имя, отчество):")
_add("bad_name", "❗ Iltimos, kamida ism va familiyani to'liq yozing.",
     "❗ Пожалуйста, напишите как минимум имя и фамилию полностью.")
_add("ask_phone", "📱 Telefon raqamingizni yuboring (tugmani bosing yoki +998901234567 ko'rinishida yozing):",
     "📱 Отправьте ваш номер телефона (нажмите кнопку или напишите в формате +998901234567):")
_add("btn_send_phone", "📱 Raqamni yuborish", "📱 Отправить номер")
_add("bad_phone", "❗ Telefon raqami noto'g'ri. Qaytadan yuboring.", "❗ Неверный номер телефона. Отправьте ещё раз.")
_add("reg_sent", "✅ So'rovingiz administratorga yuborildi. Tasdiqlangach, sizga xabar beramiz.",
     "✅ Ваша заявка отправлена администратору. Мы сообщим, когда её подтвердят.")
_add("reg_pending", "⏳ So'rovingiz administrator tasdig'ini kutmoqda.", "⏳ Ваша заявка ожидает подтверждения администратора.")
_add("reg_rejected", "❌ Afsuski, ro'yxatdan o'tish so'rovingiz rad etildi.", "❌ К сожалению, ваша заявка отклонена.")
_add("blocked", "⛔ Sizning kirishingiz administrator tomonidan cheklangan.", "⛔ Ваш доступ ограничен администратором.")
_add("not_registered", "Avval /start buyrug'i orqali ro'yxatdan o'ting.", "Сначала зарегистрируйтесь командой /start.")
_add("no_btp", "⚠️ Siz hali BTPga biriktirilmagansiz. Administratorga murojaat qiling.",
     "⚠️ Вы ещё не закреплены за БТП. Обратитесь к администратору.")
_add("use_menu", "Menyudagi tugmalardan foydalaning.", "Пользуйтесь кнопками меню.")
_add("need_photo", "📸 Iltimos, <b>surat</b> yuboring (fayl emas, oddiy rasm).",
     "📸 Пожалуйста, отправьте <b>фото</b> (не файлом, а обычным снимком).")
_add("cancelled", "Bekor qilindi", "Отменено")
_add("min", "daq", "мин")
_add("yes", "ha", "да")
_add("no", "yo'q", "нет")
_add("already_handled", "Bu so'rov allaqachon ko'rib chiqilgan.", "Эта заявка уже обработана.")
_add("bad_value", "❗ Qiymat noto'g'ri. Qaytadan kiriting.", "❗ Неверное значение. Введите ещё раз.")
_add("bad_date", "❗ Sana noto'g'ri. Format: 26.11.2026 yoki «bugun».", "❗ Неверная дата. Формат: 26.11.2026 или «сегодня».")
_add("saved", "✅ Saqlandi.", "✅ Сохранено.")
_add("weekdays", "Du,Se,Chor,Pay,Ju,Sha,Yak", "Пн,Вт,Ср,Чт,Пт,Сб,Вс")

# ============================================================ xodim menyusi
_add("btn_checkin", "🟢 Ishga keldim", "🟢 Я пришёл")
_add("btn_checkout", "🔴 Ishdan ketdim", "🔴 Я ушёл")
_add("btn_break", "🚶 Tashqariga chiqish", "🚶 Выйти (перерыв)")
_add("btn_report", "📊 Mening hisobotim", "📊 Мой отчёт")
_add("btn_schedule", "📅 Ish jadvalim", "📅 Мой график")
_add("btn_break_go", "🚶 Chiqdim", "🚶 Я вышел")
_add("btn_break_back", "🔙 Qaytdim", "🔙 Я вернулся")
_add("state_work", "Ish", "Работа")
_add("state_off", "Dam", "Выходной")

_add("send_photo_checkin", "📸 Ishga kelganingizni tasdiqlash uchun <b>surat</b> yuboring.",
     "📸 Отправьте <b>фото</b>, чтобы подтвердить приход на работу.")
_add("send_photo_checkout", "📸 Ishdan ketishni tasdiqlash uchun <b>surat</b> yuboring.",
     "📸 Отправьте <b>фото</b>, чтобы подтвердить уход с работы.")
_add("send_photo_break", "📸 Qaytganingizni tasdiqlash uchun <b>surat</b> yuboring.",
     "📸 Отправьте <b>фото</b>, чтобы подтвердить возвращение.")
_add("no_pending_photo", "Avval menyudan kerakli tugmani bosing (Ishga keldim / Ishdan ketdim / Qaytdim).",
     "Сначала нажмите нужную кнопку в меню (Я пришёл / Я ушёл / Я вернулся).")
_add("checkin_already", "ℹ️ Bugun siz allaqachon ishga kelgansiz ({time}).", "ℹ️ Сегодня вы уже отметили приход ({time}).")
_add("no_open_shift", "ℹ️ Sizda ochiq smena yo'q. Avval «Ishga keldim» tugmasini bosing.",
     "ℹ️ У вас нет открытой смены. Сначала нажмите «Я пришёл».")
_add("checkout_break_active", "⚠️ Avval tanaffusdan qaytishingiz kerak («Tashqariga chiqish» → «Qaytdim»).",
     "⚠️ Сначала нужно вернуться с перерыва («Выйти» → «Я вернулся»).")
_add("checkout_ok", "✅ Ishdan ketganingiz qayd etildi: <b>{time}</b>.\n🕒 Ishlangan vaqt: <b>{worked}</b>\n➕ Ortiqcha: {ot}\n☕ Tanaffusdan ayrilgan: {ded} daq",
     "✅ Уход зафиксирован: <b>{time}</b>.\n🕒 Отработано: <b>{worked}</b>\n➕ Переработка: {ot}\n☕ Вычет за перерыв: {ded} мин")
_add("today_status", "📍 Bugun: kelish <b>{cin}</b>, ketish <b>{cout}</b>, kechikish {late} daq",
     "📍 Сегодня: приход <b>{cin}</b>, уход <b>{cout}</b>, опоздание {late} мин")
_add("schedule_head", "📅 <b>Ish jadvalingiz</b> (2/2)\nIsh vaqti: <b>{start}–{end}</b>, kechikish imtiyozi: {grace} daq",
     "📅 <b>Ваш график</b> (2/2)\nРабочее время: <b>{start}–{end}</b>, допуск опоздания: {grace} мин")

_add("rep_employee", "📊 <b>Mening hisobotim</b>\n{period}\n\n📆 Rejadagi ish kunlari: {planned}\n✅ Kelgan: {came}\n❌ Kelmagan: {absent}\n⏰ Kechikish: {late_c} marta, {late_m} daq\n☕ Tanaffusdan ayrilgan: {ded} daq\n➕ Ortiqcha: {ot}\n🕒 Jami ishlagan: <b>{worked}</b>\n🚶 Tanaffuslar: {brk}",
     "📊 <b>Мой отчёт</b>\n{period}\n\n📆 Плановых рабочих дней: {planned}\n✅ Вышел: {came}\n❌ Не вышел: {absent}\n⏰ Опоздания: {late_c} раз, {late_m} мин\n☕ Вычет за перерывы: {ded} мин\n➕ Переработка: {ot}\n🕒 Всего отработано: <b>{worked}</b>\n🚶 Перерывов: {brk}")
_add("rep_empty", "Ma'lumot topilmadi.", "Данные не найдены.")

# ============================================================ tanaffus
_add("break_requested", "⏳ Tanaffus so'rovi administratorga yuborildi. Javobni kuting.",
     "⏳ Запрос на перерыв отправлен администратору. Ожидайте ответа.")
_add("break_wait_admin", "⏳ Tanaffus so'rovingiz admin tasdig'ini kutmoqda.", "⏳ Ваш запрос на перерыв ожидает подтверждения.")
_add("break_approved_press", "✅ Tanaffusga ruxsat berildi. Chiqayotganda pastdagi tugmani bosing — vaqt shundan boshlanadi.",
     "✅ Перерыв разрешён. Нажмите кнопку ниже, когда выходите — отсчёт времени начнётся с этого момента.")
_add("break_rejected", "❌ Hozircha tanaffusga ruxsat berilmadi.", "❌ В перерыве пока отказано.")
_add("break_too_early", "⏱ Tanaffus so'rash uchun yana <b>{mins} daqiqa</b> ishlashingiz kerak (har {hours} soatda).",
     "⏱ Чтобы запросить перерыв, нужно отработать ещё <b>{mins} мин</b> (каждые {hours} ч).")
_add("break_started", "🚶 Tanaffus boshlandi: <b>{time}</b>. Me'yor — {norm} daqiqa. Qaytganingizda «Qaytdim» tugmasini bosib, surat yuboring.",
     "🚶 Перерыв начался: <b>{time}</b>. Норма — {norm} мин. Когда вернётесь, нажмите «Я вернулся» и отправьте фото.")
_add("break_active_hint", "🚶 Siz tanaffusdasiz (boshlanish: {since}). Me'yorgacha qolgan vaqt: {left} daq.",
     "🚶 Вы на перерыве (начало: {since}). До конца нормы: {left} мин.")
_add("break_not_available", "Bu tanaffus hozir mavjud emas.", "Этот перерыв сейчас недоступен.")
_add("no_active_break", "ℹ️ Faol tanaffus topilmadi.", "ℹ️ Активный перерыв не найден.")
_add("break_back_ok", "✅ Qaytganingiz qayd etildi. Tanaffus: <b>{dur} daq</b> (me'yor {norm} daq). Ish vaqtidan ayrilmaydi.",
     "✅ Возвращение зафиксировано. Перерыв: <b>{dur} мин</b> (норма {norm} мин). Вычета нет.")
_add("break_back_over", "⚠️ Qaytganingiz qayd etildi. Tanaffus: <b>{dur} daq</b> (me'yor {norm} daq).\nIsh vaqtidan <b>{ded} daqiqa</b> ayriladi.",
     "⚠️ Возвращение зафиксировано. Перерыв: <b>{dur} мин</b> (норма {norm} мин).\nИз рабочего времени вычитается <b>{ded} мин</b>.")
_add("break_norm_over", "⏰ Tanaffus me'yori ({norm} daq) tugadi. Iltimos, qayting — ortiqcha vaqt ish vaqtidan ayriladi.",
     "⏰ Норма перерыва ({norm} мин) истекла. Пожалуйста, возвращайтесь — лишнее время вычитается из рабочего.")

# ============================================================ eslatmalar
_add("remind_pre_start", "⏰ Ish <b>{start}</b> da boshlanadi. Kelganingizda «Ishga keldim» tugmasini bosing.",
     "⏰ Работа начинается в <b>{start}</b>. По приходе нажмите «Я пришёл».")
_add("remind_no_checkin", "⚠️ Siz hali ishga kelganingizni qayd etmadingiz (ish boshlanishi {start}).",
     "⚠️ Вы ещё не отметили приход (начало работы {start}).")
_add("remind_pre_end", "⏰ Ish <b>{end}</b> da tugaydi. Ketishdan oldin «Ishdan ketdim» tugmasini bosishni unutmang.",
     "⏰ Работа заканчивается в <b>{end}</b>. Не забудьте нажать «Я ушёл» перед уходом.")
_add("remind_forgot_out", "⚠️ Ish vaqti tugadi, lekin «Ishdan ketdim» qayd etilmagan. Iltimos, qayd eting.",
     "⚠️ Рабочее время закончилось, но уход не отмечен. Пожалуйста, отметьте его.")
_add("admin_no_checkin", "⚠️ <b>{name}</b> ({btp}) ishga kelmadi (boshlanish {start}).",
     "⚠️ <b>{name}</b> ({btp}) не пришёл на работу (начало {start}).")
_add("admin_auto_closed", "ℹ️ <b>{name}</b> {date} kuni ishdan ketishni qayd etmagan. Smena {out} da avtomatik yopildi — kerak bo'lsa «Davomatni tuzatish» orqali o'zgartiring.",
     "ℹ️ <b>{name}</b> не отметил уход {date}. Смена автоматически закрыта в {out} — при необходимости измените через «Исправить посещаемость».")

# ============================================================ admin menyusi
_add("a_btn_pending", "⏳ Tasdiqlash kutayotganlar", "⏳ Ожидают подтверждения")
_add("a_btn_employees", "👥 Xodimlar", "👥 Сотрудники")
_add("a_btn_btp", "🏢 BTPlar", "🏢 БТП")
_add("a_btn_breaks", "☕ Tanaffuslar", "☕ Перерывы")
_add("a_btn_reports", "📊 Hisobotlar", "📊 Отчёты")
_add("a_btn_correct", "🛠 Davomatni tuzatish", "🛠 Исправить посещаемость")
_add("a_btn_settings", "⚙️ Sozlamalar", "⚙️ Настройки")
_add("a_btn_sheets", "📄 Google Sheets", "📄 Google Sheets")
_add("btn_approve", "✅ Tasdiqlash", "✅ Подтвердить")
_add("btn_reject", "❌ Rad etish", "❌ Отклонить")
_add("btn_back", "◀️ Orqaga", "◀️ Назад")
_add("btn_yes", "✅ Ha", "✅ Да")
_add("btn_no", "✖️ Yo'q", "✖️ Нет")
_add("btn_allow", "✅ Ruxsat", "✅ Разрешить")
_add("btn_deny", "❌ Rad etish", "❌ Отклонить")

_add("new_employee", "🆕 <b>Yangi xodim so'rovi</b>\n👤 {name}\n📱 {phone}\n🆔 {tg}",
     "🆕 <b>Новая заявка сотрудника</b>\n👤 {name}\n📱 {phone}\n🆔 {tg}")
_add("no_pending", "Tasdiqlash kutayotgan xodim yo'q.", "Нет сотрудников, ожидающих подтверждения.")
_add("create_btp_first", "Avval kamida bitta BTP yarating («🏢 BTPlar»).", "Сначала создайте хотя бы один БТП («🏢 БТП»).")
_add("choose_btp_for", "<b>{name}</b> uchun BTPni tanlang:", "Выберите БТП для <b>{name}</b>:")
_add("choose_btp", "BTPni tanlang:", "Выберите БТП:")
_add("approved_done", "✅ <b>{name}</b> tasdiqlandi va <b>{btp}</b> BTPga biriktirildi.",
     "✅ <b>{name}</b> подтверждён и закреплён за БТП <b>{btp}</b>.")
_add("approved_notice", "✅ Siz tasdiqlandingiz! BTP: <b>{btp}</b>.\nMenyudan foydalanishingiz mumkin.",
     "✅ Вас подтвердили! БТП: <b>{btp}</b>.\nМожете пользоваться меню.")
_add("rejected_done", "❌ <b>{name}</b> so'rovi rad etildi.", "❌ Заявка <b>{name}</b> отклонена.")
_add("btp_assigned", "✅ <b>{name}</b> — BTP: <b>{btp}</b>.", "✅ <b>{name}</b> — БТП: <b>{btp}</b>.")

# BTP
_add("btp_list", "🏢 <b>BTPlar</b> (⛔ — faol emas):", "🏢 <b>БТП</b> (⛔ — неактивен):")
_add("btp_none", "Hozircha BTP yo'q.", "Пока нет ни одного БТП.")
_add("btn_new_btp", "➕ Yangi BTP", "➕ Новый БТП")
_add("btn_set_sheet", "🔗 Spreadsheet ID", "🔗 Spreadsheet ID")
_add("btn_deactivate", "⛔ Faolsizlantirish", "⛔ Деактивировать")
_add("btn_activate", "✅ Faollashtirish", "✅ Активировать")
_add("btn_resync", "🔄 Jadvalga qayta yuborish", "🔄 Переотправить в таблицу")
_add("ask_btp_name", "Yangi BTP nomini yozing:", "Введите название нового БТП:")
_add("btp_exists", "❗ Bunday nomli BTP allaqachon mavjud.", "❗ БТП с таким названием уже существует.")
_add("ask_sheet_id", "Google Spreadsheet ID yoki havolasini yuboring. Hozircha kerak bo'lmasa «-» yozing.",
     "Отправьте Google Spreadsheet ID или ссылку. Если пока не нужно — напишите «-».")
_add("btp_created", "✅ BTP yaratildi: <b>{name}</b>.", "✅ БТП создан: <b>{name}</b>.")
_add("sheet_saved", "✅ Saqlandi. Ma'lumotlar jadvalga yuborish navbatiga qo'yildi.",
     "✅ Сохранено. Данные поставлены в очередь на отправку в таблицу.")

# Google Sheets
_add("sheets_head", "📄 <b>Google Sheets sinxronizatsiyasi</b>\nRejim: <b>{mode}</b>", "📄 <b>Синхронизация с Google Sheets</b>\nРежим: <b>{mode}</b>")
_add("sheets_line", "🏢 <b>{name}</b> — ID: <code>{id}</code>\n   Navbatda: {pend}, xatolik: {failed}",
     "🏢 <b>{name}</b> — ID: <code>{id}</code>\n   В очереди: {pend}, ошибок: {failed}")
_add("mode_live", "haqiqiy (live)", "боевой (live)")
_add("mode_mock", "test (CSV fayllarga yoziladi)", "тестовый (запись в CSV-файлы)")
_add("mode_off", "o'chirilgan", "выключен")
_add("resync_queued", "Qayta yuborish navbatga qo'yildi.", "Переотправка поставлена в очередь.")

# xodimlar
_add("no_employees", "Hozircha xodimlar yo'q.", "Пока нет сотрудников.")
_add("employees_list", "👥 <b>Xodimlar</b> ({n}):", "👥 <b>Сотрудники</b> ({n}):")
_add("emp_card", "👤 <b>{name}</b>\n📱 {phone}\n🆔 {tg}\nHolat: {status}\n🏢 BTP: {btp}\n🕒 Ish vaqti: {start}–{end}\n⏰ Kechikish imtiyozi: {grace} daq\n📅 Grafik: {sdate} — {first}",
     "👤 <b>{name}</b>\n📱 {phone}\n🆔 {tg}\nСтатус: {status}\n🏢 БТП: {btp}\n🕒 Рабочее время: {start}–{end}\n⏰ Допуск опоздания: {grace} мин\n📅 График: {sdate} — {first}")
_add("status_pending", "kutilmoqda", "ожидает")
_add("status_approved", "faol", "активен")
_add("status_rejected", "rad etilgan", "отклонён")
_add("status_blocked", "bloklangan", "заблокирован")
_add("btn_e_btp", "🏢 BTP", "🏢 БТП")
_add("btn_e_hours", "🕒 Ish vaqti", "🕒 Рабочее время")
_add("btn_e_grace", "⏰ Imtiyoz", "⏰ Допуск")
_add("btn_e_sched", "📅 Grafik", "📅 График")
_add("btn_e_report", "📊 Hisobot", "📊 Отчёт")
_add("btn_e_correct", "🛠 Tuzatish", "🛠 Исправить")
_add("btn_block", "⛔ Bloklash", "⛔ Заблокировать")
_add("btn_unblock", "✅ Blokdan chiqarish", "✅ Разблокировать")
_add("ask_hours", "Ish vaqtini <code>10:00-20:00</code> ko'rinishida yozing. Umumiy sozlamaga qaytarish uchun «-» yozing.",
     "Введите рабочее время в формате <code>10:00-20:00</code>. Чтобы вернуть общие настройки — напишите «-».")
_add("ask_grace", "Kechikish imtiyozini daqiqalarda yozing (masalan: 10). Umumiy sozlamaga qaytarish uchun «-» yozing.",
     "Введите допуск опоздания в минутах (например: 10). Чтобы вернуть общие настройки — напишите «-».")
_add("ask_sched_date", "2/2 grafik boshlanish sanasini yozing (masalan: 22.11.2026 yoki «bugun»):",
     "Введите дату начала графика 2/2 (например: 22.11.2026 или «сегодня»):")
_add("ask_first_state", "<b>{date}</b> kuni xodim uchun qanday kun?", "Каким днём является <b>{date}</b> для сотрудника?")

# sozlamalar
_add("settings_card", "⚙️ <b>Umumiy sozlamalar</b>\n🕒 Ish vaqti: <b>{start}–{end}</b>\n⏰ Kechikish imtiyozi: <b>{grace} daq</b>\n☕ Me'yoriy tanaffus: <b>{norm} daq</b>\n⏱ Tanaffus so'rash oralig'i: <b>{interval} daq</b>\n📅 Grafik boshlanishi: {anchor}\n\nShaxsiy ish vaqti va grafik — xodim kartasida.",
     "⚙️ <b>Общие настройки</b>\n🕒 Рабочее время: <b>{start}–{end}</b>\n⏰ Допуск опоздания: <b>{grace} мин</b>\n☕ Норма перерыва: <b>{norm} мин</b>\n⏱ Интервал запроса перерыва: <b>{interval} мин</b>\n📅 Начало графика: {anchor}\n\nИндивидуальное время и график — в карточке сотрудника.")
_add("set_work_start", "🕒 Ish boshlanishi", "🕒 Начало работы")
_add("set_work_end", "🕒 Ish tugashi", "🕒 Конец работы")
_add("set_late_grace", "⏰ Kechikish imtiyozi (daq)", "⏰ Допуск опоздания (мин)")
_add("set_break_norm", "☕ Me'yoriy tanaffus (daq)", "☕ Норма перерыва (мин)")
_add("set_break_interval_min", "⏱ Tanaffus oralig'i (daq)", "⏱ Интервал перерыва (мин)")
_add("ask_setting", "«{name}» uchun yangi qiymatni yozing (vaqt: 08:00, boshqalari: butun son):",
     "Введите новое значение для «{name}» (время: 08:00, остальные — целое число):")
_add("setting_saved", "✅ Saqlandi. Yangi qiymat keyingi hisob-kitoblarga qo'llanadi (mavjud smenalar o'zgarmaydi).",
     "✅ Сохранено. Новое значение применяется к дальнейшим расчётам (существующие смены не меняются).")

# tanaffuslar (admin)
_add("no_breaks", "Bugun tanaffuslar bo'lmagan.", "Сегодня перерывов не было.")
_add("breaks_head", "☕ <b>Bugungi tanaffuslar</b> ({date})", "☕ <b>Перерывы сегодня</b> ({date})")
_add("break_line", "• <b>{name}</b> — {status}\n   so'rov {req}, chiqish {start}, qaytish {end}, {dur} daq (ayriladi: {ded})",
     "• <b>{name}</b> — {status}\n   запрос {req}, выход {start}, возврат {end}, {dur} мин (вычет: {ded})")
_add("bstatus_pending", "⏳ kutilmoqda", "⏳ ожидает")
_add("bstatus_approved", "✅ ruxsat berilgan", "✅ разрешён")
_add("bstatus_rejected", "❌ rad etilgan", "❌ отклонён")
_add("bstatus_active", "🚶 tanaffusda", "🚶 на перерыве")
_add("bstatus_finished", "✔️ tugagan", "✔️ завершён")
_add("bstatus_cancelled", "🚫 bekor qilingan", "🚫 отменён")
_add("admin_break_request", "☕ <b>Tanaffus so'rovi</b>\n👤 {name} ({btp})\n🕒 So'rov vaqti: {time}",
     "☕ <b>Запрос на перерыв</b>\n👤 {name} ({btp})\n🕒 Время запроса: {time}")
_add("verdict_allowed", "✅ Ruxsat berildi", "✅ Разрешено")
_add("verdict_denied", "❌ Rad etildi", "❌ Отклонено")
_add("admin_break_over", "⚠️ <b>{name}</b> tanaffusdan kech qaytdi: {dur} daq, ish vaqtidan {ded} daq ayrildi.",
     "⚠️ <b>{name}</b> задержался на перерыве: {dur} мин, вычтено из рабочего времени {ded} мин.")

# davomatni tuzatish
_add("choose_employee", "Xodimni tanlang:", "Выберите сотрудника:")
_add("ask_date", "Sanani yozing (masalan: 25.11.2026 yoki «bugun», «kecha»):", "Введите дату (например: 25.11.2026 или «сегодня», «вчера»):")
_add("no_shift_on", "{date} kuni smena topilmadi. Qo'lda qo'shilsinmi?", "За {date} смена не найдена. Добавить вручную?")
_add("ask_new_shift", "Kelish va ketish vaqtini <code>10:00-20:00</code> ko'rinishida yozing:",
     "Введите время прихода и ухода в формате <code>10:00-20:00</code>:")
_add("ask_time", "Yangi vaqtni yozing (masalan: 10:05):", "Введите новое время (например: 10:05):")
_add("bad_order", "❗ Ketish vaqti kelish vaqtidan keyin bo'lishi kerak.", "❗ Время ухода должно быть позже времени прихода.")
_add("btn_c_in", "🟢 Kelish vaqti", "🟢 Время прихода")
_add("btn_c_out", "🔴 Ketish vaqti", "🔴 Время ухода")
_add("btn_c_photos", "📸 Suratlar", "📸 Фото")
_add("btn_c_del", "🗑 O'chirish", "🗑 Удалить")
_add("photo_in", "🟢 Kelish surati ({time})", "🟢 Фото прихода ({time})")
_add("photo_out", "🔴 Ketish surati ({time})", "🔴 Фото ухода ({time})")
_add("photo_break", "🚶 Tanaffusdan qaytish surati ({time})", "🚶 Фото возвращения с перерыва ({time})")
_add("no_photos", "Bu smena uchun suratlar yo'q.", "Для этой смены нет фото.")
_add("confirm_delete", "Smena va uning tanaffuslari o'chiriladi. Davom etasizmi?", "Смена и её перерывы будут удалены. Продолжить?")
_add("deleted", "🗑 O'chirildi.", "🗑 Удалено.")

# hisobotlar
_add("choose_period", "📊 Davrni tanlang:", "📊 Выберите период:")
_add("choose_scope", "Qaysi BTP bo'yicha?", "По какому БТП?")
_add("preparing", "Tayyorlanmoqda…", "Готовлю…")
_add("excel_caption", "📎 Excel hisobot", "📎 Отчёт в Excel")
_add("p_d0", "Bugun", "Сегодня")
_add("p_d1", "Kecha", "Вчера")
_add("p_w0", "Shu hafta", "Эта неделя")
_add("p_w1", "O'tgan hafta", "Прошлая неделя")
_add("p_m0", "Shu oy", "Этот месяц")
_add("p_m1", "O'tgan oy", "Прошлый месяц")
_add("rep_all_btp", "Barcha BTPlar", "Все БТП")
_add("rep_title", "📊 <b>Hisobot</b>: {period}\n🏢 {btp}", "📊 <b>Отчёт</b>: {period}\n🏢 {btp}")
_add("rep_late_head", "⏰ <b>Kechikkanlar:</b>", "⏰ <b>Опоздавшие:</b>")
_add("rep_absent_head", "❌ <b>Ishga kelmaganlar:</b>", "❌ <b>Не вышли на работу:</b>")
_add("rep_ot_head", "➕ <b>Ortiqcha ishlaganlar:</b>", "➕ <b>Работали сверхурочно:</b>")
_add("rep_ded_head", "☕ <b>Tanaffusdan ayrilganlar:</b>", "☕ <b>Вычет за перерывы:</b>")


# ============================================================ yangilangan va yangi matnlar (rollar, javob, kassa)
_add("checkin_ok", "✅ Ishga kelganingiz qayd etildi: <b>{time}</b>. Ish kuningiz muvaffaqiyatli bo'lsin!\n\n💡 <b>Eslatma:</b> tashqi svetni (yoritishni) yoqishni unutmang.",
     "✅ Приход зафиксирован: <b>{time}</b>. Удачного рабочего дня!\n\n💡 <b>Напоминание:</b> не забудьте включить наружное освещение.")
_add("checkin_late", "⚠️ Ishga kelganingiz qayd etildi: <b>{time}</b>.\nKechikish: <b>{late} daqiqa</b>.\n\n💡 <b>Eslatma:</b> tashqi svetni (yoritishni) yoqishni unutmang.",
     "⚠️ Приход зафиксирован: <b>{time}</b>.\nОпоздание: <b>{late} мин</b>.\n\n💡 <b>Напоминание:</b> не забудьте включить наружное освещение.")
_add("btn_settings", "⚙️ Sozlamalar", "⚙️ Настройки")
_add("settings_title", "⚙️ <b>Sozlamalar</b>", "⚙️ <b>Настройки</b>")
_add("btn_change_lang", "🌐 Tilni o'zgartirish", "🌐 Сменить язык")
_add("btn_leave", "📝 Javob so'rash", "📝 Попросить отгул")
_add("btp_welcome", "👋 Assalomu alaykum! Siz BTP admin sifatida kirdingiz. Menyudan tanlang.",
     "👋 Здравствуйте! Вы вошли как администратор БТП. Выберите пункт меню.")
_add("need_text", "✍️ Iltimos, <b>matn</b> yozib yuboring.", "✍️ Пожалуйста, отправьте <b>текст</b>.")
_add("comment_short", "❗ Izoh juda qisqa. Iltimos, batafsilroq yozing.", "❗ Комментарий слишком короткий. Напишите подробнее.")

# kassa (ishdan ketishda)
_add("cash_question", "💰 <b>Kassa to'g'rimi?</b>", "💰 <b>Касса сходится?</b>")
_add("btn_cash_yes", "✅ Ha, to'g'ri", "✅ Да, верно")
_add("btn_cash_no", "❌ Yo'q, muammo bor", "❌ Нет, есть проблема")
_add("cash_ask_ok", "💰 Kassada qancha pul bor? Summani yozing (izoh sifatida):",
     "💰 Сколько денег в кассе? Напишите сумму (в виде комментария):")
_add("cash_ask_bad", "⚠️ Kassa nega to'g'ri emas? Muammoni batafsil tushuntirib yozing:",
     "⚠️ Почему касса не сходится? Подробно опишите проблему:")
_add("cash_ok_txt", "to'g'ri", "верно")
_add("cash_bad_txt", "MUAMMO", "ПРОБЛЕМА")

# adminga (BTP egasiga) bildirishnomalar
_add("admin_checkin", "🟢 <b>Ishga keldi</b>\n👤 {name}\n📅 {date}\n🕒 {time}",
     "🟢 <b>Пришёл на работу</b>\n👤 {name}\n📅 {date}\n🕒 {time}")
_add("admin_checkin_late", "🟡 <b>Ishga kech keldi</b>\n👤 {name}\n📅 {date}\n🕒 {time}\n⏰ Kechikish: {late} daq",
     "🟡 <b>Пришёл с опозданием</b>\n👤 {name}\n📅 {date}\n🕒 {time}\n⏰ Опоздание: {late} мин")
_add("admin_checkout_ok", "🔴 <b>Ishdan ketdi</b>\n👤 {name}\n📅 {date}\n🕒 {time}\n⏱ Ishlangan: {worked}\n💰 Kassa: <b>to'g'ri</b>\n📝 Kassada: {comment}",
     "🔴 <b>Ушёл с работы</b>\n👤 {name}\n📅 {date}\n🕒 {time}\n⏱ Отработано: {worked}\n💰 Касса: <b>верно</b>\n📝 В кассе: {comment}")
_add("admin_checkout_bad", "🔴 <b>Ishdan ketdi</b>\n👤 {name}\n📅 {date}\n🕒 {time}\n⏱ Ishlangan: {worked}\n⚠️ <b>KASSA MUAMMOLI</b>\n📝 {comment}",
     "🔴 <b>Ушёл с работы</b>\n👤 {name}\n📅 {date}\n🕒 {time}\n⏱ Отработано: {worked}\n⚠️ <b>ПРОБЛЕМА С КАССОЙ</b>\n📝 {comment}")

# javob so'rash
_add("leave_ask_date", "📝 Qaysi sana uchun javob so'raysiz?\nMasalan: <code>28.11.2026</code>, «bugun» yoki «ertaga».",
     "📝 На какую дату вы просите отгул?\nНапример: <code>28.11.2026</code>, «сегодня» или «завтра».")
_add("leave_past_date", "❗ O'tgan sanaga javob so'rab bo'lmaydi.", "❗ Нельзя просить отгул на прошедшую дату.")
_add("leave_duplicate", "❗ Bu sana uchun so'rovingiz allaqachon mavjud.", "❗ Заявка на эту дату уже существует.")
_add("leave_ask_comment", "✍️ <b>{date}</b> uchun sababni yozing (nima ish chiqib qoldi, nega javob kerak):",
     "✍️ Напишите причину на <b>{date}</b> (что случилось, почему нужен отгул):")
_add("leave_sent", "✅ So'rovingiz BTP adminiga yuborildi ({date}). Javobni kuting.",
     "✅ Ваша заявка отправлена администратору БТП ({date}). Ожидайте ответа.")
_add("admin_leave_request", "📝 <b>Javob so'rovi</b>\n👤 {name} ({btp})\n📅 Sana: <b>{date}</b>\n💬 {comment}",
     "📝 <b>Заявка на отгул</b>\n👤 {name} ({btp})\n📅 Дата: <b>{date}</b>\n💬 {comment}")
_add("leave_choose_cover", "<b>{name}</b> {date} kuni ishlamaydi. Uning o'rniga kim ishlaydi?",
     "<b>{name}</b> не выйдет {date}. Кто выйдет вместо него?")
_add("leave_done_admin", "✅ <b>{name}</b> — {date} kuni javob berildi.\n🔁 O'rniga ishlaydi: {cover}",
     "✅ <b>{name}</b> — отгул на {date} одобрен.\n🔁 Выходит вместо него: {cover}")
_add("leave_rejected_admin", "❌ <b>{name}</b> — {date} uchun so'rov rad etildi.", "❌ <b>{name}</b> — заявка на {date} отклонена.")
_add("leave_approved_emp", "✅ {date} kuni uchun javob so'rovingiz <b>ma'qullandi</b>.", "✅ Ваша заявка на отгул на {date} <b>одобрена</b>.")
_add("leave_rejected_emp", "❌ {date} kuni uchun javob so'rovingiz <b>rad etildi</b>.", "❌ Ваша заявка на отгул на {date} <b>отклонена</b>.")
_add("leave_cover_notice", "📅 <b>{date}</b> kuni siz uchun ish kuni belgilandi: <b>{name}</b> javob oldi.",
     "📅 На <b>{date}</b> вам назначен рабочий день: <b>{name}</b> получил(а) отгул.")
_add("no_leaves", "Kutilayotgan javob so'rovlari yo'q.", "Нет ожидающих заявок на отгул.")
_add("btn_nobody", "🚫 Hech kim", "🚫 Никто")
_add("a_btn_leaves", "📝 Javob so'rovlari", "📝 Заявки на отгул")

# BTP adminlar (superadmin boshqaradi)
_add("a_btn_btp_admins", "👔 BTP adminlar", "👔 Админы БТП")
_add("btp_admins_list", "👔 <b>BTP adminlar</b> (egalar):", "👔 <b>Администраторы БТП</b> (владельцы):")
_add("btp_admins_none", "Hozircha BTP adminlar yo'q.", "Пока нет администраторов БТП.")
_add("btn_add_btp_admin", "➕ BTP admin qo'shish", "➕ Добавить админа БТП")
_add("btn_remove", "🗑 O'chirish", "🗑 Удалить")
_add("ask_ba_tg", "BTP egasining <b>Telegram ID</b> raqamini yozing (ID ni @userinfobot orqali bilish mumkin):",
     "Введите <b>Telegram ID</b> владельца БТП (узнать ID можно через @userinfobot):")
_add("bad_tg", "❗ Telegram ID noto'g'ri (faqat raqam, superadmin ID si bo'lmasin).", "❗ Неверный Telegram ID (только цифры, не ID суперадмина).")
_add("ba_is_employee", "❗ Bu foydalanuvchi xodim sifatida ro'yxatdan o'tgan. Boshqa ID kiriting.",
     "❗ Этот пользователь зарегистрирован как сотрудник. Введите другой ID.")
_add("ask_ba_name", "BTP egasining ism-familiyasini yozing:", "Введите имя и фамилию владельца БТП:")
_add("choose_btp_ba", "Qaysi BTPga biriktiramiz?", "К какому БТП привязать?")
_add("ba_exists", "Bu admin shu BTPga allaqachon biriktirilgan.", "Этот администратор уже привязан к данному БТП.")
_add("ba_created", "✅ <b>{name}</b> — <b>{btp}</b> BTP admini etib tayinlandi.", "✅ <b>{name}</b> назначен(а) администратором БТП <b>{btp}</b>.")
_add("ba_card", "👔 <b>{name}</b>\n🆔 {tg}\n🏢 BTP: {btp}", "👔 <b>{name}</b>\n🆔 {tg}\n🏢 БТП: {btp}")
_add("ba_removed", "🗑 BTP admin o'chirildi.", "🗑 Администратор БТП удалён.")
_add("ba_notice", "👔 Siz <b>{btp}</b> BTP admini etib tayinlandingiz. Boshlash uchun /start bosing.",
     "👔 Вас назначили администратором БТП <b>{btp}</b>. Нажмите /start, чтобы начать.")
_add("btp_card", "🏢 <b>{name}</b>\nSpreadsheet ID: <code>{sheet}</code>\nFaol: {active}\nXodimlar: {count}\nBTP adminlar: {admins}",
     "🏢 <b>{name}</b>\nSpreadsheet ID: <code>{sheet}</code>\nАктивен: {active}\nСотрудников: {count}\nАдмины БТП: {admins}")

# yangilangan hisobot va smena kartasi (kassa)
_add("rep_totals", "👥 Xodimlar: {emps}\n✅ Kelgan smenalar: {came}\n❌ Kelmagan: {absent}\n⏰ Kechikish: {late_c} marta, {late_m} daq\n☕ Tanaffusdan ayrilgan: {ded} daq\n➕ Ortiqcha: {ot}\n🕒 Jami ishlangan: <b>{worked}</b>\n🚶 Tanaffuslar: {brk}\n💰 Kassa muammolari: {cash}",
     "👥 Сотрудников: {emps}\n✅ Выходов: {came}\n❌ Не вышли: {absent}\n⏰ Опоздания: {late_c} раз, {late_m} мин\n☕ Вычет за перерывы: {ded} мин\n➕ Переработка: {ot}\n🕒 Всего отработано: <b>{worked}</b>\n🚶 Перерывов: {brk}\n💰 Проблемы с кассой: {cash}")
_add("shift_card", "🗓 <b>{date}</b> — {name}\n🟢 Kelish: <b>{cin}</b>\n🔴 Ketish: <b>{cout}</b>\n⏰ Kechikish: {late} daq\n☕ Tanaffusdan ayrilgan: {ded} daq\n➕ Ortiqcha: {ot}\n🕒 Ishlangan: <b>{worked}</b>\n💰 Kassa: {cash}\n📝 Kassa izohi: {note}\n🛠 Qo'lda tuzatilgan: {corrected}",
     "🗓 <b>{date}</b> — {name}\n🟢 Приход: <b>{cin}</b>\n🔴 Уход: <b>{cout}</b>\n⏰ Опоздание: {late} мин\n☕ Вычет за перерыв: {ded} мин\n➕ Переработка: {ot}\n🕒 Отработано: <b>{worked}</b>\n💰 Касса: {cash}\n📝 Комментарий по кассе: {note}\n🛠 Исправлено вручную: {corrected}")
