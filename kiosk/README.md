# Espejo mágico: instalación y uso

## Instalar en la OptiPlex (o cualquier PC con Windows 10/11)

1. Conectá la webcam y la PC a internet (solo para instalar).
2. Abrí **PowerShell** y ejecutá:

```powershell
powershell -ExecutionPolicy Bypass -Command "iwr https://raw.githubusercontent.com/sdarionicolas-boop/photobooth-app/feature/magic-mirror/kiosk/install-optiplex.ps1 -OutFile $env:TEMP\install-optiplex.ps1; & $env:TEMP\install-optiplex.ps1"
```

El instalador pregunta el título del evento y la contraseña de admin, instala `git` y `uv` si faltan,
descarga el programa en `C:\photobooth`, lo configura (webcam, QR, título, tira) y lo deja para que
arranque solo al iniciar sesión. Se puede volver a ejecutar para actualizar.

3. A mano en esa PC (una sola vez):
   - Girar la pantalla a vertical: Configuración → Sistema → Pantalla → Orientación.
   - Inicio de sesión automático (`netplwiz`), para que arranque solo tras un corte de luz.

## Uso diario

- Abrir: `C:\photobooth\photobooth-app\kiosk\start-kiosk.ps1` (o reiniciar la PC, arranca solo).
- Salir del kiosco: **Alt+F4**.
- **Manejo del evento (con mouse y teclado):** en la pantalla del espejo, **F** saca una foto y **T** una tira. El panel `Espejo.exe` tiene los mismos botones (SACAR FOTO / SACAR TIRA).
- **Diseño del marco:** se elige en el panel (`Espejo.exe`, antes de iniciar) o en la pantalla de configuración web. Hay 6: noche estrellada, negro y oro, blanco elegante, rosa romántico, verde esmeralda y fiesta de colores. La frase y la fecha salen siempre.
- **Después de cada foto:** botones **Guardar** (Enter) y **Repetir** (R). Repetir saca la misma foto de nuevo y deja la anterior en `Descartadas` dentro de la carpeta del evento (no se borra).
- **Imprimir:** **Guardar e imprimir** (tecla P = 1 copia) manda la foto a la impresora en hoja 10x15; la tira sale dos veces en la misma hoja para cortarla. Guardar solo no imprime. Si la foto ya se imprimió o se llegó al tope de hojas, pregunta antes. Cada impresión queda en `Impresiones.csv` dentro de la carpeta del evento. Impresora y tope se eligen en `Espejo.exe` antes de iniciar.
- **Cambiar la frase del evento:** botón **Admin** (arriba a la derecha) -> pestaña **Evento**, o 5 clics sobre la frase. La fecha de hoy se agrega sola y la frase y la fecha salen en cada foto y tira.

## Panel del evento (Espejo.exe) y dónde quedan las fotos

El instalador crea el acceso directo **Espejo** en el escritorio (o `.\kiosk\build-launcher.ps1 -DesktopShortcut`). Botones: iniciar/cerrar el espejo, abrir la carpeta de fotos, imprimir fotos otra vez, copia de seguridad y administración.

- **Fotos terminadas** (con marco, frase y fecha): `media\processed_full\` dentro de la carpeta de la app (p. ej. `C:\photobooth\media\processed_full`).
- **Originales de la cámara**: `media\camera_original\`.
- **Copia automática** (cada ~1 minuto mientras el panel está abierto, nunca borra nada): `Documentos\Fotos Espejo\Fotos` y `\Originales`.
- Si la impresora se traba, no se pierde nada: **Imprimir fotos otra vez...** abre las fotos y las manda a la impresora predeterminada de Windows.

## QR en el salón

El QR apunta a la IP de la PC en la red. La PC y los celulares de los invitados tienen que estar en el **mismo Wi-Fi/router**.
En cada arranque `start-kiosk.ps1` actualiza el QR con la IP actual. Si cambiás de red con el programa ya abierto,
cerralo y volvé a abrirlo.

## Si algo falla

- Registro del kiosco: `log\kiosk.log`. Registro del programa: `log\`.
- Webcam no detectada: probá otro puerto USB; el nombre exacto se pasa con `--camera "Nombre"`.
- Se ve la pantalla de Edge en vez del kiosco: cerrá Edge y ejecutá `start-kiosk.ps1`.
