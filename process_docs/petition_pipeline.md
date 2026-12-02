# Petition pipeline: end-to-end flow (FastAPI side)

Code described: this repository as built on 2026-12-01. Read this before changing the flow and update it after.

## Contents
1. Flow diagram
2. Endpoints
3. Statuses touched
4. Errors

## 1. Flow diagram

```
Browser ──presign──▶ Node /api/general/upload/presign ──▶ R2 URL
Browser ──PUT file──▶ R2
Browser ──submit────▶ Node /api/general/petition/submit
                        │ bronze.petition (status RECEIVED) + pg-boss job "extract-petition"
pg-boss worker ───────▶ FastAPI /api/extract-petition  (agent 1: image → silver.petition_data)
                        │ then FastAPI /api/match-department (agent 2 → gold.petition_routing)
                        ▼ via Node /api/agent/* writes; status → ROUTED
Employee (HEAD/DEPUTY) assigns → OFFICER works → RESOLVED / REJECTED / RETURNED
GM uploads office document ──▶ pg-boss "embed-office-document" ──▶ FastAPI /api/embed-document
```

This server never writes to the database. Every write goes through the Node server (`/api/agent/*`). The only direct database access is a read-only vector search on `rag.doc_embeddings`.

All endpoints need `Authorization: Bearer <AGENT_SECRET_KEY>`. A missing or wrong secret gives `401`.

## 2. Endpoints

Every response body carries `status` (`success` / `failed` / `error`), `status_code`, `error` (when not successful) and `data`.

### POST /api/extract-petition (Agent 1)
Called by the Node pg-boss worker. Reads the petition image and saves the extracted fields through Node.

Request:
```json
{ "petition_id": 12 }
```
Response 200:
```json
{ "status": "success", "status_code": 200,
  "data": { "petitioner_name": "A. Kumar", "petitioner_phone": "+919999999999", "petitioner_address": "12 Main Road",
            "petition_date": "01/12/2026", "subject": "Broken road near school", "body_text": "...",
            "language": "English", "legibility": "clear" } }
```

### POST /api/match-department (Agent 2)
Called by the Node worker right after extraction. Searches the office documents (RAG), chooses the department, urgency, summary and confidence, and saves the routing through Node.

Request:
```json
{ "petition_id": 12 }
```
Response 200:
```json
{ "status": "success", "status_code": 200,
  "data": { "department_id": 2, "category": "Road repair", "urgency": "HIGH",
            "summary": "The petitioner asks for repair of a broken road near a school.", "confidence": 0.86,
            "reasoning": "Roads belong to Public Works." } }
```
A department id the model invented is dropped (`department_id` null, confidence 0). Node flags a routing below confidence 0.6 for manual review.

### POST /api/embed-document
Called by the Node worker after the GM uploads the office document. Splits the text on lines containing only `---`, embeds each section (768 dimensions) and saves them through Node.

Request:
```json
{ "office_id": 1 }
```
Response 200:
```json
{ "status": "success", "status_code": 200, "data": { "sections": 3 } }
```

### POST /api/chat
Called by the Node public chat route. The chatbot agent uses Agents 1 and 2, the office documents and the petition tools.

Request:
```json
{ "session_id": 3, "office_id": 1, "message": "My street light is broken", "cloud_key": null }
```
Response 200:
```json
{ "status": "success", "status_code": 200, "data": { "reply": "...", "petition_id": null } }
```
`petition_id` is set only when the chatbot submitted a petition in this turn.

### GET /health
No secret. `{ "app", "version", "env", "db" }`; `db` is `ok` when `SELECT 1` works.

## 3. Statuses touched

`EXTRACTING`, `ROUTED` and `EXTRACTION_FAILED` are set by the Node server, not by this server. This server only returns success or an error; the Node worker decides the status.

## 4. Errors

| Code | Meaning |
|---|---|
| 400 | Bad input (empty or invalid field) |
| 401 | Missing or wrong bearer secret |
| 422 | Request body does not match the model (FastAPI validation) |
| 502 | The model gave no valid structured output (`StructuredOutputError`); the Node worker sets `EXTRACTION_FAILED` |
| 500 | Anything else: Node server unreachable, image download failed, model error |
