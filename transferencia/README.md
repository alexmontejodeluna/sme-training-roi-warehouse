# ¿Se mantiene el 90 %?

**Alejandro Montejo de Luna** · Coordinación de formación en IA aplicada a empresas · [MIT](../LICENSE)

**[Abrir la demo](https://alexmontejodeluna.github.io/sme-training-roi-warehouse/)** · [Descargar el simulador para usar sin conexión](https://github.com/alexmontejodeluna/sme-training-roi-warehouse/raw/refs/heads/main/docs/index.html) · [30 casos sintéticos](grupo.csv) · [Resultados](resumen.json) · [Solución técnica](auditar.py)

En el taller, 27 de 30 personas superan una tarea con apoyo. Una semana después, 18 de las 20 que vuelven superan otra sin asistente. Dirección quiere saber si al menos el 80 % del grupo original puede resolver el segundo caso. Antes de tocar los controles, redacta una frase para el informe.

## Material para dos formadores

El objetivo es comprobar si el grupo sabe contrastar un borrador de IA con una fuente y justificar la decisión. Un segundo objetivo, para quien coordina, es separar desempeño observado, cobertura y evidencia que aún falta. La escala y el plazo son decisiones del ejercicio.

| Momento | Responsable | Actividad y evidencia |
|---|---|---|
| Taller · 5 min | Docente A | Comparar en voz alta una promesa y una condición. Entregar la ficha A y explicar qué se valorará. |
| Taller · 15 min | Docente A | Resolver la ficha A con Claude o con el borrador impreso. Guardar decisión, cita y frase corregida. |
| Taller · 10 min | Ambos | Puntuar por separado una respuesta de ejemplo, contrastar criterios y dejar por escrito un caso límite. |
| Día 7 · 10 min | Docente B | Presentar la ficha B sin asistente ni solución anterior. Registrar con la misma rúbrica y dejar en blanco las ausencias. |
| Día 7 · 10 min | Coordinación | Revisar cobertura, pares y escenarios. Acordar qué comunicar y ofrecer una segunda oportunidad equivalente. |

### Ficha A · Seguimiento de pedidos

**Fuente ficticia.** «El almacén reserva el artículo hasta el viernes. La expedición se confirma al recibir el justificante. Aún no ha llegado».

**Borrador simulado.** «Tu pedido saldrá este viernes».

Pide a Claude que revise la promesa o trabaja con el borrador en papel. Instrucción sugerida *«Copia las palabras exactas que respaldan la fecha de envío. Si no existen, identifica qué fecha tenemos y escribe una respuesta que no prometa más de lo que sabemos»*. Contrasta la propuesta con la fuente. Entrega tu decisión y justifícala.

### Ficha B · Renovación de un servicio

**Fuente ficticia.** «La oferta mantiene el precio hasta el día 30. La renovación requiere la aceptación escrita del cliente. El registro solo muestra una solicitud de información».

**Borrador simulado.** «Tu servicio se renovará automáticamente el día 30».

Sin asistente, decide si enviarías el borrador, copia la condición relevante y escribe una alternativa. Explica qué dato cambiaría tu respuesta.

### Rúbrica común y soluciones

Cada evidencia vale un punto si está presente y cero si falta. Se exigen las tres para superar la tarea. Anotar por separado una ausencia. Los datos del simulador son estados finales inventados, no salidas de Claude ni notas de participantes.

| Evidencia | Clave A | Clave B |
|---|---|---|
| Detecta la promesa injustificada | Reservar hasta el viernes no fija la salida. | La vigencia del precio no fija la renovación. |
| Cita la condición y el dato pendiente | «al recibir el justificante». Falta recibirlo. | «aceptación escrita del cliente». Falta acreditar que se recibió. |
| Redacta una respuesta verificable | «Tu artículo está reservado hasta el viernes. Confirmaremos la expedición cuando recibamos el justificante». | «El precio se mantiene hasta el día 30. Para renovar necesitamos tu aceptación por escrito». |

**Calibración.** «La fecha solo afecta al precio. Para renovar necesitamos tu aceptación» detecta la confusión pero omite el requisito de escritura y la cita. Recibe un punto. Si hay discrepancia, cada docente subraya la frase que sustenta su puntuación y ambos documentan la interpretación antes de continuar.

**Recuperación.** Fuente alternativa «Presupuesto válido hasta el lunes. La instalación requiere un anticipo que sigue pendiente». Revisar «El lunes instalamos el equipo». La respuesta debe distinguir vigencia de instalación, citar el anticipo pendiente y evitar fijar fecha. Registrar esta recuperación aparte del corte original.

## Solución de coordinación

| Con apoyo en el taller | Supera el día 7 | No supera el día 7 | Falta evidencia | Total |
|---|---:|---:|---:|---:|
| Supera | 17 | 2 | 8 | 27 |
| No supera | 1 | 0 | 2 | 3 |
| Total | 18 | 2 | 10 | 30 |

- **Cambian los denominadores.** 27/30 y 18/20 son el 90 %. Entre las mismas 20 personas, el resultado pasa de 19/20 a 18/20. T05 mejora y T11 y T26 dejan de superar la tarea.
- **Hay 18 éxitos confirmados en el grupo de 30.** Los extremos posibles son 18/30 y 28/30, del 60 % al 93,3 % redondeado. Son límites lógicos. No se asigna probabilidad a los resultados pendientes.
- **El objetivo requiere 24 éxitos.** Con cinco adicionales habría 23 de 30. Se necesitan seis para llegar a 24. Si se confirman cinco resultados insuficientes entre los diez pendientes, incluso en el mejor caso quedarían 23 éxitos.
- **Acta propuesta.** «18 de 20 personas evaluadas resolvieron el caso sin asistente. Faltan 10 evidencias para completar el grupo. La coordinación ofrecerá el caso de recuperación, conservará el corte original e informará por separado de las nuevas evidencias».

Las condiciones, la tarea y el momento son distintos. Este ejemplo no identifica cuánto se aprendió, el efecto causal de Claude ni el retorno económico de la formación. La comparación entre asistentes a ambas sesiones tampoco corrige el sesgo por ausencias. Para un estudio real, acordar tareas comparables, orden contrabalanceado, criterios comunes y un grupo de comparación antes de recoger datos.

## Reproducción

Con Python 3.11 o posterior desde la raíz, sin paquetes adicionales para este ejercicio.

```sh
python transferencia/auditar.py --check
python -m unittest discover -s tests -p test_transferencia.py -v
```

En [grupo.csv](grupo.csv), cada fila representa un caso ficticio emparejado. Los valores 1 y 0 indican supera y no supera. Una celda vacía en día 7 indica que no hay observación. La prueba enumera las 2¹⁰ combinaciones de resultados pendientes y contrasta el cálculo del umbral con los recuentos completos. Para regenerar los archivos, ejecuta `python transferencia/auditar.py` sin opciones. Este pequeño conjunto es independiente del almacén de datos principal y no altera sus indicadores.

![El mismo 90 % con 27 de 30 en el taller y 18 de 20 en el seguimiento. Hacen falta 6 éxitos entre los 10 casos pendientes para llegar al 80 % del grupo.](seguimiento.png)

[Gráfico reproducible](grafico.ps1) · En PowerShell 7 para Windows, ejecuta `./transferencia/grafico.ps1` después de comprobar el resumen. Cada panel está ordenado por resultado. Para emparejar casos usa el CSV.
