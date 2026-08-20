# Lokal Jamoaviy Viktorina (LAN Quiz)

Internetga bog'liq bo'lmagan, lokal tarmoqda (LAN) ishlaydigan, 5 ta jamoa
o'rtasidagi real-time viktorina o'yini. Python 3.11+, Flask va SQLite
asosida qurilgan. Real-time aloqa uchun brauzerning **native WebSocket**
API'si ishlatiladi — hech qanday tashqi CDN yoki JavaScript kutubxona
kerak emas, shuning uchun internet butunlay o'chirilgan holatda ham
to'liq ishlaydi.

## Asosiy imkoniyatlar

- Admin panel: guruhlar, xodimlar, savollar, o'yin boshqaruvi, natijalar
- 5 ta jamoa, har biri o'z rangi bilan
- Xodim ismini kiritib, guruhini tanlab, bir zumda o'yinga qo'shiladi
- Real-time savol-javob: barcha ulangan foydalanuvchilar bir xil savolni
  bir vaqtda ko'radi
- Har bir guruhdan faqat **birinchi** kelgan javob hisobga olinadi
- Noto'g'ri javob bergan guruh o'sha savol uchun bloklanadi (LOCKED),
  boshqa guruhlar javob berishda davom etadi
- Countdown taymer, avtomatik keyingi savolga o'tish
- Kunlik g'olib har kuni soat 17:00 da, haftalik g'olib esa juma kuni
  soat 17:00 da avtomatik e'lon qilinadi
- Barcha muhim hisob-kitob (ball, g'olib, birinchi javob) faqat SERVER
  tomonida amalga oshiriladi — brauzer developer tools orqali ballni
  yoki natijani o'zgartirib bo'lmaydi

## Talablar

- Python 3.11 yoki undan yuqori
- Windows yoki Linux server kompyuter
- Bir xil lokal tarmoqqa (Wi-Fi yoki kabel) ulangan kompyuterlar/telefonlar

## O'rnatish

### 1. Loyihani serverga nusxalang

Ushbu papkani (`quizapp`) server bo'lib ishlaydigan kompyuterga nusxalang.

### 2. Virtual muhit yarating va kutubxonalarni o'rnating

**Windows (cmd yoki PowerShell):**

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

**Linux / macOS:**

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

> Eslatma: `pip install` bosqichida internet kerak bo'ladi (kutubxonalarni
> yuklab olish uchun). O'rnatilgandan keyin dastur internetsiz to'liq
> ishlaydi.

### 3. Admin parolini o'rnating (tavsiya etiladi)

Standart login/parol: `admin` / `admin123`. Buni ishga tushirishdan oldin
albatta o'zgartiring:

```
python scripts/set_admin_password.py
```

Bu skript sizdan yangi login va parol so'raydi hamda uni
`data/admin_config.json` faylida xavfsiz (hash) ko'rinishda saqlaydi.
Parol kodning hech qaysi joyida ochiq matn sifatida saqlanmaydi.

### 4. Serverni ishga tushiring

```
python app.py
```

Konsolda quyidagiga o'xshash xabar chiqadi:

```
LOKAL VIKTORINA SERVERI ISHGA TUSHDI
Shu kompyuterda:   http://127.0.0.1:5077
Admin panel:       http://127.0.0.1:5077/admin/login
```

### 5. LAN orqali ulanish

Server kompyuterning lokal IP manzilini aniqlang:

- **Windows:** buyruqlar satrida `ipconfig` (IPv4 Address qatorini qarang)
- **Linux:** terminalda `ip addr` yoki `hostname -I`

Boshqa kompyuterlar/telefonlar **bir xil Wi-Fi/LAN tarmog'ida** bo'lishi
sharti bilan, brauzerda quyidagi manzilni ochadi:

```
http://SERVER_IP:5077
```

Masalan: `http://192.168.1.100:5077`

Admin esa quyidagi manzildan kiradi:

```
http://SERVER_IP:5077/admin/login
```

> Agar ulanish bo'lmasa, server kompyuterning firewall (xavfsizlik devori)
> sozlamalarida 5077-portga ruxsat bering.

