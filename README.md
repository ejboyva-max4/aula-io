# 🎓 Aula Virtual IO · Centro de Liderazgo Creativo

Plataforma de cursos, clases en video, sesiones en vivo y mentorías, hecha en **Python + Streamlit**.

| Módulo | Qué incluye |
|---|---|
| 🌐 Sitio público | Inicio, catálogo con filtros, ficha de cada programa, clase de muestra gratis |
| 🔐 Cuentas | Registro, inicio de sesión con contraseñas cifradas (bcrypt) y roles: **admin**, **docente** y **estudiante** |
| 💳 Pasarela de pago | **Mercado Pago** (tarjetas, Yape, PagoEfectivo), **Stripe** y un modo **demo** para pruebas |
| 🎓 Panel del estudiante | Mis cursos con avance, reproductor de clases, clases en vivo, historial de pagos y perfil |
| 🛠️ Panel docente | Dashboard de ingresos, creación de cursos, lecciones (video y material), sesiones en vivo, alumnos y pagos |
| 👥 Panel admin | Todo lo anterior más la gestión de usuarios, roles y docentes |

---

## 1. Estructura del proyecto

```
aula_io/
├── app.py                  ← archivo principal (lo que ejecutas)
├── requirements.txt        ← librerías
├── Dockerfile              ← para desplegar en cualquier hosting
├── assets/                 ← logo IO (icon.png), favicon y estilos (style.css)
├── core/
│   ├── config.py           ← lectura de claves (secrets / variables de entorno)
│   ├── models.py           ← tablas de la base de datos
│   ├── database.py         ← conexión y datos iniciales
│   ├── auth.py             ← registro, ingreso y roles
│   ├── payments.py         ← Mercado Pago, Stripe y modo demo
│   ├── queries.py          ← consultas
│   └── ui.py               ← componentes visuales
├── views/                  ← páginas: public.py, student.py, admin.py
├── webhook/main.py         ← (opcional) webhook de pagos para el hosting
├── sql/schema_postgres.sql ← esquema SQL de referencia
└── .streamlit/             ← tema y ejemplo de secrets
```

---

## 2. Ejecutarlo en tu PC con Visual Studio Code

1. Instala **Python 3.11 o 3.12** (en Windows marca *"Add Python to PATH"*) y **VS Code** con la extensión **Python**.
2. Descomprime la carpeta `aula_io` y ábrela en VS Code: **Archivo → Abrir carpeta**.
3. Abre la terminal (**Ctrl + ñ** o **Terminal → New Terminal**) y crea un entorno virtual:

   ```bash
   # Windows
   python -m venv .venv
   .venv\Scripts\activate

   # Mac / Linux
   python3 -m venv .venv
   source .venv/bin/activate
   ```
   > Si Windows bloquea la activación, ejecuta una vez: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

4. Instala las librerías:
   ```bash
   pip install -r requirements.txt
   ```
5. Crea tus claves: copia `.streamlit/secrets.toml.example` como `.streamlit/secrets.toml`.
   Para probar en local **puedes borrar la línea `DATABASE_URL`** y se usará SQLite automáticamente.
6. Ejecuta la app:
   ```bash
   streamlit run app.py
   ```
   Se abre en `http://localhost:8501`. También puedes pulsar **F5** en VS Code (ya viene configurado en `.vscode/launch.json`).

### Usuarios de prueba (se crean la primera vez)

| Rol | Correo | Contraseña |
|---|---|---|
| Admin | el `ADMIN_EMAIL` de tus secrets (por defecto `admin@liderazgocreativo.pe`) | `ADMIN_PASSWORD` (por defecto `CambiaEsto123!`) |
| Docente | `docente@liderazgocreativo.pe` | `Docente123!` |
| Estudiante | `estudiante@liderazgocreativo.pe` | `Estudiante123!` |

> ⚠️ En producción cambia estas contraseñas o pon `SEED_DEMO = "false"` **antes** del primer arranque.

---

## 3. Base de datos en la nube (Supabase, gratis)

En Streamlit Cloud los archivos se borran en cada reinicio, así que **SQLite no sirve allí**. Usa PostgreSQL:

1. Crea una cuenta en **https://supabase.com** → **New project** (región: São Paulo o US East). Anota la contraseña.
2. Entra a **Project Settings → Database → Connection string → URI** y elige **Session pooler** (puerto 5432).
3. Copia la URL, reemplaza `[YOUR-PASSWORD]` por tu contraseña y pégala en `secrets.toml`:
   ```toml
   DATABASE_URL = "postgresql+psycopg2://postgres.abcd:TU_PASSWORD@aws-0-sa-east-1.pooler.supabase.com:5432/postgres"
   ```
4. Ejecuta la app: **las tablas se crean solas**. (Si prefieres, ejecuta `sql/schema_postgres.sql` en el *SQL Editor*.)

