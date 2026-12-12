# Arquitectura

1. **Coordinador / matriz**: un workflow lanza 100 intentos con `max-parallel: 15`.
2. **Worker**: cada intento procesa un objetivo y escribe un resultado.
3. **Resumen**: un job junta los resultados y genera `report.md`.
4. **Reporte periódico**: un workflow aparte corre cada 10 minutos.
5. **Cadena opcional**: al terminar, el workflow puede relanzar la siguiente tanda.

## Seguridad

- Los datos y credenciales se configuran como Secrets o Variables.
- `state/`, `data/`, `*.enc`, `*.token`, `.env` están en `.gitignore`.
- Este repo no debe contener estados, tokens, contraseñas ni datos personales.
- Si un resultado tiene datos sensibles, no se commitea: se sube como artifact privado o se guarda fuera del repo.
