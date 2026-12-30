from typing import Annotated, Literal

from pydantic import Field

from schema.base import StrictModel

ObservationText = Annotated[str, Field(min_length=1, max_length=180)]


class Observations(StrictModel):
    """What the model saw. Shown to people, never used to decide."""

    eyes: ObservationText
    mouth: ObservationText
    head: ObservationText
    justification: ObservationText
    uncertainty: ObservationText


class ModelAnswer(StrictModel):
    """The JSON the model must return.

    The field order is the order the model writes them in. `prediction` must stay first:
    answering after the reasons made the model miss most drowsy photos.
    """

    prediction: Literal["alert", "drowsy"]
    eyes: ObservationText
    mouth: ObservationText
    head: ObservationText
    justification: ObservationText
    uncertainty: ObservationText

    def observations(self) -> Observations:
        return Observations(**self.model_dump(exclude={"prediction"}))
