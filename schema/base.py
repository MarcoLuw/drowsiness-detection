from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    """Base of every schema: unknown fields are rejected and values cannot be changed."""

    model_config = ConfigDict(extra="forbid", frozen=True)


Probability = Annotated[float, Field(strict=True, ge=0, le=1)]
