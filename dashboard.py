import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.express as px
import os
import re
import math
import json
import html
import unicodedata
from urllib.parse import quote
from datetime import datetime, timezone, timedelta
from tavily import TavilyClient

# Caminhos exatos no GitHub / Repositório
CAMINHO_SEGMENTOS = "data/Fato_Segmentos.xlsx"
CAMINHO_VERTICAIS = "data/Fato_Verticais.xlsx"
CAMINHO_VERBETES = "data/verbetes.json"
CAMINHO_CTI = "assets/CTI.png"
CAMINHO_LOGO_HORIZONTAL = "assets/Logotipo Horizontal SPAI.png"
CAMINHO_LOGO_SPAI_VERTICAL = "assets/SPAI_Vertical.png"
CAMINHO_LOGO_JAPI = "assets/Logo_JAPI.png"

# Link oficial do formulário de Feedbacks e Sugestões
URL_FORMS_FEEDBACK = "https://forms.cloud.microsoft/r/wVDkX84cXy"

# Fuso horário oficial de Brasília (UTC-3)
FUSO_BRASILIA = timezone(timedelta(hours=-3))

# Paleta de Cores Institucionais SPAI / SCTI-SP
PALETA_SPAI_ESCALA = ["#94d2bd", "#0a9396", "#005f73", "#1e293b"]

# Função para normalizar strings (remove acentos, maiúsculas e espaços extras)
def normalizar_texto(txt):
    if not isinstance(txt, str):
        txt = str(txt) if pd.notna(txt) else ""
    txt = txt.strip().lower()
    txt = unicodedata.normalize('NFKD', txt).encode('ASCII', 'ignore').decode('utf-8')
    return txt

# Lista oficial das incubadoras/ambientes credenciados pela FAPESP (Programa PIPE)
AMBIENTES_CREDENCIADOS_FAPESP_RAW = [
    "Incubadora 14 Bis",
    "Incubadora de Empresas de Base Científica e Tecnológica da Unesp no Vale do Ribeira e Litoral Sul de São Paulo – Aquário de Ideias",
    "Centro de Inovação Tecnológica da Alta Paulista",
    "Incubadora de Base Tecnológica de São Paulo USP/IPEN – CIETEC",
    "Comitiva Inovação",
    "EsalqTec – Incubadora Tecnológica da Escola Superior de Agricultura “Luiz de Queiroz” da Universidade de São Paulo (Esalq/USP)",
    "Incubadora de Empresas de Base Tecnológica de Araraquara",
    "Incubadora de Base Tecnológica da Unicamp – Incamp",
    "Incubadora de Empresas de Base Tecnológica – Impera",
    "Incubadora de empresas de Jaboticabal - INOVA.JAB",
    "Parque de Inovação Tecnológica São José dos Campos",
    "Aceleradora Incubadora de Empresa de Base Tecnológica do IPT – Opentech",
    "Parque Tecnológico Botucatu",
    "PARQUE TECNOLÓGICO DE SÃO JOSÉ DO RIO PRETO",
    "SUPERA Parque de Inovação e Tecnologia de Ribeirão Preto",
    "SUPERA Incubadora de Empresas de Base Tecnológica",
]

def _normalizar_chave_fapesp(txt):
    t = normalizar_texto(txt)
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t

CHAVES_EXATAS_FAPESP = {_normalizar_chave_fapesp(nome) for nome in AMBIENTES_CREDENCIADOS_FAPESP_RAW}

ASSINATURAS_FAPESP = [
    "incubadora 14 bis",
    "aquario de ideias",
    "centro de inovacao tecnologica da alta paulista",
    "cietec",
    "comitiva inovacao",
    "esalqtec",
    "incubadora de empresas de base tecnologica de araraquara",
    "incamp",
    "impera",
    "inova jab",
    "parque de inovacao tecnologica sao jose dos campos",
    "opentech",
    "parque tecnologico botucatu",
    "parque tecnologico de sao jose do rio preto",
    "supera parque",
    "supera incubadora",
]

def eh_credenciado_fapesp(nome_ambiente):
    chave = _normalizar_chave_fapesp(nome_ambiente)
    if not chave:
        return False
    if chave in CHAVES_EXATAS_FAPESP:
        return True
    return any(sig in chave for sig in ASSINATURAS_FAPESP)

# ====================================================
# BASE DE DADOS E EXTRAÇÃO DOS CCDs / FAPESP (ccd.fapesp.br)
# ====================================================
CATEGORIAS_OFICIAIS_CCD = [
    "Agricultura, Alimentação e Bioeconomia",
    "Saúde e Bem-Estar",
    "Energia, Clima e Sustentabilidade",
    "Infraestrutura, Mobilidade e Cidades",
    "Tecnologia, IA e Transformação Digital",
    "Educação, Inclusão e Políticas Públicas",
    "Indústria, Materiais e Economia Circular",
]


def classificar_categoria_oficial_ccd(titulo: str, descricao: str = "", parceiros: str = "") -> str:
    txt = normalizar_texto(f"{titulo} {descricao} {parceiros}")
    if any(k in txt for k in [
        "agricult", "agro", "cacau", "aquicult", "pesca", "alimento",
        "sanidade animal", "apicol", "fertiliz", "bioinsumo", "praga",
        "controle biologico", "seme", "soja", "cana", "citros",
    ]):
        return "Agricultura, Alimentação e Bioeconomia"
    if any(k in txt for k in [
        "saude", "zoonos", "doenca", "epidemi", "clinica", "medic",
        "sus", "drogas", "hidrossanitaria", "hospital", "vacina", "soro",
    ]):
        return "Saúde e Bem-Estar"
    if any(k in txt for k in [
        "energia", "clima", "climatic", "descarboniz", "co2", "beccs",
        "florest", "restauracao ecologica", "biodivers", "ambient",
        "hidrovia", "orla", "agua",
    ]):
        return "Energia, Clima e Sustentabilidade"
    if any(k in txt for k in [
        "rodovi", "pavimento", "construcao civil", "resiliencia urbana",
        "mobilidade", "transporte", "cidade", "habitac", "urban",
    ]):
        return "Infraestrutura, Mobilidade e Cidades"
    if any(k in txt for k in [
        "educa", "inclus", "acessibilidade", "autista", "espectro autista",
        "paralimp", "equidade", "matematica", "aprendizagem", "escola",
    ]):
        return "Educação, Inclusão e Políticas Públicas"
    if any(k in txt for k in [
        "inteligencia artificial", "dados", "interoperabilidade",
        "computacional", "digital", "prodesp", "gestao publica", "ciber",
    ]):
        return "Tecnologia, IA e Transformação Digital"
    if any(k in txt for k in [
        "industr", "manufatura", "materiais", "biopolimer", "metrolog",
        "rejeito", "mineral", "circular", "residuo",
    ]):
        return "Indústria, Materiais e Economia Circular"
    return "Tecnologia, IA e Transformação Digital"


SEDES_INSTITUICOES_CCD = [
    (["embrapa agricultura digital", "embrapa informatica"], {
        "municipio": "Campinas",
        "endereco": "Av. Dr. André Tosello, 209 - Cidade Universitária, Campinas - SP",
        "lat": -22.81480,
        "lon": -47.06635,
    }),
    (["esalq", "luiz de queiroz"], {
        "municipio": "Piracicaba",
        "endereco": "Av. Pádua Dias, 11 - Agronomia, Piracicaba - SP",
        "lat": -22.70785,
        "lon": -47.63055,
    }),
    (["instituto biologico"], {
        "municipio": "São Paulo",
        "endereco": "Av. Conselheiro Rodrigues Alves, 1252 - Vila Mariana, São Paulo - SP",
        "lat": -23.58685,
        "lon": -46.65245,
    }),
    (["instituto agronomico", "iac"], {
        "municipio": "Campinas",
        "endereco": "Av. Barão de Itapura, 1481 - Guanabara, Campinas - SP",
        "lat": -22.89390,
        "lon": -47.06310,
    }),
    (["instituto de pesca"], {
        "municipio": "Santos",
        "endereco": "Av. Bartolomeu de Gusmão, 192 - Ponta da Praia, Santos - SP",
        "lat": -23.98850,
        "lon": -46.30680,
    }),
    (["instituto de tecnologia de alimentos", "ital"], {
        "municipio": "Campinas",
        "endereco": "Av. Brasil, 2880 - Jardim Chapadão, Campinas - SP",
        "lat": -22.88865,
        "lon": -47.08125,
    }),
    (["instituto de zootecnia"], {
        "municipio": "Nova Odessa",
        "endereco": "Rua Heitor Penteado, 56 - Centro, Nova Odessa - SP",
        "lat": -22.77850,
        "lon": -47.29580,
    }),
    (["instituto de pesquisas tecnologicas", "ipt"], {
        "municipio": "São Paulo",
        "endereco": "Av. Prof. Almeida Prado, 532 - Butantã, São Paulo - SP",
        "lat": -23.55675,
        "lon": -46.73625,
    }),
    (["instituto butantan", "butantan"], {
        "municipio": "São Paulo",
        "endereco": "Av. Vital Brasil, 1500 - Butantã, São Paulo - SP",
        "lat": -23.56755,
        "lon": -46.71865,
    }),
    (["instituto adolfo lutz"], {
        "municipio": "São Paulo",
        "endereco": "Av. Dr. Arnaldo, 355 - Cerqueira César, São Paulo - SP",
        "lat": -23.55580,
        "lon": -46.67050,
    }),
    (["instituto de saude"], {
        "municipio": "São Paulo",
        "endereco": "Rua Santo Antônio, 590 - Bela Vista, São Paulo - SP",
        "lat": -23.55290,
        "lon": -46.64380,
    }),
    (["instituto florestal", "instituto de pesquisas ambientais", "ipa"], {
        "municipio": "São Paulo",
        "endereco": "Rua do Horto, 931 - Horto Florestal, São Paulo - SP",
        "lat": -23.45890,
        "lon": -46.63450,
    }),
    (["fau", "arquitetura urbanismo"], {
        "municipio": "São Paulo",
        "endereco": "Rua do Lago, 876 - Cidade Universitária, São Paulo - SP",
        "lat": -23.55980,
        "lon": -46.72940,
    }),
    (["each", "artes ciencias humanas"], {
        "municipio": "São Paulo",
        "endereco": "Rua Arlindo Béttio, 1000 - Ermelino Matarazzo, São Paulo - SP",
        "lat": -23.48240,
        "lon": -46.50080,
    }),
    (["fflch", "filosofia letras"], {
        "municipio": "São Paulo",
        "endereco": "Av. Prof. Luciano Gualberto, 403 - Cidade Universitária, São Paulo - SP",
        "lat": -23.56080,
        "lon": -46.72590,
    }),
    (["poli", "escola politecnica"], {
        "municipio": "São Paulo",
        "endereco": "Av. Prof. Luciano Gualberto, Trav. 3, 380 - Cidade Universitária, São Paulo - SP",
        "lat": -23.55620,
        "lon": -46.73150,
    }),
    (["ime", "matematica estatistica"], {
        "municipio": "São Paulo",
        "endereco": "Rua do Matão, 1010 - Cidade Universitária, São Paulo - SP",
        "lat": -23.55910,
        "lon": -46.73190,
    }),
    (["icmc", "instituto de ciencias matematicas e de computacao"], {
        "municipio": "São Carlos",
        "endereco": "Av. Trabalhador São-carlense, 400 - Centro, São Carlos - SP",
        "lat": -22.00680,
        "lon": -47.89490,
    }),
    (["iqsc", "instituto de quimica de sao carlos"], {
        "municipio": "São Carlos",
        "endereco": "Av. Trabalhador São-carlense, 400 - Parque Arnold Schimidt, São Carlos - SP",
        "lat": -22.00490,
        "lon": -47.89750,
    }),
    (["fmrp", "faculdade de medicina de ribeirao preto"], {
        "municipio": "Ribeirão Preto",
        "endereco": "Av. Bandeirantes, 3900 - Monte Alegre, Ribeirão Preto - SP",
        "lat": -21.16380,
        "lon": -47.85050,
    }),
    (["fsp", "faculdade de saude publica"], {
        "municipio": "São Paulo",
        "endereco": "Av. Dr. Arnaldo, 715 - Cerqueira César, São Paulo - SP",
        "lat": -23.55420,
        "lon": -46.67320,
    }),
    (["fmusp", "faculdade de medicina/usp", "hospital das clinicas"], {
        "municipio": "São Paulo",
        "endereco": "Av. Dr. Arnaldo, 455 - Cerqueira César, São Paulo - SP",
        "lat": -23.55530,
        "lon": -46.67180,
    }),
    (["usp"], {
        "municipio": "São Paulo",
        "endereco": "Rua da Reitoria, 374 - Cidade Universitária, São Paulo - SP",
        "lat": -23.55870,
        "lon": -46.72780,
    }),
    (["unicamp", "nipe", "nucleo interdisciplinar planejamento energetico", "feagri", "fecfau", "fcm"], {
        "municipio": "Campinas",
        "endereco": "Cidade Universitária Zeferino Vaz - Barão Geraldo, Campinas - SP",
        "lat": -22.81720,
        "lon": -47.06950,
    }),
    (["unesp", "botucatu"], {
        "municipio": "Botucatu",
        "endereco": "Av. Prof. Mário Rubens Guimarães Montenegro, s/n - Rubião Jr., Botucatu - SP",
        "lat": -22.88890,
        "lon": -48.49650,
    }),
    (["ufscar"], {
        "municipio": "São Carlos",
        "endereco": "Rod. Washington Luís, km 235 - Monjolinho, São Carlos - SP",
        "lat": -21.98350,
        "lon": -47.88120,
    }),
    (["unifesp"], {
        "municipio": "São Paulo",
        "endereco": "Rua Sena Madureira, 1500 - Vila Clementino, São Paulo - SP",
        "lat": -23.59780,
        "lon": -46.64390,
    }),
    (["ccb", "centro ceramico do brasil"], {
        "municipio": "Santa Gertrudes",
        "endereco": "Rua Santa Gertrudes, 250 - Jardim Luciana, Santa Gertrudes - SP",
        "lat": -22.45690,
        "lon": -47.53030,
    }),
]


def resolver_sede_ccd(instituicao_sede: str, titulo: str = ""):
    texto_busca = normalizar_texto(f"{instituicao_sede} {titulo}")
    for palavras, info in SEDES_INSTITUICOES_CCD:
        if any(p in texto_busca for p in palavras):
            return info.copy()
    return {
        "municipio": "São Paulo",
        "endereco": "Rua Pio XI, 1500 - Alto da Lapa, São Paulo - SP (Coordenação FAPESP)",
        "lat": -23.53220,
        "lon": -46.71280,
    }


CATALOGO_BASE_CCDS_FAPESP = [
    {
        "titulo": "Centro de Ciência para o Desenvolvimento em Agricultura Digital (CCD-AD / SemeAr Digital)",
        "categoria": "Agricultura, Alimentação e Bioeconomia",
        "instituicao_sede": "Embrapa Agricultura Digital",
        "parceiros_publicos": "Secretaria de Agricultura e Abastecimento do Estado de São Paulo (SAA-SP), Ministério da Agricultura e Pecuária (MAPA)",
        "responsavel": "Silvia Maria Fonseca Silveira Massruhá",
        "processo": "2022/09319-9",
        "resumo": "Integração de tecnologias digitais nos processos produtivos rurais e implantação de Distritos Agrotecnológicos (DATs) para pequenos e médios produtores.",
        "link": "https://ccd.fapesp.br/semear",
    },
    {
        "titulo": "Centro de Ciência para o Desenvolvimento de Soluções para os Resíduos Pós-Consumo: Embalagens e Produtos (CCD-Circula)",
        "categoria": "Indústria, Materiais e Economia Circular",
        "instituicao_sede": "Instituto de Tecnologia de Alimentos (ITAL / SAA-SP)",
        "parceiros_publicos": "Secretaria de Meio Ambiente, Infraestrutura e Logística (SEMIL), Secretaria de Agricultura e Abastecimento (SAA-SP)",
        "responsavel": "Claire Isabel Grígoli de Luca Sarantópoulos",
        "processo": "2021/11967-6",
        "resumo": "Desenvolvimento de tecnologias, metrologia e modelos de economia circular para reciclagem, biopolímeros e gestão de resíduos pós-consumo.",
        "link": "https://ccd.fapesp.br/",
    },
    {
        "titulo": "Centro de Ciência para o Desenvolvimento em Saúde Única e Emergências Sanitárias (CCD-OneHealth)",
        "categoria": "Saúde e Bem-Estar",
        "instituicao_sede": "Instituto Biológico (IB / SAA-SP)",
        "parceiros_publicos": "Secretaria de Agricultura e Abastecimento (SAA-SP), Secretaria de Estado da Saúde (SES-SP)",
        "responsavel": "Ana Eugênia de Carvalho Campos",
        "processo": "2021/11971-3",
        "resumo": "Pesquisa aplicada em sanidade animal e apícola, controle de zoonoses, diagnóstico imunológico/molecular e assessoria sanitária.",
        "link": "https://ccd.fapesp.br/",
    },
    {
        "titulo": "Centro de Ciência para o Desenvolvimento: Pescado para a Saúde",
        "categoria": "Agricultura, Alimentação e Bioeconomia",
        "instituicao_sede": "Instituto de Pesca (IP / SAA-SP)",
        "parceiros_publicos": "Secretaria de Agricultura e Abastecimento (SAA-SP), Secretaria de Estado da Saúde (SES-SP)",
        "responsavel": "Cristiane Rodrigues Pinheiro Neiva",
        "processo": "2021/11969-9",
        "resumo": "Avaliação nutricional, segurança alimentar e fortalecimento da cadeia produtiva do pescado para promoção da saúde pública no Estado de São Paulo.",
        "link": "https://ccd.fapesp.br/",
    },
    {
        "titulo": "Centro de Ciência para o Desenvolvimento em Agricultura Sustentável e Controle Biológico (CCD-BioControl)",
        "categoria": "Agricultura, Alimentação e Bioeconomia",
        "instituicao_sede": "Escola Superior de Agricultura Luiz de Queiroz (ESALQ/USP)",
        "parceiros_publicos": "Secretaria de Agricultura e Abastecimento do Estado de São Paulo (SAA-SP)",
        "responsavel": "José Roberto Postali Parra",
        "processo": "2021/11968-2",
        "resumo": "Novas estratégias de manejo integrado com agentes de controle biológico em citros, cana-de-açúcar, café e hortaliças, reduzindo impactos ambientais.",
        "link": "https://ccd.fapesp.br/",
    },
    {
        "titulo": "Centro de Ciência para o Desenvolvimento em Soluções Baseadas na Natureza e Serviços Ecossistêmicos (CCD-SBN / Biota Síntese)",
        "categoria": "Energia, Clima e Sustentabilidade",
        "instituicao_sede": "Instituto de Biociências da Universidade de São Paulo (IB/USP)",
        "parceiros_publicos": "Secretaria de Meio Ambiente, Infraestrutura e Logística (SEMIL), Secretaria de Estado da Saúde (SES-SP)",
        "responsavel": "Jean Paul Walter Metzger",
        "processo": "2021/11970-7",
        "resumo": "Restauração ecológica em áreas periurbanas, agricultura sustentável, controle de zoonoses e prevenção de doenças crônicas nas cidades.",
        "link": "https://ccd.fapesp.br/",
    },
    {
        "titulo": "Centro de Ciência para o Desenvolvimento de Tecnologias para Economia Circular e Bioeconomia (CCD-SB100)",
        "categoria": "Agricultura, Alimentação e Bioeconomia",
        "instituicao_sede": "Instituto Agronômico de Campinas (IAC / SAA-SP)",
        "parceiros_publicos": "Secretaria de Agricultura e Abastecimento do Estado de São Paulo (SAA-SP)",
        "responsavel": "Heitor Cantarella",
        "processo": "2022/09320-7",
        "resumo": "Plataforma digital e índices de decisão multicritério para aumentar a eficiência no uso de fertilizantes e bioinsumos na agropecuária paulista.",
        "link": "https://ccd.fapesp.br/",
    },
    {
        "titulo": "Centro de Ciência para o Desenvolvimento de Biofármacos e Soros Hiperimunes (CCD-BioFármacos)",
        "categoria": "Saúde e Bem-Estar",
        "instituicao_sede": "Centro de Estudos de Venenos e Animais Peçonhentos (CEVAP / UNESP Botucatu)",
        "parceiros_publicos": "Secretaria de Estado da Saúde (SES-SP), Ministério da Saúde",
        "responsavel": "Rui Seabra Ferreira Júnior",
        "processo": "2021/11965-3",
        "resumo": "Desenvolvimento clínico e produção de biofármacos nacionais inovadores, como o soro antiapílico e selante de fibrina heterólogo.",
        "link": "https://ccd.fapesp.br/",
    },
    {
        "titulo": "Centro de Ciência para o Desenvolvimento em Políticas Públicas de Saúde (CCD-SES)",
        "categoria": "Saúde e Bem-Estar",
        "instituicao_sede": "Instituto de Saúde (IS / SES-SP)",
        "parceiros_publicos": "Secretaria de Estado da Saúde de São Paulo (SES-SP)",
        "responsavel": "Tereza Setsuko Toma",
        "processo": "2021/11966-0",
        "resumo": "Síntese de evidências científicas e avaliação de tecnologias em saúde para apoiar decisões de gestão no SUS paulista.",
        "link": "https://ccd.fapesp.br/",
    },
    {
        "titulo": "Centro de Ciência para o Desenvolvimento em Dados para Gestão Pública (CCDEP)",
        "categoria": "Tecnologia, IA e Transformação Digital",
        "instituicao_sede": "Fundação Sistema Estadual de Análise de Dados (SEADE) / USP",
        "parceiros_publicos": "Secretaria de Gestão e Governo Digital (SGGD), Companhia de Processamento de Dados do Estado de São Paulo (PRODESP)",
        "responsavel": "Coordenação CCDEP / FAPESP",
        "processo": "Chamada CCD",
        "resumo": "Incorporação de inteligência artificial, interoperabilidade e metodologias computacionais avançadas para produção de estatísticas e dados públicos.",
        "link": "https://ccd.fapesp.br/",
    },
    {
        "titulo": "CCD Hidrovias Urbanas: Redes Hidroviárias e Orlas Fluviais frente às Mudanças Climáticas",
        "categoria": "Energia, Clima e Sustentabilidade",
        "instituicao_sede": "Faculdade de Arquitetura e Urbanismo da USP (FAU/USP)",
        "parceiros_publicos": "Secretaria de Meio Ambiente, Infraestrutura e Logística (SEMIL), SP Urbanismo",
        "responsavel": "Alexandre Carlos Penha Delijaicov",
        "processo": "Chamada CCD 2024",
        "resumo": "Planejamento de redes hidroviárias e requalificação de orlas fluviais urbanas no Estado de São Paulo para adaptação climática e mobilidade.",
        "link": "https://ccd.fapesp.br/chamada-2024-resultado",
    },
    {
        "titulo": "Centro de Ciência para o Desenvolvimento: Cenas Abertas de Uso de Drogas",
        "categoria": "Saúde e Bem-Estar",
        "instituicao_sede": "Faculdade de Filosofia, Letras e Ciências Humanas da USP (FFLCH/USP)",
        "parceiros_publicos": "Secretaria de Estado da Saúde (SES-SP), Procuradoria Geral do Estado de São Paulo (PGE)",
        "responsavel": "Amancio Jorge Silva Nunes de Oliveira",
        "processo": "Chamada CCD 2024",
        "resumo": "Pesquisa interdisciplinar aplicada para subsidiar políticas públicas integradas de atenção, cuidado e reinserção social em cenas abertas de uso.",
        "link": "https://ccd.fapesp.br/chamada-2024-resultado",
    },
    {
        "titulo": "Centro de Pesquisa em Resiliência Urbana e Sustentabilidade (Reaproveitamento de RCC e Rejeitos Minerais)",
        "categoria": "Infraestrutura, Mobilidade e Cidades",
        "instituicao_sede": "Centro Cerâmico do Brasil (CCB)",
        "parceiros_publicos": "Secretaria de Meio Ambiente, Infraestrutura e Logística (SEMIL)",
        "responsavel": "Ana Paula Margarido Menegazzo",
        "processo": "Chamada CCD 2024",
        "resumo": "Mitigação dos impactos ambientais da construção civil por meio do reaproveitamento de resíduos de construção e demolição (RCC) e rejeitos minerais.",
        "link": "https://ccd.fapesp.br/chamada-2024-resultado",
    },
    {
        "titulo": "Centro de Ciência para o Desenvolvimento de Tecnologias para Captura e Armazenamento de CO2 da Indústria Sucroenergética (CCD em BECCS)",
        "categoria": "Energia, Clima e Sustentabilidade",
        "instituicao_sede": "Escola Politécnica da Universidade de São Paulo (POLI/USP)",
        "parceiros_publicos": "Secretaria de Agricultura e Abastecimento (SAA-SP), Secretaria de Meio Ambiente, Infraestrutura e Logística (SEMIL)",
        "responsavel": "Bruno Souza Carmo",
        "processo": "Chamada CCD 2024",
        "resumo": "Desenvolvimento de rotas tecnológicas de bioenergia com captura e armazenamento de carbono (BECCS) no setor sucroenergético paulista.",
        "link": "https://ccd.fapesp.br/chamada-2024-resultado",
    },
    {
        "titulo": "Centro de Inclusão e Acessibilidade por meio da Tecnologia (CIATec) — IA para Educação Inclusiva e TEA",
        "categoria": "Educação, Inclusão e Políticas Públicas",
        "instituicao_sede": "Escola de Artes, Ciências e Humanidades da USP (EACH/USP)",
        "parceiros_publicos": "Secretaria da Educação do Estado de São Paulo (SEDUC), Secretaria dos Direitos da Pessoa com Deficiência (SEDPcD)",
        "responsavel": "Carlos Bandeira de Mello Monteiro",
        "processo": "Chamada CCD 2024",
        "resumo": "Plataforma aberta de jogos adaptativos com inteligência artificial para aprendizagem personalizada de estudantes com Transtorno do Espectro Autista.",
        "link": "https://ccd.fapesp.br/chamada-2024-resultado",
    },
    {
        "titulo": "Centro de Ciência para o Desenvolvimento em Saúde Hidrossanitária e Qualidade de Vida (CCD-SHQV)",
        "categoria": "Saúde e Bem-Estar",
        "instituicao_sede": "Instituto de Química de São Carlos da USP (IQSC/USP)",
        "parceiros_publicos": "Secretaria de Estado da Saúde (SES-SP), Procuradoria Geral do Estado (PGE)",
        "responsavel": "Emanuel Carrilho",
        "processo": "Chamada CCD 2024",
        "resumo": "Monitoramento ambiental, diagnóstico rápido de contaminantes e soluções hidrossanitárias para promoção da saúde pública.",
        "link": "https://ccd.fapesp.br/chamada-2024-resultado",
    },
    {
        "titulo": "Centro de Ciência para o Desenvolvimento da Aquicultura Integrada para a Produção de Alimentos (CCD-AQUAINTEGRA)",
        "categoria": "Agricultura, Alimentação e Bioeconomia",
        "instituicao_sede": "Instituto de Pesca (IP / SAA-SP)",
        "parceiros_publicos": "Secretaria de Agricultura e Abastecimento do Estado de São Paulo (SAA-SP)",
        "responsavel": "Fabiana Garcia Scaloppi",
        "processo": "Chamada CCD 2024",
        "resumo": "Sistemas produtivos de aquicultura sustentável e integrada para incremento da segurança alimentar e competitividade da piscicultura paulista.",
        "link": "https://ccd.fapesp.br/chamada-2024-resultado",
    },
    {
        "titulo": "CCD Sustentabilidade e Inovação em Infraestrutura Rodoviária — Reciclagem de Pavimentos como Pilar da Descarbonização",
        "categoria": "Infraestrutura, Mobilidade e Cidades",
        "instituicao_sede": "Escola Politécnica da Universidade de São Paulo (POLI/USP)",
        "parceiros_publicos": "Secretaria de Meio Ambiente, Infraestrutura e Logística (SEMIL), ARTESP / DER-SP",
        "responsavel": "Kamilla Vasconcelos Savasini",
        "processo": "Chamada CCD 2024",
        "resumo": "Tecnologias de reciclagem asfáltica e materiais de baixo carbono para modernização e descarbonização da malha rodoviária paulista.",
        "link": "https://ccd.fapesp.br/chamada-2024-resultado",
    },
    {
        "titulo": "Centro de Pesquisa e Inovação em Equidade, Educação Física Inclusiva e Esporte Paralímpico",
        "categoria": "Educação, Inclusão e Políticas Públicas",
        "instituicao_sede": "Faculdade de Filosofia, Letras e Ciências Humanas da USP (FFLCH/USP)",
        "parceiros_publicos": "Secretaria Estadual dos Direitos da Pessoa com Deficiência de São Paulo (SEDPcD)",
        "responsavel": "Coordenação CCD 2024 / USP",
        "processo": "Chamada CCD 2024",
        "resumo": "Desenvolvimento de metodologias inclusivas, tecnologia assistiva e políticas públicas voltadas ao paradesporto e equidade.",
        "link": "https://ccd.fapesp.br/chamada-2024-resultado",
    },
    {
        "titulo": "Centro de Ciência para o Desenvolvimento: Inteligência Artificial para Matemática e Aprendizagem Inovadora (CCD-IAMAI)",
        "categoria": "Educação, Inclusão e Políticas Públicas",
        "instituicao_sede": "Instituto de Matemática e Estatística da USP (IME/USP)",
        "parceiros_publicos": "Companhia de Processamento de Dados do Estado de São Paulo (PRODESP), Secretaria da Educação (SEDUC)",
        "responsavel": "Roberto Marcondes Cesar Junior",
        "processo": "Chamada CCD 2024",
        "resumo": "Ferramentas de inteligência artificial para apoio ao ensino-aprendizagem de matemática e redução de defasagens educacionais na rede pública.",
        "link": "https://ccd.fapesp.br/chamada-2024-resultado",
    },
    {
        "titulo": "Centro de Ciência para o Desenvolvimento de Inteligência Artificial na Educação Básica (CCD-IAEdu)",
        "categoria": "Educação, Inclusão e Políticas Públicas",
        "instituicao_sede": "Instituto de Ciências Matemáticas e de Computação da USP (ICMC/USP)",
        "parceiros_publicos": "Secretaria da Educação do Estado de São Paulo (SEDUC)",
        "responsavel": "Seiji Isotani",
        "processo": "Chamada CCD 2024",
        "resumo": "Soluções baseadas em inteligência artificial ética e centrada no ser humano para apoiar professores e estudantes da educação básica.",
        "link": "https://ccd.fapesp.br/chamada-2024-resultado",
    },
    {
        "titulo": "Cacau 360° — Soluções Inovadoras para o Desenvolvimento Sustentável da Cadeia Produtiva do Cacau em São Paulo",
        "categoria": "Agricultura, Alimentação e Bioeconomia",
        "instituicao_sede": "Núcleo Interdisciplinar de Planejamento Energético da UNICAMP (NIPE/UNICAMP)",
        "parceiros_publicos": "Secretaria de Agricultura e Abastecimento (SAA-SP), Secretaria de Meio Ambiente, Infraestrutura e Logística (SEMIL)",
        "responsavel": "Coordenação Cacau 360° / UNICAMP",
        "processo": "Chamada CCD 2024",
        "resumo": "Sistemas produtivos de cacau em áreas não tradicionais, processos fermentativos e bioprocessos para aproveitamento integral do fruto.",
        "link": "https://ccd.fapesp.br/chamada-2024-resultado",
    },
]

