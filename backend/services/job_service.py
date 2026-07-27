from typing import List, Dict, Any
from backend.connectors.gupy import GupyConnector
from core.logger import get_logger

logger = get_logger("JobService")


class JobService:
    """
    Gerenciador central de busca de vagas.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.connectors = {
            "gupy": GupyConnector(config)
        }

    def fetch_all_jobs(self, profile_keywords: List[str] = None, min_score: int = 0) -> List[Dict[str, Any]]:
        active_sources = self.config.get("sources", ["gupy"])
        keywords = self.config.get("search", {}).get("keywords", [])
        locations = self.config.get("search", {}).get("locations", {})

        all_jobs: List[Dict[str, Any]] = []

        for source in active_sources:
            connector = self.connectors.get(source.lower())
            if connector:
                logger.info("Buscando vagas via %s...", source.upper())
                try:
                    jobs = connector.search(keywords=keywords, locations=locations)
                    logger.info("%d vagas encontradas na %s.", len(jobs), source.upper())
                    all_jobs.extend(jobs)
                except Exception as e:
                    logger.exception("Erro ao buscar vagas em %s: %s", source, e)
            else:
                logger.warning("Conector '%s' não cadastrado.", source)

        # If profile keywords provided, compute a simple match score and filter/sort
        if profile_keywords:
            pk_set = set([k.lower() for k in profile_keywords if k])
            for job in all_jobs:
                text = ' '.join([str(job.get(f) or '') for f in ("title", "company", "location", "description")]).lower()
                score = 0
                for kw in pk_set:
                    if kw in text:
                        score += 1
                job["match_score"] = score

            # filter by min_score
            filtered = [j for j in all_jobs if j.get("match_score", 0) >= min_score]
            # sort by score desc
            filtered.sort(key=lambda x: x.get("match_score", 0), reverse=True)
            return filtered

        return all_jobs