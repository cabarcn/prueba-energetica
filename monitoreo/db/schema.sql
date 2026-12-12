-- Esquema de data/monitoreo.db (docs/arquitectura.md, «Modelo de datos»).
-- Las horas se guardan como texto ISO 8601 en hora local, tal como vienen.

CREATE TABLE IF NOT EXISTS ejecuciones (
  id               INTEGER PRIMARY KEY,
  iniciada         TEXT    NOT NULL,          -- ISO 8601
  archivo          TEXT    NOT NULL,
  filas_leidas     INTEGER NOT NULL,
  filas_validas    INTEGER NOT NULL,
  filas_rechazadas INTEGER NOT NULL,
  duplicados       INTEGER NOT NULL,
  hash_reglas      TEXT    NOT NULL           -- versión de reglas.yaml usada
);

CREATE TABLE IF NOT EXISTS lecturas (
  equipo_id     TEXT NOT NULL,
  ts            TEXT NOT NULL,                -- hora local del dato, ISO 8601
  temperatura_c REAL NOT NULL,
  estado        TEXT NOT NULL CHECK (estado IN ('on', 'off')),
  PRIMARY KEY (equipo_id, ts)
);
CREATE INDEX IF NOT EXISTS ix_lecturas_ts ON lecturas (ts);

CREATE TABLE IF NOT EXISTS rechazos (
  id           INTEGER PRIMARY KEY,
  ejecucion_id INTEGER NOT NULL REFERENCES ejecuciones (id),
  fila         INTEGER NOT NULL,
  motivo       TEXT    NOT NULL,
  contenido    TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS alarmas (
  id           INTEGER PRIMARY KEY,
  ejecucion_id INTEGER NOT NULL REFERENCES ejecuciones (id),
  regla_id     TEXT    NOT NULL,
  tipo         TEXT    NOT NULL,
  equipo_id    TEXT    NOT NULL,
  inicio       TEXT    NOT NULL,
  fin          TEXT    NOT NULL,
  duracion_min INTEGER NOT NULL,
  en_curso     INTEGER NOT NULL DEFAULT 0,
  detalle      TEXT                          -- JSON: valores observados
);
CREATE INDEX IF NOT EXISTS ix_alarmas_equipo ON alarmas (equipo_id, inicio);

CREATE VIEW IF NOT EXISTS v_ultimo_estado AS
SELECT equipo_id, ts, temperatura_c, estado
FROM (
  SELECT l.*, ROW_NUMBER() OVER (PARTITION BY equipo_id ORDER BY ts DESC) AS rn
  FROM lecturas l
)
WHERE rn = 1;
