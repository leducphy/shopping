from fastapi import FastAPI

from app.api.v1.router import router


def create_app() -> FastAPI:
    app = FastAPI(title="Shopping Cart Backend")
    app.include_router(router)
    return app


app = create_app()
