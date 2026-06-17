# Analisis_baterias_SEMA

Aplicación pública en Streamlit para análisis técnico de baterías VRLA del sistema semafórico.

## Qué incluye

- Curvas maestras basadas en la referencia técnica del notebook `Notebook/baterias.ipynb`.
- Generación de datos simulados para múltiples baterías.
- Carga de archivos CSV o Excel en formato compacto.
- Formulario manual para captura de lecturas.
- Validación técnica y de catálogos.
- Mosaico Plotly de seis gráficas técnicas.

## Estructura principal

- `app.py`: entrypoint de Streamlit.
- `src/battery_dashboard/`: paquete principal de UI, datos y gráficas.
- `config/catalogos_baterias.py`: catálogos funcionales.
- `templates/plantilla_cargue_baterias.csv`: plantilla mínima de carga.
- `schemas/formulario_baterias_schema.json`: contrato de referencia del formulario.
- `app_assets/styles/control_center.css`: tema visual control center.

## Instalación

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Ejecución

```bash
streamlit run app.py
```

## Flujo sugerido

1. Entrar a `Curvas maestras` para revisar la referencia base.
2. Probar `Datos simulados` para generar escenarios reproducibles.
3. Cargar un archivo desde `Cargar CSV` o registrar lecturas en `Formulario manual`.
4. Revisar `Validación` y luego `Mosaico de gráficas`.

## Datos de ejemplo

- `data/bateria_vrla_simulada.csv` contiene una muestra técnica compatible con la app.
- El notebook original no se modifica y sigue siendo la referencia funcional del modelo.
