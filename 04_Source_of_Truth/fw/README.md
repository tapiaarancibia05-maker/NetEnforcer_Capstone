# SoT de los firewalls perimetrales (rama qa/sot, solo QA)

Políticas iptables (tabla filter) de `fwa` y `fwb`, generadas con `netenforcer sot promote` en modo
simulación desde el lab de QA (ticket QA-SOT-HA-001). Esta rama es la SoT del ambiente QA: la EC2
sandbox la sigue con `NETENFORCER_GIT_BRANCH=qa/sot`. PRD sigue la SoT de `main`; pasar algo a PRD
es una PR de `qa/sot` a `main` con acuerdo del equipo.
