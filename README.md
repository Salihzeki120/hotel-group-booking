# Grup Otel Rezervasyon Sistemi (Hotelbeds / Apitude)

Tek seferde **10 oda ve üzeri** grup/toplu rezervasyonlar için otel
**müsaitlik** ve **fiyat** sorgulayan, dilerseniz **rezervasyon**a kadar
götüren bir örnek sistem.

- **Backend:** Python + FastAPI
- **Frontend:** Basit HTML/CSS/JS (tek sayfa)
- **Otel verisi:** [Hotelbeds Apitude – Booking API](https://developer.hotelbeds.com/documentation/hotels/booking-api/)
- **Demo mod:** API anahtarınız olmadan da sistem çalışır (mock/örnek veriyle);
  anahtarı girdiğiniz anda otomatik olarak gerçek Hotelbeds verisine geçer.

---

## 1. Hızlı başlangıç (anahtar olmadan – DEMO mod)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # anahtarları boş bırakabilirsiniz -> DEMO mod
uvicorn app.main:app --reload
```

Tarayıcıdan **http://localhost:8000** adresini açın. Üstteki rozet
`DEMO MOD` yazıyorsa mock veriyle çalışıyorsunuz demektir. Arama yapıp,
oda seçip, örnek bir rezervasyon oluşturabilirsiniz.

---

## 2. Hotelbeds API anahtarı nasıl alınır? (adım adım)

Hotelbeds, geliştiriciler için **ücretsiz bir test ortamı** sunar. Kredi
kartı gerekmez; kaydolduğunuzda test anahtarınız anında verilir.

1. **Kayıt olun:** https://developer.hotelbeds.com adresine gidin ve
   sağ üstten **“Sign up / Register”** ile hesap oluşturun. E-postanızı
   doğrulayın.
2. **Giriş yapın** ve **“Applications” (Uygulamalarım)** bölümüne gidin.
3. **“Create a new application”** deyin. Bir uygulama adı verin ve
   **“Booking API”** ürününü seçin (bize otel müsaitlik + fiyat + rezervasyon
   için bu gerekir). İsterseniz **“Content API”** de ekleyebilirsiniz (otel
   fotoğraf/açıklama detayları için).
4. Uygulama oluşturulunca size iki değer verilir:
   - **API Key** (Api-key)
   - **Secret** (Shared secret)
   Bu ikisini kopyalayın. Yeni uygulamalar otomatik olarak **test/uat**
   ortamına bağlıdır (`https://api.test.hotelbeds.com`).
5. Test ortamının aylık ücretsiz istek kotası vardır (genelde ayda birkaç
   bin çağrı). Bu, geliştirme ve deneme için fazlasıyla yeterlidir.
6. **Canlıya (production) geçiş:** Gerçek envanter ve gerçek rezervasyon için
   Hotelbeds ile ticari sözleşme (bir “credentials to production” talebi)
   gerekir. Bunu aynı panelden **“Go to production”** akışıyla başlatırsınız;
   Hotelbeds ekibi ticari koşulları onayladıktan sonra production anahtarı
   ve `https://api.hotelbeds.com` adresi aktif olur.

> Not: Test ortamındaki oteller/fiyatlar gerçek değildir; sadece
> entegrasyonu doğrulamak içindir. Rezervasyonlar da gerçek değildir.

---

## 3. Anahtarı sisteme entegre etme

1. `backend/.env` dosyasını açın (yoksa `cp .env.example .env`).
2. Aldığınız değerleri yazın:

   ```dotenv
   HOTELBEDS_API_KEY=buraya_api_key
   HOTELBEDS_SECRET=buraya_secret
   HOTELBEDS_BASE_URL=https://api.test.hotelbeds.com   # canlı: https://api.hotelbeds.com
   MIN_ROOMS=10
   ```

3. Sunucuyu yeniden başlatın. Artık üstteki rozet **CANLI** görünecek ve
   sorgular gerçek Hotelbeds test ortamına gidecektir.

### Kimlik doğrulama nasıl çalışıyor? (imza / signature)

Hotelbeds her istekte bir **imza** bekler. Kod bunu sizin için üretir
(`app/hotelbeds.py`):

```
X-Signature = SHA256( Api-key + Secret + <UNIX zaman damgası saniye> )
```

Gönderilen HTTP başlıkları:

```
Api-key:     <API_KEY>
X-Signature: <yukarıdaki SHA256 hex>
Accept:      application/json
```

İmza her istekte yeniden hesaplanır (zaman damgası değiştiği için).

---

## 4. Sistem nasıl çalışıyor?

Akış üç adımdan oluşur:

| Adım | Endpoint | Hotelbeds karşılığı | Açıklama |
|------|----------|---------------------|----------|
| 1. Müsaitlik & fiyat | `POST /api/search` | `POST /hotel-api/1.0/hotels` | Hedef + tarih + oda dağılımı ile otel/fiyat listesi |
| 2. Fiyat doğrulama | `POST /api/checkrate` | `POST /hotel-api/1.0/checkrates` | Seçilen `rateKey` için güncel/geçerli fiyatı doğrular |
| 3. Rezervasyon | `POST /api/book` | `POST /hotel-api/1.0/bookings` | Rezervasyonu oluşturur |

**Grup kuralı:** Toplam oda sayısı `MIN_ROOMS` (varsayılan 10) altındaysa
sistem `422` hatası döndürür — bu bilinçli olarak bir grup/toplu rezervasyon
sistemidir.

### Örnek istek (search)

```bash
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{
        "destination": "PMI",
        "check_in": "2026-08-01",
        "check_out": "2026-08-04",
        "occupancies": [{"rooms": 10, "adults": 2, "children": 0}]
      }'
```

`destination` alanı Hotelbeds **hedef kodudur** (örn. `IST`, `PMI`, `BCN`,
`LON`). Arayüzde **şehir adını yazmanız yeterli**: açılan listeden şehri
seçtiğinizde kod otomatik doldurulur (`GET /api/destinations?q=...`).

- **DEMO modda / Content API yoksa:** gömülü popüler şehir listesi kullanılır
  (`app/destinations.py`).
- **CANLI modda (Content API aboneliğiniz varsa):** gerçek/tam şehir listesi
  Hotelbeds **Content API → `/locations/destinations`** ucundan çekilip
  önbelleğe alınır; böylece gerçek şehir ve gerçek otel adları gelir.

---

## 5. Proje yapısı

```
hotel-group-booking/
├─ backend/
│  ├─ app/
│  │  ├─ main.py         # FastAPI uygulaması + endpoint'ler + frontend servis
│  │  ├─ config.py       # .env ayarları, demo mod tespiti
│  │  ├─ models.py       # istek/cevap Pydantic modelleri
│  │  ├─ hotelbeds.py    # imzalı Hotelbeds API istemcisi
│  │  ├─ service.py      # iş mantığı + ham cevap dönüşümü + grup kuralı
│  │  ├─ destinations.py # şehir arama (gömülü liste + Content API)
│  │  └─ mock_data.py    # DEMO mod örnek verileri
│  ├─ requirements.txt
│  ├─ passenger_wsgi.py  # Plesk / Passenger giris noktasi
│  └─ .env.example
├─ frontend/
│  ├─ index.html
│  ├─ style.css
│  └─ app.js
└─ README.md
```

---

## 6. API dokümanları

Sunucu çalışırken FastAPI otomatik dokümanı: **http://localhost:8000/docs**

## 7. Plesk paneline yükleme (canlıya alma)

FastAPI bir **Python (ASGI)** uygulamasıdır. Plesk'te iki yöntemle
yayınlayabilirsiniz. Çoğu paylaşımlı Plesk hosting için **Yöntem A** yeterlidir.

### Yöntem A — Plesk "Python" uygulaması (Passenger) — önerilen

Ön koşul: Plesk'te **Python** bileşeni kurulu olmalı (Plesk Installer →
Components → Python). Yoksa hosting sağlayıcınızdan kurmasını isteyin.

