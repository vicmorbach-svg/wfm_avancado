import math
import pandas as pd
import holidays
from datetime import datetime, timedelta
import streamlit as st

class Forecaster:
    """
    Abordagem A:
    - Erlang calcula APENAS agentes produtivos.
    - NÃO aplica aderência, absenteísmo, encolhimento aqui.
    - Fatores só entram no cálculo do headcount final.
    """

    def __init__(self):
        self.br_holidays = None

    def generate_forecast(self,
                          start_date,
                          num_days,
                          pattern_df,
                          erlang_calculator,
                          tma_segundos,
                          nivel_servico,
                          tempo_meta_ns_seg,
                          aderencia,
                          absenteismo,
                          encolhimento,
                          concurrency,
                          avg_daily_volume_per_weekday,
                          avg_daily_holiday_volume):

        if pattern_df.empty:
            st.error("pattern_df está vazio.")
            return pd.DataFrame()

        forecast = []
        years = list(range(start_date.year, start_date.year + 2))
        self.br_holidays = holidays.Brazil(years=years)

        # Mapeamento para nomes em português (para exibição)
        weekday_map = {
            0: "Segunda-feira",
            1: "Terça-feira",
            2: "Quarta-feira",
            3: "Quinta-feira",
            4: "Sexta-feira",
            5: "Sábado",
            6: "Domingo",
        }

        for d in range(num_days):
            date = start_date + timedelta(days=d)

            # Usar weekday() que retorna 0-6 (0=Segunda, 6=Domingo)
            weekday_num = date.weekday()
            day_name_pt = weekday_map[weekday_num]
            is_holiday = date.date() in self.br_holidays

            for hour in range(24):
                # --- 1. Obter volume base ---
                volume = self._get_volume_hour(
                    pattern_df=pattern_df,
                    weekday_num=weekday_num,  # Usar número do dia da semana
                    hour=hour,
                    is_holiday=is_holiday,
                    avg_daily_weekday=avg_daily_volume_per_weekday,
                    avg_daily_holiday=avg_daily_holiday_volume
                )

                # --- 2. Erlang calcula apenas agentes produtivos ---
                erlang_res = erlang_calculator.calculate_agents_for_service_level(
                    volume_chamadas_por_hora=volume,
                    tma_segundos=tma_segundos,
                    ns_target_percentual=nivel_servico,
                    tempo_meta_segundos=tempo_meta_ns_seg
                )

                agentes_produtivos = erlang_res["agents"]

                # --- 3. Aplicar concurrency (se >1 simultâneo) ---
                agentes_produtivos = math.ceil(agentes_produtivos / concurrency)

                forecast.append({
                    "data_hora": datetime(date.year, date.month, date.day, hour),
                    "data": date.date(),
                    "hora": hour,
                    "dia_da_semana": day_name_pt,
                    "weekday_num": weekday_num,  # Adicionar weekday_num
                    "is_feriado": is_holiday,
                    "volume_previsto": volume,
                    "agentes_necessarios": agentes_produtivos  # APENAS produtivos
                })

        return pd.DataFrame(forecast)

    # ------------------------
    # Volume por hora
    # ------------------------
    def _get_volume_hour(self, pattern_df, weekday_num, hour, is_holiday,
                         avg_daily_weekday, avg_daily_holiday):
        """
        Obtém volume previsto para uma hora específica.

        Args:
            pattern_df: DataFrame com padrões históricos
            weekday_num: Número do dia da semana (0=Segunda, 6=Domingo)
            hour: Hora do dia (0-23)
            is_holiday: Se é feriado
            avg_daily_weekday: DataFrame com volume médio por dia da semana
            avg_daily_holiday: Volume médio diário de feriados
        """
        # Feriado: usar média de feriados / 24
        if is_holiday:
            if avg_daily_holiday > 0:
                return avg_daily_holiday / 24
            else:
                return 0.0

        # Dia normal: buscar no pattern_df pelo weekday_num
        row = pattern_df[
            (pattern_df["weekday_num"] == weekday_num) &
            (pattern_df["hora"] == hour)
        ]

        if not row.empty:
            return float(row["volume_medio"].iloc[0])

        # Fallback: média diária do dia da semana / 24
        fallback = avg_daily_weekday[
            avg_daily_weekday["weekday_num"] == weekday_num
        ]

        if not fallback.empty:
            return float(fallback["volume_medio_diario"].iloc[0]) / 24

        # Último fallback
        return 0.0
