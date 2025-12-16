import pandas as pd
import numpy as np
import math
from datetime import datetime, timedelta
import streamlit as st

from pulp import LpProblem, LpMinimize, LpVariable, lpSum, value, PULP_CBC_CMD

class ShiftScheduler:
    """
    Abordagem A:
    - Scheduler cobre apenas agentes produtivos.
    - Fatores são aplicados APENAS NO HEADCOUNT final.
    - Usa PuLP + turnos flexíveis (intervalo de 15 minutos).
    """

    def __init__(self):
        self.shift_interval = 15  # minutos

    # ------------------------------------------------------------------
    # Gerar turnos flexíveis
    # ------------------------------------------------------------------
    def _generate_flexible_shifts(self, shift_duration_minutes):
        shifts = []
        shift_id = 0

        for h in range(24):
            for m in [0, 15, 30, 45]:
                start_min = h*60 + m
                end_min = start_min + shift_duration_minutes

                start_display = f"{h:02d}:{m:02d}"
                end_display = f"{(end_min//60)%24:02d}:{end_min%60:02d}"

                # Cobertura por hora
                covered_hours = []
                for mm in range(start_min, end_min):
                    hour = (mm//60) % 24
                    if hour not in covered_hours:
                        covered_hours.append(hour)

                shift_type = "6h20" if shift_duration_minutes==380 else "7h20"

                shifts.append({
                    "id": shift_id,
                    "type": shift_type,
                    "start_minute": start_min,
                    "end_minute": end_min,
                    "start_display": start_display,
                    "end_display": end_display,
                    "duration": shift_duration_minutes,
                    "covered_hours": covered_hours
                })
                shift_id +=1

        return shifts

    # ------------------------------------------------------------------
    # Matriz de cobertura
    # ------------------------------------------------------------------
    def _coverage_matrix(self, shifts):

        matrix = {}
        for s in shifts:
            matrix[s["id"]] = {}
            start = s["start_minute"]
            end = s["end_minute"]

            for hour in range(24):
                hs = hour * 60
                he = (hour+1) * 60
                overlap = max(0, min(he, end) - max(hs, start))
                if overlap > 0:
                    matrix[s["id"]][hour] = overlap/60.0

        return matrix

    # ------------------------------------------------------------------
    # Daily schedule (PuLP)
    # ------------------------------------------------------------------
    def generate_daily_schedule(self, daily_demand, shift_6h20_percent,
                                shift_7h20_percent):

        # Garantir 24 horas
        full = pd.DataFrame({"hora": range(24)})
        demand = full.merge(daily_demand, on="hora", how="left").fillna(0)
        demand_v = demand["agentes_necessarios"].values

        # Gerar turnos
        shifts = []
        if shift_6h20_percent > 0:
            shifts += self._generate_flexible_shifts(380)
        if shift_7h20_percent > 0:
            shifts += self._generate_flexible_shifts(440)

        coverage = self._coverage_matrix(shifts)

        # Problema PL
        prob = LpProblem("Scheduler", LpMinimize)
        x = {s["id"]: LpVariable(f"x_{s['id']}", lowBound=0, cat="Integer")
             for s in shifts}

        # Objetivo: minimizar agentes
        prob += lpSum([x[s["id"]] for s in shifts])

        # Restrição: cobertura >= demanda
        for h in range(24):
            prob += lpSum([
                x[s["id"]] * coverage[s["id"]].get(h, 0)
                for s in shifts
            ]) >= demand_v[h]

        prob.solve(PULP_CBC_CMD(msg=0))

        # Resultado
        allocated = []
        agent_id = 1
        for s in shifts:
            qty = int(value(x[s["id"]]))
            for _ in range(qty):
                allocated.append({
                    "ID Agente": agent_id,
                    "Tipo Turno": s["type"],
                    "Início Turno": s["start_display"],
                    "Fim Turno": s["end_display"],
                    "Duração (min)": s["duration"]
                })
                agent_id +=1

        return pd.DataFrame(allocated), len(allocated)

    # ------------------------------------------------------------------
    # Monthly schedule com fatores no HEADCOUNT
    # ------------------------------------------------------------------
    def generate_monthly_schedule(self,
                                  forecast_df,
                                  shift_6h20_percent,
                                  shift_7h20_percent,
                                  aderencia,
                                  absenteismo,
                                  encolhimento):

        all_shifts = []
        summary = []

        for date, df_day in forecast_df.groupby("data"):
            daily = df_day[["hora", "agentes_necessarios"]]

            sched_df, n_agents = self.generate_daily_schedule(
                daily,
                shift_6h20_percent,
                shift_7h20_percent
            )

            peak = df_day["agentes_necessarios"].max()

            summary.append({
                "Data": date,
                "Produtivos Necessários": peak,
                "Agentes Escalados": n_agents,
                "Eficiência (%)": round((peak/n_agents)*100,1)
            })

            if not sched_df.empty:
                sched_df["Data"] = date
                all_shifts.append(sched_df)

        summary_df = pd.DataFrame(summary)

        # Headcount mensal com fatores
        peak_produtivo_mes = summary_df["Produtivos Necessários"].max()
        hc_real = peak_produtivo_mes / (aderencia/100)
        hc_real /= (1 - absenteismo/100)
        hc_real /= (1 - encolhimento/100)
        hc_real = math.ceil(hc_real * (7/6))

        all_shifts_df = pd.concat(all_shifts, ignore_index=True) if all_shifts else pd.DataFrame()

        return {
            "monthly_schedule_summary": summary_df,
            "total_unique_agents_month": hc_real,
            "all_allocated_shifts_df": all_shifts_df
        }