1. **Dosyaları yükleyin.** Plesk → *Websites & Domains* → alan adınız →
   *File Manager*. Proje klasörünü (`hotel-group-booking` — hem `backend`
   hem `frontend` içinde olacak şekilde) yükleyin. Örn:
   `/httpdocs/hotel-group-booking/`. (`.venv` klasörünü **yüklemeyin**;
   sunucu kendi ortamını kuracak.)
2. **Python uygulaması oluşturun.** Alan adı → *Python* sekmesi →
   *Enable/Create*. Ayarlar:
   - **Application Root:** `httpdocs/hotel-group-booking/backend`
   - **Application Startup File:** `passenger_wsgi.py`
   - **Application Entry point:** `application`
   - **Application URL:** yayınlamak istediğiniz alan/alt alan.
3. **Bağımlılıkları kurun.** Aynı sayfada Plesk `requirements.txt`'i görür;
   **"Install"** (veya *Run pip install*) düğmesine basın. Hepsi hazır
   wheel ile kurulur (derleme gerekmez).
4. **`.env` oluşturun.** File Manager'da `backend/.env.example` dosyasını
   `backend/.env` olarak kopyalayın. Anahtarları boş bırakırsanız **DEMO**,
   Hotelbeds anahtarlarını yazarsanız **CANLI** modda çalışır.
