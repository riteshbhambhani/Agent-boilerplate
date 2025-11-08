# Prompt: Add a New FastAPI Router/Endpoint

Context:
- Routers live in `app/routers/` and are included in `app/main.py`.
- Use `APIRouter(prefix=..., tags=[...])` and Pydantic models for request/response schemas.

Task:
- Create `app/routers/<name>.py` with:

```python
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/<name>", tags=["<name>"])

class RequestModel(BaseModel):
    ...

class ResponseModel(BaseModel):
    ...

@router.post("/run", response_model=ResponseModel)
async def run(req: RequestModel) -> ResponseModel:
    ...
```

- Update `app/main.py` to `include_router(<name>.router)`.
- Log errors and return typed responses. Avoid leaking sensitive data.

Replace:
- <name>
- Request/Response fields
