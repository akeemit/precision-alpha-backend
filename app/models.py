from pydantic import BaseModel, Field
from typing import Optional

class LoginRequest(BaseModel):
    email: str
    password: str

class RiskSettings(BaseModel):
    account_size: float = Field(default=500, gt=0)
    risk_percent: float = Field(default=1, gt=0, le=10)
    daily_loss_percent: float = Field(default=3, gt=0, le=50)
    max_open_trades: int = Field(default=3, gt=0, le=25)

class BrokerSettings(BaseModel):
    broker_name: str = "Alpaca Paper"
    api_key: Optional[str] = None
    api_secret: Optional[str] = None
    paper_only: bool = True

class PaperTradeCreate(BaseModel):
    ticker: str

class PaperTradeClose(BaseModel):
    result: str
