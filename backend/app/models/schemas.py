"""Pydantic request/response models for the API."""

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class Source(BaseModel):
    """A manual excerpt that supported an answer."""

    source: str
    page: int | None = None
    snippet: str
    score: float | None = None


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1)
    top_k: int | None = None
    history: list[ChatMessage] = Field(default_factory=list)
    machine: str | None = None  # optional machine code to scope the semantic layer


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source] = Field(default_factory=list)


class DocumentInfo(BaseModel):
    source: str
    chunks: int
    pages: int | None = None


class DocumentList(BaseModel):
    documents: list[DocumentInfo] = Field(default_factory=list)
    total_chunks: int = 0


class IngestResult(BaseModel):
    source: str
    chunks_added: int
    pages: int
    message: str


class Machine(BaseModel):
    code: str
    name: str
    plc: dict = Field(default_factory=dict)
    description: str = ""


class MachineList(BaseModel):
    machines: list[Machine] = Field(default_factory=list)


class ParameterTable(BaseModel):
    """Payload to create/grow a semantic-layer parameter table from a query."""

    machine_code: str
    name: str
    category: str = ""
    description: str = ""
    attributes: list[dict] = Field(default_factory=list)
    kpis: list[dict] = Field(default_factory=list)


class ExtractRequest(BaseModel):
    """Ask the LLM to structure free text (e.g. a chat answer) into a table."""

    machine_code: str
    text: str = Field(..., min_length=1)
    name: str | None = None


class DerivedAttribute(BaseModel):
    """A field computed from PLC tags via a formula (a derived/virtual tag)."""

    machine_code: str
    name: str = Field(..., min_length=1)
    formula: str = Field(..., min_length=1)   # references tag symbols, e.g. sqrt(3)*Arc_Voltage*Electrode_Current
    inputs: list[str] = Field(default_factory=list)  # tag symbols used
    parameter: str = "Derived Fields"          # the table to put it in
    unit: str = ""
    output: str = ""                           # where the result is written, e.g. %DB1.DBD50
    description: str = ""


class HealthResponse(BaseModel):
    status: str
    llm_configured: bool
    model: str
    documents: int
    chunks: int
    semantic_available: bool = False
    machines: int = 0
    parameters: int = 0
