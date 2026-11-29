# Argus Home Hub v3.8.2

Argus prepara el tablero y el menú de ajustes mientras eliges el perfil. Los datos del tablero se solicitan después de validar la sesión. Si usas Efectos 3D, también se adelanta la descarga de Three.js cuando la preferencia de movimiento lo permite.

- **Perfil en móvil.** El menú se abre dentro de la pantalla y por encima de la tarjeta. La tarjeta compacta tiene su propio acceso a los ajustes. Se eliminaron las reglas antiguas que podían desplazar el menú fuera de la vista.
- **Arranque móvil.** Se muestra un indicador discreto durante la carga. Una reconexión temporal se indica con un mensaje neutro. Los errores de inicio conservan el botón de reintento.
- **Central de Seguridad.** El núcleo espera a que su renderizador esté listo. Con WebGL funciona el núcleo original de Three.js. Si WebGL falla, se mantiene el giro mediante CSS.

Se verificaron la selección de perfil, la reconexión, la apertura y cierre de ajustes y el cambio de modo en WebKit con dimensiones de iPhone. También se comprobaron el arranque con el módulo 3D retrasado y el giro de respaldo con WebGL desactivado. [PR y comprobaciones](https://github.com/Chrisalvir1/Argus/pull/67/checks)
