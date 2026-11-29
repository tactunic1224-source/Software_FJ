# Software FJ — Fase 4, Programación 213023
Sistema de clientes, servicios y reservas en memoria, sin bases de datos. Python 3.9 o superior; sin dependencias externas.

## Ejecución
- `python main.py`: menú interactivo.
- `python main.py --pruebas`: 22 operaciones automáticas, con código de salida 0 si coinciden los resultados.
- `eventos.log`: registro de eventos y excepciones, incluidas sus causas.
- `resultados.txt` y `prueba_menu.txt`: salidas reales de las pruebas realizadas en el entorno de desarrollo.

## Componentes
1. Entidad y Cliente: abstracción, encapsulación y validación.
2. Servicio, Sala, Equipo y Asesoria: herencia y polimorfismo mediante validar, costo_base y describir. calcular_costo acepta impuesto y descuento opcionales (sobrecarga simulada).
3. Reserva: estados Pendiente, Confirmada y Cancelada; validación antes de confirmar y encadenamiento de errores.
4. Sistema y menú: listas internas, identificadores únicos por colección y control de operaciones.
5. ejecutar y pruebas: try/except/else/finally, logs y simulación de casos válidos e inválidos.

## Reglas de simulación
Tarifas en COP, duración en horas. Sala: 1–8 h; equipo: 1–24 h y cargo fijo de 10.000; asesoría: 0,5–4 h y factor 1,2. Descuento antes del impuesto; porcentajes entre 0 y 100. Disponibilidad manual, verificada al confirmar; no hay calendario ni persistencia de registros. Los datos desaparecen al salir. Los logs permanecen. Las pruebas usan una instancia separada del menú. Los valores son decisiones de diseño, no exigencias del anexo.

## Ejemplo manual
Registrar C1, Ana, ana@example.com; crear sala S1 con tarifa 50000; crear R1 para C1 y S1 por 2 horas; confirmar con impuesto 19 y descuento 10. Total esperado: 107100 COP. Consultar reservas y salir.

## Publicación
Subir los archivos al repositorio autorizado por el tutor, sin reemplazar aportes ajenos sin revisión. Completar el enlace real en el informe. No se incluyen commits ni contribuciones ficticias.
