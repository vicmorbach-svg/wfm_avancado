import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import math
import calendar
import io
import locale
import calendar

# Configurar localização para português brasileiro
try:
    locale.setlocale(locale.LC_TIME, 'pt_BR.UTF-8')  # Linux/Mac
except:
    try:
        locale.setlocale(locale.LC_TIME, 'Portuguese_Brazil.1252')  # Windows
    except:
        pass  # Se falhar, mantém inglês

# Importar módulos OTIMIZADOS
from core.data_processor import DataProcessor
from core.erlang_calculator import ErlangCalculator
from core.erlang_advanced import ErlangCalculatorAdvanced
from core.forecaster import Forecaster
from core.forecaster_advanced import ForecasterAdvanced
from core.shift_scheduler import ShiftScheduler
from core.shift_scheduler_advanced import ShiftSchedulerAdvanced
from utils.performance import performance_optimizer
from utils.logging_config import setup_logger
from utils.validators import DataValidator
from config.settings import *

# Setup
logger = setup_logger(__name__)
data_processor = DataProcessor()
erlang_calculator = ErlangCalculator()
erlang_advanced = ErlangCalculatorAdvanced()
forecaster = Forecaster()
forecaster_advanced = ForecasterAdvanced()
shift_scheduler = ShiftScheduler()
shift_scheduler_advanced = ShiftSchedulerAdvanced()
validator = DataValidator()

st.set_page_config(layout="wide", page_title="WFM System Pro - Previsão e Dimensionamento")

# Configurações de personalização
st.markdown(
    f"""
    <style>
    .stApp {{
        --primary-color: {CUSTOM_PRIMARY_COLOR};
        --secondary-background-color: {CUSTOM_SECONDARY_COLOR};
    }}
    .stTabs [data-baseweb="tab-list"] button [data-testid="stMarkdownContainer"] p {{
        font-size:1.2rem;
    }}
    </style>
    """,
    unsafe_allow_html=True
)

# Título
st.title("📊 Sistema de Workforce Management (WFM)")
st.subheader("Previsão de Atendimentos, Dimensionamento de Agentes e Geração de Escalas Otimizadas")

# Inicializar session_state
if "df_raw" not in st.session_state:
    st.session_state["df_raw"] = pd.DataFrame()
if "df_processed" not in st.session_state:
    st.session_state["df_processed"] = pd.DataFrame()
if "df_volume_hourly" not in st.session_state:
    st.session_state["df_volume_hourly"] = pd.DataFrame()
if "pattern_df" not in st.session_state:
    st.session_state["pattern_df"] = pd.DataFrame()
if "forecast_df" not in st.session_state:
    st.session_state["forecast_df"] = pd.DataFrame()
if "monthly_schedule_summary" not in st.session_state:
    st.session_state["monthly_schedule_summary"] = pd.DataFrame()
if "all_allocated_shifts_df" not in st.session_state:
    st.session_state["all_allocated_shifts_df"] = pd.DataFrame()
if "total_unique_agents_month" not in st.session_state:
    st.session_state["total_unique_agents_month"] = 0
if "avg_daily_volume_per_weekday" not in st.session_state:
    st.session_state["avg_daily_volume_per_weekday"] = pd.DataFrame()
if "avg_daily_holiday_volume" not in st.session_state:
    st.session_state["avg_daily_holiday_volume"] = 0.0
if "scenarios" not in st.session_state:
    st.session_state["scenarios"] = {}

# Parâmetros
if "tma_minutos" not in st.session_state:
    st.session_state["tma_minutos"] = DEFAULT_TMA_MINUTES
if "nivel_servico" not in st.session_state:
    st.session_state["nivel_servico"] = DEFAULT_SERVICE_LEVEL
if "tempo_meta_ns_min" not in st.session_state:
    st.session_state["tempo_meta_ns_min"] = DEFAULT_TEMPO_META_MIN
if "aderencia" not in st.session_state:
    st.session_state["aderencia"] = DEFAULT_ADERENCIA