Alternativas compatibles: **Neon**, **Railway**, **Render PostgreSQL** o MySQL (cambia el driver a `mysql+pymysql://` y agrega `pymysql` a requirements).

---

## 4. Pasarela de pago

### Mercado Pago (recomendado para Perú)
1. Entra a **https://www.mercadopago.com.pe/developers/panel** → **Crear aplicación** → *Pagos online* → *Checkout Pro*.
2. Copia el **Access Token** de *Credenciales de prueba* (empieza con `TEST-`) en `MP_ACCESS_TOKEN`.
3. Prueba con las tarjetas de prueba de Mercado Pago. Cuando todo funcione, usa las **credenciales de producción** (`APP_USR-...`).
4. Pon tu URL pública en `BASE_URL`: el alumno vuelve allí después de pagar y la app **verifica el pago con la API** antes de dar acceso.

### Stripe (pagos internacionales)
Copia tu clave secreta (`sk_test_...` / `sk_live_...`) en `STRIPE_SECRET_KEY`.

### Modo demo
Si no configuras ninguna clave, aparece **"Pago de prueba"**: matricula sin cobrar. Te sirve para mostrar la plataforma.

### Pagos manuales (transferencia, Yape directo, becas)
En **Estudiantes → Matricular manualmente** el docente o admin puede dar acceso y registrar el pago.

---

## 5. Publicar en Streamlit Community Cloud (gratis)

1. Sube el proyecto a **GitHub** (el `.gitignore` ya excluye `secrets.toml` y la base local):
   ```bash
   git init
   git add .
   git commit -m "Aula Virtual IO"
   git branch -M main
   git remote add origin https://github.com/TU_USUARIO/aula-io.git
   git push -u origin main
   ```
2. Entra a **https://share.streamlit.io** → **Create app** → elige el repositorio, la rama `main` y el archivo `app.py`.
3. En **Advanced settings → Secrets**, pega el contenido de tu `secrets.toml` con la `DATABASE_URL` de Supabase y
   `BASE_URL = "https://tu-app.streamlit.app"`.
4. Pulsa **Deploy**. Cada `git push` actualiza la app automáticamente.

---

## 6. Pasar a un hosting propio con tu dominio

El proyecto incluye un `Dockerfile` que funciona en cualquier proveedor. Las claves se configuran como **variables de entorno** con los mismos nombres de `secrets.toml`.

**Opción A: Render / Railway (lo más fácil)**
1. Crea un *Web Service* desde tu repositorio de GitHub y elige **Docker**.
2. Agrega las variables de entorno: `DATABASE_URL`, `BASE_URL`, `MP_ACCESS_TOKEN`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `SEED_DEMO=false`.
3. Conecta tu dominio (por ejemplo `aula.liderazgocreativo.pe`) desde el panel y actualiza `BASE_URL`.

**Opción B: VPS (DigitalOcean, Contabo, Hostinger VPS, AWS Lightsail)**
```bash
docker build -t aula-io .
docker run -d --restart always -p 8501:8501 --env-file .env --name aula-io aula-io
```
Después configura **Nginx** como proxy hacia `localhost:8501` (con soporte de WebSocket) y un certificado SSL gratis con **Certbot**.

> ℹ️ Un hosting compartido tipo cPanel (solo PHP) **no** ejecuta Streamlit. Necesitas un VPS o una plataforma como Render o Railway.

**Webhook (recomendado en producción):** despliega `webhook/main.py` (FastAPI) como segundo servicio y registra
`https://tu-dominio/webhook/mercadopago` en Mercado Pago. Así el acceso se activa aunque el alumno cierre el navegador antes de volver al aula.

---

## 7. Videos de las clases

En cada lección pegas una URL de video:
- **YouTube** (en modo *No listado*): gratis y fácil.
- **Vimeo Pro / Bunny Stream**: si necesitas que los videos no se puedan compartir fuera del aula (restricción por dominio). Es lo recomendado para cursos de pago.
- Un enlace directo a `.mp4`.

Las portadas y los materiales (PDF o diapositivas) se pegan como enlaces de Supabase Storage, Google Drive o Cloudinary.

---

## 8. Personalización rápida

- **Colores y estilos:** `assets/style.css` (variables `--io-yellow`, `--io-purple`, `--io-violet`).
- **Áreas y tipos de programa:** `core/config.py` (`CATEGORIES`, `COURSE_TYPES`).
- **Textos de la portada:** `views/public.py`, función `home()`.
- **Moneda:** `CURRENCY` en secrets (`PEN`, `USD`...).

## 9. Notas
- Al recargar la página (F5), la sesión se cierra (comportamiento normal de Streamlit). Basta con volver a ingresar.
- Streamlit es ideal para lanzar rápido y validar. Si el aula crece a miles de alumnos simultáneos, el siguiente paso es migrar el frontend a Django o Next.js; la base de datos y los modelos se pueden reutilizar.
