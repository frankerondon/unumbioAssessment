# Scraper de Trademarks - Unumbio

Un scraper web asincrónico de alto rendimiento para extraer información de marcas registradas del sitio de la Oficina de Propiedad Intelectual de Camboya (https://digitalip.cambodiaip.gov.kh/).

## Descripción General

Este scraper descarga páginas de detalles de marca e imágenes de logos para números de presentación especificados. Maneja gestión de sesiones con cookies, reintentos de red y manejo de errores como se especifica en la prueba técnica.

**Objetivo**: Extraer HTML e imágenes de marcas registradas para:
- KH/49633/12 (MINGFAI)
- KH/59286/14 (Eesatto)
- KH/83498/19 (FORCE)

## Instalación

### Prerrequisitos
- Python 3.10+
- pip o gestor de paquetes compatible

### Pasos de Configuración

1. **Instalar dependencias de Python:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Instalar navegadores de Playwright:**
   ```bash
   playwright install chromium
   ```

## Uso

### Ejecutar con números de presentación predeterminados:
```bash
python main.py
```

### Ejecutar con números de presentación personalizados desde archivo:
```bash
python main.py -f archivo_presentaciones.txt
```

Formato del archivo (un número de presentación por línea):
```
KH/49633/12
KH/59286/14
KH/83498/19
KH/122279/26
KH/1894763/M
```

### Ejecutar con un número de presentación individual:
```bash
python main.py --filing "KH/49633/12"
```

## Salida

Los archivos descargados se guardan en la carpeta `output/`:

```
output/
├── KH4963312_1.html      # Detalles de la marca registrada (HTML)
├── KH4963312_2.jpg       # Logo de la marca (imagen JPG)
├── KH5928614_1.html
├── KH5928614_2.jpg
├── KH8349819_1.html
├── KH8349819_2.jpg
├── KH1894763M_1.html
└── KH1894763M_2.jpg
```


### Desglose de Módulos

| Módulo | Propósito |
|--------|---------|
| `config.py` | URLs, tiempos de espera, números de presentación, constantes |
| `logger_setup.py` | Configuración centralizada de registros |
| `validators.py` | Validación de formato de presentación, conversión a `afnb` |
| `session_manager.py` | Bootstrap de Playwright y extracción de cookies |
| `trademark_scraper.py` | Raspado de detalles de marcas con reintentos de Tenacity |
| `file_handler.py` | E/S de archivos HTML e imagen (asincrónico) |
| `main.py` | Orquestación y punto de entrada de CLI |

### Flujo de Ejecución

```
[main.py]
  ↓
  1. Analizar argumentos (entrada de CLI de presentación)
  ↓
  2. Validar formatos de número de presentación (validators.py)
  ↓
  3. Lanzar Playwright, capturar cookies (session_manager.py)
  ↓
  4. Crear sesión aiohttp
  ↓
  5. Para cada presentación:
     ├─ Convertir a parámetro afnb
     ├─ Obtener detalles de marca (trademark_scraper.py + reintentos de Tenacity)
     ├─ Verificar si existe (buscar div "wrap")
     ├─ Guardar HTML (file_handler.py)
     └─ Descargar imagen (file_handler.py)
  ↓
  6. Resumir resultados e informar
```


## Salida de Registros

Los registros se imprimen en la consola con formato:
```
[TIMESTAMP] [LEVEL] [MODULE] Mensaje
[2026-03-29 12:34:56] [INFO] [main] Starting Unumbio Trademark Scraper v1.0
[2026-03-29 12:34:57] [INFO] [session_manager] Navigating to: https://...
[2026-03-29 12:34:59] [INFO] [session_manager] ✓ Session cookies obtained successfully
[2026-03-29 12:35:00] [INFO] [trademark_scraper] ✓ Trademark found: KHT201249633
[2026-03-29 12:35:00] [INFO] [file_handler] Saved HTML: KH4963312_1.html
[2026-03-29 12:35:01] [INFO] [file_handler] Saved image: KH4963312_2.jpg
```


## Proceso de Pensamiento

👉 **[Ver Proceso de Pensamiento Detallado](ThoughtProcess.md)**

Este documento detalla:
- Contexto y objetivo del assessment
- Investigación inicial del sitio (Burpsuite analysis)
- Descubrimiento de formatos de filing numbers (incluyendo Madrid Protocol)
- Decisiones arquitectónicas (Hybrid Playwright + HTTP approach)
- Problemas encontrados y soluciones implementadas
- Validación de criterios de éxito
- Lecciones aprendidas
- Tiempo real invertido (~28 horas)


## Inversión de Tiempo

- Análisis e investigación: ~14 horas (investigación de red, análisis de Burpsuite, toma de decisiones)
- Implementación: ~12 horas (módulos de codificación, pruebas, manejo de errores)
- Documentación: ~2 horas (README, comentarios en línea)
- **Total: ~28 horas**

## Stack Tecnológico

| Componente | Tecnología | Versión |
|-----------|-----------|---------|
| Lenguaje | Python | 3.10+ |
| Automatización de Navegador | Playwright | 1.40+ |
| Cliente HTTP | aiohttp | 3.9+ |
| Lógica de Reintento | Tenacity | 8.2+ |
| Análisis de HTML | BeautifulSoup4 | 4.12+ |
| Tiempo de Ejecución Asincrónico | asyncio | integrado |

