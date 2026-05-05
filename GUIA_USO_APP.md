# Guia de uso - Tipster IA

Esta app muestra partidos relevantes, probabilidades, mercados de apuestas, combinadas sugeridas e historial de resultados usando API-FOOTBALL.

## 1. Requisitos

- Windows con PowerShell.
- Python instalado y disponible como `python`.
- Una API key de API-FOOTBALL / API-Sports.
- Conexion a internet solo cuando quieras actualizar datos desde la API.

Flutter no es necesario para usar la app web. La app se ve desde el navegador.

## 2. Conseguir la API key

1. Entrar a `https://dashboard.api-football.com/`.
2. Crear cuenta o iniciar sesion.
3. Copiar la API key del dashboard.
4. No subir ni pegar esa key en GitHub.

## 3. Levantar el backend

Abrir PowerShell y entrar al backend:

```powershell
cd "C:\Users\jonat\OneDrive\Escritorio\FACULTAD\Jonathan Vitangeli\Bot Futbol\predicciones-futbol-bot\backend"
```

Activar el entorno virtual:

```powershell
.\venv\Scripts\activate
```

Si el entorno virtual no existe o esta roto:

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

Configurar la API key en esa misma terminal:

```powershell
$env:API_FOOTBALL_KEY="TU_API_KEY"
```

Levantar el servidor:

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 4. Abrir la app

En el navegador:

```text
http://localhost:8000/app
```

Tambien podes ver la documentacion tecnica:

```text
http://localhost:8000/docs
```

## 5. Como usar la pantalla

La pantalla principal incluye:

- Filtro por fecha.
- Busqueda por equipo o liga.
- Mejores picks del dia.
- Tarjetas de partidos.
- Combinadas dentro de cada tarjeta.
- Historial de partidos terminados.

Al tocar una tarjeta de partido, se abre el detalle con:

- Probabilidad de local, empate y visitante.
- Sugerencia de API-FOOTBALL si existe.
- Combinadas posibles de ese partido.
- Estadisticas del partido si estan disponibles.
- Mercados de apuestas disponibles.

## 6. Cache y boton Actualizar

La app usa cache persistente para no gastar consultas de API-FOOTBALL innecesariamente.

El cache se guarda en:

```text
backend/.api_cache
```

Regla de funcionamiento:

- Cargar la app normalmente usa cache.
- Abrir un partido usa cache.
- Cambiar fecha usa cache si ya existe.
- El boton `Actualizar` fuerza nuevas consultas a API-FOOTBALL.

Esto es importante porque el plan gratis suele tener limite de requests por minuto y por dia.

## 7. Endpoints utiles

Partidos del dia:

```text
http://localhost:8000/matches/today
```

Forzar actualizacion:

```text
http://localhost:8000/matches/today?refresh=true
```

Analisis de un partido:

```text
http://localhost:8000/matches/ID_DEL_PARTIDO/analysis
```

Combinadas:

```text
http://localhost:8000/matches/combinations
```

Mejores picks:

```text
http://localhost:8000/matches/best-picks
```

Historial:

```text
http://localhost:8000/matches/history?days=3
```

## 8. Que partidos trae

La app busca:

- Partidos de Primera Division Argentina.
- Partidos de UEFA Champions League.
- Equipos de Primera Argentina aunque jueguen otra copa.
- Equipos de Champions aunque jueguen otra liga o copa.

Ejemplos:

- Boca en Libertadores.
- Lanus en Sudamericana.
- Arsenal en Champions.
- Real Madrid en liga local si aparece en la fecha consultada.

## 9. Por que algunos partidos no tienen datos

Puede pasar que una tarjeta no tenga probabilidades, combinadas o estadisticas.

Motivos comunes:

- API-FOOTBALL no tiene prediccion para ese fixture.
- No hay cuotas disponibles para ese partido.
- El partido todavia no empezo y no hay estadisticas en vivo.
- El bookmaker no ofrece mercados de corners, tiros o saques de banda.
- Se agoto el limite de consultas de la API.

## 10. Rate limit

Si aparece:

```text
Too many requests. Your rate limit is 10 requests per minute.
```

Hacer esto:

1. Esperar 1 minuto.
2. No recargar muchas veces.
3. Usar la app normalmente con cache.
4. Apretar `Actualizar` solo cuando realmente quieras traer datos nuevos.

## 11. Seguridad de la API key

No pegar la API key en archivos del repo ni en GitHub.

Usarla solo como variable de entorno:

```powershell
$env:API_FOOTBALL_KEY="TU_API_KEY"
```

Si alguna vez la pegaste en un chat, commit o captura publica, regenerala desde el dashboard de API-FOOTBALL.

## 12. Problemas comunes

### `API_FOOTBALL_KEY not set`

Falta cargar la key en la terminal donde corre Uvicorn:

```powershell
$env:API_FOOTBALL_KEY="TU_API_KEY"
```

Luego reiniciar:

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### `flutter no se reconoce`

No importa para esta version. Usar la app web:

```text
http://localhost:8000/app
```

### La app muestra datos viejos

Eso es por el cache. Para pedir datos nuevos, usar el boton `Actualizar`.

### No aparecen combinadas de tiros o saques de banda

La app esta preparada para reconocer esos mercados, pero API-FOOTBALL no siempre los devuelve. Si el bookmaker no los publica, no se pueden calcular.

## 13. Uso recomendado

1. Levantar backend.
2. Abrir `/app`.
3. Revisar mejores picks.
4. Entrar al detalle de cada partido.
5. Mirar mercados disponibles.
6. Revisar combinadas sugeridas.
7. Consultar historial antes de confiar en una estrategia.
8. Usar `Actualizar` con cuidado para no gastar consultas.

La app no garantiza resultados. Las probabilidades y combinadas son sugerencias generadas desde datos disponibles, cuotas y predicciones externas.
