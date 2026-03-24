from pydantic import BaseModel


class HealthData(BaseModel):
    status: str
    app_name: str
    app_version: str
    environment: str
