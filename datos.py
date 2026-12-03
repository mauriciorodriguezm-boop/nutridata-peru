"""Carga y verifica la misma entrega agregada que consume Power BI."""
from pathlib import Path
from hashlib import sha256
from io import BytesIO
import pandas as pd

DATA = Path(__file__).resolve().parent / "data"
TABLES = ("prevalencias", "cobertura_hogar", "flujo_programas", "asociaciones_vl", "balance")
LABELS = {
    "anemia_oms": "Anemia · OMS 2024",
    "anemia_previa": "Anemia · criterio previo",
    "obesidad": "Obesidad",
    "exceso_peso": "Exceso de peso",
    "talla_baja": "Talla baja",
    "vaso_leche_hogar": "Vaso de Leche",
    "comedor_popular_hogar": "Comedor Popular",
}
METRICS = (
    ("Anemia · OMS 2024", "anemia_oms", "6-35"),
    ("Obesidad infantil", "obesidad", "6-59"),
    ("Vaso de Leche", "vaso_leche_hogar", "Hogares"),
    ("Comedor Popular", "comedor_popular_hogar", "Hogares"),
)

def source_path(name):
    return DATA / f"{name}.csv"

def read(name):
    return pd.read_csv(source_path(name))

def load_data():
    manifest = read("manifiesto_salidas").set_index("archivo", verify_integrity=True)
    if set(manifest.index) != {f"{name}.csv" for name in TABLES}:
        raise ValueError("El manifiesto debe contener los cinco CSV de la entrega.")
    frames = {}
    for name in TABLES:
        file = source_path(name)
        raw = file.read_bytes()
        row = manifest.loc[file.name]
        frame = pd.read_csv(BytesIO(raw))
        if sha256(raw).hexdigest() != row.sha256 or frame.shape != (row.filas, row.columnas):
            raise ValueError(f"El archivo {file.name} no coincide con el manifiesto.")
        if {"hhid", "caseid", "hc0", "hvidx", "hv001", "hc60", "v003"}.intersection(
            col.casefold() for col in frame.columns
        ):
            raise ValueError(f"El archivo {file.name} contiene un campo identificador.")
        frames[name] = frame
    rates = pd.concat([frames["prevalencias"], frames["cobertura_hogar"]], ignore_index=True)
    if rates.duplicated(["anio", "nivel", "dominio", "indicador", "universo"]).any():
        raise ValueError("Se encontró más de una tasa para la misma combinación de filtros.")
    masked = rates.estado.eq("Suprimido por tamaño")
    if not rates.loc[masked, ["n", "n_universo", "pct", "li95", "ls95"]].isna().all().all():
        raise ValueError("Las filas suprimidas contienen valores que deben estar ocultos.")
    flow = frames["flujo_programas"]
    if not flow.loc[flow.estado.ne("Publicable"), ["n", "n_anemia"]].isna().all().all():
        raise ValueError("El flujo de programas contiene conteos suprimidos.")
    return frames, rates

def rate_rows(rates, indicator, universe, level, domain):
    return rates.loc[
        rates.indicador.eq(indicator) & rates.universo.eq(universe)
        & rates.nivel.eq(level) & rates.dominio.eq(domain)
    ].sort_values("anio")

def compare(rates, indicator, universe, level, domain):
    local = rate_rows(rates, indicator, universe, level, domain)
    if level == "Nacional":
        return local
    national = rate_rows(rates, indicator, universe, "Nacional", "Perú")
    return pd.concat([local, national], ignore_index=True)

def number(value, digits=2):
    if pd.isna(value):
        return "—"
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")
