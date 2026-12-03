# NutriData Perú

Aplicación escrita en Python para equipos regionales de salud. Permite comparar un territorio con el país, preparar una ficha PDF, consultar la evaluación ajustada de Vaso de Leche y comprobar el origen de las cifras.

## Ejecutar desde Visual Studio Code

Abrir esta carpeta en VS Code. En una terminal de Windows con Python 3.12 disponible, ejecutar:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

En Linux o macOS se usa `python3.12` para crear el entorno y `.venv/bin/python` para los siguientes comandos.

## Mostrar el código

- `app.py` contiene la navegación, filtros, gráficas y tablas.
- `datos.py` valida las huellas SHA-256, el grano de las tablas y la supresión antes de mostrar datos.
- `ficha.py` construye la ficha PDF con los indicadores, universos, denominadores e intervalos.
- `data/` contiene la entrega agregada del Colab, manifiesto y evidencias de gobernanza. Al actualizar los cinco CSV, actualizar también su manifiesto y el resto de evidencias del mismo lote.

## Conectar Power BI Desktop

1. En Power Query, crear un parámetro de texto `NutriDataRuta` con la ruta absoluta de `data`.
2. Crear una consulta en blanco `NutriDataFuentes` y pegar `powerbi/NutriDataFuentes.pq` en el Editor avanzado. El resultado es un registro con cinco tablas.
3. Crear cinco consultas de referencia. Para `prevalencias`, usar `= NutriDataFuentes[prevalencias]`. Repetir para `cobertura_hogar`, `flujo_programas`, `asociaciones_vl` y `balance`. Mantener la consulta de registro sin carga.
4. Aplicar cambios. Usar las medidas de `powerbi/medidas.dax`. En la página territorial, usar los campos año, nivel, dominio, indicador y universo como filtros. Para modelos, filtrar además modelo, estimando, período y recorte.
5. Probar Perú, nivel Nacional, 2025, anemia_oms y universo 6-35. La tarjeta debe mostrar 34,90 % y 9 306 observaciones. Repetir con una combinación suprimida. Guardar el informe como PBIX.

La ruta es local a la PC que abre el PBIX. Si se mueve la carpeta, ajustar el parámetro y actualizar. El paquete prepara la importación y las medidas. La verificación en Power BI Desktop requiere abrir el producto en ese entorno.

## Preparar la exposición

En Streamlit Community Cloud seleccionar este repositorio, Python 3.12 y `app.py` como entrada. Publicar solo esta carpeta con los agregados y la documentación. Validar acceso a la app y al repositorio desde una cuenta o una ventana de navegador equivalente a la de la exposición. Los microdatos de origen se conservan fuera de esta carpeta.
