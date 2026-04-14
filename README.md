# Travel Planner API

A REST API for planning travel projects around artworks from the [Art Institute of Chicago](https://www.artic.edu/). Organize trips by creating projects, adding artworks as places to visit, and tracking which ones you've seen.

## Tech Stack

- **FastAPI** — async web framework
- **PostgreSQL 16** — database
- **SQLAlchemy 2.0** — async ORM
- **Alembic** — database migrations
- **asyncpg** — async PostgreSQL driver
- **Pydantic v2** — schema validation
- **Docker / Docker Compose** — containerization

## Architecture

Clean 3-layer architecture:

```
routes → services → repositories
```

- **Routes** — HTTP layer, request/response validation
- **Services** — business logic, constraint enforcement
- **Repositories** — data access, SQL queries

## Project Structure

```
app/
├── main.py             # App init, exception handlers
├── auth.py             # HTTP Basic Auth
├── config.py           # Settings (pydantic-settings)
├── database.py         # Async engine + session factory
├── exceptions.py       # Custom exception hierarchy
├── routes/
│   ├── projects.py
│   └── places.py
├── models/
│   ├── project.py
│   └── place.py
├── schemas/
│   ├── project.py
│   ├── place.py
│   └── pagination.py
├── services/
│   ├── project_service.py
│   └── place_service.py
├── repositories/
│   ├── project_repository.py
│   └── place_repository.py
└── external/
    ├── base.py             # Abstract client interface
    └── art_institute.py    # Art Institute of Chicago client
tests/
alembic/
```

## API

All endpoints require **HTTP Basic Auth**.

### Projects

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/projects` | List projects (paginated, filterable by name) |
| `POST` | `/api/v1/projects` | Create a project |
| `GET` | `/api/v1/projects/{id}` | Get project with its places |
| `PATCH` | `/api/v1/projects/{id}` | Update project |
| `DELETE` | `/api/v1/projects/{id}` | Delete project |

### Places

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/projects/{id}/places` | List places (paginated, filterable by visited) |
| `POST` | `/api/v1/projects/{id}/places` | Add an artwork as a place |
| `GET` | `/api/v1/projects/{id}/places/{place_id}` | Get a place |
| `PATCH` | `/api/v1/projects/{id}/places/{place_id}` | Update notes / mark as visited |

### Pagination

All list endpoints support:

```
?page=1&page_size=20
```

Response shape:
```json
{
  "items": [...],
  "total": 42,
  "page": 1,
  "page_size": 20,
  "pages": 3
}
```

### Business Rules

- Max **10 places** per project
- `external_id` must be a numeric Art Institute artwork ID
- No duplicate artworks within the same project
- Projects with at least one **visited** place cannot be deleted

## Setup

### Environment Variables

Create a `.env` file:

```env
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/travel_planner
BASIC_AUTH_USERNAME=admin
BASIC_AUTH_PASSWORD=secret
```

### Docker (recommended)

```bash
# Start app + database
make up

# Run migrations
make migrate

# View logs
make logs

# Stop
make down
```

The app will be available at `http://localhost:8000`.
Interactive docs: `http://localhost:8000/docs`

### Local Development

```bash
# Install dependencies
make install

# Start a local PostgreSQL instance, then run migrations
alembic upgrade head

# Start the server (auto-reload)
make run
```

## Tests

Tests use a dedicated PostgreSQL container (isolated from the dev database).

```bash
# Run all tests
make test

# Run a specific test by name
make test k=test_marks_as_visited
```

For running tests without Docker:

```bash
# Requires a running PostgreSQL instance at localhost:5432
# with database travel_planner_test
make test-local
make test-local k=test_marks_as_visited
```

## External API

Places are artworks from the [Art Institute of Chicago API](https://api.artic.edu/docs/) — no API key required.

When adding a place, provide the numeric artwork ID as `external_id`:

```bash
curl -u admin:secret -X POST http://localhost:8000/api/v1/projects/{id}/places \
  -H "Content-Type: application/json" \
  -d '{"external_id": "27992"}'
```

API responses are cached in-memory with a 1-hour TTL (256 entries max).

## Makefile Reference

| Command | Description |
|---------|-------------|
| `make up` | Start all services |
| `make down` | Stop all services |
| `make build` | Rebuild Docker images |
| `make migrate` | Run Alembic migrations |
| `make migration name="..."` | Generate a new migration |
| `make test` | Run tests in Docker |
| `make test k=...` | Run tests matching a name |
| `make test-local` | Run tests locally |
| `make logs` | Tail app logs |
| `make shell` | Open bash in app container |
| `make run` | Start dev server locally |
| `make install` | Install dependencies locally |
