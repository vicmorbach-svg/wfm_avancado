"""
Validadores de dados.
"""

import pandas as pd
from typing import Tuple
from utils.logging_config import setup_logger

logger = setup_logger(__name__)

class DataValidator:
    """Validador de dados de entrada."""

    @staticmethod
    def validate_dataframe(df: pd.DataFrame) -> Tuple[bool, str]:
        """
        Valida DataFrame básico.

        Returns:
            (is_valid, message)
        """
        if df.empty:
            return False, "DataFrame está vazio"

        if 'datetime' not in df.columns:
            return False, "Coluna 'datetime' não encontrada"

        if df['datetime'].isna().sum() > 0:
            return False, f"Coluna 'datetime' contém {df['datetime'].isna().sum()} valores nulos"

        return True, "DataFrame válido"

    @staticmethod
    def validate_forecast_df(df: pd.DataFrame) -> Tuple[bool, str]:
        """Valida DataFrame de previsão."""
        required_cols = ['data', 'hora', 'agentes_necessarios', 'volume_previsto']

        missing = [col for col in required_cols if col not in df.columns]
        if missing:
            return False, f"Colunas faltando: {', '.join(missing)}"

        if df['agentes_necessarios'].isna().sum() > 0:
            return False, "Coluna 'agentes_necessarios' contém valores nulos"

        return True, "Forecast válido"

    @staticmethod
    def validate_parameters(params: dict) -> Tuple[bool, str]:
        """Valida parâmetros Erlang C."""
        required = ['tma_segundos', 'nivel_servico', 'tempo_meta_segundos']

        for key in required:
            if key not in params:
                return False, f"Parâmetro '{key}' faltando"

            if params[key] <= 0:
                return False, f"Parâmetro '{key}' deve ser > 0"

        if not (70 <= params['nivel_servico'] <= 95):
            return False, "Nível de serviço deve estar entre 70% e 95%"

        return True, "Parâmetros válidos"
