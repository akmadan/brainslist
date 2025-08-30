from pydantic import BaseModel, Field
from datetime import datetime


class MessageRequest(BaseModel):
    message: str = Field(
        ..., min_length=1, max_length=1000, description="The message content"
    )

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class MessageResponse(BaseModel):
    message: str = Field(..., description="The response message content")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}
