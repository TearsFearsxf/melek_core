# 👼 melek_core (Melek AI Çekirdek Orkestratör)

[![Python Version](https://img.shields.io/badge/python-3.7%20%7C%203.8%20%7C%203.9%20%7C%203.10%20%7C%203.11-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Platform](https://img.shields.io/badge/platform-windows%20%7C%20linux-lightgrey.svg)]()

`melek_core`, **Melek Yapay Zeka Asistanı** projesinin ana yönetim merkezi, sinir sistemi ve kendi kendini onaran (**self-healing**) yürütme motorudur. 

Asistanın diğer tüm yetenek kütüphanelerini (`melek_eyes`, `melek_voice`, `melek_docs`, `melek_memory` vb.) koordine eder, gelen kullanıcı isteklerini analiz edip görevlere böler ve oluşabilecek kod/çalışma zamanı hatalarını yapay zeka desteğiyle canlı olarak onarır.

---

## 🌟 Ana Özellikler

1. **Çekirdek Orkestrasyon (Core Orchestration):**
   * Kullanıcı komutlarını yapılandırılmış adımlara böler ve bir boru hattı (pipeline) içinde sırayla yürütür.
   * Tüm kütüphanelerin durumunu takip eder ve dinamik modül yüklemeleri gerçekleştirir.

2. **Kendi Kendini Onarma (Self-Healing Engine):**
   * Çalışma zamanında (runtime) bir kütüphane veya kod bloğu hata verdiğinde, hata çıktısı ve kılavuz rehberi LLM'e gönderilir.
   * LLM hatanın kaynağını analiz ederek düzeltilmiş kod parçacıkları önerir.
   * Sistem bu önerileri otomatik olarak ilgili dosyalara uygulayarak görevin kesintisiz devam etmesini sağlar.

3. **Gelişmiş Olay Veriyolu (Event Bus):**
   * Asistan modülleri arasında gevşek bağlı (decoupled) pub/sub mimarisinde asenkron veya senkron haberleşme sağlar.

4. **Terminal Hata Çözücü (Terminal Stream Reconfigurer):**
   * Windows (özellikle Türkçe CP1254) terminal ortamlarındaki emoji ve UTF-8 karakter kodlama (`UnicodeEncodeError`) hatalarını otomatik olarak rekonfigüre ederek engeller.

---

## 🛠️ Kurulum

Kütüphaneyi yerel olarak geliştirmek veya projenize dahil etmek için:

```bash
git clone https://github.com/TearsFearsxf/melek_core.git
cd melek_core
pip install -e .
```

---

## 🚀 Örnek Kullanım

```python
from melek_core import MelekCoreOrchestrator

# Orkestratörü başlat
core = MelekCoreOrchestrator(
    guide_path="melek_rehber.txt"
)

# Doğal dil komutunu çalıştır
response = core.execute("bana hava durumunu getir ve seslendir")
print(response)
```

---

## 📂 Paket Yapısı

* `melek_core/orchestrator.py`: Ana yürütücü motor ve boru hattı yönetimi.
* `melek_core/decomposer.py`: İstekleri analiz eden görev bölücü katman.
* `melek_core/router.py`: LLM yönlendiricisi ve self-healing protokol analizi.
* `melek_core/event_bus.py`: Yayınla/Abone ol (pub/sub) haberleşme kanalı.
* `melek_core/models.py`: Durum ve veri yapılarını tutan veri modelleri.
