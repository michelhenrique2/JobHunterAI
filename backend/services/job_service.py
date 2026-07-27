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

    def fetch_all_jobs(self) -> List[Dict[str, Any]]:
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

        return all_jobs