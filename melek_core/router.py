import asyncio
import logging
import re
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

log = logging.getLogger("MelekCore")

class HealGuide:
    """
    'melek_rehber.txt' dosyasını okur ve
    belirli bir modül+hata için çözüm protokolü döndürür.
    """

    DEFAULT_GUIDE: str = """
[melek_eyes]
HATA: ImportError
ÇÖZÜM: pip install Pillow pytesseract && tesseract PATH değişkenini kontrol et.
BYPASS: OCR devre dışı bırak, ekran görüntüsü yolu doğrudan kullanıcıya sor.

[melek_voice]
HATA: OSError
ÇÖZÜM: Ses sürücüsünü yeniden başlat. pyaudio'yu yeniden yükle.
BYPASS: Sesli çıktı yerine metin log kaydı kullan.

[melek_docs]
HATA: FileNotFoundError
ÇÖZÜM: Dosya yolunu kontrol et, izinleri doğrula.
BYPASS: Alternatif geçici dizin kullan.

[melek_fetch]
HATA: ConnectionError
ÇÖZÜM: İnternet bağlantısını kontrol et. proxy ayarlarını doğrula.
BYPASS: Önbellekteki son yanıtı döndür.

[melek_media]
HATA: ValueError
ÇÖZÜM: ffmpeg kurulu mu kontrol et. Dosya formatını doğrula.
BYPASS: Ham dosya yolunu döndür, işlemi atla.

[melek_memory]
HATA: RuntimeError
ÇÖZÜM: Vektör veri tabanını sıfırla. Bağlantıyı yeniden kur.
BYPASS: Belleksiz modda devam et, geçici sözlük kullan.

[melek_routine]
HATA: SchedulerError
ÇÖZÜM: APScheduler sürümünü kontrol et. Görev çakışmalarını temizle.
BYPASS: asyncio.sleep ile manuel zamanlama kullan.

[melek_shell]
HATA: PermissionError
ÇÖZÜM: Komutu yönetici hakları ile çalıştır.
BYPASS: Komutu log'a yaz ve kullanıcıdan manuel onay iste.

[melek_sys]
HATA: OSError
ÇÖZÜM: psutil yüklü mu kontrol et.
BYPASS: platform modülü ile temel sistem bilgisi döndür.

[melek_translate]
HATA: HTTPError
ÇÖZÜM: API anahtarını kontrol et. Kota dolmuş olabilir.
BYPASS: Google Translate ücretsiz endpoint kullan.

[melek_notes]
HATA: IOError
ÇÖZÜM: Notlar dizin iznini kontrol et.
BYPASS: Bellek içi geçici not listesine kaydet.

[trmath]
HATA: ZeroDivisionError
ÇÖZÜM: Sıfıra bölme hatası. Payda 0 olamaz. Girdi doğrulaması ekle.
BYPASS: Payda 0 ise sonucu 'tanımsız' (float('inf')) olarak döndür. Bölme yerine çarpma ile yeniden yaz.

[trmath]
HATA: OverflowError
ÇÖZÜM: Çok büyük sayı aralığı. decimal modülünü kullan.
BYPASS: Girdiyi truncate et veya bilimsel notasyonla döndür.

[GENEL]
HATA: ModuleNotFoundError
ÇÖZÜM: pip install <modül_adı> ile eksik paketi yükle.
BYPASS: Mock nesnesi ile devam et.
"""

    def __init__(self, guide_path: str = "melek_rehber.txt"):
        self.guide_path = Path(guide_path)
        self._raw: str = ""
        self._sections: Dict[str, str] = {}
        self._load()

    def _load(self) -> None:
        """Rehber dosyasını yükler; yoksa varsayılan içeriği kullanır."""
        if self.guide_path.exists():
            try:
                self._raw = self.guide_path.read_text(encoding="utf-8")
                log.info(f"[HealGuide] Rehber yüklendi → {self.guide_path}")
            except Exception as exc:
                log.warning(f"[HealGuide] Dosya okunamadı ({exc}), varsayılan kullanılıyor.")
                self._raw = self.DEFAULT_GUIDE
        else:
            log.warning(f"[HealGuide] '{self.guide_path}' bulunamadı → varsayılan rehber aktif.")
            self._raw = self.DEFAULT_GUIDE
            # Varsayılanı diske kaydet (ilerisi için)
            try:
                self.guide_path.write_text(self.DEFAULT_GUIDE, encoding="utf-8")
                log.info(f"[HealGuide] Varsayılan rehber '{self.guide_path}' olarak kaydedildi.")
            except Exception:
                pass
        self._parse()

    def _parse(self) -> None:
        """Rehberi [modül] bölümlerine göre ayrıştırır."""
        pattern = re.compile(r"\[([^\]]+)\]")
        parts   = pattern.split(self._raw)
        i = 1
        while i < len(parts) - 1:
            key     = parts[i].strip().lower()
            content = parts[i + 1].strip()
            if key in self._sections:
                self._sections[key] += "\n" + content
            else:
                self._sections[key] = content
            i += 2

    def get_protocol(self, module_name: str, error_type: str) -> str:
        """
        Modül adı + hata türüne göre rehberden en uygun protokolü döndürür.
        Bulamazsa GENEL bölümüne düşer.
        """
        key     = module_name.lower()
        content = self._sections.get(key, "")
        if not content:
            content = self._sections.get("genel", "Bilinmeyen hata. Modülü yeniden başlatmayı dene.")

        lines = content.splitlines()
        relevant = [l for l in lines if error_type.lower() in l.lower()]
        rest     = [l for l in lines if l not in relevant]
        return "\n".join(relevant + rest).strip() or content