if "absenteismo" not in st.session_state:
    st.session_state["absenteismo"] = DEFAULT_ABSENTEISMO
if "encolhimento" not in st.session_state:
    st.session_state["encolhimento"] = DEFAULT_ENCOLHIMENTO
if "concurrency" not in st.session_state:
    st.session_state["concurrency"] = DEFAULT_CONCURRENCY
if "shift_6h20_percent" not in st.session_state:
    st.session_state["shift_6h20_percent"] = DEFAULT_SHIFT_6H20_PERCENT
if "shift_7h20_percent" not in st.session_state:
    st.session_state["shift_7h20_percent"] = DEFAULT_SHIFT_7H20_PERCENT
if "target_month_start" not in st.session_state:
    st.session_state["target_month_start"] = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
if "num_days_forecast" not in st.session_state:
    st.session_state["num_days_forecast"] = 30
if "last_uploaded_file_name" not in st.session_state:
    st.session_state["last_uploaded_file_name"] = None
if "forecast_needs_recalc" not in st.session_state:
    st.session_state["forecast_needs_recalc"] = False

# Sidebar
st.sidebar.title("Navegação")
selected_tab = st.sidebar.radio(
    "Escolha uma seção:",
    [
        "1. Home",
        "2. Carregamento de Dados",
        "3. Parâmetros Erlang C",
        "4. Dimensionamento e Previsão",
        "5. Gráficos de Análise",
        "6. Escala de Agentes",
        "7. Download de Relatórios",
        "8. Métricas Avançadas",
        "9. Análise de Cenários",
        "10. Performance"
    ],
    index=0,
)

# Seção 1: Home
if selected_tab == "1. Home":
    st.header("Bem-vindo ao Sistema de Workforce Management (WFM)")
    st.markdown("""
        Este aplicativo foi desenvolvido para auxiliar no planejamento e gestão da força de trabalho,
        do contact center.

        ### 🚀 **Novidades da Versão:**

        ✅ **Performance otimizada** — Cache inteligente e processamento paralelo  
        ✅ **Métricas avançadas** — ASA, Probability of Waiting, Queue Length  
        ✅ **Análise de cenários** — Otimista, Base, Pessimista  
        ✅ **Scheduler otimizado** — Programação linear com PuLP  
        ✅ **Logging estruturado** — Rastreamento completo de operações  
        ✅ **Validação robusta** — Detecção automática de erros  

        ### 📊 **Funcionalidades:**
        - **Carregar dados históricos** de volume de atendimentos
        - **Definir parâmetros** essenciais para dimensionamento
        - **Gerar previsões** de volume e agentes necessários
        - **Visualizar gráficos** interativos
        - **Criar escalas** otimizadas de agentes
        - **Baixar relatórios** consolidados

        Utilize o menu na barra lateral esquerda para navegar entre as seções.
    """)
    st.info("💡 Comece carregando seus dados na seção '2. Carregamento de Dados'.")

