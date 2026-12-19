# GymPilot | Production Deploy Rehberi (Linux VPS / Cloud)

> **Mimari:** `Nginx` (Port 80) → `Next.js` (`frontend:3000`) + `Django / Gunicorn` (`backend:8000`) + `PostgreSQL 16` + `Redis 7` + `Celery Worker & Beat`.

---

## 1. Sunucu Gereksinimleri
* Ubuntu 22.04 / 24.04 LTS (en az 2 vCPU, 2–4 GB RAM)
* Docker Engine + Docker Compose v2 (`docker compose version`)
* Alan adı (opsiyonel; HTTPS için `deploy/Caddyfile` veya Cloudflare/Load Balancer)

---

## 2. Projeyi Sunucuya Çekme ve `.env` Hazırlama

```bash
git clone https://github.com/aliince77/gympilot.git
cd gympilot
cp .env.prod.example .env
```

Güçlü rastgele anahtarlar üretip `.env` içine yazın:
```bash
openssl rand -hex 32   # DJANGO_SECRET_KEY için
openssl rand -hex 32   # PAYMENT_WEBHOOK_SECRET için
```

`.env` içinde şu alanları mutlaka güncelleyin:
* `DJANGO_DEBUG=False`
* `DJANGO_ALLOWED_HOSTS=alanadiniz.com,www.alanadiniz.com,sunucu_ip`
* `POSTGRES_PASSWORD=...` (güçlü bir parola)
* `NEXT_PUBLIC_API_URL=https://alanadiniz.com/api/v1` (veya HTTP testte `http://sunucu_ip/api/v1`)

---

## 3. Servisleri Başlatma

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

`backend` servisi `entrypoint.prod.sh` üzerinden otomatik olarak:
1. `python manage.py migrate --noinput`
2. `python manage.py collectstatic --noinput`
3. `gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3`
adımlarını çalıştırır.

---

## 4. İlk Super Admin ve İsteğe Bağlı Demo Veri

```bash
# Super Admin oluşturma
docker compose -f docker-compose.prod.yml exec backend python manage.py createsuperuser

# (Opsiyonel) Demo salon + örnek saatler için:
docker compose -f docker-compose.prod.yml exec backend python manage.py seed_demo
```

---

## 5. Sağlık ve Log Kontrolü

```bash
curl -i http://localhost/api/v1/health/
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml logs -f backend frontend
```

> **HTTPS Notu:** Alan adınız sunucuya yönlendirilmişse `deploy/Caddyfile` ile otomatik Let's Encrypt SSL sertifikası kullanabilir veya sunucu önünde Cloudflare / Nginx SSL sonlandırma tercih edebilirsiniz.
