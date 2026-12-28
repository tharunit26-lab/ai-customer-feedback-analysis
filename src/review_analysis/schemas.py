from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


Recommendation = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=250
    )
]


class ReviewInsights(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True
    )

    summary: str = Field(min_length=1, max_length=500)

    recommendations: list[Recommendation] = Field(
        min_length=1,
        max_length=3
    )
