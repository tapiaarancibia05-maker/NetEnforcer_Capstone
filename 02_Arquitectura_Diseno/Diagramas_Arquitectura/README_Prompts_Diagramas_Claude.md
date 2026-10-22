# Prompts Claude — diagramas de software NetEnforcer

Prompts listos para pegar en Claude y que **diseñe** los diagramas (no son el
diagrama final).

| Diagrama | Prompt |
|----------|--------|
| Componentes / arquitectura de software | [`PROMPT_Claude_Diagrama_Componentes_Software.md`](./PROMPT_Claude_Diagrama_Componentes_Software.md) |
| Secuencia pipeline (+ promote) | [`PROMPT_Claude_Diagrama_Secuencia_Pipeline.md`](./PROMPT_Claude_Diagrama_Secuencia_Pipeline.md) |

## Cómo usar

1. Abre el prompt correspondiente.  
2. Copia desde `## PROMPT PARA CLAUDE` hasta el final.  
3. Pégalo en Claude; pide salida Mermaid + narrativa corta.  
4. Guarda el resultado en este mismo directorio con el nombre que sugiere cada
   prompt (o adjunta PNG/SVG a `08_Presentaciones/` si es para defensa).

## Nota

Los prompts reflejan el estado del proyecto a **2026-10** (Diff Engine + API,
promote listo, F6 diferida, Meraki por serial inventario). Si cambia el
alcance, actualiza el prompt antes de regenerar.
