# DJ Sync Manager
Sincroniza tu carpeta de música (Género → Subgénero) con **Serato**, **Rekordbox** y **Traktor**. macOS y Windows (beta).

- Cada backup es un crate/carpeta raíz; puedes agregar varios sin que se pisen y actualizar solo el que cambió.
- Discos externos (Serato y Traktor), vista previa de cambios, resumen final y backup automático con botón Restaurar.
- Rekordbox: se agrega a tu XML y al final se importa desde Rekordbox (la app te guía).
- Serato: opción de mantener los crates en orden alfabético.

## Descargas
Pestaña **Actions → Artifacts** (cada push) o **Releases** (cuando creas un tag `v0.5.0`).
- macOS: `.dmg` (arrastra la app a Aplicaciones). `intel` o `apple-silicon`.
- Windows: `.zip` (descomprime y abre `DJ Sync Manager.exe`). Beta: sin probar en Windows real.

## Ejecutar desde el código
    pip install -r requirements.txt && python main.py
