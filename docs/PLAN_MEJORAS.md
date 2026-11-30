# Diagnóstico y plan de mejoras · AppDeportiva

*Revisión de la rama `main` a 30-11-2026.*

## 1. Diagnóstico

### Qué hay
- **Backend FastAPI + SQLite** con ~35 endpoints: registro/login JWT, perfil, pesos corporales, ejercicios, rutinas, sesiones de entreno con series (peso, reps, RPE), diario de comidas, base de alimentos por categoría, objetivos de macros, plantillas de dieta y un generador semanal.
- **Frontend React 19 + Vite** con 5 pantallas (Login, Dashboard, Gimnasio, Nutrición, Perfil) y un tema oscuro propio. Compila sin errores.
- Cálculo de calorías Mifflin-St Jeor + factor de actividad, gráfica de peso y progreso por ejercicio (1RM estimado con Epley).

### Qué funciona (probado)
Registro, login, guardar perfil, registrar peso, calcular macros, crear la plantilla por defecto y generar la semana responden bien.

### Problemas encontrados (revisión completa de `main`)
Todo lo marcado con ✅ se ha reproducido con pruebas contra la API.

**Críticos (datos y seguridad)**
| # | Problema | Dónde |
|---|---|---|
| C1 | ✅ `backend/fittrack.db` está subido a un repo **público** con 5 cuentas (una con email real) y sus hashes de contraseña. Hay que quitarlo del repo y de la historia de git, y cambiar esa contraseña si se usa en otro sitio. | `backend/fittrack.db` |
| C2 | ✅ **"Generar semana" borra el diario de esos días** con lo que hubieras apuntado a mano (comidas y alimentos), sin avisar. | `services/diet_generator.py` |
| C3 | ✅ SQLite no tiene activadas las claves foráneas: se guardan series con ejercicios que no existen y, desde ese momento, **el historial y el dashboard dan error 500 para ese usuario**. Los `ON DELETE CASCADE` tampoco funcionan: al regenerar plantillas quedan filas huérfanas (15 → 30 → 45…). | `core/database.py` |
| C4 | `SECRET_KEY` por defecto escrita en el código; tokens de 7 días sin forma de revocarlos; registro acepta contraseñas de 1 carácter; sin límite de intentos de login. | `core/config.py`, `api/auth.py` |
| C5 | ✅ Cualquier usuario puede crear alimentos y ejercicios **globales** (visibles para todos), incluso con calorías negativas, y puede usar en sus sesiones rutinas de otro usuario. | `api/nutrition.py`, `api/workout.py` |

**Funcionales**
| # | Problema | Dónde |
|---|---|---|
| F1 | ✅ Macros por % de calorías: con 62 kg y "alta proteína" salen 220 g P / 165 g HC / 73 g G, frente al objetivo real ~150 / 280 / 40. No hay forma de fijar objetivos a mano. | `services/nutrition_calculator.py` |
| F2 | ✅ **Dos catálogos de alimentos incompatibles**: el que se siembra solo al abrir Nutrición ("Proteína Magra", "Fuentes de Carbohidratos", alimentos *cocidos*, salmón, aguacate) y `seed.py` ("Proteínas", "Carbohidratos", merluza). Las plantillas buscan unos nombres u otros; si coincide el catálogo equivocado, **la semana generada sale vacía**. La BD actual tiene las 9 categorías mezcladas. | `api/nutrition.py`, `seed.py` |
| F3 | ✅ **Dos catálogos de ejercicios incompatibles**: el automático usa "Bíceps"/"Tríceps" y no tiene "Core"; el generador de rutinas pide "Brazos" y "Core" → **error 500** al pulsar "Generar plan" (pasa con la BD actual). | `api/workout.py`, `seed_workouts.py`, `services/routine_generator.py` |
| F4 | El generador de rutinas con 1-2 días genera 0 o 3 rutinas, con 5 días genera 6; borra tus rutinas sin preguntar. El botón dice "con IA" pero es aleatorio. | `services/routine_generator.py` |
| F5 | Generador de dietas aleatorio por categoría, sin restricciones (pescado, aguacate), sin platos, sin verdura ni salsa, solo lunes a viernes. El plan semanal solo muestra 5 días. | `services/diet_generator.py` |
| F6 | ✅ Series: las reps son enteros (no admite 7,5), sin dropsets, sin peso por lado, sin rango objetivo (solo un número), sin notas por ejercicio. Un entreno en curso se pierde si recargas la página. | `models.py`, `pages/Gym.tsx` |
| F7 | Sin cintura/medidas, pasos, cardio, energía, hambre ni media semanal de peso. | modelos |
| F8 | Fechas en UTC en el frontend (`toISOString`): entre las 00:00 y la 01:00/02:00 en España "hoy" es ayer. Las peticiones GET del diario y del plan semanal **crean** registros (efectos secundarios en lecturas). | `pages/*.tsx`, `api/nutrition.py` |

