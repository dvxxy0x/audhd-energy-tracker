# AuDHD Energy Tracker

Un registro de energía diario hecho en Python, CustomTkinter y SQLite. Lo he creado como proyecto práctico y para tener una herramienta sencilla para personas AuDHD (autismo + TDAH) que quieren controlar su nivel de energía sin que la propia app se convierta en otra tarea pesada.

## Qué hace y por qué está diseñado así

* **Registro en un clic:** Pulsas cómo estás ahora mismo y se guarda al momento, sin formularios ni pasos extra.
* **Botón para deshacer:** Si te equivocas de botón al ir rápido, puedes pulsar *Deshacer último* y se borra ese registro al instante.
* **Recordatorios cortos según tu estado:** Al registrar un nivel, aparece un aviso breve (por ejemplo, recordar beber agua o comer si estás en hiperfoco).
* **Todo en una sola pantalla:** Arriba tienes los botones y abajo el resumen de hoy junto con un mapa de calor de las últimas cinco semanas, sin tener que hacer scroll.
* **Colores oscuros y suaves:** Pensado para no cansar la vista.
* **Local y privado:** Todo se guarda en un archivo `database.db` en tu ordenador, sin cuentas ni conexión a internet.
