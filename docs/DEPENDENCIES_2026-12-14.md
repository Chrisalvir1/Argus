# Auditoría de dependencias del 14 de diciembre de 2026

Base v3.9.0 (e2ba045). Se mantienen la versión de producto y el manifest sin requisitos Python. No hay Dockerfile ni imagen propia. La matriz de regresión compara Linux AMD64 y ARM64.

| Componente | Base | Propuesta |
|---|---|---|
| Node LTS | 26.14.0 | 26.15.0 |
| pnpm | 12.26.0 | 12.29.0 |
| React Grid Layout | 2.3.0 | 2.4.0 |
| react-resizable | 4.0.2 y 3.2.0 | 3.2.0 |
| @types/react | 19.3.3 | 19.3.4 |
| Vite | 8.4.1 | 8.4.3 |
| TypeScript | 7.1.1-rc | 7.1.1-rc estable |
| setup-node | 7.1.0 | 7.2.0 |
| upload-artifact | v4 | 7.1.1-rc |
| uv | 0.13.12 | 0.13.15 |
| Ruff | 0.17.6 | 0.17.7 |

Se conserva TypeScript 7.1.1-rc porque al auditar npm la única estable publicada seguía siendo 7.0.2 y no soporta ES2026 en el comprobador. Vite genera ES2026. Argus importa solo los estilos de react-resizable, idénticos en ambas versiones. La rama 3 satisface el requisito de la cuadrícula. Se retiraron las declaraciones sin uso de nanoid 6.0.2 y source-map-js 1.3.0. PostCSS conserva nanoid 3.3.20 y source-map-js 1.3.0.

Se actualizaron las transitivas compatibles sin overrides. Rolldown pasó de 1.3.4 a 1.4.0 por el rango de Vite, PostCSS de 8.5.34 a 8.5.35, @oxc-project/types de 0.160.0 a 0.161.0, @rolldown/pluginutils de 1.1.1 a 1.1.2, @jridgewell/resolve-uri de 3.1.2 a 3.1.3, @types/estree de 1.0.9 a 1.0.11, csstype de 3.2.3 a 3.2.4, fflate de 0.8.3 a 0.8.4, tinybench de 6.2.3 a 6.2.5 y tinyexec de 1.3.1 a 1.5.1.

Se verificaron el [índice LTS](https://nodejs.org/dist/index.json), [SHA-256 de Node](https://nodejs.org/dist/v26.15.0/SHASUMS256.txt) para macOS ARM64, metadatos npm y PyPI y publicaciones de GitHub Actions. Solo Vite y @types/react tienen excepciones exactas al plazo de 24 horas por haberse publicado hoy. Dependabot revisa npm y Actions semanalmente. GitHub informó que las alertas están desactivadas. Los PR 87 y 88 quedan cubiertos.

Validación local con Python 3.14.10 y Core 2026.12.2. Instalación congelada con peers estrictos, deduplicación, pnpm audit sin avisos conocidos, pip check, Ruff, compileall, TypeScript, Vitest (79), backend (327), integración (4) y build. El archivo inicial pasa de 375110 a 375090 bytes y el directorio generado de 1687870 a 1708692 bytes. No se midió CPU o RAM en producción. Consultar Actions del PR para las pruebas de Linux y Core 2026.11.3.
