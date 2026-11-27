# Uzum BTP Attendance Bot

Telegram davomat boti: ishga kelish/ketish (surat bilan), 2/2 grafik, kechikish, tanaffus (admin tasdig'i),
hisobotlar (matn + Excel), Google Sheets sinxronizatsiyasi, audit jurnali, kunlik backup. Tillar: o'zbek va rus.

## Ishga tushirish (lokal)
```bash
python3.12 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # BOT_TOKEN, ADMIN_ID, POSTGRES_PASSWORD ni kiriting
docker compose up -d        # PostgreSQL
python bot.py
```
Jadvallar birinchi ishga tushishda avtomatik yaratiladi. PostgreSQLsiz sinash uchun:
`DATABASE_URL=sqlite+aiosqlite:///./test.db`.

## Rollar
- **Superadmin** (`ADMIN_ID`): hamma narsa — xodimlarni tasdiqlash va BTPga biriktirish, BTP yaratish,
  **BTP adminlarni boshqarish**, umumiy sozlamalar, Google Sheets.
- **BTP admin** (BTP egasi): faqat o'z BTPsi doirasida — xodimlar kartasi (ish vaqti, imtiyoz, grafik, hisobot),
  davomatni tuzatish, tanaffus va javob so'rovlariga ruxsat/rad, hisobotlar. BTP/xodim qo'sha olmaydi.
  Kelish/ketish suratlari va kassa izohlari unga keladi (BTPda admin bo'lmasa — superadminga).
  Qo'shish: superadmin → «👔 BTP adminlar» → «➕ BTP admin qo'shish» (egasining Telegram ID si kerak,
  @userinfobot orqali bilish mumkin). Egasi botga `/start` bosadi.
- **Xodim**: ishga keldim/ketdim, tanaffus, javob so'rash, hisobot va jadval.
- Til faqat birinchi `/start` da so'raladi, keyin «⚙️ Sozlamalar» dan o'zgartiriladi.

## Yangi imkoniyatlar
- «Ishga keldim»: surat adminga (ism, sana, vaqt bilan) yuboriladi; xodimga tashqi svetni yoqish eslatiladi.
  Dam kuni yoki ish kuni — farqi yo'q: kelgan bo'lsa, ishga chiqqan hisoblanadi.
- «Ishdan ketdim»: «Kassa to'g'rimi?» — to'g'ri bo'lsa kassadagi summa, muammo bo'lsa sababi izoh sifatida
  yoziladi; so'ng surat. Adminga kassa holati bilan xabar ketadi, hisobotda ham ko'rinadi.
- «📝 Javob so'rash»: xodim sana va sababni yozadi → BTP admin ruxsat/rad beradi. Ruxsat berilsa, xodim uchun
  o'sha kun dam, sherigi (o'sha kuni ishlamaydigan xodim) uchun ish kuni bo'ladi.
- Hamma menyuda «◀️ Orqaga» tugmasi bor.

> Agar bot avval ishga tushirilgan bo'lsa, yangi ustunlar uchun bazani qayta yarating
> (`docker compose down -v && docker compose up -d`).

## Birinchi sozlash (superadmin sifatida)
1. `/start` → **🏢 BTPlar** → yangi BTP yarating.
2. Xodim `/start` bosib ro'yxatdan o'tadi → **⏳ Tasdiqlash kutayotganlar** → tasdiqlash va BTP biriktirish.
3. **⚙️ Sozlamalar**: ish vaqti (10:00–20:00), kechikish imtiyozi, tanaffus me'yori va oralig'i.
4. Xodim kartasida shaxsiy ish vaqti va 2/2 grafik boshlanishini o'zgartirish mumkin
   (standart: 22.11.2026 dan 2 kun ish / 2 kun dam).

## Hisoblash qoidalari
- **Kechikish**: imtiyoz (10 daq) daqiqa aniqligida tekshiriladi; oshsa, kechikish ish boshlanishidan hisoblanadi
  (10:10:59 gacha — kechikish yo'q, 10:11 — 11 daq).
- **Tanaffus**: «Tashqariga chiqish» → admin ruxsat → xodim «Chiqdim» bosganda taymer boshlanadi →
  «Qaytdim» + surat. 15 daqiqadan oshgan qism ish vaqtidan ayriladi (to'liq daqiqalar, pastga yaxlitlanadi).
  So'rov uchun smena boshidan yoki oldingi tanaffusdan 180 daq o'tishi kerak.
- **Ortiqcha ish**: ish tugashidan keyingi vaqt (avtomatik).
- Kechki smena yo'q; bir kunda bitta smena. Yopilmay qolgan smena keyingi kuni ish tugash vaqti bilan
  avtomatik yopiladi va adminga xabar beriladi.
- Ish vaqti/imtiyoz o'zgartirilsa, faqat keyingi hisoblarga ta'sir qiladi.

## Google Sheets
`SHEETS_MODE=mock` — test: jadvallar `mock_sheets/btp_<id>_<nom>/*.csv` ga yoziladi.
Haqiqiy rejim:
1. Google Cloud'da Sheets API ni yoqing, Service Account yarating, JSON kalitni `google_credentials/credentials.json` ga qo'ying.
2. Har bir BTP uchun Google Sheet yarating va uni Service Account emailiga **Editor** sifatida ulashing.
3. Botda BTP → «Spreadsheet ID» (havolani ham yuborsa bo'ladi). `.env` da `SHEETS_MODE=live`.
Varaqlar: XODIMLAR, DAVOMAT, TANAFFUSLAR, OYLIK HISOBOT, ISH JADVALI, ADMIN TARIXI (o'zi yaratiladi).
Xatolik bo'lsa bot to'xtamaydi: yozuvlar navbatda qoladi va qayta uriniladi (8 urinishgacha).

## Serverga o'rnatish (Ubuntu)
```bash
sudo cp -r . /opt/uzum_btp_bot && cd /opt/uzum_btp_bot
python3 -m venv venv && venv/bin/pip install -r requirements.txt
docker compose up -d
sudo cp deploy/uzum-btp-bot.service /etc/systemd/system/
sudo systemctl enable --now uzum-btp-bot && journalctl -u uzum-btp-bot -f
```
Bot qayta ishga tushganda holat bazadan tiklanadi (ochiq smena, tanaffus, eslatmalar, sinxronizatsiya navbati).

## Backup
Har kuni 03:30 da `backups/` ga avtomatik (`pg_dump`, gzip), 14 kundan eskilari o'chadi.
`pg_dump` serverda o'rnatilgan bo'lishi kerak (`sudo apt install postgresql-client`).
Tiklash: `gunzip -c backups/uzum_btp_YYYYMMDD_HHMM.sql.gz | psql -h localhost -U uzum -d uzum_btp`

## Testlar
`python tests/test_logic.py` (grafik, kechikish, tanaffus, mock Sheets) va `python tests/check_i18n.py`.

## Xavfsizlik
`.env` va Google kalitini hech kimga yubormang (`.gitignore` da). Token oshkor bo'lsa — @BotFather → /revoke.
# uzumxos-bot
