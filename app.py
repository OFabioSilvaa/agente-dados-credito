"""
Interface do agente. Rode com:  streamlit run app.py
Precisa do banco "credito" (projeto analise-credito-sql) e, para a IA,
da variável GEMINI_API_KEY.
"""
import pandas as pd
import streamlit as st

from agente import llm
from agente.agente import Agente

st.set_page_config(page_title="Agente de Dados de Crédito", page_icon="📊", layout="wide")


@st.cache_resource
def carregar_agente():
    return Agente()


st.title("Agente de Dados de Crédito")
st.caption("Pergunte em português. O agente busca na documentação, escreve o SQL, passa pelas travas de "
           "segurança, consulta o PostgreSQL e explica o resultado.")
if not llm.disponivel():
    st.warning("GEMINI_API_KEY não configurada: rodando no modo sem IA (consulta de exemplo mais parecida).")

exemplos = ["Qual região tem a maior taxa de calote?", "Clientes com parcela acima de 20% da renda atrasam mais?",
            "Como evoluiu a inadimplência por ano de concessão?", "Quantos cartões de cada tipo foram emitidos?"]
escolha = st.selectbox("Exemplos", [""] + exemplos)
pergunta = st.text_input("Sua pergunta", value=escolha)

if st.button("Perguntar", type="primary") and pergunta:
    with st.spinner("Buscando na documentação e consultando o banco..."):
        r = carregar_agente().perguntar(pergunta)
    if r.get("resposta"):
        st.subheader("Resposta")
        st.write(r["resposta"])
    if r.get("erro"):
        st.error(r["erro"])
    if r.get("resultado"):
        st.dataframe(pd.DataFrame(r["resultado"]["linhas"], columns=r["resultado"]["colunas"]), use_container_width=True)
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**SQL gerado**")
        st.code(r.get("sql") or "-", language="sql")
        if r.get("raciocinio"):
            st.caption(r["raciocinio"])
    with col2:
        st.markdown("**Documentos consultados (RAG)**")
        for f in r["fontes"]:
            st.markdown(f"- `{f}`")
        st.caption(f"Modo: {r['modo']} · {r.get('segundos', 0)} s")
