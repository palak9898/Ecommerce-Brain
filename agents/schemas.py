from pydantic import BaseModel, Field
from typing import Optional


class SalesFindings(BaseModel):
    summary: str
    revenue_change_pct: Optional[float] = None
    order_count_change_pct: Optional[float] = None
    aov_change_pct: Optional[float] = None
    is_anomaly: Optional[bool] = None
    top_contributing_products: list[str] = Field(default_factory=list)
    worst_region: Optional[str] = None
    confidence: float = Field(..., ge=0, le=1)
    evidence_used: list[str] = Field(default_factory=list)


class InventoryFindings(BaseModel):
    summary: str
    out_of_stock_products: list[str] = Field(default_factory=list)
    low_stock_products: list[str] = Field(default_factory=list)
    estimated_lost_revenue: Optional[float] = None
    conversion_impacted: bool = False
    confidence: float = Field(..., ge=0, le=1)
    evidence_used: list[str] = Field(default_factory=list)


class MarketingFindings(BaseModel):
    summary: str
    paused_campaigns: list[str] = Field(default_factory=list)
    underperforming_campaigns: list[str] = Field(default_factory=list)
    worst_channel: Optional[str] = None
    products_with_active_campaigns: list[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0, le=1)
    evidence_used: list[str] = Field(default_factory=list)


class SupportFindings(BaseModel):
    summary: str
    complaint_count: Optional[int] = None
    dominant_category: Optional[str] = None
    refund_rate: Optional[float] = None
    is_anomalous: Optional[bool] = None
    confidence: float = Field(..., ge=0, le=1)
    evidence_used: list[str] = Field(default_factory=list)

class MemoryFindings(BaseModel):
    summary: str
    matched_incidents: list[str] = Field(default_factory=list)
    most_similar_incident_id: Optional[str] = None
    recommended_actions_from_history: list[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0, le=1)