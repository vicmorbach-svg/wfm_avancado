"""
Calculadora Erlang C avançada com métricas completas.
"""

import math
import numpy as np
from functools import lru_cache
from pyworkforce.queuing import ErlangC
from utils.logging_config import setup_logger
from utils.performance import performance_optimizer
from config.settings import DEFAULT_MAX_OCCUPANCY

logger = setup_logger(__name__)

class ErlangCalculatorAdvanced:
    """
    Erlang C avançado com:
    - ASA (Average Speed of Answer)
    - Probability of Waiting
    - Queue Length
    - Erlang B
    - Abandonment Rate
    """

    def __init__(self):
        logger.info("ErlangCalculatorAdvanced inicializado")

    @performance_optimizer.cache_result(ttl=3600)
    def calculate_advanced_metrics(self,
                                   volume_chamadas_por_hora: float,
                                   tma_segundos: float,
                                   ns_target_percentual: float,
                                   tempo_meta_segundos: int,
                                   ocupacao_maxima: float = DEFAULT_MAX_OCCUPANCY) -> dict:
        """
        Calcula TODAS as métricas avançadas.

        Returns:
            dict com 12 métricas diferentes
        """

        if volume_chamadas_por_hora <= 0 or tma_segundos <= 0:
            return self._get_empty_metrics()

        # Erlang (intensidade de tráfego)
        erlang = (volume_chamadas_por_hora * tma_segundos) / 3600

        # Usar pyworkforce para agentes
        ns_decimal = ns_target_percentual / 100.0

        try:
            erlang_model = ErlangC(
                transactions=volume_chamadas_por_hora,
                asa=tempo_meta_segundos,
                interval=3600,
                aht=tma_segundos,
                sl=ns_decimal,
                max_occupancy=ocupacao_maxima
            )

            results = erlang_model.required_positions(service_level=ns_decimal)
            agents = math.ceil(results['positions'])

        except Exception as e:
            logger.error(f"Erro Erlang C: {e}")
            return self._get_empty_metrics()

        # Métricas avançadas
        erlang_b = self._calculate_erlang_b(erlang, agents)
        erlang_c = self._calculate_erlang_c(erlang, agents)

        # ASA
        if agents > erlang:
            asa = (erlang_c * tma_segundos) / (agents - erlang)
        else:
            asa = float('inf')

        # Tamanho da fila
        if agents > erlang:
            avg_queue = (erlang_c * erlang) / (agents - erlang)
            max_queue = avg_queue * 3
        else:
            avg_queue = float('inf')
            max_queue = float('inf')

        # Taxa de abandono estimada
        tempo_paciencia = tempo_meta_segundos * 3
        if asa < float('inf'):
            abandonment = erlang_c * (asa / tempo_paciencia)
            abandonment = min(max(abandonment, 0.0), 1.0)
        else:
            abandonment = 0.0

        # Probabilidade de espera imediata
        prob_immediate = 1 - erlang_c

        return {
            'agents': agents,
            'occupancy': results['occupancy'],
            'service_level': results['service_level'],
            'erlang_b': erlang_b,
            'erlang_c': erlang_c,
            'asa': asa if asa != float('inf') else tempo_meta_segundos,
            'avg_queue_length': avg_queue if avg_queue != float('inf') else 0.0,
            'max_queue_length': max_queue if max_queue != float('inf') else 0.0,
            'probability_waiting': erlang_c,
            'probability_immediate': prob_immediate,
            'abandonment_rate': abandonment,
            'utilization': erlang,
            'traffic_intensity': erlang
        }

    @lru_cache(maxsize=2048)
    def _calculate_erlang_b(self, erlang: float, agents: int) -> float:
        """Erlang B (probabilidade de bloqueio)."""
        if agents <= erlang:
            return 1.0

        try:
            numerator = (erlang ** agents) / math.factorial(agents)
            denominator = sum((erlang ** k) / math.factorial(k) for k in range(agents + 1))
            return min(max(numerator / denominator, 0.0), 1.0)
        except (OverflowError, ValueError):
            return 0.0

    @lru_cache(maxsize=2048)
    def _calculate_erlang_c(self, erlang: float, agents: int) -> float:
        """Erlang C (probabilidade de espera)."""
        if agents <= erlang:
            return 1.0

        try:
            erlang_b = self._calculate_erlang_b(erlang, agents)
            erlang_c = erlang_b * agents / (agents - erlang + erlang_b * erlang)
            return min(max(erlang_c, 0.0), 1.0)
        except (ZeroDivisionError, ValueError):
            return 0.0

    def _get_empty_metrics(self) -> dict:
        """Retorna métricas vazias."""
        return {
            'agents': 0,
            'occupancy': 0.0,
            'service_level': 0.0,
            'erlang_b': 0.0,
            'erlang_c': 0.0,
            'asa': 0.0,
            'avg_queue_length': 0.0,
            'max_queue_length': 0.0,
            'probability_waiting': 0.0,
            'probability_immediate': 1.0,
            'abandonment_rate': 0.0,
            'utilization': 0.0,
            'traffic_intensity': 0.0
        }
