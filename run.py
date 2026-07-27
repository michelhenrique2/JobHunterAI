import sys
import json
from pathlib import Path
from backend.services.job_service import JobService
import csv
from datetime import datetime
import subprocess
import webbrowser
import http.server
import socketserver
import threading
import os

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

    # Extract profile keywords from resume if available
    profile_resume_path = config.get("profile", {}).get("resume")
    profile_keywords = None
    if profile_resume_path:
        try:
            from core.resume import extract_keywords_from_pdf
            resume_path = Path(profile_resume_path)
            if resume_path.exists():
                print(f"🔎 Extraindo palavras-chave do currículo: {resume_path}")
                profile_keywords = extract_keywords_from_pdf(str(resume_path), top_n=60)
                print(f"✅ {len(profile_keywords)} palavras-chave extraídas do currículo.")
            else:
                print(f"⚠️ Currículo não encontrado em: {resume_path}")
        except Exception as e:
            print(f"⚠️ Não foi possível extrair palavras do currículo: {e}")

    jobs = job_service.fetch_all_jobs(profile_keywords=profile_keywords)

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

    # Gera viewer HTML automaticamente (usa scripts/generate_viewer.py)
    try:
        print("✨ Gerando viewer HTML...")
        subprocess.run([sys.executable, "scripts/generate_viewer.py"], check=True)
        viewer_path = out_dir / 'viewer.html'
        print(f"✅ Viewer gerado em: {viewer_path}")
    except Exception as e:
        print(f"❌ Erro ao gerar viewer: {e}")

    print("\n----------------------------------------")
    print(f" Total de vagas coletadas: {len(jobs)}")
    print("----------------------------------------")

    for idx, job in enumerate(jobs[:5], 1):
        print(f"{idx}. {job['title']} | {job['company']} ({job['job_type']})")
        print(f"   URL: {job['url']}\n")

    # Se passado --serve, inicia servidor local para servir output/
    if "--serve" in sys.argv:
        try:
            port = 8000
            # allow override with --serve-port=<port>
            for a in sys.argv:
                if a.startswith("--serve-port="):
                    try:
                        port = int(a.split("=", 1)[1])
                    except Exception:
                        pass

            handler = http.server.SimpleHTTPRequestHandler

            def serve():
                with socketserver.TCPServer(("", port), handler) as httpd:
                    print(f"Servidor servido em http://localhost:{port}/viewer.html — pressione Ctrl+C para parar")
                    try:
                        httpd.serve_forever()
                    except KeyboardInterrupt:
                        pass

            thread = threading.Thread(target=serve, daemon=True)
            prev_cwd = Path.cwd()
            try:
                os.chdir(str(out_dir.resolve()))
                thread.start()
                webbrowser.open(f"http://localhost:{port}/viewer.html")
                thread.join()
            finally:
                os.chdir(str(prev_cwd))
        except Exception as e:
            print(f"❌ Erro ao iniciar servidor: {e}")

if __name__ == "__main__":
    if "--check" in sys.argv:
        run_diagnostics()
    else:
        run_release_02()