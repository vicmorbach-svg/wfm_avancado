import math
from pyworkforce.queuing import ErlangC
from utils.logging_config import setup_logger

logger = setup_logger(__name__)

class ErlangCalculator:
    """
    Cálculo Erlang C padrão.
    """

    def calculate_agents_for_service_level(
        self,
        volume_chamadas_por_hora: float,
        tma_segundos: float,
        ns_target_percentual: float,
        tempo_meta_segundos: int,
        ocupacao_maxima_percentual: float = 0.85
    ) -> dict:

        if volume_chamadas_por_hora <= 0:
            return {
                "agents": 0,
                "occupancy": 0.0,
                "service_level": 1.0,
                "wait_time": .0
            }

        ns_decimal = ns_target_percentual / 100

        model = ErlangC(
            transactions=volume_chamadas_por_hora,
            asa=tempo_meta_segundos,
            interval=3600,
            aht=tma_segundos,
            sl=ns_decimal,
            max_occupancy=ocupacao_maxima_percentual
        )

        r = model.required_positions(service_level=ns_decimal)

        return {
            "agents": math.ceil(r["positions"]),
            "occupancy": r["occupancy"],
            "service_level": r["service_level"],
            "wait_time": tempo_meta_segundos,
        }