# Seção 2: Carregamento de Dados
elif selected_tab == "2. Carregamento de Dados":
    st.header("Carregamento e Processamento de Dados Históricos")
    st.markdown("""
        Faça o upload do seu arquivo de dados históricos de atendimentos (CSV ou XLSX).
        O sistema irá identificar automaticamente a coluna de data/hora e agregar os volumes por hora.

        **Formatos suportados:**
        - `DD/MM/YYYY HH:MM:SS`
        - `DD/MM/YYYY HH:MM`
        - `YYYY-MM-DDTHH:MM:SS` (ISO 8601)

        **Observações:**
        - Múltiplas abas (XLSX) serão concatenadas automaticamente
        - Feriados serão identificados e tratados separadamente
    """)

    uploaded_file = st.file_uploader("Selecione seu arquivo de dados (CSV ou XLSX)", type=["csv", "xlsx"])

    if uploaded_file is not None:
        if st.session_state["last_uploaded_file_name"] != uploaded_file.name:
            st.session_state["last_uploaded_file_name"] = uploaded_file.name
            # Resetar todos os DataFrames
            st.session_state["df_raw"] = pd.DataFrame()
            st.session_state["df_processed"] = pd.DataFrame()
            st.session_state["df_volume_hourly"] = pd.DataFrame()
            st.session_state["pattern_df"] = pd.DataFrame()
            st.session_state["forecast_df"] = pd.DataFrame()
            st.session_state["monthly_schedule_summary"] = pd.DataFrame()
            st.session_state["all_allocated_shifts_df"] = pd.DataFrame()
            st.session_state["total_unique_agents_month"] = 0
            st.session_state["avg_daily_volume_per_weekday"] = pd.DataFrame()
            st.session_state["avg_daily_holiday_volume"] = 0.0
            st.session_state["scenarios"] = {}
            st.info(f"Novo arquivo '{uploaded_file.name}' carregado. Processando...")

        with st.spinner("Analisando o arquivo e extraindo padrões... Por favor, aguarde."):
            df_raw_temp = data_processor.load_data(uploaded_file)
            st.session_state["df_raw"] = df_raw_temp.copy()

            if not st.session_state["df_raw"].empty:
                df_processed_temp = data_processor.identify_and_convert_datetime(st.session_state["df_raw"].copy())

                if not df_processed_temp.empty and 'datetime' in df_processed_temp.columns:
                    df_processed_temp['datetime'] = pd.to_datetime(df_processed_temp['datetime'], errors='coerce')
                    df_processed_temp.dropna(subset=['datetime'], inplace=True)

                st.session_state["df_processed"] = df_processed_temp.copy()

                if not st.session_state["df_processed"].empty:
                    patterns_result = data_processor.aggregate_and_extract_pattern(st.session_state["df_processed"].copy())
                    st.session_state["df_volume_hourly"] = patterns_result['df_volume_hourly']
                    st.session_state["pattern_df"] = patterns_result['pattern_df']
                    st.session_state["avg_daily_volume_per_weekday"] = patterns_result['avg_daily_volume_per_weekday']
                    st.session_state["avg_daily_holiday_volume"] = patterns_result['avg_daily_holiday_volume']

                    st.success("✅ Arquivo carregado e analisado com sucesso!")

                    # Exibir total de atendimentos
                    total_atendimentos = len(st.session_state["df_processed"])
                    st.metric("📊 Total de Atendimentos Carregados", f"{total_atendimentos:,}")

                    st.subheader("Amostra dos Dados Processados (Volume por Hora)")
                    st.dataframe(st.session_state["df_volume_hourly"].head(20))

                    st.subheader("Padrões de Atendimento por Hora (Média)")
                    st.dataframe(st.session_state["pattern_df"].head(20))

                    st.subheader("Média Diária de Atendimentos por Dia da Semana")
                    st.dataframe(st.session_state["avg_daily_volume_per_weekday"])
                    st.info(f"📅 Média Diária de Atendimentos em Feriados: {st.session_state['avg_daily_holiday_volume']:.2f}")

                else:
                    st.error("❌ O DataFrame processado está vazio. Verifique o formato da coluna de data/hora.")
            else:
                st.error("❌ O arquivo carregado está vazio ou não pôde ser lido.")
    else:
        st.info("⏳ Aguardando o upload de um arquivo para iniciar o processamento.")

