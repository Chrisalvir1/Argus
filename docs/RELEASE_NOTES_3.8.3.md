# Argus Home Hub v3.8.3

- **Arranque del panel.** Los formularios permanecen ocultos hasta que termina de cargar la hoja de estilos. Si la descarga falla, se muestra un botón para reintentar.
- **Resumen de seguridad.** El estado general, los contadores y «Verificar zonas» se apilan y usan todo el ancho de la columna. Así el texto permanece legible con zonas activas en escritorio y en móvil.

En WebKit se probó la carga con la hoja de estilos retrasada y bloqueada. Con dos zonas activas, se comprobó la distribución y la apertura y cierre de «Verificar zonas» en escritorio y móvil vertical y horizontal. [Comprobaciones del PR](https://github.com/Chrisalvir1/Argus/pull/68/checks)
