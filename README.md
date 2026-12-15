<div align="center">

<img src="https://raw.githubusercontent.com/Phreih/Papiro/c85629a6c5ab25cb200f72448d23b5de964cfbca/icono.png" width="110" alt="Logo de Papiro">

# Papiro

**Bloc de notas de escritorio con estilo moderno, pestañas y formato de texto.**

Hecho con Python y Tkinter · Sin dependencias externas

</div>

<p align="center">
  <img src="https://raw.githubusercontent.com/Phreih/Papiro/c85629a6c5ab25cb200f72448d23b5de964cfbca/Captura.png" alt="Captura de Papiro" width="720">
</p>

## ✨ Características

- **Pestañas** como en un navegador: `+` para crear y `×` para cerrar.
- **Tus notas no se pierden**: al cerrar y volver a abrir, todo sigue ahí (con formato), aunque no lo hayas guardado en un archivo.
- **4 temas** que se recuerdan al reiniciar: Predeterminado, Claro, Noche y Lectura.
- **Interfaz estilo bento**: paneles y botones con esquinas redondeadas y colores suaves.
- **Formato de texto**:
  - Estilos de párrafo como el Bloc de Notas de Windows 11 (Título, Subtítulo, Encabezado, Subencabezado, Sección, Subsección, Cuerpo)
  - Negrita, cursiva, subrayado y tachado
  - Color de texto y resaltado
  - Listas de puntos y numeradas (continúan solas con Enter)
  - Zoom
- **Guardar y abrir** archivos `.papiro` (conservan el formato), `.txt` y `.bloc` (versión anterior).

## 🚀 Uso

Necesitas [Python 3](https://www.python.org/downloads/) (Tkinter ya viene incluido).

```bash
git clone https://github.com/Phreih/Papiro.git
cd Papiro
python papiro.py
```

## ⌨️ Atajos

| Atajo | Acción |
|---|---|
| `Ctrl + T` | Nueva pestaña |
| `Ctrl + W` | Cerrar pestaña |
| `Ctrl + Tab` / `Ctrl + Shift + Tab` | Cambiar de pestaña |
| `Ctrl + S` / `Ctrl + Shift + S` | Guardar / Guardar como |
| `Ctrl + O` | Abrir archivo |
| `Ctrl + B` / `Ctrl + I` / `Ctrl + U` | Negrita / Cursiva / Subrayado |
| `Ctrl + Rueda del mouse` | Zoom |

## 📦 Crear el .exe (Windows)

```bash
pip install pyinstaller
python -m PyInstaller --onefile --windowed --name "Papiro" --icon=icono.ico --add-data "icono.ico;." papiro.py
```

El ejecutable queda en la carpeta `dist`. Para regenerar el ícono: `pip install pillow` y `python crear_icono.py`.

## 💾 Dónde se guardan los datos

En `%APPDATA%\Papiro\`:

- `config.json`: tema y zoom
- `sesion.json`: pestañas y notas abiertas

## 📁 Estructura

```
Papiro/
├── papiro.py        # la aplicación
├── crear_icono.py   # genera icono.ico
├── icono.ico        # ícono de la app
├── icono.png        # logo para el README
├── captura.png      # captura para el README
└── README.md
```

## 📄 Licencia

Distribuido bajo la licencia MIT. Consulta el archivo [LICENSE](LICENSE) para más información.
