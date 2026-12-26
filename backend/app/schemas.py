
from typing import Literal
from pydantic import BaseModel, Field, field_validator

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]

City = Literal[
    "Bengaluru", "Mumbai", "Delhi",
    "Hyderabad", "Chennai", "Pune"
]


class UserProfile(BaseModel):
    diet: Diet = "nonveg"
    allergens: list[str] = Field(default_factory=list)
    city: City
    budget: float = Field(default=500, gt=0, le=100000)
    address: str | None = None
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, values):
        return sorted({
            value.strip().lower().replace(" ", "_")
            for value in values if value.strip()
        })


class SignupRequest(UserProfile):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str
    password: str = Field(max_length=128)


class EvalTokenRequest(BaseModel):
    diet: Diet
    allergens: list[str]
    city: City
    budget: float = Field(gt=0, le=100000)
