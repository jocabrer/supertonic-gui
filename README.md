# SuperTonic TTS GUI

App de escritorio para síntesis de voz usando [SuperTonic](https://github.com/supertone-inc/supertonic) con interfaz gráfica en CustomTkinter.

## Requisitos

- Python 3.10 o superior
- Conexión a internet (solo la primera vez, descarga ~260MB del modelo)

## Instalación

```bash
# 1. Instalar dependencias
pip install supertonic customtkinter sounddevice soundfile

# 2. Descargar main.py
# Coloca main.py en cualquier carpeta
```

## Uso

```bash
python main.py
```

La primera vez descargará el modelo automáticamente. La interfaz muestra una barra de progreso mientras carga.

## Funciones

| Control | Descripción |
|---------|-------------|
| **Texto** | Área multilinea para escribir o pegar texto |
| **Voice** | Selección de voz: M1–M5 (masculinas), F1–F5 (femeninas) |
| **Language** | 31 idiomas soportados (en, es, fr, de, ko, ja, etc.) |
| **Speed** | Velocidad del habla (0.5x – 2.0x) |
| **Quality** | Pasos de generación (4 = rápido, 50 = máxima calidad) |
| **Generate** | Genera el audio |
| **Play** | Reproduce el audio generado |
| **Save WAV** | Guarda el audio en el escritorio |

## Notas

- La descarga del modelo ocurre una sola vez y se almacena en caché
- Sin internet el modelo ya descargado sigue funcionando
- Compatible con Windows, macOS y Linux
