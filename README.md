# Memoria del trabajo Supermarket Agentic Automation para la asignatura SVRAI

## Índice

- [1. Descripción del trabajo y su implementación](#1-descripción-del-trabajo-y-su-implementación)
  - [1.1. Módulo World](#11-módulo-world)
  - [1.2. Módulo Agents](#12-módulo-agents)
    - [1.2.1. Capa Reactiva](#121-capa-reactiva)
    - [1.2.2. Capa deliberativa](#122-capa-deliberativa)
    - [1.2.3. Capa social](#123-capa-social)
  - [1.3. Módulo Communication](#13-módulo-communication)
    - [1.3.1. Comunicación para reclutamiento](#131-comunicación-para-reclutamiento)
    - [1.3.2. Comunicación dentro del equipo](#132-comunicación-dentro-del-equipo)
  - [1.4. Módulo Experiments](#14-módulo-experiments)
  - [1.5. Clase global_config.py](#15-clase-global_configpy)
  - [1.6. Clase main.py](#16-clase-mainpy)
- [2. Experimentación](#2-experimentación)
  - [2.1. Configuración de los experimentos](#21-configuración-de-los-experimentos)
  - [2.2. Lanzar los experimentos](#22-lanzar-los-experimentos) (Instrucciones de despliegue)
  - [2.3. Análisis de los resultados](#23-análisis-de-los-resultados)
- [3. Conclusiones](#3-conclusiones)

## 1. Descripción del trabajo y su implementación

En este trabajo se ha desarrollado un sistema multiagente formado por agentes BDI híbridos para la realización de la compra en un supermercado. La arquitectura del código a nivel de módulos queda representada en la Figura 1:

![Arquitectura de módulos](img/SAA_Architecture.png)
*Figura 1: arquitectura de módulos de la implementación.*

En la figura se pueden apreciar las clases $\texttt{main.py}$, $\texttt{global\_config.py}$ y los módulos $\texttt{Agents}$, $\texttt{Communication}$, $\texttt{World}$ y $\texttt{Experiments}$. Las flechas del diagrama denotan una dependencia entre clases o módulos que salen desde la parte inferior de la clase o módulo que importa hacia la parte superior de la clase o módulo importado.

En las subsecciones siguientes se ahonda en los detalles de la arquitectura, la implementación y las decisiones de diseño de cada módulo y clase.

Todo el código funcional y comentado puede encontrarse en este mismo repositorio.

### 1.1. Módulo World

El módulo $\texttt{World}$ contiene las siguientes clases:
- $\texttt{GridWorld.py}$: se trata del supermercado en el que se desarrolla la actividad de los agentes y contiene todos los elementos con los que éstos pueden interaccionar. Además, esta clase almacena la lógica de los sucesos en el mundo y es considerada una parte central del trabajo.
- $\texttt{BatteryCharger.py}$: clase que maneja la lógica de los cargadores de batería de los agentes.
- $\texttt{Cart.py}$: clase que maneja la lógica de los carros de la compra, que son entendidos como lugares estáticos en los que ir depositando los productos de un determinado pedido. Son vaciados una vez se completa el pedido.
- $\texttt{Shelf.py}$: clase que maneja la lógica de las estanterías del supermercado. Cada estantería tiene una cantidad determinada de un solo producto. Existe un límite máximo de productos por estantería y cuando se queda sin unidades deben ser respuestas.
- $\texttt{Rack.py}$: clase que maneja la lógica de las estanterías del almacén del supermercado. Todos los productos del supermercado se encuentran repartidos en las estanterías del almacén en cantidades ilimitadas para poder reponer las estanterías del supermercado cuando se agotan los productos.

Por simplicidad, se ha elegido representar el supermercado mediante una cuadrícula de tipo *GridWorld*. Cada cuadrícula del supermercado puede ser de los siguientes tipos: $\texttt{F}$ (*Floor*), $\texttt{S}$ (*Shelf*), $\texttt{C}$ (*Cart*), $\texttt{W}$ (*Warehouse floor*), $\texttt{B}$ (*Battery charger*), $\texttt{R}$ (*Rack*) y $\texttt{N}$ (*None*, para representar celdas que no tienen función), como se aprecia en la Figura 2.

![Representación de celdas del mapa](img/celdas_mapa.png)
*Figura 2 representación del mapa 1 por defecto (izquierda) y con el tipo de celda sobre cada una (derecha).*

El mapa de la Figura 2 es el primer mapa. En los experimentos se han utilizado 3 de ellos y todos tienen una parte de supermercado normal y un almacén con cargadores y *racks* de donde se cogen productos para reponer las estanterías.

Cabe resaltar que el tiempo transcurre de forma discreta, por *ticks*, en este mundo. Esto condiciona la forma en la que suceden los eventos.
### 1.2. Módulo Agents

El módulo $\texttt{Agents}$ contiene las siguientes clases:
- $\texttt{BDIAgent.py}$: es un agente BDI, ya que posee creencias, deseos e intenciones. Su arquitectura se compone de una organización por capas con tres capas: reactiva, deliberativa y social. De esta forma, sus creencias, deseos e intenciones se ven complementados por la organización en capas.
- $\texttt{pathfinding.py}$: clase que contiene el algoritmo $A^*$ para permitir al agente calcular caminos en el mapa usando la distancia *manhattan*.

Todos los agentes que participan en el trabajo cooperativo de realizar la compra en el supermercado tienen la misma arquitectura. El orden en el que se ejecutan las acciones de cada agente es aleatorio en cada *tick* para simular simultaneidad en su comportamiento.

En cuanto a la organización por capas, utilizan la misma que se presentó en la asignatura de SVRAI (ver Figura 3).

![Organización por capas del agente BDI](img/organizacion_capas_BDI.png)
*Figura 3: organización por capas del agente BDI híbrido. Fuente: https://www.cs.us.es/~fsancho/Cursos/SVRAI2627/Temas/2_Arquitecturas/.*

En esta arquitectura, la capa reactiva tiene prioridad absoluta sobre la deliberativa y la capa social actualiza las creencias de los agentes en cada *tick* debido a la comunicación. A continuación se explican en mayor detalle los aspectos de estos agentes.
#### 1.2.1. Capa Reactiva

Interrumpe cualquier acción si no es posible realizarla. Las reglas reactivas son las siguientes:
1. No moverse si la batería está agotada.
2. No entrar en una celda ocupada por otro agente.
3. Abandonar misión e ir a cargar si el agente no lleva un producto y su batería está por debajo de cierto umbral.
4. Tras llevar varios *ticks* libre (sin deseos ni intenciones), se va a cargar para no bloquear el paso.

Cabe destacar que la capa reactiva está diseñada para no permitir que el agente se quede sin batería, dado que de hacerlo se quedaría parado bloqueando el paso y, tal vez, con algún producto encima.
#### 1.2.2. Capa deliberativa

La capa deliberativa se ejecuta si la capa reactiva no toma el control durante ese *tick*. Esta capa sirve para adoptar deseos y realizar y expandir intenciones en función de las creencias que tiene el agente sobre el mundo.

Las intenciones posibles según su tipo son las siguientes:
- Intenciones atómicas (no se expanden):
	1. $\texttt{GO\_TO}$: calcula una ruta hacia un destino que se traduce en una pila de acciones $\texttt{UP}$, $\texttt{DOWN}$, $\texttt{RIGHT}$ y $\texttt{LEFT}$.
	2. $\texttt{PICK\_SHELF}$: toma un producto de la estantería.
	3. $\texttt{PICK\_RACK}$: toma un producto de la estantería del almacén.
	4. $\texttt{PUT}$: coloca un producto en el carro.
	5. $\texttt{RESTOCK}$: repone un producto de la estantería del almacén en la estantería del supermercado.
	6. $\texttt{PLUG\_IN}$: se enchufa al cargador.
	7. $\texttt{UNPLUG}$: se desenchufa del cargador.
- Intenciones no atómicas (se expanden):
	1. $\texttt{FETCH}$: intención de ir a por un producto para el carro a una estantería. Se expande en intenciones $\texttt{GO\_TO}$, $\texttt{PICK\_SHELF}$ y $\texttt{PUT}$.
	2. $\texttt{CHARGE}$: intención de ir a cargar. Se expande en intenciones $\texttt{GO\_TO}$, $\texttt{PLUG\_IN}$ y $\texttt{UNPLUG}$.
	3. $\texttt{RESTOCK\_SHELF}$: intención de ir a por un producto al *rack* para reponer una estantería vacía del supermercado. Se expande en intenciones $\texttt{GO\_TO}$, $\texttt{PICK\_RACK}$ y $\texttt{RESTOCK}$.

Los deseos que puede adoptar el agente son los siguientes:
1. $\texttt{GO\_TO}$: el deseo de ir a un lugar. Se traduce en la intención $\texttt{GO\_TO}$.
2. $\texttt{CHARGE}$: el deseo de ir a cargar. Se traduce en la intención $\texttt{CHARGE}$.
3. $\texttt{RESTOCK\_SHELF}$: el deseo de reponer una estantería vacía del supermercado. Se traduce en la intención $\texttt{RESTOCK\_SHELF}$.
4. $\texttt{FULFILL\_ORDER}$: el deseo de completar un pedido completo. Se traduce en una intención $\texttt{FETCH}$ por cada unidad de producto del pedido. Sólo tiene utilidad cuando un agente es el único encargado de completar un pedido (sin multiagencia ni comunicación, solo se ha utilizado en pruebas pero no en los resultados finales aquí expuestos).

Las creencias que tiene el agente sobre el mundo son:
- $\texttt{world}$: es el mapa $\texttt{GridWorld}$. Se le da acceso al agente a conocimiento sobre el entorno en el que opera simulando que es información concreta que se introduciría en él antes de ponerlo a trabajar.
- $\texttt{position}$: posición actual del agente en formato ${(x, y)}$.
- $\texttt{others}$: posición de los agentes que están en casillas adyacentes (horizontal y verticalmente). Esto simula un sensor de proximidad capaz de detectar agentes cercanos y evitar chocarse con ellos.
- $\texttt{carrying}$: producto que lleva el agente.
- $\texttt{shelf\_product\_locations}$: coordenadas de la estantería del supermercado que contiene cada producto.
- $\texttt{rack\_product\_locations}$: coordenadas de la estantería del almacén y los productos que ésta contiene.

#### 1.2.3. Capa social

La capa social se ejecuta en cada *tick* y sirve para permitir la comunicación del agente con los gestores de los pedidos (*managers*). El flujo de la comunicación se detalla en la subsección «1.3. Módulo Communication».

### 1.3. Módulo Communication

El módulo $\texttt{Communication}$ contiene las siguientes clases:
- $\texttt{Manager.py}$: es el gestor de un carro, se podría ver como un sensor que observa el carro. Se encarga de recibir pedidos, organizar a los agentes y reclutarlos para formar un equipo que complete el pedido. Hay un *manager* por carro y el orden en el que se ejecutan las acciones de cada *manager* es aleatorio en cada *tick* para simular simultaneidad en su comportamiento. Los *managers* ejecutan sus acciones después de los agentes.
- $\texttt{Network.py}$: es la red a través de la cual se envían los mensajes. Los mensajes se envían al final del *tick* y se leen cuando se ejecuta la capa social del agente en el siguiente *tick*, de forma que lo único que afecta a sus decisiones es el orden de ejecución que tengan en ese *tick*. Esto evita que ciertas acciones dependan de si un agente se ejecuta primero y envía un mensaje a otro agente que se ejecuta después, de tal forma que el segundo contaría con información social actualizada en ese mismo *tick*. En el diseño realizado en este trabajo no se contemplan errores de envío en la red, por lo que es seguro que todos los mensajes llegan a su destinatario.

El protocolo de comunicación utilizado en el trabajo se divide en dos partes. La primera parte se centra en el reclutamiento de los agentes por parte de los *managers* para formar un equipo asignado a un pedido. La segunda parte consiste en, una vez que los agentes forman un equipo con el *manager*, gestionar el pedido mediante asignación de tareas.

Es importante resaltar que los equipos tienen un tamaño máximo y se forman y se deshacen para cada pedido, de forma que un agente puede unirse y salir de un equipo en cualquier momento (siempre que no esté en medio de llevar un producto a un destino). A continuación se desglosa cada fase de la comunicación.

#### 1.3.1. Comunicación para reclutamiento

El flujo normal de la comunicación durante el reclutamiento es de la siguiente forma:
1. El *manager* es asignado un pedido y envía un mensaje de tipo $\texttt{RECRUIT}$ a *broadcast* (un mensaje a cada uno de los agentes de la red).
2. Los agentes ocupados lo ignoran. Los agentes libres (es decir, aquellos que no están cumpliendo otra tarea o están en un equipo) calculan el coste en pasos desde su posición al carro que tiene asignado el *manager* y envían un mensaje de tipo $\texttt{OFFER}$ con su coste.
3. El *manager* elige las ofertas de menor coste y envía mensajes de tipo $\texttt{ENROLL}$ a los agentes seleccionados para que se unan al equipo. Él los marca como dentro del equipo.
4. Si un agente recibe varios mensajes de tipo $\texttt{ENROLL}$, elige la oferta más barata (de las que él mismo envió y guardó en caché) y se adhiere a ese equipo. A los *managers* de los demás equipos les envía un mensaje de tipo $\texttt{DECLINE}$.

#### 1.3.2. Comunicación dentro del equipo

La comunicación dentro del equipo sigue el esquema *Contract Net*. El flujo normal de comunicación dentro de un equipo es de la siguiente forma:
1. El *manager* manda una solicitud de propuestas $\texttt{CFP}$ (*Call for Proposals*) a cada uno de los miembros de su equipo.
2. El agente considera la solicitud si viene de su *manager* y está disponible para trabajar. Calcula las tareas que puede completar con batería suficiente y responde con un mensaje $\texttt{PROPOSE}$ que contiene los costes del agente para cada tarea.
3. El *manager* envía un mensaje de $\texttt{ACCEPT}$ a cada agente elegido y marca cada tarea como adjudicada (*awarded*). Cada agente añade una intención $\texttt{FETCH}$ del producto que deben llevar al carro en sus intenciones.
4. Si el agente completa con éxito la tarea envía un mensaje de $\texttt{DONE}$ al *manager* y éste marca la tarea como terminada (*done*). Si el agente no puede cumplir la tarea, la abandona y envía un mensaje de $\texttt{FAIL}$ al *manager*, que marca la tarea como abierta (*open*) para adjudicarla de nuevo (vuelta al paso 1).

Si el agente necesita dejar el equipo (por motivos de batería, por ejemplo), envía un mensaje de tipo $\texttt{LEAVE}$ al *manager*, que marca la tarea que tuviera pendiente el agente como *open* y lo elimina del equipo.

El *manager* también puede sacar agentes del equipo enviando un mensaje de tipo $\texttt{RELEASE}$ cuando ya no son necesarios. Mientras los agentes están ocupados, el *manager* sigue mandando mensajes $\texttt{CFP}$ cuando ocurren eventos (como que se haya finalizado una tarea exitosamente, se haya fallado una tarea, se enrole un nuevo agente en el equipo, etc.).

### 1.4. Módulo Experiments

El módulo $\texttt{Experiments}$ contiene clases para hacer los experimentos de la manera más directa y reproducible posible. Contiene las siguientes clases:
- $\texttt{maps.py}$: contiene los mapas predefinidos para los experimentos y funciones que permiten visualizar y obtener información sobre ellos desde la misma clase.
- $\texttt{StatsCollector.py}$: contiene la interfaz $\texttt{Observer}$ y las clases $\texttt{Observable}$ y $\texttt{StatsCollector}$. Esto sirve para aplicar el patrón *Observer*: existen objetos observables y un objeto (en este caso $\texttt{StatsCollector}$) que los observa. De esta forma se desacopla el código funcional y el código utilizado para almacenar estadísticas sobre los experimentos. Referencia: [https://refactoring.guru/es/design-patterns/observer](https://refactoring.guru/es/design-patterns/observer)
- $\texttt{Evaluator.py}$: contiene funciones para lanzar experimentos con varias semillas, mostrar métricas por consola y generar gráficas a partir de los resultados de los experimentos realizados.
- $\texttt{OrderGenerator.py}$: sirve como generador aleatorio de pedidos. Para generar los productos que conforman un pedido, se tiene en cuenta que hay productos que tienden a tener mayor popularidad que otros. De esta forma, para cada experimento se realiza una ponderación gaussiana de popularidad a los productos de la lista de productos ordenada aleatoriamente para que sea más probable elegir unos que otros. Para cada pedido se eligen entre 1 y 5 productos y la cantidad de cada uno entre 1 y 4 unidades.
- $\texttt{Experiment.py}$: esta clase contiene el bucle de simulación de los experimentos y tres escenarios por defecto en los que se han realizado todas las pruebas. Los detalles de los experimentos se encuentran en la sección «2. Experimentación».

### 1.5. Clase global_config.py

La clase $\texttt{global\_config.py}$ contiene parámetros globales utilizados a lo largo de todo el código. Los valores de estos parámetros se encuentran en: [https://github.com/Marco2026/supermarket-agentic-automation/blob/main/global_config.py](https://github.com/Marco2026/supermarket-agentic-automation/blob/main/global_config.py)
### 1.6. Clase main.py

La clase $\texttt{main.py}$ contiene el código necesario para lanzar los experimentos definidos en este trabajo.

Además de los experimentos que lanzan los resultados expuestos en este trabajo completamente reproducibles por el uso de semillas definidas en cada experimento, es posible lanzar experimentos visuales en el mapa que se quiera para comprobar de forma gráfica cómo actúan los agentes.

La información concreta sobre cómo lanzar los experimentos se encuentra en la subsección «2.2. Lanzar los experimentos».
## 2. Experimentación

### 2.1. Configuración de los experimentos

Los experimentos se han lanzado sobre tres escenarios (mapas) con distinta distribución, como se puede apreciar en la Figura 4:

![Mapas utilizados para los experimentos](img/mapas_experimentos.png)
*Figura 4: mapas utilizados para los experimentos.*

Por cada escenario se han lanzado experimentos con 1, 2, 3, 4, 5 y 6 agentes trabajando simultáneamente, pudiendo conformar equipos de 4 agentes como máximo por pedido. Los experimentos realizados con un agente sirven como línea base para estudiar cómo se comporta el sistema multiagente al añadir más agentes trabajando al mismo tiempo.

Por cada número de agentes simultáneos concreto se han lanzado 30 experimentos con distinta semilla y se les ha dado 10000 *ticks* como máximo para resolver 100 pedidos

En cada mapa se han mantenido el número de cargadores y el número de carros (y, por lo tanto, el número de *managers*).

### 2.2. Lanzar los experimentos

Para lanzar los experimentos es necesario seguir los siguientes pasos:

1. Instalar los paquetes necesarios para correr los experimentos.

```Python
# Lanzar desde el directorio raíz
pip install -r requirements.txt
```

2. Acceder a la clase $\texttt{main.py}$ desde un IDE como *vscode* y darle a ejecutar. Este código es el que se utiliza:

~~~Python
if __name__ == "__main__":
	launch_experiment(num_escenario=1)
	launch_experiment(num_escenario=2)
	launch_experiment(num_escenario=3)
~~~

3. (Opcional) Descomentar la línea de código de abajo para lanzar un experimento visual y poder observar a los agentes trabajar:

~~~Python
if __name__ == "__main__":
	launch_visual_experiment(num_escenario=1, num_agentes=4)
~~~

### 2.3. Análisis de los resultados

Tras realizar mediciones sobre las distintas ejecuciones de los experimentos, se ha decidido utilizar las presentadas en esta subsección como las más relevantes para entender los resultados de los experimentos.

En primer lugar es interesante observar el número de pedidos completados según el número de agentes simultáneos involucrado en la simulación (ver Figuras 5, 6 y 7):

![Pedidos completados en el mapa 1](img/scenario_1_x_numagents_1-6_y_orderscompleted_t_10000_s_30.png)
*Figura 5: pedidos completados medios por número de agentes en el mapa 1.*

![Pedidos completados en el mapa 2](img/scenario_2_x_numagents_1-6_y_orderscompleted_t_10000_s_30.png)
*Figura 6: pedidos completados medios por número de agentes en el mapa 2.*

![Pedidos completados en el mapa 3](img/scenario_3_x_numagents_1-6_y_orderscompleted_t_10000_s_30.png)
*Figura 7: pedidos completados medios por número de agentes en el mapa 3.*

En las gráficas 5, 6 y 7 se observa una tendencia ascendente en el número de pedidos completados medio en función del número de agentes simultáneos. Es interesante resaltar que, conforme aumenta el número de agentes, aumenta la desviación respecto de la media del número de pedidos completados, por lo que introducir más agentes podría hacer algo menos previsible el número de pedidos real que se completará. También se observa que, a partir de los 4 o 5 agentes, la tendencia ascendente se atenúa levemente, lo que podría indicar que aumentar el número de agentes no va a traducirse en una mejora lineal del número de pedidos completados, probablemente debido a bloqueos en pasillos y a objetivos que provocan que los caminos de los agentes se solapen.

Si observamos ahora el número de bloqueos sufridos por los agentes en función del número de agentes simultáneos (ver figuras 8, 9 y 10):

![Bloqueos totales en el mapa 1](img/scenario_1_x_numagents_1-6_y_totalblocks_t_10000_s_30.png)
*Figura 8: bloqueos totales medios por número de agentes en el mapa 1.*

![Bloqueos totales en el mapa 2](img/scenario_2_x_numagents_1-6_y_totalblocks_t_10000_s_30.png)
*Figura 9: bloqueos totales medios por número de agentes en el mapa 2.*

![Bloqueos totales en el mapa 3](img/scenario_3_x_numagents_1-6_y_totalblocks_t_10000_s_30.png)
*Figura 10: bloqueos totales medios por número de agentes en el mapa 3.*

Los bloqueos afectan en gran medida a la realización de los pedidos, ya que retrasan su terminación y aumentan el gasto de batería de los agentes. En las gráficas 8, 9 y 10 se puede observar que para 3 agentes simultáneos o menos no hay tantos bloqueos, pero al aumentar el número de agentes los bloqueos comienzan a dispararse. De nuevo se observa mayor desviación respecto de la media en el número de bloqueos cuanto más agentes trabajan al mismo tiempo, reforzando la dificultad de predecir el comportamiento de los agentes al aumentar su número.

Otro aspecto importante de estos agentes es su capacidad de comunicación. En las figuras 11, 12 y 13 se pueden observar el número total de mensajes intercambiados de media para los distintos números de agentes simultáneos:

![Mensajes totales en el mapa 1](img/scenario_1_x_numagents_1-6_y_totalmessages_t_10000_s_30.png)
*Figura 11: mensajes totales medios por número de agentes en el mapa 1.*

![Mensajes totales en el mapa 2](img/scenario_2_x_numagents_1-6_y_totalmessages_t_10000_s_30.png)
*Figura 12: mensajes totales medios por número de agentes en el mapa 2.*

![Mensajes totales en el mapa 3](img/scenario_3_x_numagents_1-6_y_totalmessages_t_10000_s_30.png)
*Figura 13: mensajes totales medios por número de agentes en el mapa 3.*

En las gráficas 11, 12 y 13 se puede comprobar que el número de mensajes enviados (contando tanto los de los agentes como los de los *managers*, por eso el caso de 1 agente tiene tantos mensajes) crece en gran medida con el número de agentes. Sin embargo, se aprecia que a partir de los 4 agentes el crecimiento del número de mensajes totales enviados en la red comienza a menguar. Esto puede deberse en cierta medida al hecho de que la red se considera «perfecta», es decir, que no se cometen errores o se pierden paquetes durante el envío de mensajes.

A pesar de ello, tal y como funciona actualmente la red, es interesante comprobar que aumentar el número de agentes no siempre significa aumentar proporcionalmente el número de mensajes enviados, lo que puede significar tanto que una buena comunicación es crucial para un desempeño correcto del trabajo como que tal vez no pueden enviar más mensajes debido a que pasan más tiempo bloqueados tratando de realizar sus tareas.

Por último, podemos observar la batería total consumida por los agentes entre el número de pedidos completados para tener una medida de lo que cuesta en promedio completar un pedido en función del número de agentes (ver figuras 14, 15 y 16):

![Batería por pedido en el mapa 1](img/scenario_1_x_numagents_1-6_y_batteryperorder_t_10000_s_30.png)
*Figura 14: promedio de batería total consumida entre número de pedidos completados según el número de agentes en el mapa 1.*

![Batería por pedido en el mapa 2](img/scenario_2_x_numagents_1-6_y_batteryperorder_t_10000_s_30.png)
*Figura 15: promedio de batería total consumida entre número de pedidos completados según el número de agentes en el mapa 2.*

![Batería por pedido en el mapa 3](img/scenario_3_x_numagents_1-6_y_batteryperorder_t_10000_s_30.png)
*Figura 16: promedio de batería total consumida entre número de pedidos completados según el número de agentes en el mapa 3.*

En las figuras 14, 15 y 16 se puede observar que la batería total consumida entre el número de pedidos completados es levemente distinta según el mapa. Esto tiene sentido, ya que hay mapas con más área que otros o que tienen el almacén situado en una zona central en lugar de una zona más apartada. Si observamos las tendencias en las tres gráficas, se puede ver que, como norma general, la batería no tiende a tener un crecimiento exagerado en función del número de agentes hasta los 3 o 4 agentes. A partir de los 4 agentes simultáneos la batería total consumida entre el número de pedidos completados aumenta e incluso se dispara en algunos casos (Figura 15, 6 agentes).

Es importante contemplar esta métrica para comprobar el rendimiento de nuestros agentes, es decir, la relación entre lo que obtenemos (pedidos completados) en función de lo que gastamos (batería total consumida). Sin embargo, es importante contextualizar esta medida con el número de pedidos totales completados, ya que se puede observar que para 6 agentes, el coste entre el número de pedidos completados aumenta como norma general (especialmente en los mapas 2 y 3, figuras 15 y 16) y el aumento de pedidos completados disminuye como norma general (figuras 6 y 7). La excepción es el mapa 1, pero este mapa es el único de los tres cuya distribución no está inspirada en un supermercado real (Figura 4).

## 3. Conclusiones

Como conclusiones fundamentales de la experimentación, se ha comprobado que aumentar el número de agentes consigue escalar el número de pedidos completados hasta cierto punto. Sin embargo, más agentes simultáneos significan en promedio más batería consumida total por pedidos completados y más bloqueos.

En cuanto a la comunicación, se comprueba que es efectiva. Sin ella, los pedidos serían imposibles de realizar debido a que el *manager* es el encargado de saber qué pedidos faltan para completar el pedido y el encargado de organizar a los distintos agentes para conseguir los productos faltantes. El crecimiento en el número de mensajes intercambiados en la red disminuye conforme aumenta el número de agentes, lo que también puede ser debido al decrecimiento en el número de pedidos completados debido a los bloqueos: al haber menos crecimiento en el número de pedidos completados hay menos crecimiento en el número de mensajes intercambiados.

Todo esto sugiere que incrementar el número de agentes simultáneos sólo tiene sentido cuando se perfecciona el comportamiento de los agentes para evitar bloqueos entre ellos. Esta mejora podría hacer que la disminución del crecimiento en ciertas gráficas a partir de 4 o 5 agentes siguiera escalando hasta un mayor número de agentes.

Para concluir, también se ha comprobado que la arquitectura BDI sobre un agente híbrido realiza un buen trabajo en la tarea que se le ha encomendado en el presente trabajo. Esta forma de diseñar el agente, junto con la comunicación en dos niveles (reclutamiento y *Contract Net*) han hecho posible que un sistema multiagente se encargue de una tarea que un agente por sí solo realiza de forma menos efectiva.