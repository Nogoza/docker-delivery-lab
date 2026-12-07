# PostgreSQL kesintisi runbook'u

Bu kılavuz, veritabanı bağlantı sorununun incelenmesini ve durmuş `db` container’ının yeniden başlatılmasını anlatır.

## Belirti

Veritabanı kapalıyken `/health` endpoint’i `status: ok` yanıtı vermeye devam etti. Bu endpoint yalnızca API’nin cevap verebildiğini kontrol eder.

`/ready` endpoint’i ise HTTP 503 durumuyla şu yanıtı verdi:

```json
{"detail":"Database unavailable"}
```

Bu mesaj, uygulamanın veritabanı bağlantı kontrolünü tamamlayamadığını gösterir. Tek başına sorunun nedenini belirlemez. Veritabanının durması, ağ/DNS veya kullanıcı/parola sorunları buna neden olabilir.

Yaptığımız kontrollü deneyde neden, veritabanını bilerek durdurmamızdı.

## Teşhis

Önce container durumlarını kontrol et:

```powershell
docker compose ps -a
```

`db` servisinin çalışıp çalışmadığını incele. `Exited` durumu, container’ın durduğunu gösterir.

Ardından veritabanının son 30 log satırını incele:

```powershell
docker compose logs --tail 30 db
```

Loglardaki hata mesajlarıyla sorunun nedenini değerlendir.

## Müdahale

`db` container’ı durmuşsa yeniden başlat:

```powershell
docker compose start --wait --wait-timeout 30 db
```

Bu komut mevcut container’ı başlatır ve sağlık kontrolünün başarılı olmasını en fazla 30 saniye bekler.

Komut hata verirse hata çıktısını ve veritabanı loglarını incele.

## Doğrulama

Veritabanı başladıktan sonra uygulamanın hazır olma durumunu kontrol et:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/ready" -Method Get
```

Beklenen yanıt:

```json
{"status":"ready"}
```

Bu yanıt, uygulamanın o anda PostgreSQL’e bağlanıp `SELECT 1` sorgusunu çalıştırabildiğini gösterir.