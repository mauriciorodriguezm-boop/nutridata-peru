let
    LoadCsv = (name as text, specs as list) as table =>
        let
            Path = Text.TrimEnd(NutriDataRuta, {"\", "/"}) & "\" & name & ".csv",
            Csv = Csv.Document(File.Contents(Path), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
            Headers = Table.PromoteHeaders(Csv, [PromoteAllScalars=true]),
            Typed = Table.TransformColumnTypes(Headers, specs, "en-US")
        in Typed,
    RateTypes = {{"anio",Int64.Type},{"nivel",type text},{"dominio",type text},{"indicador",type text},
                 {"universo",type text},{"n",type number},{"n_universo",type number},{"pct",type number},
                 {"li95",type number},{"ls95",type number},{"cv_pct",type number},{"estado",type text}},
    ModelKeys = {{"indicador",type text},{"modelo",type text},{"estimando",type text},
                 {"inicio",Int64.Type},{"fin",Int64.Type},{"recorte",type number}},
    Tables = [
        prevalencias = LoadCsv("prevalencias", RateTypes),
        cobertura_hogar = LoadCsv("cobertura_hogar", RateTypes),
        flujo_programas = LoadCsv("flujo_programas", {{"anio",Int64.Type},{"edad_max",Int64.Type},
            {"programa",type text},{"grupo",type text},{"n",type number},{"n_anemia",type number},{"estado",type text}}),
        asociaciones_vl = LoadCsv("asociaciones_vl", ModelKeys & {{"n",Int64.Type},{"n_vl",Int64.Type},
            {"n_excluidos",Int64.Type},{"ajustada_pp",type number},{"li95",type number},{"ls95",type number},
            {"max_dme_ponderada",type number}}),
        balance = LoadCsv("balance", ModelKeys & {{"covariable",type text},{"dme_cruda",type number},{"dme_ponderada",type number}})
    ]
in
    Tables
