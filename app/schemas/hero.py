from pydantic import BaseModel, ConfigDict


class HeroSlideOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    headline: str
    subtitle: str
    image_url: str
    variant: str
    sort_order: int
