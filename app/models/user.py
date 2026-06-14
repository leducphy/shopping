from typing import TypedDict


class UserItem(TypedDict):
    pk: str
    user_id: str
    email: str
    password_hash: str
    role: str
    created_at: str
    updated_at: str
