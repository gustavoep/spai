import streamlit as st
import pandas as pd
import plotly.express as px
import unicodedata
import html
import math
import os
import re
from datetime import datetime
from urllib.parse import quote
from zoneinfo import ZoneInfo

# ====================================================
# CONFIGURAÇÃO INICIAL DA PÁGINA
# ====================================================
st.set_page_config(
    page_title="Observatório SPAI & CCDs/FAPESP",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

FUSO_BRASILIA = ZoneInfo("America/Sao_Paulo")

# ====================================================
# ESTILOS CSS CUSTOMIZADOS
# ====================================================
st.markdown("""
<style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        border: 1px solid #e2e8f0;
        border-left: 4px solid #005f73;
        border-radius: 10px;
        padding: 14px 18px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .metric-val {
        font-size: 26px;
        font-weight: 800;
        color: #0f172a;
        line-height: 1.15;
    }
    .metric-lbl {
        font-size: 12.5px;
        font-weight: 600;
        color: #475569;
        margin-top: 4px;
    }
    .concept-card {
        background-color: #f0f9ff;
        border: 1px solid #bae6fd;
        border-left: 5px solid #0284c7;
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 16px;
    }
    .concept-title {
        font-size: 14.5px;
        font-weight: 800;
        color: #0369a1;
        margin-bottom: 4px;
    }
    .concept-text {
        font-size: 13.5px;
        color: #1e293b;
        line-height: 1.5;
    }
    .drawer-panel {
        background-color: #ffffff;
        border: 1px solid #cbd5e1;
        border-radius: 12px;
        padding: 16px 18px;
        box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06);
    }
    .drawer-badge-row {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-bottom: 10px;
    }
    .drawer-badge-dark {
        background-color: #0f172a;
        color: #ffffff;
        font-size: 11px;
        font-weight: 700;
        padding: 3px 8px;
        border-radius: 6px;
    }
    .drawer-badge-fapesp {
        background-color: #e0f2fe;
        color: #0369a1;
        border: 1px solid #bae6fd;
        font-size: 11px;
        font-weight: 700;
        padding: 3px 8px;
        border-radius: 6px;
    }
    .drawer-badge {
        background-color: #f1f5f9;
        color: #334155;
        border: 1px solid #cbd5e1;
        font-size: 11px;
        font-weight: 700;
        padding: 3px 8px;
        border-radius: 6px;
    }
    .drawer-title {
        font-size: 16px;
        font-weight: 800;
        color: #0f172a;
        line-height: 1.35;
        margin-bottom: 12px;
    }
    .drawer-section-lbl {
        font-size: 11.5px;
        font-weight: 800;
        color: #475569;
        text-transform: uppercase;
        letter-spacing: 0.4px;
        margin-top: 10px;
        margin-bottom: 4px;
    }
    .drawer-resolucao-box {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 10px 12px;
    }
    .drawer-resolucao-txt {
        font-size: 13.5px;
        font-weight: 700;
        color: #0f172a;
    }
    .drawer-subvalue {
        font-size: 12.5px;
        color: #475569;
        margin-top: 3px;
    }
    .drawer-value {
        font-size: 13px;
        color: #1e293b;
        line-height: 1.45;
    }
    .drawer-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-top: 14px;
    }
    .drawer-btn-secondary {
        display: inline-block;
        background-color: #005f73;
        color: #ffffff !important;
        font-size: 12.5px;
        font-weight: 700;
        text-decoration: none;
        padding: 8px 14px;
        border-radius: 8px;
    }
    .drawer-btn-secondary:hover {
        background-color: #0a9396;
    }
    .verbete-card {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-left: 4px solid #005f73;
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 12px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
    }
    .verbete-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 10px;
        margin-bottom: 6px;
    }
    .verbete-title {
        font-size: 15px;
        font-weight: 800;
        color: #0f172a;
    }
    .verbete-badge-letra {
        background-color: #e0f2fe;
        color: #0369a1;
        font-size: 11px;
        font-weight: 700;
        padding: 3px 9px;
        border-radius: 999px;
        white-space: nowrap;
    }
    .verbete-definicao {
        font-size: 13.5px;
        color: #334155;
        line-height: 1.5;
        margin-bottom: 8px;
    }
    .verbete-referencia {
        font-size: 12px;
        color: #64748b;
        border-top: 1px solid #f1f5f9;
        padding-top: 6px;
    }
    .placa-construcao-wrap {
        display: flex;
        align-items: center;
        gap: 16px;
        background-color: #fffbeb;
        border: 1px solid #fde68a;
        border-left: 5px solid #f59e0b;
        border-radius: 10px;
        padding: 12px 16px;
        margin-bottom: 16px;
    }
    .placa-construcao-sinal {
        background-color: #f59e0b;
        color: #ffffff;
        border-radius: 8px;
        padding: 6px 10px;
        text-align: center;
        min-width: 96px;
    }
    .placa-construcao-sinal-top {
        font-size: 9.5px;
        font-weight: 800;
        letter-spacing: 0.6px;
    }
    .placa-construcao-sinal-bot {
        font-size: 11px;
        font-weight: 900;
        line-height: 1.15;
    }
    .placa-construcao-texto-titulo {
        font-size: 14px;
        font-weight: 800;
        color: #92400e;
    }
    .placa-construcao-texto-desc {
        font-size: 12.8px;
        color: #78350f;
        margin-top: 2px;
    }
</style>
""", unsafe_allow_html=True)

# ====================================================
# FUNÇÕES UTILITÁRIAS
# ====================================================
def normalizar_texto(texto: str) -> str:
    if not texto:
        return ""
    s = unicodedata.normalize("NFD", str(texto))
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", s.lower()).strip()

def _normalizar_chave_fapesp(titulo: str) -> str:
    return re.sub(r"[^a-z0-9]", "", normalizar_texto(titulo))

def aplicar_dispersao_sobreposicao(df: pd.DataFrame, raio_graus: float = 0.0014) -> pd.DataFrame:
    if df.empty or "Lat" not in df.columns or "Lon" not in df.columns:
        return df
    df_out = df.copy()
    contagem_coords = {}
    for idx, row in df_out.iterrows():
        lat, lon = row["Lat"], row["Lon"]
        if pd.isna(lat) or pd.isna(lon):
            continue
        chave = (round(float(lat), 5), round(float(lon), 5))
        n = contagem_coords.get(chave, 0)
        if n > 0:
            angulo = (2 * math.pi * n) / 8.0
            fator = 1.0 + (n // 8) * 0.5
            df_out.at[idx, "Lat"] = float(lat) + raio_graus * fator * math.sin(angulo)
            df_out.at[idx, "Lon"] = float(lon) + raio_graus * fator * math.cos(angulo)
        contagem_coords[chave] = n + 1
    return df_out

def calcular_enquadramento_mapa(df: pd.DataFrame, filtro_regional_ativo: bool = False):
    if df.empty:
        return {"lat": -22.25, "lon": -48.65}, 6.2
    lat_min, lat_max = df["Lat"].min(), df["Lat"].max()
    lon_min, lon_max = df["Lon"].min(), df["Lon"].max()
    centro = {"lat": float((lat_min + lat_max) / 2), "lon": float((lon_min + lon_max) / 2)}
    span = max(lat_max - lat_min, lon_max - lon_min)
    if span < 0.05:
        zoom = 12.5 if filtro_regional_ativo else 11.0
    elif span < 0.3:
        zoom = 10.2
    elif span < 1.2:
        zoom = 8.4
    elif span < 3.0:
        zoom = 7.1
    else:
        zoom = 6.2
    return centro, zoom

# ====================================================
# BASE DE DADOS E EXTRAÇÃO DOS CCDs / FAPESP (115 CCDs)
# ====================================================
CATEGORIAS_OFICIAIS_CCD = [
    "Agropecuária",
    "Cidades sustentáveis",
    "Educação",
    "Gestão pública",
    "Inclusão",
    "Indústria 4.0",
    "Meio ambiente",
    "Saúde",
    "Segurança alimentar",
    "Segurança pública",
    "Transição energética",
]

CCDS_POR_CATEGORIA_FAPESP = {
    "Agropecuária": [
        "Adapta - Centro de Ciência para o Desenvolvimento de Tecnologias para Seleção Genética da Adaptabilidade e Sustentabilidade de Bovinos de Corte",
        "BIOTA Síntese - Núcleo de Análise e Síntese de Soluções Baseadas na Natureza",
        "Cacau 360° - Soluções inovadoras para o desenvolvimento sustentável da cadeia produtiva do cacau em São Paulo",
        "Centro Avançado de Pesquisa Smart B100 (CCD-SB100)",
        "Centro de Ciência para o Desenvolvimento da Aquicultura Integrada para a Produção de Alimentos (AQUAINTEGRA)",
        "Centro de Ciência para o Desenvolvimento e Inovação Agropecuária Integrado à Saúde Única",
        "Centro de Ciência para o Desenvolvimento em Agricultura Digital (CCD-AD/SemeAr)",
        "Centro de Inovação para a Preservação da Biodiversidade Agrícola e Produção Sustentável",
        "Centro de Inovação para Aumento da Resiliência Agrícola Frente aos Estresses do Clima",
        "Centro de Manejo Sustentável de pragas, doenças e plantas daninhas",
        "Centro de P&D em Sanidade Animal",
        "Centro de Pesquisa de lignina grafitizada para transformação de solos agrícolas e ambientais - C-Liga",
        "Estratégias biotecnológicas e genômicas para qualidade, produtividade e manejo sustentável de citros, café e cana-de-açúcar no Estado de São Paulo (CROP)",
        "Materiais de Mineração para o Aumento da Resiliência de Solos Arenosos aos Impactos das Mudanças Climáticas",
        "Pecuária de Corte em Regiões Tropicais (NeuTroPec)",
    ],
    "Cidades sustentáveis": [
        "Acomodação Sustentável do Crescimento Urbano das Cidades Paulistas",
        "CCD - Comunicação Pública e Transformação Digital: Inteligência Artificial, TV 3.0 e Inovação Cidadã para Comunicação de Interesse Público",
        "CCD Sustentabilidade e Inovação em Infraestrutura Rodoviária - Reciclagem de Pavimentos como Pilar da Descarbonização",
        "CCD-CITSmart: Integração entre Ambientes Promotores de Inovação e Ecossistemas Locais de Inovação",
        "Centro de Ciência para o Desenvolvimento (CCD) - Cidades Resilientes a Inundações",
        "Centro de Ciência para o Desenvolvimento de Habitação de Interesse Social do Estado de São Paulo (CCD HIS SP)",
        "Centro de Ciência para o Desenvolvimento de Sistemas Hidroviários Interiores (HIDROSIS)",
        "Centro de Ciência para o Desenvolvimento de Soluções para os Resíduos Pós-Consumo: Embalagens e Produtos (CCD Circula)",
        "Centro de Ciência para o Desenvolvimento Hidrovias Urbanas",
        "Centro de Estudos sobre o Urbanismo para o Conhecimento e a Inovação (CEUCI)",
        "Centro de Inovação em Resiliência Urbana e Energética (CIRUE)",
        "Centro de Pesquisa em Resiliência Urbana e Sustentabilidade",
        "Centro Paulista de Inovação em Serviços de Iluminação Pública (CePISIP)",
        "Centro Paulista de Integração de Dados para Monitoramento de Eventos Extremos (CePEX)",
        "FGV Cidades: Centro de Inovação em Políticas Públicas Urbanas",
        "Saneamento e Resiliência Climática (SANEACLIMA)",
    ],
    "Educação": [
        "CEELDIA-SP - Centro de Ciência para o Desenvolvimento de um Ecossistema Educacional e Laboral Digital, Inclusivo e Acessível no Estado de São Paulo",
        "Centro de Ciência para o Desenvolvimento da Educação Básica: Aprendizagem e Convivência Escolar",
        "Centro de Ciência para o Desenvolvimento das Indústrias Culturais e Criativas (CCDICCs)",
        "Centro de Ciência para o Desenvolvimento de Inteligência Artificial na Educação Básica (CCD-IAEdu)",
        "Centro de Ciência para o Desenvolvimento em Inteligência Artificial Generativa Aplicada ao Processo de Avaliação no Ensino Superior",
        "Centro de Ciência para o Desenvolvimento: Inteligência Artificial para Matemática e Aprendizagem Inovadora (CCD IAMAI)",
        "Centro de Estudos em Implementação de Políticas Educacionais",
        "Centro de Inclusão e Acessibilidade por meio da Tecnologia (CIATec)",
        "Centro de Pesquisa e Orientação sobre Deficiência Visual (CPODV)",
        "Centro de Tecnologia Assistiva e Inclusão Escolar (CTAIE)",
        "Desenvolvimento de Tecnologia Assistiva para a Educação Bilíngue de Surdos (CCD-TAEBS)",
    ],
    "Gestão pública": [
        "BIOTA Síntese - Núcleo de Análise e Síntese de Soluções Baseadas na Natureza",
        "Centro de Ciência de Dados para Estatísticas Públicas (CCDEP)",
        "Centro de Ciência e Desenvolvimento: Procuradoria, Inovação e Tecnologia - São Paulo (PROINTE-SP)",
        "Centro de Ciência para o Desenvolvimento da Gestão Intergovernamental e Educação Pública (CCD-GIEP)",
        "Centro de Ciência para o Desenvolvimento de Soluções para os Resíduos Pós-Consumo: Embalagens e Produtos (CCD Circula)",
        "Centro de Ciência para o Desenvolvimento em Saúde Hidrossanitária e Qualidade de Vida (CCD - SHQV)",
        "Centro de Estudos sobre o Urbanismo para o Conhecimento e a Inovação (CEUCI)",
        "Centro de Evidências e Governança para Políticas Públicas de Inovação (CEPoPI) / Arquiteturas de Evidências e Governança de Políticas de Inovação Interfederativa em Regiões Metropolitanas",
        "Centro de Excelência em IA SP GOV (IA4GOV)",
        "Centro de IA e Gestão Pública (CIA-GP)",
        "Centro de Inovação e Soluções para Transição Energética em Municípios (CISTEM)",
        "Centro de Inteligência Analítica em NF-e: Auditoria e Compliance Fiscal",
        "Centro de Pesquisa Aplicada em Sustentabilidade Hídrica e Gestão de Recursos Ambientais (CEHIGERA)",
        "Centro de Pesquisas em Direito e Avaliação de Tecnologias em Saúde (DATS)",
        "Centro Multidisciplinar de Estratégia, Pesquisa e Inovação da Procuradoria Geral do Estado de São Paulo (CeMEPI-PGE)",
        "Centro Paulista de Estudos da Transição Energética (CPTEn)",
        "Centros de Ciência para o Desenvolvimento Cenas Abertas de Uso de Drogas",
        "Conectando Dados, Transformando São Carlos (IntegraSanca)",
        "CONVERGE - Centro de Ciência para o Desenvolvimento de Soluções Digitais Colaborativas de Convergência de Documentos e Ações Culturais-Criativas Dedicadas ao Patrimônio Histórico e Cultural do Estado de São Paulo",
        "FGV Cidades: Centro de Inovação em Políticas Públicas Urbanas",
        "Orientações da PGE-SP e sua Aplicação pela Gestão Pública Paulista",
        "Projeto CID-SP EMERGÊNCIAS: Centro de Inteligência de Dados em Saúde Pública",
        "Restauração de vegetação nativa na Mata Atlântica pela combinação estratégica de medidas obrigatórias e compromissos voluntários (CCD-EMA)",
        "Saneamento e Resiliência Climática (SANEACLIMA)",
    ],
    "Inclusão": [
        "Centro de Ciência para o Desenvolvimento - Tecnologia Assistiva e Acessibilidade em Libras (CCD-TAAL)",
        "Centro de Ciência para o Desenvolvimento de Habitação de Interesse Social do Estado de São Paulo (CCD HIS SP)",
        "Centro de Inclusão e Acessibilidade por meio da Tecnologia (CIATec)",
        "Centro de Pesquisa e Inovação em Equidade, Educação Física Inclusiva e Esporte Paralímpico",
        "Centro de Pesquisa e Orientação sobre Deficiência Visual (CPODV)",
        "Centro de Tecnologia Assistiva e Inclusão Escolar (CTAIE)",
        "Centro de Tecnologias Assistivas para as Atividades da Vida Diária (Tecvida)",
        "Centro Multidisciplinar para o Desenvolvimento de Tecnologia Assistiva (CMDTA)",
        "Centro Multiprofissional de Estudos Paralímpico e Paradesportivo (CMEPP)",
        "Desenvolvimento de Tecnologia Assistiva para a Educação Bilíngue de Surdos (CCD-TAEBS)",
        "FGV Cidades: Centro de Inovação em Políticas Públicas Urbanas",
        "Inclusão Produtiva da Pessoa com Deficiência: CCDIP-PcD",
    ],
    "Indústria 4.0": [
        "Núcleo de Pesquisa em Manufatura Aditiva de Metais (MAM)",
    ],
    "Meio ambiente": [
        "BIOTA Síntese - Núcleo de Análise e Síntese de Soluções Baseadas na Natureza",
        "CCD Sustentabilidade e Inovação em Infraestrutura Rodoviária - Reciclagem de Pavimentos como Pilar da Descarbonização",
        "Centro de Ciência para o Desenvolvimento (CCD) - Cidades Resilientes a Inundações",
        "Centro de Ciência para o Desenvolvimento Carbono Neutro",
        "Centro de Ciência para o Desenvolvimento da Aquicultura Integrada para a Produção de Alimentos (AQUAINTEGRA)",
        "Centro de Ciência para o Desenvolvimento de Sistemas Hidroviários Interiores (HIDROSIS)",
        "Centro de Ciência para o Desenvolvimento de Soluções para os Resíduos Pós-Consumo: Embalagens e Produtos (CCD Circula)",
        "Centro de Ciência para o Desenvolvimento Hidrovias Urbanas",
        "Centro de Ciência para o Desenvolvimento: Cetras Universitário - CEMPAS (Centro de Medicina e Pesquisa em Animais Selvagens)",
        "Centro de Estudos e Proteção das Abelhas (CEPA)",
        "Centro de Inovação para Aumento da Resiliência Agrícola Frente aos Estresses do Clima",
        "Centro de Pesquisa Aplicada em Sustentabilidade Hídrica e Gestão de Recursos Ambientais (CEHIGERA)",
        "Centro de Pesquisa de lignina grafitizada para transformação de solos agrícolas e ambientais - C-Liga",
        "Centro de Pesquisa em Resiliência Urbana e Sustentabilidade",
        "Centro para Segurança Hídrica e Alimentar em Zonas Críticas",
        "Centro Paulista de Estudos em Biogás e Bioprodutos (CP2B)",
        "Centro Paulista de Integração de Dados para Monitoramento de Eventos Extremos (CePEX)",
        "Integração Inteligente e Sistêmica de Dados para o Monitoramento e Avaliação de Políticas Públicas de Descarbonização no Setor de Transporte Rodoviário - CPT-MOBi: Centro Paulista de Inteligência Estratégica para a Descarbonização do Transporte Rodov",
        "Restauração de vegetação nativa na Mata Atlântica pela combinação estratégica de medidas obrigatórias e compromissos voluntários (CCD-EMA)",
    ],
    "Saúde": [
        "BioForti na Saúde (BFS)",
        "BIOTA Síntese - Núcleo de Análise e Síntese de Soluções Baseadas na Natureza",
        "CCD - Sustenta Saúde - Centro de Ciência para o Desenvolvimento de Estratégias de Modernização Tecnológica e Eficiência em Infraestrutura Médica Hospitalar no Estado de São Paulo",
        "Centro Avançado para o Desenvolvimento de Pesquisas Clínicas ARO-HCFMUSP",
        "Centro de Ciência e Inovação dos Cuidados em Fonoaudiologia Aplicados ao SUS (CCIF-SUS)",
        "Centro de Ciência para o Desenvolvimento de Modelos Inteligentes no SUS para o Tratamento de Pessoas com Demência (CCD-MIDEM)",
        "Centro de Ciência para o Desenvolvimento em Saúde Hidrossanitária e Qualidade de Vida (CCD - SHQV)",
        "Centro de Ciência para o Desenvolvimento em Xenotransplante",
        "Centro de Ciência para o Desenvolvimento: Observatório de Políticas para o Álcool",
        "Centro de Ciência Translacional e Desenvolvimento de Biofármacos",
        "Centro de Ciência, Tecnologia e Desenvolvimento para inovação em Medicina e Saúde: In.lab.iNovaHC FMUSP",
        "Centro de Doenças Tromboembólicas (CDT)",
        "Centro de Inovação em Funcionalidade e Tecnologia Robótica (CIFT)",
        "Centro de Pesquisa e Desenvolvimento em Imunobiológicos (CeRDI)",
        "Centro de Pesquisa, Diagnóstico e Vigilância Integrada de Doenças Infecciosas - SP (CPDVI-SP)",
        "Centro de Produção e Imunobiológicos - Vacina da Raiva (CePI - Raiva)",
        "Centro de Robótica para Inclusão, Autonomia e Reabilitação (CRIAR)",
        "Centro de Tecnologia em Arbovírus - CeTA",
        "Centro para Ciência do Desenvolvimento (CCD): Gênero, Mulheres, Vulnerabilidade e Uso de Substâncias Psicoativas",
        "Centro para Observatório e Pesquisa em Inteligência Hospitalar (CORE-HI)",
        "Centro para Vigilância Viral e Avaliação Sorológica (CeVIVAS)",
        "Centros de Ciência para o Desenvolvimento Cenas Abertas de Uso de Drogas",
        "CF-MED: Validação Clínica de Biossensores Point-of-Care para Detecção de Resistência Antimicrobiana: Estudo de Impacto no SUS",
        "Controle do Câncer no Estado de São Paulo (ConeCta-SP)",
        "Grupo para Desenvolvimento Avançado - Vacina de Zika (GDA-Zika)",
        "INTEGRA-CD - Centro de Inovação e Integração do Cuidado em Câncer Digestivo",
        "Núcleo de Terapia Avançada (Nutera)",
        "Observatório Regional de Saúde em doenças de evolução avançada e cuidados paliativos",
        "Plataforma de Inovação Tecnológica para Emergências em Saúde (PITES)",
        "Programa multicêntrico utilizando radioligantes de PSMA para o diagnóstico e terapia de pacientes com câncer de próstata",
        "Projeto CID-SP EMERGÊNCIAS: Centro de Inteligência de Dados em Saúde Pública",
        "Saúde mental de adolescentes e jovens estudantes de música: Um estudo misto no Guri e Escola de Música do Estado de São Paulo/Emesp - Tom Jobim",
    ],
    "Segurança alimentar": [
        "BioForti na Saúde (BFS)",
        "Centro de Agricultura Tropical Sustentável: Ciência, Biodiversidade e Inovação para a Agricultura Sustentável, Integrando as Dimensões Social, Ambiental e Econômica para a Segurança Alimentar e o Fortalecimento das Cadeias Produtivas",
        "Centro de Ciência para o Desenvolvimento em Sanidade na Piscicultura",
        "Centro para Segurança Hídrica e Alimentar em Zonas Críticas",
        "Núcleo de Pesquisa Pescado para Saúde",
        "Plataforma Biotecnológica Integrada de Ingredientes Saudáveis (PBIS)",
        "PROCARNE 60 + Centro Integrado de Ciência, Tecnologia e Inovação em Produtos Cárneos para Longevidade Saudável",
    ],
    "Segurança pública": [
        "Centro de Estudos em Analytics e Inteligência Territorial para Políticas de Segurança - FGV Analytics 2",
        "Centro de Estudos em Analytics e Políticas de Segurança - FGV Analytics",
        "Centro de Pesquisa e Desenvolvimento sobre Conhecimento ao Vivo",
    ],
    "Transição energética": [
        "Centro de Ciência para o Desenvolvimento Carbono Neutro",
        "Centro de Ciência para o Desenvolvimento de Sistemas Hidroviários Interiores (HIDROSIS)",
        "Centro de Ciência para o Desenvolvimento de Tecnologias para Captura e Armazenamento de CO2 da Indústria Sucroenergética",
        "Centro de Ciência para o Desenvolvimento do Etanol - CCD Etanol",
        "Centro de Ciências para o Desenvolvimento em Energias Renováveis e Combustíveis do Futuro (CCD-ERCF)",
        "Centro de Inovação e Soluções para Transição Energética em Municípios (CISTEM)",
        "Centro de Inovação em Resiliência Urbana e Energética (CIRUE)",
        "Centro Paulista de Estudos da Transição Energética (CPTEn)",
        "Centro Paulista de Estudos em Biogás e Bioprodutos (CP2B)",
        "Centro Paulista de Inovação em Serviços de Iluminação Pública (CePISIP)",
        "Centro Paulista de Planejamento Energético Integrado - CPPLEI",
        "Laboratório de Programas e Projetos Integrados para a Governança Energética Municipal: LAPPI-GOVE",
        "Saneamento e Resiliência Climática (SANEACLIMA)",
    ],
}

REGRAS_SEDE_CCD_TITULO = [
    (["adapta", "neutropec", "bovinos de corte", "pecuaria de corte", "zootecnia"], {
        "instituicao_sede": "Instituto de Zootecnia (IZ / SAA-SP)",
        "parceiros": "Secretaria de Agricultura e Abastecimento do Estado de São Paulo (SAA-SP)",
        "municipio": "Nova Odessa",
        "endereco": "Rua Heitor Penteado, 56 - Centro, Nova Odessa - SP",
    }),
    (["biota sintese"], {
        "instituicao_sede": "Instituto de Biociências da Universidade de São Paulo (IB/USP)",
        "parceiros": "Secretaria de Meio Ambiente, Infraestrutura e Logística (SEMIL) e Secretaria de Estado da Saúde (SES-SP)",
        "municipio": "São Paulo",
        "endereco": "Rua do Matão, Trav. 14, 321 - Cidade Universitária, São Paulo - SP",
    }),
    (["cacau 360"], {
        "instituicao_sede": "Núcleo Interdisciplinar de Planejamento Energético da UNICAMP (NIPE/UNICAMP)",
        "parceiros": "Secretaria de Agricultura e Abastecimento (SAA-SP) e SEMIL",
        "municipio": "Campinas",
        "endereco": "Cidade Universitária Zeferino Vaz - Barão Geraldo, Campinas - SP",
    }),
    (["smart b100", "ccd-sb100", "resiliencia agricola", "estresses do clima", "agricultura tropical"], {
        "instituicao_sede": "Instituto Agronômico de Campinas (IAC / SAA-SP)",
        "parceiros": "Secretaria de Agricultura e Abastecimento do Estado de São Paulo (SAA-SP)",
        "municipio": "Campinas",
        "endereco": "Av. Barão de Itapura, 1481 - Guanabara, Campinas - SP",
    }),
    (["aquaintegra", "pescado para saude", "piscicultura"], {
        "instituicao_sede": "Instituto de Pesca (IP / SAA-SP)",
        "parceiros": "Secretaria de Agricultura e Abastecimento (SAA-SP) e SES-SP",
        "municipio": "Santos",
        "endereco": "Av. Bartolomeu de Gusmão, 192 - Ponta da Praia, Santos - SP",
    }),
    (["sanidade animal", "agropecuaria integrado a saude unica", "manejo sustentavel de pragas", "biodiversidade agricola"], {
        "instituicao_sede": "Instituto Biológico (IB / SAA-SP)",
        "parceiros": "Secretaria de Agricultura e Abastecimento (SAA-SP) e SES-SP",
        "municipio": "São Paulo",
        "endereco": "Av. Conselheiro Rodrigues Alves, 1252 - Vila Mariana, São Paulo - SP",
    }),
    (["semear", "agricultura digital"], {
        "instituicao_sede": "Embrapa Agricultura Digital",
        "parceiros": "Secretaria de Agricultura e Abastecimento do Estado de São Paulo (SAA-SP)",
        "municipio": "Campinas",
        "endereco": "Av. Dr. André Tosello, 209 - Cidade Universitária, Campinas - SP",
    }),
    (["lignina", "c-liga", "solos arenosos", "crop", "citros, cafe e cana"], {
        "instituicao_sede": "Escola Superior de Agricultura Luiz de Queiroz (ESALQ/USP)",
        "parceiros": "Secretaria de Agricultura e Abastecimento do Estado de São Paulo (SAA-SP)",
        "municipio": "Piracicaba",
        "endereco": "Av. Pádua Dias, 11 - Agronomia, Piracicaba - SP",
    }),
    (["circula", "residuos pos-consumo", "ingredientes saudaveis", "pbis", "procarne"], {
        "instituicao_sede": "Instituto de Tecnologia de Alimentos (ITAL / SAA-SP)",
        "parceiros": "Secretaria de Agricultura e Abastecimento (SAA-SP) e SEMIL",
        "municipio": "Campinas",
        "endereco": "Av. Brasil, 2880 - Jardim Chapadão, Campinas - SP",
    }),
    (["fgv", "analytics"], {
        "instituicao_sede": "Fundação Getulio Vargas (FGV EAESP / FGV EESP)",
        "parceiros": "Secretaria da Segurança Pública (SSP-SP) e Secretarias Estaduais/Municipais",
        "municipio": "São Paulo",
        "endereco": "Av. 9 de Julho, 2029 - Bela Vista, São Paulo - SP",
    }),
    (["citsmart", "integrasanca", "sao carlos", "manufatura aditiva", "mam"], {
        "instituicao_sede": "Universidade Federal de São Carlos (UFSCar) / USP São Carlos",
        "parceiros": "Prefeitura Municipal de São Carlos e Secretaria de Ciência, Tecnologia e Inovação (SCTI-SP)",
        "municipio": "São Carlos",
        "endereco": "Rod. Washington Luís, km 235 - Monjolinho, São Carlos - SP",
    }),
    (["iaedu", "educacao basica"], {
        "instituicao_sede": "Instituto de Ciências Matemáticas e de Computação da USP (ICMC/USP)",
        "parceiros": "Secretaria da Educação do Estado de São Paulo (SEDUC-SP)",
        "municipio": "São Carlos",
        "endereco": "Av. Trabalhador São-carlense, 400 - Centro, São Carlos - SP",
    }),
    (["shqv", "hidrossanitaria"], {
        "instituicao_sede": "Instituto de Química de São Carlos da USP (IQSC/USP)",
        "parceiros": "Secretaria de Estado da Saúde (SES-SP) e PGE-SP",
        "municipio": "São Carlos",
        "endereco": "Av. Trabalhador São-carlense, 400 - Parque Arnold Schimidt, São Carlos - SP",
    }),
    (["iamai", "matematica e aprendizagem"], {
        "instituicao_sede": "Instituto de Matemática e Estatística da USP (IME/USP)",
        "parceiros": "PRODESP e Secretaria da Educação do Estado de São Paulo (SEDUC-SP)",
        "municipio": "São Paulo",
        "endereco": "Rua do Matão, 1010 - Cidade Universitária, São Paulo - SP",
    }),
    (["ciatec", "transtorno do espectro autista"], {
        "instituicao_sede": "Escola de Artes, Ciências e Humanidades da USP (EACH/USP)",
        "parceiros": "Secretaria da Educação (SEDUC-SP) e SEDPcD",
        "municipio": "São Paulo",
        "endereco": "Rua Arlindo Béttio, 1000 - Ermelino Matarazzo, São Paulo - SP",
    }),
    (["hidrovias urbanas", "his sp", "habitacao de interesse social"], {
        "instituicao_sede": "Faculdade de Arquitetura e Urbanismo da USP (FAU/USP)",
        "parceiros": "Secretaria de Desenvolvimento Urbano e Habitação (SDUH) e SEMIL",
        "municipio": "São Paulo",
        "endereco": "Rua do Lago, 876 - Cidade Universitária, São Paulo - SP",
    }),
    (["cenas abertas", "esporte paralimpico", "equidade, educacao fisica"], {
        "instituicao_sede": "Faculdade de Filosofia, Letras e Ciências Humanas da USP (FFLCH/USP)",
        "parceiros": "Secretaria de Estado da Saúde (SES-SP), SEDPcD e PGE-SP",
        "municipio": "São Paulo",
        "endereco": "Av. Prof. Luciano Gualberto, 403 - Cidade Universitária, São Paulo - SP",
    }),
    (["infraestrutura rodoviaria", "reciclagem de pavimentos", "captura e armazenamento de co2", "hidrosis", "sistemas hidroviarios", "cpt-mobi", "descarbonizacao do transporte", "cepisip", "iluminacao publica"], {
        "instituicao_sede": "Escola Politécnica da Universidade de São Paulo (POLI/USP)",
        "parceiros": "Secretaria de Meio Ambiente, Infraestrutura e Logística (SEMIL) e ARTESP",
        "municipio": "São Paulo",
        "endereco": "Av. Prof. Luciano Gualberto, Trav. 3, 380 - Cidade Universitária, São Paulo - SP",
    }),
    (["resiliencia urbana e sustentabilidade"], {
        "instituicao_sede": "Centro Cerâmico do Brasil (CCB)",
        "parceiros": "Secretaria de Meio Ambiente, Infraestrutura e Logística (SEMIL)",
        "municipio": "Santa Gertrudes",
        "endereco": "Rua Santa Gertrudes, 250 - Jardim Luciana, Santa Gertrudes - SP",
    }),
    (["hcfmusp", "inovahc", "aro-hcfmusp", "dats", "xenotransplante", "demencia", "ccd-midem", "sustenta saude"], {
        "instituicao_sede": "Faculdade de Medicina da USP / Hospital das Clínicas (FMUSP / HCFMUSP)",
        "parceiros": "Secretaria de Estado da Saúde de São Paulo (SES-SP)",
        "municipio": "São Paulo",
        "endereco": "Av. Dr. Arnaldo, 455 - Cerqueira César, São Paulo - SP",
    }),
    (["cerdi", "cepi - raiva", "vacina da raiva", "ceta", "arbovirus", "cevivas", "vigilancia viral", "gda-zika", "vacina de zika"], {
        "instituicao_sede": "Instituto Butantan",
        "parceiros": "Secretaria de Estado da Saúde de São Paulo (SES-SP)",
        "municipio": "São Paulo",
        "endereco": "Av. Vital Brasil, 1500 - Butantã, São Paulo - SP",
    }),
    (["cpdv-sp", "cpdvi-sp", "doencas infecciosas", "cf-med", "resistencia antimicrobiana"], {
        "instituicao_sede": "Instituto Adolfo Lutz (IAL / SES-SP)",
        "parceiros": "Secretaria de Estado da Saúde de São Paulo (SES-SP)",
        "municipio": "São Paulo",
        "endereco": "Av. Dr. Arnaldo, 355 - Cerqueira César, São Paulo - SP",
    }),
    (["nutera", "terapia avancada", "ccif-sus", "fonoaudiologia", "doencas tromboembolicas", "cdt", "integra-cd", "cancer digestivo", "radioligantes de psma"], {
        "instituicao_sede": "Faculdade de Medicina de Ribeirão Preto da USP (FMRP/USP)",
        "parceiros": "Secretaria de Estado da Saúde de São Paulo (SES-SP)",
        "municipio": "Ribeirão Preto",
        "endereco": "Av. Bandeirantes, 3900 - Monte Alegre, Ribeirão Preto - SP",
    }),
    (["biofarmacos", "cempas", "animais selvagens", "tecvida", "botucatu"], {
        "instituicao_sede": "Universidade Estadual Paulista (UNESP - Campus Botucatu)",
        "parceiros": "Secretaria de Estado da Saúde (SES-SP) e SEMIL",
        "municipio": "Botucatu",
        "endereco": "Av. Prof. Mário Rubens Guimarães Montenegro, s/n - Rubião Jr., Botucatu - SP",
    }),
    (["cepa", "abelhas", "rio claro", "cehigera"], {
        "instituicao_sede": "Universidade Estadual Paulista (UNESP - Campus Rio Claro)",
        "parceiros": "Secretaria de Meio Ambiente, Infraestrutura e Logística (SEMIL)",
        "municipio": "Rio Claro",
        "endereco": "Av. 24 A, 1515 - Bela Vista, Rio Claro - SP",
    }),
    (["ceuci", "cpten", "transicao energetica", "cp2b", "biogas", "cpplei", "planejamento energetico", "lappi-gove", "cistem", "cirue", "unicamp", "ccd etanol", "energias renovaveis"], {
        "instituicao_sede": "Universidade Estadual de Campinas (UNICAMP)",
        "parceiros": "Secretaria de Meio Ambiente, Infraestrutura e Logística (SEMIL) e SCTI-SP",
        "municipio": "Campinas",
        "endereco": "Cidade Universitária Zeferino Vaz - Barão Geraldo, Campinas - SP",
    }),
    (["ccdep", "estatisticas publicas"], {
        "instituicao_sede": "Fundação Sistema Estadual de Análise de Dados (SEADE) / USP",
        "parceiros": "Secretaria de Gestão e Governo Digital (SGGD) e PRODESP",
        "municipio": "São Paulo",
        "endereco": "Av. Prof. Lineu Prestes, 913 - Cidade Universitária, São Paulo - SP",
    }),
    (["prointe-sp", "cemepi-pge", "orientacoes da pge-sp", "procuradoria"], {
        "instituicao_sede": "Procuradoria Geral do Estado de São Paulo (PGE-SP)",
        "parceiros": "Procuradoria Geral do Estado de São Paulo (PGE-SP)",
        "municipio": "São Paulo",
        "endereco": "Rua Pamplona, 227 - Jardim Paulista, São Paulo - SP",
    }),
    (["ia4gov", "cia-gp", "auditoria e compliance fiscal", "nf-e"], {
        "instituicao_sede": "Companhia de Processamento de Dados do Estado de São Paulo (PRODESP) / SEFAZ-SP",
        "parceiros": "Secretaria de Gestão e Governo Digital (SGGD) e Secretaria da Fazenda (SEFAZ-SP)",
        "municipio": "Taboão da Serra",
        "endereco": "Rua Agueda Gonçalves, 240 - Jardim Pedro Gonçalves, Taboão da Serra - SP",
    }),
    (["cidades resilientes a inundacoes", "eventos extremos", "cepex", "saneaclima", "saneamento", "zonas criticas", "carbono neutro"], {
        "instituicao_sede": "Instituto de Pesquisas Tecnológicas (IPT)",
        "parceiros": "Secretaria de Meio Ambiente, Infraestrutura e Logística (SEMIL) e Defesa Civil SP",
        "municipio": "São Paulo",
        "endereco": "Av. Prof. Almeida Prado, 532 - Butantã, São Paulo - SP",
    }),
    (["ccd-ema", "mata atlantic", "restauracao de vegetacao"], {
        "instituicao_sede": "Instituto de Pesquisas Ambientais (IPA / SEMIL)",
        "parceiros": "Secretaria de Meio Ambiente, Infraestrutura e Logística (SEMIL)",
        "municipio": "São Paulo",
        "endereco": "Av. Miguel Estéfno, 3687 - Água Funda, São Paulo - SP",
    }),
    (["guri", "emesp", "tom jobim", "industrias culturais", "ccdiccs", "converge", "patrimonio historico"], {
        "instituicao_sede": "Universidade de São Paulo (USP) / Secretaria da Cultura, Economia e Indústria Criativas",
        "parceiros": "Secretaria da Cultura, Economia e Indústria Criativas do Estado de São Paulo",
        "municipio": "São Paulo",
        "endereco": "Rua da Reitoria, 374 - Cidade Universitária, São Paulo - SP",
    }),
    (["tecnologia assistiva", "libras", "ccd-taal", "ccd-taebs", "deficiencia visual", "cpodv", "ctaie", "cmdta", "cmepp", "ccdip-pcd", "ceeldia-sp", "criar", "cift"], {
        "instituicao_sede": "Universidade de São Paulo (USP) / UNESP",
        "parceiros": "Secretaria dos Direitos da Pessoa com Deficiência (SEDPcD) e SEDUC-SP",
        "municipio": "São Paulo",
        "endereco": "Av. Auro Soares de Moura Andrade, 564 - Barra Funda, São Paulo - SP",
    }),
]

def resolver_metadados_ccd(titulo: str, categorias_lista: list):
    t_norm = normalizar_texto(titulo)
    for palavras, info in REGRAS_SEDE_CCD_TITULO:
        if any(p in t_norm for p in palavras):
            return info.copy()
    cats_str = ", ".join(categorias_lista)
    return {
        "instituicao_sede": "Instituição Científica e Tecnológica Paulista (ICT-SP)",
        "parceiros": f"Órgãos Públicos do Estado de São Paulo ({cats_str})",
        "municipio": "São Paulo",
        "endereco": "Rua Pio XI, 1500 - Alto da Lapa, São Paulo - SP (Coordenação FAPESP)",
    }

@st.cache_data(ttl=86400, show_spinner=False)
def carregar_ccds_fapesp():
    agora_br = datetime.now(FUSO_BRASILIA).strftime("%d/%m/%Y às %H:%M")
    mapa_unicos = {}

    for categoria in CATEGORIAS_OFICIAIS_CCD:
        for titulo in CCDS_POR_CATEGORIA_FAPESP.get(categoria, []):
            titulo_limpo = titulo.strip()
            chave = _normalizar_chave_fapesp(titulo_limpo)
            if chave not in mapa_unicos:
                mapa_unicos[chave] = {
                    "titulo": titulo_limpo,
                    "categorias": [categoria],
                }
            else:
                if categoria not in mapa_unicos[chave]["categorias"]:
                    mapa_unicos[chave]["categorias"].append(categoria)

    linhas = []
    for idx, item in enumerate(mapa_unicos.values(), start=1):
        titulo = item["titulo"]
        cats = item["categorias"]
        meta = resolver_metadados_ccd(titulo, cats)
        linhas.append({
            "ID": idx,
            "Título": titulo,
            "Categorias_Lista": cats,
            "Categoria": " | ".join(cats),
            "Categoria_Principal": cats[0],
            "Instituição-Sede": meta["instituicao_sede"],
            "Município": meta["municipio"],
            "Endereço": meta["endereco"],
            "Parceiros Públicos": meta["parceiros"],
            "Processo": "Programa CCD / FAPESP",
            "Resumo": f"Centro de Ciência para o Desenvolvimento enquadrado em: {', '.join(cats)}. Sediado em {meta['instituicao_sede']}.",
        })

    return pd.DataFrame(linhas), agora_br, "Catálogo Oficial CCD/FAPESP"

# ====================================================
# DADOS DEMO / REFERÊNCIA SPAI & GLOSSÁRIO
# ====================================================
@st.cache_data(ttl=3600, show_spinner=False)
def carregar_ambientes_spai():
    dados = [
        {"Nome": "Parque Tecnológico de São José dos Campos (PIT)", "Modalidade": "Parque Tecnológico", "Município": "São José dos Campos", "Região": "Vale do Paraíba e Litoral Norte", "Status": "Credenciamento Definitivo", "Gestora": "Associação Parque Tecnológico São José dos Campos", "Lat": -23.1578, "Lon": -45.7924},
        {"Nome": "Parque Tecnológico de Sorocaba (PTS)", "Modalidade": "Parque Tecnológico", "Município": "Sorocaba", "Região": "Sorocaba", "Status": "Credenciamento Definitivo", "Gestora": "Empresa Municipal Parque Tecnológico de Sorocaba", "Lat": -23.4352, "Lon": -47.4344},
        {"Nome": "CIETEC - Centro de Inovação, Empreendedorismo e Tecnologia", "Modalidade": "Incubadora de Empresas", "Município": "São Paulo", "Região": "Metropolitana de São Paulo", "Status": "Credenciado", "Gestora": "Associação Centro de Inovação, Empreendedorismo e Tecnologia", "Lat": -23.5665, "Lon": -46.7376},
        {"Nome": "Supera Parque de Inovação e Tecnologia", "Modalidade": "Parque Tecnológico", "Município": "Ribeirão Preto", "Região": "Ribeirão Preto", "Status": "Credenciamento Definitivo", "Gestora": "Fundação Instituto Polo Avançado da Saúde (FIPASE)", "Lat": -21.1618, "Lon": -47.8582},
        {"Nome": "Parque Científico e Tecnológico da UNICAMP", "Modalidade": "Parque Tecnológico", "Município": "Campinas", "Região": "Campinas", "Status": "Credenciamento Definitivo", "Gestora": "Agência de Inovação Inova UNICAMP", "Lat": -22.8141, "Lon": -47.0604},
        {"Nome": "EsalqTec Incubadora Tecnológica", "Modalidade": "Incubadora de Empresas", "Município": "Piracicaba", "Região": "Campinas", "Status": "Credenciado", "Gestora": "Fundação de Estudos Agrários Luiz de Queiroz (FEALQ)", "Lat": -22.7089, "Lon": -47.6288},
        {"Nome": "Parque Tecnológico de Botucatu", "Modalidade": "Parque Tecnológico", "Município": "Botucatu", "Região": "Sorocaba", "Status": "Credenciamento Definitivo", "Gestora": "Associação do Parque Tecnológico de Botucatu", "Lat": -22.8935, "Lon": -48.4981},
        {"Nome": "Centro de Inovação Tecnológica de Marília (CITec-Marília)", "Modalidade": "Centro de Inovação", "Município": "Marília", "Região": "Marília", "Status": "Credenciado", "Gestora": "UNIVEM / Fundação Eurípides Soares da Rocha", "Lat": -22.2351, "Lon": -49.9675},
        {"Nome": "Parque Tecnológico de Santos", "Modalidade": "Parque Tecnológico", "Município": "Santos", "Região": "Baixada Santista", "Status": "Credenciamento Definitivo", "Gestora": "Fundação Parque Tecnológico de Santos", "Lat": -23.9448, "Lon": -46.3302},
        {"Nome": "ParqTec - Fundação Parque de Alta Tecnologia São Carlos", "Modalidade": "Parque Tecnológico", "Município": "São Carlos", "Região": "Central", "Status": "Credenciamento Definitivo", "Gestora": "Fundação ParqTec", "Lat": -22.0154, "Lon": -47.8911},
    ]
    df = pd.DataFrame(dados)
    return aplicar_dispersao_sobreposicao(df)

GLOSSARIO_SPAI = [
    {"Termo": "Ambiente Promotor de Inovação", "Letra": "A", "Definicao": "Espaços propícios à inovação e ao empreendedorismo, que constituem ambientes característicos da economia baseada no conhecimento, articulam empresas, diferentes níveis de governo, ICTs, agências de fomento ou organizações da sociedade civil.", "Referencia": "Lei Federal nº 13.243/2016 e Decreto Estadual nº 60.286/2014"},
    {"Termo": "Centro de Ciência para o Desenvolvimento (CCD/FAPESP)", "Letra": "C", "Definicao": "Núcleo de pesquisa orientada a problemas específicos e relevantes para o Estado de São Paulo, cofinanciado pela FAPESP em parceria com secretarias estaduais, órgãos públicos e empresas.", "Referencia": "Programa CCD / FAPESP"},
    {"Termo": "Centro de Inovação Tecnológica (CIT)", "Letra": "C", "Definicao": "Ambiente que concentra e oferece infraestrutura, serviços especializados e suporte técnico-gerencial para promover a cultura da inovação e a competitividade empresarial regional.", "Referencia": "Decreto Estadual nº 60.286/2014 (SPAI)"},
    {"Termo": "Incubadora de Empresas de Base Tecnológica", "Letra": "I", "Definicao": "Organização que oferece suporte técnico, gerencial e formação complementar ao empreendedor, facilitando o desenvolvimento de empresas inovadoras nos primeiros anos de operação.", "Referencia": "Sistema Paulista de Ambientes de Inovação (SPAI)"},
    {"Termo": "Parque Tecnológico", "Letra": "P", "Definicao": "Complexo planejado de desenvolvimento empresarial e tecnológico, promotor da cultura de inovação, da competitividade industrial, da capacitação empresarial e da promoção de sinergias entre ICTs e empresas.", "Referencia": "Decreto Estadual nº 60.286/2014"},
    {"Termo": "SPAI (Sistema Paulista de Ambientes de Inovação)", "Letra": "S", "Definicao": "Rede estadual coordenada pela Secretaria de Ciência, Tecnologia e Inovação (SCTI-SP) que articula Parques Tecnológicos, Centros de Inovação e Incubadoras de Empresas no Estado de São Paulo.", "Referencia": "Decreto Estadual nº 60.286/2014"},
]

@st.cache_data(ttl=3600, show_spinner=False)
def buscar_editais_atualizados(escopo: str, palavra_chave: str = ""):
    api_key = os.environ.get("TAVILY_API_KEY", "")
    if not api_key:
        try:
            api_key = st.secrets.get("TAVILY_API_KEY", "")
        except Exception:
            api_key = ""
    if not api_key:
        return None, ""

    agora = datetime.now(FUSO_BRASILIA).strftime("%d/%m/%Y às %H:%M")
    try:
        from tavily import TavilyClient
        client = TavilyClient(api_key=api_key)
        query = f"editais fomento inovação pesquisa abertos {escopo} {palavra_chave} FAPESP FINEP MCTI"
        resp = client.search(query=query.strip(), search_depth="basic", max_results=6)
        registros = []
        for r in resp.get("results", []):
            registros.append({
                "Título": r.get("title", "Chamada Pública"),
                "Chamada": "Edital / Programa",
                "Prazo": "Verificar cronograma no link oficial",
                "Descrição": (r.get("content", "")[:280] + "...") if r.get("content") else "Consulte o edital completo no portal da agência.",
                "Apoio": "Agência de Fomento / Órgão Público",
                "Escopo": escopo,
                "Link Oficial": r.get("url", "https://fapesp.br/"),
            })
        return pd.DataFrame(registros), agora
    except Exception:
        return pd.DataFrame(), agora

# ====================================================
# COMPONENTE DRAWER DOS CCDs / FAPESP (SEM LINK PORTAL)
# ====================================================
def renderizar_drawer_ccd(dados_ccd, state_key="ccd_drawer_selecionado"):
    titulo_esc = html.escape(str(dados_ccd["Título"]))
    cats_lista = dados_ccd.get("Categorias_Lista") or [str(dados_ccd["Categoria"])]
    badges_cats_html = "".join(
        f'<span class="drawer-badge">{html.escape(c)}</span>' for c in cats_lista
    )
    sede_esc = html.escape(str(dados_ccd["Instituição-Sede"]))
    mun_esc = html.escape(str(dados_ccd["Município"]))
    end_esc = html.escape(str(dados_ccd["Endereço"]))
    parc_esc = html.escape(str(dados_ccd["Parceiros Públicos"]))
    proc_esc = html.escape(str(dados_ccd["Processo"]))
    resumo_esc = html.escape(str(dados_ccd["Resumo"]))
    maps_url = f"https://www.google.com/maps/search/?api=1&query={quote(dados_ccd['Instituição-Sede'] + ' ' + dados_ccd['Endereço'])}"

    c_hdr, c_close = st.columns([5, 1])
    with c_hdr:
        st.markdown("<div style='font-size:12px; font-weight:800; color:#005f73; text-transform:uppercase; letter-spacing:0.6px; padding-top:4px;'>🔬 Ficha do CCD · FAPESP</div>", unsafe_allow_html=True)
    with c_close:
        if st.button("✕", key=f"fechar_drawer_ccd_{state_key}", help="Fechar painel de detalhes", use_container_width=True):
            st.session_state[state_key] = None
            st.rerun()

    html_drawer = (
        f'<div class="drawer-panel">'
        f'<div class="drawer-badge-row">'
        f'<span class="drawer-badge-dark">CCD #{dados_ccd["ID"]}</span>'
        f'<span class="drawer-badge-fapesp">🔬 {proc_esc}</span>'
        f'{badges_cats_html}'
        f'</div>'
        f'<div class="drawer-title">{titulo_esc}</div>'
        f'<div class="drawer-section-lbl">🏛️ Instituição-Sede e Endereço</div>'
        f'<div class="drawer-resolucao-box">'
        f'<div class="drawer-resolucao-txt">{sede_esc}</div>'
        f'<div class="drawer-subvalue">{end_esc} ({mun_esc} - SP)</div>'
        f'</div>'
        f'<div class="drawer-section-lbl">🤝 Órgão(s) Público(s) Parceiro(s)</div>'
        f'<div class="drawer-value">{parc_esc}</div>'
        f'<div class="drawer-section-lbl">📋 Enquadramento Temático</div>'
        f'<div class="drawer-value">{resumo_esc}</div>'
        f'<div class="drawer-actions">'
        f'<a href="{maps_url}" target="_blank" rel="noopener noreferrer" class="drawer-btn-secondary">📍 Ver Sede no Mapa</a>'
        f'</div>'
        f'</div>'
    )
    st.markdown(html_drawer, unsafe_allow_html=True)

# ====================================================
# NAVEGAÇÃO LATERAL (SIDEBAR)
# ====================================================
with st.sidebar:
    st.markdown("## 🏛️ Observatório SPAI")
    st.caption("Sistema Paulista de Ambientes de Inovação & Ecossistema de CT&I")
    st.markdown("---")
    painel_selecionado = st.radio(
        "Selecione o Painel:",
        options=[
            "Visão Geral do Ecossistema",
            "Mapa e Rede de Ambientes SPAI",
            "Indicadores por Região e Modalidade",
            "Glossário e Marco Legal",
            "Centros de Ciência para o Desenvolvimento (CCDs/FAPESP)",
            "Editais e Programas em Aberto",
        ],
        index=4,
    )
    st.markdown("---")
    st.caption("Secretaria de Ciência, Tecnologia e Inovação · Estado de São Paulo")

# ====================================================
# PAINEL 1: VISÃO GERAL DO ECOSSISTEMA
# ====================================================
if painel_selecionado == "Visão Geral do Ecossistema":
    st.title("🏛️ Visão Geral do Ecossistema Paulista de Inovação")
    st.caption("Panorama integrado dos ambientes credenciados no SPAI e dos Centros de Ciência para o Desenvolvimento (CCDs/FAPESP)")

    df_spai = carregar_ambientes_spai()
    df_ccds, _, _ = carregar_ccds_fapesp()

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(f'<div class="metric-card"><div class="metric-val">{len(df_spai)}</div><div class="metric-lbl">Ambientes SPAI (Amostra)</div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="metric-card"><div class="metric-val">{len(df_ccds)}</div><div class="metric-lbl">CCDs/FAPESP Mapeados</div></div>', unsafe_allow_html=True)
    c3.markdown(f'<div class="metric-card"><div class="metric-val">{len(CATEGORIAS_OFICIAIS_CCD)}</div><div class="metric-lbl">Áreas Temáticas CCD</div></div>', unsafe_allow_html=True)
    c4.markdown(f'<div class="metric-card"><div class="metric-val">{df_ccds["Município"].nunique()}</div><div class="metric-lbl">Municípios com Sedes CCD</div></div>', unsafe_allow_html=True)

    st.markdown("### 📊 Distribuição dos 115 CCDs por Categoria Oficial FAPESP")
    contagem_temas = [
        {"Categoria": cat, "Quantidade": sum(1 for cats in df_ccds["Categorias_Lista"] if cat in cats)}
        for cat in CATEGORIAS_OFICIAIS_CCD
    ]
    df_temas = pd.DataFrame(contagem_temas).sort_values("Quantidade", ascending=True)
    fig_bar = px.bar(
        df_temas,
        x="Quantidade",
        y="Categoria",
        orientation="h",
        text="Quantidade",
        color_discrete_sequence=["#005f73"],
    )
    fig_bar.update_layout(height=420, margin=dict(l=10, r=20, t=10, b=10), xaxis_title="Número de CCDs", yaxis_title="")
    st.plotly_chart(fig_bar, use_container_width=True)

# ====================================================
# PAINEL 2: MAPA E REDE DE AMBIENTES SPAI
# ====================================================
elif painel_selecionado == "Mapa e Rede de Ambientes SPAI":
    st.title("🗺️ Mapa e Rede de Ambientes SPAI")
    st.caption("Parques Tecnológicos, Centros de Inovação e Incubadoras de Empresas credenciados no Estado de São Paulo")

    df_spai = carregar_ambientes_spai()
    f1, f2 = st.columns(2)
    with f1:
        mod_sel = st.selectbox("Modalidade:", ["Todas"] + sorted(df_spai["Modalidade"].unique().tolist()))
    with f2:
        reg_sel = st.selectbox("Região Administrativa:", ["Todas"] + sorted(df_spai["Região"].unique().tolist()))

    df_filt = df_spai.copy()
    if mod_sel != "Todas":
        df_filt = df_filt[df_filt["Modalidade"] == mod_sel]
    if reg_sel != "Todas":
        df_filt = df_filt[df_filt["Região"] == reg_sel]

    centro, zoom = calcular_enquadramento_mapa(df_filt, filtro_regional_ativo=(reg_sel != "Todas"))
    fig_spai = px.scatter_map(
        df_filt,
        lat="Lat",
        lon="Lon",
        hover_name="Nome",
        hover_data={"Lat": False, "Lon": False, "Modalidade": True, "Município": True, "Status": True},
        color="Modalidade",
        zoom=zoom,
        center=centro,
        height=480,
    )
    fig_spai.update_layout(map_style="carto-positron", margin={"r": 0, "t": 0, "l": 0, "b": 0})
    st.plotly_chart(fig_spai, use_container_width=True)
    st.dataframe(df_filt[["Nome", "Modalidade", "Município", "Região", "Status", "Gestora"]], use_container_width=True, hide_index=True)

# ====================================================
# PAINEL 3: INDICADORES POR REGIÃO E MODALIDADE
# ====================================================
elif painel_selecionado == "Indicadores por Região e Modalidade":
    st.title("📈 Indicadores por Região e Modalidade")
    st.caption("Análise quantitativa da distribuição territorial dos ambientes de inovação e centros de pesquisa")

    df_spai = carregar_ambientes_spai()
    df_ccds, _, _ = carregar_ccds_fapesp()

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Ambientes SPAI por Modalidade")
        fig_m = px.pie(df_spai, names="Modalidade", hole=0.45, color_discrete_sequence=px.colors.qualitative.Safe)
        st.plotly_chart(fig_m, use_container_width=True)
    with col2:
        st.subheader("CCDs/FAPESP por Município-Sede")
        df_mun_ccd = df_ccds["Município"].value_counts().reset_index()
        df_mun_ccd.columns = ["Município", "CCDs"]
        fig_c = px.bar(df_mun_ccd, x="Município", y="CCDs", text="CCDs", color_discrete_sequence=["#0a9396"])
        st.plotly_chart(fig_c, use_container_width=True)

# ====================================================
# PAINEL 4: GLOSSÁRIO E MARCO LEGAL
# ====================================================
elif painel_selecionado == "Glossário e Marco Legal":
    st.title("📚 Glossário e Marco Legal")
    st.caption("Conceitos fundamentais e base normativa do Sistema Paulista de Ambientes de Inovação")

    busca_g = st.text_input("🔎 Filtrar termo ou referência legal:", placeholder="Ex: Parque Tecnológico, CCD, Decreto 60.286...")
    for item in GLOSSARIO_SPAI:
        if busca_g.strip() and normalizar_texto(busca_g) not in normalizar_texto(f"{item['Termo']} {item['Definicao']} {item['Referencia']}"):
            continue
        st.markdown(
            f'<div class="verbete-card">'
            f'<div class="verbete-header">'
            f'<div class="verbete-title">{html.escape(item["Termo"])}</div>'
            f'<span class="verbete-badge-letra">{html.escape(item["Letra"])}</span>'
            f'</div>'
            f'<div class="verbete-definicao">{html.escape(item["Definicao"])}</div>'
            f'<div class="verbete-referencia"><strong>Base Legal / Referência:</strong> {html.escape(item["Referencia"])}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

# ====================================================
# PAINEL 5: CENTROS DE CIÊNCIA PARA O DESENVOLVIMENTO (CCDs/FAPESP)
# ====================================================
elif painel_selecionado == "Centros de Ciência para o Desenvolvimento (CCDs/FAPESP)":
    st.title("🔬 Centros de Ciência para o Desenvolvimento (CCDs/FAPESP)")
    st.caption("Relação completa dos 115 núcleos de pesquisa orientada a desafios públicos apoiados pela FAPESP no Estado de São Paulo")

    st.markdown("""
    <div class="concept-card">
        <div class="concept-title">🤝 Conexão Estratégica: CCDs/FAPESP &amp; SPAI</div>
        <div class="concept-text">
            Enquanto os <b>Centros de Ciência para o Desenvolvimento (CCDs/FAPESP)</b> financiam pesquisas aplicadas em colaboração com órgãos governamentais para resolver grandes desafios públicos, 
            o <b>Sistema Paulista de Ambientes de Inovação (SPAI)</b> articula e fortalece a infraestrutura física e institucional onde a inovação, a transferência de tecnologia e os novos negócios acontecem.
        </div>
    </div>
    """, unsafe_allow_html=True)

    with st.spinner("Carregando relação dos Centros de Ciência para o Desenvolvimento..."):
        df_ccds, atualizado_ccd, fonte_ccd = carregar_ccds_fapesp()

    total_ccds = len(df_ccds)
    total_cats_ccd = len(CATEGORIAS_OFICIAIS_CCD)
    total_sedes_ccd = df_ccds["Instituição-Sede"].nunique() if not df_ccds.empty else 0
    total_muns_ccd = df_ccds["Município"].nunique() if not df_ccds.empty else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(f'<div class="metric-card"><div class="metric-val">{total_ccds}</div><div class="metric-lbl">CCDs Mapeados</div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="metric-card"><div class="metric-val">{total_cats_ccd}</div><div class="metric-lbl">Categorias Oficiais FAPESP</div></div>', unsafe_allow_html=True)
    c3.markdown(f'<div class="metric-card"><div class="metric-val">{total_sedes_ccd}</div><div class="metric-lbl">Instituições-Sede</div></div>', unsafe_allow_html=True)
    c4.markdown(f'<div class="metric-card"><div class="metric-val">{total_muns_ccd}</div><div class="metric-lbl">Municípios Sede</div></div>', unsafe_allow_html=True)

    st.markdown("<hr style='margin: 16px 0 14px 0; border-color: #e2e8f0;'>", unsafe_allow_html=True)

    if "cat_ccd_sel" not in st.session_state:
        st.session_state["cat_ccd_sel"] = "Todas"
    if "mun_ccd_sel" not in st.session_state:
        st.session_state["mun_ccd_sel"] = "Todos"
    if "sede_ccd_sel" not in st.session_state:
        st.session_state["sede_ccd_sel"] = "Todas"
    if "busca_ccd_txt" not in st.session_state:
        st.session_state["busca_ccd_txt"] = ""
    if "ccd_drawer_selecionado" not in st.session_state:
        st.session_state["ccd_drawer_selecionado"] = None

    def resetar_filtros_ccd():
        st.session_state["cat_ccd_sel"] = "Todas"
        st.session_state["mun_ccd_sel"] = "Todos"
        st.session_state["sede_ccd_sel"] = "Todas"
        st.session_state["busca_ccd_txt"] = ""
        st.session_state["ccd_drawer_selecionado"] = None

    hdr_c1, hdr_c2, hdr_c3 = st.columns([4.8, 1.1, 1.1], vertical_alignment="center")
    with hdr_c1:
        st.markdown("<div style='font-size:15.5px; font-weight:800; color:#0f172a;'>🔍 Explorar CCDs por Categoria Oficial e Sede</div>", unsafe_allow_html=True)
    with hdr_c2:
        if st.button("🔄 Atualizar", key="btn_atualizar_ccd", use_container_width=True, help="Sincronizar novamente os dados dos CCDs"):
            carregar_ccds_fapesp.clear()
            st.rerun()
    with hdr_c3:
        st.button("↺ Limpar", key="btn_limpar_ccd", on_click=resetar_filtros_ccd, use_container_width=True)

    mapa_lbl_cat_ccd = {"Todas": "Todas"}
    opcoes_pills_ccd = ["Todas"]
    for c in CATEGORIAS_OFICIAIS_CCD:
        if not df_ccds.empty and "Categorias_Lista" in df_ccds.columns:
            qtd_c = sum(1 for cats in df_ccds["Categorias_Lista"] if c in cats)
        elif not df_ccds.empty:
            qtd_c = int((df_ccds["Categoria"] == c).sum())
        else:
            qtd_c = 0
        lbl = f"{c} ({qtd_c})"
        opcoes_pills_ccd.append(lbl)
        mapa_lbl_cat_ccd[lbl] = c

    cat_atual_ccd = mapa_lbl_cat_ccd.get(st.session_state["cat_ccd_sel"], "Todas")
    if cat_atual_ccd == "Todas":
        st.session_state["cat_ccd_sel"] = "Todas"
    else:
        corresp = [lbl for lbl, raw in mapa_lbl_cat_ccd.items() if raw == cat_atual_ccd]
        st.session_state["cat_ccd_sel"] = corresp[0] if corresp else "Todas"

    st.markdown("<div style='font-size:12.5px; font-weight:700; color:#475569; margin: 6px 0 6px 0;'>Categorias Oficiais FAPESP (Áreas Temáticas):</div>", unsafe_allow_html=True)
    if hasattr(st, "pills"):
        cat_ccd_display = st.pills(
            label="Categorias Oficiais FAPESP",
            options=opcoes_pills_ccd,
            key="cat_ccd_sel",
            label_visibility="collapsed",
        )
        if not cat_ccd_display:
            cat_ccd_display = "Todas"
    else:
        cat_ccd_display = st.selectbox("Categoria Oficial:", opcoes_pills_ccd, key="cat_ccd_sel_box", label_visibility="collapsed")

    cat_ccd_limpa = mapa_lbl_cat_ccd.get(cat_ccd_display, "Todas")

    df_ccd_filt = df_ccds.copy()
    if cat_ccd_limpa != "Todas":
        if "Categorias_Lista" in df_ccd_filt.columns:
            df_ccd_filt = df_ccd_filt[df_ccd_filt["Categorias_Lista"].apply(lambda lista: cat_ccd_limpa in lista)]
        else:
            df_ccd_filt = df_ccd_filt[df_ccd_filt["Categoria"] == cat_ccd_limpa]

    fc1, fc2, fc3 = st.columns([1.4, 1.8, 2.2], vertical_alignment="bottom")
    with fc1:
        muns_ccd = ["Todos"] + sorted(df_ccd_filt["Município"].dropna().unique().tolist())
        if st.session_state["mun_ccd_sel"] not in muns_ccd:
            st.session_state["mun_ccd_sel"] = "Todos"
        mun_ccd = st.selectbox("Município da Sede:", muns_ccd, key="mun_ccd_sel")
    if mun_ccd != "Todos":
        df_ccd_filt = df_ccd_filt[df_ccd_filt["Município"] == mun_ccd]

    with fc2:
        sedes_ccd = ["Todas"] + sorted(df_ccd_filt["Instituição-Sede"].dropna().unique().tolist())
        if st.session_state["sede_ccd_sel"] not in sedes_ccd:
            st.session_state["sede_ccd_sel"] = "Todas"
        sede_ccd = st.selectbox("Instituição-Sede:", sedes_ccd, key="sede_ccd_sel")
    if sede_ccd != "Todas":
        df_ccd_filt = df_ccd_filt[df_ccd_filt["Instituição-Sede"] == sede_ccd]

    with fc3:
        busca_ccd = st.text_input(
            label="Buscar CCD",
            placeholder="🔎 Buscar por nome do CCD, tema, sigla ou secretaria parceira...",
            key="busca_ccd_txt",
        )
    if busca_ccd.strip():
        t_ccd = normalizar_texto(busca_ccd)
        df_ccd_filt = df_ccd_filt[
            df_ccd_filt.apply(
                lambda r: t_ccd in normalizar_texto(
                    f"{r['Título']} {r['Instituição-Sede']} {r['Parceiros Públicos']} {r.get('Responsável', '')} {r['Resumo']} {r['Município']}"
                ),
                axis=1,
            )
        ]

    df_ccd_filt = df_ccd_filt.reset_index(drop=True)
    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    drawer_ccd_ativo = st.session_state.get("ccd_drawer_selecionado")
    if drawer_ccd_ativo is not None:
        col_l_ccd, col_d_ccd = st.columns([6.2, 3.8], vertical_alignment="top")
    else:
        col_l_ccd = st.container()
        col_d_ccd = None

    with col_l_ccd:
        qtd_ccd_enc = len(df_ccd_filt)
        lbl_ccd_enc = "centro encontrado" if qtd_ccd_enc == 1 else "centros encontrados"
        st.markdown(
            f"<div style='font-size:12px; font-weight:700; color:#475569; margin: 2px 0 6px 2px;'>"
            f"{qtd_ccd_enc} {lbl_ccd_enc} · Clique para abrir detalhes da sede e parceiros"
            f"</div>",
            unsafe_allow_html=True,
        )

        titulo_sel_lista_ccd = drawer_ccd_ativo["Título"] if drawer_ccd_ativo else ""
        with st.container(height=500, border=True):
            if df_ccd_filt.empty:
                st.info("Nenhum CCD corresponde aos filtros selecionados.")
            else:
                for idx_c, row_c in df_ccd_filt.iterrows():
                    tit_c = str(row_c["Título"]).strip().replace("`", "").replace("*", "")
                    sede_c = str(row_c["Instituição-Sede"]).strip().replace("`", "").replace("*", "")
                    mun_c = str(row_c["Município"]).strip().replace("`", "").replace("*", "")
                    rotulo_btn_c = f"{tit_c} · {sede_c} ({mun_c}) `Ver ficha ➔`"
                    esta_ativo_c = (tit_c == titulo_sel_lista_ccd)

                    if st.button(
                        rotulo_btn_c,
                        key=f"ccd_btn_{idx_c}_{tit_c[:35]}",
                        type="primary" if esta_ativo_c else "secondary",
                        use_container_width=True,
                    ):
                        st.session_state["ccd_drawer_selecionado"] = row_c.to_dict()
                        st.rerun()

    if col_d_ccd is not None and st.session_state.get("ccd_drawer_selecionado") is not None:
        with col_d_ccd:
            renderizar_drawer_ccd(st.session_state["ccd_drawer_selecionado"], state_key="ccd_drawer_selecionado")

# ====================================================
# PAINEL 6: EDITAIS E PROGRAMAS EM ABERTO
# ====================================================
elif painel_selecionado == "Editais e Programas em Aberto":
    st.title("🚀 Radar de Editais e Programas em Aberto")
    hoje_fmt = datetime.now(FUSO_BRASILIA).strftime("%d/%m/%Y")
    st.caption(f"Chamadas públicas com inscrições abertas vigentes na data da consulta ({hoje_fmt})")

    st.markdown(
        '<div class="placa-construcao-wrap">'
        '<div class="placa-construcao-sinal">'
        '<div class="placa-construcao-sinal-top">ATENÇÃO</div>'
        '<div class="placa-construcao-sinal-bot">ÁREA EM<br>CONSTRUÇÃO</div>'
        '</div>'
        '<div>'
        '<div class="placa-construcao-texto-titulo">Módulo em Desenvolvimento e Homologação</div>'
        '<div class="placa-construcao-texto-desc">'
        'O Radar automatizado de Editais e Programas em Aberto está passando por ajustes de integração e validação de fontes oficiais. '
        'Algumas chamadas podem estar incompletas ou em atualização.'
        '</div>'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    col_f_ed1, col_f_ed2, col_f_ed3 = st.columns([2, 2.5, 1.3], vertical_alignment="bottom")
    with col_f_ed1:
        escopo_selecionado = st.multiselect(
            "Abrangência:",
            options=["São Paulo", "Nacional"],
            default=["São Paulo"],
            key="escopo_editais_tavily",
        )
    with col_f_ed2:
        palavra_chave = st.text_input(
            "Filtrar por palavra-chave, agência ou tema (opcional):",
            placeholder="Ex: PIPE, BEPE, IA, CERN, Software Livre, MCTI...",
            key="palavra_chave_editais_tavily",
        )
    with col_f_ed3:
        if st.button("🔄 Atualizar agora", use_container_width=True, key="btn_atualizar_tavily"):
            buscar_editais_atualizados.clear()
            st.rerun()

    st.markdown("---")

    if not escopo_selecionado:
        st.warning("Selecione pelo menos uma abrangência para consultar as oportunidades.")
    else:
        dfs = []
        ultima_atualizacao = ""
        chave_ausente = False

        with st.spinner("Extraindo chamadas vigentes e verificando prazos de inscrição..."):
            for escopo in escopo_selecionado:
                try:
                    df_temp, ultima_atualizacao = buscar_editais_atualizados(escopo, palavra_chave)
                    if df_temp is None:
                        chave_ausente = True
                        break
                    dfs.append(df_temp)
                except Exception as e:
                    st.error(f"Erro ao consultar oportunidades ({escopo}): {e}")

        if chave_ausente:
            st.warning("⚠️ Chave `TAVILY_API_KEY` não configurada. Adicione `TAVILY_API_KEY = \"sua_chave\"` em `.streamlit/secrets.toml` (ou nas variáveis de ambiente).")
        else:
            df_final = pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()

            if ultima_atualizacao:
                st.caption(f"Sincronizado em **{ultima_atualizacao}** · Exibindo **{len(df_final)}** chamadas com inscrições abertas em **{hoje_fmt}**")

            if df_final.empty:
                st.info("Nenhum edital com prazo aberto encontrado para os filtros selecionados.")
            else:
                for _, row in df_final.iterrows():
                    titulo_esc = html.escape(str(row["Título"]))
                    chamada_esc = html.escape(str(row["Chamada"]))
                    prazo_esc = html.escape(str(row["Prazo"]))
                    desc_esc = html.escape(str(row["Descrição"]))
                    apoio_esc = html.escape(str(row["Apoio"]))
                    escopo_esc = html.escape(str(row["Escopo"]))
                    link_esc = html.escape(str(row["Link Oficial"]), quote=True)

                    st.markdown(
                        f'<div class="verbete-card">'
                        f'<div class="verbete-header">'
                        f'<div class="verbete-title">{titulo_esc}</div>'
                        f'<span class="verbete-badge-letra">{chamada_esc} · {escopo_esc}</span>'
                        f'</div>'
                        f'<div style="font-size:12.5px; font-weight:700; color:#b45309; background-color:#fef3c7; '
                        f'border:1px solid #fcd34d; display:inline-block; padding:3px 10px; border-radius:6px; margin-bottom:9px;">'
                        f'📅 {prazo_esc}'
                        f'</div>'
                        f'<div class="verbete-definicao">{desc_esc}</div>'
                        f'<div class="verbete-referencia" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">'
                        f'<span><strong>Apoio:</strong> {apoio_esc}</span>'
                        f'<a href="{link_esc}" target="_blank" rel="noopener noreferrer" '
                        f'style="color:#005f73; font-weight:700; text-decoration:underline;">Acessar chamada oficial ➔</a>'
                        f'</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

# ----------------------------------------------------
# RODAPÉ
# ----------------------------------------------------
st.markdown("---")
f1, f2 = st.columns([1, 1])
f1.caption("Fontes: Mapeamento do Sistema Paulista de Ambientes de Inovação (SPAI).")
f2.caption(f"Última verificação: {datetime.now(FUSO_BRASILIA).strftime('%d/%m/%Y %H:%M')}")
