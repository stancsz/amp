CREATE TABLE IF NOT EXISTS consultations(
    receipt_id TEXT PRIMARY KEY, recorded_at_ms INTEGER, receipt TEXT NOT NULL,
    request TEXT, response TEXT, input_source TEXT, output_source TEXT,
    receipt_source TEXT NOT NULL);
CREATE VIEW IF NOT EXISTS history AS SELECT receipt_id,
    datetime(recorded_at_ms/1000, 'unixepoch','localtime') AS local_time,
    json_extract(receipt,'$.served_model') AS model,
    json_extract(receipt,'$.synthetic') AS synthetic,
    json_extract(receipt,'$.outcome') AS outcome,
    json_extract(request,'$.goal') AS question,
    coalesce(json_extract(response,'$.contribution.text'),
             json_extract(response,'$.contribution'),json_extract(response,'$.advice')) AS answer,
    input_source,output_source,receipt_source FROM consultations;
