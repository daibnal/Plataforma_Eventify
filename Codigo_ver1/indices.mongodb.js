/*=====================================================================
    ESTRATEGIA DE INDEXACIÓN - EVENTIFY
=======================================================================
Problema de negocio: en eventos de alta demanda (Cyber Days) la plataforma
recibe miles de búsquedas y compras por segundo. Sin índices, cada búsqueda
revisa la colección completa (COLLSCAN). Estos índices permiten ir directo
a los documentos necesarios (IXSCAN) en las consultas críticas de la API.
=====================================================================*/

use("no-sql-ev2");

// Datos de referencia para las pruebas (usuario y evento del seed)
const usrAmaru = db.usuarios.findOne({ run: "21684030" })._id;
const evtTeatro = db.eventos.findOne({ codigo: "EVT-VAL-001" })._id;


/*---------------------------------------------------------------------
    PARTE A: PLANES DE EJECUCIÓN ANTES DE LOS ÍNDICES
    Resultado esperado: stage COLLSCAN y totalDocsExamined = toda la colección
---------------------------------------------------------------------*/

// A.1 Búsqueda de un evento por código (CRUD de eventos, órdenes y reseñas)
db.eventos.find({ codigo: "EVT-STG-001" }).explain("executionStats");

// A.2 Órdenes de un usuario (lo que hace el $lookup de la Consulta 1)
db.ordenes_compra.find({ usuario_id: usrAmaru }).explain("executionStats");

// A.3 Reseñas de un evento (lo que hace el subpipeline de la Consulta 4)
db.review_evaluaciones.find({ evento_id: evtTeatro }).explain("executionStats");


/*---------------------------------------------------------------------
    PARTE B: CREACIÓN DE ÍNDICES
---------------------------------------------------------------------*/

/* ÍNDICE 1: eventos.codigo (simple y ÚNICO)
   Consultas que acelera:
     - GET, PUT, DELETE /eventos/{codigo} y PUT /eventos/{codigo}/restaurar
     - POST /ordenes y POST /reviews (buscan el evento por su código)
   Justificación: es la búsqueda más frecuente de la API. Al ser único,
   además impide que existan dos eventos con el mismo código, incluso si dos
   personas intentan crearlo al mismo tiempo. */
db.eventos.createIndex(
	{ codigo: 1 },
	{ unique: true, name: "idx_eventos_codigo_unico" }
);

/* ÍNDICE 2: ordenes_compra.usuario_id (simple, sobre una referencia)
   Consultas que acelera:
     - Consulta 1: $lookup usuarios -> ordenes_compra (foreignField: usuario_id)
     - POST /reviews: verifica que el usuario haya comprado el evento
   Justificación: ordenes_compra es la colección que más crece en un Cyber Day.
   Sin índice, el $lookup revisa TODAS las órdenes por cada usuario. */
db.ordenes_compra.createIndex(
	{ usuario_id: 1 },
	{ name: "idx_ordenes_usuario" }
);

/* ÍNDICE 3: review_evaluaciones.evento_id (simple, sobre una referencia)
   Consultas que acelera:
     - Consulta 4: subpipeline del $lookup ($match por evento_id)
     - POST /reviews: verifica que no exista una reseña previa del usuario
   Justificación: por cada evento, la Consulta 4 busca sus reseñas. Sin índice,
   revisa todas las reseñas una vez por cada evento. */
db.review_evaluaciones.createIndex(
	{ evento_id: 1 },
	{ name: "idx_reviews_evento" }
);

// Verificar los índices creados (cada colección también tiene el índice de _id)
db.eventos.getIndexes();
db.ordenes_compra.getIndexes();
db.review_evaluaciones.getIndexes();


/*---------------------------------------------------------------------
    PARTE C: PLANES DE EJECUCIÓN DESPUÉS DE LOS ÍNDICES
    Resultado esperado: stage IXSCAN (con indexName) y
    totalDocsExamined = solo los documentos que coinciden
---------------------------------------------------------------------*/

// C.1 Misma búsqueda por código
db.eventos.find({ codigo: "EVT-STG-001" }).explain("executionStats");

// C.2 Mismas órdenes del usuario
db.ordenes_compra.find({ usuario_id: usrAmaru }).explain("executionStats");

// C.3 Mismas reseñas del evento
db.review_evaluaciones.find({ evento_id: evtTeatro }).explain("executionStats");


/*---------------------------------------------------------------------
    PARTE D (OPCIONAL): COMPARAR SIN BORRAR LOS ÍNDICES
    hint({ $natural: 1 }) obliga a Mongo a NO usar índices (COLLSCAN).
    Sirve para mostrar el "antes" en la demo aunque los índices ya existan.
---------------------------------------------------------------------*/
db.ordenes_compra.find({ usuario_id: usrAmaru })
	.hint({ $natural: 1 })
	.explain("executionStats");
