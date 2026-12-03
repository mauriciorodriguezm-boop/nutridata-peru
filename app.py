"""NutriData Perú: consulta territorial, programas y trazabilidad ENDES."""
import altair as alt
import pandas as pd
import streamlit as st
from datos import LABELS, METRICS, DATA, TABLES, compare, load_data, number, read, source_path
from ficha import ficha_pdf

st.set_page_config(page_title="NutriData Perú", page_icon="📊", layout="wide")
st.markdown("""
<style>
.block-container{max-width:1250px;padding-top:2.3rem}
[data-testid="stMetric"]{background:white;border:1px solid #dce8e7;border-radius:14px;padding:1rem;min-height:9rem}
[data-testid="stMetricLabel"]{white-space:normal}
.hero{background:linear-gradient(115deg,#10393b,#116955);color:white;border-radius:20px;padding:1.65rem 2rem;margin-bottom:1rem}
.hero h1{color:white;font-size:clamp(2rem,5vw,3.4rem);padding:0;margin:.2rem 0 .35rem;line-height:1.1}
.hero p{margin:0;color:#dbf1eb}
.hero .context{font-size:.77rem;letter-spacing:.12em;font-weight:700;color:#a9e7d7}
</style>
<div class="hero"><p class="context">PERÚ · ENDES 2020–2025</p><h1>NutriData Perú</h1>
<p>Nutrición infantil y programas alimentarios para la planificación regional.</p></div>
""", unsafe_allow_html=True)

@st.cache_data
def snapshot(signature):
    frames, rates = load_data()
    evidence = {name: read(name) for name in (
        "calidad", "fichas_indicadores", "fuentes_oficiales", "manifiesto_salidas", "bitacora")}
    return frames, rates, evidence

try:
    signature = tuple(sorted((p.name,p.stat().st_mtime_ns,p.stat().st_size) for p in DATA.glob("*.csv")))
    frames, rates, evidence = snapshot(signature)
except (OSError, ValueError, KeyError) as exc:
    st.error(f"No se pudo validar la entrega de datos. {exc}")
    st.stop()

def format_rate(row):
    return "—" if pd.isna(row.pct) else f"{number(row.pct)} %"

def data_table(frame):
    st.dataframe(frame,hide_index=True,width="stretch",column_config={
        "pct":st.column_config.NumberColumn("Tasa (%)",format="%.2f"),
        "li95":st.column_config.NumberColumn("IC 95 % inferior",format="%.2f"),
        "ls95":st.column_config.NumberColumn("IC 95 % superior",format="%.2f"),
        "n":st.column_config.NumberColumn("Observaciones",format="%d"),
        "anio":"Año","dominio":"Dominio","estado":"Precisión",
    })

def trend_chart(t):
    # Corta las líneas donde una estimación se ha suprimido.
    data=t.copy()
    data["tramo"]=data.groupby("dominio").pct.transform(lambda s:s.isna().cumsum())
    x=alt.X("anio:O",title="Año")
    color=alt.Color("dominio:N",title=None,scale=alt.Scale(range=["#157b69","#586eaa"]))
    base=alt.Chart(data).encode(x=x,color=color)
    band=base.mark_errorbar(ticks=True,opacity=.55).encode(y=alt.Y("li95:Q",title="Prevalencia o cobertura (%)",scale=alt.Scale(zero=False)),y2="ls95:Q")
    line=base.mark_line(point=True,strokeWidth=3).encode(y="pct:Q",detail="tramo:N",
        tooltip=["dominio","anio",alt.Tooltip("pct:Q",format=".2f"),alt.Tooltip("n:Q",format=",.0f"),"estado"])
    st.altair_chart((band+line).properties(height=300),width="stretch")

version=str(evidence["manifiesto_salidas"].version.iloc[0])
navigation=st.radio("Vista",["Ficha territorial","Evaluación de programas","Fuentes y calidad","Power BI"],
    horizontal=True,label_visibility="collapsed",key="view")