**Calidad y diseño**
| # | Problema |
|---|---|
| Q1 | Sin tests. Páginas de 300-800 líneas con todo el estado dentro y ~330 estilos en línea; `alert()`/`confirm()` para avisos. |
| Q2 | Sin rutas (no hay URL por pantalla, el botón atrás no funciona) y el cierre de sesión por 401 redirige a `/auth`, que no existe. |
| Q3 | URL de la API escrita en dos sitios (`api.ts` y `Auth.tsx`). |
| Q4 | En el móvil el menú lateral se apila encima del contenido (no hay navegación inferior). Números sin formatear ("2199.6 kcal", "73.3g"). El escritorio sí se ve bien: tema oscuro cuidado y coherente. |
| Q5 | Restos de la plantilla de Vite: `App.css` y las imágenes de `assets/` no se usan, el título de la pestaña es "frontend" y `lang="en"`. |
| Q6 | La BD está en `alembic_version = be4c7e4d6be4` pero las migraciones van bien desde cero (comprobado); los seeds no se integran en el arranque. |

Arreglado ya en esta rama (cambios triviales): `.gitignore`, quitar `__pycache__` del repo, añadir `pydantic-settings` a `requirements.txt` (sin él el backend no arranca en un entorno limpio), `package-lock.json` desincronizado (`npm ci` fallaba) y un código HTTP mal escrito (`244`) en `api.ts`.

## 2. Plan priorizado

### Fase 0 · Seguridad y cimientos · ✅ hecho en el PR #1 salvo lo marcado como pendiente
Hecho: BD fuera del repo (sigue en la historia de git), claves foráneas + migración de limpieza, `SECRET_KEY`/CORS por `.env`, contraseña mínima de 8, validación de valores, alimentos y ejercicios propios por usuario, catálogo único en crudo cargado al arrancar, "Generar semana" respeta lo apuntado y no mete cantidades de 0 g, generador de rutinas sin 500 y sin borrar rutinas manuales, `VITE_API_URL`, fechas locales, restos de Vite, 17 tests.
Pendiente: borrar la BD de la historia de git, límite de intentos de login, React Router + TanStack Query, GET sin efectos secundarios.

1. **C1**: quitar `fittrack.db` del repo y de la historia; cambiar la contraseña expuesta si se reutiliza.
2. **C2-C3**: no borrar diarios con datos al generar (preguntar o solo rellenar días vacíos); activar `PRAGMA foreign_keys=ON` y validar ids en la API.
3. **C4-C5**: `SECRET_KEY` y URL de la API en `.env` (`VITE_API_URL`), contraseña mínima, alimentos/ejercicios propios por usuario (`owner_id`) además del catálogo común, validación de valores (sin negativos).
4. **F2-F3**: un único catálogo de alimentos (en crudo) y de ejercicios, con seeds idempotentes que se ejecutan al arrancar.
5. Primeros tests (pytest + TestClient) que cubran todo lo anterior.
6. React Router (una URL por pantalla) y TanStack Query para sacar la lógica de las páginas.

