# GymPilot

Çok kiracılı (multi-tenant), SaaS tabanlı spor salonu yönetimi ve üye deneyimi platformu.

## Dokümantasyon
- [Faz 1–3 Çekirdek MVP Tasarımı](docs/01-cekirdek-mvp-tasarimi.md)
- [Faz 1–3 API Kontratları ve Test Matrisi](docs/02-api-kontratlari-ve-test-matrisi.md)

## Hızlı Başlangıç (Docker)
1. `.env.example` dosyasını `.env` olarak kopyalayın.
2. Servisleri başlatın:
   ```bash
   docker compose up --build
   ```
3. Sağlık kontrolü: `GET http://localhost:8000/api/v1/health/`

## Frontend (Geliştirme)
```bash
cd frontend
npm install
npm run dev
```
