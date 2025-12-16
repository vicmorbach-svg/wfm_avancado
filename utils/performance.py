"""
Otimizador de performance com cache e processamento paralelo.
"""

import pandas as pd
import numpy as np
from functools import wraps, lru_cache
import time
import hashlib
import pickle
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from typing import Callable, Any
from config.settings import CACHE_TTL, MAX_CACHE_SIZE, PARALLEL_WORKERS
from utils.logging_config import setup_logger

logger = setup_logger(__name__)

class PerformanceOptimizer:
    """
    Otimizador de performance com cache inteligente e processamento paralelo.
    """

    def __init__(self):
        self.cache = {}
        self.cache_stats = {'hits': 0, 'misses': 0, 'total_time_saved': 0.0}
        logger.info("PerformanceOptimizer inicializado")

    def cache_result(self, ttl: int = CACHE_TTL):
        """
        Decorador para cache de resultados com TTL.

        Args:
            ttl: Tempo de vida do cache em segundos
        """
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs):
                # Gerar chave de cache
                cache_key = self._generate_cache_key(func.__name__, args, kwargs)

                # Verificar cache
                if cache_key in self.cache:
                    cached_data, timestamp = self.cache[cache_key]
                    if time.time() - timestamp < ttl:
                        self.cache_stats['hits'] += 1
                        logger.debug(f"Cache HIT: {func.__name__}")
                        return cached_data

                # Executar função
                self.cache_stats['misses'] += 1
                start_time = time.time()
                result = func(*args, **kwargs)
                execution_time = time.time() - start_time

                # Armazenar no cache
                self.cache[cache_key] = (result, time.time())

                # Limpar cache se muito grande
                if len(self.cache) > MAX_CACHE_SIZE:
                    self._cleanup_cache()

                logger.debug(f"Cache MISS: {func.__name__} (tempo: {execution_time:.3f}s)")
                return result

            return wrapper
        return decorator

    def _generate_cache_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        """Gera chave única para cache."""
        key_data = f"{func_name}_{args}_{sorted(kwargs.items())}"
        return hashlib.md5(key_data.encode()).hexdigest()

    def _cleanup_cache(self):
        """Remove entradas antigas do cache."""
        current_time = time.time()
        keys_to_remove = []

        for key, (_, timestamp) in self.cache.items():
            if current_time - timestamp > CACHE_TTL:
                keys_to_remove.append(key)

        for key in keys_to_remove:
            del self.cache[key]

        logger.info(f"Cache limpo: {len(keys_to_remove)} entradas removidas")

    def clear_cache(self):
        """Limpa todo o cache."""
        self.cache.clear()
        logger.info("Cache completamente limpo")

    def get_cache_stats(self) -> dict:
        """Retorna estatísticas do cache."""
        total = self.cache_stats['hits'] + self.cache_stats['misses']
        hit_rate = (self.cache_stats['hits'] / total * 100) if total > 0 else 0

        return {
            'hits': self.cache_stats['hits'],
            'misses': self.cache_stats['misses'],
            'hit_rate': f"{hit_rate:.1f}%",
            'cache_size': len(self.cache)
        }

    @staticmethod
    def parallelize_dataframe(df: pd.DataFrame, func: Callable, n_workers: int = PARALLEL_WORKERS) -> pd.DataFrame:
        """
        Processa DataFrame em paralelo.

        Args:
            df: DataFrame a processar
            func: Função a aplicar
            n_workers: Número de workers

        Returns:
            DataFrame processado
        """
        logger.info(f"Processamento paralelo iniciado ({n_workers} workers)")
        start_time = time.time()

        # Dividir DataFrame
        df_split = np.array_split(df, n_workers)

        # Processar em paralelo
        with ThreadPoolExecutor(max_workers=n_workers) as executor:
            results = list(executor.map(func, df_split))

        # Concatenar resultados
        result_df = pd.concat(results, ignore_index=True)

        execution_time = time.time() - start_time
        logger.info(f"Processamento paralelo concluído ({execution_time:.3f}s)")

        return result_df

    @staticmethod
    def vectorize_datetime_detection(df: pd.DataFrame) -> pd.DataFrame:
        """
        Detecta datetime usando vetorização NumPy.
        Muito mais rápido que loops.
        """
        logger.info("Detecção vetorizada de datetime iniciada")
        start_time = time.time()

        # Compilar regex uma vez
        import re
        iso_pattern = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$')
        br_pattern = re.compile(r'^\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}(:\d{2})?$')

        for col in df.columns:
            if df[col].dtype != object:
                continue

            # Vetorizar verificação
            sample = df[col].astype(str).head(100)
            iso_matches = sample.str.match(iso_pattern, na=False).sum()
            br_matches = sample.str.match(br_pattern, na=False).sum()

            if iso_matches > 10 or br_matches > 10:
                logger.info(f"Coluna datetime detectada: {col}")
                execution_time = time.time() - start_time
                logger.info(f"Detecção concluída ({execution_time:.3f}s)")
                return col

        return None

# Instância global
performance_optimizer = PerformanceOptimizer()
