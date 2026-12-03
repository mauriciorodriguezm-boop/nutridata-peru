"""Ficha de trabajo con resultados agregados, interpretables fuera de la app."""
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
from datos import METRICS, compare, number

def ficha_pdf(rates, level, domain, year, version):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, title=f"NutriData Perú | {domain} | {year}")
    styles = getSampleStyleSheet()
    story = [Paragraph("NutriData Perú", styles["Title"]),
             Paragraph(f"Ficha territorial · {escape(domain)} · {year}", styles["Heading2"]),
             Paragraph(f"ENDES 2020–2025 | Versión {escape(version)}", styles["Normal"]),
             Spacer(1, .45*cm)]
    rows = [["Indicador / universo", "Dominio", "%", "IC 95 %", "n", "Estado"]]
    for label, indicator, universe in METRICS:
        data = compare(rates, indicator, universe, level, domain)
        for r in data.loc[data.anio.eq(year)].itertuples():
            interval = f"{number(r.li95)} a {number(r.ls95)}" if r.li95 == r.li95 else "—"
            rows.append([Paragraph(f"{escape(label)}<br/>{universe}", styles["Normal"]),
                         Paragraph(escape(r.dominio), styles["Normal"]), number(r.pct), interval,
                         number(r.n,0), Paragraph(escape(r.estado), styles["Normal"])])
    table = Table(rows, colWidths=[4.25*cm,2.5*cm,1.3*cm,2.45*cm,1.3*cm,3.5*cm], repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e4f1ee")),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("LINEBELOW",(0,0),(-1,0),1,colors.HexColor("#167465")),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f2f6f7")]),
        ("BOTTOMPADDING",(0,0),(-1,-1),7),("TOPPADDING",(0,0),(-1,-1),7)]))
    story.extend([table,Spacer(1,.45*cm),Paragraph(
        "Fuente: INEI, microdatos ENDES. Anemia: 6–35 meses y directriz OMS 2024 aplicada a los seis años. "
        "El cálculo de 2020 bajo esa directriz es una reconstrucción. Obesidad: 6–59 meses. "
        "Programas: hogares con respuesta clasificable. La no respuesta en 2020 y 2021 limita "
        "la comparación de cobertura. Los intervalos describen la precisión de cada tasa; "
        "la ficha no prueba diferencias territoriales, temporales ni efectos de programas.",styles["Normal"])])
    doc.build(story)
    return buffer.getvalue()