# Seção 3: Parâmetros Erlang C
elif selected_tab == "3. Parâmetros Erlang C":
    st.header("Configuração dos Parâmetros para Dimensionamento")
    st.markdown("Ajuste os parâmetros abaixo para o cálculo do Erlang C e outros fatores de dimensionamento.")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Parâmetros Erlang C")
        st.session_state["tma_minutos"] = st.number_input(
            "TMA (Tempo Médio de Atendimento em minutos)",
            min_value=0.1, 
            value=float(st.session_state["tma_minutos"]), 
            step=0.1, 
            format="%.1f"
        )
        st.session_state["nivel_servico"] = st.slider(
            "Nível de Serviço (%) (Ex: 80% em 20s):",
            min_value=70,
            max_value=95,
            value=int(st.session_state["nivel_servico"]),
            step=5,
            help="Percentual de interações que devem ser atendidas dentro de um tempo meta."
        )
        st.session_state["tempo_meta_ns_min"] = st.number_input(
            "Tempo Meta do Nível de Serviço (minutos):",
            min_value=0.1,
            max_value=60.0,
            value=float(st.session_state["tempo_meta_ns_min"]),
            step=0.1,
            format="%.2f",
            help="Tempo máximo em minutos para atingir o Nível de Serviço desejado."
        )

    with col2:
        st.subheader("Fatores de Ajuste")
        st.session_state["aderencia"] = st.slider(
            "Aderência (%):",
            min_value=70,
            max_value=100,
            value=int(st.session_state["aderencia"]),
            step=1,
            help="Percentual da carga horária teórica efetivamente cumprida."
        )
        st.session_state["absenteismo"] = st.slider(
            "Absenteísmo (%):",
            min_value=0,
            max_value=30,
            value=int(st.session_state["absenteismo"]),
            step=1,
            help="Percentual de agentes indisponíveis."
        )
        st.session_state["encolhimento"] = st.slider(
            "Taxa de Encolhimento (Shrinkage) (%):",
            min_value=0,
            max_value=50,
            value=int(st.session_state["encolhimento"]),
            step=1,
            help="Percentual de tempo não produtivo."
        )
        st.session_state["concurrency"] = st.slider(
            "Atendimentos Simultâneos (Concurrency):",
            min_value=1.0,
            max_value=5.0,
            value=float(st.session_state["concurrency"]),
            step=1.0,
            help="Número de interações simultâneas por agente."
        )

    st.markdown("---")
    if st.button("💾 Salvar Parâmetros"):
        erlang_calculator.clear_cache() if hasattr(erlang_calculator, 'clear_cache') else None
        performance_optimizer.clear_cache()
        st.session_state["forecast_needs_recalc"] = True
        st.success("✅ Parâmetros salvos! Cache limpo. Recalcule a previsão na Seção 4.")