class LLMRouter:
    """
    L1 : Kural tabanlı hızlı yönlendirme (regex/keyword).
    L2 : LLM tabanlı derin akıl yürütme (gerçek LLM veya Mock).

    L2 sorgularında melek_memory.build_context() çağrılarak
    konuşma geçmişi LLM'e enjekte edilir.
    """

    L1_RULES: List[Tuple[str, List[str]]] = [
        (r"ekran|screenshot|görüntü|oku|bak",          ["melek_eyes"]),
        (r"not al|kaydet|yaz|hatırla",                  ["melek_notes"]),
        (r"hatırlat|alarm|zamanlayıcı|dakika|saat",     ["melek_routine"]),
        (r"matematik|hesap|çöz|formül|işlem",           ["trmath"]),
        (r"çevir|translate",                             ["melek_translate"]),
        (r"ses|konuş|söyle|oku",                        ["melek_voice"]),
        (r"dosya|belge|pdf|doc",                        ["melek_docs"]),
        (r"internet|indir|fetch|url|web",               ["melek_fetch"]),
        (r"video|ses dosya|müzik|mp3|mp4",              ["melek_media"]),
        (r"sistem|cpu|ram|bellek|disk",                 ["melek_sys"]),
        (r"komut|terminal|shell|cmd|powershell",        ["melek_shell"]),
    ]

    def __init__(self, memory_module, guide: HealGuide):
        self._memory  = memory_module
        self._guide   = guide
        self._llm_log: List[Dict] = []

    def route_l1(self, user_text: str) -> List[str]:
        """Regex kurallarıyla hızlı modül tespiti yapar."""
        found: List[str] = []
        lower = user_text.lower()
        for pattern, modules in self.L1_RULES:
            if re.search(pattern, lower):
                found.extend(m for m in modules if m not in found)
        log.debug(f"[L1] Tespit → {found}")
        return found

    async def route_l2(self, user_text: str) -> Dict[str, Any]:
        """
        Bellek bağlamı ile LLM'e danışır; görev adımlarını döndürür.
        """
        # build_context is an async wrapper or a mock method
        if self._memory is not None and hasattr(self._memory, "build_context"):
            context = await self._memory.build_context()
        else:
            context = {}
            
        prompt  = (
            f"Bağlam: {json.dumps(context, ensure_ascii=False)}\n\n"
            f"Kullanıcı komutu: '{user_text}'\n\n"
            "Bu komutu sıralı modül adımlarına böl. "
            "Yanıtı YALNIZCA JSON olarak ver:\n"
            '{"steps": [{"module": "...", "action": "...", "depends_on": null}]}'
        )
        response = await self._mock_llm_call(prompt)
        self._llm_log.append({"type": "route_l2", "prompt": prompt[:200], "response": response})
        return response

    async def ask_heal(self, module: str, error: str, protocol: str) -> str:
        """
        Hata onarım sorusu sorar. Gerçek veya Mock LLM.
        """
        if self._memory is not None and hasattr(self._memory, "build_context"):
            context = await self._memory.build_context()
        else:
            context = {}
            
        prompt  = (
            f"SİSTEM DURUMU: {json.dumps(context, ensure_ascii=False)}\n\n"
            f"MODÜL: {module}\n"
            f"HATA: {error}\n\n"
            f"REHBER PROTOKOLÜ:\n{protocol}\n\n"
            "Bu hatayı BYPASS etmek için Python kodu öner. "
            "Kısa, uygulanabilir bir çözüm ver. "
            "Yanıtı düz metin olarak ver."
        )
        advice = await self._mock_llm_call_text(prompt)
        self._llm_log.append({"type": "heal", "module": module, "error": error[:100], "advice": advice})
        return advice

    async def _mock_llm_call(self, prompt: str) -> Dict[str, Any]:
        await asyncio.sleep(0.05)
        lower = prompt.lower()

        steps = []
        if "ekran" in lower or "görüntü" in lower or "oku" in lower:
            steps.append({"module": "melek_eyes",  "action": "capture",    "depends_on": None})
        if "not" in lower or "kaydet" in lower:
            steps.append({"module": "melek_notes", "action": "add_note",   "depends_on": 0 if steps else None})
        if "matematik" in lower or "çöz" in lower or "hesap" in lower:
            steps.append({"module": "trmath",      "action": "solve",      "depends_on": len(steps) - 1 if steps else None})
        if "hatırlat" in lower or "alarm" in lower:
            steps.append({"module": "melek_routine","action": "set_reminder","depends_on": None})

        if not steps:
            steps.append({"module": "melek_voice", "action": "speak", "depends_on": None})

        return {"steps": steps}

    async def _mock_llm_call_text(self, prompt: str) -> str:
        await asyncio.sleep(0.05)
        if "zerodivision" in prompt.lower() or "sıfıra bölme" in prompt.lower():
            return (
                "BYPASS ÇÖZÜMÜ: Payda sıfır kontrolü ekle. "
                "Eğer payda == 0 ise sonucu float('inf') olarak döndür. "
                "Örnek: result = a / b if b != 0 else float('inf')"
            )
        if "importerror" in prompt.lower() or "modulenot" in prompt.lower():
            return "BYPASS ÇÖZÜMÜ: Mock nesne ile devam et. Gerçek modül kurulana kadar sahte veri kullan."
        return (
            f"BYPASS ÇÖZÜMÜ: {prompt.split('MODÜL:')[1].split('HATA:')[0].strip()} modülünü "
            "güvenli modda yeniden başlat. Hata kayıt altına alındı."
        )