5. **Yeniden başlatın.** Python sekmesinde **"Restart Application"**.
   Alan adınızı tarayıcıda açın — uygulama çalışıyor olmalı.

> Passenger sürümünüz ASGI'yi tanımaz ve hata verirse (nadiren), `a2wsgi`
> ile sarmalayın: `requirements.txt`'e `a2wsgi` ekleyin ve
> `passenger_wsgi.py` içeriğini şu şekilde değiştirin:
> ```python
> from a2wsgi import ASGIMiddleware
> from app.main import app
> application = ASGIMiddleware(app)
> ```

### Yöntem B — uvicorn servisi + Nginx reverse proxy (VPS/SSH erişimi olan Plesk)

SSH erişiminiz varsa uygulamayı bir servis olarak çalıştırıp Plesk'in
Nginx'i ile önüne proxy koyabilirsiniz:

1. Sunucuda: `cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
2. Uygulamayı bir systemd servisi olarak çalıştırın (örn. `127.0.0.1:8000`):
   `.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000`
3. Plesk → alan adı → *Apache & nginx Settings* → **Additional nginx
   directives** alanına:
   ```nginx
   location / {
       proxy_pass http://127.0.0.1:8000;
       proxy_set_header Host $host;
       proxy_set_header X-Real-IP $remote_addr;
       proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
       proxy_set_header X-Forwarded-Proto $scheme;
   }
   ```
4. Kaydedin. Alan adınız artık uygulamaya yönlenir.

### HTTPS ve güvenlik

- Plesk → alan adı → *SSL/TLS Certificates* → **Let's Encrypt** ile
  ücretsiz sertifika alın (canlı Hotelbeds için HTTPS önerilir).
- `.env` dosyasını **asla** herkese açık dizine koymayın ve paylaşmayın;
  içinde API anahtarlarınız vardır.

---

## 8. Sık karşılaşılan sorunlar

- **`Signature check failed` / 401:** Sunucu saatiniz yanlış olabilir veya
  API Key/Secret hatalı kopyalanmıştır. `.env` değerlerini kontrol edin.
- **`Invalid destination` / boş sonuç:** Hedef kodu geçersiz. Content API'den
  doğru `destination` kodunu alın.
- **Rozet hâlâ DEMO diyor:** `.env` dosyasındaki iki anahtar da dolu mu ve
  sunucuyu yeniden başlattınız mı, kontrol edin.