# Seção 4: Dimensionamento e Previsão
elif selected_tab == "4. Dimensionamento e Previsão":
    st.header("Dimensionamento de Agentes e Previsão de Volume")

    if st.session_state["forecast_needs_recalc"]:
        st.warning("⚠️ Os parâmetros foram alterados. Clique em 'Gerar Previsão' para recalcular.")

    if st.session_state["df_volume_hourly"].empty:
        st.warning("⚠️ Por favor, carregue os dados na Seção 2 primeiro.")
    else:
        st.subheader("Período da Previsão")

        current_year = datetime.now().year
        current_month = datetime.now().month

        # Nomes dos meses em português
        meses_pt = {
        1: "Janeiro",
        2: "Fevereiro",
        3: "Março",
        4: "Abril",
        5: "Maio",
        6: "Junho",
        7: "Julho",
        8: "Agosto",
        9: "Setembro",
        10: "Outubro",
        11: "Novembro",
        12: "Dezembro"
}

        col1, col2 = st.columns(2)
        with col1:
            selected_year = st.selectbox(
                "Ano:",
                list(range(current_year, current_year + 3)),
                index=0
            )
        with col2:
            selected_month = st.selectbox(
                "Mês:",
                list(range(1, 13)),
                index=current_month - 1,
                format_func=lambda x: meses_pt[x]  # ✅ Exibe em português
            )

        target_month_start = datetime(selected_year, selected_month, 1)
        st.session_state["target_month_start"] = target_month_start

        num_days_in_month = calendar.monthrange(selected_year, selected_month)[1]
        st.session_state["num_days_forecast"] = num_days_in_month

        st.info(f"📅 Previsão para: **{meses_pt[selected_month]}** de **{selected_year}** ({num_days_in_month} dias)")


        if st.button("🚀 Gerar Previsão e Dimensionamento"):
            with st.spinner("Gerando previsão... Aguarde."):
                tempo_meta_ns_seg = int(st.session_state["tempo_meta_ns_min"] * 60)

                # ✅ ABORDAGEM A: Forecast gera APENAS agentes produtivos
                forecast_df_temp = forecaster.generate_forecast(
                    start_date=st.session_state["target_month_start"],
                    num_days=st.session_state["num_days_forecast"],
                    pattern_df=st.session_state["pattern_df"].copy(),
                    erlang_calculator=erlang_calculator,
                    tma_segundos=st.session_state["tma_minutos"] * 60,
                    nivel_servico=st.session_state["nivel_servico"],
                    tempo_meta_ns_seg=tempo_meta_ns_seg,
                    aderencia=st.session_state["aderencia"],
                    absenteismo=st.session_state["absenteismo"],
                    encolhimento=st.session_state["encolhimento"],
                    concurrency=st.session_state["concurrency"],
                    avg_daily_volume_per_weekday=st.session_state["avg_daily_volume_per_weekday"].copy(),
                    avg_daily_holiday_volume=st.session_state["avg_daily_holiday_volume"]
                )

                st.session_state["forecast_df"] = forecast_df_temp.copy()
                st.session_state["forecast_needs_recalc"] = False

                if not st.session_state["forecast_df"].empty:
                    st.success("✅ Previsão gerada com sucesso!")

                    st.markdown("---")
                    st.subheader("📊 Resumo da Previsão (Agentes Produtivos)")
                    st.info("ℹ️ **Abordagem A**: Os valores mostrados representam apenas agentes produtivos. Fatores de aderência, absenteísmo e encolhimento serão aplicados no headcount final.")

                    total_volume_previsto = st.session_state["forecast_df"]["volume_previsto"].sum()
                    media_agentes_necessarios = st.session_state["forecast_df"]["agentes_necessarios"].mean()
                    pico_agentes = st.session_state["forecast_df"]["agentes_necessarios"].max()

                    col1, col2, col3 = st.columns(3)
                    col1.metric("📊 Volume Total Previsto", f"{total_volume_previsto:,.0f}")
                    col2.metric("👥 Média de Agentes Produtivos", f"{media_agentes_necessarios:.1f}")
                    col3.metric("🔝 Pico de Agentes Produtivos", f"{pico_agentes}")

                    st.subheader("Amostra da Previsão")
                    st.dataframe(st.session_state["forecast_df"].head(50))
                else:
                    st.error("❌ Erro ao gerar previsão.")

        if not st.session_state["forecast_df"].empty:
            st.subheader("Previsão Atual")
            st.dataframe(st.session_state["forecast_df"].head(20))


# Seção 5: Gráficos de Análise
elif selected_tab == "5. Gráficos de Análise":
    st.header("Gráficos de Análise")

    if st.session_state["forecast_df"].empty:
        st.warning("⚠️ Gere a previsão na Seção 4 primeiro.")
    else:
        st.subheader("Volume Previsto por Hora")
        fig_volume = px.line(
            st.session_state["forecast_df"],
            x="data_hora",
            y="volume_previsto",
            title="Volume Previsto de Atendimentos por Hora",
            labels={"data_hora": "Data/Hora", "volume_previsto": "Volume Previsto"}
        )
        st.plotly_chart(fig_volume, use_container_width=True)

        st.subheader("Agentes Necessários por Hora")
        fig_agents = px.line(
            st.session_state["forecast_df"],
            x="data_hora",
            y="agentes_necessarios",
            title="Agentes Necessários por Hora",
            labels={"data_hora": "Data/Hora", "agentes_necessarios": "Agentes"}
        )
        st.plotly_chart(fig_agents, use_container_width=True)

        st.subheader("Distribuição por Dia da Semana")
        daily_summary = st.session_state["forecast_df"].groupby("dia_da_semana").agg({
            "volume_previsto": "sum",
            "agentes_necessarios": "mean"
        }).reset_index()

        fig_weekday = go.Figure()
        fig_weekday.add_trace(go.Bar(
            x=daily_summary["dia_da_semana"],
            y=daily_summary["volume_previsto"],
            name="Volume Previsto",
            yaxis="y"
        ))
        fig_weekday.add_trace(go.Scatter(
            x=daily_summary["dia_da_semana"],
            y=daily_summary["agentes_necessarios"],
            name="Média de Agentes",
            yaxis="y2",
            mode="lines+markers"
        ))
        fig_weekday.update_layout(
            title="Volume e Agentes por Dia da Semana",
            yaxis=dict(title="Volume Previsto"),
            yaxis2=dict(title="Média de Agentes", overlaying="y", side="right")
        )
        st.plotly_chart(fig_weekday, use_container_width=True)