### Fase 1 · Registro de entrenos real · ✅ hecho en el PR de Fase 1 salvo lo marcado como pendiente
Hecho: rango de reps por ejercicio de rutina (y editar rutinas), dropsets, peso por lado, medias repes, RPE decimal, "al fallo", notas por ejercicio y por sesión, pantalla de entreno con "la vez pasada" y sugerencia, borrador que sobrevive a recargar la página, doble progresión automática, importación de hojas de marcas (script, endpoint y botón) con fechas marcadas como desconocidas, 14 tests nuevos.
Pendiente: temporizador de descanso, editar una sesión ya guardada, peso base de máquinas (p. ej. los 47,6 kg de la hack) para calcular la carga total.

1. Modelo de **programa**: rotación PUSH / PULL / LEGS / UPPER con ejercicios, series y **rango de reps objetivo**.
2. Series con **tipo** (normal, dropset, al fallo), **peso por lado**, reps decimales (media repe), RPE y notas por ejercicio y por sesión.
3. Pantalla de entreno en vivo pensada para el móvil: carga la última sesión de ese día como referencia ("la vez pasada: 36×14 / 36×12"), temporizador de descanso.
4. **Doble progresión automática**: si llegas al tope del rango en todas las series, propone subir peso; si no, subir reps.
5. Importar el histórico de noviembre (script que lee el formato `peso×reps`).

### Fase 2 · Seguimiento corporal y check-in semanal (1 semana)
1. Registros diarios: peso en ayunas, pasos, cardio (min/tipo), energía y hambre (1-5). Cintura semanal.
2. Media semanal de peso y ritmo (kg/semana) con gráfica de tendencia.
3. **Reglas de ajuste** que ya se usan a mano: si no baja en 2-3 semanas, -100 kcal de hidratos; si baja >0,7 kg/semana o cae el rendimiento, subir hidratos; grasa nunca por debajo de ~0,6 g/kg.

### Fase 3 · Nutrición que se parezca a cómo comes (2 semanas)
1. Recalcular macros con g/kg (proteína ~2,2-2,5 g/kg, grasa ≥0,6 g/kg, hidratos el resto) y permitir **objetivos manuales**.
2. **Restricciones y preferencias** del usuario (alimentos excluidos, favoritos).
3. **Recetas/platos** en lugar de alimentos sueltos: plato = ingredientes en crudo + cantidades escalables (arroz + pollo + salsa + AOVE + 200 g verdura). Comidas "intercambiables" agrupadas.
4. Alimentos propios con etiqueta (batidos, panes concretos) y búsqueda en **Open Food Facts** (gratuito) por nombre o código de barras.
5. Generador semanal que **escala cantidades** para clavar macros, evita repetir el plato del día anterior, cubre fines de semana y saca la **lista de la compra**.

### Fase 4 · IA para dietas variadas y coach (2 semanas)
1. Endpoint en el backend que llama a un modelo de IA (Claude) con: perfil, objetivos, restricciones, platos que gustan y lo comido las últimas semanas.
2. La IA **propone platos nuevos** y menús semanales como JSON estructurado; el backend recalcula las cantidades con la base de alimentos (la IA propone, el cálculo de macros es determinista y verificable).
3. "Cámbiame esta comida" con alternativas de macros equivalentes.
4. Resumen semanal tipo entrenador: tendencia de peso, adherencia, marcas que suben o se estancan y una acción concreta.

### Fase 5 · Diseño y app instalable (1-2 semanas, en paralelo)
1. Sistema de diseño coherente (claro/oscuro), navegación inferior en móvil, estados vacíos y de carga cuidados.
2. **PWA** (instalable en el móvil, funciona sin conexión en el gimnasio). Más adelante, Capacitor si se quiere app de tienda.
3. Despliegue gratuito: frontend en Vercel/Netlify, backend en Render/Fly.io, BD en Postgres (Neon/Supabase).

### Más adelante
Roles admin/entrenador con asignación de rutinas y dietas a otros usuarios, otros deportes, condiciones médicas.

## 3. Decisiones pendientes
- **Uso personal o multiusuario** desde ya (afecta a roles y a cuándo pasar a Postgres).
- **IA**: qué proveedor usar y quién paga la API. El cálculo de macros seguirá siendo propio para que sea fiable.
- **Repo público**: valorar hacerlo privado si se van a guardar datos reales en él.
