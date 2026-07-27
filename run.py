import sys
import json
from pathlib import Path
from backend.services.job_service import JobService
import csv
from datetime import datetime

def run_diagnostics():
    print("=" * 50)
    print(" JobHunter AI - Diagnóstico de Ambiente (Release 0.1)")
    print("=" * 50)
    
    config_path = Path("config/config.json")
    if config_path.exists():
        print("Config (JSON) ................ OK")
    else:
        print("Config (JSON) ................ NÃO ENCONTRADO")
    print("=" * 50)

def run_release_02():
    print("\n========================================")
    print(" JobHunter AI - Release 0.2 (Busca Gupy)")
    print("========================================")

    config_path = Path("config/config.json")
    if not config_path.exists():
        print("❌ Erro: Arquivo config/config.json não encontrado.")
        return

    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    job_service = JobService(config)
    jobs = job_service.fetch_all_jobs()

    # Salvar resultados em JSON e CSV dentro de output/
    out_dir = Path("output")
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = out_dir / f"jobs_{ts}.json"
    csv_path = out_dir / f"jobs_{ts}.csv"

    try:
        with open(json_path, "w", encoding="utf-8") as jf:
            json.dump(jobs, jf, ensure_ascii=False, indent=2)
        print(f"✅ Resultados salvos em JSON: {json_path}")
    except Exception as e:
        print(f"❌ Erro ao salvar JSON: {e}")

    try:
        fieldnames = ["title", "company", "job_type", "location", "url", "source", "description"]
        with open(csv_path, "w", encoding="utf-8", newline="") as cf:
            writer = csv.DictWriter(cf, fieldnames=fieldnames)
            writer.writeheader()
            for j in jobs:
                row = {k: (j.get(k) or "") for k in fieldnames}
                writer.writerow(row)
        print(f"✅ Resultados salvos em CSV: {csv_path}")
    except Exception as e:
        print(f"❌ Erro ao salvar CSV: {e}")

    print("\n----------------------------------------")
    print(f" Total de vagas coletadas: {len(jobs)}")
    print("----------------------------------------")

    for idx, job in enumerate(jobs[:5], 1):
        print(f"{idx}. {job['title']} | {job['company']} ({job['job_type']})")
        print(f"   URL: {job['url']}\n")

if __name__ == "__main__":
    if "--check" in sys.argv:
        run_diagnostics()
    else:
        run_release_02()