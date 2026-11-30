# Diagnóstico y plan de mejoras · AppDeportiva

*Revisión de la rama `main` a 30-11-2026.*

## 1. Diagnóstico

### Qué hay
- **Backend FastAPI + SQLite** con ~35 endpoints: registro/login JWT, perfil, pesos corporales, ejercicios, rutinas, sesiones de entreno con series (peso, reps, RPE), diario de comidas, base de alimentos por categoría, objetivos de macros, plantillas de dieta y un generador semanal.
- **Frontend React 19 + Vite** con 5 pantallas (Login, Dashboard, Gimnasio, Nutrición, Perfil) y un tema oscuro propio. Compila sin errores.
- Cálculo de calorías Mifflin-St Jeor + factor de actividad, gráfica de peso y progreso por ejercicio (1RM estimado con Epley).

### Qué funciona (probado)
Registro, login, guardar perfil, registrar peso, calcular macros, crear la plantilla por defecto y generar la semana responden bien.

### Problemas encontrados
| # | Problema | Impacto |
|---|---|---|
| 1 | **Macros por porcentaje de calorías.** Con un perfil de 62 kg y "alta proteína" sale 220 g P / 165 g HC / 73 g G, cuando el objetivo real que se usa es ~150 g P / ~280 g HC / ~40 g G. La proteína y la grasa deberían ir en **g/kg** y los hidratos rellenar el resto. | Alto: la app recomienda una dieta que no se seguiría |
| 2 | **El generador de dietas es aleatorio por categoría** ("una proteína + un hidrato + una grasa" por comida). No sabe de restricciones (p. ej. sin pescado), gustos, platos reales, salsa/verdura, ni de que las cenas sean intercambiables. Solo genera de lunes a viernes. | Alto: es el núcleo de "dietas variadas" |
| 3 | **El registro de entreno no recoge cómo se entrena de verdad**: no hay dropsets, peso "por lado", medias repeticiones, rango objetivo de reps (p. ej. 2×10-15), notas por ejercicio ni sugerencia de progresión. | Alto para el uso diario |
| 4 | Sin seguimiento de **cintura/medidas, pasos, cardio, energía y hambre**, y sin medias semanales de peso. | Medio-alto: son los datos para ajustar la dieta |
| 5 | El generador de rutinas falla si no se ha ejecutado `seed_workouts.py` ("Not enough exercises"). La semana generada sale vacía si no hay alimentos con categoría. | Medio |
| 6 | Sin roles admin/usuario aunque el documento del proyecto lo pide. | Medio (no urge para uso personal) |
| 7 | Calidad técnica: sin tests, URL de la API fija a `127.0.0.1:8000` en dos sitios, `SECRET_KEY` por defecto en el código, `fittrack.db` subido al repo **público**, todo el estado en componentes de 800 líneas, navegación sin rutas (no hay URL por pantalla), sin diseño móvil. | Medio |

Arreglado ya en esta rama (cambios triviales): `.gitignore`, quitar `__pycache__` del repo, añadir `pydantic-settings` a `requirements.txt` (sin él el backend no arranca en un entorno limpio), `package-lock.json` desincronizado (`npm ci` fallaba) y un código HTTP mal escrito (`244`) en `api.ts`.

## 2. Plan priorizado

### Fase 0 · Cimientos (½-1 semana)
1. Variables de entorno para la URL de la API (`VITE_API_URL`) y `SECRET_KEY` en `.env`.
2. Sacar `fittrack.db` del repo y crear la BD desde migraciones + seeds idempotentes que se lanzan solos al arrancar.
3. Primeros tests de backend (pytest + TestClient) para auth, macros y generador de dietas.
4. React Router (una URL por pantalla) y un cliente de datos (TanStack Query) para quitar lógica de las páginas.

### Fase 1 · Registro de entrenos real (1-2 semanas)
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