# ----------------------------------------------------------
# SEÇÃO 6 — ESCALA DE AGENTES (ABORDAGEM A)
# ----------------------------------------------------------
elif selected_tab == "6. Escala de Agentes":
    st.header("Geração de Escala de Agentes (Abordagem A)")

    if st.session_state["forecast_df"].empty:
        st.warning("Por favor, gere a previsão na seção 'Dimensionamento e Previsão' antes de criar a escala.")
        st.stop()

    st.subheader("Configuração das Cargas Horárias")

    col1, col2 = st.columns(2)
    with col1:
        st.session_state["shift_6h20_percent"] = st.slider(
            "Percentual de Turnos 6h20 (%)",
            0, 100, st.session_state["shift_6h20_percent"], 5
        )
    with col2:
        st.session_state["shift_7h20_percent"] = st.slider(
            "Percentual de Turnos 7h20 (%)",
            0, 100, st.session_state["shift_7h20_percent"], 5
        )

    total_pct = (
        st.session_state["shift_6h20_percent"] +
        st.session_state["shift_7h20_percent"]
    )

    if total_pct == 0:
        st.error("A soma dos percentuais deve ser maior que 0%.")
        st.stop()
    elif total_pct != 100:
        st.warning(f"A soma dos percentuais é {total_pct}%. Será normalizada internamente.")

    st.markdown("---")
    st.subheader("📋 Fatores Aplicados no Headcount Final")

    c1, c2, c3 = st.columns(3)
    c1.metric("Aderência", f"{st.session_state['aderencia']}%")
    c2.metric("Absenteísmo", f"{st.session_state['absenteismo']}%")
    c3.metric("Encolhimento", f"{st.session_state['encolhimento']}%")

    st.info("""
    **Abordagem A**  
    - A escala é gerada para cobrir APENAS os agentes produtivos (resultado direto do Erlang).
    - Aderência, absenteísmo e encolhimento só entram no **cálculo do headcount final**, 
      evitando contagem dupla.
    """)

    st.markdown("---")

    st.subheader("📅 Gerar Escala")

    if st.button("Gerar Escala Mensal com PuLP"):
        with st.spinner("Otimizando escala com PuLP (turnos flexíveis)..."):

            schedule_result = shift_scheduler.generate_monthly_schedule(
                forecast_df=st.session_state["forecast_df"].copy(),
                shift_6h20_percent=st.session_state["shift_6h20_percent"],
                shift_7h20_percent=st.session_state["shift_7h20_percent"],
                aderencia=st.session_state["aderencia"],
                absenteismo=st.session_state["absenteismo"],
                encolhimento=st.session_state["encolhimento"],
            )

            st.session_state["monthly_schedule_summary"] = schedule_result["monthly_schedule_summary"]
            st.session_state["total_unique_agents_month"] = schedule_result["total_unique_agents_month"]
            st.session_state["all_allocated_shifts_df"] = schedule_result["all_allocated_shifts_df"]

        st.success("Escala gerada com sucesso!")

    # ----------------------------------------------------------
    # RESULTADOS
    # ----------------------------------------------------------
    if not st.session_state.get("monthly_schedule_summary", pd.DataFrame()).empty:

        st.subheader("📊 Comparação Produção vs Escala (Abordagem A)")

        st.dataframe(st.session_state["monthly_schedule_summary"])

        avg_eff = st.session_state["monthly_schedule_summary"]["Eficiência (%)"].mean()
        peak_productive = st.session_state["monthly_schedule_summary"]["Produtivos Necessários"].max()

        st.markdown("---")

        c1, c2, c3 = st.columns(3)
        c1.metric("Eficiência Média", f"{avg_eff:.1f}%")
        c2.metric("Pico Produtivo (Mês)", f"{peak_productive}")
        c3.metric("Headcount Final (6x1)", f"{st.session_state['total_unique_agents_month']}")

        # Interpretação
        st.subheader("💡 Interpretação dos Resultados")

        if avg_eff >= 95:
            st.success("Excelente! A escala está praticamente perfeita e alinhada ao dimensionamento Erlang.")
        elif avg_eff >= 85:
            st.info("Boa eficiência. Pequena margem para otimização, mas resultado sólido.")
        else:
            st.warning("Atenção: a eficiência está baixa. Verifique padrões de turnos, demanda ou fatores aplicados.")

        # ----------------------------------------------------------
        # HEADCOUNT REAL
        # ----------------------------------------------------------

        st.markdown("---")
        st.subheader("📐 Cálculo do Headcount Real (Abordagem A)")

        ader = st.session_state["aderencia"]
        absn = st.session_state["absenteismo"]
        enc = st.session_state["encolhimento"]
        hc_final = st.session_state["total_unique_agents_month"]

        st.code(f"""
Pico Produtivo = {peak_productive}

Headcount Real = Pico Produtivo
               ÷ (Aderência / 100)
               ÷ (1 - Absenteísmo / 100)
               ÷ (1 - Encolhimento / 100)
               × (7/6)

= {peak_productive} 
  ÷ {ader/100:.2f}
  ÷ {1 - absn/100:.2f}
  ÷ {1 - enc/100:.2f}
  × 1.167

= {hc_final} agentes
        """, language="text")

        st.success(f"📌 Headcount final necessário: **{hc_final} agentes**")

        # ----------------------------------------------------------
        # Detalhe dos turnos
        # ----------------------------------------------------------

        st.subheader("📋 Amostra dos turnos gerados")
        st.dataframe(st.session_state["all_allocated_shifts_df"].head(50))



