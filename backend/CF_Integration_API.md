## CF Integration API Documentation

### Base URL
https://internal.supremecomponents.com/nimish/substitutions/api/

### Purpose
This API provides asynchronous substitution generation for multiple MPNs across brands, using a Findchips-style integration pattern:
1. Submit batch
2. Poll status by batch ID
3. Fetch final output JSON

The outer response structure is kept compatible with FC-style workflows. The core result payload contains only:
- AlternatePartNumber
- type
- AlternateDescription

---

## Endpoints

### 1) Submit Batch
Method: POST  
Path: /api/substitutions/integration  
Content-Type: multipart/form-data

#### Form fields
- the_file (required): JSON string containing lines and data rows
- submit (required): must be yes
- batchid (optional): client-supplied batch identifier
- nostock (optional): pass 1 for FC-pattern compatibility

#### the_file schema
{
	"lines": number,
	"data": [
		{
			"sn": number,
			"mpn": string,
			"brand": string,
			"qty": number
		}
	]
}

#### Submit response
{
	"batchid": "mybatch001",
	"status_url": "https://internal.supremecomponents.com/nimish/substitutions/api/api/substitutions/integration/response-v2?batchid=mybatch001&mode=getstatus"
}

---

### 2) Poll Status
Method: GET  
Path: /api/substitutions/integration/response-v2  
Query params:
- batchid (required)
- mode (required): getstatus

#### Status response
{
	"total": 2,
	"success": 2,
	"failed": 0,
	"skip": 0,
	"que": 0,
	"output_data_file": "https://internal.supremecomponents.com/nimish/substitutions/api/api/substitutions/integration/output/mybatch001.json"
}

#### Meaning of fields
- total: total input rows accepted in the batch
- success: rows processed successfully
- failed: rows that failed processing
- skip: rows skipped (for example unsupported brand handling)
- que: rows still in queue/processing
- output_data_file: final JSON URL; empty until job completion

#### Polling guidance
- Poll every 1-2 seconds.
- Stop polling when output_data_file is non-empty.

---

### 3) Fetch Final Output
Method: GET  
Path: /api/substitutions/integration/output/{batchid}.json

#### Output response
[
  {
    "sn": 1,
    "mpn": "RC0603FR-07392KL",
    "brand": "Yageo",
    "series": "RC",
    "supported": true,
    "normalized_data": [
      {
        "AlternatePartNumber": "RC0603FR07392KL",
        "type": "Original",
        "AlternateDescription": "Paper tape, 7\" reel"
      },
      {
        "AlternatePartNumber": "RC0603FR10392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "Paper tape, 10\" reel"
      },
      {
        "AlternatePartNumber": "RC0603FR13392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "Paper tape, 13\" reel"
      },
      {
        "AlternatePartNumber": "RC0603FR7W392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "Paper tape, 7\" reel (Double Power)"
      },
      {
        "AlternatePartNumber": "RC0603FR3W392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "Paper tape, 13\" reel (Double Power)"
      },
      {
        "AlternatePartNumber": "RC0603FR7D392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "Paper tape, 7\" reel (Double Quantity)"
      },
      {
        "AlternatePartNumber": "RC0603FK07392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "Plastic (embossed) tape, 7\" reel"
      },
      {
        "AlternatePartNumber": "RC0603FK10392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "Plastic (embossed) tape, 10\" reel"
      },
      {
        "AlternatePartNumber": "RC0603FK13392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "Plastic (embossed) tape, 13\" reel"
      },
      {
        "AlternatePartNumber": "RC0603FK7W392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "Plastic (embossed) tape, 7\" reel (Double Power)"
      },
      {
        "AlternatePartNumber": "RC0603FK3W392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "Plastic (embossed) tape, 13\" reel (Double Power)"
      },
      {
        "AlternatePartNumber": "RC0603FK7D392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "Plastic (embossed) tape, 7\" reel (Double Quantity)"
      },
      {
        "AlternatePartNumber": "RC0603FS07392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "ESD-safe tape, 7\" reel"
      },
      {
        "AlternatePartNumber": "RC0603FS10392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "ESD-safe tape, 10\" reel"
      },
      {
        "AlternatePartNumber": "RC0603FS13392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "ESD-safe tape, 13\" reel"
      },
      {
        "AlternatePartNumber": "RC0603FS7W392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "ESD-safe tape, 7\" reel (Double Power)"
      },
      {
        "AlternatePartNumber": "RC0603FS3W392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "ESD-safe tape, 13\" reel (Double Power)"
      },
      {
        "AlternatePartNumber": "RC0603FS7D392KL",
        "type": "Packaging Substitute",
        "AlternateDescription": "ESD-safe tape, 7\" reel (Double Quantity)"
      },
      {
        "AlternatePartNumber": "RT0603FR07392KL",
        "type": "Electrical Equivalent",
        "AlternateDescription": "Thin-film equivalent"
      }
    ]
  },
  {
    "sn": 2,
    "mpn": "RC0603FR",
    "brand": "Yageo",
    "series": "RC",
    "supported": true,
    "normalized_data": [
      {
        "AlternatePartNumber": "",
        "type": "Invalid MPN",
        "AlternateDescription": "Incomplete or wrong MPN: Unable to parse Yageo format."
      }
    ]
  }
]

#### Final output field notes
- sn: serial number from processing order
- mpn: normalized input MPN
- brand: input brand
- series: detected series
- supported: whether brand was recognized by the generator
- normalized_data: substitutions list (minimal schema only)

---

## Minimal Substitution Schema
Each item in normalized_data contains only:
- AlternatePartNumber
- type
- AlternateDescription

No Findchips stock payload is included in this integration output.

---

## Error Behavior

### Submit endpoint
- 400: invalid submit flag or malformed the_file payload

### Status endpoint
- 400: unsupported mode
- 404: invalid batchid

### Output endpoint
- 404: invalid batchid
- 409: batch not complete yet
- 500: batch processing failed

---

## cURL Examples

### Submit
curl -X POST "https://internal.supremecomponents.com/nimish/substitutions/api/api/substitutions/integration" \
	-F 'the_file={"lines":2,"data":[{"sn":1,"mpn":"RC0603FR-07392KL","brand":"Yageo","qty":1},{"sn":2,"mpn":"RC0603FR","brand":"Yageo","qty":1}]}' \
	-F "submit=yes" \
	-F "batchid=mybatch001" \
	-F "nostock=1"

### Poll status
curl "https://internal.supremecomponents.com/nimish/substitutions/api/api/substitutions/integration/response-v2?batchid=mybatch001&mode=getstatus"

### Fetch output
curl "https://internal.supremecomponents.com/nimish/substitutions/api/api/substitutions/integration/output/mybatch001.json"