if navigation=="Ficha territorial":
    st.header("Ficha territorial")
    a,b,c=st.columns([1,1.5,1])
    level_label=a.selectbox("Nivel",["Departamento","Nacional","Área"],key="level")
    level={"Departamento":"departamento","Nacional":"Nacional","Área":"area"}[level_label]
    domains=sorted(rates.loc[rates.nivel.eq(level),"dominio"].unique())
    domain=b.selectbox("Territorio",domains,index=domains.index("Lima") if "Lima" in domains else 0,key="domain")
    year=c.selectbox("Año de la ficha",sorted(rates.anio.unique(),reverse=True),key="year")
    cards=st.columns(4)
    for card,(label,ind,universe) in zip(cards,METRICS):
        rows=compare(rates,ind,universe,level,domain)
        row=rows.loc[rows.anio.eq(year)&rows.dominio.eq(domain)].iloc[0]
        detail=row.estado if pd.isna(row.n) else f"{number(row.n,0)} observaciones · {row.estado}"
        card.metric(label,format_rate(row),border=False,help=f"Universo: {universe}. {detail}")
        card.caption(detail)
    st.download_button("Descargar ficha territorial en PDF",ficha_pdf(rates,level,domain,year,version),
        file_name=f"NutriData-{domain.replace(' ','-')}-{year}.pdf",mime="application/pdf",type="primary",key="pdf")
    st.divider()
    st.subheader("Evolución y comparación con Perú")
    a,b=st.columns([2,1])
    indicator=a.selectbox("Indicador",list(LABELS),format_func=LABELS.get,key="indicator")
    universes=[x for x in ["6-35","6-59","Hogares"] if x in rates.loc[rates.indicador.eq(indicator),"universo"].unique()]
    universe=b.selectbox("Población",universes,format_func=lambda x: x if x=="Hogares" else x+" meses",key="universe")
    t=compare(rates,indicator,universe,level,domain)
    trend_chart(t)
    st.caption("Las barras muestran intervalos al 95 %. Se omiten del gráfico las estimaciones suprimidas. Los intervalos por separado no prueban diferencias entre territorios o años.")
    if indicator.startswith("anemia"):
        st.info("La serie aplica una misma definición a todos los años. La estimación OMS de 2020 es una reconstrucción. Las dos definiciones se pueden consultar por separado.")
    if universe=="Hogares":
        st.info("Cobertura entre hogares con respuesta clasificable. La no respuesta de 2020 y 2021 limita su comparación.")
    data_table(t[["anio","dominio","pct","li95","ls95","n","estado"]])

