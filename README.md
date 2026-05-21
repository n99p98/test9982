# Component Substitution Finder

Generate packaging and cross-series substitutions for electronic components from Yageo, Vishay, and Murata.

## Installation & Setup

### Backend

```bash
# From project root
cd backend/
python3 install.py
```

This will:
- Verify Python 3.8+ is installed
- Install `uv` package manager if needed
- Sync all dependencies from `pyproject.toml`

### Frontend

```bash
# From project root
cd frontend-algo/
npm i
```

## Running the Application

### Start Backend

```bash
# Inside backend/ directory
uv run uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`

### Start Frontend

```bash
# Inside frontend-algo/ directory
npm run dev
```

The frontend will be available at `http://localhost:3000`

## Supported Brands

- **Yageo**: RC, RT, RL, CC, CQ, 9C, AT, AF, AC, NR, LR, CL, MOV series
- **Vishay**: CRCW, TNPW, WSL, ACAS, MAL series
- **Murata**: GRM, GCM, GCD series (MLCCs)

## API Endpoints

- `GET /api/generate?brand={brand}&mpn={mpn}` - Generate substitutions for a single part
- `POST /api/generate/batch` - Generate substitutions for multiple parts
- `POST /api/generate/batch/export` - Export substitutions to Excel
