import asyncio
import logging
from datetime import datetime

# Setup logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s  %(levelname)-8s  [%(name)s]  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("MelekCoreTest")

from melek_core import MelekCoreOrchestrator
from melek_core.decomposer import _trmath, _fetch

async def _print_banner(title: str) -> None:
    bar = "═" * 62
    print(f"\n╔{bar}╗")
    print(f"║  {title:<60}║")
    print(f"╚{bar}╝")


async def scenario_main_demo(core: MelekCoreOrchestrator) -> None:
    """
    Devasa Senaryo:
    Kullanıcı: 'Ekrandaki hatayı oku, bunu not al ve matematiğini çöz'

    Adımlar:
      STEP 0 → melek_eyes.capture    → ekran görüntüsü + OCR
      STEP 1 → melek_notes.add_note  → OCR metnini not al
      STEP 2 → trmath.solve          → Kasıtlı ZeroDivisionError fırlatır
                                       Self-Heal devreye girer (max 3 deneme)
                                       Bypass ile float('inf') döndürülür
    """
    await _print_banner("SENARYO 1 — Ekranı Oku · Not Al · Matematiği Çöz (Self-Heal)")

    _call_count = {"n": 0}
    original_solve = _trmath.solve

    def faulty_solve(*args, **kwargs):
        _call_count["n"] += 1
        if _call_count["n"] == 1:
            log.warning("[DEMO] trmath.solve → kasıtlı ZeroDivisionError fırlatılıyor!")
            raise ZeroDivisionError("Payda sıfır olamaz! (demo hatası)")
        return original_solve(*args, **kwargs)

    _trmath.solve = faulty_solve

    summary = await core.process(
        "Ekrandaki hatayı oku, bunu not al ve matematiğini çöz"
    )

    print(f"\n{'─'*62}")
    print("  PIPELINE SONUÇ ÖZETİ")
    print(f"{'─'*62}")
    print(f"  Toplam Adım  : {summary['total']}")
    print(f"  Başarılı     : {summary['success']}")
    print(f"  Onarılan     : {summary['healed']}")
    print(f"  Başarısız    : {summary['failed']}")
    print(f"{'─'*62}")
    for s in summary["steps"]:
        icon = {"SUCCESS": "✅", "HEALED": "🔧", "FAILED": "❌"}.get(s["status"], "?")
        print(
            f"  {icon} STEP {s['id']}  {s['name']:<30}  "
            f"durum={s['status']}  deneme={s['retries']}  "
            f"süre={s['elapsed']}s"
        )
        if s["error"]:
            print(f"       ↳ Hata : {s['error'][:80]}")
        if s["result"]:
            print(f"       ↳ Sonuç: {s['result'][:80]}")
    print(f"{'─'*62}")

    heal_report = core.get_heal_report()
    if heal_report:
        print(f"\n  🔧 SELF-HEAL RAPORU ({len(heal_report)} kayıt)")
        print(f"{'─'*62}")
        for h in heal_report:
            status = "✅ ONARILDI" if h["healed"] else "❌ BAŞARISIZ"
            print(f"  [{status}] STEP {h['step_id']} | Deneme {h['attempt']}")
            print(f"    Hata  : {h['error'][:80]}")
            print(f"    Öneri : {h['advice'][:100]}")
    print(f"{'─'*62}\n")

    _trmath.solve = original_solve


async def scenario_event_bus(core: MelekCoreOrchestrator) -> None:
    """EventBus Pub/Sub mekanizmasını gösterir."""
    await _print_banner("SENARYO 2 — EventBus Pub/Sub Testi")

    received = []

    async def on_pipeline_done(payload):
        received.append(payload)
        log.info(f"[EventBus TEST] pipeline_done alındı: {str(payload)[:80]}")

    await core.bus.subscribe("pipeline_done", on_pipeline_done)
    await core.process("Sistem bilgilerini göster")

    assert len(received) >= 1, "EventBus: pipeline_done olayı alınamadı!"
    print(f"  ✅ EventBus çalışıyor — {len(received)} olay alındı.\n")


async def scenario_multi_module(core: MelekCoreOrchestrator) -> None:
    """Birden fazla modülü zincirleme kullanır."""
    await _print_banner("SENARYO 3 — Çok Modüllü Zincir (translate + voice + notes)")
    summary = await core.process(
        "Bu metni İngilizceye çevir, sesli oku ve not olarak kaydet"
    )
    print(f"  Adım sayısı: {summary['total']}  Başarı: {summary['success']}\n")


async def scenario_heal_import_error(core: MelekCoreOrchestrator) -> None:
    """ImportError self-heal senaryosu."""
    await _print_banner("SENARYO 4 — ImportError Self-Heal (melek_fetch)")

    original_fetch = _fetch.fetch

    async def broken_fetch(*args, **kwargs):
        raise ImportError("requests modülü bulunamadı (demo)")

    _fetch.fetch = broken_fetch
    summary = await core.process("Bu URL'yi indir: https://example.com")
    print(f"  Durum: {summary['steps'][-1]['status'] if summary['steps'] else 'YOK'}\n")
    _fetch.fetch = original_fetch


if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════════╗
║           🕊  M E L E K   C O R E  — T H E  G O D  C O R E    ║
║     Multi-Step Orchestrator · Self-Healing · Event-Driven       ║
║          Sistem: Windows · Ryzen 5 4600H · 16GB · RTX3050      ║
╚══════════════════════════════════════════════════════════════════╝
""")

    async def run_all_scenarios():
        core = MelekCoreOrchestrator(guide_path="melek_rehber.txt")

        async def log_event(payload):
            pass

        for event in ["user_input", "step_success", "step_error",
                      "step_failed", "heal_attempt", "pipeline_done"]:
            await core.bus.subscribe(event, log_event)

        # Run scenarios
        await scenario_main_demo(core)
        await scenario_event_bus(core)
        await scenario_multi_module(core)
        await scenario_heal_import_error(core)

        # Global event report
        print("\n" + "═" * 62)
        print("  📊 GLOBAL EVENT BUS GEÇMİŞİ")
        print("═" * 62)
        history = core.get_event_history()
        by_type = {}
        for ev in history:
            by_type[ev["event"]] = by_type.get(ev["event"], 0) + 1
        for ev_name, count in sorted(by_type.items()):
            print(f"  {ev_name:<30} {count:>3} kez yayınlandı")
        print("═" * 62)
        print(f"  Toplam olay : {len(history)}")
        print(f"  Self-Heal   : {len(core.get_heal_report())} kayıt")
        print("═" * 62)
        print("\n  ✅ Tüm senaryolar tamamlandı. Melek Core çalışıyor.\n")

    asyncio.run(run_all_scenarios())