elif navigation=="Evaluación de programas":
    st.header("Vaso de Leche y nutrición infantil")
    st.caption("Modelo nacional · 6–59 meses · Beneficiario directo frente a niño de hogar que declara no recibir")
    frame=frames["asociaciones_vl"]
    a,b,c,d=st.columns(4)
    outcome=a.selectbox("Desenlace",frame.indicador.unique(),format_func=LABELS.get,key="outcome")
    frame=frame.loc[frame.indicador.eq(outcome)]
    periodos = {2022: "2022–2025 · análisis principal", 2020: "2020–2025 · sensibilidad", 2025: "2025 · referencia anual"}
    start=b.selectbox("Período del modelo",sorted(frame.inicio.unique(),key=lambda x:(x!=2022,x)),format_func=periodos.get,key="period")
    frame=frame.loc[frame.inicio.eq(start)]
    estimand=c.selectbox("Población del estimando",["ATE","ATT"],help="ATE: población dentro del soporte común. ATT: beneficiarios dentro del soporte común.",key="estimand")
    trim=d.selectbox("Recorte de propensión",sorted(frame.recorte.unique()),format_func=lambda x:f"{number(x)} a {number(1-x)}",key="trim")
    result=frame.loc[frame.estimando.eq(estimand)&frame.recorte.eq(trim)].copy()
    result["Lectura del intervalo"]=result.apply(lambda r:"Incluye cero" if r.li95<=0<=r.ls95 else "Excluye cero",axis=1)
    chart=alt.Chart(result).encode(y=alt.Y("modelo:N",title=None))
    rule=alt.Chart(pd.DataFrame({"zero":[0]})).mark_rule(color="#888",strokeDash=[4,4]).encode(x="zero:Q")
    st.altair_chart(rule+chart.mark_rule(color="#14776b",strokeWidth=3).encode(
        x=alt.X("li95:Q",title="Diferencia ajustada (puntos porcentuales)"),x2="ls95:Q")
        +chart.mark_point(filled=True,color="#14776b",size=100).encode(x="ajustada_pp:Q",
        tooltip=["modelo",alt.Tooltip("ajustada_pp:Q",format=".2f"),"Lectura del intervalo"]),width="stretch")
    view=result[["modelo","ajustada_pp","li95","ls95","n","n_vl","n_excluidos","max_dme_ponderada","Lectura del intervalo"]].copy()
    view.columns=["Modelo","Ajustada (pp)","IC 95 % inferior","IC 95 % superior","Observaciones","Beneficiarios","Excluidos por soporte","DME máxima ponderada","Lectura del intervalo"]
    st.dataframe(view.round(3),hide_index=True,width="stretch")
    st.info("Son diferencias ajustadas de un estudio transversal. Su interpretación causal depende de supuestos como la ausencia de confusión no medida. El recorte puede cambiar qué observaciones aporta cada modelo.")
    with st.expander("Balance de covariables"):
        balances=frames["balance"]
        selected=balances.loc[balances.indicador.eq(outcome)&balances.inicio.eq(start)&balances.estimando.eq(estimand)&balances.recorte.eq(trim)]
        st.caption("Una DME absoluta de 0,10 sirve como referencia diagnóstica. La tabla conserva el signo de cada diferencia.")
        st.dataframe(selected[["modelo","covariable","dme_cruda","dme_ponderada"]].round(3),hide_index=True,width="stretch")
    with st.expander("Cobertura y flujo de programas"):
        st.caption("Comedor Popular se describe por hogar debido a la escasez de beneficiarios infantiles directos. Los desgloses con conteos suprimidos se conservan vacíos.")
        st.dataframe(frames["flujo_programas"],hide_index=True,width="stretch")

elif navigation=="Fuentes y calidad":
    st.header("Fuentes y calidad")
    qa=evidence["calidad"]
    a,b,c=st.columns(3)
    a.metric("Controles y diagnósticos",len(qa))
    b.metric("Archivos de origen verificados",int(qa.prueba.eq("sha256").sum()))
    c.metric("Revisión humana",str(evidence["bitacora"].iloc[-1].revision_humana))
    st.caption(f"Versión {version} · Las huellas de los cinco archivos de consumo se verificaron al abrir la app.")
    for title,name in [("Fichas de indicadores","fichas_indicadores"),("Controles registrados","calidad"),
        ("Fuentes oficiales por año","fuentes_oficiales"),("Manifiesto de salidas","manifiesto_salidas"),("Bitácora","bitacora")]:
        with st.expander(title,expanded=name=="fichas_indicadores"):
            st.dataframe(evidence[name],hide_index=True,width="stretch")
            st.download_button(f"Descargar {title.lower()}",source_path(name).read_bytes(),f"{name}.csv","text/csv")

else:
    st.header("Power BI")
    st.write("El informe de Power BI se prepara con estas mismas cinco tablas agregadas.")
    ref=compare(rates,"anemia_oms","6-35","Nacional","Perú").query("anio==2025").iloc[0]
    a,b=st.columns(2)
    a.metric("Anemia nacional en 2025",format_rate(ref))
    b.metric("Niños de 6–35 meses medidos",number(ref.n,0))
    st.caption("Control de concordancia para el informe de Power BI. Los porcentajes corresponden a una fila por combinación de filtros.")
    for name in TABLES:
        st.download_button(f"Descargar {name}.csv",source_path(name).read_bytes(),f"{name}.csv","text/csv")
