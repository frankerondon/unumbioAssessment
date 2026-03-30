# Proceso de Pensamiento - Prueba Tecnica Web Scraping 


## 1. Contexto de la Prueba Tecnica

**Fecha de Recepción:** 26 de Marzo, 2026  

**URL Objetivo:** `https://digitalip.cambodiaip.gov.kh/en/trademark-search`

**Tarea:** Desarrollar un scraper asincrónico en Python que descargue información de marcas registradas desde el portal de Propiedad Intelectual de Camboya.

**Archivos a Descargar (Mínimo 3):**

| Filing Number | Marca | Owner |
|---------------|-------|-------|
| KH/49633/12 | MINGFAI | Ming Fai Enterprise International Co., Ltd. |
| KH/59286/14 | Eesatto | DIAMOND POINT Sdn Bhd |
| KH/83498/19 | FORCE | TIFORCE INTERNATIONAL CO., LTD. |

**Requerimientos Técnicos (Stack Obligatorio):**

| Componente | Tecnología |
|-----------|-----------|
| Browser Automation | Playwright (async) |
| HTTP Requests | aiohttp, httpx o curl_cffi |
| Lenguaje | Python 3.10+ |
| Async | async/await en todo el scraper |

### Criterios de Aceptación

- Resultado final (ejecutable, funcional)
- Claridad del enfoque implementado
- Calidad de la solución propuesta

---

## 2. Investigación Inicial del Sitio

### 2.1 Características Clave del Portal

