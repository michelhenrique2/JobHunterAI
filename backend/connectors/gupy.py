import os
import requests
from typing import List, Dict, Any
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from backend.connectors.base import BaseConnector
from core.logger import get_logger

logger = get_logger("GupyConnector")

class GupyConnector(BaseConnector):
    """
    Conector para busca de vagas via API oficial da Gupy.
    """

    BASE_URL = "https://api.gupy.io/api/v1/jobs"
    FALLBACK_URL = "https://employability-portal.gupy.io/api/v1/jobs"

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.token = (
            os.environ.get("GUPY_TOKEN")
            or self.config.get("gupy_token")
            or self.config.get("gupy", {}).get("token")
        )

    def _build_location_params(self, locations: Any) -> Dict[str, str]:
        params: Dict[str, str] = {}
        if not locations:
            return params

        if isinstance(locations, dict):
            if locations.get("aracaju"):
                params["city"] = "Aracaju"
            elif locations.get("remote"):
                params["city"] = "Remoto"

        elif isinstance(locations, list):
            normalized = [str(loc).strip().lower() for loc in locations if loc]
            if "aracaju" in normalized:
                params["city"] = "Aracaju"
            elif "remote" in normalized:
                params["city"] = "Remoto"

        return params

    def search(self, keywords: List[str], locations: Any = None) -> List[Dict[str, Any]]:
        found_jobs: List[Dict[str, Any]] = []

        session = requests.Session()
        retries = Retry(total=3, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504))
        session.mount("https://", HTTPAdapter(max_retries=retries))

        headers = {
            "User-Agent": "JobHunterAI/1.0",
            "Accept": "application/json",
        }

        use_fallback = not self.token
        if use_fallback:
            logger.warning("Nenhum token Gupy configurado. Usando fallback interno para busca sem autenticação.")

        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        params_base = self._build_location_params(locations)
        limit = 50
        offset = 0

        if not self.token and not params_base.get("city"):
            logger.warning("Fallback sem token requer uma cidade definida em locations. Atualize config/config.json ou forneça um token.")
            return []

        search_url = self.FALLBACK_URL if use_fallback else self.BASE_URL

        # If token is present, we can use keywords; otherwise fallback to location-only searches
        keywords_to_query = keywords if self.token and keywords else [None]

        for keyword in keywords_to_query:
            offset = 0
            while True:
                params = {"limit": limit, "offset": offset}
                params.update(params_base)
                if self.token and keyword:
                    params["jobName"] = keyword

                if not self.token and keyword:
                    logger.debug("Ignorando palavras-chave no fallback sem token.")

                try:
                    resp = session.get(search_url, params=params, headers=headers, timeout=10)
                    if resp.status_code == 401 or resp.status_code == 403:
                        logger.warning("Token Gupy inválido ou sem permissão (HTTP %s).", resp.status_code)
                        return []

                    if resp.status_code != 200:
                        snippet = resp.text[:200].replace("\n", " ")
                        logger.warning("Resposta HTTP %s para '%s': %s", resp.status_code, keyword, snippet)
                        break

                    content_type = resp.headers.get("Content-Type", "")
                    if "application/json" in content_type:
                        data = resp.json()
                        # Support both paginated 'data' and direct list responses
                        jobs_data = data.get("data") if isinstance(data, dict) and "data" in data else data
                        if jobs_data is None:
                            jobs_data = []
                    else:
                        snippet = resp.text[:400].replace("\n", " ")
                        logger.warning("Esperado JSON, obtido '%s'. Trecho: %s", content_type, snippet)
                        break

                    if not isinstance(jobs_data, list):
                        logger.debug("jobs_data não é lista; convertendo para lista vazia.")
                        jobs_data = []

                    for item in jobs_data:
                        job_url = item.get("jobUrl") or item.get("url") or f"https://portal.gupy.io/job/{item.get('id')}"
                        job_info = {
                            "title": item.get("name") or item.get("title") or "",
                            "company": item.get("careerPageName") or item.get("company") or "Empresa Gupy",
                            "location": (f"{item.get('city','')} - {item.get('state','')}".strip(" -") if item.get('city') or item.get('state') else item.get('location') or "Brasil"),
                            "job_type": "Remoto" if item.get("isRemote") or item.get("remote") else "Presencial/Híbrido",
                            "url": job_url,
                            "source": "Gupy",
                            "description": item.get("description") or item.get("summary") or "",
                        }
                        found_jobs.append(self.normalize_job(job_info))

                    # If fewer results than limit, we're at the end
                    if len(jobs_data) < limit:
                        break

                    offset += limit
                except Exception as e:
                    logger.exception("Erro ao buscar '%s': %s", keyword, e)
                    break

        # Deduplicate by URL
        seen_urls = set()
        unique_jobs = []
        for job in found_jobs:
            url = job.get("url")
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_jobs.append(job)

        return unique_jobs