# Seção 7: Download de Relatórios
elif selected_tab == "7. Download de Relatórios":
    st.header("Download de Relatórios")

    if st.session_state["forecast_df"].empty:
        st.warning("⚠️ Gere a previsão primeiro.")
    else:
        st.markdown("Baixe todos os relatórios consolidados em um único arquivo Excel.")

        if st.button("📥 Gerar Arquivo Excel"):
            with st.spinner("Gerando arquivo... Aguarde."):
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                    st.session_state["forecast_df"].to_excel(writer, sheet_name='Previsão', index=False)

                    if not st.session_state["monthly_schedule_summary"].empty:
                        st.session_state["monthly_schedule_summary"].to_excel(writer, sheet_name='Resumo Escala', index=False)
                        st.session_state["all_allocated_shifts_df"].to_excel(writer, sheet_name='Turnos Detalhados', index=False)

                    st.session_state["pattern_df"].to_excel(writer, sheet_name='Padrões', index=False)
                    st.session_state["df_volume_hourly"].to_excel(writer, sheet_name='Volume Horário', index=False)

                output.seek(0)

                st.download_button(
                    label="📥 Baixar Relatório Completo (Excel)",
                    data=output,
                    file_name=f"relatorio_wfm_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

                st.success("✅ Arquivo gerado com sucesso!")

# Seção 8: Métricas Avançadas
elif selected_tab == "8. Métricas Avançadas":
    st.header("📊 Métricas Avançadas de Contact Center")

    if st.session_state["forecast_df"].empty:
        st.warning("⚠️ Gere a previsão primeiro.")
    else:
        st.subheader("Análise Detalhada por Hora")

        advanced_metrics_list = []

        with st.spinner("Calculando métricas avançadas..."):
            for _, row in st.session_state["forecast_df"].head(100).iterrows():
                metrics = erlang_advanced.calculate_advanced_metrics(
                    volume_chamadas_por_hora=row['volume_previsto'],
                    tma_segundos=st.session_state["tma_minutos"] * 60,
                    ns_target_percentual=st.session_state["nivel_servico"],
                    tempo_meta_segundos=int(st.session_state["tempo_meta_ns_min"] * 60)
                )

                advanced_metrics_list.append({
                    'Data/Hora': row['data_hora'],
                    'Agentes': metrics['agents'],
                    'Ocupação': f"{metrics['occupancy']:.1%}",
                    'NS Alcançado': f"{metrics['service_level']:.1%}",
                    'ASA (seg)': f"{metrics['asa']:.1f}",
                    'Prob. Espera': f"{metrics['probability_waiting']:.1%}",
                    'Fila Média': f"{metrics['avg_queue_length']:.2f}",
                    'Taxa Abandono': f"{metrics['abandonment_rate']:.1%}"
                })

        metrics_df = pd.DataFrame(advanced_metrics_list)
        st.dataframe(metrics_df)

        st.subheader("ASA (Average Speed of Answer) ao Longo do Tempo")
        fig_asa = px.line(
            metrics_df, 
            x='Data/Hora', 
            y='ASA (seg)', 
            title='Tempo Médio de Espera'
        )
        st.plotly_chart(fig_asa, use_container_width=True)

# Seção 9: Análise de Cenários
elif selected_tab == "9. Análise de Cenários":
    st.header("🎯 Análise de Sensibilidade e Cenários")

    if st.session_state["df_volume_hourly"].empty:
        st.warning("⚠️ Carregue os dados primeiro.")
    else:
        variance = st.slider("Variância de Volume (%)", 5, 30, 15, 5) / 100

        if st.button("🚀 Gerar Análise de Cenários"):
            with st.spinner("Gerando cenários..."):
                tempo_meta_ns_seg = int(st.session_state["tempo_meta_ns_min"] * 60)

                scenarios = forecaster_advanced.generate_forecast_with_scenarios(
                    start_date=st.session_state["target_month_start"],
                    num_days=st.session_state["num_days_forecast"],
                    pattern_df=st.session_state["pattern_df"].copy(),
                    erlang_calculator=erlang_calculator,
                    tma_segundos=st.session_state["tma_minutos"] * 60,
                    nivel_servico=st.session_state["nivel_servico"],
                    tempo_meta_ns_seg=tempo_meta_ns_seg,
                    aderencia=st.session_state["aderencia"],
                    absenteismo=st.session_state["absenteismo"],
                    encolhimento=st.session_state["encolhimento"],
                    concurrency=st.session_state["concurrency"],
                    avg_daily_volume_per_weekday=st.session_state["avg_daily_volume_per_weekday"].copy(),
                    avg_daily_holiday_volume=st.session_state["avg_daily_holiday_volume"],
                    volume_variance=variance
                )

                st.session_state["scenarios"] = scenarios

                sensitivity = scenarios.get('sensitivity_analysis', {})

                if sensitivity:
                    col1, col2, col3 = st.columns(3)
                    col1.metric("Cenário Otimista", f"{sensitivity.get('optimistic_total_agents', 0)} agentes",
                               f"{sensitivity.get('variance_optimistic_pct', 0):.1f}%")
                    col2.metric("Cenário Base", f"{sensitivity.get('base_total_agents', 0)} agentes")
                    col3.metric("Cenário Pessimista", f"{sensitivity.get('pessimistic_total_agents', 0)} agentes",
                               f"+{sensitivity.get('variance_pessimistic_pct', 0):.1f}%")

                    st.info(f"📊 Faixa de variação: {sensitivity.get('range', 0)} agentes ({sensitivity.get('range_pct', 0):.1f}%)")

# Seção 10: Performance
elif selected_tab == "10. Performance":
    st.header("⚡ Estatísticas de Performance")

    stats = performance_optimizer.get_cache_stats()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Cache Hits", stats['hits'])
    col2.metric("Cache Misses", stats['misses'])
    col3.metric("Taxa de Acerto", stats['hit_rate'])
    col4.metric("Tamanho do Cache", stats['cache_size'])

    if st.button("🗑️ Limpar Cache"):
        performance_optimizer.clear_cache()
        st.success("Cache limpo!")
