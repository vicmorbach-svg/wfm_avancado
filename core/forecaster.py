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

        day_map = {
            "Monday": "Segunda-feira",
            "Tuesday": "Terça-feira",
            "Wednesday": "Quarta-feira",
            "Thursday": "Quinta-feira",
            "Friday": "Sexta-feira",
            "Saturday": "Sábado",
            "Sunday": "Domingo",
        }

        for d in range(num_days):
            date = start_date + timedelta(days=d)
            day_name_en = date.strftime("%A")
            day_name_pt = day_map.get(day_name_en, day_name_en)
            is_holiday = date.date() in self.br_holidays

            for hour in range(24):

                # --- 1. Obter volume base ---
                volume = self._get_volume_hour(
                    pattern_df=pattern_df,
                    weekday=day_name_pt,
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
                    "is_feriado": is_holiday,
                    "volume_previsto": volume,
                    "agentes_necessarios": agentes_produtivos  # APENAS produtivos
                })

        return pd.DataFrame(forecast)

    # ------------------------
    # Volume por hora
    # ------------------------
    def _get_volume_hour(self, pattern_df, weekday, hour, is_holiday,
                         avg_daily_weekday, avg_daily_holiday):

        if is_holiday:
            if avg_daily_holiday > 0:
                return avg_daily_holiday / 24
            else:
                return 0.0

        row = pattern_df[
            (pattern_df["dia_da_semana"] == weekday) &
            (pattern_df["hora"] == hour)
        ]

        if not row.empty:
            return float(row["volume_medio"].iloc[0])

        # fallback média do dia/24
        fallback = avg_daily_weekday[
            avg_daily_weekday["dia_da_semana"] == weekday
        ]
        if not fallback.empty:
            return float(fallback["volume_medio_diario"].iloc[0]) / 24

        return 0.0