### Portni o'zgartirish

Standart port — `5077`. O'zgartirish uchun serverni ishga tushirishdan
oldin muhit o'zgaruvchisini belgilang:

**Windows (cmd):** `set QUIZ_PORT=8080 && python app.py`
**Linux/macOS:** `QUIZ_PORT=8080 python app.py`

## Foydalanish tartibi

### Xodim uchun

1. Brauzerda `http://SERVER_IP:5077` manzilini ochadi
2. Ismini kiritadi va 5 ta guruhdan birini tanlaydi
3. "Kuting..." ekranida admin o'yinni boshlashini kutadi
4. Savol chiqqanda 4 ta javobdan birini bosadi
5. Natijani (to'g'ri/noto'g'ri) va ballni ko'radi
6. O'yin oxirida g'olib jamoa e'lon qilinadi

### Admin uchun

1. `http://SERVER_IP:5077/admin/login` orqali kiradi
2. **Guruhlar** bo'limida jamoalarni sozlaydi (standart: Alfa, Beta, Gamma,
   Delta, Omega — namuna sifatida oldindan yaratilgan)
3. **Savollar** bo'limida savollar qo'shadi (yoki namuna savollardan
   foydalanadi — 15 ta savol oldindan kiritilgan)
4. **Yangi o'yin** tugmasi orqali savollar sonini va vaqtni belgilab,
   o'yinni boshlaydi
5. **O'yinni boshqarish** ekranida pauza/davom ettirish/keyingi
   savol/yakunlash tugmalaridan foydalanadi
6. **Natijalar** bo'limida kunlik va haftalik statistikani ko'radi

## Loyiha strukturasi

```
quizapp/
  app.py                  - Flask ilovasini ishga tushirish
  config.py                - sozlamalar (port, ball, vaqt)
  database.py               - SQLite ulanish va sxema
  models.py                  - barcha ma'lumotlar bazasi so'rovlari
  game_engine.py              - real-time o'yin holati (state machine)
  ws_manager.py                 - WebSocket ulanishlar reestri
  ws_routes.py                   - WebSocket endpointlari
  scheduler.py                    - 17:00 avtomatik e'lon
  admin_auth.py                    - admin login/parol (hash)
  routes/
    employee.py                     - xodim sahifalari
    admin.py                         - admin panel sahifalari
  templates/                          - HTML sahifalar (Jinja2)
  static/
    css/style.css                      - yagona, yengil CSS fayl
    js/employee.js                      - xodim tomoni WebSocket logikasi
    js/admin.js                          - admin tomoni WebSocket logikasi
  data/                                  - SQLite baza shu yerda saqlanadi
  scripts/set_admin_password.py           - admin parolini o'rnatish skripti
  requirements.txt
```

## Texnik eslatmalar

- **Ma'lumotlar bazasi:** SQLite, `data/quiz.db` faylida. Server qayta
  ishga tushirilganda barcha ma'lumot (guruhlar, xodimlar, savollar,
  natijalar) saqlanib qoladi.
- **Real-time:** brauzerning o'zidagi native `WebSocket` API orqali,
  tashqi kutubxonasiz. Aloqa uzilib qolsa, brauzer avtomatik qayta
  ulanishga harakat qiladi va joriy savolni qayta ko'rsatadi.
- **Xavfsizlik:** barcha muhim hisob-kitob (ball, g'olib, birinchi javob)
  faqat serverda amalga oshiriladi. Admin panel parol bilan himoyalangan.
- **Offline:** dastur ishga tushgandan keyin internetga umuman muhtoj
  emas — barcha CSS/JS fayllar loyiha ichida, tashqi CDN ishlatilmaydi.

## MVP chegarasi

Ushbu birinchi versiyada quyidagilar **atayin** kiritilmagan: chat,
profil rasmlari, email/SMS/Telegram integratsiyasi, mobil ilova, AI
tomonidan savol generatsiyasi, murakkab analytics/Excel dashboard,
microservices arxitekturasi. Bular loyihaning asosiy maqsadi — kichik,
tez, barqaror va offline/LAN-first bo'lgan real-time viktorina — dan
chetga chiqadi.
