"""
Scheduler avançado com otimização linear (PuLP).
"""

import pandas as pd
import math
from datetime import datetime, timedelta
from utils.logging_config import setup_logger

try:
    from pulp import *
    PULP_AVAILABLE = True
except ImportError:
    PULP_AVAILABLE = False

logger = setup_logger(__name__)

class ShiftSchedulerAdvanced:
    """
    Scheduler com otimização linear usando PuLP.
    Minimiza número de agentes enquanto cobre 100% da demanda.
    """

    def __init__(self):
        self.use_pulp = PULP_AVAILABLE
        logger.info(f"ShiftSchedulerAdvanced inicializado (PuLP: {self.use_pulp})")

    def generate_optimized_schedule(self,
                                   forecast_df: pd.DataFrame,
                                   shift_6h20_percent: float,
                                   shift_7h20_percent: float,
                                   operation_start_hour: int = 0,
                                   operation_end_hour: int = 23) -> dict:
        """
        Gera escala otimizada com PuLP.

        Returns:
            dict com monthly_schedule_summary, total_unique_agents_month, all_allocated_shifts_df
        """

        if not self.use_pulp:
            logger.warning("PuLP não disponível. Usando heurística gulosa.")
            return self._generate_greedy_schedule(forecast_df, shift_6h20_percent, shift_7h20_percent)

        logger.info("Gerando escala com otimização linear (PuLP)")

        # Criar problema
        prob = LpProblem("WFM_Scheduling", LpMinimize)

        # Variáveis de decisão
        shifts_6h20 = {}
        shifts_7h20 = {}

        for start_h in range(operation_start_hour, operation_end_hour + 1):
            shifts_6h20[start_h] = LpVariable(f"shift_6h20_{start_h}", lowBound=0, cat='Integer')
            shifts_7h20[start_h] = LpVariable(f"shift_7h20_{start_h}", lowBound=0, cat='Integer')

        # Objetivo: minimizar total de agentes
        prob += lpSum(list(shifts_6h20.values()) + list(shifts_7h20.values()))

        # Restrições: cobrir demanda por hora
        for date, daily_df in forecast_df.groupby('data'):
            for hour in range(24):
                demand = daily_df[daily_df['hora'] == hour]['agentes_necessarios'].sum()

                if demand > 0:
                    coverage = 0

                    # Turnos 6h20 (6.33 horas)
                    for start_h in range(operation_start_hour, operation_end_hour + 1):
                        if start_h <= hour < start_h + 6.33:
                            coverage += shifts_6h20[start_h]

                    # Turnos 7h20 (7.33 horas)
                    for start_h in range(operation_start_hour, operation_end_hour + 1):
                        if start_h <= hour < start_h + 7.33:
                            coverage += shifts_7h20[start_h]

                    prob += coverage >= demand, f"demand_{date}_{hour}"

        # Resolver
        prob.solve(PULP_CBC_CMD(msg=0))

        # Extrair resultados
        allocated_shifts = []
        agent_id = 1

        for start_h in range(operation_start_hour, operation_end_hour + 1):
            count_6h20 = int(value(shifts_6h20[start_h]))
            for _ in range(count_6h20):
                allocated_shifts.append({
                    'ID Agente': agent_id,
                    'Tipo Turno': '6h20',
                    'Início Turno': f"{start_h:02d}:00",
                    'Fim Turno': f"{(start_h + 6) % 24:02d}:20",
                    'Duração (min)': 380
                })
                agent_id += 1

            count_7h20 = int(value(shifts_7h20[start_h]))
            for _ in range(count_7h20):
                allocated_shifts.append({
                    'ID Agente': agent_id,
                    'Tipo Turno': '7h20',
                    'Início Turno': f"{start_h:02d}:00",
                    'Fim Turno': f"{(start_h + 7) % 24:02d}:20",
                    'Duração (min)': 440
                })
                agent_id += 1

        all_shifts_df = pd.DataFrame(allocated_shifts)

        # Resumo
        monthly_summary = forecast_df.groupby('data').agg({
            'agentes_necessarios': ['max', 'mean'],
            'volume_previsto': 'sum'
        }).reset_index()
        monthly_summary.columns = ['Data', 'Pico Agentes', 'Média Agentes', 'Volume Total']

        total_agents = len(allocated_shifts)
        headcount = math.ceil(total_agents * (7/6))

        logger.info(f"Escala otimizada: {total_agents} turnos, headcount {headcount}")

        return {
            'monthly_schedule_summary': monthly_summary,
            'total_unique_agents_month': headcount,
            'all_allocated_shifts_df': all_shifts_df
        }

    def _generate_greedy_schedule(self, forecast_df, shift_6h20_percent, shift_7h20_percent) -> dict:
        """Fallback: heurística gulosa."""
        logger.info("Usando heurística gulosa (fallback)")

        # Implementação simplificada
        monthly_summary = forecast_df.groupby('data').agg({
            'agentes_necessarios': ['max', 'mean'],
            'volume_previsto': 'sum'
        }).reset_index()
        monthly_summary.columns = ['Data', 'Pico Agentes', 'Média Agentes', 'Volume Total']

        max_agents = monthly_summary['Pico Agentes'].max()
        headcount = math.ceil(max_agents * (7/6))

        return {
            'monthly_schedule_summary': monthly_summary,
            'total_unique_agents_month': headcount,
            'all_allocated_shifts_df': pd.DataFrame()
        }
