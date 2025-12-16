import pandas as pd
import streamlit as st
import holidays
import numpy as np
import re
from datetime import datetime
from utils.logging_config import setup_logger
from utils.performance import performance_optimizer

logger = setup_logger(__name__)

class DataProcessor:
    """
    Classe responsável por:
    - Carregar múltiplas abas
    - Detectar automaticamente datetime (ISO, BR com/sem segundos)
    - Agregar volume por hora
    - Gerar padrões (média por dia da semana / feriados)
    """

    def __init__(self):
        self.br_holidays = None

    def load_data(self, uploaded_file) -> pd.DataFrame:
        """Carrega CSV ou XLSX (todas as abas)."""
        try:
            if uploaded_file.name.endswith(".csv"):
                df = pd.read_csv(uploaded_file)
            else:
                xls = pd.ExcelFile(uploaded_file)
                dfs = []

                for sheet in xls.sheet_names:
                    dfs.append(pd.read_excel(xls, sheet_name=sheet))

                df = pd.concat(dfs, ignore_index=True)

            logger.info(f"Arquivo carregado: {len(df)} linhas")
            return df

        except Exception as e:
            st.error(f"Erro ao carregar arquivo: {e}")
            return pd.DataFrame()

    def identify_and_convert_datetime(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Detecta automaticamente coluna datetime com regex vetorizado.
        Suporta:
        - dd/MM/yyyy HH:mm
        - dd/MM/yyyy HH:mm:ss
        - ISO 8601 (2025-10-01T00:01:02)
        """

        if df.empty:
            return df

        iso_regex = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$")
        br1_regex = re.compile(r"^\d{2}/\d{2}/\d{4} \d{2}:\d{2}$")
        br2_regex = re.compile(r"^\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2}$")

        candidate_cols = []

        # detectar automaticamente
        for col in df.columns:
            sample = df[col].astype(str).dropna().head(50)

            if sample.apply(lambda x: bool(iso_regex.match(x))).sum() > 5:
                candidate_cols.append((col, "iso"))
            elif sample.apply(lambda x: bool(br1_regex.match(x))).sum() > 5:
                candidate_cols.append((col, "br1"))
            elif sample.apply(lambda x: bool(br2_regex.match(x))).sum() > 5:
                candidate_cols.append((col, "br2"))

        if not candidate_cols:
            st.error("Nenhuma coluna datetime encontrada.")
            return pd.DataFrame()

        datetime_col, fmt = candidate_cols[0]

        logger.info(f"Coluna datetime identificada: {datetime_col} ({fmt})")

        formats = {
            "iso": "%Y-%m-%dT%H:%M:%S",
            "br1": "%d/%m/%Y %H:%M",
            "br2": "%d/%m/%Y %H:%M:%S",
        }

        df["datetime"] = pd.to_datetime(df[datetime_col], format=formats[fmt], errors="coerce")
        df.dropna(subset=["datetime"], inplace=True)

        return df

    def aggregate_and_extract_pattern(self, df: pd.DataFrame) -> dict:
        """Cria padrões de volume por hora, excluindo feriados."""
        if df.empty:
            return {
                'df_volume_hourly': pd.DataFrame(),
                'pattern_df': pd.DataFrame(),
                'avg_daily_volume_per_weekday': pd.DataFrame(),
                'avg_daily_holiday_volume': 0.0
            }

        df["data"] = df["datetime"].dt.date
        df["hora"] = df["datetime"].dt.hour

        # Usar números para dias da semana (0=Segunda, 6=Domingo)
        df["weekday_num"] = df["datetime"].dt.weekday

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
        df["dia_da_semana"] = df["weekday_num"].map(weekday_map)

        years = df["datetime"].dt.year.unique()
        self.br_holidays = holidays.Brazil(years=years)

        df["is_holiday"] = df["data"].apply(lambda d: d in self.br_holidays)

        # Agrupar por data, hora, dia_da_semana, weekday_num e is_holiday
        df_hourly = df.groupby(["data", "hora", "dia_da_semana", "weekday_num", "is_holiday"]).size().reset_index(name="volume")
        df_hourly["datetime"] = pd.to_datetime(df_hourly["data"].astype(str) + " " + df_hourly["hora"].astype(str) + ":00")

        # padrões apenas dias normais
        normal_days = df_hourly[~df_hourly["is_holiday"]]

        # Agrupar por weekday_num e hora (mais confiável que dia_da_semana)
        pattern_df = normal_days.groupby(["weekday_num", "hora"])["volume"].mean().reset_index()

        # Adicionar dia_da_semana para exibição
        pattern_df["dia_da_semana"] = pattern_df["weekday_num"].map(weekday_map)
        pattern_df["tipo_dia"] = "Normal"
        pattern_df.rename(columns={"volume": "volume_medio"}, inplace=True)

        # média por dia útil
        avg_daily = normal_days.groupby("weekday_num")["volume"].sum().reset_index(name="volume_total")
        n_days = normal_days.groupby("weekday_num")["data"].nunique().reset_index(name="num_dias")
        avg_daily = avg_daily.merge(n_days)
        avg_daily["volume_medio_diario"] = avg_daily["volume_total"] / avg_daily["num_dias"]

        # Adicionar dia_da_semana para exibição
        avg_daily["dia_da_semana"] = avg_daily["weekday_num"].map(weekday_map)

        # média feriado em dias de semana (0 a 4)
        weekday_holidays = df_hourly[(df_hourly["is_holiday"]) & (df_hourly["weekday_num"] < 5)]
        if weekday_holidays.empty:
            avg_holiday = 0.0
        else:
            avg_holiday = weekday_holidays.groupby("data")["volume"].sum().mean()

        return {
            "df_volume_hourly": df_hourly,
            "pattern_df": pattern_df,
            "avg_daily_volume_per_weekday": avg_daily,
            "avg_daily_holiday_volume": avg_holiday,
        }
