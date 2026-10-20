import os
import sys
import socket
import subprocess
import shutil
import time
import webbrowser
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
VENV_DIR = BACKEND / ".venv"

IS_WIN = os.name == "nt"


def get_free_port(start: int = 8000, end: int = 8100) -> int:
    for port in range(start, end + 1):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("127.0.0.1", port))
            return port
        except OSError:
            continue
    return start


def venv_python() -> str:
    if IS_WIN:
        return str(VENV_DIR / "Scripts" / "python.exe")
    return str(VENV_DIR / "bin" / "python")


def run(cmd: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    print(">>", " ".join(map(str, cmd)))
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=check)


def ensure_venv():
    if not Path(venv_python()).exists():
        print("Creando entorno virtual (.venv)...")
        run([sys.executable, "-m", "venv", str(VENV_DIR)])


def pip_install():
    # Verificamos si las dependencias principales están instaladas
    try:
        r = subprocess.run(
            [venv_python(), "-c", "import fastapi, uvicorn, sqlalchemy, jose, passlib, pydantic_settings; print('ok')"],
            cwd=str(BACKEND),
        )
        if r.returncode == 0 and r.stdout and b"ok" in r.stdout:
            return
    except Exception:
        pass
    print("Instalando dependencias del backend...")
    run([venv_python(), "-m", "pip", "install", "--upgrade", "pip"], check=True)
    run([venv_python(), "-m", "pip", "install", "-r", "requirements.txt"], cwd=BACKEND, check=True)


def ensure_frontend():
    npm = shutil.which("npm")
    if not npm:
        print("ERROR: Node.js/npm no encontrado.")
        print("Instala Node.js desde https://nodejs.org/")
        sys.exit(1)
    if not (FRONTEND / "node_modules").exists():
        print("Instalando dependencias del frontend...")
        run([npm, "install"], cwd=FRONTEND)
    dist = FRONTEND / "dist"
    index = dist / "index.html"
    if not index.exists():
        print("Compilando frontend...")
        run([npm, "run", "build"], cwd=FRONTEND)


def main():
    is_frozen = getattr(sys, "frozen", False)

    if not is_frozen:
        # Re-lanzar usando el venv si estamos con python del sistema
        cur = str(Path(sys.executable).resolve()).lower()
        venv_py = str(Path(venv_python()).resolve()).lower()
        if cur != venv_py:
            ensure_venv()
            pip_install()
            # Re-ejecución con venv
            args = [venv_python(), str(Path(__file__).resolve())] + sys.argv[1:]
            os.execv(venv_python(), args)

        pip_install()
        ensure_frontend()

    port = get_free_port(8000)
    print(f"Iniciando FitTrack en http://127.0.0.1:{port}")
    print("Presiona Ctrl+C para detener.")

    def open_browser():
        time.sleep(1.8)
        try:
            webbrowser.open(f"http://127.0.0.1:{port}")
        except Exception:
            pass

    threading.Thread(target=open_browser, daemon=True).start()

    if is_frozen:
        # En modo empaquetado (.exe):
        # 1. Establecer el directorio de trabajo donde reside el .exe para que la base de datos persista
        exe_dir = Path(sys.executable).resolve().parent
        os.chdir(exe_dir)

        # 2. Asegurar que los módulos empaquetados en _MEIPASS estén disponibles en sys.path
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass and str(meipass) not in sys.path:
            sys.path.insert(0, str(meipass))
    else:
        os.chdir(BACKEND)
        sys.path.insert(0, str(BACKEND))

    import uvicorn
    from app.main import app as fastapi_app
    uvicorn.run(fastapi_app, host="127.0.0.1", port=port, reload=False)


if __name__ == "__main__":
    main()