Tras acceder al portal [cambodiaip.gov.kh](https://digitalip.cambodiaip.gov.kh/en/trademark-search), identifiqué:

1. **SPA (Single Page Application):** Carga contenido dinámicamente vía JavaScript
2. **REST API Interna:** Las llamadas se hacen a través de una API interna
3. **Protección por Cookies:** Las imágenes requieren cookies de sesión
4. **Sin Captcha/Login:** Pero la protección de cookies hace que `requests.get()` simple no funcione

![Portal de Cambodia IP - Vista inicial](img/Pastedimage20260327220124.png)



### 2.2 Problemas Iniciales

Cuando intenté acceder desde mi IP inicial (Venezuela), recibía:
- `ERR_TIMED_OUT` - Errores de timeout en Playwright
- Problemas de conectividad con el servidor cambodiano

**Solución:** Utilicé VPN (Proton VPN) para cambiar la IP y resolver problemas de geolocalización/bloqueo.

### 2.3 Análisis con Burpsuite

Configuré Burpsuite para interceptar y analizar las llamadas de red. Descubrí:

**REQUEST Base:**
```
GET https://digitalip.cambodiaip.gov.kh/en/trademark-search
```
![Request inicial en Burpsuite](img/Pastedimage20260329025809.png)



**RESPONSE:** Redirección `301/302` → Carga dinámicamente parámetros JSON de búsqueda
![Response con parámetros JSON](img/Pastedimage20260329032900.png)

**URL Callback (después de renderizar):**
```
https://digitalip.cambodiaip.gov.kh/en/trademark-search?tab=0&page=1&per_page=20
&search={"key":"all","value":""}
&filter={...}
```

![Callback URL con parámetros renderizados](img/Pastedimage20260329025952.png)


**Headers Importantes Capturados:**
- `i18n_redirected` (cookie)
- `laravel_session` (cookie)
- `XSRF-TOKEN` (cookie)


---

## 3. Investigación de URLs de Detalle

### 3.1 Formato de URL de Detalle

Accediendo a un trademark específico desde el grid:

```
https://digitalip.cambodiaip.gov.kh/en/trademark-search/trademark-detail
?afnb=KHT201249633
&mdftyp=biblio
&callback_url=%2Ftrademark-search
&callback_query={...}
```

**Parámetro Crítico:** `afnb` (AFNB = Filing Number convertido)
![[Pastedimage20260329030712.png]]



Adicionalmente se puede observar tanto en el modulo **trademark search** del website como la seccion **trademark detail** el callback contiene valores que estan codificados en formato URL, por tanto se uso el modulo Decoder de Burpsuite para revelar que tipo de datos se esta enviando al servidor, logrando asi obtener el siguiente resultado 

![Decoder de Burpsuite - URL descodificada](img/Pastedimage20260328212035.png)

```
https://digitalip.cambodiaip.gov.kh/en/trademark-search?tab=0&page=3&per_page=20&search={"key":"all","value":""}&filter={"province":[],"country":[],"status":[],"applicationType":[],"markFeature":[],"classification":[],"date":[],"fillDate":[],"regisDate":[],"receptionDate":[]}&advance_search=[{"type":"all","strategy":"contains_word","selectedValues":[],"inputValue":"","connectingOperator":"OR"}]&is_advanced_search=false&date_option=
```

Se puede observar que dentro del parametro `search` se coloca un formato de dato de tipo serializado donde se implementar un filtro de busqueda el cual permite mostrar todos los cards dentro del modulo **Trademark Search** del website.

### 3.2 Conversión Filing Number → AFNB

Investigué la conversión de formatos:

```
KH/49633/12        → KHT201249633
KH/59286/14        → KHT201459286
KH/83498/19        → KHT201983498
```

**Patrón Descubierto:**
- KH = Camboya
- T = Trademark
- 20YY = Año (2012, 2014, 2019, etc.)
- XXXXX = Filing ID

**Fórmula:** `KH/XXXXX/YY` → `KHT20YYXXXXX`


### 3.3 Validación de Filing Numbers Encontrados

Probé con un filing number real:

```
KH/122360/26  → afnb=KHT2026122360
```

Devuelve el siguiente contenido en HTML

![HTML con div class wrap - Filing válido](img/Pastedimage20260329012425.png)

![Contenido HTML del trademark válido](img/Pastedimage20260329012459.png)

**Resultado:** Devuelve el HTML con el div class="wrap" el cual es el elemento diferenciador para determinar si el filing list existe en el sistema

### 3.4 Validación de Filing Numbers No Encontrados

Probé con un filing number ficticio pero bien formado:

```
KH/257674/02 (fake)  → afnb=KHT2002257674
```

![HTML vacío - Filing no encontrado](img/Pastedimage20260329012600.png)

![Estructura HTML sin el div wrap](img/Pastedimage20260329012648.png)


**Resultado:** HTMLapache vacío (sin div class="wrap")


**Conclusión:** Ambos buscadores de filing list details tienen la misma estructura de HTML
```
<body>
	......
	<div id="__nuxt">
		<div id="__layout">
			<div data-X-XXXX>
				<!--
					Aqui se muestra el diferenciador si existe o no el filing number en                      la API
				-->
			</div>
		</div>
	</div>
</body>
```

Si la API consigue el filling number tras hacer un fetch del parametro `afnb=` muestra los detalles el siguiente div


```
<div data-X-XXXXX id="header" class> ... </div>
<div data-X-XXXXX data-X-XXXXX class="wrap"> ... </div>
<div data-X-XXXXX data-X-XXXXX class="footer"> ... </div>
```


Si la API no consigue el filling number tras hacer un fetch del parametro `afnb=` muestra los detalles el siguiente div

```
<div data-X-XXXXX id="header" class> ... </div>
<div data-X-XXXXX data-X-XXXXX class="footer"> ... </div>
```




---

## 4. Decisiones Arquitectónicas

### 4.1 Problema Inicial: HTTP Pure vs. Playwright

**Investigación:**
- Usé Burpsuite para capturar cookies
- Observé que las cookies (`laravel_session`, `XSRF-TOKEN`, `i18n_redirected`) se generan en la carga inicial
- **Hallazgo Crítico:** Las cookies se capturan después de que JavaScript ejecuta en la página inicial
- Después de eso, las peticiones HTTP posteriores funcionan con esas mismas cookies

### 4.2 Solución: Hybrid Approach (Playwright + HTTP)

**Estrategia Adoptada:**

```
1. Playwright Bootstrap (UNA SOLA VEZ)
   └─► Cargar URL base
   └─► Esperar renderizado Vue.js
   └─► Capturar cookies de sesión
   
2. HTTP Reutilizable (Para cada trademark)
   └─► Usar cookies capturadas
   └─► Petición a trademark-detail?afnb=...
   └─► Parsear HTML con BeautifulSoup
   └─► Descargar imagen con cookies
```


### 4.3 Stack Técnico Seleccionado

| Componente | Tecnología | Razón |
|-----------|-----------|-------|
| Browser | Playwright 1.40+ | Headless async, captura de cookies |
| HTTP Client | aiohttp 3.9+ | Async nativo, sesiones reutilizables |
| HTML Parser | BeautifulSoup4 4.12+ | Flexible, manejo robusto de HTML malformado |
| Retry Logic | Tenacity 8.2+ | Decorator-based, exponential backoff limpio |
| Async Runtime | asyncio (built-in) | Concurrencia nativa Python |

### 4.4 Manejo de Formatos de Filing Numbers

Inicialmente solo soportaba:
- `KH/XXXXX/YY` (5 dígitos + año)
- `KH/XXXXXX/YY` (6 dígitos + año)

**Descubrimiento Posterior:** Durante testing amplificado, encontré:
- `KH/XXXXXXX/M` (7 dígitos + sufijo M)

**Ejemplos:**
- `KH/1894763/M` → `KHM01894763` 
- `KH/1819638/M` → `KHM01819638`
- `KH/1909016/M` → `KHM01909016`

**Decisión:** Actualicé regex de validación a `^KH/\d{5,7}/(M|\d{2})$` para soportar todos los formatos.

---

## 5. Implementación Técnica

### 5.1 Modularización

Estructuré el código en módulos especializados:

```python
config.py                 # URLs, constantes, configuración global
logger_setup.py          # Logging centralizado
validators.py            # Validación de formatos, conversión AFNB
session_manager.py       # Bootstrap Playwright, captura de cookies
trademark_scraper.py     # Lógica principal de scraping
file_handler.py          # I/O asincrónico de archivos
main.py                  # Orquestación y CLI
```

### 5.2 Captura de Cookies (Session Manager)

```python
async def get_session_cookies():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(ignore_https_errors=True)
        await page.goto(BASE_URL, wait_until="networkidle")
        
        # Capturar cookies después de renderizado
        cookies_list = await page.context.cookies()
        return {c['name']: c['value'] for c in cookies_list}
```

### 5.3 Scraping Multi-Método

Implementé validación en cascada para detectar trademarks:

```python
def _check_trademark_exists(self, html):
    """5-method cascading validation"""
    
    # Method 1: Div wrap (95% casos)
    if soup.find("div", class_="wrap"):
        return True
        
    # Method 2: Detail sections
    if soup.find(class_="detail-content"):
        return True
        
    # Method 3: Keywords
    if html.count(keyword) >= 2:
        return True
        
    # etc. (4 métodos adicionales)
```

**Por qué:** Evita falsos negativos por cambios de estructura HTML

### 5.4 Reintentos con Tenacity

```python
@retry(
    wait=wait_exponential(multiplier=1, min=2, max=8),
    stop=stop_after_attempt(3),
    retry=retry_if_exception_type((ConnectionError, TimeoutError))
)
async def _fetch_trademark_page(self, url):
    # Reintentos: 2s → 4s → 8s
    pass
```

### 5.5 Encoding UTF-8

```python
async def save_html(self, filename, html):
    async with aiofiles.open(filename, 'w', encoding='utf-8') as f:
        await f.write(html)
```

---

## 6. Problema Encontrado: Incomplete HTML Rendering


**Síntoma:** Algunos trademarks devolvían HTML incompleto (~71KB vs ~333KB esperados)

**Root Cause:** Timeout de Playwright insuficiente (1.5s) para que Vue.js renderice completamente

**Solución:**
```python
# Antes
await page.wait_for_load_state("networkidle", timeout=1500)

# Después
await page.wait_for_load_state("networkidle", timeout=2500)
await page.wait_for_selector("div.wrap", timeout=5000)
```

**Resultado:** HTML completo en 100% de casos


---

## 7. Resultados de Ejecución

### 7.1 Test Final

Ejecuté contra 9 trademarks (incluyendo variantes de formato):

```
✓ SUCCESS | KH/49633/12   | HTML + Image (MINGFAI)
✓ SUCCESS | KH/59286/14   | HTML + Image (Eesatto)
✓ SUCCESS | KH/83498/19   | HTML + Image (FORCE)
✓ SUCCESS | KH/122318/26  | HTML + Image (adicional)
✓ SUCCESS | KH/121041/26  | HTML + Image (adicional)
✓ SUCCESS | KH/120853/25  | HTML + Image (adicional)
✓ SUCCESS | KH/1893540/M  | HTML + Image (Madrid Protocol)
✓ SUCCESS | KH/1819638/M  | HTML + Image (Madrid Protocol)
✓ SUCCESS | KH/1909016/M  | HTML + Image (Madrid Protocol)

Total: 9/9 exitosos (100%)
Tiempo total: 198 segundos (incluyendo bootstrap Playwright)
Archivos generados: 18 (9 HTML + 9 JPG)
```

### 7.2 Salida de Archivos

```
output/
├── KH4963312_1.html + KH4963312_2.jpg
├── KH5928614_1.html + KH5928614_2.jpg
├── KH8349819_1.html + KH8349819_2.jpg
├── KH1208532_1.html + KH1208532_2.jpg
├── KH1210412_1.html + KH1210412_2.jpg
├── KH1223218_1.html + KH1223218_2.jpg
├── KH1819638M_1.html + KH1819638M_2.jpg
├── KH1893540M_1.html + KH1893540M_2.jpg
└── KH1909016M_1.html + KH1909016M_2.jpg
```

---

## 8. Stack Final Utilizado

```
Python 3.10+
├── Playwright 1.40+          (browser automation, cookie capture)
├── aiohttp 3.9+              (async HTTP client, session management)
├── BeautifulSoup4 4.12+      (HTML parsing)
├── Tenacity 8.2+             (retry logic)
├── aiofiles                  (async file I/O)
└── asyncio (built-in)        (async runtime)
```