# Lista complementar validada dos 77 CCDs faltantes (https://ccd.fapesp.br/)
CCDS_COMPLEMENTARES_77 = [
    ("Acomodação Sustentável do Crescimento Urbano das Cidades Paulistas", "Infraestrutura, Mobilidade e Cidades", "Instituição Paulista / FAPESP"),
    ("Adapta - Centro de Ciência para o Desenvolvimento de Tecnologias para Seleção Genética da Adaptabilidade", "Agricultura, Alimentação e Bioeconomia", "Instituto de Zootecnia (IZ / SAA-SP)"),
    ("Centro de Agricultura Tropical Sustentável", "Agricultura, Alimentação e Bioeconomia", "ESALQ/USP / IAC"),
    ("C-Liga", "Tecnologia, IA e Transformação Digital", "Instituição Paulista / FAPESP"),
    ("CCD Comunicação Pública e Transformação Digital", "Tecnologia, IA e Transformação Digital", "Instituição Paulista / FAPESP"),
    ("CCD-CITSmart", "Infraestrutura, Mobilidade e Cidades", "Instituição Paulista / FAPESP"),
    ("CCD HIS SP", "Infraestrutura, Mobilidade e Cidades", "Instituição Paulista / FAPESP"),
    ("CCD-EMA (Restauração da Mata Atlântica)", "Energia, Clima e Sustentabilidade", "Instituto de Pesquisas Ambientais (IPA / SEMIL)"),
    ("CCD-ERCF (Energias Renováveis e Combustíveis do Futuro)", "Energia, Clima e Sustentabilidade", "Instituição Paulista / FAPESP"),
    ("CCD-GIEP", "Educação, Inclusão e Políticas Públicas", "Instituição Paulista / FAPESP"),
    ("CCD-MIDEM", "Indústria, Materiais e Economia Circular", "Instituição Paulista / FAPESP"),
    ("CCD-TAAL", "Agricultura, Alimentação e Bioeconomia", "Instituição Paulista / FAPESP"),
    ("CCD-TAEBS", "Energia, Clima e Sustentabilidade", "Instituição Paulista / FAPESP"),
    ("CCD Educação Básica: Aprendizagem e Convivência Escolar", "Educação, Inclusão e Políticas Públicas", "Instituição Paulista / FAPESP"),
    ("CCD Gênero, Mulheres, Vulnerabilidade e Uso de Substâncias Psicoativas", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("CCD Sanidade na Piscicultura", "Agricultura, Alimentação e Bioeconomia", "Instituto de Pesca (IP / SAA-SP)"),
    ("CCD Sustenta Saúde", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("CCD Xenotransplante", "Saúde e Bem-Estar", "USP / Faculdade de Medicina"),
    ("CCDICCs (Indústrias Culturais e Criativas)", "Educação, Inclusão e Políticas Públicas", "Instituição Paulista / FAPESP"),
    ("CCDIP-PcD", "Educação, Inclusão e Políticas Públicas", "Instituição Paulista / FAPESP"),
    ("CCIF-SUS", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("CDT (Doenças Tromboembólicas)", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("CeMEPI-PGE", "Educação, Inclusão e Políticas Públicas", "Procuradoria Geral do Estado (PGE-SP) / FAPESP"),
    ("CEELDIA-SP", "Educação, Inclusão e Políticas Públicas", "Instituição Paulista / FAPESP"),
    ("CeRDI", "Tecnologia, IA e Transformação Digital", "Instituição Paulista / FAPESP"),
    ("CeTA", "Agricultura, Alimentação e Bioeconomia", "Instituição Paulista / FAPESP"),
    ("CeVIVAS - Centro para Vigilância Viral e Avaliação Sorológica", "Saúde e Bem-Estar", "Instituto Butantan"),
    ("CEPoPI", "Educação, Inclusão e Políticas Públicas", "Instituição Paulista / FAPESP"),
    ("CEUCI", "Infraestrutura, Mobilidade e Cidades", "Instituição Paulista / FAPESP"),
    ("CF-MED", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("CIFT", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("CID-SP Emergências", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("CMDTA", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("CONVERGE", "Tecnologia, IA e Transformação Digital", "Instituição Paulista / FAPESP"),
    ("ConeCta-SP", "Tecnologia, IA e Transformação Digital", "Instituição Paulista / FAPESP"),
    ("CORE-HI", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("CP2B - Centro Paulista de Estudos em Biogás e Bioprodutos", "Energia, Clima e Sustentabilidade", "NIPE / UNICAMP"),
    ("CPDVI-SP", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("CePI Raiva", "Saúde e Bem-Estar", "Instituto Pasteur / SES-SP"),
    ("CePISIP", "Educação, Inclusão e Políticas Públicas", "Instituição Paulista / FAPESP"),
    ("CPPLEI", "Educação, Inclusão e Políticas Públicas", "Instituição Paulista / FAPESP"),
    ("CPT-MOBi", "Infraestrutura, Mobilidade e Cidades", "Instituição Paulista / FAPESP"),
    ("CPTEn - Centro Paulista de Estudos da Transição Energética", "Energia, Clima e Sustentabilidade", "UNICAMP"),
    ("CRIAR", "Educação, Inclusão e Políticas Públicas", "Instituição Paulista / FAPESP"),
    ("CROP", "Agricultura, Alimentação e Bioeconomia", "Instituição Paulista / FAPESP"),
    ("Carbono Neutro", "Energia, Clima e Sustentabilidade", "Instituição Paulista / FAPESP"),
    ("Conhecimento ao Vivo", "Educação, Inclusão e Políticas Públicas", "Instituição Paulista / FAPESP"),
    ("FGV Analytics - Centro de Estudos em Analytics e Políticas de Segurança", "Tecnologia, IA e Transformação Digital", "FGV EAESP"),
    ("FGV Analytics 2", "Tecnologia, IA e Transformação Digital", "FGV EAESP"),
    ("FGV Cidades", "Infraestrutura, Mobilidade e Cidades", "FGV EAESP"),
    ("GDA-Zika", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("IA Generativa aplicada à avaliação no Ensino Superior", "Educação, Inclusão e Políticas Públicas", "Instituição Paulista / FAPESP"),
    ("Implementação de Políticas Educacionais", "Educação, Inclusão e Políticas Públicas", "Instituição Paulista / FAPESP"),
    ("In.lab iNovaHC", "Saúde e Bem-Estar", "Hospital das Clínicas (FMUSP)"),
    ("INTEGRA-CD", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("LAPPI-GOVE", "Educação, Inclusão e Políticas Públicas", "Instituição Paulista / FAPESP"),
    ("MAM", "Energia, Clima e Sustentabilidade", "Instituição Paulista / FAPESP"),
    ("Manejo Sustentável de pragas, doenças e plantas daninhas", "Agricultura, Alimentação e Bioeconomia", "Instituto Biológico / IAC"),
    ("Materiais de Mineração para solos arenosos", "Agricultura, Alimentação e Bioeconomia", "Instituição Paulista / FAPESP"),
    ("NeuTroPec", "Agricultura, Alimentação e Bioeconomia", "Instituto de Zootecnia / Embrapa"),
    ("Nutera - Núcleo de Terapia Avançada", "Saúde e Bem-Estar", "Fundação Hemocentro de Ribeirão Preto (FMRP/USP)"),
    ("Observatório de Políticas para o Álcool", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("Observatório Regional de Saúde em doenças de evolução avançada", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("Orientações da PGE-SP", "Educação, Inclusão e Políticas Públicas", "Procuradoria Geral do Estado (PGE-SP)"),
    ("P&D em Sanidade Animal", "Agricultura, Alimentação e Bioeconomia", "Instituto Biológico (IB / SAA-SP)"),
    ("PBIS", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("PITES", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("PROCARNE 60+", "Agricultura, Alimentação e Bioeconomia", "Instituto de Tecnologia de Alimentos (ITAL)"),
    ("PROINTE-SP", "Indústria, Materiais e Economia Circular", "Instituição Paulista / FAPESP"),
    ("Programa multicêntrico com PSMA", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("Segurança Hídrica e Alimentar em Zonas Críticas", "Energia, Clima e Sustentabilidade", "Instituição Paulista / FAPESP"),
    ("Tecvida", "Saúde e Bem-Estar", "Instituição Paulista / FAPESP"),
    ("Centro de Inteligência Analítica em NF-e", "Tecnologia, IA e Transformação Digital", "Secretaria da Fazenda e Planejamento (SEFAZ-SP) / USP"),
    ("Centro de Ciência e Inovação Agropecuária Integrado à Saúde Única", "Agricultura, Alimentação e Bioeconomia", "Instituto Biológico (IB / SAA-SP)"),
]


def _parsear_ccds_markdown(markdown_bruto: str):
    if not markdown_bruto:
        return []
    registros = []
    blocos = re.split(r"(?=Título\s*:)", markdown_bruto)
    for bloco in blocos:
        if "Título:" not in bloco:
            continue
        m_tit = re.search(r"Título\s*:\s*(.+)", bloco)
        m_resp = re.search(r"Responsável\s*:\s*(.+)", bloco)
        m_sede = re.search(r"Instituição-Sede\s*:\s*(.+)", bloco)
        m_parc = re.search(r"Instituição\(ões\)\s*Pública\(s\)\s*Parceira\(s\)\s*:\s*(.+)", bloco)

        titulo = m_tit.group(1).strip() if m_tit else ""
        if not titulo or len(titulo) < 8:
            continue
        responsavel = m_resp.group(1).strip() if m_resp else "Consultar portal FAPESP"
        sede = m_sede.group(1).strip() if m_sede else "Instituição Paulista"
        parceiros = m_parc.group(1).strip() if m_parc else "Órgãos Públicos Parceiros"
        cat = classificar_categoria_oficial_ccd(titulo, parceiros=parceiros)

        registros.append({
            "titulo": titulo,
            "categoria": cat,
            "instituicao_sede": sede,
            "parceiros_publicos": parceiros,
            "responsavel": responsavel,
            "processo": "Chamada CCD / FAPESP",
            "resumo": f"Centro de Ciência para o Desenvolvimento sediado em {sede}, em parceria com {parceiros}.",
            "link": "https://ccd.fapesp.br/chamada-2024-resultado",
        })
    return registros


def _parsear_home_ccd_fapesp(markdown_bruto: str):
    if not markdown_bruto:
        return []
    registros = []
    slugs_ignorados = {
        "", "noticias", "sobre", "contato", "chamadas", "chamada-2024-resultado",
        "documentos", "eventos", "videos", "publicacoes", "equipe", "busca",
    }
    padrao_link = re.compile(r"\[([^\]]{3,220})\]\((https?://ccd\.fapesp\.br/([a-zA-Z0-9\-_]+))/?\)")
    vistos = set()

    for m in padrao_link.finditer(markdown_bruto):
        titulo = m.group(1).strip()
        url_ccd = m.group(2).strip()
        slug = m.group(3).strip().lower()

        if slug in slugs_ignorados or slug.startswith("chamada") or slug.startswith("noticia"):
            continue
        if normalizar_texto(titulo) in {"saiba mais", "leia mais", "acesse", "ver mais", "inicio", "home"}:
            continue
        if slug in vistos:
            continue
        vistos.add(slug)

        cat = classificar_categoria_oficial_ccd(titulo)
        registros.append({
            "titulo": titulo,
            "categoria": cat,
            "instituicao_sede": "Instituição Paulista / FAPESP",
            "parceiros_publicos": "Órgãos Públicos do Estado de São Paulo",
            "responsavel": "Consultar portal oficial ccd.fapesp.br",
            "processo": "Programa CCD / FAPESP",
            "resumo": f"Centro de Ciência para o Desenvolvimento listado no portal oficial da FAPESP ({url_ccd}).",
            "link": url_ccd,
        })
    return registros


def _siglas_ccd(titulo: str) -> set:
    """Extrai siglas tipo CCD-XXX / XXX com dígito, para detectar duplicatas."""
    siglas = set(m.upper() for m in re.findall(r"CCD[- ]([A-Za-z0-9]+)", titulo, re.I))
    siglas |= set(m.upper() for m in re.findall(r"\b([A-Z]{2,}-?[A-Z0-9]*\d[A-Z0-9]*)\b", titulo))
    return siglas


# Lista oficial dos 115 Centros (fonte: "Conheça os 115 Centros", FAPESP/CCD).
# Cada entrada: (título oficial, código da categoria oficial). Centros que aparecem
# em mais de uma área temática foram listados uma única vez.
CCDS_OFICIAIS_115 = [
    ("Adapta - Centro de Ciência para o Desenvolvimento de Tecnologias para Seleção Genética da Adaptabilidade e Sustentabilidade de Bovinos de Corte", "AG"),
    ("BIOTA Síntese - Núcleo de Análise e Síntese de Soluções Baseadas na Natureza", "ENE"),
    ("Cacau 360° - Soluções inovadoras para o desenvolvimento sustentável da cadeia produtiva do cacau em São Paulo", "AG"),
    ("Centro Avançado de Pesquisa Smart B100 (CCD-SB100)", "AG"),
    ("Centro de Ciência para o Desenvolvimento da Aquicultura Integrada para a Produção de Alimentos (AQUAINTEGRA)", "AG"),
    ("Centro de Ciência para o Desenvolvimento e Inovação Agropecuária Integrado à Saúde Única", "SAU"),
    ("Centro de Ciência para o Desenvolvimento em Agricultura Digital (CCD-AD/SemeAr)", "AG"),
    ("Centro de Inovação para a Preservação da Biodiversidade Agrícola e Produção Sustentável", "AG"),
    ("Centro de Inovação para Aumento da Resiliência Agrícola Frente aos Estresses do Clima", "AG"),
    ("Centro de Manejo Sustentável de pragas, doenças e plantas daninhas", "AG"),
    ("Centro de P&D em Sanidade Animal", "AG"),
    ("Centro de Pesquisa de lignina grafitizada para transformação de solos agrícolas e ambientais - C-Liga", "IND"),
    ("Estratégias biotecnológicas e genômicas para qualidade, produtividade e manejo sustentável de citros, café e cana-de-açúcar no Estado de São Paulo (CROP)", "AG"),
    ("Materiais de Mineração para o Aumento da Resiliência de Solos Arenosos aos Impactos das Mudanças Climáticas", "AG"),
    ("Pecuária de Corte em Regiões Tropicais (NeuTroPec)", "AG"),
    ("Acomodação Sustentável do Crescimento Urbano das Cidades Paulistas", "INF"),
    ("CCD - Comunicação Pública e Transformação Digital: Inteligência Artificial, TV 3.0 e Inovação Cidadã para Comunicação de Interesse Público", "TEC"),
    ("CCD Sustentabilidade e Inovação em Infraestrutura Rodoviária - Reciclagem de Pavimentos como Pilar da Descarbonização", "INF"),
    ("CCD-CITSmart: Integração entre Ambientes Promotores de Inovação e Ecossistemas Locais de Inovação", "INF"),
    ("Centro de Ciência para o Desenvolvimento (CCD) - Cidades Resilientes a Inundações", "INF"),
    ("Centro de Ciência para o Desenvolvimento de Habitação de Interesse Social do Estado de São Paulo (CCD HIS SP)", "INF"),
    ("Centro de Ciência para o Desenvolvimento de Sistemas Hidroviários Interiores (HIDROSIS)", "INF"),
    ("Centro de Ciência para o Desenvolvimento de Soluções para os Resíduos Pós-Consumo: Embalagens e Produtos (CCD Circula)", "IND"),
    ("Centro de Ciência para o Desenvolvimento Hidrovias Urbanas", "ENE"),
    ("Centro de Estudos sobre o Urbanismo para o Conhecimento e a Inovação (CEUCI)", "INF"),
    ("Centro de Inovação em Resiliência Urbana e Energética (CIRUE)", "ENE"),
    ("Centro de Pesquisa em Resiliência Urbana e Sustentabilidade", "INF"),
    ("Centro Paulista de Inovação em Serviços de Iluminação Pública (CePISIP)", "ENE"),
    ("Centro Paulista de Integração de Dados para Monitoramento de Eventos Extremos (CePEX)", "ENE"),
    ("FGV Cidades: Centro de Inovação em Políticas Públicas Urbanas", "INF"),
    ("Saneamento e Resiliência Climática (SANEACLIMA)", "ENE"),
    ("CEELDIA-SP - Centro de Ciência para o Desenvolvimento de um Ecossistema Educacional e Laboral Digital, Inclusivo e Acessível no Estado de São Paulo", "EDU"),
    ("Centro de Ciência para o Desenvolvimento da Educação Básica: Aprendizagem e Convivência Escolar", "EDU"),
    ("Centro de Ciência para o Desenvolvimento das Indústrias Culturais e Criativas (CCDICCs)", "EDU"),
    ("Centro de Ciência para o Desenvolvimento de Inteligência Artificial na Educação Básica (CCD-IAEdu)", "EDU"),
    ("Centro de Ciência para o Desenvolvimento em Inteligência Artificial Generativa Aplicada ao Processo de Avaliação no Ensino Superior", "EDU"),
    ("Centro de Ciência para o Desenvolvimento: Inteligência Artificial para Matemática e Aprendizagem Inovadora (CCD IAMAI)", "EDU"),
    ("Centro de Estudos em Implementação de Políticas Educacionais", "EDU"),
    ("Centro de Inclusão e Acessibilidade por meio da Tecnologia (CIATec)", "EDU"),
    ("Centro de Pesquisa e Orientação sobre Deficiência Visual (CPODV)", "EDU"),
    ("Centro de Tecnologia Assistiva e Inclusão Escolar (CTAIE)", "EDU"),
    ("Desenvolvimento de Tecnologia Assistiva para a Educação Bilíngue de Surdos (CCD-TAEBS)", "EDU"),
    ("Centro de Ciência de Dados para Estatísticas Públicas (CCDEP)", "TEC"),
    ("Centro de Ciência e Desenvolvimento: Procuradoria, Inovação e Tecnologia - São Paulo (PROINTE-SP)", "EDU"),
    ("Centro de Ciência para o Desenvolvimento da Gestão Intergovernamental e Educação Pública (CCD-GIEP)", "EDU"),
    ("Centro de Ciência para o Desenvolvimento em Saúde Hidrossanitária e Qualidade de Vida (CCD - SHQV)", "SAU"),
    ("Centro de Evidências e Governança para Políticas Públicas de Inovação (CEPoPI) / Arquiteturas de Evidências e Governança de Políticas de Inovação Interfederativa em Regiões Metropolitanas", "EDU"),
    ("Centro de Excelência em IA SP GOV (IA4GOV)", "TEC"),
    ("Centro de IA e Gestão Pública (CIA-GP)", "TEC"),
    ("Centro de Inovação e Soluções para Transição Energética em Municípios (CISTEM)", "ENE"),
    ("Centro de Inteligência Analítica em NF-e: Auditoria e Compliance Fiscal", "TEC"),
    ("Centro de Pesquisa Aplicada em Sustentabilidade Hídrica e Gestão de Recursos Ambientais (CEHIGERA)", "ENE"),
    ("Centro de Pesquisas em Direito e Avaliação de Tecnologias em Saúde (DATS)", "SAU"),
    ("Centro Multidisciplinar de Estratégia, Pesquisa e Inovação da Procuradoria Geral do Estado de São Paulo (CeMEPI-PGE)", "EDU"),
    ("Centro Paulista de Estudos da Transição Energética (CPTEn)", "ENE"),
    ("Centros de Ciência para o Desenvolvimento Cenas Abertas de Uso de Drogas", "SAU"),
    ("Conectando Dados, Transformando São Carlos (IntegraSanca)", "TEC"),
    ("CONVERGE - Centro de Ciência para o Desenvolvimento de Soluções Digitais Colaborativas de Convergência de Documentos e Ações Culturais-Criativas Dedicadas ao Patrimônio Histórico e Cultural do Estado de São Paulo", "TEC"),
    ("Orientações da PGE-SP e sua Aplicação pela Gestão Pública Paulista", "EDU"),
    ("Projeto CID-SP EMERGÊNCIAS: Centro de Inteligência de Dados em Saúde Pública", "SAU"),
    ("Restauração de vegetação nativa na Mata Atlântica pela combinação estratégica de medidas obrigatórias e compromissos voluntários (CCD-EMA)", "ENE"),
    ("Centro de Ciência para o Desenvolvimento - Tecnologia Assistiva e Acessibilidade em Libras (CCD-TAAL)", "EDU"),
    ("Centro de Pesquisa e Inovação em Equidade, Educação Física Inclusiva e Esporte Paralímpico", "EDU"),
    ("Centro de Tecnologias Assistivas para as Atividades da Vida Diária (Tecvida)", "SAU"),
    ("Centro Multidisciplinar para o Desenvolvimento de Tecnologia Assistiva (CMDTA)", "SAU"),
    ("Centro Multiprofissional de Estudos Paralímpico e Paradesportivo (CMEPP)", "EDU"),
    ("Inclusão Produtiva da Pessoa com Deficiência: CCDIP-PcD", "EDU"),
    ("Núcleo de Pesquisa em Manufatura Aditiva de Metais (MAM)", "IND"),
    ("Centro de Ciência para o Desenvolvimento Carbono Neutro", "ENE"),
    ("Centro de Ciência para o Desenvolvimento: Cetras Universitário - CEMPAS (Centro de Medicina e Pesquisa em Animais Selvagens)", "SAU"),
    ("Centro de Estudos e Proteção das Abelhas (CEPA)", "AG"),
    ("Centro para Segurança Hídrica e Alimentar em Zonas Críticas", "AG"),
    ("Centro Paulista de Estudos em Biogás e Bioprodutos (CP2B)", "ENE"),
    ("Integração Inteligente e Sistêmica de Dados para o Monitoramento e Avaliação de Políticas Públicas de Descarbonização no Setor de Transporte Rodoviário - CPT-MOBi: Centro Paulista de Inteligência Estratégica para a Descarbonização do Transporte Rodoviário", "INF"),
    ("BioForti na Saúde (BFS)", "SAU"),
    ("CCD - Sustenta Saúde - Centro de Ciência para o Desenvolvimento de Estratégias de Modernização Tecnológica e Eficiência em Infraestrutura Médica Hospitalar no Estado de São Paulo", "SAU"),
    ("Centro Avançado para o Desenvolvimento de Pesquisas Clínicas ARO-HCFMUSP", "SAU"),
    ("Centro de Ciência e Inovação dos Cuidados em Fonoaudiologia Aplicados ao SUS (CCIF-SUS)", "SAU"),
    ("Centro de Ciência para o Desenvolvimento de Modelos Inteligentes no SUS para o Tratamento de Pessoas com Demência (CCD-MIDEM)", "SAU"),
    ("Centro de Ciência para o Desenvolvimento em Xenotransplante", "SAU"),
    ("Centro de Ciência para o Desenvolvimento: Observatório de Políticas para o Álcool", "SAU"),
    ("Centro de Ciência Translacional e Desenvolvimento de Biofármacos", "SAU"),
    ("Centro de Ciência, Tecnologia e Desenvolvimento para inovação em Medicina e Saúde: In.lab.iNovaHC FMUSP", "SAU"),
    ("Centro de Doenças Tromboembólicas (CDT)", "SAU"),
    ("Centro de Inovação em Funcionalidade e Tecnologia Robótica (CIFT)", "SAU"),
    ("Centro de Pesquisa e Desenvolvimento em Imunobiológicos (CeRDI)", "SAU"),
    ("Centro de Pesquisa, Diagnóstico e Vigilância Integrada de Doenças Infecciosas - SP (CPDVI-SP)", "SAU"),
    ("Centro de Produção e Imunobiológicos - Vacina da Raiva (CePI - Raiva)", "SAU"),
    ("Centro de Robótica para Inclusão, Autonomia e Reabilitação (CRIAR)", "SAU"),
    ("Centro de Tecnologia em Arbovírus - CeTA", "SAU"),
    ("Centro para Ciência do Desenvolvimento (CCD): Gênero, Mulheres, Vulnerabilidade e Uso de Substâncias Psicoativas", "SAU"),
    ("Centro para Observatório e Pesquisa em Inteligência Hospitalar (CORE-HI)", "SAU"),
    ("Centro para Vigilância Viral e Avaliação Sorológica (CeVIVAS)", "SAU"),
    ("CF-MED: Validação Clínica de Biossensores Point-of-Care para Detecção de Resistência Antimicrobiana: Estudo de Impacto no SUS", "SAU"),
    ("Controle do Câncer no Estado de São Paulo (ConeCta-SP)", "SAU"),
    ("Grupo para Desenvolvimento Avançado - Vacina de Zika (GDA-Zika)", "SAU"),
    ("INTEGRA-CD - Centro de Inovação e Integração do Cuidado em Câncer Digestivo", "SAU"),
    ("Núcleo de Terapia Avançada (Nutera)", "SAU"),
    ("Observatório Regional de Saúde em doenças de evolução avançada e cuidados paliativos", "SAU"),
    ("Plataforma de Inovação Tecnológica para Emergências em Saúde (PITES)", "SAU"),
    ("Programa multicêntrico utilizando radioligantes de PSMA para o diagnóstico e terapia de pacientes com câncer de próstata", "SAU"),
    ("Saúde mental de adolescentes e jovens estudantes de música: Um estudo misto no Guri e Escola de Música do Estado de São Paulo/Emesp - Tom Jobim", "SAU"),
    ("Centro de Agricultura Tropical Sustentável: Ciência, Biodiversidade e Inovação para a Agricultura Sustentável, Integrando as Dimensões Social, Ambiental e Econômica para a Segurança Alimentar e o Fortalecimento das Cadeias Produtivas", "AG"),
    ("Centro de Ciência para o Desenvolvimento em Sanidade na Piscicultura", "AG"),
    ("Núcleo de Pesquisa Pescado para Saúde", "AG"),
    ("Plataforma Biotecnológica Integrada de Ingredientes Saudáveis (PBIS)", "AG"),
    ("PROCARNE 60 + Centro Integrado de Ciência, Tecnologia e Inovação em Produtos Cárneos para Longevidade Saudável", "AG"),
    ("Centro de Estudos em Analytics e Inteligência Territorial para Políticas de Segurança - FGV Analytics 2", "TEC"),
    ("Centro de Estudos em Analytics e Políticas de Segurança - FGV Analytics", "TEC"),
    ("Centro de Pesquisa e Desenvolvimento sobre Conhecimento ao Vivo", "TEC"),
    ("Centro de Ciência para o Desenvolvimento de Tecnologias para Captura e Armazenamento de CO2 da Indústria Sucroenergética", "ENE"),
    ("Centro de Ciência para o Desenvolvimento do Etanol - CCD Etanol", "ENE"),
    ("Centro de Ciências para o Desenvolvimento em Energias Renováveis e Combustíveis do Futuro (CCD-ERCF)", "ENE"),
    ("Centro Paulista de Planejamento Energético Integrado - CPPLEI", "ENE"),
    ("Laboratório de Programas e Projetos Integrados para a Governança Energética Municipal: LAPPI-GOVE", "ENE"),
]

CODIGO_CATEGORIA_CCD = {
    "AG": "Agricultura, Alimentação e Bioeconomia",
    "SAU": "Saúde e Bem-Estar",
    "ENE": "Energia, Clima e Sustentabilidade",
    "INF": "Infraestrutura, Mobilidade e Cidades",
    "TEC": "Tecnologia, IA e Transformação Digital",
    "EDU": "Educação, Inclusão e Políticas Públicas",
    "IND": "Indústria, Materiais e Economia Circular",
}


def _encontrar_fonte_ccd(titulo: str, fontes: list):
    """Acha o registro de origem (catálogo base/complementar) do mesmo centro, por título normalizado ou sigla."""
    chave = _normalizar_chave_fapesp(titulo)[:65]
    for f in fontes:
        if _normalizar_chave_fapesp(f["titulo"])[:65] == chave:
            return f
    sig = _siglas_ccd(titulo)
    if sig:
        for f in fontes:
            if sig & _siglas_ccd(f["titulo"]):
                return f
    return None


def _fontes_enriquecimento_ccd():
    fontes = [item.copy() for item in CATALOGO_BASE_CCDS_FAPESP]
    for tit, cat, sede in CCDS_COMPLEMENTARES_77:
        fontes.append({
            "titulo": tit,
            "categoria": cat,
            "instituicao_sede": sede,
            "parceiros_publicos": "Órgãos Públicos Parceiros / Governo de SP",
            "responsavel": "Consultar portal ccd.fapesp.br",
            "processo": "Programa CCD / FAPESP",
            "resumo": "",
            "link": "https://ccd.fapesp.br/",
        })
    return fontes


@st.cache_data(ttl=86400, show_spinner=False)
def carregar_ccds_fapesp():
    agora_br = datetime.now(FUSO_BRASILIA).strftime("%d/%m/%Y às %H:%M")
    fontes = _fontes_enriquecimento_ccd()

    # A lista oficial de 115 centros define o conjunto. Cada um é enriquecido com
    # sede, parceiros, responsável e link quando há dados disponíveis.
    itens_map = {}
    for titulo, cod in CCDS_OFICIAIS_115:
        categoria = CODIGO_CATEGORIA_CCD[cod]
        base = _encontrar_fonte_ccd(titulo, fontes) or {}
        itens_map[_normalizar_chave_fapesp(titulo)[:65]] = {
            "titulo": titulo,
            "categoria": categoria,
            "instituicao_sede": base.get("instituicao_sede", "Instituição Paulista / FAPESP"),
            "parceiros_publicos": base.get("parceiros_publicos", "Órgãos Públicos Parceiros / Governo de SP"),
            "responsavel": base.get("responsavel", "Consultar portal ccd.fapesp.br"),
            "processo": base.get("processo", "Programa CCD / FAPESP"),
            "resumo": base.get("resumo") or "",
            "link": base.get("link", "https://ccd.fapesp.br/"),
        }

    fonte_origem = "Portal Oficial CCD/FAPESP (ccd.fapesp.br)"
    try:
        api_key = st.secrets.get("TAVILY_API_KEY", os.environ.get("TAVILY_API_KEY", ""))
    except Exception:
        api_key = os.environ.get("TAVILY_API_KEY", "")

    if api_key and api_key != "SUA_CHAVE_TAVILY_AQUI":
        try:
            client = TavilyClient(api_key=api_key)
            extracao = client.extract(urls=["https://ccd.fapesp.br/", "https://ccd.fapesp.br/chamada-2024-resultado"])
            for res in extracao.get("results", []):
                url_res = res.get("url") or ""
                raw_md = res.get("raw_content", "")
                extraidos = (
                    _parsear_home_ccd_fapesp(raw_md)
                    if url_res.rstrip("/") == "https://ccd.fapesp.br"
                    else _parsear_ccds_markdown(raw_md)
                )
                for item_ext in extraidos:
                    # Só enriquece centros já na lista oficial; nunca adiciona novos.
                    alvo = itens_map.get(_normalizar_chave_fapesp(item_ext["titulo"])[:65])
                    if alvo is None:
                        continue
                    if item_ext["instituicao_sede"] and "Paulista" not in item_ext["instituicao_sede"]:
                        alvo["instituicao_sede"] = item_ext["instituicao_sede"]
                    if item_ext["parceiros_publicos"] and "Parceiros" not in item_ext["parceiros_publicos"]:
                        alvo["parceiros_publicos"] = item_ext["parceiros_publicos"]
                    if item_ext["responsavel"] and "Consultar" not in item_ext["responsavel"]:
                        alvo["responsavel"] = item_ext["responsavel"]
                    if item_ext.get("link") and item_ext["link"] != "https://ccd.fapesp.br/":
                        alvo["link"] = item_ext["link"]
            fonte_origem = "Sincronizado ao vivo com https://ccd.fapesp.br/"
        except Exception:
            pass

    linhas = []
    for idx, item in enumerate(sorted(itens_map.values(), key=lambda x: normalizar_texto(x["titulo"])), start=1):
        sede_geo = resolver_sede_ccd(item["instituicao_sede"], item["titulo"])
        linhas.append({
            "ID": idx,
            "Título": item["titulo"],
            "Categoria": item["categoria"],
            "Instituição-Sede": item["instituicao_sede"],
            "Município": sede_geo["municipio"],
            "Endereço": sede_geo["endereco"],
            "Parceiros Públicos": item["parceiros_publicos"],
            "Responsável": item["responsavel"],
            "Processo": item["processo"],
            "Resumo": item["resumo"],
            "Link": item["link"],
            "Lat": sede_geo["lat"],
            "Lon": sede_geo["lon"],
        })

    df_ccd = pd.DataFrame(linhas)
    if not df_ccd.empty:
        df_ccd = aplicar_dispersao_sobreposicao(df_ccd, raio_graus=0.0014)
    return df_ccd, agora_br, fonte_origem

# Higieniza artefatos de quebra de página do PDF nos textos dos verbetes
def limpar_texto_verbete(txt):
    if not isinstance(txt, str):
        return ""
    txt = re.sub(r"\s*\d+\s*DICIONÁRIO DO FOMENTO À INOVAÇÃO NO BRASIL\s*\d+\s*", " ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt

# Carrega e higieniza a lista de verbetes de data/verbetes.json
@st.cache_data(ttl=300)
def carregar_verbetes_json(caminho_json):
    if not os.path.exists(caminho_json):
        return None
    try:
        with open(caminho_json, "r", encoding="utf-8") as f:
            dados = json.load(f)
        return processar_lista_verbetes(dados)
    except Exception:
        return None

def processar_lista_verbetes(dados_brutos):
    if not isinstance(dados_brutos, list):
        return []
    lista_limpa = []
    for item in dados_brutos:
        if not isinstance(item, dict):
            continue
        verbete = limpar_texto_verbete(item.get("verbete", ""))
        definicao = limpar_texto_verbete(item.get("definicao", ""))
        referencia = limpar_texto_verbete(item.get("referencia", ""))
        if not verbete or not definicao:
            continue
        primeira_letra = normalizar_texto(verbete)[:1].upper()
        if not primeira_letra or not primeira_letra.isalpha():
            primeira_letra = "#"
        lista_limpa.append({
            "verbete": verbete,
            "definicao": definicao,
            "referencia": referencia,
            "letra": primeira_letra,
        })
    lista_limpa.sort(key=lambda x: normalizar_texto(x["verbete"]))
    return lista_limpa

# Formata a referência transformando URLs em links clicáveis seguros
def formatar_referencia_html(ref_txt):
    if not ref_txt:
        return ""
    partes = re.split(r"(https?://[^\s<>\"']+)", ref_txt)
    resultado = []
    for parte in partes:
        if parte.startswith(("http://", "https://")):
            url_limpa = parte.rstrip(".,;)")
            sufixo = parte[len(url_limpa):]
            url_esc = html.escape(url_limpa, quote=True)
            resultado.append(
                f'<a href="{url_esc}" target="_blank" rel="noopener noreferrer" '
                f'style="color:#005f73; font-weight:600; text-decoration:underline; word-break:break-all;">'
                f'{html.escape(url_limpa)}</a>{html.escape(sufixo)}'
            )
        else:
            resultado.append(html.escape(parte))
    return "".join(resultado)

# Extrai todas as datas DD/MM/AAAA de um texto de prazo
def extrair_datas_prazo(texto_prazo: str):
    datas_encontradas = []
    for d_str in re.findall(r"\b(\d{2}/\d{2}/\d{4})\b", texto_prazo or ""):
        try:
            datas_encontradas.append(datetime.strptime(d_str, "%d/%m/%Y").date())
        except ValueError:
            continue
    return datas_encontradas

# Separa cada chamada individual da página da FAPESP e filtra somente inscrições abertas na data de acesso
def parsear_chamadas_fapesp(markdown_bruto: str, data_hoje, url_origem: str = "https://fapesp.br/2185/chamadas-de-propostas-2026"):
    if not markdown_bruto:
        return []

    linhas = [ln.strip() for ln in markdown_bruto.splitlines() if ln.strip()]
    blocos = []
    bloco_atual = []

    for ln in linhas:
        ln_limpa = re.sub(r"^[#*\-\s]+", "", ln).strip()
        if re.match(r"^Chamada\s+(?:de\s+Propostas\s+)?FAPESP\s+\d+/\d{4}", ln_limpa, flags=re.IGNORECASE):
            if len(bloco_atual) > 1:
                titulo_anterior = bloco_atual.pop()
                blocos.append(bloco_atual)
                bloco_atual = [titulo_anterior, ln_limpa]
            else:
                bloco_atual.append(ln_limpa)
        else:
            bloco_atual.append(ln_limpa)

    if bloco_atual:
        blocos.append(bloco_atual)

    editais_abertos = []
    titulos_vistos = set()

    for bloco in blocos:
        idx_cod = next(
            (idx for idx, txt in enumerate(bloco) if re.match(r"^Chamada\s+(?:de\s+Propostas\s+)?FAPESP\s+\d+/\d{4}", txt, flags=re.IGNORECASE)),
            None,
        )
        if idx_cod is None:
            continue

        titulo_raw = bloco[idx_cod - 1] if idx_cod > 0 else bloco[idx_cod]
        m_link = re.search(r"\[([^\]]+)\]\((https?://[^\)]+)\)", titulo_raw)
        if m_link:
            titulo = m_link.group(1).strip()
            link_direto = m_link.group(2).strip()
        else:
            titulo = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", titulo_raw).strip()
            link_direto = url_origem

        codigo_chamada = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", bloco[idx_cod]).strip()
        prazo_texto = ""
        apoio_texto = "FAPESP"
        descricao_partes = []
        bloco_encerrado = False

        for txt in bloco[idx_cod + 1:]:
            txt_sem_md = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", txt).strip()
            if not txt_sem_md:
                continue
            t_norm = normalizar_texto(txt_sem_md)

            if any(k in t_norm for k in ["inscricoes encerradas", "chamada encerrada", "prazo encerrado", "submissao encerrada"]):
                bloco_encerrado = True
                break

            if any(k in t_norm for k in ["data limite", "data-limite", "prazo final", "prazos para recebimento", "submissao", "inscricoes ate", "fluxo continuo"]):
                prazo_texto = txt_sem_md
            elif t_norm.startswith("apoio:"):
                apoio_texto = txt_sem_md.split(":", 1)[1].strip()
            else:
                if link_direto == url_origem:
                    m_sub = re.search(r"\((https?://[^\)]+)\)", txt)
                    if m_sub:
                        link_direto = m_sub.group(1).strip()
                if len(txt_sem_md) > 25:
                    descricao_partes.append(txt_sem_md)

        if bloco_encerrado:
            continue

        datas_prazo = extrair_datas_prazo(prazo_texto)
        if not datas_prazo:
            datas_prazo = extrair_datas_prazo(" ".join(descricao_partes))
        eh_fluxo_continuo = "fluxo continuo" in normalizar_texto(f"{prazo_texto} {' '.join(descricao_partes)}")

        # Filtra estritamente chamadas vigentes na data de acesso
        if datas_prazo:
            if max(datas_prazo) < data_hoje:
                continue
        elif not eh_fluxo_continuo:
            continue

        chave_dedup = normalizar_texto(f"{codigo_chamada}_{titulo}")[:80]
        if chave_dedup in titulos_vistos:
            continue
        titulos_vistos.add(chave_dedup)

        editais_abertos.append({
            "Título": titulo,
            "Chamada": codigo_chamada,
            "Prazo": prazo_texto or ("Fluxo contínuo" if eh_fluxo_continuo else f"Vigente até {max(datas_prazo).strftime('%d/%m/%Y')}"),
            "Data_Ordenacao": min([d for d in datas_prazo if d >= data_hoje], default=datetime(2099, 12, 31).date()),
            "Descrição": " ".join(descricao_partes).strip(),
            "Apoio": apoio_texto,
            "Escopo": "São Paulo",
            "Link Oficial": link_direto,
        })

    editais_abertos.sort(key=lambda x: x["Data_Ordenacao"])
    return editais_abertos

# Busca dinâmica de editais e programas em aberto via Tavily (cache de 24 horas)
@st.cache_data(ttl=86400, show_spinner=False)
def buscar_editais_atualizados(escopo: str, termo_extra: str = ""):
    try:
        api_key = st.secrets.get("TAVILY_API_KEY", os.environ.get("TAVILY_API_KEY", ""))
    except Exception:
        api_key = os.environ.get("TAVILY_API_KEY", "")

    if not api_key or api_key == "SUA_CHAVE_TAVILY_AQUI":
        return None, ""

    client = TavilyClient(api_key=api_key)
    agora_br = datetime.now(FUSO_BRASILIA)
    hoje_br = agora_br.date()
    registros = []

    if escopo == "São Paulo":
        url_fapesp_preferencial = "https://fapesp.br/2185/chamadas-de-propostas-2026"
        extracao = client.extract(urls=[url_fapesp_preferencial, "https://fapesp.br/chamadas/"])
        codigos_vistos = set()

        # Prioriza os resultados vindos da página de Chamadas de Propostas 2026
        resultados_ordenados = sorted(
            extracao.get("results", []),
            key=lambda r: 0 if "2185/chamadas-de-propostas-2026" in (r.get("url") or "") else 1,
        )

        for item in resultados_ordenados:
            url_item = item.get("url") or url_fapesp_preferencial
            raw_content = item.get("raw_content", "")
            for ed in parsear_chamadas_fapesp(raw_content, hoje_br, url_origem=url_item):
                chave_ed = normalizar_texto(f"{ed['Chamada']}_{ed['Título']}")[:80]
                if chave_ed not in codigos_vistos:
                    codigos_vistos.add(chave_ed)
                    registros.append(ed)
    else:
        ano_atual = agora_br.year
        resposta = client.search(
            query=f"chamada pública edital inscrições abertas data limite submissão {ano_atual} FINEP CNPq InovAtiva {termo_extra}",
            search_depth="advanced",
            max_results=10,
            include_domains=["finep.gov.br", "gov.br", "inovativa.online", "cnpq.br"],
        )
        for item in resposta.get("results", []):
            titulo = (item.get("title") or "").strip()
            conteudo = (item.get("content") or "").strip()
            if any(k in normalizar_texto(f"{titulo} {conteudo}") for k in ["inscricoes encerradas", "edital encerrado", "prazo encerrado"]):
                continue
            datas = extrair_datas_prazo(conteudo)
            if not datas or max(datas) < hoje_br:
                continue
            prazo_str = f"Inscrições abertas até {max(datas).strftime('%d/%m/%Y')}"
            registros.append({
                "Título": titulo,
                "Chamada": "Chamada Nacional",
                "Prazo": prazo_str,
                "Data_Ordenacao": min([d for d in datas if d >= hoje_br], default=datetime(2099, 12, 31).date()),
                "Descrição": conteudo[:320] + ("..." if len(conteudo) > 320 else ""),
                "Apoio": "Governo Federal / Agências Nacionais",
                "Escopo": "Nacional",
                "Link Oficial": item.get("url", ""),
            })

    df_res = pd.DataFrame(registros)

    if not df_res.empty and termo_extra.strip():
        t_norm = normalizar_texto(termo_extra)
        mask = df_res.apply(
            lambda r: t_norm in normalizar_texto(f"{r['Título']} {r['Chamada']} {r['Descrição']} {r['Apoio']}"),
            axis=1,
        )
        df_res = df_res[mask].reset_index(drop=True)

    return df_res, agora_br.strftime("%d/%m/%Y às %H:%M")

# Padroniza o rótulo de exibição da categoria no formato institucional
def formatar_categoria_exibicao(cat):
    if not isinstance(cat, str):
        cat = str(cat) if pd.notna(cat) else ""
    cat_limpa = cat.strip()
    if not cat_limpa:
        return ""
    c_norm = normalizar_texto(cat_limpa)
    if "parque" in c_norm:
        return "Parques Tecnológicos"
    if "centro de inov" in c_norm or "centros de inov" in c_norm:
        return "Centros de Inovação"
    if "incubadora" in c_norm:
        return "Incubadoras"
    if "hub" in c_norm or "conex" in c_norm:
        return "Centros de Conexão"
    if "aceleradora" in c_norm:
        return "Aceleradoras"
    return "Outros Formatos"

# Formata percentual no padrão brasileiro (ex: 31,5% ou 12%)
def formatar_percentual_ptbr(valor):
    arredondado = round(float(valor), 1)
    if arredondado == int(arredondado):
        return f"{int(arredondado)}%"
    return f"{arredondado:.1f}%".replace(".", ",")

# Retorna ícone SVG de linha simples para os cards de formato da Visão Geral
def obter_icone_formato_spai(tipo_formato, cor="#005f73", tamanho=24):
    props = f'width="{tamanho}" height="{tamanho}" viewBox="0 0 24 24" fill="none" stroke="{cor}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"'
    if tipo_formato == "parque":
        return (
            f'<svg {props}>'
            f'<path d="M3 21h18"/>'
            f'<path d="M5 21V8l6-3v16"/>'
            f'<path d="M11 11h6v10"/>'
            f'<path d="M8 10h.01"/><path d="M8 14h.01"/><path d="M14 15h.01"/>'
            f'<circle cx="19" cy="9" r="2.5"/>'
            f'<path d="M19 11.5V21"/>'
            f'</svg>'
        )
    if tipo_formato == "incubadora":
        return (
            f'<svg {props}>'
            f'<rect x="4" y="3" width="16" height="18" rx="2"/>'
            f'<path d="M9 21v-4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v4"/>'
            f'<path d="M8 7h2"/><path d="M14 7h2"/>'
            f'<path d="M8 11h2"/><path d="M14 11h2"/>'
            f'</svg>'
        )
    if tipo_formato == "centro_inovacao":
        return (
            f'<svg {props}>'
            f'<circle cx="12" cy="12" r="3"/>'
            f'<circle cx="5" cy="6" r="2"/>'
            f'<circle cx="19" cy="6" r="2"/>'
            f'<circle cx="5" cy="18" r="2"/>'
            f'<circle cx="19" cy="18" r="2"/>'
            f'<path d="M6.7 7.3 9.8 10.2"/>'
            f'<path d="M17.3 7.3 14.2 10.2"/>'
            f'<path d="M6.7 16.7 9.8 13.8"/>'
            f'<path d="M17.3 16.7 14.2 13.8"/>'
            f'</svg>'
        )
    if tipo_formato == "distrito":
        return (
            f'<svg {props}>'
            f'<polygon points="3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21"/>'
            f'<line x1="9" y1="3" x2="9" y2="18"/>'
            f'<line x1="15" y1="6" x2="15" y2="21"/>'
            f'</svg>'
        )
    return ""

# Retorna ícone SVG minimalista de acordo com o tema da Vertical ou Segmento
def obter_icone_svg(categoria, cor="#005f73", tamanho=26):
    cat_norm = normalizar_texto(categoria)
    props = f'width="{tamanho}" height="{tamanho}" viewBox="0 0 24 24" fill="none" stroke="{cor}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'

    if cat_norm == "outros":
        return f'<svg {props}><circle cx="12" cy="12" r="1.5" fill="{cor}"/><circle cx="19" cy="12" r="1.5" fill="{cor}"/><circle cx="5" cy="12" r="1.5" fill="{cor}"/></svg>'
    if any(k in cat_norm for k in ["saude", "vida", "bem-estar", "bem estar", "medic", "farma", "hospital"]):
        return f'<svg {props}><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/><path d="M3.22 12H9.5l.5-1 2 4.5 2-7 1.5 3.5h5.27"/></svg>'
    if any(k in cat_norm for k in ["agro", "aliment", "bioeconomia", "rural", "agric", "florest"]):
        return f'<svg {props}><path d="M7 20h10"/><path d="M10 20c5.5-2.5.8-6.4 3-10"/><path d="M9.5 9.4c1.1.8 1.8 2.2 2.3 3.7-2 .4-3.5.4-4.8-.3-1.2-.6-2.3-1.9-3-4.2 2.8-.5 4.4 0 5.5.8z"/><path d="M14.1 6a7 7 0 0 0-1.1 4c1.9-.1 3.3-.6 4.3-1.4 1-1 1.6-2.3 1.7-4.6-2.7.1-4 1-4.9 2z"/></svg>'
    if any(k in cat_norm for k in ["industr", "manufatura", "materiais", "quimic", "metal", "mecan"]):
        return f'<svg {props}><path d="M2 20a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8l-7 5V8l-7 5V4a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2Z"/><path d="M17 18h1"/><path d="M12 18h1"/><path d="M7 18h1"/></svg>'
    if any(k in cat_norm for k in ["energia", "clima", "sustentab", "ambient", "solar", "limpa", "verde"]):
        return f'<svg {props}><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>'
    if any(k in cat_norm for k in ["educa", "ciencia", "publico", "ensino", "governo", "social"]):
        return f'<svg {props}><path d="M21.42 10.922a1 1 0 0 0-.019-1.838L12.83 5.18a2 2 0 0 0-1.66 0L2.6 9.08a1 1 0 0 0 0 1.832l8.57 3.908a2 2 0 0 0 1.66 0z"/><path d="M22 10v6"/><path d="M6 12.5V16a6 3 0 0 0 12 0v-3.5"/></svg>'
    if any(k in cat_norm for k in ["inteligencia artificial", "ia ", " ia", "dados", "big data", "computa", "algoritm"]):
        return f'<svg {props}><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M15 2v2"/><path d="M15 20v2"/><path d="M2 15h2"/><path d="M2 9h2"/><path d="M20 15h2"/><path d="M20 9h2"/><path d="M9 2v2"/><path d="M9 20v2"/></svg>'
    if any(k in cat_norm for k in ["tecnologia", "digital", "software", "tic", "sistema", "cloud", "nuvem", "web"]):
        return f'<svg {props}><path d="M20 16V7a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v9m16 0H4m16 0 1.28 2.55a1 1 0 0 1-.9 1.45H3.62a1 1 0 0 1-.9-1.45L4 16"/></svg>'
    if any(k in cat_norm for k in ["infraestrutura", "logistica", "mobilidade", "transport", "cidade", "urbana"]):
        return f'<svg {props}><path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/></svg>'
    if any(k in cat_norm for k in ["defesa", "seguranca", "espaco", "aero", "ciber"]):
        return f'<svg {props}><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/></svg>'
    if any(k in cat_norm for k in ["financ", "seguro", "econom", "fintech", "banco", "credito"]):
        return f'<svg {props}><line x1="3" x2="21" y1="22" y2="22"/><line x1="6" x2="6" y1="18" y2="11"/><line x1="10" x2="10" y1="18" y2="11"/><line x1="14" x2="14" y1="18" y2="11"/><line x1="18" x2="18" y1="18" y2="11"/><polygon points="12 2 20 7 4 7"/></svg>'
    if any(k in cat_norm for k in ["biotecnologia", "genet", "biolog", "nano", "atom"]):
        return f'<svg {props}><circle cx="12" cy="12" r="1"/><path d="M20.2 20.2c2.04-2.03.02-7.36-4.5-11.9-4.54-4.52-9.87-6.54-11.9-4.5-2.04 2.03-.02 7.36 4.5 11.9 4.54 4.52 9.87 6.54 11.9 4.5Z"/><path d="M15.7 15.7c4.52-4.54 6.54-9.87 4.5-11.9-2.03-2.04-7.36-.02-11.9 4.5-4.52 4.54-6.54 9.87-4.5 11.9 2.03 2.04 7.36.02 11.9-4.5Z"/></svg>'
    if any(k in cat_norm for k in ["iot", "internet das coisas", "conectiv", "telecom", "sensor"]):
        return f'<svg {props}><path d="M12 20h.01"/><path d="M2 8.82a15 15 0 0 1 20 0"/><path d="M5 12.859a10 10 0 0 1 14 0"/><path d="M8.5 16.429a5 5 0 0 1 7 0"/></svg>'
    if any(k in cat_norm for k in ["robot", "automa", "hardware", "eletron"]):
        return f'<svg {props}><path d="M12 8V4H8"/><rect width="16" height="12" x="4" y="8" rx="2"/><path d="M2 14h2"/><path d="M20 14h2"/><path d="M15 13v2"/><path d="M9 13v2"/></svg>'
    if any(k in cat_norm for k in ["varejo", "comerc", "consumo", "mercado", "negocio"]):
        return f'<svg {props}><path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4Z"/><path d="M3 6h18"/><path d="M16 10a4 4 0 0 1-8 0"/></svg>'

    return f'<svg {props}><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>'

# Função para ordenar a lista de categorias na ordem institucional padronizada
def ordenar_categorias_prioritarias(lista_cats):
    ordem_padrao = {
        "Parques Tecnológicos": 0,
        "Centros de Inovação": 1,
        "Incubadoras": 2,
        "Centros de Conexão": 3,
        "Aceleradoras": 4,
        "Outros Formatos": 5,
    }
    return sorted(lista_cats, key=lambda c: (ordem_padrao.get(c, 999), c))

# Configuração da Página
st.set_page_config(
    page_title="SPAI - Ambientes de Inovação SP",
    page_icon=CAMINHO_CTI if os.path.exists(CAMINHO_CTI) else "🏛️",
    layout="wide"
)

# Configuração para desativar aviso de tradução e definir o idioma como pt-BR
st.markdown("""
    <script>
        var doc = window.parent.document.documentElement;
        doc.setAttribute('lang', 'pt-BR');
        
        var head = window.parent.document.getElementsByTagName('head')[0];
        if (!window.parent.document.querySelector('meta[name="google"]')) {
            var meta = window.parent.document.createElement('meta');
            meta.name = 'google';
            meta.content = 'notranslate';
            head.appendChild(meta);
        }
    </script>
""", unsafe_allow_html=True)

# URL ao vivo da planilha do Google Sheets — aba 'Membros SPAI'
SHEET_ID = "1yXVrdrAZW9QCYHIfp2MsyIa2iFsVAhGZYxnOst_UG_M"
ABA_PLANILHA = "Membros SPAI"
GOOGLE_SHEET_CSV_URL = (
    f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq"
    f"?tqx=out:csv&headers=1&sheet={quote(ABA_PLANILHA)}"
)

# Mapeamento de Coordenadas dos Municípios Paulistas
COORDENADAS_SP = {
    "Americana": (-22.7392, -47.3314),
    "Araçatuba": (-21.2089, -50.4328),
    "Araraquara": (-21.7944, -48.1758),
    "Assis": (-22.6608, -50.4158),
    "Atibaia": (-23.1169, -46.5503),
    "Barretos": (-20.5572, -48.5678),
    "Bauru": (-22.3147, -49.0606),
    "Bebedouro": (-20.9494, -48.4792),
    "Birigui": (-21.2886, -50.3400),
    "Botucatu": (-22.8858, -48.4450),
    "Campinas": (-22.9099, -47.0626),
    "Catanduva": (-21.1378, -48.9728),
    "Dracena": (-21.4839, -51.5331),
    "Fernandópolis": (-20.2839, -50.2464),
    "Franca": (-20.5386, -47.4008),
    "Garça": (-22.2125, -49.6547),
    "Gavião Peixoto": (-21.8383, -48.4975),
    "Guaratinguetá": (-22.8164, -45.1925),
    "Guarujá": (-23.9931, -46.2564),
    "Guarulhos": (-23.4628, -46.5333),
    "Ilha Solteira": (-20.3858, -51.3414),
    "Indaiatuba": (-23.0903, -47.2181),
    "Itapetininga": (-23.5917, -48.0531),
    "Itapeva": (-23.9822, -48.8764),
    "Itapevi": (-23.5489, -46.9342),
    "Jaboticabal": (-21.2553, -48.3228),
    "Jacareí": (-23.3053, -45.9658),
    "Jaú": (-22.2964, -48.5578),
    "Jundiaí": (-23.1857, -46.8892),
    "Leme": (-22.1864, -47.3878),
    "Limeira": (-22.5647, -47.4017),
    "Lins": (-21.6786, -49.7428),
    "Marília": (-22.2139, -49.9458),
    "Mogi das Cruzes": (-23.5228, -46.1883),
    "Olímpia": (-20.7381, -48.9142),
    "Osasco": (-23.5325, -46.7917),
    "Ourinhos": (-22.9789, -49.8706),
    "Paulínia": (-22.7611, -47.1542),
    "Piracicaba": (-22.7253, -47.6492),
    "Pirassununga": (-21.9961, -47.4258),
    "Pompéia": (-22.1086, -50.1736),
    "Praia Grande": (-24.0058, -46.4028),
    "Presidente Prudente": (-22.1256, -51.3889),
    "Registro": (-24.4881, -47.8436),
    "Ribeirão Preto": (-21.1704, -47.8103),
    "Rio Claro": (-22.4147, -47.5614),
    "Santa Bárbara d'Oeste": (-22.7539, -47.4142),
    "Santo André": (-23.6639, -46.5383),
    "Santos": (-23.9608, -46.3339),
    "São Bernardo do Campo": (-23.6914, -46.5646),
    "São Caetano do Sul": (-23.6228, -46.5544),
    "São Carlos": (-22.0175, -47.8908),
    "São João da Boa Vista": (-21.9692, -46.7981),
    "São José do Rio Preto": (-20.8114, -49.3758),
    "São José dos Campos": (-23.1791, -45.8872),
    "São Paulo": (-23.5505, -46.6333),
    "São Sebastião": (-23.7600, -45.4100),
    "São Vicente": (-23.9631, -46.3919),
    "Sorocaba": (-23.5015, -47.4526),
    "Suzano": (-23.5425, -46.3108),
    "Tarumã": (-22.7461, -50.5819),
    "Taubaté": (-23.0264, -45.5553),
    "Tupã": (-21.9347, -50.5136),
    "Votuporanga": (-20.4228, -49.9728),
}

# Índice normalizado de municípios (ignora acentos, maiúsculas e espaços extras)
COORDENADAS_SP_NORM = {
    normalizar_texto(mun): coords for mun, coords in COORDENADAS_SP.items()
}

# Coordenadas geográficas individuais (Google Maps) dos ambientes de inovação de Campinas
COORDENADAS_AMBIENTES_CAMPINAS = [
    (["parque cientifico e tecnologico da unicamp", "parque tecnologico da unicamp", "parque da unicamp", "inova unicamp"], (-22.81396, -47.05949)),
    (["incamp", "incubadora de empresas de base tecnologica da unicamp"], (-22.81438, -47.05912)),
    (["cpqd"], (-22.81185, -47.04390)),
    (["cti", "renato archer", "cti-tec"], (-22.84535, -47.07895)),
    (["techno park", "technopark"], (-22.85324, -47.15034)),
    (["mescla", "puc-campinas", "puc campinas", "pucc"], (-22.83395, -47.04685)),
    (["ima", "informatica de municipios"], (-22.91265, -47.06825)),
    (["eldorado"], (-22.81545, -47.06095)),
    (["venturus"], (-22.80580, -47.05120)),
    (["cnpem", "sirius", "lnls"], (-22.80462, -47.05297)),
    (["ciatec", "polo ii"], (-22.81750, -47.05055)),
    (["embrapa"], (-22.81480, -47.06635)),
    (["instituto agronomico", "iac"], (-22.89390, -47.06310)),
    (["ital", "tecnologia de alimentos"], (-22.88865, -47.08125)),
    (["campinas tech", "cambui"], (-22.89890, -47.05280)),
]

# Coordenadas geográficas individuais (Google Maps) dos ambientes de inovação do município de São Paulo
COORDENADAS_AMBIENTES_SAO_PAULO = [
    (["cietec", "ipen"], (-23.56685, -46.73765)),
    (["parque tecnologico jague", "parque tecnologico jaguare", "ipt", "pesquisas tecnologicas"], (-23.55675, -46.73625)),
    (["inovausp", "inova usp", "distrito de inovacao"], (-23.55825, -46.72795)),
    (["inovahc", "inova hc", "hospital das clinicas"], (-23.55795, -46.66985)),
    (["eretz", "einstein"], (-23.59985, -46.71535)),
    (["cubo itau", "cubo"], (-23.59615, -46.68695)),
    (["insper", "paulo cunha"], (-23.59855, -46.67655)),
    (["fgv", "fundacao getulio vargas"], (-23.55865, -46.65245)),
    (["mackenzie", "mackgraphe"], (-23.54765, -46.65185)),
    (["inovabra", "habitat"], (-23.55535, -46.66225)),
    (["state innovation", "state"], (-23.52735, -46.73515)),
    (["google for startups", "campus sao paulo"], (-23.57185, -46.64625)),
    (["wayra"], (-23.60645, -46.69685)),
    (["oxigenio"], (-23.53265, -46.64655)),
    (["artemisia"], (-23.56215, -46.67635)),
    (["quintessa"], (-23.55825, -46.68945)),
    (["plug and play"], (-23.58565, -46.68215)),
    (["ace startups", "ace cortex"], (-23.56645, -46.69395)),
    (["darwin"], (-23.56285, -46.65455)),
    (["liga ventures"], (-23.56985, -46.64585)),
    (["distrito"], (-23.56395, -46.67385)),
    (["butantan", "biohub"], (-23.56755, -46.71865)),
    (["senai"], (-23.56365, -46.65425)),
    (["sebrae"], (-23.56785, -46.63965)),
    (["zona leste", "itaquera", "parque tecnologico de sao paulo"], (-23.54185, -46.47125)),
    (["adesampa", "teia"], (-23.54685, -46.63655)),
    (["esalq"], (-22.70785, -47.63055)),
]

def resolver_coordenada_ambiente(nome_ambiente, cidade_limpa):
    nome_norm = normalizar_texto(nome_ambiente)
    cidade_norm = normalizar_texto(cidade_limpa)

    if cidade_norm == "campinas":
        for palavras_chave, coords in COORDENADAS_AMBIENTES_CAMPINAS:
            if any(pk in nome_norm for pk in palavras_chave):
                return coords

    if cidade_norm == "sao paulo":
        for palavras_chave, coords in COORDENADAS_AMBIENTES_SAO_PAULO:
            if any(pk in nome_norm for pk in palavras_chave):
                return coords

    return COORDENADAS_SP_NORM.get(cidade_norm, (None, None))

# Aplica leve dispersão circular apenas quando dois ou mais pinos caem exatamente na mesma coordenada
def aplicar_dispersao_sobreposicao(df_coords, raio_graus=0.0011):
    df_out = df_coords.copy()
    validos = df_out["Lat"].notna() & df_out["Lon"].notna()
    if not validos.any():
        return df_out

    chaves = (
        df_out.loc[validos, "Lat"].round(5).astype(str)
        + "_"
        + df_out.loc[validos, "Lon"].round(5).astype(str)
    )
    grupos = df_out.loc[validos].groupby(chaves).groups

    for _, indices in grupos.items():
        lista_idx = list(indices)
        total_grupo = len(lista_idx)
        if total_grupo <= 1:
            continue
        for pos, idx_row in enumerate(lista_idx):
            angulo = (2.0 * math.pi * pos) / total_grupo
            lat_orig = float(df_out.at[idx_row, "Lat"])
            lon_orig = float(df_out.at[idx_row, "Lon"])
            ajuste_lon = raio_graus / max(math.cos(math.radians(lat_orig)), 0.3)
            df_out.at[idx_row, "Lat"] = lat_orig + raio_graus * math.sin(angulo)
            df_out.at[idx_row, "Lon"] = lon_orig + ajuste_lon * math.cos(angulo)

    return df_out

# Estilização CSS Personalizada - Institucional SPAI
st.markdown("""
    <style>
    .block-container { padding-top: 0.75rem; padding-bottom: 0.75rem; }

    /* ====================================================
       ESTILOS DA BARRA LATERAL (NAVEGAÇÃO ALINHADA E LIMPA)
       ==================================================== */
    section[data-testid="stSidebar"] div[data-testid="stVerticalBlock"] {
        gap: 0.35rem !important;
    }
    .sidebar-section-hdr {
        font-size: 10.5px;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.9px;
        color: #005f73;
        background-color: #e6f4f1;
        border-left: 3.5px solid #005f73;
        padding: 6px 10px;
        border-radius: 0 6px 6px 0;
        margin-top: 12px;
        margin-bottom: 4px;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] {
        width: 100% !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] button {
        width: 100% !important;
        display: flex !important;
        align-items: center !important;
        justify-content: flex-start !important;
        text-align: left !important;
        border-radius: 8px !important;
        padding: 8px 12px !important;
        min-height: 38px !important;
        height: auto !important;
        transition: all 0.15s ease !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] button > div,
    section[data-testid="stSidebar"] div[data-testid="stButton"] button div[data-testid="stMarkdownContainer"] {
        width: 100% !important;
        display: flex !important;
        align-items: center !important;
        justify-content: flex-start !important;
        text-align: left !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] button p {
        width: 100% !important;
        font-size: 13px !important;
        line-height: 1.3 !important;
        margin: 0 !important;
        text-align: left !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] button[kind="secondary"] {
        background-color: #ffffff !important;
        border: 1px solid #cbd5e1 !important;
        color: #1e293b !important;
        font-weight: 600 !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] button[kind="secondary"]:hover {
        background-color: #f0fdfa !important;
        border-color: #0a9396 !important;
        color: #005f73 !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] button[kind="primary"] {
        background: linear-gradient(90deg, #005f73 0%, #0a9396 100%) !important;
        border: 1px solid #005f73 !important;
        color: #ffffff !important;
        font-weight: 700 !important;
        box-shadow: 0 2px 6px rgba(0, 95, 115, 0.22) !important;
    }

    /* Subitens hierárquicos (Verticais Tecnológicas e Segmentos de Mercado) */
    section[data-testid="stSidebar"] div[data-testid="stButton"]:has(p code) {
        padding-left: 14px !important;
        border-left: 2px solid #94d2bd !important;
        margin-left: 8px !important;
        width: calc(100% - 8px) !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"]:has(p code) button {
        min-height: 35px !important;
        padding: 6px 11px !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"]:has(p code) button p {
        font-size: 12.5px !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"]:has(p code) button p code {
        background: transparent !important;
        border: none !important;
        padding: 0 6px 0 0 !important;
        font-family: inherit !important;
        font-size: 12px !important;
        font-weight: 800 !important;
        color: #0a9396 !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"]:has(p code) button[kind="primary"] p code {
        color: #94d2bd !important;
    }

    /* ====================================================
       PLACA DE SINALIZAÇÃO "ATENÇÃO · EM CONSTRUÇÃO" NO BOTÃO DA SIDEBAR
       ==================================================== */
    section[data-testid="stSidebar"] div[data-testid="stButton"] button:has(p strong) p {
        display: flex !important;
        align-items: center !important;
        justify-content: space-between !important;
        gap: 8px !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] button:has(p strong) p strong {
        flex-shrink: 0 !important;
        display: inline-flex !important;
        flex-direction: column !important;
        align-items: center !important;
        justify-content: center !important;
        background-color: #fde047 !important;
        color: #0f172a !important;
        border: 1.5px solid #111827 !important;
        outline: 1.5px solid #fde047 !important;
        border-radius: 4px !important;
        padding: 2px 5px !important;
        font-size: 7.2px !important;
        font-weight: 900 !important;
        line-height: 1.1 !important;
        letter-spacing: 0.2px !important;
        text-transform: uppercase !important;
        text-align: center !important;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.25) !important;
        white-space: nowrap !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stButton"] button:has(p strong) p strong::before {
        content: "ATENÇÃO" !important;
        display: block !important;
        width: 100% !important;
        background-color: #111827 !important;
        color: #fde047 !important;
        font-size: 6.5px !important;
        font-weight: 900 !important;
        letter-spacing: 0.45px !important;
        padding: 1px 4px !important;
        margin-bottom: 1.5px !important;
        border-radius: 2px !important;
        box-sizing: border-box !important;
    }

    /* Banner/Placa completa na página de Editais e Programas em Aberto */
    .placa-construcao-wrap {
        display: flex;
        align-items: center;
        gap: 16px;
        background-color: #fefce8;
        border: 1.5px solid #facc15;
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 16px;
        box-shadow: 0 2px 8px rgba(202, 138, 4, 0.12);
    }
    .placa-construcao-sinal {
        flex-shrink: 0;
        width: 118px;
        background-color: #fde047;
        border: 2px solid #111827;
        outline: 2.5px solid #fde047;
        border-radius: 6px;
        padding: 4px;
        text-align: center;
        box-shadow: 0 3px 8px rgba(0, 0, 0, 0.18);
    }
    .placa-construcao-sinal-top {
        background-color: #111827;
        color: #fde047;
        font-size: 11px;
        font-weight: 900;
        letter-spacing: 0.8px;
        padding: 2px 4px;
        border-radius: 3px;
        margin-bottom: 4px;
        line-height: 1.1;
    }
    .placa-construcao-sinal-bot {
        color: #111827;
        font-size: 9.5px;
        font-weight: 900;
        line-height: 1.15;
        letter-spacing: 0.2px;
        text-transform: uppercase;
    }
    .placa-construcao-texto-titulo {
        font-size: 14.5px;
        font-weight: 800;
        color: #713f12;
        margin-bottom: 3px;
    }
    .placa-construcao-texto-desc {
        font-size: 12.8px;
        color: #854d0e;
        line-height: 1.45;
    }

    /* Botão Destacado de Feedback / Sugestões na Barra Lateral */
    .sidebar-feedback-cta {
        display: flex !important;
        align-items: center !important;
        justify-content: space-between !important;
        gap: 10px !important;
        width: 100% !important;
        margin-top: 10px !important;
        padding: 11px 13px !important;
        background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%) !important;
        border: 1px solid #b45309 !important;
        border-radius: 10px !important;
        color: #ffffff !important;
        text-decoration: none !important;
        box-shadow: 0 4px 12px rgba(217, 119, 6, 0.28) !important;
        transition: transform 0.15s ease, box-shadow 0.15s ease, filter 0.15s ease !important;
        box-sizing: border-box !important;
    }
    .sidebar-feedback-cta:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 16px rgba(217, 119, 6, 0.38) !important;
        filter: brightness(1.04) !important;
        color: #ffffff !important;
    }
    .sidebar-feedback-cta-left {
        display: flex;
        align-items: center;
        gap: 9px;
        text-align: left;
    }
    .sidebar-feedback-cta-icon {
        font-size: 18px;
        line-height: 1;
        flex-shrink: 0;
    }
    .sidebar-feedback-cta-title {
        font-size: 13px;
        font-weight: 800;
        color: #ffffff;
        line-height: 1.2;
        display: block;
    }
    .sidebar-feedback-cta-sub {
        font-size: 11px;
        font-weight: 600;
        color: #fef3c7;
        line-height: 1.25;
        margin-top: 2px;
        display: block;
    }
    .sidebar-feedback-cta-arrow {
        font-size: 14px;
        font-weight: 800;
        color: #ffffff;
        flex-shrink: 0;
    }

    /* Card de Destaque Executivo Principal - Total de Membros */
    .kpi-box-membros {
        background: linear-gradient(135deg, #0f172a 0%, #005f73 100%);
        color: #ffffff;
        border-radius: 12px;
        padding: 15px 14px;
        text-align: center;
        box-shadow: 0 6px 18px rgba(0, 95, 115, 0.24);
        border: 1px solid #0a9396;
        border-left: 6px solid #94d2bd;
        min-height: 82px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
    }
    .kpi-val-membros {
        font-size: 38px;
        font-weight: 900;
        line-height: 1;
        color: #ffffff;
        letter-spacing: -0.8px;
    }
    .kpi-lbl-membros {
        font-size: 11px;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.9px;
        margin-top: 6px;
        color: #94d2bd;
    }

    /* Cards Secundários do Topo */
    .kpi-box-top {
        background-color: #ffffff;
        border: 1px solid #cbd5e1;
        border-top: 4px solid #005f73;
        border-radius: 10px;
        padding: 13px 8px;
        text-align: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.03);
        min-height: 82px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
    }
    .kpi-val-top { font-size: 28px; font-weight: 800; line-height: 1; color: #005f73; }
    .kpi-lbl-top { font-size: 10px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.7px; margin-top: 6px; color: #1e293b; }

    /* Grupo de Destaque dos 3 Formatos Principais (Parques, Centros de Inovação, Incubadoras) */
    .formato-destaque-card {
        background-color: #ffffff;
        border: 1px solid #cbd5e1;
        border-top: 4px solid #005f73;
        border-radius: 12px;
        padding: 16px 20px 14px 20px;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        min-height: 136px;
        transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }
    .formato-destaque-card:hover {
        border-color: #0a9396;
        box-shadow: 0 4px 14px rgba(0, 95, 115, 0.10);
    }
    .formato-destaque-top {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 12px;
    }
    .formato-destaque-val {
        font-size: 44px;
        font-weight: 800;
        color: #0f172a;
        line-height: 1;
        letter-spacing: -1px;
    }
    .formato-destaque-icon {
        width: 38px;
        height: 38px;
        border-radius: 9px;
        background-color: #f0fdfa;
        border: 1px solid #ccfbf1;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }
    .formato-destaque-lbl {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 13.5px;
        font-weight: 700;
        color: #0f172a;
        margin-top: 8px;
        line-height: 1.25;
    }
    .formato-destaque-meta {
        margin-top: 10px;
    }
    .formato-destaque-prop {
        display: flex;
        align-items: center;
        justify-content: space-between;
        font-size: 11.5px;
        font-weight: 600;
        color: #475569;
        margin-bottom: 5px;
    }
    .formato-destaque-prop strong {
        color: #005f73;
        font-weight: 800;
    }
    .formato-progress-track {
        width: 100%;
        height: 5px;
        background-color: #e2e8f0;
        border-radius: 999px;
        overflow: hidden;
    }
    .formato-progress-fill {
        height: 100%;
        background: linear-gradient(90deg, #005f73 0%, #0a9396 100%);
        border-radius: 999px;
    }

    /* Faixa Secundária dos Demais Formatos (com destaque para Distritos de Inovação) */
    .formato-sec-bar {
        display: grid;
        grid-template-columns: 1fr 1fr 1fr 1.35fr;
        gap: 10px;
        margin-top: 10px;
    }
    .formato-sec-item {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 9px;
        padding: 9px 14px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
        min-height: 46px;
    }
    .formato-sec-item-distrito {
        background: linear-gradient(135deg, #f0fdfa 0%, #e6f4f1 100%);
        border: 1.5px solid #0a9396;
        border-left: 5px solid #005f73;
        border-radius: 10px;
        padding: 10px 14px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
        min-height: 48px;
        box-shadow: 0 3px 10px rgba(0, 95, 115, 0.12);
    }
    .formato-sec-lbl {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 12.5px;
        font-weight: 600;
        color: #334155;
        line-height: 1.25;
    }
    .formato-sec-lbl-distrito {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        font-size: 13px;
        font-weight: 800;
        color: #005f73;
        line-height: 1.25;
    }
    .formato-sec-right {
        display: flex;
        align-items: center;
        gap: 8px;
        flex-shrink: 0;
    }
    .formato-sec-val {
        font-size: 18px;
        font-weight: 800;
        color: #0f172a;
        line-height: 1;
    }
    .formato-sec-pct {
        font-size: 11px;
        font-weight: 600;
        color: #64748b;
    }
    .badge-em-formacao {
        display: inline-flex;
        align-items: center;
        background-color: #fef3c7;
        color: #92400e;
        border: 1px solid #f59e0b;
        font-size: 11px;
        font-weight: 800;
        padding: 4px 10px;
        border-radius: 999px;
        white-space: nowrap;
        letter-spacing: 0.25px;
        box-shadow: 0 1px 3px rgba(146, 64, 14, 0.12);
    }

    @media (max-width: 992px) {
        .formato-sec-bar { grid-template-columns: repeat(2, 1fr); }
    }
    @media (max-width: 576px) {
        .formato-sec-bar { grid-template-columns: 1fr; }
    }

    /* Tooltip Interativo do Botão '?' (Tipo de Membro, Formatos e Distritos de Inovação) */
    .tipo-membro-hdr {
        position: relative;
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 13px;
        font-weight: 600;
        color: #1e293b;
        margin-bottom: 6px;
        line-height: 1.4;
    }
    .help-tip-wrap {
        position: relative;
        display: inline-flex;
        align-items: center;
        justify-content: center;
    }
    .help-tip-btn {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        background-color: #e2e8f0;
        color: #0f172a;
        border: 1px solid #cbd5e1;
        border-radius: 50%;
        width: 17px;
        height: 17px;
        font-size: 11px;
        font-weight: 800;
        line-height: 1;
        cursor: help;
        transition: all 0.15s ease;
    }
    .help-tip-wrap:hover .help-tip-btn,
    .help-tip-wrap:focus-within .help-tip-btn {
        background-color: #005f73;
        color: #ffffff;
        border-color: #005f73;
    }
    .help-tip-popover {
        visibility: hidden;
        opacity: 0;
        position: absolute;
        left: 0;
        top: calc(100% + 8px);
        width: 440px;
        max-width: 88vw;
        background-color: #0f172a;
        color: #f8fafc;
        border: 1px solid #334155;
        border-left: 4px solid #0a9396;
        border-radius: 10px;
        padding: 12px 14px;
        font-size: 12px;
        font-weight: 400;
        line-height: 1.5;
        text-align: left;
        box-shadow: 0 10px 28px rgba(15, 23, 42, 0.28);
        z-index: 9999;
        pointer-events: none;
        transition: opacity 0.16s ease, visibility 0.16s ease;
    }
    .help-tip-popover.help-tip-popover-right {
        left: auto;
        right: 0;
    }
    .help-tip-popover p {
        margin: 0 0 8px 0;
        color: #f8fafc !important;
        font-size: 12px !important;
        line-height: 1.5 !important;
    }
    .help-tip-popover p:last-child {
        margin-bottom: 0;
    }
    .help-tip-popover strong {
        color: #94d2bd;
        font-weight: 700;
    }
    .help-tip-sublist {
        margin: 4px 0 10px 0;
        padding: 7px 10px;
        background-color: rgba(148, 210, 189, 0.08);
        border-left: 2.5px solid #94d2bd;
        border-radius: 0 6px 6px 0;
        font-size: 11.5px;
        color: #e2e8f0;
        line-height: 1.48;
    }
    .help-tip-sublist-item {
        margin-bottom: 5px;
    }
    .help-tip-sublist-item:last-child {
        margin-bottom: 0;
    }
    .help-tip-wrap:hover .help-tip-popover,
    .help-tip-wrap:focus-within .help-tip-popover {
        visibility: visible;
        opacity: 1;
    }

    /* Segmented Control (Nível 1 - Tipo de Membro) */
    div[data-testid="stSegmentedControl"] {
        background-color: #f1f5f9 !important;
        padding: 3px !important;
        border-radius: 8px !important;
        border: 1px solid #cbd5e1 !important;
        min-height: 40px !important;
        display: flex !important;
        align-items: center !important;
    }
    div[data-testid="stSegmentedControl"] button {
        border-radius: 6px !important;
        font-weight: 700 !important;
        font-size: 12.5px !important;
        color: #1e293b !important;
        min-height: 32px !important;
        transition: all 0.15s ease-in-out !important;
    }
    div[data-testid="stSegmentedControl"] button[aria-pressed="true"],
    div[data-testid="stSegmentedControl"] button[aria-checked="true"],
    div[data-testid="stSegmentedControl"] button[data-selected="true"] {
        background-color: #005f73 !important;
        color: #ffffff !important;
        box-shadow: 0 2px 6px rgba(0, 95, 115, 0.25) !important;
    }
    div[data-testid="stSegmentedControl"] button[aria-pressed="true"] p,
    div[data-testid="stSegmentedControl"] button[aria-checked="true"] p,
    div[data-testid="stSegmentedControl"] button[data-selected="true"] p {
        color: #ffffff !important;
    }

    /* Pills (Nível 2 - Subcategorias e Filtro Alfabético) */
    div[data-testid="stPills"] {
        margin-top: 2px !important;
        margin-bottom: 6px !important;
    }
    div[data-testid="stPills"] button {
        border-radius: 999px !important;
        font-weight: 600 !important;
        font-size: 12.5px !important;
        padding: 5px 14px !important;
        border: 1px solid #cbd5e1 !important;
        background-color: #ffffff !important;
        color: #1e293b !important;
        transition: all 0.15s ease-in-out !important;
    }
    div[data-testid="stPills"] button:hover {
        border-color: #005f73 !important;
        color: #005f73 !important;
    }
    div[data-testid="stPills"] button[aria-pressed="true"],
    div[data-testid="stPills"] button[aria-checked="true"],
    div[data-testid="stPills"] button[data-selected="true"],
    div[data-testid="stPills"] button[kind="pillsActive"] {
        background-color: #005f73 !important;
        border-color: #005f73 !important;
        color: #ffffff !important;
        font-weight: 700 !important;
        box-shadow: 0 2px 6px rgba(0, 95, 115, 0.25) !important;
    }
    div[data-testid="stPills"] button[aria-pressed="true"] p,
    div[data-testid="stPills"] button[aria-checked="true"] p,
    div[data-testid="stPills"] button[data-selected="true"] p,
    div[data-testid="stPills"] button[kind="pillsActive"] p {
        color: #ffffff !important;
    }

    /* ====================================================
       LISTA INTERATIVA COMPACTA DE AMBIENTES / CCDs
       ==================================================== */
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stVerticalBlockBorderWrapper"] div[data-testid="stVerticalBlock"] {
        gap: 7px !important;
    }
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button:has(p code) {
        width: 100% !important;
        display: flex !important;
        align-items: center !important;
        justify-content: space-between !important;
        text-align: left !important;
        background-color: #ffffff !important;
        border: 1px solid #cbd5e1 !important;
        border-left: 4px solid #005f73 !important;
        border-radius: 9px !important;
        padding: 9px 12px 9px 14px !important;
        min-height: 46px !important;
        height: auto !important;
        cursor: pointer !important;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04) !important;
        transition: all 0.16s ease !important;
    }
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button:has(p code) > div,
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button:has(p code) div[data-testid="stMarkdownContainer"] {
        width: 100% !important;
        flex: 1 1 100% !important;
        display: flex !important;
        align-items: center !important;
        justify-content: space-between !important;
        text-align: left !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button:has(p code) p {
        width: 100% !important;
        flex: 1 1 100% !important;
        display: flex !important;
        align-items: center !important;
        justify-content: space-between !important;
        gap: 12px !important;
        font-size: 12.5px !important;
        font-weight: 600 !important;
        line-height: 1.35 !important;
        color: #0f172a !important;
        margin: 0 !important;
        padding: 0 !important;
        text-align: left !important;
    }
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button:has(p code) p code {
        flex-shrink: 0 !important;
        margin-left: auto !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        background-color: #e6f4f1 !important;
        color: #005f73 !important;
        border: 1px solid #94d2bd !important;
        border-radius: 999px !important;
        padding: 4px 12px !important;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
        font-size: 11px !important;
        font-weight: 700 !important;
        letter-spacing: 0.2px !important;
        white-space: nowrap !important;
        line-height: 1.1 !important;
        box-shadow: 0 1px 2px rgba(0, 95, 115, 0.08) !important;
        transition: all 0.16s ease !important;
    }
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button:has(p code):hover {
        background-color: #f0fdfa !important;
        border-color: #0a9396 !important;
        border-left-color: #0a9396 !important;
        box-shadow: 0 3px 10px rgba(0, 95, 115, 0.14) !important;
        transform: translateY(-1px) !important;
    }
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button:has(p code):hover p {
        color: #005f73 !important;
    }
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button:has(p code):hover p code {
        background: linear-gradient(90deg, #005f73 0%, #0a9396 100%) !important;
        color: #ffffff !important;
        border-color: #005f73 !important;
        box-shadow: 0 2px 6px rgba(0, 95, 115, 0.25) !important;
    }
    /* Estado ativo quando a ficha daquele ambiente está aberta no drawer */
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button[kind="primary"]:has(p code) {
        background-color: #f0fdfa !important;
        border: 1.5px solid #005f73 !important;
        border-left: 5px solid #e85d04 !important;
        box-shadow: 0 3px 10px rgba(0, 95, 115, 0.16) !important;
    }
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button[kind="primary"]:has(p code) p {
        color: #005f73 !important;
        font-weight: 700 !important;
    }
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button[kind="primary"]:has(p code) p code {
        background: linear-gradient(90deg, #005f73 0%, #0a9396 100%) !important;
        color: #ffffff !important;
        border-color: #005f73 !important;
    }

    /* ====================================================
       BOTÃO FILTRO FAPESP (PIPE) ACIMA DA LISTA
       ==================================================== */
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button:has(p strong):not(:has(p code)) {
        width: 100% !important;
        display: flex !important;
        align-items: center !important;
        justify-content: space-between !important;
        text-align: left !important;
        background: linear-gradient(90deg, #fffbeb 0%, #fef3c7 100%) !important;
        border: 1px solid #f59e0b !important;
        border-left: 4px solid #d97706 !important;
        border-radius: 8px !important;
        padding: 6px 11px !important;
        min-height: 34px !important;
        height: auto !important;
        margin-bottom: 4px !important;
        box-shadow: 0 1px 3px rgba(180, 83, 9, 0.10) !important;
        transition: all 0.15s ease !important;
    }
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button:has(p strong):not(:has(p code)) p {
        width: 100% !important;
        display: flex !important;
        align-items: center !important;
        justify-content: space-between !important;
        gap: 6px !important;
        font-size: 11px !important;
        font-weight: 700 !important;
        color: #78350f !important;
        margin: 0 !important;
        text-align: left !important;
    }
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button:has(p strong):not(:has(p code)) p strong {
        display: inline-flex !important;
        align-items: center !important;
        background-color: #fef3c7 !important;
        color: #92400e !important;
        border: 1px solid #f59e0b !important;
        border-radius: 999px !important;
        padding: 1px 8px !important;
        font-size: 10px !important;
        font-weight: 800 !important;
        white-space: nowrap !important;
        flex-shrink: 0 !important;
    }
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button:has(p strong):not(:has(p code)):hover {
        background: linear-gradient(90deg, #fef3c7 0%, #fde68a 100%) !important;
        border-color: #d97706 !important;
        box-shadow: 0 2px 7px rgba(180, 83, 9, 0.18) !important;
    }
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button[kind="primary"]:has(p strong):not(:has(p code)) {
        background: linear-gradient(90deg, #b45309 0%, #d97706 100%) !important;
        border-color: #92400e !important;
        border-left-color: #78350f !important;
        box-shadow: 0 3px 9px rgba(146, 64, 14, 0.28) !important;
    }
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button[kind="primary"]:has(p strong):not(:has(p code)) p {
        color: #ffffff !important;
    }
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button[kind="primary"]:has(p strong):not(:has(p code)) p strong {
        background-color: #ffffff !important;
        color: #92400e !important;
        border-color: #ffffff !important;
    }

    /* Destaque sutil na borda dos botões credenciados FAPESP sem quebrar texto */
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button:has(p em) {
        background: linear-gradient(90deg, #fffbeb 0%, #ffffff 35%) !important;
        border-color: #fcd34d !important;
        border-left: 4.5px solid #d97706 !important;
    }
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button:has(p em) p em {
        display: none !important;
    }
    .drawer-badge-fapesp {
        background-color: #fef3c7;
        color: #92400e;
        border: 1.5px solid #f59e0b;
        font-size: 11px;
        font-weight: 800;
        padding: 3px 10px;
        border-radius: 999px;
    }

    /* Painel Lateral Sobreposto (Drawer) */
    .drawer-panel {
        background-color: #ffffff;
        border: 1px solid #cbd5e1;
        border-top: 5px solid #005f73;
        border-radius: 12px;
        padding: 16px 18px;
        box-shadow: -6px 8px 24px rgba(15, 23, 42, 0.14);
        margin-bottom: 10px;
    }
    .drawer-badge-row {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-bottom: 10px;
    }
    .drawer-badge {
        background-color: #e6f4f1;
        color: #005f73;
        border: 1px solid #94d2bd;
        font-size: 11px;
        font-weight: 700;
        padding: 3px 9px;
        border-radius: 999px;
    }
    .drawer-badge-dark {
        background-color: #1e293b;
        color: #ffffff;
        font-size: 11px;
        font-weight: 700;
        padding: 3px 9px;
        border-radius: 999px;
    }
    .drawer-title {
        font-size: 16.5px;
        font-weight: 800;
        color: #0f172a;
        line-height: 1.3;
        margin-bottom: 10px;
    }
    .drawer-section-lbl {
        font-size: 11px;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        color: #475569;
        margin-top: 10px;
        margin-bottom: 3px;
    }
    .drawer-value {
        font-size: 12.5px;
        color: #0f172a;
        line-height: 1.45;
    }
    .drawer-subvalue {
        color: #475569;
        font-size: 11.5px;
        margin-top: 2px;
    }
    .drawer-resolucao-box {
        background-color: #f8fafc;
        border: 1px solid #cbd5e1;
        border-left: 3.5px solid #005f73;
        border-radius: 7px;
        padding: 9px 11px;
        margin-top: 4px;
    }
    .drawer-resolucao-txt {
        font-size: 12px;
        font-weight: 700;
        color: #0f172a;
        line-height: 1.35;
    }
    .drawer-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-top: 14px;
    }
    .drawer-btn-primary {
        display: inline-block;
        background-color: #005f73;
        color: #ffffff !important;
        text-decoration: none !important;
        font-size: 12px;
        font-weight: 700;
        padding: 8px 13px;
        border-radius: 8px;
    }
    .drawer-btn-primary:hover {
        background-color: #0a9396;
    }
    .drawer-btn-secondary {
        display: inline-block;
        background-color: #f1f5f9;
        color: #0f172a !important;
        border: 1px solid #cbd5e1;
        text-decoration: none !important;
        font-size: 12px;
        font-weight: 700;
        padding: 8px 13px;
        border-radius: 8px;
    }
    .drawer-btn-secondary:hover {
        background-color: #e2e8f0;
    }

    .metric-card {
        background-color: #ffffff;
        border: 1px solid #cbd5e1;
        border-radius: 8px;
        padding: 12px;
        text-align: center;
        box-shadow: 0 1px 4px rgba(0,0,0,0.03);
        height: 100%;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }
    .metric-val { font-size: 26px; font-weight: 800; color: #005f73; }
    .metric-lbl { font-size: 12px; color: #0f172a; font-weight: 700; }

    .concept-card {
        background-color: #f8fafc;
        border: 1px solid #cbd5e1;
        border-left: 5px solid #005f73;
        border-radius: 8px;
        padding: 14px 18px;
        margin-bottom: 15px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.02);
    }
    .concept-title {
        font-size: 15px;
        font-weight: 800;
        color: #0f172a;
        margin-bottom: 6px;
    }
    .concept-text {
        font-size: 13px;
        color: #1e293b;
        line-height: 1.5;
    }

    /* Cards de Verbetes e Editais */
    .verbete-card {
        background-color: #ffffff;
        border: 1px solid #cbd5e1;
        border-left: 5px solid #005f73;
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 12px;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
        transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }
    .verbete-card:hover {
        border-color: #0a9396;
        box-shadow: 0 4px 12px rgba(0, 95, 115, 0.10);
    }
    .verbete-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
        margin-bottom: 8px;
    }
    .verbete-title {
        font-size: 15.5px;
        font-weight: 800;
        color: #005f73;
        letter-spacing: 0.2px;
        line-height: 1.3;
    }
    .verbete-badge-letra {
        background-color: #e6f4f1;
        color: #005f73;
        border: 1px solid #94d2bd;
        font-size: 11px;
        font-weight: 800;
        padding: 2px 9px;
        border-radius: 999px;
        flex-shrink: 0;
    }
    .verbete-definicao {
        font-size: 13.5px;
        color: #1e293b;
        line-height: 1.6;
        margin-bottom: 10px;
    }
    .verbete-referencia {
        font-size: 11.5px;
        color: #475569;
        background-color: #f8fafc;
        border-top: 1px solid #e2e8f0;
        padding: 8px 10px;
        border-radius: 6px;
        line-height: 1.45;
    }
    .verbete-referencia strong {
        color: #0f172a;
    }

    /* ====================================================
       CARDS DE DISTRIBUIÇÃO (VERTICAIS E SEGMENTOS)
       ==================================================== */
    .dist-card-top {
        background: linear-gradient(90deg, #005f73 0%, #0a9396 100%);
        color: #ffffff;
        border-radius: 14px;
        padding: 20px 24px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        gap: 10px;
        box-shadow: 0 4px 14px rgba(0, 95, 115, 0.22);
        border: 2px solid transparent;
        min-height: 118px;
        transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
    }
    .dist-card-top:hover {
        transform: translateY(-2px);
        box-shadow: 0 7px 20px rgba(0, 95, 115, 0.30);
    }
    .dist-card-top.is-selected {
        border: 2.5px solid #f59e0b;
        box-shadow: 0 6px 22px rgba(245, 158, 11, 0.35);
    }
    .dist-card-top-main {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
    }
    .dist-card-top-left {
        display: flex;
        align-items: center;
        gap: 15px;
    }
    .dist-card-top-icon {
        flex-shrink: 0;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    .dist-card-top-title {
        font-size: 16.5px;
        font-weight: 700;
        color: #ffffff;
        line-height: 1.3;
    }
    .dist-card-top-right {
        text-align: right;
        flex-shrink: 0;
    }
    .dist-card-top-pct {
        font-size: 32px;
        font-weight: 800;
        color: #ffffff;
        line-height: 1;
        letter-spacing: -0.5px;
    }
    .dist-card-top-sub {
        font-size: 11px;
        font-weight: 600;
        color: #94d2bd;
        margin-top: 5px;
    }
    .dist-card-top-cta {
        display: flex;
        align-items: center;
        justify-content: flex-end;
        font-size: 11px;
        font-weight: 700;
        color: #fde68a;
        border-top: 1px solid rgba(255, 255, 255, 0.18);
        padding-top: 7px;
    }

    .dist-card-sub {
        background-color: #ffffff;
        border: 1.5px solid #cbd5e1;
        border-radius: 14px;
        padding: 16px 18px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        min-height: 132px;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
        transition: transform 0.15s ease, border-color 0.15s ease, box-shadow 0.15s ease, background-color 0.15s ease;
    }
    .dist-card-sub:hover {
        border-color: #0a9396;
        background-color: #f0fdfa;
        transform: translateY(-2px);
        box-shadow: 0 5px 14px rgba(0, 95, 115, 0.12);
    }
    .dist-card-sub.is-selected {
        background-color: #f0fdfa;
        border: 2px solid #005f73;
        border-top: 4px solid #e85d04;
        box-shadow: 0 5px 16px rgba(0, 95, 115, 0.18);
    }
    .dist-card-sub-hdr {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 10px;
    }
    .dist-card-sub-title {
        font-size: 13.5px;
        font-weight: 600;
        color: #0f172a;
        line-height: 1.35;
    }
    .dist-card-sub.is-selected .dist-card-sub-title {
        color: #005f73;
        font-weight: 700;
    }
    .dist-card-sub-icon {
        flex-shrink: 0;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    .dist-card-sub-ftr {
        margin-top: 12px;
        display: flex;
        align-items: baseline;
        justify-content: space-between;
        gap: 8px;
    }
    .dist-card-sub-pct {
        font-size: 26px;
        font-weight: 800;
        color: #005f73;
        line-height: 1;
    }
    .dist-card-sub-qtd {
        font-size: 11px;
        font-weight: 600;
        color: #475569;
    }
    .dist-card-sub-cta {
        margin-top: 8px;
        padding-top: 6px;
        border-top: 1px solid #e2e8f0;
        font-size: 11px;
        font-weight: 700;
        color: #c2410c;
        text-align: right;
    }

    /* Botão gatilho discreto logo abaixo do card para abrir/fechar ambientes */
    div[data-testid="stAppViewContainer"] :not(section[data-testid="stSidebar"]) div[data-testid="stButton"] button:not(:has(p code)):not(:has(p strong)) {
        border-radius: 8px !important;
        font-size: 12px !important;
        font-weight: 700 !important;
        min-height: 33px !important;
        padding: 4px 10px !important;
    }

    /* Painel de Lista de Ambientes Atuantes na Vertical/Segmento */
    .fato-lista-banner {
        background: linear-gradient(135deg, #f0fdfa 0%, #e6f4f1 100%);
        border: 1px solid #94d2bd;
        border-left: 5px solid #005f73;
        border-radius: 10px;
        padding: 12px 16px;
        margin-bottom: 12px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 10px;
    }
    .fato-lista-banner-title {
        font-size: 15px;
        font-weight: 800;
        color: #005f73;
        line-height: 1.3;
    }
    .fato-lista-banner-sub {
        font-size: 12px;
        font-weight: 600;
        color: #334155;
        margin-top: 2px;
    }
    </style>
""", unsafe_allow_html=True)
# Função de carregamento com cache da Base Geral (somente ambientes com dados completos)
@st.cache_data(ttl=120)
def carregar_base_geral():
    df = pd.read_csv(GOOGLE_SHEET_CSV_URL)

    qtd_cols_obrigatorias = min(6, df.shape[1])
    cols_obrigatorias = list(df.columns[:qtd_cols_obrigatorias])

    df = df.dropna(subset=cols_obrigatorias).copy()

    valores_invalidos = {"", "nan", "none", "null", "nat", "-"}
    for col in cols_obrigatorias:
        serie_limpa = df[col].astype(str).str.strip()
        df = df[~serie_limpa.str.lower().isin(valores_invalidos)]

    if df.shape[1] > 0:
        ids_numericos = pd.to_numeric(df.iloc[:, 0], errors="coerce")
        df = df[ids_numericos.notna()].copy()

    df = df.reset_index(drop=True)

    col_cidades = None
    for c in df.columns:
        if normalizar_texto(c) in {"cidades", "cidade", "municipios", "municipio"}:
            col_cidades = c
            break
    if col_cidades is None and df.shape[1] > 3:
        col_cidades = df.columns[3]

    col_nome_base = df.columns[5] if df.shape[1] > 5 else df.columns[0]
    cidade_col = df[col_cidades].astype(str).str.strip() if col_cidades is not None else pd.Series([""] * len(df))
    df["CIDADE_CLEAN"] = cidade_col

    col_lat_sheet = next((c for c in df.columns if normalizar_texto(c) in {"lat", "latitude"}), None)
    col_lon_sheet = next((c for c in df.columns if normalizar_texto(c) in {"lon", "lng", "long", "longitude"}), None)

    coords_resolvidas = [
        resolver_coordenada_ambiente(nome, cid)
        for nome, cid in zip(df[col_nome_base], df["CIDADE_CLEAN"])
    ]
    df["Lat"] = [pt[0] for pt in coords_resolvidas]
    df["Lon"] = [pt[1] for pt in coords_resolvidas]

    if col_lat_sheet and col_lon_sheet:
        lat_plan = pd.to_numeric(df[col_lat_sheet].astype(str).str.replace(",", ".", regex=False), errors="coerce")
        lon_plan = pd.to_numeric(df[col_lon_sheet].astype(str).str.replace(",", ".", regex=False), errors="coerce")
        mascara_plan = lat_plan.notna() & lon_plan.notna()
        df.loc[mascara_plan, "Lat"] = lat_plan[mascara_plan]
        df.loc[mascara_plan, "Lon"] = lon_plan[mascara_plan]

    df = aplicar_dispersao_sobreposicao(df)
    return df

# Função para carregar arquivo Excel do caminho exato
def carregar_excel_fato(caminho_exato):
    if os.path.exists(caminho_exato):
        try:
            return pd.read_excel(caminho_exato)
        except Exception:
            pass
    return None

df_spai = carregar_base_geral()
df_segmentos = carregar_excel_fato(CAMINHO_SEGMENTOS)
df_verticais = carregar_excel_fato(CAMINHO_VERTICAIS)
lista_verbetes = carregar_verbetes_json(CAMINHO_VERBETES)

# Função para consultar Verticais e Segmentos de um ambiente específico
def buscar_detalhes_ambiente(nome_ambiente):
    key = normalizar_texto(nome_ambiente)
    verts, segs = [], []
    
    if df_verticais is not None and not df_verticais.empty:
        col_n = None
        col_a = None
        for c in df_verticais.columns:
            if any(p in str(c).lower() for p in ["nome", "ambiente", "instituição", "instituicao"]):
                col_n = c
            if any(p in str(c).lower() for p in ["vertical", "segmento", "área", "area", "atuação", "atuacao"]):
                col_a = c
        col_n = col_n or df_verticais.columns[0]
        col_a = col_a or df_verticais.columns[-1]
        
        m = df_verticais[df_verticais[col_n].astype(str).apply(normalizar_texto) == key]
        if not m.empty:
            verts = sorted(m[col_a].dropna().astype(str).str.strip().unique())

    if df_segmentos is not None and not df_segmentos.empty:
        col_n = None
        col_a = None
        for c in df_segmentos.columns:
            if any(p in str(c).lower() for p in ["nome", "ambiente", "instituição", "instituicao"]):
                col_n = c
            if any(p in str(c).lower() for p in ["vertical", "segmento", "área", "area", "atuação", "atuacao"]):
                col_a = c
        col_n = col_n or df_segmentos.columns[0]
        col_a = col_a or df_segmentos.columns[-1]
        
        m = df_segmentos[df_segmentos[col_n].astype(str).apply(normalizar_texto) == key]
        if not m.empty:
            segs = sorted(m[col_a].dropna().astype(str).str.strip().unique())

    return verts, segs

# Extrai campos opcionais extras da planilha (Endereço, Site, E-mail, Telefone, Resolução)
def extrair_campo_opcional(row, palavras_chave, somente_email_ou_fone=False):
    valores_invalidos = {"", "nan", "none", "null", "nat", "-"}
    for col in row.index:
        c_norm = normalizar_texto(col)
        if any(p in c_norm for p in palavras_chave):
            val = str(row[col]).strip() if pd.notna(row[col]) else ""
            if val.lower() not in valores_invalidos:
                if somente_email_ou_fone:
                    tem_email = "@" in val
                    tem_fone = bool(re.search(r"\d{4,}", val))
                    if not (tem_email or tem_fone):
                        continue
                return val
    return ""

# Extrai exclusivamente a descrição textual da Resolução de Credenciamento
def extrair_texto_resolucao(row):
    valores_invalidos = {"", "nan", "none", "null", "nat", "-"}
    for col in row.index:
        c_norm = normalizar_texto(col)
        if "resolucao" in c_norm and not any(k in c_norm for k in ["link", "url"]):
            val = str(row[col]).strip() if pd.notna(row[col]) else ""
            if val.lower() not in valores_invalidos:
                texto_limpo = re.sub(r"https?://[^\s<>\"']+", "", val).strip(" -–—|()")
                return texto_limpo
    return ""

# Monta o dicionário completo de informações do ambiente selecionado (mapa ou lista)
def montar_dados_ambiente(row_sel, col_id_orig, col_nome_orig, num_cols):
    nome_env = str(row_sel[col_nome_orig]).strip()
    id_env = int(pd.to_numeric(row_sel[col_id_orig], errors="coerce") or 0)
    cat_env = formatar_categoria_exibicao(row_sel.iloc[1]) if num_cols > 1 else ""
    reg_env = str(row_sel.iloc[2]).strip() if num_cols > 2 else ""
    mun_env = str(row_sel.iloc[3]).strip() if num_cols > 3 else ""
    tipo_env = str(row_sel.iloc[4]).strip().title() if num_cols > 4 else ""

    endereco_env = extrair_campo_opcional(row_sel, ["endereco", "logradouro", "rua", "localizacao", "cep"])
    site_env = extrair_campo_opcional(row_sel, ["site", "website", "url", "portal", "pagina"])
    contato_env = extrair_campo_opcional(row_sel, ["email", "e-mail", "telefone", "fone", "whatsapp", "contato"], somente_email_ou_fone=True)
    resolucao_txt = extrair_texto_resolucao(row_sel)

    v_env, s_env = buscar_detalhes_ambiente(nome_env)

    return {
        "nome": nome_env,
        "id": id_env,
        "categoria": cat_env,
        "regiao": reg_env,
        "municipio": mun_env,
        "tipo": tipo_env,
        "endereco": endereco_env,
        "site": site_env,
        "contato": contato_env,
        "resolucao_txt": resolucao_txt,
        "verticais": v_env,
        "segmentos": s_env,
        "credenciado_fapesp": eh_credenciado_fapesp(nome_env),
    }

# Calcula o centro e o nível de zoom automático conforme os pontos filtrados
def calcular_enquadramento_mapa(df_pontos, filtro_regional_ativo=False):
    if df_pontos.empty:
        return {"lat": -22.3, "lon": -48.8}, 6.1

    lat_min, lat_max = df_pontos["Lat"].min(), df_pontos["Lat"].max()
    lon_min, lon_max = df_pontos["Lon"].min(), df_pontos["Lon"].max()

    centro = {
        "lat": float((lat_min + lat_max) / 2.0),
        "lon": float((lon_min + lon_max) / 2.0),
    }

    if not filtro_regional_ativo:
        return {"lat": -22.3, "lon": -48.8}, 6.1

    span = max(float(lat_max - lat_min), float(lon_max - lon_min))
    if span < 0.03:
        zoom = 12.2
    elif span < 0.15:
        zoom = 10.6
    elif span < 0.35:
        zoom = 9.4
    elif span < 0.9:
        zoom = 8.4
    elif span < 1.8:
        zoom = 7.7
    else:
        zoom = 7.0

    return centro, zoom

# Renderiza o Painel Lateral Sobreposto (Drawer) com detalhes, resolução textual, endereço, site e contato
def renderizar_drawer_detalhes(dados, state_key="ambiente_drawer_selecionado"):
    endereco_esc = html.escape(dados["endereco"]) if dados["endereco"] else f"{html.escape(dados['municipio'])} — RA de {html.escape(dados['regiao'])}, SP"
    regiao_esc = html.escape(dados["regiao"])
    nome_esc = html.escape(dados["nome"])
    tipo_esc = html.escape(dados["tipo"])
    cat_esc = html.escape(dados["categoria"])

    badge_fapesp_html = (
        '<span class="drawer-badge-fapesp">🔬 Credenciada FAPESP · PIPE</span>'
        if dados.get("credenciado_fapesp") else ""
    )

    res_txt = dados.get("resolucao_txt", "").strip()
    if res_txt:
        res_txt_esc = html.escape(res_txt)
        resolucao_block_html = (
            f'<div class="drawer-section-lbl">📜 Resolução de Credenciamento</div>'
            f'<div class="drawer-resolucao-box">'
            f'<div class="drawer-resolucao-txt">{res_txt_esc}</div>'
            f'</div>'
        )
    else:
        resolucao_block_html = (
            f'<div class="drawer-section-lbl">📜 Resolução de Credenciamento</div>'
            f'<div class="drawer-value"><i>Não informada na planilha.</i></div>'
        )

    site_raw = dados["site"].strip()
    if site_raw:
        site_url = site_raw if site_raw.startswith(("http://", "https://")) else f"https://{site_raw}"
    else:
        site_url = f"https://www.google.com/search?q={quote(dados['nome'] + ' ' + dados['municipio'])}"

    contato_raw = dados["contato"].strip()
    if "@" in contato_raw:
        contato_url = f"mailto:{contato_raw}"
        contato_lbl = "✉️ Entrar em Contato"
    elif contato_raw:
        digitos_fone = re.sub(r"\D", "", contato_raw)
        contato_url = f"tel:+55{digitos_fone}" if digitos_fone else f"https://www.google.com/search?q={quote(dados['nome'] + ' contato')}"
        contato_lbl = f"📞 {html.escape(contato_raw)}"
    else:
        contato_url = f"https://www.google.com/search?q={quote(dados['nome'] + ' ' + dados['municipio'] + ' contato')}"
        contato_lbl = "✉️ Contato Institucional"

    verts_html = html.escape(", ".join(dados["verticais"])) if dados["verticais"] else "<i>Não mapeadas na fase atual.</i>"
    segs_html = html.escape(", ".join(dados["segmentos"])) if dados["segmentos"] else "<i>Não mapeados na fase atual.</i>"

    c_hdr, c_close = st.columns([5, 1])
    with c_hdr:
        st.markdown("<div style='font-size:12px; font-weight:800; color:#005f73; text-transform:uppercase; letter-spacing:0.6px; padding-top:4px;'>🏛️ Ficha do Ambiente</div>", unsafe_allow_html=True)
    with c_close:
        if st.button("✕", key=f"fechar_drawer_btn_{state_key}", help="Fechar painel de detalhes", use_container_width=True):
            st.session_state[state_key] = None
            st.rerun()

    html_drawer = (
        f'<div class="drawer-panel">'
        f'<div class="drawer-badge-row">'
        f'<span class="drawer-badge-dark">ID #{dados["id"]}</span>'
        f'<span class="drawer-badge">{tipo_esc}</span>'
        f'<span class="drawer-badge">{cat_esc}</span>'
        f'{badge_fapesp_html}'
        f'</div>'
        f'<div class="drawer-title">{nome_esc}</div>'
        f'{resolucao_block_html}'
        f'<div class="drawer-section-lbl">📍 Endereço / Localização</div>'
        f'<div class="drawer-value">{endereco_esc}<div class="drawer-subvalue">Região Administrativa de {regiao_esc}</div></div>'
        f'<div class="drawer-section-lbl">💻 Verticais Tecnológicas</div>'
        f'<div class="drawer-value">{verts_html}</div>'
        f'<div class="drawer-section-lbl">🏢 Segmentos de Mercado</div>'
        f'<div class="drawer-value">{segs_html}</div>'
        f'<div class="drawer-actions">'
        f'<a href="{site_url}" target="_blank" rel="noopener noreferrer" class="drawer-btn-primary">🌐 Visitar Site</a>'
        f'<a href="{contato_url}" target="_blank" rel="noopener noreferrer" class="drawer-btn-secondary">{contato_lbl}</a>'
        f'</div>'
        f'</div>'
    )
    st.markdown(html_drawer, unsafe_allow_html=True)

# Renderiza o Painel Lateral (Drawer) específico dos CCDs / FAPESP (sem link para o portal)
CATEGORIA_DESCRICAO_CCD = {
    "Agricultura, Alimentação e Bioeconomia": "Produção agropecuária sustentável, sanidade animal e vegetal, segurança alimentar e bioeconomia.",
    "Saúde e Bem-Estar": "Pesquisas e tecnologias para o SUS, vigilância em saúde, doenças, biofármacos e cuidado.",
    "Energia, Clima e Sustentabilidade": "Transição energética, mitigação e adaptação às mudanças climáticas, restauração ambiental e recursos hídricos.",
    "Infraestrutura, Mobilidade e Cidades": "Planejamento urbano, mobilidade, habitação, infraestrutura viária e resiliência das cidades.",
    "Tecnologia, IA e Transformação Digital": "Inteligência artificial, dados, interoperabilidade e transformação digital de serviços públicos.",
    "Educação, Inclusão e Políticas Públicas": "Aprendizagem, inclusão e acessibilidade, tecnologia assistiva e avaliação de políticas públicas.",
    "Indústria, Materiais e Economia Circular": "Materiais, manufatura, reciclagem de resíduos e economia circular.",
}


def renderizar_drawer_ccd(dados_ccd, state_key="ccd_drawer_selecionado", df_ccds=None):
    titulo_esc = html.escape(str(dados_ccd["Título"]))
    cat = str(dados_ccd["Categoria"])
    cat_esc = html.escape(cat)
    sede_esc = html.escape(str(dados_ccd["Instituição-Sede"]))
    mun_esc = html.escape(str(dados_ccd["Município"]))
    end_esc = html.escape(str(dados_ccd["Endereço"]))
    parc_esc = html.escape(str(dados_ccd["Parceiros Públicos"]))
    resp_esc = html.escape(str(dados_ccd["Responsável"]))
    proc_esc = html.escape(str(dados_ccd["Processo"]))
    resumo_bruto = str(dados_ccd["Resumo"]).strip()
    resumo_esc = html.escape(resumo_bruto) if resumo_bruto else (
        "Descrição detalhada ainda não disponível nesta base. "
        "Consulte a página oficial do centro para escopo, metas e resultados."
    )
    descricao_area = html.escape(CATEGORIA_DESCRICAO_CCD.get(cat, ""))
    link = str(dados_ccd["Link"]).strip()
    maps_url = f"https://www.google.com/maps/search/?api=1&query={quote(str(dados_ccd['Instituição-Sede']) + ' ' + str(dados_ccd['Endereço']))}"

    outros_html = ""
    if df_ccds is not None and not df_ccds.empty:
        outros = df_ccds[
            (df_ccds["Categoria"] == cat) & (df_ccds["Título"] != dados_ccd["Título"])
        ]["Título"].tolist()
        if outros:
            itens = "".join(f'<div class="drawer-value">• {html.escape(str(t))}</div>' for t in outros[:6])
            restante = len(outros) - 6
            if restante > 0:
                itens += f'<div class="drawer-subvalue">+ {restante} outro(s) nesta área</div>'
            outros_html = f'<div class="drawer-section-lbl">🧭 Outros centros nesta área</div>{itens}'

    c_hdr, c_close = st.columns([5, 1])
    with c_hdr:
        st.markdown("<div style='font-size:12px; font-weight:800; color:#005f73; text-transform:uppercase; letter-spacing:0.6px; padding-top:4px;'>🔬 Ficha do CCD · FAPESP</div>", unsafe_allow_html=True)
    with c_close:
        if st.button("✕", key=f"fechar_drawer_ccd_{state_key}", help="Fechar painel de detalhes", use_container_width=True):
            st.session_state[state_key] = None
            st.rerun()

    botoes = f'<a href="{maps_url}" target="_blank" rel="noopener noreferrer" class="drawer-btn-secondary">📍 Ver sede no mapa</a>'
    if link and link.rstrip("/") != "https://ccd.fapesp.br":
        botoes += f' <a href="{html.escape(link)}" target="_blank" rel="noopener noreferrer" class="drawer-btn-secondary">🔗 Página oficial</a>'

    html_drawer = (
        f'<div class="drawer-panel">'
        f'<div class="drawer-badge-row">'
        f'<span class="drawer-badge-dark">CCD #{dados_ccd["ID"]}</span>'
        f'<span class="drawer-badge-fapesp">🔬 {proc_esc}</span>'
        f'</div>'
        f'<div class="drawer-title">{titulo_esc}</div>'
        f'<div class="drawer-section-lbl">🧭 Área temática FAPESP</div>'
        f'<div class="drawer-resolucao-box">'
        f'<div class="drawer-resolucao-txt">{cat_esc}</div>'
        f'<div class="drawer-subvalue">{descricao_area}</div>'
        f'</div>'
        f'<div class="drawer-section-lbl">📋 Sobre o centro</div>'
        f'<div class="drawer-value">{resumo_esc}</div>'
        f'<div class="drawer-section-lbl">🏛️ Instituição-sede</div>'
        f'<div class="drawer-value">{sede_esc}</div>'
        f'<div class="drawer-subvalue">{end_esc} ({mun_esc} - SP)</div>'
        f'<div class="drawer-section-lbl">🤝 Órgão(s) público(s) parceiro(s)</div>'
        f'<div class="drawer-value">{parc_esc}</div>'
        f'<div class="drawer-section-lbl">👩‍🔬 Pesquisador(a) responsável</div>'
        f'<div class="drawer-value">{resp_esc}</div>'
        f'{outros_html}'
        f'<div class="drawer-actions">{botoes}</div>'
        f'</div>'
    )
    st.markdown(html_drawer, unsafe_allow_html=True)

# Mapeamento mestre de dados do SPAI pelo Nome do Ambiente
col_spai_id = df_spai.columns[0]
col_spai_cat = df_spai.columns[1] if df_spai.shape[1] > 1 else None
col_spai_reg = df_spai.columns[2] if df_spai.shape[1] > 2 else None
col_spai_mun = df_spai.columns[3] if df_spai.shape[1] > 3 else None
col_spai_tipo = df_spai.columns[4] if df_spai.shape[1] > 4 else None
col_spai_nome = df_spai.columns[5] if df_spai.shape[1] > 5 else df_spai.columns[0]

MAPA_SPAI_DADOS = {}
for _, r in df_spai.iterrows():
    key = normalizar_texto(r[col_spai_nome])
    val_id = pd.to_numeric(r[col_spai_id], errors="coerce")
    MAPA_SPAI_DADOS[key] = {
        "ID": int(val_id) if pd.notna(val_id) else 0,
        "Categoria": formatar_categoria_exibicao(r[col_spai_cat]) if col_spai_cat and pd.notna(r[col_spai_cat]) else "",
        "Regiao": str(r[col_spai_reg]).strip() if col_spai_reg and pd.notna(r[col_spai_reg]) else "",
        "Municipio": str(r[col_spai_mun]).strip() if col_spai_mun and pd.notna(r[col_spai_mun]) else "",
        "Tipo": str(r[col_spai_tipo]).strip().title() if col_spai_tipo and pd.notna(r[col_spai_tipo]) else ""
    }

# Constrói os dados completos da ficha de um ambiente pelo nome (usado nas abas de Verticais e Segmentos)
def obter_dados_completos_por_nome(nome_ambiente):
    key = normalizar_texto(nome_ambiente)
    matches = df_spai[df_spai[col_spai_nome].astype(str).apply(normalizar_texto) == key]
    if not matches.empty:
        return montar_dados_ambiente(matches.iloc[0], col_spai_id, col_spai_nome, df_spai.shape[1])

    info = MAPA_SPAI_DADOS.get(key, {})
    v_env, s_env = buscar_detalhes_ambiente(nome_ambiente)
    return {
        "nome": str(nome_ambiente).strip(),
        "id": info.get("ID", 0),
        "categoria": info.get("Categoria", "Ambiente de Inovação"),
        "regiao": info.get("Regiao", "Não informada"),
        "municipio": info.get("Municipio", "São Paulo"),
        "tipo": info.get("Tipo", "Membro SPAI"),
        "endereco": "",
        "site": "",
        "contato": "",
        "resolucao_txt": "",
        "verticais": v_env,
        "segmentos": s_env,
        "credenciado_fapesp": eh_credenciado_fapesp(nome_ambiente),
    }

# ----------------------------------------------------
# BARRA LATERAL - NAVEGAÇÃO HIERÁRQUICA ALINHADA + FEEDBACK
# ----------------------------------------------------

if os.path.exists(CAMINHO_CTI):
    st.sidebar.image(CAMINHO_CTI, width='stretch')

if os.path.exists(CAMINHO_LOGO_HORIZONTAL):
    st.sidebar.image(CAMINHO_LOGO_HORIZONTAL, width='stretch')

if "painel_ativo_spai" not in st.session_state:
    st.session_state["painel_ativo_spai"] = "Visão Geral"

ESTRUTURA_MENU_SIDEBAR = [
    {
        "secao": "Análise do Ecossistema",
        "itens": [
            {"id": "Visão Geral", "rotulo": "Visão Geral", "subitem": False},
            {"id": "Verticais Tecnológicas", "rotulo": "`↳` Verticais Tecnológicas", "subitem": True},
            {"id": "Segmentos de Mercado", "rotulo": "`↳` Segmentos de Mercado", "subitem": True},
        ],
    },
    {
        "secao": "Apoio e Oportunidades",
        "itens": [
            {"id": "Dicionário de Inovação", "rotulo": "Dicionário de Inovação", "subitem": False},
            {"id": "Centros de Ciência para o Desenvolvimento (CCDs/FAPESP)", "rotulo": "Centros de Ciência para o Desenvolvimento (CCDs/FAPESP)", "subitem": False},
            {"id": "Editais e Programas em Aberto", "rotulo": "Editais e Programas em Aberto **EM CONSTRUÇÃO**", "subitem": False},
        ],
    },
]

for bloco_sec in ESTRUTURA_MENU_SIDEBAR:
    st.sidebar.markdown(
        f'<div class="sidebar-section-hdr">{html.escape(bloco_sec["secao"])}</div>',
        unsafe_allow_html=True,
    )
    for item_nav in bloco_sec["itens"]:
        painel_id = item_nav["id"]
        ativo = st.session_state["painel_ativo_spai"] == painel_id
        if st.sidebar.button(
            item_nav["rotulo"],
            key=f"nav_btn_{painel_id}",
            type="primary" if ativo else "secondary",
            use_container_width=True,
        ):
            st.session_state["painel_ativo_spai"] = painel_id
            st.rerun()

# Botão de Destaque para Formulário de Feedbacks e Sugestões (abaixo de Apoio e Oportunidades)
st.sidebar.markdown(
    f'<a href="{html.escape(URL_FORMS_FEEDBACK, quote=True)}" target="_blank" rel="noopener noreferrer" class="sidebar-feedback-cta">'
    f'<span class="sidebar-feedback-cta-left">'
    f'<span class="sidebar-feedback-cta-icon">💬</span>'
    f'<span style="display:flex; flex-direction:column;">'
    f'<span class="sidebar-feedback-cta-title">Enviar Feedback ou Sugestão</span>'
    f'<span class="sidebar-feedback-cta-sub">Reporte ajustes, correções ou melhorias</span>'
    f'</span>'
    f'</span>'
    f'<span class="sidebar-feedback-cta-arrow">↗</span>'
    f'</a>',
    unsafe_allow_html=True,
)

painel_selecionado = st.session_state["painel_ativo_spai"]

st.sidebar.markdown("---")

st.sidebar.markdown("📄 [**Acesse o Mapeamento de Ambientes de Inovação de São Paulo Ano-Base 2025**](https://drive.google.com/file/d/1cKcB8jkSQFSbfMoMK-bQAOCEo_NPZiX_/view?usp=sharing)")

st.sidebar.info("""
**Sistema Paulista de Ambientes de Inovação (SPAI)**

O **SPAI** é um programa da política pública de inovação do Estado de São Paulo, gerido pela **Secretaria de Ciência, Tecnologia e Inovação (SCTI-SP)**.

📌 **Objetivo:**
Incentivar investimentos em inovação, fortalecer a pesquisa científica e conectar parques tecnológicos, centros de inovação, incubadoras, centros de conexão e aceleradoras ao setor produtivo.

🔗 [Saiba mais no site oficial da SCTI](https://www.inovacao.sp.gov.br/sec_tecnologia_inovacao/programas/spai)
""")

st.sidebar.markdown("**Colaboradores:**")

if os.path.exists(CAMINHO_LOGO_JAPI):
    st.sidebar.image(CAMINHO_LOGO_JAPI, width='stretch')

# Função para renderização de painel fato com Grade de Cards + Lista de Ambientes
def renderizar_painel_fato(df_fato, titulo_item, item_plural, explicacao_conceitual):
    st.title(f"{item_plural}")
    st.caption(f"Mapeamento e distribuição de {item_plural.lower()} nos ambientes de inovação de São Paulo")

    st.markdown(f"""
    <div class="concept-card">
        <div class="concept-title">💡 Significado Prático para Inovação e Empreendedorismo</div>
        <div class="concept-text">{explicacao_conceitual}</div>
    </div>
    """, unsafe_allow_html=True)

    st.info(f"ℹ️ **Mapeamento 2025:** Os dados referentes a **{item_plural}** contemplam os **68 ambientes de inovação** participantes do Mapeamento 2025. Os dados dos demais ambientes serão incorporados após a conclusão do Mapeamento 2026.")

    st.markdown("---")

    if df_fato is None or df_fato.empty:
        st.warning(f"⚠️ A planilha de {item_plural} não foi localizada no caminho especificado.")
        uploaded_file = st.file_uploader(f"Enviar arquivo de {item_plural}", type=["xlsx", "xls"], key=f"up_{titulo_item}")
        if uploaded_file is not None:
            try:
                df_fato = pd.read_excel(uploaded_file)
                st.success(f"Arquivo de {item_plural} carregado com sucesso!")
            except Exception as e:
                st.error(f"Erro ao processar o arquivo enviado: {e}")

    if df_fato is not None and not df_fato.empty:
        cols = list(df_fato.columns)

        def encontrar_coluna(palavras):
            for p in palavras:
                for col in cols:
                    if p.lower() in str(col).lower():
                        return col
            return None

        col_id_fato = encontrar_coluna(["id", "código", "codigo"]) or cols[0]
        col_nome = encontrar_coluna(["nome", "ambiente", "instituição", "instituicao"]) or (cols[1] if len(cols) > 1 else cols[0])
        col_atuacao = encontrar_coluna(["vertical", "segmento", "área", "area", "atuação", "atuacao"]) or cols[-1]

        df_base = df_fato.copy()

        def extrair_dado_spai(row, propriedade):
            key = normalizar_texto(row[col_nome])
            if key in MAPA_SPAI_DADOS and MAPA_SPAI_DADOS[key].get(propriedade):
                return MAPA_SPAI_DADOS[key][propriedade]
            return ""

        df_base["SPAI_ID"] = df_base.apply(lambda r: extrair_dado_spai(r, "ID"), axis=1)
        df_base["SPAI_Categoria"] = df_base.apply(lambda r: extrair_dado_spai(r, "Categoria"), axis=1)
        df_base["SPAI_Regiao"] = df_base.apply(lambda r: extrair_dado_spai(r, "Regiao"), axis=1)
        df_base["SPAI_Municipio"] = df_base.apply(lambda r: extrair_dado_spai(r, "Municipio"), axis=1)
        df_base["SPAI_Tipo"] = df_base.apply(lambda r: extrair_dado_spai(r, "Tipo"), axis=1)

        st.markdown("<h4 style='text-align: center; color: #005f73; margin-bottom: 12px;'>🔍 Filtros de Ambientes</h4>", unsafe_allow_html=True)

        cats_unicas = [c for c in df_base["SPAI_Categoria"].unique() if c != ""]
        cats_ordenadas = ordenar_categorias_prioritarias(cats_unicas)
        cats_opts = ["Todas"] + cats_ordenadas

        col_f1, col_f2, col_f3 = st.columns([1, 8, 1])
        with col_f2:
            st.markdown("<div style='text-align: center; font-size: 13px; font-weight: 700; color:#0f172a; margin-bottom: 4px;'>Categoria do Ambiente:</div>", unsafe_allow_html=True)
            if hasattr(st, "pills"):
                cat_sel = st.pills(f"cat_{titulo_item}", cats_opts, default="Todas", label_visibility="collapsed")
            else:
                cat_sel = st.selectbox(f"Categoria ({titulo_item}):", cats_opts, label_visibility="collapsed")

        df_filt_f = df_base.copy()
        if cat_sel and cat_sel != "Todas":
            df_filt_f = df_filt_f[df_filt_f["SPAI_Categoria"] == cat_sel]

        f_cols = st.columns(4)

        atuacao_list = ["Todos"] + sorted([a for a in df_filt_f[col_atuacao].dropna().astype(str).str.strip().unique() if a != ""])
        item_sel = f_cols[0].selectbox(f"{titulo_item}:", atuacao_list, key=f"item_{titulo_item}")
        if item_sel != "Todos":
            df_filt_f = df_filt_f[df_filt_f[col_atuacao].astype(str).str.strip() == item_sel]

        reg_list = ["Todas"] + sorted([r for r in df_filt_f["SPAI_Regiao"].unique() if r != ""])
        reg_sel = f_cols[1].selectbox("Região Administrativa:", reg_list, key=f"reg_{titulo_item}")
        if reg_sel != "Todas":
            df_filt_f = df_filt_f[df_filt_f["SPAI_Regiao"] == reg_sel]

        mun_list = ["Todos"] + sorted([m for m in df_filt_f["SPAI_Municipio"].unique() if m != ""])
        mun_sel = f_cols[2].selectbox("Município:", mun_list, key=f"mun_{titulo_item}")
        if mun_sel != "Todos":
            df_filt_f = df_filt_f[df_filt_f["SPAI_Municipio"] == mun_sel]

        tipo_list = ["Todos"] + sorted([t for t in df_filt_f["SPAI_Tipo"].unique() if t != ""])
        tipo_sel = f_cols[3].selectbox("Tipo (Pleno / Associado):", tipo_list, key=f"tipo_{titulo_item}")
        if tipo_sel != "Todos":
            df_filt_f = df_filt_f[df_filt_f["SPAI_Tipo"] == tipo_sel]

        st.markdown("---")

        total_amb = df_filt_f[col_nome].nunique()
        total_items = df_filt_f[col_atuacao].nunique()
        total_muns = df_filt_f["SPAI_Municipio"].replace("", None).dropna().nunique()
        if total_muns == 0:
            total_muns = total_amb
        media_items = round(len(df_filt_f) / max(total_amb, 1), 1)

        k1, k2, k3, k4 = st.columns(4)
        k1.markdown(f'<div class="metric-card"><div class="metric-val">{total_amb}</div><div class="metric-lbl">Ambientes Mapeados</div></div>', unsafe_allow_html=True)
        k2.markdown(f'<div class="metric-card"><div class="metric-val">{total_items}</div><div class="metric-lbl">{item_plural}</div></div>', unsafe_allow_html=True)
        k3.markdown(f'<div class="metric-card"><div class="metric-val">{total_muns}</div><div class="metric-lbl">Municípios Atendidos</div></div>', unsafe_allow_html=True)
        k4.markdown(f'<div class="metric-card"><div class="metric-val">{media_items}</div><div class="metric-lbl">Média / Ambiente</div></div>', unsafe_allow_html=True)

        st.markdown("---")

        key_card_sel = f"card_ativo_{titulo_item}"
        key_drawer_fato = f"drawer_fato_{titulo_item}"
        if key_card_sel not in st.session_state:
            st.session_state[key_card_sel] = None
        if key_drawer_fato not in st.session_state:
            st.session_state[key_drawer_fato] = None

        st.subheader(f"📊 Distribuição por {titulo_item}")
        st.caption(f"Selecione o botão abaixo de um card de {titulo_item.lower()} para visualizar a lista de ambientes que atuam na área.")

        df_dist = df_filt_f.groupby(col_atuacao)[col_nome].nunique().reset_index()
        df_dist.columns = [titulo_item, "Quantidade de Ambientes"]
        df_dist = df_dist.sort_values(by="Quantidade de Ambientes", ascending=False).reset_index(drop=True)

        if not df_dist.empty:
            total_ocorrencias = df_dist["Quantidade de Ambientes"].sum()
            categorias_top9 = set(df_dist.iloc[:9][titulo_item].astype(str).str.strip().tolist())

            if len(df_dist) > 10:
                top9 = df_dist.iloc[:9].copy()
                outros_qtd = df_dist.iloc[9:]["Quantidade de Ambientes"].sum()
                outros_df = pd.DataFrame([{titulo_item: "Outros", "Quantidade de Ambientes": outros_qtd}])
                df_cards = pd.concat([top9, outros_df], ignore_index=True)
            else:
                df_cards = df_dist.head(10).copy()

            df_cards["Percentual"] = (df_cards["Quantidade de Ambientes"] / max(total_ocorrencias, 1)) * 100

            card_ativo_atual = st.session_state.get(key_card_sel)
            nomes_validos_cards = df_cards[titulo_item].astype(str).str.strip().tolist()
            if card_ativo_atual and card_ativo_atual not in nomes_validos_cards:
                st.session_state[key_card_sel] = None
                st.session_state[key_drawer_fato] = None
                card_ativo_atual = None

            top2_df = df_cards.iloc[:2]
            restante_df = df_cards.iloc[2:10]

            cols_top = st.columns(2)
            for idx_t, (_, row) in enumerate(top2_df.iterrows()):
                nome_cat = str(row[titulo_item]).strip()
                nome_cat_esc = html.escape(nome_cat)
                qtd_cat = int(row["Quantidade de Ambientes"])
                pct_str = formatar_percentual_ptbr(row["Percentual"])
                icone = obter_icone_svg(nome_cat, cor="#ffffff", tamanho=34)
                lbl_amb = "ambiente" if qtd_cat == 1 else "ambientes"
                selecionado = (card_ativo_atual == nome_cat)
                cls_sel = " is-selected" if selecionado else ""
                cta_block = '<div class="dist-card-top-cta">Listando ambientes ▾</div>' if selecionado else ""

                with cols_top[idx_t]:
                    st.markdown(
                        f'<div class="dist-card-top{cls_sel}">'
                        f'<div class="dist-card-top-main">'
                        f'<div class="dist-card-top-left">'
                        f'<div class="dist-card-top-icon">{icone}</div>'
                        f'<div class="dist-card-top-title">{nome_cat_esc}</div>'
                        f'</div>'
                        f'<div class="dist-card-top-right">'
                        f'<div class="dist-card-top-pct">{pct_str}</div>'
                        f'<div class="dist-card-top-sub">{qtd_cat} {lbl_amb}</div>'
                        f'</div>'
                        f'</div>'
                        f'{cta_block}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                    if st.button(
                        f"{'✕ Fechar lista' if selecionado else '📂 Abrir ambientes'} · {nome_cat}",
                        key=f"btn_card_top_{titulo_item}_{idx_t}_{nome_cat}",
                        type="primary" if selecionado else "secondary",
                        use_container_width=True,
                    ):
                        if selecionado:
                            st.session_state[key_card_sel] = None
                            st.session_state[key_drawer_fato] = None
                        else:
                            st.session_state[key_card_sel] = nome_cat
                            st.session_state[key_drawer_fato] = None
                        st.rerun()

            if not restante_df.empty:
                st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
                restante_rows = list(restante_df.iterrows())
                for start_idx in range(0, len(restante_rows), 4):
                    lote = restante_rows[start_idx:start_idx + 4]
                    cols_sub = st.columns(4)
                    for col_idx, (idx_r, row) in enumerate(lote):
                        nome_cat = str(row[titulo_item]).strip()
                        nome_cat_esc = html.escape(nome_cat)
                        qtd_cat = int(row["Quantidade de Ambientes"])
                        pct_str = formatar_percentual_ptbr(row["Percentual"])
                        icone = obter_icone_svg(nome_cat, cor="#005f73", tamanho=24)
                        lbl_amb = "ambiente" if qtd_cat == 1 else "ambientes"
                        selecionado = (card_ativo_atual == nome_cat)
                        cls_sel = " is-selected" if selecionado else ""
                        cta_block = '<div class="dist-card-sub-cta">Listando ambientes ▾</div>' if selecionado else ""

                        with cols_sub[col_idx]:
                            st.markdown(
                                f'<div class="dist-card-sub{cls_sel}">'
                                f'<div>'
                                f'<div class="dist-card-sub-hdr">'
                                f'<div class="dist-card-sub-title">{nome_cat_esc}</div>'
                                f'<div class="dist-card-sub-icon">{icone}</div>'
                                f'</div>'
                                f'</div>'
                                f'<div>'
                                f'<div class="dist-card-sub-ftr">'
                                f'<div class="dist-card-sub-pct">{pct_str}</div>'
                                f'<div class="dist-card-sub-qtd">{qtd_cat} {lbl_amb}</div>'
                                f'</div>'
                                f'{cta_block}'
                                f'</div>'
                                f'</div>',
                                unsafe_allow_html=True,
                            )
                            if st.button(
                                f"{'✕ Fechar' if selecionado else '📂 Ambientes'} ({qtd_cat})",
                                key=f"btn_card_sub_{titulo_item}_{idx_r}_{nome_cat}",
                                type="primary" if selecionado else "secondary",
                                use_container_width=True,
                            ):
                                if selecionado:
                                    st.session_state[key_card_sel] = None
                                    st.session_state[key_drawer_fato] = None
                                else:
                                    st.session_state[key_card_sel] = nome_cat
                                    st.session_state[key_drawer_fato] = None
                                st.rerun()

            # ----------------------------------------------------
            # LISTA INTERATIVA DE AMBIENTES DO CARD CLICADO
            # ----------------------------------------------------
            card_selecionado = st.session_state.get(key_card_sel)
            if card_selecionado:
                st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

                if card_selecionado == "Outros" and len(df_dist) > 10:
                    df_amb_sel = df_filt_f[~df_filt_f[col_atuacao].astype(str).str.strip().isin(categorias_top9)].copy()
                else:
                    df_amb_sel = df_filt_f[df_filt_f[col_atuacao].astype(str).str.strip() == card_selecionado].copy()

                df_amb_unicos = (
                    df_amb_sel[[col_nome, "SPAI_Categoria", "SPAI_Regiao", "SPAI_Municipio", "SPAI_Tipo"]]
                    .drop_duplicates(subset=[col_nome])
                    .sort_values(by=col_nome)
                    .reset_index(drop=True)
                )

                b_col1, b_col2 = st.columns([5.5, 1.2], vertical_alignment="center")
                with b_col1:
                    st.markdown(
                        f'<div class="fato-lista-banner">'
                        f'<div>'
                        f'<div class="fato-lista-banner-title">🏛️ Ambientes com atuação em: {html.escape(card_selecionado)}</div>'
                        f'<div class="fato-lista-banner-sub">{len(df_amb_unicos)} {"ambiente encontrado" if len(df_amb_unicos) == 1 else "ambientes encontrados"} · Clique em um ambiente para abrir sua ficha completa</div>'
                        f'</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                with b_col2:
                    if st.button("✕ Fechar lista", key=f"fechar_lista_fato_{titulo_item}", use_container_width=True):
                        st.session_state[key_card_sel] = None
                        st.session_state[key_drawer_fato] = None
                        st.rerun()

                drawer_fato_ativo = st.session_state.get(key_drawer_fato)
                if drawer_fato_ativo is not None:
                    col_lista_f, col_drawer_f = st.columns([5.5, 4.5], vertical_alignment="top")
                else:
                    col_lista_f = st.container()
                    col_drawer_f = None

                with col_lista_f:
                    busca_lista_fato = st.text_input(
                        label="Filtrar ambientes desta lista",
                        placeholder=f"🔎 Filtrar ambientes de {card_selecionado} por nome ou município...",
                        key=f"busca_lista_{titulo_item}_{card_selecionado}",
                        label_visibility="collapsed",
                    )

                    df_lista_exibir = df_amb_unicos.copy()
                    if busca_lista_fato.strip():
                        t_b = normalizar_texto(busca_lista_fato)
                        df_lista_exibir = df_lista_exibir[
                            df_lista_exibir.apply(
                                lambda r: t_b in normalizar_texto(f"{r[col_nome]} {r['SPAI_Municipio']} {r['SPAI_Categoria']}"),
                                axis=1,
                            )
                        ].reset_index(drop=True)

                    nome_ativo_fato = drawer_fato_ativo["nome"] if drawer_fato_ativo else ""
                    altura_container = min(440, max(160, len(df_lista_exibir) * 58 + 30))

                    with st.container(height=altura_container, border=True):
                        if df_lista_exibir.empty:
                            st.info("Nenhum ambiente encontrado para o filtro digitado.")
                        else:
                            for idx_a, row_a in df_lista_exibir.iterrows():
                                nome_a = str(row_a[col_nome]).strip().replace("`", "")
                                mun_a = str(row_a["SPAI_Municipio"]).strip().replace("`", "")
                                cat_a = str(row_a["SPAI_Categoria"]).strip().replace("`", "")
                                sub_info = " · ".join([p for p in [mun_a, cat_a] if p])
                                rotulo_btn_a = f"{nome_a} · {sub_info} `Ver ficha ➔`" if sub_info else f"{nome_a} `Ver ficha ➔`"
                                esta_ativo_a = (nome_a == nome_ativo_fato)

                                if st.button(
                                    rotulo_btn_a,
                                    key=f"fato_env_btn_{titulo_item}_{card_selecionado}_{idx_a}_{nome_a}",
                                    type="primary" if esta_ativo_a else "secondary",
                                    use_container_width=True,
                                ):
                                    st.session_state[key_drawer_fato] = obter_dados_completos_por_nome(nome_a)
                                    st.rerun()

                if col_drawer_f is not None and st.session_state.get(key_drawer_fato) is not None:
                    with col_drawer_f:
                        renderizar_drawer_detalhes(st.session_state[key_drawer_fato], state_key=key_drawer_fato)


# ====================================================
# PAINEL 1: VISÃO GERAL
# ====================================================
if painel_selecionado == "Visão Geral":
    if os.path.exists(CAMINHO_LOGO_SPAI_VERTICAL):
        st.image(CAMINHO_LOGO_SPAI_VERTICAL, width='stretch')
    else:
        st.title("Visão Geral dos Ambientes de Inovação")
        st.caption("Sistema Paulista de Ambientes de Inovação — Secretaria de Ciência, Tecnologia e Inovação de SP")

    total_membros = len(df_spai)

    if df_spai.shape[1] > 4:
        tipo_col = df_spai.iloc[:, 4].astype(str).str.strip().str.title()
        plenos = (tipo_col == 'Pleno').sum()
        associados = (tipo_col == 'Associado').sum()
    else:
        plenos, associados = 0, 0

    col_cidades_vg = None
    for c in df_spai.columns:
        if normalizar_texto(c) in {"cidades", "cidade", "municipios", "municipio"}:
            col_cidades_vg = c
            break
    if col_cidades_vg is not None:
        municipios_count = df_spai[col_cidades_vg].dropna().astype(str).str.strip().nunique()
    elif df_spai.shape[1] > 3:
        municipios_count = df_spai.iloc[:, 3].dropna().astype(str).str.strip().nunique()
    else:
        municipios_count = 0

    regioes_count = df_spai.iloc[:, 2].dropna().astype(str).str.strip().nunique() if df_spai.shape[1] > 2 else 0

    if df_spai.shape[1] > 1:
        cat_col = df_spai.iloc[:, 1].astype(str).str.strip().str.upper()
        parques = cat_col.str.contains('PARQUE', na=False).sum()
        incubadoras = cat_col.str.contains('INCUBADORA', na=False).sum()
        centros = cat_col.str.contains('CENTRO DE INOV', na=False).sum()
        centros_conexao = (cat_col.str.contains('HUB', na=False) | cat_col.str.contains('CONEX', na=False)).sum()
        aceleradoras = cat_col.str.contains('ACELERADORA', na=False).sum()
        outros = total_membros - (parques + incubadoras + centros + centros_conexao + aceleradoras)
        if outros < 0: outros = 0
    else:
        parques = incubadoras = centros = centros_conexao = aceleradoras = outros = 0

    top1, top2, top3, top4, top5 = st.columns([1.45, 1, 1, 1, 1])
    top1.markdown(f'''
        <div class="kpi-box-membros">
            <div class="kpi-val-membros">{total_membros}</div>
            <div class="kpi-lbl-membros">Total de Membros SPAI</div>
        </div>
    ''', unsafe_allow_html=True)
    top2.markdown(f'<div class="kpi-box-top"><div class="kpi-val-top">{plenos}</div><div class="kpi-lbl-top">Membros Plenos</div></div>', unsafe_allow_html=True)
    top3.markdown(f'<div class="kpi-box-top"><div class="kpi-val-top">{associados}</div><div class="kpi-lbl-top">Membros Associados</div></div>', unsafe_allow_html=True)
    top4.markdown(f'<div class="kpi-box-top"><div class="kpi-val-top">{municipios_count}</div><div class="kpi-lbl-top">Municípios</div></div>', unsafe_allow_html=True)
    top5.markdown(f'<div class="kpi-box-top"><div class="kpi-val-top">{regioes_count}</div><div class="kpi-lbl-top">Regiões Administrativas</div></div>', unsafe_allow_html=True)

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    base_total = max(total_membros, 1)
    destaques_principais = [
        {
            "valor": parques,
            "label": "Parques Tecnológicos",
            "icone": obter_icone_formato_spai("parque", cor="#005f73", tamanho=22),
            "tooltip_html": (
                '<span class="help-tip-wrap">'
                '<span class="help-tip-btn" tabindex="0" aria-label="Explicação sobre Parques Tecnológicos">?</span>'
                '<div class="help-tip-popover" role="tooltip">'
                '<p><strong>Parques Tecnológicos</strong> são complexos de desenvolvimento econômico e tecnológico formalmente ligados a '
                'centros de excelência tecnológica, universidades e/ou centros de pesquisa, que visam fomentar economias baseadas no conhecimento '
                'por meio da integração entre pesquisa científica e tecnológica, empresas e organizações governamentais em um mesmo local físico.</p>'
                '<p><strong>Infraestrutura e serviços:</strong> além de prover espaço para negócios baseados em conhecimento e apoiar as inter-relações '
                'entre esses grupos, podem abrigar centros de pesquisa, desenvolvimento tecnológico, inovação, incubação, treinamento e prospecção, '
                'bem como servir de infraestrutura para feiras, exposições e desenvolvimento mercadológico.</p>'
                '</div>'
                '</span>'
            ),
        },
        {
            "valor": centros,
            "label": "Centros de Inovação",
            "icone": obter_icone_formato_spai("centro_inovacao", cor="#005f73", tamanho=22),
            "tooltip_html": (
                '<span class="help-tip-wrap">'
                '<span class="help-tip-btn" tabindex="0" aria-label="Explicação sobre Centros de Inovação Tecnológica">?</span>'
                '<div class="help-tip-popover" role="tooltip">'
                '<p><strong>Centro de Inovação Tecnológica</strong> é o empreendimento que concentra, integra e oferece um conjunto de mecanismos e serviços '
                'de suporte ao processo de inovação tecnológica das empresas, constituindo-se, também, em espaço de interação empresarial-acadêmica '
                'para o desenvolvimento de setores econômicos.</p>'
                '</div>'
                '</span>'
            ),
        },
        {
            "valor": incubadoras,
            "label": "Incubadoras",
            "icone": obter_icone_formato_spai("incubadora", cor="#005f73", tamanho=22),
            "tooltip_html": (
                '<span class="help-tip-wrap">'
                '<span class="help-tip-btn" tabindex="0" aria-label="Explicação sobre Incubadoras">?</span>'
                '<div class="help-tip-popover help-tip-popover-right" role="tooltip">'
                '<p><strong>Incubadoras</strong> são empreendimentos que, por tempo limitado, oferecem espaço físico para instalação de empresas e empreendimentos nascentes '
                'voltados ao desenvolvimento de produtos e processos intensivos em conhecimento, disponibilizando suporte gerencial e tecnológico, assim como outros serviços '
                'correlatos de valor agregado, com vista ao seu crescimento e consolidação.</p>'
                '</div>'
                '</span>'
            ),
        },
    ]

    dest_cols = st.columns(3)
    for col_d, item_d in zip(dest_cols, destaques_principais):
        qtd_d = int(item_d["valor"])
        pct_num = (qtd_d / base_total) * 100
        pct_fmt = formatar_percentual_ptbr(pct_num)
        largura_barra = min(max(pct_num, 0.0), 100.0)

        col_d.markdown(
            f'<div class="formato-destaque-card">'
            f'<div>'
            f'<div class="formato-destaque-top">'
            f'<div class="formato-destaque-val">{qtd_d}</div>'
            f'<div class="formato-destaque-icon">{item_d["icone"]}</div>'
            f'</div>'
            f'<div class="formato-destaque-lbl"><span>{item_d["label"]}</span>{item_d["tooltip_html"]}</div>'
            f'</div>'
            f'<div class="formato-destaque-meta">'
            f'<div class="formato-destaque-prop">'
            f'<span>{qtd_d} de {total_membros}</span>'
            f'<strong>{pct_fmt}</strong>'
            f'</div>'
            f'<div class="formato-progress-track">'
            f'<div class="formato-progress-fill" style="width: {largura_barra:.1f}%;"></div>'
            f'</div>'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    pct_conexao = formatar_percentual_ptbr((centros_conexao / base_total) * 100)
    pct_acel = formatar_percentual_ptbr((aceleradoras / base_total) * 100)
    pct_outros = formatar_percentual_ptbr((outros / base_total) * 100)
    icone_distrito = obter_icone_formato_spai("distrito", cor="#005f73", tamanho=18)

    html_faixa_sec = (
        f'<div class="formato-sec-bar">'
        f'<div class="formato-sec-item">'
        f'<span class="formato-sec-lbl">Centros de Conexão</span>'
        f'<div class="formato-sec-right"><span class="formato-sec-val">{centros_conexao}</span><span class="formato-sec-pct">({pct_conexao})</span></div>'
        f'</div>'
        f'<div class="formato-sec-item">'
        f'<span class="formato-sec-lbl">Aceleradoras</span>'
        f'<div class="formato-sec-right"><span class="formato-sec-val">{aceleradoras}</span><span class="formato-sec-pct">({pct_acel})</span></div>'
        f'</div>'
        f'<div class="formato-sec-item">'
        f'<span class="formato-sec-lbl">Outros Formatos</span>'
        f'<div class="formato-sec-right"><span class="formato-sec-val">{outros}</span><span class="formato-sec-pct">({pct_outros})</span></div>'
        f'</div>'
        f'<div class="formato-sec-item-distrito">'
        f'<span class="formato-sec-lbl-distrito">'
        f'{icone_distrito}'
        f'<span>Distritos de Inovação</span>'
        f'<span class="help-tip-wrap">'
        f'<span class="help-tip-btn" tabindex="0" aria-label="Explicação sobre Distritos de Inovação">?</span>'
        f'<div class="help-tip-popover help-tip-popover-right" role="tooltip">'
        f'<p><strong>Distritos de Inovação</strong> são áreas urbanas planejadas que integram universidades, centros de pesquisa, '
        f'empresas e startups em um mesmo território conectado, estimulando a transferência de conhecimento, a revitalização urbana e a economia criativa.</p>'
        f'<p><strong>Por que ainda não há membros consolidados:</strong> trata-se de uma modalidade em estruturação territorial e institucional no Estado '
        f'(como a implantação do Distrito de Inovação de São Paulo na região da Cidade Universitária / Butantã), cujos critérios de credenciamento no SPAI ainda estão sendo regulamentados.</p>'
        f'</div>'
        f'</span>'
        f'</span>'
        f'<div class="formato-sec-right"><span class="badge-em-formacao">Em formação</span></div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(html_faixa_sec, unsafe_allow_html=True)

    st.markdown("<hr style='margin: 16px 0 14px 0; border-color: #e2e8f0;'>", unsafe_allow_html=True)

    # ----------------------------------------------------
    # 1. BARRA DE FILTROS COMPACTA E ALINHADA
    # ----------------------------------------------------
    rotulo_todos = f"Todos ({total_membros})"
    rotulo_plenos = f"Plenos ({plenos})"
    rotulo_associados = f"Associados ({associados})"
    opcoes_tipo_display = [rotulo_todos, rotulo_plenos, rotulo_associados]

    if "tipo_membro_vg" not in st.session_state or st.session_state["tipo_membro_vg"] not in opcoes_tipo_display:
        st.session_state["tipo_membro_vg"] = rotulo_todos
    if "cat_pills_vg" not in st.session_state:
        st.session_state["cat_pills_vg"] = "Todas"
    if "regiao_sel_vg" not in st.session_state:
        st.session_state["regiao_sel_vg"] = "Todas"
    if "cidade_sel_vg" not in st.session_state:
        st.session_state["cidade_sel_vg"] = "Todas"
    if "busca_nome_vg" not in st.session_state:
        st.session_state["busca_nome_vg"] = ""
    if "filtro_fapesp_vg" not in st.session_state:
        st.session_state["filtro_fapesp_vg"] = False
    if "ambiente_drawer_selecionado" not in st.session_state:
        st.session_state["ambiente_drawer_selecionado"] = None
    if "ultimo_ponto_mapa" not in st.session_state:
        st.session_state["ultimo_ponto_mapa"] = []

    def resetar_filtros_vg():
        st.session_state["tipo_membro_vg"] = rotulo_todos
        st.session_state["cat_pills_vg"] = "Todas"
        st.session_state["regiao_sel_vg"] = "Todas"
        st.session_state["cidade_sel_vg"] = "Todas"
        st.session_state["busca_nome_vg"] = ""
        st.session_state["filtro_fapesp_vg"] = False
        st.session_state["ambiente_drawer_selecionado"] = None
        st.session_state["ultimo_ponto_mapa"] = []

    hdr_f, btn_f = st.columns([6, 1], vertical_alignment="center")
    with hdr_f:
        st.markdown("<div style='font-size:15.5px; font-weight:800; color:#0f172a;'>🔍 Explorar Ambientes de Inovação</div>", unsafe_allow_html=True)
    with btn_f:
        st.button("↺ Limpar filtros", key="btn_limpar_filtros_vg", on_click=resetar_filtros_vg, use_container_width=True)

    f_col1, f_col2, f_col3 = st.columns([2.2, 1.4, 1.4], vertical_alignment="bottom")

    with f_col1:
        html_tipo_hdr = (
            '<div class="tipo-membro-hdr">'
            '<span>Tipo de Membro</span>'
            '<span class="help-tip-wrap">'
            '<span class="help-tip-btn" tabindex="0" aria-label="Explicação sobre Tipo de Membro">?</span>'
            '<div class="help-tip-popover" role="tooltip">'
            '<p><strong>Membros plenos</strong> são ambientes de inovação geridos por organizações sem fins lucrativos ou públicas. '
            'Eles podem receber recursos do Governo do Estado por meio de convênios e termos de fomento.</p>'
            '<div class="help-tip-sublist">'
            '<div class="help-tip-sublist-item"><strong>1. Credenciamento:</strong> O procedimento para credenciamento é de fluxo contínuo e pode ser solicitado a qualquer momento pelo e-mail spai@scti.sp.gov.br. É possível agendar uma reunião para alinhamento e revisão de documentos.</div>'
            '<div class="help-tip-sublist-item"><strong>2. Documentação:</strong> As regras e a lista de documentos necessários constam na regulamentação do Programa.</div>'
            '</div>'
            '<p><strong>Membros associados</strong> são ambientes de inovação geridos por organizações privadas com fins lucrativos. '
            'Embora não possam receber recursos orçamentários, eles podem participar em editais de financiamento e programas de capacitação.</p>'
            '</div>'
            '</span>'
            '</div>'
        )
        st.markdown(html_tipo_hdr, unsafe_allow_html=True)
        if hasattr(st, "segmented_control"):
            tipo_sel_display = st.segmented_control(
                label="Tipo de Membro",
                options=opcoes_tipo_display,
                key="tipo_membro_vg",
                label_visibility="collapsed",
            )
            if not tipo_sel_display:
                tipo_sel_display = rotulo_todos
        else:
            tipo_sel_display = st.radio(
                "Tipo de Membro",
                opcoes_tipo_display,
                key="tipo_membro_vg",
                horizontal=True,
                label_visibility="collapsed",
            )

    df_por_tipo = df_spai.copy()
    if "Plenos" in str(tipo_sel_display) and df_por_tipo.shape[1] > 4:
        df_por_tipo = df_por_tipo[df_por_tipo.iloc[:, 4].astype(str).str.strip().str.title() == "Pleno"]
    elif "Associados" in str(tipo_sel_display) and df_por_tipo.shape[1] > 4:
        df_por_tipo = df_por_tipo[df_por_tipo.iloc[:, 4].astype(str).str.strip().str.title() == "Associado"]

    cats_series = df_por_tipo.iloc[:, 1].apply(formatar_categoria_exibicao)
    contagem_cats = cats_series[cats_series != ""].value_counts().to_dict()
    cats_ordenadas = ordenar_categorias_prioritarias(list(contagem_cats.keys()))

    mapa_label_para_cat = {"Todas": "Todas"}
    opcoes_categorias_display = ["Todas"]
    for c in cats_ordenadas:
        qtd_c = contagem_cats.get(c, 0)
        lbl_c = f"{c} ({qtd_c})"
        opcoes_categorias_display.append(lbl_c)
        mapa_label_para_cat[lbl_c] = c

    cat_atual_limpa = mapa_label_para_cat.get(st.session_state["cat_pills_vg"], "Todas")
    if cat_atual_limpa == "Todas":
        st.session_state["cat_pills_vg"] = "Todas"
    else:
        correspondente = [lbl for lbl, raw in mapa_label_para_cat.items() if raw == cat_atual_limpa]
        st.session_state["cat_pills_vg"] = correspondente[0] if correspondente else "Todas"

    df_pos_cat = df_por_tipo.copy()
    if cat_atual_limpa != "Todas":
        df_pos_cat = df_pos_cat[df_pos_cat.iloc[:, 1].apply(formatar_categoria_exibicao) == cat_atual_limpa]

    with f_col2:
        regioes_unicas = ["Todas"] + sorted(list(df_pos_cat.iloc[:, 2].dropna().astype(str).str.strip().unique())) if df_pos_cat.shape[1] > 2 else ["Todas"]
        if st.session_state["regiao_sel_vg"] not in regioes_unicas:
            st.session_state["regiao_sel_vg"] = "Todas"
        regiao_sel = st.selectbox("Região Administrativa", regioes_unicas, key="regiao_sel_vg")

    df_pos_reg = df_pos_cat.copy()
    if regiao_sel != "Todas" and df_pos_reg.shape[1] > 2:
        df_pos_reg = df_pos_reg[df_pos_reg.iloc[:, 2].astype(str).str.strip() == regiao_sel]

    with f_col3:
        cidades_unicas = ["Todas"] + sorted(list(df_pos_reg.iloc[:, 3].dropna().astype(str).str.strip().unique())) if df_pos_reg.shape[1] > 3 else ["Todas"]
        if st.session_state["cidade_sel_vg"] not in cidades_unicas:
            st.session_state["cidade_sel_vg"] = "Todas"
        cidade_sel = st.selectbox("Município", cidades_unicas, key="cidade_sel_vg")

    st.markdown("<div style='font-size:12.5px; font-weight:700; color:#475569; margin: 10px 0 6px 0; line-height:1.4;'>Formato do Ambiente (filtrado pelo tipo acima):</div>", unsafe_allow_html=True)
    if hasattr(st, "pills"):
        cat_sel_display = st.pills(
            label="Formato do Ambiente",
            options=opcoes_categorias_display,
            key="cat_pills_vg",
            label_visibility="collapsed",
        )
        if not cat_sel_display:
            cat_sel_display = "Todas"
    else:
        cat_sel_display = st.selectbox(
            "Formato do Ambiente:",
            opcoes_categorias_display,
            key="cat_select_vg",
            label_visibility="collapsed",
        )

    cat_sel = mapa_label_para_cat.get(cat_sel_display, "Todas")

    df_filt = df_por_tipo.copy()
    if cat_sel != "Todas":
        df_filt = df_filt[df_filt.iloc[:, 1].apply(formatar_categoria_exibicao) == cat_sel]
    if regiao_sel != "Todas" and df_filt.shape[1] > 2:
        df_filt = df_filt[df_filt.iloc[:, 2].astype(str).str.strip() == regiao_sel]
    if cidade_sel != "Todas" and df_filt.shape[1] > 3:
        df_filt = df_filt[df_filt.iloc[:, 3].astype(str).str.strip() == cidade_sel]

    col_id_orig = df_filt.columns[0]
    col_nome_orig = df_filt.columns[5] if df_filt.shape[1] > 5 else df_filt.columns[0]

    termo_busca = st.session_state.get("busca_nome_vg", "").strip()
    if termo_busca:
        termo_norm = normalizar_texto(termo_busca)
        df_filt = df_filt[df_filt[col_nome_orig].astype(str).apply(lambda x: termo_norm in normalizar_texto(x))]

    qtd_fapesp_disponivel = sum(1 for n in df_filt[col_nome_orig] if eh_credenciado_fapesp(n))
    filtro_fapesp_ativo = bool(st.session_state.get("filtro_fapesp_vg", False))
    if filtro_fapesp_ativo:
        df_filt = df_filt[df_filt[col_nome_orig].apply(eh_credenciado_fapesp)]

    df_filt = df_filt.reset_index(drop=True)

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    # ----------------------------------------------------
    # 2. ÁREA PRINCIPAL: MAPA + LISTA (OU DRAWER LATERAL)
    # ----------------------------------------------------
    drawer_ativo = st.session_state.get("ambiente_drawer_selecionado")
    if drawer_ativo is not None:
        col_m, col_l, col_drawer = st.columns([5.2, 3.3, 3.5], vertical_alignment="top")
    else:
        col_m, col_l = st.columns([6.2, 3.8], vertical_alignment="top")
        col_drawer = None

    map_event = None
    df_m = pd.DataFrame()

    with col_m:
        df_m = df_filt.dropna(subset=["Lat", "Lon"]).copy()
        df_m["Lat"] = pd.to_numeric(df_m["Lat"], errors="coerce")
        df_m["Lon"] = pd.to_numeric(df_m["Lon"], errors="coerce")
        df_m = df_m.dropna(subset=["Lat", "Lon"]).reset_index(drop=True)

        if not df_m.empty:
            df_m["_Categoria_Fmt"] = df_m.iloc[:, 1].apply(formatar_categoria_exibicao) if df_m.shape[1] > 1 else ""
            df_m["_Regiao_Fmt"] = df_m.iloc[:, 2].astype(str).str.strip() if df_m.shape[1] > 2 else ""
            df_m["_Municipio_Fmt"] = df_m.iloc[:, 3].astype(str).str.strip() if df_m.shape[1] > 3 else ""
            df_m["_Tipo_Fmt"] = df_m.iloc[:, 4].astype(str).str.strip().str.title() if df_m.shape[1] > 4 else ""

            filtro_reg_ativo = (regiao_sel != "Todas") or (cidade_sel != "Todas") or bool(termo_busca) or filtro_fapesp_ativo
            centro_mapa, zoom_mapa = calcular_enquadramento_mapa(df_m, filtro_regional_ativo=filtro_reg_ativo)

            hover_dict = {
                "Lat": False,
                "Lon": False,
                "_Categoria_Fmt": True,
                "_Municipio_Fmt": True,
                "_Regiao_Fmt": True,
                "_Tipo_Fmt": True,
            }
            labels_dict = {
                "_Categoria_Fmt": "Categoria",
                "_Municipio_Fmt": "Município",
                "_Regiao_Fmt": "Região Administrativa",
                "_Tipo_Fmt": "Tipo",
            }

            fig = px.scatter_map(
                df_m,
                lat="Lat",
                lon="Lon",
                hover_name=col_nome_orig,
                hover_data=hover_dict,
                labels=labels_dict,
                zoom=zoom_mapa,
                center=centro_mapa,
                height=512,
            )
            fig.update_layout(
                map_style="carto-positron",
                margin={"r": 0, "t": 0, "l": 0, "b": 0},
                uirevision=f"{regiao_sel}_{cidade_sel}_{termo_busca}_{filtro_fapesp_ativo}",
            )

            nome_ativo = drawer_ativo["nome"] if drawer_ativo else ""
            cores_pinos = [
                "#e85d04" if str(n).strip() == nome_ativo else "#005f73"
                for n in df_m[col_nome_orig]
            ]
            tamanhos_pinos = [
                19 if str(n).strip() == nome_ativo else 13
                for n in df_m[col_nome_orig]
            ]
            fig.update_traces(marker=dict(size=tamanhos_pinos, color=cores_pinos, opacity=0.9))

            map_event = st.plotly_chart(
                fig,
                on_select="rerun",
                selection_mode="points",
                key="mapa_spai_vg",
                use_container_width=True,
            )

            sem_coord = df_filt[df_filt["Lat"].isna() | df_filt["Lon"].isna()]
            if not sem_coord.empty:
                cidades_faltantes = sorted(sem_coord["CIDADE_CLEAN"].dropna().unique().tolist())
                st.caption(f"ℹ️ Municípios sem coordenada mapeada: {', '.join(cidades_faltantes)}")
        else:
            st.warning("⚠️ Nenhum ambiente com coordenadas mapeadas encontrado para os filtros aplicados.")

    with col_l:
        st.text_input(
            label="Buscar ambiente",
            placeholder="🔎 Buscar ambiente por nome (ex: SUPERA, Inova)...",
            key="busca_nome_vg",
            label_visibility="collapsed",
        )

        qtd_encontrados = len(df_filt)
        lbl_resultados = "ambiente encontrado" if qtd_encontrados == 1 else "ambientes encontrados"
        st.markdown(
            f"<div style='font-size:12px; font-weight:700; color:#475569; margin: 2px 0 4px 2px;'>"
            f"{qtd_encontrados} {lbl_resultados} · Clique para abrir detalhes"
            f"</div>",
            unsafe_allow_html=True,
        )

        rotulo_filtro_fapesp = (
            f"**🔬 PIPE · FAPESP** Parceiros credenciados FAPESP ({qtd_fapesp_disponivel}) · ✓ Filtrando"
            if filtro_fapesp_ativo
            else f"**🔬 PIPE · FAPESP** Parceiros credenciados FAPESP ({qtd_fapesp_disponivel})"
        )
        if st.button(
            rotulo_filtro_fapesp,
            key="btn_filtro_fapesp_vg",
            type="primary" if filtro_fapesp_ativo else "secondary",
            help="Clique para filtrar apenas os ambientes credenciados pela FAPESP (Programa PIPE) ou exibir todos novamente",
            use_container_width=True,
        ):
            st.session_state["filtro_fapesp_vg"] = not filtro_fapesp_ativo
            st.rerun()

        nome_selecionado_lista = drawer_ativo["nome"] if drawer_ativo else ""
        with st.container(height=405, border=True):
            if df_filt.empty:
                st.info("Nenhum ambiente corresponde à busca atual.")
            else:
                for idx_row, row_item in df_filt.iterrows():
                    nome_item = str(row_item[col_nome_orig]).strip().replace("`", "").replace("*", "")
                    mun_item = str(row_item.iloc[3]).strip().replace("`", "").replace("*", "") if df_filt.shape[1] > 3 else ""
                    marcador_fapesp = " *.*" if eh_credenciado_fapesp(nome_item) else ""
                    rotulo_botao = (
                        f"{nome_item} · {mun_item}{marcador_fapesp} `Ver ficha ➔`"
                        if mun_item else f"{nome_item}{marcador_fapesp} `Ver ficha ➔`"
                    )
                    esta_ativo_lista = (nome_item == nome_selecionado_lista)

                    if st.button(
                        rotulo_botao,
                        key=f"env_btn_{idx_row}_{nome_item}",
                        type="primary" if esta_ativo_lista else "secondary",
                        use_container_width=True,
                    ):
                        st.session_state["ambiente_drawer_selecionado"] = montar_dados_ambiente(
                            row_item,
                            col_id_orig,
                            col_nome_orig,
                            df_filt.shape[1],
                        )
                        st.rerun()

    pontos_mapa = []
    if map_event and isinstance(map_event, dict) and "selection" in map_event:
        pontos_mapa = map_event["selection"].get("points", [])

    if pontos_mapa != st.session_state["ultimo_ponto_mapa"]:
        st.session_state["ultimo_ponto_mapa"] = list(pontos_mapa)
        if pontos_mapa and not df_m.empty:
            idx_ponto = pontos_mapa[0].get("point_index")
            if idx_ponto is not None and 0 <= idx_ponto < len(df_m):
                st.session_state["ambiente_drawer_selecionado"] = montar_dados_ambiente(
                    df_m.iloc[idx_ponto],
                    col_id_orig,
                    col_nome_orig,
                    df_filt.shape[1],
                )
                st.rerun()

    if col_drawer is not None and st.session_state.get("ambiente_drawer_selecionado") is not None:
        with col_drawer:
            renderizar_drawer_detalhes(st.session_state["ambiente_drawer_selecionado"], state_key="ambiente_drawer_selecionado")

    # ----------------------------------------------------
    # 3. HOVER SINCRONIZADO LISTA -> DESTAQUE NO PINO DO MAPA
    # ----------------------------------------------------
    if not df_m.empty:
        nomes_mapa_json = json.dumps(df_m[col_nome_orig].astype(str).str.strip().tolist(), ensure_ascii=False)
        nome_selecionado_json = json.dumps(drawer_ativo["nome"] if drawer_ativo else "", ensure_ascii=False)
        components.html(
            f"""
            <script>
            (function() {{
                const doc = window.parent.document;
                const nomesMapa = {nomes_mapa_json};
                const nomeAtivo = {nome_selecionado_json};

                function destacarPinoMapa(nomeHover) {{
                    const plots = doc.querySelectorAll('.js-plotly-plot');
                    plots.forEach(gd => {{
                        if (!gd || !gd.data || !gd.data.length) return;
                        const trace = gd.data[0];
                        if (!trace || !trace.hovertext) return;

                        const cores = nomesMapa.map(n => {{
                            if (nomeHover && n === nomeHover) return '#e85d04';
                            if (nomeAtivo && n === nomeAtivo) return '#e85d04';
                            return '#005f73';
                        }});
                        const tamanhos = nomesMapa.map(n => {{
                            if (nomeHover && n === nomeHover) return 21;
                            if (nomeAtivo && n === nomeAtivo) return 19;
                            return 13;
                        }});

                        if (window.parent.Plotly) {{
                            window.parent.Plotly.restyle(gd, {{
                                'marker.color': [cores],
                                'marker.size': [tamanhos]
                            }}, [0]);
                        }}
                    }});
                }}

                function vincularHoverLista() {{
                    const botoes = doc.querySelectorAll('div[data-testid="stAppViewContainer"] div[data-testid="stButton"] button');
                    botoes.forEach(btn => {{
                        if (btn.closest('section[data-testid="stSidebar"]')) return;
                        if (!btn.querySelector('p code')) return;
                        if (btn.dataset.hoverBound === '1') return;
                        btn.dataset.hoverBound = '1';
                        const pEl = btn.querySelector('p');
                        const textoCompleto = ((pEl ? pEl.innerText : btn.innerText) || '').trim();
                        const nomeEnv = textoCompleto
                            .split(' · ')[0]
                            .replace(/Ver ficha.*$/, '')
                            .trim();
                        btn.addEventListener('mouseenter', () => destacarPinoMapa(nomeEnv));
                        btn.addEventListener('mouseleave', () => destacarPinoMapa(null));
                    }});
                }}

                vincularHoverLista();
                const obs = new MutationObserver(vincularHoverLista);
                obs.observe(doc.body, {{ childList: true, subtree: true }});
            }})();
            </script>
            """,
            height=0,
            width=0,
        )

# ====================================================
# PAINEL 2: VERTICAIS TECNOLÓGICAS
# ====================================================
elif painel_selecionado == "Verticais Tecnológicas":
    explicacao_verticais = (
        "As <b>Verticais Tecnológicas</b> representam os <b>domínios de conhecimento técnico, ferramentas e tecnologias habilitadoras</b> "
        "(como <i>Inteligência Artificial, Biotecnologia, IoT, Robótica, Nanotecnologia, Big Data</i>) desenvolvidos ou aplicados nos ambientes de inovação.<br><br>"
        "🎯 <b>Impacto no Empreendedorismo:</b> Indicam a <b>capacidade tecnológica e científica</b> que os ecossistemas locais possuem para apoiar startups, gerar patentes, "
        "promover a transferência de tecnologia da academia para a indústria e solucionar desafios complexos por meio de inovação profunda (<i>Deep Techs</i>)."
    )
    renderizar_painel_fato(df_verticais, "Vertical Tecnológica", "Verticais Tecnológicas", explicacao_verticais)

# ====================================================
# PAINEL 3: SEGMENTOS DE MERCADO
# ====================================================
elif painel_selecionado == "Segmentos de Mercado":
    explicacao_segmentos = (
        "Os <b>Segmentos de Mercado</b> correspondem aos <b>setores econômicos, indústrias e cadeias de valor finais</b> "
        "(como <i>Agronegócio, Saúde, Educação, Finanças, Logística, Energia, Cidades Inteligentes</i>) atendidos pelas soluções do ecossistema.<br><br>"
        "🎯 <b>Impacto no Empreendedorismo:</b> Definem o <b>mercado consumidor, a demanda real e o modelo de negócios</b> das empresas e startups residentes. "
        "Ajudam a identificar oportunidades de <i>Open Innovation</i> (Inovação Aberta) com grandes corporações e a direcionar novos negócios para mercados com alto potencial de tração e escala."
    )
    renderizar_painel_fato(df_segmentos, "Segmento de Mercado", "Segmentos de Mercado", explicacao_segmentos)

# ====================================================
# PAINEL 4: DICIONÁRIO DE INOVAÇÃO
# ====================================================
elif painel_selecionado == "Dicionário de Inovação":
    st.title("Dicionário do Fomento à Inovação no Brasil")
    st.caption("Glossário de conceitos, instrumentos legais, mecanismos financeiros e termos técnicos do ecossistema de ciência, tecnologia e inovação")

    st.markdown("""
    <div class="concept-card">
        <div class="concept-title">📖 Referência Conceitual e Normativa</div>
        <div class="concept-text">
            Este dicionário reúne definições técnicas, econômicas e jurídicas utilizadas nas políticas públicas de <b>Ciência, Tecnologia e Inovação (CT&I)</b> no Brasil, 
            apoiando gestores de ambientes de inovação, empreendedores, pesquisadores e instituições na compreensão de instrumentos de fomento, propriedade intelectual e compras públicas.
        </div>
    </div>
    """, unsafe_allow_html=True)

    verbetes_ativos = lista_verbetes
    if verbetes_ativos is None:
        st.warning("⚠️ O arquivo `data/verbetes.json` não foi localizado no repositório.")
        up_json = st.file_uploader("Enviar arquivo `verbetes.json`", type=["json"], key="up_verbetes_json")
        if up_json is not None:
            try:
                dados_up = json.load(up_json)
                verbetes_ativos = processar_lista_verbetes(dados_up)
                st.success("Arquivo JSON carregado com sucesso!")
            except Exception as e:
                st.error(f"Erro ao ler o arquivo JSON: {e}")

    if verbetes_ativos:
        letras_disponiveis = sorted(list({v["letra"] for v in verbetes_ativos}))
        opcoes_letras = ["Todas"] + letras_disponiveis

        if "busca_verbete_dic" not in st.session_state:
            st.session_state["busca_verbete_dic"] = ""
        if "letra_verbete_dic" not in st.session_state or st.session_state["letra_verbete_dic"] not in opcoes_letras:
            st.session_state["letra_verbete_dic"] = "Todas"

        def limpar_filtros_dic():
            st.session_state["busca_verbete_dic"] = ""
            st.session_state["letra_verbete_dic"] = "Todas"

        col_b, col_rst = st.columns([6, 1], vertical_alignment="center")
        with col_b:
            termo_dic = st.text_input(
                label="Buscar termo",
                placeholder="🔎 Buscar verbete ou palavra-chave na definição (ex: Subvenção, ICT, Startup, Lei do Bem, TRL)...",
                key="busca_verbete_dic",
                label_visibility="collapsed",
            )
        with col_rst:
            st.button("↺ Limpar", key="btn_limpar_dic", on_click=limpar_filtros_dic, use_container_width=True)

        st.markdown("<div style='font-size:12.5px; font-weight:700; color:#475569; margin: 4px 0 4px 0;'>Índice Alfabético:</div>", unsafe_allow_html=True)
        if hasattr(st, "pills"):
            letra_sel = st.pills(
                label="Índice Alfabético",
                options=opcoes_letras,
                key="letra_verbete_dic",
                label_visibility="collapsed",
            )
            if not letra_sel:
                letra_sel = "Todas"
        else:
            letra_sel = st.selectbox("Índice Alfabético:", opcoes_letras, key="letra_verbete_dic_sel", label_visibility="collapsed")

        termo_norm_dic = normalizar_texto(termo_dic)
        verbetes_filtrados = [
            v for v in verbetes_ativos
            if (letra_sel == "Todas" or v["letra"] == letra_sel)
            and (
                not termo_norm_dic
                or termo_norm_dic in normalizar_texto(v["verbete"])
                or termo_norm_dic in normalizar_texto(v["definicao"])
            )
        ]

        st.markdown("---")

        if not verbetes_filtrados:
            st.info("Nenhum verbete encontrado para os critérios de busca selecionados.")
        else:
            for item_v in verbetes_filtrados:
                verbete_esc = html.escape(item_v["verbete"])
                definicao_esc = html.escape(item_v["definicao"])
                letra_esc = html.escape(item_v["letra"])
                ref_html = formatar_referencia_html(item_v["referencia"])

                bloco_ref = (
                    f'<div class="verbete-referencia"><strong>Referência:</strong> {ref_html}</div>'
                    if ref_html else ""
                )

                st.markdown(
                    f'<div class="verbete-card">'
                    f'<div class="verbete-header">'
                    f'<div class="verbete-title">{verbete_esc}</div>'
                    f'<span class="verbete-badge-letra">{letra_esc}</span>'
                    f'</div>'
                    f'<div class="verbete-definicao">{definicao_esc}</div>'
                    f'{bloco_ref}'
                    f'</div>',
                    unsafe_allow_html=True,
                )

# ====================================================
# PAINEL 5: CENTROS DE CIÊNCIA PARA O DESENVOLVIMENTO (CCDs/FAPESP)
# ====================================================
elif painel_selecionado == "Centros de Ciência para o Desenvolvimento (CCDs/FAPESP)":
    st.title("🔬 Centros de Ciência para o Desenvolvimento (CCDs/FAPESP)")
    st.caption("Relação completa dos núcleos de pesquisa orientada a desafios públicos apoiados pela FAPESP no Estado de São Paulo")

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
    total_cats_ccd = df_ccds["Categoria"].nunique() if not df_ccds.empty else 0
    total_sedes_ccd = df_ccds["Instituição-Sede"].nunique() if not df_ccds.empty else 0
    total_muns_ccd = df_ccds["Município"].nunique() if not df_ccds.empty else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(f'<div class="metric-card"><div class="metric-val">{total_ccds}</div><div class="metric-lbl">CCDs Mapeados</div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="metric-card"><div class="metric-val">{total_cats_ccd}</div><div class="metric-lbl">Áreas Temáticas FAPESP</div></div>', unsafe_allow_html=True)
    c3.markdown(f'<div class="metric-card"><div class="metric-val">{total_sedes_ccd}</div><div class="metric-lbl">Instituições-Sede</div></div>', unsafe_allow_html=True)
    c4.markdown(f'<div class="metric-card"><div class="metric-val">{total_muns_ccd}</div><div class="metric-lbl">Municípios Sede</div></div>', unsafe_allow_html=True)

    st.markdown("<hr style='margin: 16px 0 14px 0; border-color: #e2e8f0;'>", unsafe_allow_html=True)

    if "cat_ccd_sel" not in st.session_state:
        st.session_state["cat_ccd_sel"] = "Todas"
    if "busca_ccd_txt" not in st.session_state:
        st.session_state["busca_ccd_txt"] = ""
    if "ccd_drawer_selecionado" not in st.session_state:
        st.session_state["ccd_drawer_selecionado"] = None

    def resetar_filtros_ccd():
        st.session_state["cat_ccd_sel"] = "Todas"
        st.session_state["busca_ccd_txt"] = ""
        st.session_state["ccd_drawer_selecionado"] = None

    hdr_c1, hdr_c2, hdr_c3 = st.columns([4.8, 1.1, 1.1], vertical_alignment="center")
    with hdr_c1:
        st.markdown("<div style='font-size:15.5px; font-weight:800; color:#0f172a;'>🔍 Explorar CCDs por Área Temática FAPESP</div>", unsafe_allow_html=True)
    with hdr_c2:
        if st.button("🔄 Atualizar", key="btn_atualizar_ccd", use_container_width=True, help="Sincronizar novamente os dados dos CCDs"):
            carregar_ccds_fapesp.clear()
            st.rerun()
    with hdr_c3:
        st.button("↺ Limpar", key="btn_limpar_ccd", on_click=resetar_filtros_ccd, use_container_width=True)

    contagem_cats_ccd = df_ccds["Categoria"].value_counts().to_dict() if not df_ccds.empty else {}
    cats_ccd_ordenadas = [c for c in CATEGORIAS_OFICIAIS_CCD if c in contagem_cats_ccd] + [
        c for c in contagem_cats_ccd.keys() if c not in CATEGORIAS_OFICIAIS_CCD
    ]

    st.markdown("<div style='font-size:12.5px; font-weight:700; color:#475569; margin: 6px 0 8px 0;'>Escolha uma área temática para carregar os centros correspondentes:</div>", unsafe_allow_html=True)

    opcoes_cat_ccd = ["Todas"] + cats_ccd_ordenadas
    cat_ccd_ativa = st.session_state["cat_ccd_sel"]
    if cat_ccd_ativa not in opcoes_cat_ccd:
        cat_ccd_ativa = "Todas"
        st.session_state["cat_ccd_sel"] = "Todas"

    colunas_btn = 4
    for i in range(0, len(opcoes_cat_ccd), colunas_btn):
        linha = st.columns(colunas_btn)
        for j, opc in enumerate(opcoes_cat_ccd[i:i + colunas_btn]):
            qtd = len(df_ccds) if opc == "Todas" else contagem_cats_ccd.get(opc, 0)
            rotulo = f"{'Todas as áreas' if opc == 'Todas' else opc} ({qtd})"
            chave_btn = "btn_cat_ccd_" + normalizar_texto(opc).replace(" ", "_")[:40]
            with linha[j]:
                if st.button(
                    rotulo,
                    key=chave_btn,
                    type="primary" if opc == cat_ccd_ativa else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["cat_ccd_sel"] = opc
                    st.session_state["ccd_drawer_selecionado"] = None
                    st.rerun()

    df_ccd_filt = df_ccds.copy()
    if cat_ccd_ativa != "Todas":
        df_ccd_filt = df_ccd_filt[df_ccd_filt["Categoria"] == cat_ccd_ativa]

    busca_ccd = st.text_input(
        label="Buscar CCD",
        placeholder="🔎 Buscar por nome do CCD, tema, responsável ou órgão parceiro...",
        key="busca_ccd_txt",
    )
    if busca_ccd.strip():
        t_ccd = normalizar_texto(busca_ccd)
        df_ccd_filt = df_ccd_filt[
            df_ccd_filt.apply(
                lambda r: t_ccd in normalizar_texto(
                    f"{r['Título']} {r['Instituição-Sede']} {r['Parceiros Públicos']} {r['Responsável']} {r['Resumo']} {r['Município']}"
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
            f"{qtd_ccd_enc} {lbl_ccd_enc} · Clique em um centro para abrir a ficha"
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
            renderizar_drawer_ccd(st.session_state["ccd_drawer_selecionado"], state_key="ccd_drawer_selecionado", df_ccds=df_ccds)

# ====================================================
# PAINEL 6: EDITAIS E PROGRAMAS EM ABERTO
# ====================================================
elif painel_selecionado == "Editais e Programas em Aberto":
    st.title("🚀 Radar de Editais e Programas em Aberto")
    hoje_fmt = datetime.now(FUSO_BRASILIA).strftime("%d/%m/%Y")
    st.caption(f"Programas prioritários da SCTI-SP e chamadas públicas com inscrições abertas vigentes na data de acesso ({hoje_fmt})")

    # ----------------------------------------------------
    # DESTAQUE FIXO E PRIVILEGIADO: PROGRAMAS DA SCTI-SP
    # ----------------------------------------------------
    st.markdown(
        """
        <div style="background: linear-gradient(135deg, #0f172a 0%, #005f73 55%, #0a9396 100%);
                    border: 2px solid #0a9396;
                    border-left: 7px solid #f59e0b;
                    border-radius: 14px;
                    padding: 20px 24px;
                    margin-bottom: 18px;
                    color: #ffffff;
                    box-shadow: 0 8px 24px rgba(0, 95, 115, 0.24);">
            <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px; margin-bottom:10px;">
                <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
                    <span style="background-color:#f59e0b; color:#0f172a; font-size:11px; font-weight:900;
                                 padding:4px 11px; border-radius:999px; letter-spacing:0.5px; text-transform:uppercase;">
                        ⭐ Programa Prioritário · SCTI-SP
                    </span>
                    <span style="background-color:rgba(255,255,255,0.14); color:#e2e8f0; border:1px solid rgba(255,255,255,0.28);
                                 font-size:11px; font-weight:700; padding:4px 11px; border-radius:999px;">
                        Operação: InvestSP · Preferencial para Membros SPAI
                    </span>
                </div>
                <span style="background-color:#fef3c7; color:#92400e; border:1px solid #f59e0b;
                             font-size:11.5px; font-weight:800; padding:4px 12px; border-radius:8px;">
                    📅 Próxima Edição (4ª Turma): Previsão de abertura Outubro/Novembro de 2027
                </span>
            </div>
            <div style="font-size:21px; font-weight:900; color:#ffffff; line-height:1.25; margin-bottom:8px;">
                🌍 SP Global Tech — Internacionalização de Startups Paulistas
            </div>
            <div style="font-size:13.5px; color:#f1f5f9; line-height:1.55; margin-bottom:14px;">
                Iniciativa da <b>Secretaria de Ciência, Tecnologia e Inovação (SCTI-SP)</b> em parceria com a <b>InvestSP</b> para preparar e conectar startups paulistas de base tecnológica (preferencialmente vinculadas aos ambientes do <b>SPAI</b>) aos principais ecossistemas globais de inovação.
            </div>
            <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap:10px; margin-bottom:16px;">
                <div style="background-color:rgba(15, 23, 42, 0.45); border:1px solid rgba(148, 210, 189, 0.35); border-radius:9px; padding:10px 13px;">
                    <div style="font-size:11px; font-weight:800; color:#94d2bd; text-transform:uppercase; letter-spacing:0.4px;">🗓️ Ciclo Atual (3ª Edição)</div>
                    <div style="font-size:12.5px; color:#ffffff; font-weight:600; margin-top:3px;">Inscrições encerradas em 06/12/2026 · Capacitação online de Jan a Abr/2027 e missões internacionais em 2027 (VivaTech Paris &amp; SWITCH Singapura).</div>
                </div>
                <div style="background-color:rgba(15, 23, 42, 0.45); border:1px solid rgba(251, 191, 36, 0.45); border-radius:9px; padding:10px 13px;">
                    <div style="font-size:11px; font-weight:800; color:#fde68a; text-transform:uppercase; letter-spacing:0.4px;">🔔 Previsão de Próximas Edições</div>
                    <div style="font-size:12.5px; color:#ffffff; font-weight:600; margin-top:3px;">Chamadas anuais lançadas entre <b>outubro e novembro</b>. Abertura prevista da <b>4ª Edição: Outubro/2027</b> (para missões internacionais em 2028).</div>
                </div>
                <div style="background-color:rgba(15, 23, 42, 0.45); border:1px solid rgba(148, 210, 189, 0.35); border-radius:9px; padding:10px 13px;">
                    <div style="font-size:11px; font-weight:800; color:#94d2bd; text-transform:uppercase; letter-spacing:0.4px;">🎯 Benefícios Diretos</div>
                    <div style="font-size:12.5px; color:#ffffff; font-weight:600; margin-top:3px;">Capacitação gratuita, mentorias internacionais e reembolso de até <b>50% das despesas elegíveis (limite de US$ 3.000)</b> por startup selecionada.</div>
                </div>
            </div>
            <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px;">
                <div style="display:flex; gap:10px; flex-wrap:wrap;">
                    <a href="https://www.inovacao.sp.gov.br/sec_tecnologia_inovacao/programas/sp_global_tech" target="_blank" rel="noopener noreferrer"
                       style="background-color:#f59e0b; color:#0f172a !important; text-decoration:none !important;
                              font-size:12.5px; font-weight:800; padding:9px 16px; border-radius:8px; box-shadow:0 2px 8px rgba(0,0,0,0.2);">
                        🏛️ Acessar Página Oficial SCTI-SP ➔
                    </a>
                    <a href="https://investsp.org.br/sp-global-tech/" target="_blank" rel="noopener noreferrer"
                       style="background-color:rgba(255,255,255,0.14); color:#ffffff !important; border:1px solid rgba(255,255,255,0.4);
                              text-decoration:none !important; font-size:12.5px; font-weight:700; padding:9px 16px; border-radius:8px;">
                        📄 Editais e Cronograma (InvestSP) ↗
                    </a>
                </div>
                <span style="font-size:11.5px; color:#cbd5e1;">Dúvidas: <b>spglobaltech@investsp.org.br</b></span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="placa-construcao-wrap">'
        '<div class="placa-construcao-sinal">'
        '<div class="placa-construcao-sinal-top">ATENÇÃO</div>'
        '<div class="placa-construcao-sinal-bot">ÁREA EM<br>CONSTRUÇÃO</div>'
        '</div>'
        '<div>'
        '<div class="placa-construcao-texto-titulo">Módulo em Desenvolvimento e Homologação</div>'
        '<div class="placa-construcao-texto-desc">'
        'O Radar automatizado consulta prioritariamente as chamadas de propostas vigentes da FAPESP '
        '(<code>fapesp.br/2185/chamadas-de-propostas-2026</code>) exibindo apenas editais com inscrições abertas na data da consulta.'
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
            placeholder="Ex: PIPE, PITE, Jovem Pesquisador, IA, Bioeconomia...",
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

        with st.spinner("Consultando chamadas de propostas vigentes e filtrando apenas inscrições abertas..."):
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
                st.caption(
                    f"Sincronizado em **{ultima_atualizacao}** · Fonte preferencial: `fapesp.br/2185/chamadas-de-propostas-2026` · "
                    f"Exibindo **{len(df_final)}** chamadas com inscrições abertas em **{hoje_fmt}**"
                )

            if df_final.empty:
                st.info(f"Nenhuma chamada externa com prazo aberto encontrada na data de hoje ({hoje_fmt}) para os filtros selecionados.")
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
                        f'<div style="font-size:12.5px; font-weight:700; color:#065f46; background-color:#d1fae5; '
                        f'border:1px solid #6ee7b7; display:inline-block; padding:3px 10px; border-radius:6px; margin-bottom:9px;">'
                        f'🟢 Inscrições Abertas · {prazo_esc}'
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
st.caption("© Secretaria de Ciência, Tecnologia e Inovação (SCTI) | Governo do Estado de São Paulo")
